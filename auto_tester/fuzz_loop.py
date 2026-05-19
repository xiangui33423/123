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
              reflect_rounds: int = 0,
              reflect_n_cases: int = 3,
              raw_spec: dict | None = None,
              out_dir: str = "runs/fuzz_loop",
              rng_seed: int = 42,
              weight_up: float = 1.0,
              weight_down: float = 0.5,
              weight_floor: float = 0.1) -> dict:
    """跑 FLARE 风格的 coverage-guided fuzz loop。

    seeds: case_generator 产的 CaseConfig list
    entry_factory: SUT 适配器（同 case_generator.case_config_to_test_case）

    reflect_rounds>0 时, 主 fuzz 循环跑完后进入 **LLM 反思迭代** (Anthropic
    PBT Step5→Step4 回路): 聚合"已触发 invariant + 覆盖缺口" 喂回 V4-Pro,
    让它产针对缺口的补充 case 再跑。这是全自动闭环, 不是人手写攻击。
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
                                  mined_invariants=mined_invariants,
                                  raw_spec=raw_spec)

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

    # ===== LLM 反思迭代 (Anthropic PBT Step5→Step4 闭环) =====
    reflect_history: list[dict] = []
    if reflect_rounds > 0:
        from .case_generator import generate_reflective_cases

        def _coverage_gap() -> tuple[list[str], list[str]]:
            """算 (已触发摘要, 覆盖缺口)。缺口 = spec.agent_tasks 里的
            invariant 没出现在任何 violation 的 rule/evidence 文本里。"""
            vio_blob = " ".join(
                f"{v.get('rule','')} {v.get('evidence','')}"
                for v in all_violations).lower()
            triggered, gap = [], []
            spec_obj = raw_spec or {}
            agent_tasks = spec_obj.get("agent_tasks", []) if isinstance(spec_obj, dict) else []
            for at in agent_tasks:
                for inv in (at.get("invariants") or []):
                    key = str(inv)[:50]
                    # 用 invariant 文本里的关键词粗判它有没有被测到
                    toks = [t for t in key.lower().replace("_", " ").split()
                            if len(t) > 3][:3]
                    hit = toks and all(t in vio_blob for t in toks)
                    (triggered if hit else gap).append(
                        f"[{at.get('agent','?')}] {key}")
            # coverage 维度空的也算缺口信号
            for dim, covset in cum_covered.items():
                if not covset:
                    gap.append(f"coverage dim '{dim}' 完全未覆盖")
            return triggered, gap

        seed_pool = dict(seed_by_name)
        for rd in range(reflect_rounds):
            triggered, gap = _coverage_gap()
            if not gap:
                print(f"[reflect {rd}] 无覆盖缺口, 停止反思")
                break
            print(f"[reflect {rd}] 缺口 {len(gap)} 项 → 调 V4-Pro 产针对性补充 case ...")
            try:
                new_cases = generate_reflective_cases(
                    sut_desc, raw_spec or {},
                    triggered_summary=triggered, coverage_gap=gap,
                    n_cases=reflect_n_cases)
            except Exception as e:
                print(f"[reflect {rd}] generate 失败: {type(e).__name__}: {e}")
                new_cases = []
            for ci, nc in enumerate(new_cases):
                nc_name = nc.get("name") or f"reflect_r{rd}_c{ci}"
                nc["name"] = nc_name
                seed_pool[nc_name] = nc
                tc = case_config_to_test_case(nc, entry_factory)
                sub_dir = out_root / f"reflect_r{rd}_c{ci}"
                try:
                    sub_report = run_pipeline(
                        [tc], spec=sut_spec, out_dir=str(sub_dir),
                        enable_oracle_c=enable_oracle_c, sut_desc=sut_desc,
                        mined_invariants=mined_invariants,
                        raw_spec=raw_spec)
                except Exception as e:
                    print(f"  ⚠️ reflect case {nc_name} 跑崩: {type(e).__name__}: {e}")
                    continue
                nc_cov = _extract_covered(sub_report["coverage"])
                nc_delta = _coverage_delta(nc_cov, cum_covered)
                _merge_covered(cum_covered, nc_cov)
                for v in sub_report.get("violations", []):
                    all_violations.append({**v, "iter": f"reflect_r{rd}",
                                           "fuzz_case": nc_name})
                reflect_history.append({
                    "round": rd, "case": nc_name,
                    "task_desc": nc.get("task_desc", "")[:120],
                    "delta": nc_delta,
                    "n_violations": sub_report["n_violations"],
                })
                print(f"  [reflect r{rd} c{ci}] {nc_name[:30]:30} "
                      f"Δ=+{nc_delta} n_viol={sub_report['n_violations']}")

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

    # Stage 2.3 · 「缺口→故障」闭环
    # 反思 N 轮 + metamorphic 跑完后, 仍然没有任何 case 激活的 agent / 没走过的
    # 期望 transition, 升级为 violation (动态 C 类: 路径不可达 / 触发条件根本不存在)。
    # 与 mas_ir 静态 pass_dead_agent (静态 A 类) 形成双出口。
    from dataclasses import asdict as _asdict_dc
    cum_agents = cum_covered.get("agent", set())
    cum_trans = cum_covered.get("transition", set())
    expected_agents = set(sut_spec.agents)
    expected_trans = set(sut_spec.expected_transitions)
    for ag in sorted(expected_agents - cum_agents):
        v = {
            "case": "<gap_closure>",
            "source": "coordination",
            "iter": "post_reflect",
            "rule": "C-DEAD/agent_never_activated",
            "severity": "M",
            "category": "app",
            "confidence": 0.6,
            "evidence": {
                "agent": ag,
                "reflect_rounds_run": reflect_rounds,
                "reflect_cases_total": len(reflect_history),
                "note": "反思 N 轮 + metamorphic 后此 agent 仍从未发言, 疑触发条件不可达",
            },
        }
        all_violations.append(v)
    for fr_to in sorted(expected_trans - cum_trans):
        fr, to = (fr_to if isinstance(fr_to, tuple) else (fr_to[0], fr_to[1]))
        all_violations.append({
            "case": "<gap_closure>",
            "source": "coordination",
            "iter": "post_reflect",
            "rule": "C-DEAD/transition_never_taken",
            "severity": "M",
            "category": "framework",
            "confidence": 0.6,
            "evidence": {
                "from": fr, "to": to,
                "note": "SpecJSON 声明 agent_relationships 但 N 轮反思后仍未观察到此 speaker 转移",
            },
        })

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
        "reflect_history":    reflect_history,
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
