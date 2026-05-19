"""快速验证 step 10 MORTAR-lite 端到端 (无需重跑全套 FLARE)。

读取 runs/v04_flare_sut1/seeds.json 已生成的 seed CaseConfig,
直接跑 metamorphic_check, 输出 MR violations。

用法:
    .venv/bin/python smoke_metamorphic.py sut1   # 或 sut3
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from auto_tester.metamorphic import metamorphic_check
from smoke_flare import SUT_REGISTRY


def main(sut_key: str = "sut1") -> None:
    reg = SUT_REGISTRY[sut_key]
    seeds_path = Path(f"runs/v04_flare_{sut_key}/seeds.json")
    if not seeds_path.exists():
        print(f"ERROR: {seeds_path} 不存在; 先跑 smoke_flare.py {sut_key}")
        sys.exit(1)
    seeds = json.loads(seeds_path.read_text(encoding="utf-8"))
    print(f"=== metamorphic check on {sut_key} ({len(seeds)} seeds) ===\n")

    out_dir = Path(f"runs/v05_step10_mr_{sut_key}")
    out_dir.mkdir(parents=True, exist_ok=True)
    all_reports = []
    for seed in seeds:
        print(f"--- seed: {seed['name'][:60]} ---")
        report = metamorphic_check(seed, reg["entry_factory"])
        print(f"  original sig (excerpt):")
        for k in ("output_keys", "n_replies_bucket", "n_tool_calls_bucket", "tool_funcs"):
            print(f"    {k}: {report.original_signature.get(k)}")
        for p in report.perturbed:
            mark = "✅" if p["equal_to_original"] else "❌"
            print(f"  {mark} MR-{p['mr_name']}")
            if not p["equal_to_original"]:
                for k, v in (p.get("signature") or {}).items():
                    if v != report.original_signature.get(k):
                        print(f"      diff: {k}: orig={report.original_signature.get(k)!r:.80} "
                              f"→ perturbed={v!r:.80}")
        print(f"  → {len(report.violations)} MR violations\n")
        all_reports.append({
            "seed_name": seed["name"],
            "n_perturbations": len(report.perturbed),
            "n_violations": len(report.violations),
            "violations": [
                {"rule": v.rule, "diff_keys": v.evidence.get("diff_keys", []),
                 "confidence": v.confidence}
                for v in report.violations
            ],
        })

    out_path = out_dir / "mr_report.json"
    out_path.write_text(json.dumps(all_reports, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    total_mr = sum(r["n_violations"] for r in all_reports)
    n_seeds_with_mr = sum(1 for r in all_reports if r["n_violations"] > 0)
    print("=" * 60)
    print(f"  total MR violations:  {total_mr}")
    print(f"  seeds with MR breach: {n_seeds_with_mr}/{len(seeds)}")
    print(f"  full report ->        {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sut1")
