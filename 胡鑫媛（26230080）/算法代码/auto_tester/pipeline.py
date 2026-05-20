"""端到端串通：cases → runner → oracle → coverage → report。

v0.2a 范围:
- 输入是 list[TestCase]（hardcoded），不接 generator
- 只跑 Oracle-A（不变量），不跑 Oracle-B / Oracle-C
- 输出 JSON 机读 + Markdown 人读到 out_dir/

v0.2b/c 待加:
- generator 接 LLM 自动产 case
- Oracle-B 变形测试 / mutation
- Oracle-C LLM-as-judge
- output_extractor：从 trace / 文件系统 / 返回值提取 SUT output 给 coverage.feed_output
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from .runner import TestCase, RunResult, run_case
from .oracle import check_all, Violation
from .coverage import TargetSpec, CoverageAccumulator, aggregate_score
from .mas_ir import StaticDiagnostic
from .invariant_miner import MinedInvariant, check_against_invariants
from .sut_shim import (
    reset_triggers, compat_triggers_snapshot, bypass_log_snapshot,
    trigger_to_category, trigger_to_severity,
)
from .trace import Event


def _static_diagnostic_to_violation(d: StaticDiagnostic) -> Violation:
    """MAS-IR StaticDiagnostic → oracle.Violation。category 用 'framework'
    (大多是 config 类) 或 'app' (blocking_input 这种业务逻辑)。"""
    if d.rule in ("blocking_input_in_speaker_selector",):
        category = "app"
    else:
        category = "framework"
    ev = dict(d.evidence)
    ev.update({"file": d.loc.file, "line": d.loc.line, "msg": d.message})
    if d.bug_id_hint:
        ev["bug_id_hint"] = d.bug_id_hint
    return Violation(
        rule=f"static_lint:{d.rule}",
        severity=d.severity,
        category=category,
        evidence=ev,
        confidence=1.0,     # AST 确定性结果,不像 LLM judge
    )


def run_pipeline(cases: Iterable[TestCase],
                 spec: TargetSpec | None = None,
                 out_dir: str = "runs",
                 *,
                 enable_oracle_c: bool = False,
                 sut_desc: str = "",
                 static_diagnostics: list[StaticDiagnostic] | None = None,
                 mined_invariants: list[MinedInvariant] | None = None,
                 raw_spec: dict | None = None) -> dict:
    """跑端到端 pipeline。

    enable_oracle_c=True 时会对每个 case 调 V4-Pro 做 LLM-as-judge，需要
    TESTER_LLM_API_KEY 环境变量（见 scripts/activate_sii.sh.example）。
    默认 False，离线场景下不消耗 LLM 配额。

    sut_desc 是 SUT 的简短文字描述，per-case 的 task_desc 写在 case.metadata 里。
    两者都是给 oracle_c 喂上下文用。
    """
    spec = spec or TargetSpec()
    acc = CoverageAccumulator(spec=spec)
    all_violations: list = []   # list[(case_name, Violation)]
    run_results: list[RunResult] = []

    for case in cases:
        reset_triggers()         # 每个 case 独立 shim trigger 计数
        rr = run_case(case)
        triggers = compat_triggers_snapshot()
        # 把 shim 屏蔽的具体行为注入 trace，让 oracle 能直接定位（agent / func）
        # 而不是只看 trigger 计数推测
        import time as _t
        for b in bypass_log_snapshot():
            rr.trace.events.append(Event(ts=_t.time(), kind="shim_bypassed", data=b))
        run_results.append(rr)
        acc.feed(rr.trace.summary())
        acc.feed_events(rr.trace.events)
        acc.feed_code(rr.code_lines)
        # output_schema oracle：对 SUT 返回值逐条 check spec 里的规则
        # （accumulator.feed_output 是跨 case 累计、用于覆盖率；这里 per-case
        # 单独 check 是为了让 violation 能带 case_name 定位到具体哪个 case 违规）
        if rr.output is not None and spec.output_schema:
            for rule in spec.output_schema:
                try:
                    verdict = rule.check(rr.output)
                except Exception as e:
                    verdict = f"rule check raised {type(e).__name__}: {e}"
                if verdict is not None:
                    all_violations.append((case.name, Violation(
                        rule=f"output_schema:{rule.name}",
                        severity="M", category="app",
                        evidence={"verdict": verdict, "desc": rule.description},
                        confidence=0.9,
                    )))
            acc.feed_output(rr.output)
        for v in check_all(rr.trace):
            all_violations.append((case.name, v))
        # Daikon-lite · mined invariant 检查 (输入 RunResult, 含 trace + output)
        if mined_invariants:
            for v in check_against_invariants(rr, mined_invariants):
                all_violations.append((case.name, v))
        # Stage 2 · MAS 协作故障结构化检测器 (C-DUP/CONF/ORD/HS/DL/LL/RD/CTX/TERM)
        # 仅当上游传了 SpecJSON 才有判定依据 (ordering / role_drift / handshake 等
        # 都靠 SpecJSON 的 agent_relationships / tool_calls); 没 spec 时跳过, 不报噪声
        if raw_spec:
            from .detectors import DetectorCtx, run_all as run_detectors
            ctx = DetectorCtx(
                trace_summary=rr.trace.summary(),
                events=list(rr.trace.events),
                sut_spec=raw_spec,
                case_config=case.metadata.get("case_config") if isinstance(case.metadata, dict) else None,
                case_output=rr.output,
                static_diagnostics=list(static_diagnostics or []),
            )
            for v in run_detectors(ctx):
                all_violations.append((case.name, v))
        if rr.exception:
            all_violations.append((case.name, Violation(
                rule="case_uncaught_exception", severity="H",
                category="unknown",  # 后续 diagnose 阶段细化
                evidence={"type": rr.exception},
            )))
        # sut_shim 触发本身就是 oracle 信号——每条 patch 都暗示 SUT 在目标 ag2
        # 版本上有兼容性 bug。confidence=0.8 因为是"强暗示但非铁证"。
        # generate_reply.empty_to_none 已被 Oracle-A 的 rule_agent_emitted_empty_reply
        # 专门处理（区分真 LLM agent vs user_proxy 终止链），这里 skip 避免重复报告。
        _SKIP_TRIGGER_PREFIXES = ("generate_reply.empty_to_none",)
        for key, count in triggers.items():
            if any(key.startswith(p) for p in _SKIP_TRIGGER_PREFIXES):
                continue
            all_violations.append((case.name, Violation(
                rule=f"compat_shim:{key.split(':')[0]}",
                severity=trigger_to_severity(key),
                category=trigger_to_category(key),
                evidence={"trigger": key, "count": count},
                confidence=0.8,
            )))

        # Oracle-C · LLM-as-judge（V4-Pro 看 trace 给 5 类标签 + confidence + evidence）
        # 放在 case 循环末尾跑：此时这个 case 的规则版 violation 已全部 append，
        # 提取出来作为上下文喂给 LLM（"独立判断 + 对规则版补充/修正"）
        if enable_oracle_c:
            from .oracle_c import judge
            case_rule_vs = [v for cn, v in all_violations if cn == case.name]
            c_results = judge(
                case_summary={"case": rr.case, "ok": rr.ok,
                              "duration_sec": round(rr.duration_sec, 3),
                              "exception": rr.exception},
                trace_summary=rr.trace.summary(),
                rule_violations=case_rule_vs,
                sut_desc=sut_desc,
                task_desc=case.metadata.get("task_desc", ""),
            )
            for v in c_results:
                all_violations.append((case.name, v))

    # 把 MAS-IR 静态分析 diagnostic 转 Violation 一次性 append（per-SUT,不分 case）
    # 用 sentinel case name '<static>',与运行 case 区分,避免和 case-level violation 计数搞混
    if static_diagnostics:
        for d in static_diagnostics:
            all_violations.append(("<static>", _static_diagnostic_to_violation(d)))

    # Stage 2 · 把所有 violation 喂入 coverage, 让 fault_class 维度统计 case-set
    # 触发了哪些 MAS 协作故障类 (类比 mutation kill ratio)
    acc.feed_violations(v for _cn, v in all_violations)

    cov_report = acc.report()
    score = aggregate_score(cov_report)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 算每条 violation 的来源（让 report.json 下游消费者能筛）
    def _src(rule: str) -> str:
        if rule.startswith("compat_shim:"):    return "shim_trigger"
        if rule.startswith("output_schema:"):  return "output_schema"
        if rule.startswith("static_lint:"):    return "static_lint"
        if rule.startswith("daikon:"):         return "daikon"
        if rule.startswith("metamorphic:"):    return "metamorphic"
        if rule.startswith("oracle_c"):        return "oracle_c"
        if rule.startswith(("C-DUP", "C-CONF", "C-ORD", "C-HS",
                            "C-DL", "C-LL", "C-RD", "C-CTX", "C-TERM",
                            "C-RES", "C-CONC", "C-TMU", "C-INV", "C-DEAD")):
            return "coordination"
        if rule.startswith("detector_call_failed/"): return "coordination"
        if rule == "case_uncaught_exception":  return "exception"
        return "oracle_a"
    by_source: dict[str, int] = {}
    for _cn, v in all_violations:
        by_source[_src(v.rule)] = by_source.get(_src(v.rule), 0) + 1

    report = {
        "n_cases": len(run_results),
        "n_violations": len(all_violations),
        "by_source": by_source,
        "violations": [{"case": cn, "source": _src(v.rule), **asdict(v)}
                       for cn, v in all_violations],
        "case_summary": [
            {"case": r.case, "ok": r.ok, "duration_sec": round(r.duration_sec, 3),
             "exception": r.exception,
             "trace_summary": r.trace.summary()}
            for r in run_results
        ],
        "coverage": cov_report,
        "aggregate_score": round(score, 4),
    }

    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                     encoding="utf-8")

    md = [
        "# Test Report",
        "",
        f"- cases run: **{report['n_cases']}**",
        f"- violations: **{report['n_violations']}** "
        f"({', '.join(f'{k}={v}' for k, v in sorted(by_source.items()))})",
        f"- aggregate score: **{score:.3f}**",
        "",
        "## Cases",
    ]
    for r in run_results:
        s = r.trace.summary()
        md.append(f"- **{r.case}** · ok={r.ok} · duration={r.duration_sec:.2f}s · "
                  f"replies={s['n_replies']} · tools={s['n_tool_calls']} "
                  f"(err {s['n_tool_errors']}) · excs={s['n_exceptions']}"
                  + (f" · ❗ {r.exception}" if r.exception else ""))
    md += ["", "## Violations"]
    if not all_violations:
        md.append("_(none)_")
    else:
        for cn, v in all_violations:
            md.append(f"- **{cn}** · `{v.rule}` ({v.severity}/{v.category}, "
                      f"conf={v.confidence}) — {v.evidence}")
    md += ["", "## Coverage", "```json",
           json.dumps(cov_report, ensure_ascii=False, indent=2)[:2000], "```"]

    (out / "report.md").write_text("\n".join(md), encoding="utf-8")
    return report
