"""FLARE Coverage-guided Fuzz Loop —— 复现 FLARE §3.3 末尾的 feedback 循环。

每轮：
  1. 按 seed_weights / op_weights 随机选种子 + 算子
  2. 调 mutation 产新 case
  3. 跑 run_pipeline(single_case) → 拿 coverage_report
  4. 算 coverage delta vs 累计 covered（dim 上 set 差集）
  5. delta > 0 → seed / op weight +1，否则 -0.5（floored at 0.1）

最终输出 fuzz_report：
  - history（每轮的 seed/op/delta/n_violations）
  - 累计 covered（跨 iter 并集）
  - 所有 violations（跨 iter 合并）
  - 最终 seed_weights / op_weights（暴露 fuzz 偏好）

简化决策：
  - 每轮调一次 run_pipeline，sub-report 写到 out_dir/iter_NNN/，方便回溯
  - 跳过 early stop（plateau detection）；先保证 max_iters 跑完
  - 所有 mutated case 都接受，不剔除（剔除策略 v0.5 再加）
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Callable

from .case_generator import case_config_to_test_case
from .coverage import TargetSpec
from .mas_ir import StaticDiagnostic
from .invariant_miner import MinedInvariant
from .metamorphic import metamorphic_check
from .mutation import MutationOp, mutate_config
from .pipeline import run_pipeline


DEFAULT_OPS = [
    MutationOp.TEMP_SCALING,
    MutationOp.MODEL_SWITCH,
    MutationOp.JOINT,
    MutationOp.SEQ_REORDER,
]


def _extract_covered(cov: dict) -> dict[str, set]:
    """从 coverage report 抽各 dim 已覆盖项的 set。

    支持的维度：
      - agent / transition / tool : 有 covered list 的标准 7 维
      - tool_param_buckets        : dict keys
      - exception_kinds           : list
      - output_schema.violated_rules : list
      - code                      : 用 (lines_hit) 整数，单独存 numeric
    """
    out: dict[str, set] = {}
    for dim in ("agent", "transition", "tool"):
        d = cov.get(dim, {})
        if isinstance(d, dict):
            covered = d.get("covered", [])
            # covered 可能是 list[str] 或 list[list[str]]（transition 是 [from, to]）
            out[dim] = {tuple(x) if isinstance(x, list) else x for x in covered}
    out["tool_param_buckets"] = set((cov.get("tool_param_buckets") or {}).keys())
    out["exception_kinds"] = set(cov.get("exception_kinds") or [])
    out["output_schema_violated"] = set(
        (cov.get("output_schema") or {}).get("violated_rules", []))
    return out


def _coverage_delta(new: dict[str, set], cum: dict[str, set]) -> int:
    """new 引入了多少 cum 没有的覆盖项（跨所有 dim 求和）。"""
    total = 0
    for k, s in new.items():
        prev = cum.get(k, set())
        total += len(s - prev)
    return total


def _merge_covered(cum: dict[str, set], new: dict[str, set]) -> None:
    for k, s in new.items():
        cum.setdefault(k, set()).update(s)


def _weighted_pick(keys: list, weights: dict, rng: random.Random):
    ws = [max(0.01, weights.get(k, 1.0)) for k in keys]
    return rng.choices(keys, weights=ws, k=1)[0]


def fuzz_loop(seeds: list[dict],
              sut_spec: TargetSpec,
              entry_factory: Callable[[dict], Callable],
              *,
              sut_desc: str = "",
              max_iters: int = 10,
              ops: list[MutationOp] | None = None,
              enable_oracle_c: bool = False,
              static_diagnostics: list[StaticDiagnostic] | None = None,
              mined_invariants: list[MinedInvariant] | None = None,
              enable_metamorphic: bool = False,
              metamorphic_k_seeds: int = 2,
              out_dir: str = "runs/fuzz_loop",
              rng_seed: int = 42,
              weight_up: float = 1.0,
              weight_down: float = 0.5,
              weight_floor: float = 0.1) -> dict:
    """跑 FLARE 风格的 coverage-guided fuzz loop。

    seeds: case_generator 产的 CaseConfig list
    entry_factory: SUT 适配器（同 case_generator.case_config_to_test_case）
    """
    rng = random.Random(rng_seed)
    ops = ops or DEFAULT_OPS

    seed_names = [s["name"] for s in seeds]
    seed_by_name = {s["name"]: s for s in seeds}
    seed_weights = {n: 1.0 for n in seed_names}
    op_names = [o.value for o in ops]
    op_weights = {n: 1.0 for n in op_names}

    cum_covered: dict[str, set] = {}
    history: list[dict] = []
    all_violations: list[dict] = []

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    for it in range(max_iters):
        chosen_seed_name = _weighted_pick(seed_names, seed_weights, rng)
        chosen_op_name = _weighted_pick(op_names, op_weights, rng)
        chosen_op = MutationOp(chosen_op_name)
        seed = seed_by_name[chosen_seed_name]

        # mutate
        mut = mutate_config(seed, chosen_op)
        tc = case_config_to_test_case(mut, entry_factory)

        # 跑 pipeline 单 case
        sub_dir = out_root / f"iter_{it:03d}"
        # 静态分析 diagnostic 只在第 0 轮注入（per-SUT 不随 case 变,后续 iter 重复无意义）；
        # mined_invariants 每 iter 都检查（每个 mutated case 行为可能违反不同 invariant）
        sub_report = run_pipeline([tc], spec=sut_spec, out_dir=str(sub_dir),
                                  enable_oracle_c=enable_oracle_c,
                                  sut_desc=sut_desc,
                                  static_diagnostics=(static_diagnostics if it == 0 else None),
                                  mined_invariants=mined_invariants)

        new_covered = _extract_covered(sub_report["coverage"])
        delta = _coverage_delta(new_covered, cum_covered)
        accepted = delta > 0

        # 调权
        if accepted:
            seed_weights[chosen_seed_name] += weight_up
            op_weights[chosen_op_name] += weight_up
        else:
            seed_weights[chosen_seed_name] = max(
                weight_floor, seed_weights[chosen_seed_name] - weight_down)
            op_weights[chosen_op_name] = max(
                weight_floor, op_weights[chosen_op_name] - weight_down)

        _merge_covered(cum_covered, new_covered)

        # 收集 violations
        for v in sub_report.get("violations", []):
            all_violations.append({**v, "iter": it, "fuzz_case": mut.get("name")})

        history.append({
            "iter": it,
            "seed":           chosen_seed_name,
            "op":             chosen_op_name,
            "new_case_name":  mut.get("name"),
            "delta":          delta,
            "accepted":       accepted,
            "n_violations":   sub_report["n_violations"],
            "by_source":      sub_report.get("by_source", {}),
        })

        print(f"[fuzz iter {it:02d}] seed={chosen_seed_name[:30]:30} op={chosen_op_name:13} "
              f"delta=+{delta:>3}  ok' n_viol={sub_report['n_violations']:>3}  "
              f"{'✅ accept' if accepted else '⬇ down-weight'}")

    # Metamorphic check · 在 top-K weighted seeds (按 final seed_weights 排序)
    # 上各跑 N=3 perturbation,聚合 MR violations
    mr_reports: list = []
    if enable_metamorphic:
        top_seeds_by_weight = sorted(seed_weights.items(),
                                      key=lambda kv: -kv[1])[:metamorphic_k_seeds]
        print(f"\n[metamorphic] running MR check on top-{len(top_seeds_by_weight)} "
              f"weighted seeds ...")
        for seed_name, _w in top_seeds_by_weight:
            seed_cfg = seed_by_name[seed_name]
            try:
                rep = metamorphic_check(seed_cfg, entry_factory, rng=rng)
                mr_reports.append({
                    "seed_name": seed_name,
                    "n_perturbations": len(rep.perturbed),
                    "n_violations": len(rep.violations),
                    "perturbed_summary": [
                        {"mr_name": p["mr_name"],
                         "equal_to_original": p.get("equal_to_original", False)}
                        for p in rep.perturbed
                    ],
                })
                # MR violation 转格式入 all_violations,source 端 pipeline 用 'metamorphic'
                for v in rep.violations:
                    from dataclasses import asdict as _asdict
                    all_violations.append({
                        "case": f"mr_probe_{seed_name}",
                        "source": "metamorphic",
                        "iter": "post_fuzz",
                        "fuzz_case": seed_name,
                        **_asdict(v),
                    })
                marker = "❌" if rep.violations else "✅"
                print(f"  {marker} seed={seed_name[:35]:35} MR violations: {len(rep.violations)}/"
                      f"{len(rep.perturbed)}")
            except Exception as e:
                print(f"  ⚠️ MR check on {seed_name[:30]} failed: {type(e).__name__}: {e}")

    # 最终聚合
    final_cov_serializable = {
        k: sorted(list(s) if not s or not isinstance(next(iter(s)), tuple) else [list(t) for t in s])
        for k, s in cum_covered.items()
    }
    final_report = {
        "n_iters":            max_iters,
        "n_seeds":            len(seeds),
        "ops":                op_names,
        "final_seed_weights": seed_weights,
        "final_op_weights":   op_weights,
        "cumulative_covered": final_cov_serializable,
        "n_violations":       len(all_violations),
        "violations":         all_violations,
        "history":            history,
        "metamorphic":        mr_reports,
    }
    (out_root / "fuzz_report.json").write_text(
        json.dumps(final_report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Markdown 摘要让评审好读
    md = [
        f"# Fuzz Loop Report ({max_iters} iters, {len(seeds)} seeds)",
        "",
        f"- ops: {', '.join(op_names)}",
        f"- accepted (delta > 0): "
        f"{sum(1 for h in history if h['accepted'])}/{max_iters}",
        f"- total violations across iters: {len(all_violations)}",
        "",
        "## Final seed weights",
    ]
    for n, w in sorted(seed_weights.items(), key=lambda kv: -kv[1]):
        md.append(f"- `{n}` → **{w:.2f}**")
    md += ["", "## Final op weights"]
    for n, w in sorted(op_weights.items(), key=lambda kv: -kv[1]):
        md.append(f"- `{n}` → **{w:.2f}**")
    md += ["", "## History"]
    for h in history:
        marker = "✅" if h["accepted"] else "⬇"
        md.append(f"- iter {h['iter']:02d} {marker} seed=`{h['seed']}` op=`{h['op']}` "
                  f"Δ=+{h['delta']} viol={h['n_violations']}")
    (out_root / "fuzz_report.md").write_text("\n".join(md), encoding="utf-8")
    return final_report
