"""PoC: 验证 Configuration Mutation + Sequence Mutation 的输出质量。

读 step 2b 产的 5 个 seed cases，对每个 seed 产 1 个变体（轮流用 4 个算子），
检查：
  - target_invariant 必须保留
  - mock_llm_replies 内容确实变了（不是 echo seed）
  - human_input / user_input 没动

不跑 pipeline（PoC 重点是 mutation 输出本身）。

用法：
    source scripts/activate_sii.sh
    .venv/bin/python poc_mutation.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from auto_tester.mutation import (
    mutate_config, mutate_batch, MutationOp, mutate_sequence
)


def _diff_replies(seed: dict, mut: dict) -> str:
    s = seed.get("mock_llm_replies", {})
    m = mut.get("mock_llm_replies", {})
    if s == m:
        return "❌ identical to seed"
    # 简单比较：每个 agent 第一条 reply 的差异
    diffs = []
    for k in set(s) | set(m):
        if s.get(k) != m.get(k):
            sv = str(s.get(k, ""))[:40].replace("\n", " ")
            mv = str(m.get(k, ""))[:40].replace("\n", " ")
            diffs.append(f"{k}: {sv!r} → {mv!r}")
    return " | ".join(diffs[:2]) + (f" (+{len(diffs)-2} more)" if len(diffs) > 2 else "")


def main() -> None:
    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置")
        sys.exit(1)

    seeds_path = Path("runs/generated_cases_sut1.json")
    if not seeds_path.exists():
        print(f"ERROR: {seeds_path} 不存在；先跑 poc_case_generator.py")
        sys.exit(1)
    seeds = json.loads(seeds_path.read_text(encoding="utf-8"))
    print(f"=== Mutation PoC: {len(seeds)} seeds ===\n")

    # 4 个算子各做一次，覆盖完整算子集
    ops = [MutationOp.TEMP_SCALING, MutationOp.MODEL_SWITCH,
           MutationOp.JOINT, MutationOp.SEQ_REORDER]

    results = []
    for i, seed in enumerate(seeds[:len(ops)]):
        op = ops[i]
        print(f"--- seed {i}: {seed['name'][:50]}")
        print(f"    op:                   {op.value}")
        print(f"    seed.target_invariant: {(seed.get('target_invariant') or '')[:70]!r}")
        mut = mutate_config(seed, op)
        print(f"    mut.name:             {mut.get('name')}")
        print(f"    mut.mutation_type:    {mut.get('mutation_type')}")
        ti_preserved = mut.get("target_invariant") == seed.get("target_invariant")
        hi_preserved = mut.get("human_input") == seed.get("human_input")
        ui_preserved = mut.get("user_input") == seed.get("user_input")
        print(f"    target_invariant preserved: {'✅' if ti_preserved else '❌'}")
        print(f"    human_input preserved:      {'✅' if hi_preserved else '❌'}")
        print(f"    user_input preserved:       {'✅' if ui_preserved else '❌'}")
        print(f"    reply diff: {_diff_replies(seed, mut)}")
        print()
        results.append(mut)

    Path("runs").mkdir(exist_ok=True)
    Path("runs/mutated_cases_sut1.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n变体 case 已写到 runs/mutated_cases_sut1.json ({len(results)} 条)")


if __name__ == "__main__":
    main()
