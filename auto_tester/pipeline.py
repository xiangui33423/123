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
from .sut_shim import (
    reset_triggers, compat_triggers_snapshot, bypass_log_snapshot,
    trigger_to_category, trigger_to_severity,
)
from .trace import Event


def run_pipeline(cases: Iterable[TestCase],
                 spec: TargetSpec | None = None,
                 out_dir: str = "runs") -> dict:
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

    cov_report = acc.report()
    score = aggregate_score(cov_report)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    report = {
        "n_cases": len(run_results),
        "n_violations": len(all_violations),
        "violations": [{"case": cn, **asdict(v)} for cn, v in all_violations],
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
        "# Test Report (v0.2a)",
        "",
        f"- cases run: **{report['n_cases']}**",
        f"- violations: **{report['n_violations']}**",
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
