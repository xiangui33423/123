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


def run_pipeline(cases: Iterable[TestCase],
                 spec: TargetSpec | None = None,
                 out_dir: str = "runs") -> dict:
    spec = spec or TargetSpec()
    acc = CoverageAccumulator(spec=spec)
    all_violations: list = []   # list[(case_name, Violation)]
    run_results: list[RunResult] = []

    for case in cases:
        rr = run_case(case)
        run_results.append(rr)
        acc.feed(rr.trace.summary())
        acc.feed_events(rr.trace.events)
        acc.feed_code(rr.code_lines)
        for v in check_all(rr.trace):
            all_violations.append((case.name, v))
        if rr.exception:
            all_violations.append((case.name, Violation(
                rule="case_uncaught_exception", severity="H",
                category="unknown",  # 后续 diagnose 阶段细化
                evidence={"type": rr.exception},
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
