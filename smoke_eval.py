"""评测脚本入口：对 FLARE 自动产 + 手写 case 两组 violation 算 precision/recall/F1。

用法：
    .venv/bin/python smoke_eval.py

读现有 runs/ 下的 report.json，不重跑 LLM。输出 runs/eval/*.md 给评审看。

评测对象（per SUT）：
  - 手写基线: runs/v03_iter_full/report.json (SUT 1) / runs/v03_finance/report.json (SUT 3)
  - FLARE 自动产: runs/v04_flare_sut1/fuzz/fuzz_report.json / 同 sut3

注意 ground truth 是 v0 静态分析（auto_tester/eval.py GROUND_TRUTH），
评审用他们自己的预埋清单算分；这里指标用于自测调参 + 报告里展示方法学。
"""
from __future__ import annotations

import json
from pathlib import Path

from auto_tester.eval import evaluate_from_file, render_markdown


REPORTS = {
    "sut1": {
        "手写基线 (smoke_iter v0.4 step 1)": "runs/v03_iter_full/report.json",
        "FLARE 自动产 (v0.4 step 2f)":        "runs/v04_flare_sut1/fuzz/fuzz_report.json",
    },
    "sut3": {
        "手写基线 (smoke_finance v0.3)":       "runs/v03_finance/report.json",
        "FLARE 自动产 (v0.4 step 2f)":        "runs/v04_flare_sut3/fuzz/fuzz_report.json",
    },
}


def main() -> None:
    out_dir = Path("runs/eval")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_rows: list[tuple[str, str, dict]] = []   # (sut, label, result)
    for sut, sources in REPORTS.items():
        for label, path in sources.items():
            if not Path(path).exists():
                print(f"⚠️  skip {sut} / {label}: {path} 不存在")
                continue
            res = evaluate_from_file(path, sut)
            all_rows.append((sut, label, res))
            md = render_markdown(res, report_label=label)
            md_path = out_dir / f"eval_{sut}_{label.split()[0].replace('(','').replace(')','')}.md"
            md_path.write_text(md, encoding="utf-8")

    # 跨 SUT × 跨 label 汇总表
    print(f"\n{'SUT':6} {'Source':40} {'recall':>8} {'prec_lb':>8} {'F1_lb':>8} "
          f"{'GT hit':>8} {'n_viol':>8}")
    print("-" * 100)
    for sut, label, r in all_rows:
        print(f"{sut:6} {label[:40]:40} {r['recall']:>8.3f} "
              f"{r['precision_lower_bound']:>8.3f} {r['f1_lower_bound']:>8.3f} "
              f"{len(r['hit_ground_truth_ids']):>3}/{r['n_ground_truth']:<3}  {r['n_violations']:>8}")

    # 写汇总 md
    summary = [
        "# Eval Summary — 跨 SUT × 跨 case 来源",
        "",
        "ground truth: auto_tester/eval.py GROUND_TRUTH（bugs_suspected.md 摘录，H/M 严重度，不含 L 死代码）",
        "precision lower bound: 假设所有未匹配的 violation 都是误报（实际可能是新发现的真 bug，需 review）",
        "",
        "| SUT | Source | recall | prec_lb | F1_lb | GT hit | n_violations |",
        "|---|---|---|---|---|---|---|",
    ]
    for sut, label, r in all_rows:
        summary.append(
            f"| {sut} | {label} | **{r['recall']:.3f}** | {r['precision_lower_bound']:.3f} | "
            f"{r['f1_lower_bound']:.3f} | {len(r['hit_ground_truth_ids'])}/{r['n_ground_truth']} | "
            f"{r['n_violations']} |"
        )
    summary += ["", "## 每组 missed ground truth"]
    for sut, label, r in all_rows:
        if r["missed_ground_truth_ids"]:
            summary.append(f"- **{sut} / {label}**: " +
                           ", ".join(f"`{x}`" for x in r["missed_ground_truth_ids"]))
    (out_dir / "eval_summary.md").write_text("\n".join(summary), encoding="utf-8")
    (out_dir / "eval_summary.json").write_text(
        json.dumps([{"sut": s, "label": l, **r} for s, l, r in all_rows],
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nreports → {out_dir}/")


if __name__ == "__main__":
    main()
