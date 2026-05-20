"""PoC: 跑 FLARE coverage-guided fuzz loop（mock 模式）。

读 step 2b 产的 seed cases，跑 max_iters 轮，看每轮的 coverage delta + weight
调整。先关 oracle_c（节省 LLM 配额），验通路再开。

用法：
    source scripts/activate_sii.sh
    .venv/bin/python poc_fuzz_loop.py [max_iters=5]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from auto_tester.fuzz_loop import fuzz_loop
from smoke_iter import _make_entry, SUT1_DESC, sut1_spec  # type: ignore


def sut1_entry_factory(cfg: dict):
    return _make_entry(cfg.get("mock_llm_replies", {}))


def main(max_iters: int = 5) -> None:
    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置")
        sys.exit(1)

    seeds_path = Path("runs/generated_cases_sut1.json")
    if not seeds_path.exists():
        print(f"ERROR: {seeds_path} 不存在；先跑 poc_case_generator.py")
        sys.exit(1)
    seeds = json.loads(seeds_path.read_text(encoding="utf-8"))
    print(f"=== Fuzz Loop PoC: {len(seeds)} seeds × {max_iters} iters ===\n")

    enable_c = os.getenv("AUTO_TESTER_ORACLE_C", "0") == "1"
    print(f"oracle_c: {'ON' if enable_c else 'OFF (set AUTO_TESTER_ORACLE_C=1 to enable)'}\n")

    report = fuzz_loop(
        seeds=seeds,
        sut_spec=sut1_spec,
        entry_factory=sut1_entry_factory,
        sut_desc=SUT1_DESC,
        max_iters=max_iters,
        enable_oracle_c=enable_c,
        out_dir="runs/v04_step2e_fuzz",
        rng_seed=42,
    )
    print()
    print("=" * 60)
    print(f"iters:       {report['n_iters']}")
    print(f"accepted:    {sum(1 for h in report['history'] if h['accepted'])}/{report['n_iters']}")
    print(f"violations:  {report['n_violations']}")
    print()
    print("seed_weights:")
    for n, w in sorted(report["final_seed_weights"].items(), key=lambda kv: -kv[1]):
        print(f"  {n[:50]:50} → {w:.2f}")
    print()
    print("op_weights:")
    for n, w in sorted(report["final_op_weights"].items(), key=lambda kv: -kv[1]):
        print(f"  {n:15} → {w:.2f}")
    print()
    print(f"full report -> runs/v04_step2e_fuzz/fuzz_report.{{json,md}}")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    main(max_iters=n)
