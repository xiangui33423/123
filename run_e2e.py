"""本管线 端到端入口（v0.4 step 2f）。

命题硬要求"自动解析代码和文档生成测试用例"在这里走通：
    SUT 源码  →  spec_agent (V4-Pro 3 步 CoT)  →  SpecJSON
                       ↓
              case_generator (V4-Pro seed init)
                       ↓
              N 个 CaseConfig (1 happy + N-1 fault)
                       ↓
              fuzz_loop (max_iters 轮, 4 mutation ops)
                       ↓
              fuzz_report.{json,md} + 跨 iter 累计 coverage + 所有 violations

**0 人工干预**——从指定 SUT 目录到出报告，pipeline 自走。

用法：
    source scripts/activate_sii.sh
    .venv/bin/python smoke_flare.py sut1                # SUT 1 (默认)
    .venv/bin/python smoke_flare.py sut3                # SUT 3
    AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut1 8 4
    # 后两个数字：n_seeds + max_iters

SUT 2 (research-agents) 不跑——hardcoded assistant_id 自身就是 H 级 bug，
属于 bugs_suspected R-07 / R-09 的命题预埋故障，记录在 bugs_suspected.md。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from auto_tester.spec_agent import analyze_spec, load_sut_files
from auto_tester.case_generator import generate_cases, case_config_to_test_case
from auto_tester.fuzz_loop import fuzz_loop
from auto_tester.mas_ir import build_mas_ir, run_all_passes, diagnostics_to_dict
from auto_tester.invariant_miner import (
    mine_invariants, filter_useful, invariants_to_dict,
)
from auto_tester.runner import run_case
from auto_tester.coverage import enrich_target_spec

# 复用 smoke_iter / smoke_finance / smoke_research 里的 SUT 适配器
from smoke_iter import _make_entry as _make_entry_sut1, SUT1_DESC, sut1_spec
from smoke_finance import _make_entry as _make_entry_sut3, SUT3_DESC, sut3_spec
from smoke_research import make_entry as _make_entry_sut2, SUT2_DESC, sut2_spec


def _sut1_entry_factory(cfg: dict):
    return _make_entry_sut1(cfg.get("mock_llm_replies", {}),
                            pre_setup=cfg.get("pre_setup"))


def _sut2_entry_factory(cfg: dict):
    return _make_entry_sut2(cfg.get("mock_llm_replies", {}),
                            pre_setup=cfg.get("pre_setup"))


def _sut3_entry_factory(cfg: dict):
    return _make_entry_sut3(cfg.get("mock_llm_replies", {}),
                            pre_setup=cfg.get("pre_setup"))


SUT_REGISTRY = {
    "sut1": {
        "root":          "AutoGen_IterativeCoding-main",
        "desc":          SUT1_DESC,
        "spec":          sut1_spec,
        "entry_factory": _sut1_entry_factory,
    },
    "sut2": {
        "root":          "research-agents-3.0-main",
        "desc":          SUT2_DESC,
        "spec":          sut2_spec,
        "entry_factory": _sut2_entry_factory,
    },
    "sut3": {
        "root":          "autogen-financial-analysis-main/simple_autogen",
        "desc":          SUT3_DESC,
        "spec":          sut3_spec,
        "entry_factory": _sut3_entry_factory,
    },
}


def run_e2e_pipeline(sut_key: str = "sut1",
              n_seeds: int = 5,
              max_iters: int = 5,
              *,
              enable_oracle_c: bool = False) -> dict:
    if sut_key not in SUT_REGISTRY:
        raise ValueError(f"unknown SUT {sut_key!r}; choose from {list(SUT_REGISTRY)}")
    reg = SUT_REGISTRY[sut_key]
    mode = os.environ.get("AUTO_TESTER_MODE", "mock").lower()
    # mock 与 real 数据分目录落盘，避免互相覆盖（mock 是 fuzz 主体、real 是 sanity）
    out_subdir = f"runs/v04_flare_{sut_key}" if mode == "mock" else f"runs/v05_real_{sut_key}"
    out_root = Path(out_subdir)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"=== end-to-end on {sut_key} ===")
    print(f"  mode:    {mode}")
    print(f"  root:    {reg['root']}")
    print(f"  n_seeds: {n_seeds}    max_iters: {max_iters}    oracle_c: {enable_oracle_c}")
    print()

    # Step 0 · MAS-IR 静态分析（编译原理多 pass)——产 StaticDiagnostic 喂下游
    print("[0/4] mas_ir: AST → MAS-IR → 多 pass 静态分析 ...")
    ir = build_mas_ir(reg["root"])
    static_diags = run_all_passes(ir)
    (out_root / "mas_ir_diagnostics.json").write_text(
        json.dumps(diagnostics_to_dict(static_diags), ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"      → {len(ir.agents)} agents, {len(ir.tool_functions)} tool fns, "
          f"{len(static_diags)} static diagnostics")
    if static_diags:
        for d in static_diags[:6]:
            print(f"        · {d.severity} {d.rule:42} @ {d.loc}"
                  + (f" [→{d.bug_id_hint}]" if d.bug_id_hint else ""))
        if len(static_diags) > 6:
            print(f"        ... {len(static_diags) - 6} more")
    print()

    # Step 1 · spec_agent
    print("[1/4] spec_agent: 读 SUT 源码 → V4-Pro 三步 CoT → SpecJSON ...")
    files = load_sut_files(reg["root"])
    spec = analyze_spec(reg["desc"], files)
    (out_root / "spec.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"      → SpecJSON 5 字段: {list(spec.keys())}")
    print(f"      → 写到 {out_root}/spec.json")

    # 用 SpecJSON 填 TargetSpec 的 agents/tools/expected_transitions 目标集
    # ——否则 coverage ratio 分母为 0 fallback 成 1.0 (假数)
    sut_spec = enrich_target_spec(reg["spec"], spec)
    print(f"      → enriched TargetSpec: agents={len(sut_spec.agents)} "
          f"tools={len(sut_spec.tools)} "
          f"transitions={len(sut_spec.expected_transitions)} "
          f"output_schema={len(sut_spec.output_schema)}")
    print()

    # Step 1.5 · Daikon-lite happy-mined invariant
    # 注：mining 在 case_generator 之前——自动产线 seed 可能没区分 happy/fault,
    # 这里用一个简单 heuristic: 把第一个 seed 当作 happy 跑 3 次 mine。如果
    # 全是 fault seed,mined invariant 质量会差,但下游 oracle 检查时 confidence
    # 已经被压到 0.9,不会盲信。
    print("[1.5/4] daikon: 选第一个 seed 跑 3 次 → mine invariant (留作 oracle 新规则) ...")
    mined_invariants: list = []

    # Step 2 · case_generator (Anthropic PBT 6-step, 注入静态诊断作 context)
    print(f"[2/4] case_generator: SpecJSON + static_diags → {n_seeds} 个 seed CaseConfig (PBT 模式) ...")
    seeds = generate_cases(reg["desc"], spec, n_cases=n_seeds,
                           static_diagnostics=diagnostics_to_dict(static_diags))
    (out_root / "seeds.json").write_text(
        json.dumps(seeds, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"      → {len(seeds)} 个 case:")
    for s in seeds:
        cat = s.get("expected_violation_category") or "?"
        name = (s.get("name") or "<unnamed>")[:70]
        print(f"           · [{str(cat):8}] {name}")
    print(f"      → 写到 {out_root}/seeds.json")
    print()

    # Step 2.5 · 用第一个 happy 类型 seed 跑 3 次 → mine invariant
    # 默认 SKIP——之前 SUT1+codex 组合在 happy_run 卡死 3.5h, 根因没查清。
    # 想重新启用: 设环境变量 AUTO_TESTER_SKIP_DAIKON=0 (注意可能死锁)
    if os.environ.get("AUTO_TESTER_SKIP_DAIKON", "1") == "1":
        print("      → daikon mining SKIPPED (default; set AUTO_TESTER_SKIP_DAIKON=0 to enable)")
    else:
        happy_seed = next((s for s in seeds if s["name"].startswith("happy_")), None) or seeds[0]
        happy_tc = case_config_to_test_case(happy_seed, reg["entry_factory"])
        print(f"      → daikon happy seed: {happy_seed['name']}")
        happy_runs = []
        for i in range(3):
            try:
                happy_runs.append(run_case(happy_tc))
            except Exception as e:
                print(f"        [daikon mining iter {i} failed: {type(e).__name__}: {e}]")
        if happy_runs:
            raw_invs = mine_invariants(happy_runs)
            mined_invariants = filter_useful(raw_invs)
            (out_root / "daikon_invariants.json").write_text(
                json.dumps(invariants_to_dict(mined_invariants), ensure_ascii=False, indent=2),
                encoding="utf-8")
            print(f"      → mined {len(mined_invariants)} invariants from {len(happy_runs)} happy runs")
    print()

    # Step 3 · fuzz_loop
    print(f"[3/4] fuzz_loop: {max_iters} 轮 coverage-guided fuzz "
          f"+ MORTAR-lite metamorphic check on top seeds ...")
    report = fuzz_loop(
        seeds=seeds,
        sut_spec=sut_spec,
        entry_factory=reg["entry_factory"],
        sut_desc=reg["desc"],
        max_iters=max_iters,
        enable_oracle_c=enable_oracle_c,
        static_diagnostics=static_diags,    # MAS-IR pass 结果注入第 0 iter
        mined_invariants=mined_invariants,  # Daikon-lite 每 iter 都查
        enable_metamorphic=True,            # MORTAR-lite Oracle-B (step 10)
        metamorphic_k_seeds=2,              # 在 top-2 weighted seeds 上跑 MR
        reflect_rounds=1,                   # LLM 反思迭代闭环 (step 13c)
        reflect_n_cases=3,                  # 每轮反思产 3 个针对缺口的 case
        raw_spec=spec,                      # 反思要看 SpecJSON 的 agent_tasks invariant
        out_dir=str(out_root / "fuzz"),
        rng_seed=42,
    )
    print()
    print("=" * 70)
    print(f"accepted   :  {sum(1 for h in report['history'] if h['accepted'])}/{report['n_iters']}")
    print(f"violations :  {report['n_violations']}")
    print(f"final seed_weights (top 3):")
    for n, w in sorted(report["final_seed_weights"].items(), key=lambda kv: -kv[1])[:3]:
        print(f"  {n[:55]:55} → {w:.2f}")
    print(f"final op_weights:")
    for n, w in sorted(report["final_op_weights"].items(), key=lambda kv: -kv[1]):
        print(f"  {n:15} → {w:.2f}")
    print()
    print(f"完整报告 -> {out_root}/{{spec.json, seeds.json, fuzz/fuzz_report.{{json,md}}}}")
    return report


if __name__ == "__main__":
    sut = sys.argv[1] if len(sys.argv) > 1 else "sut1"
    n_seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    max_iters = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    enable_c = os.getenv("AUTO_TESTER_ORACLE_C", "0") == "1"

    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置。先 `source scripts/activate_sii.sh`")
        sys.exit(1)
    if os.environ.get("AUTO_TESTER_MODE", "mock").lower() == "real" \
            and not os.getenv("TARGET_LLM_API_KEY"):
        print("ERROR: AUTO_TESTER_MODE=real 需要 TARGET_LLM_API_KEY。先 `source scripts/activate_sii.sh`")
        sys.exit(1)

    run_e2e_pipeline(sut, n_seeds=n_seeds, max_iters=max_iters,
              enable_oracle_c=enable_c)
