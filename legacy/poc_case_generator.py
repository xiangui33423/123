"""PoC: 跑 Case Generator + 通用 entry_factory，看 V4-Pro 产的 case 长什么样，
把它接进 pipeline 看实际跑出来的结果对比手写 smoke_iter 4 case。

用法：
    source scripts/activate_sii.sh
    .venv/bin/python poc_spec_agent.py                  # 先确保 runs/spec_*.json 在
    .venv/bin/python poc_case_generator.py [n_cases=5]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from auto_tester.case_generator import (
    generate_cases, case_config_to_test_case
)
from auto_tester.pipeline import run_pipeline
from auto_tester.coverage import TargetSpec, OutputSchemaRule

# 复用 smoke_iter 里的 SUT 1 entry maker
from smoke_iter import _make_entry, SUT1_DESC, sut1_spec  # type: ignore


def sut1_entry_factory(cfg: dict):
    """SUT 1 适配器：拿 case_generator 产的 mock_llm_replies dict 构造 entry。"""
    return _make_entry(cfg.get("mock_llm_replies", {}))


def main(n_cases: int = 5) -> None:
    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置")
        sys.exit(1)

    spec_path = Path("runs/spec_AutoGen_IterativeCoding.json")
    if not spec_path.exists():
        print(f"ERROR: {spec_path} 不存在，先跑 poc_spec_agent.py")
        sys.exit(1)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    print(f"=== Case Generator PoC: SUT 1 × n={n_cases} ===\n")
    print("调 V4-Pro 产 case ...\n")
    cfgs = generate_cases(SUT1_DESC, spec, n_cases=n_cases)
    print(f"V4-Pro 返 {len(cfgs)} 个 case：\n")
    for c in cfgs:
        print(f"  · [{c.get('mutation_type','?')}/{c.get('expected_violation_category','?')}] "
              f"{c['name']}  ← {c.get('task_desc','')[:70]}")
    print()

    # 写盘备查
    Path("runs").mkdir(exist_ok=True)
    Path("runs/generated_cases_sut1.json").write_text(
        json.dumps(cfgs, ensure_ascii=False, indent=2), encoding="utf-8")
    print("生成的 case dict → runs/generated_cases_sut1.json\n")

    # 转 TestCase 列表
    test_cases = [case_config_to_test_case(c, sut1_entry_factory) for c in cfgs]
    print("跑 pipeline (oracle_a + output_schema + shim + oracle_c)...\n")

    enable_c = os.getenv("AUTO_TESTER_ORACLE_C", "1") == "1"
    report = run_pipeline(test_cases, spec=sut1_spec,
                          out_dir="runs/v04_step2b_generated",
                          enable_oracle_c=enable_c,
                          sut_desc=SUT1_DESC)
    print("=" * 60)
    print(f"cases run     : {report['n_cases']}")
    print(f"violations    : {report['n_violations']}  by_source={report['by_source']}")
    for cs in report["case_summary"]:
        s = cs["trace_summary"]
        marker = "✅" if cs["ok"] else "❌"
        print(f"  {marker} {cs['case']:32} ok={cs['ok']} dur={cs['duration_sec']}s "
              f"replies={s['n_replies']} tool_calls={s['n_tool_calls']} "
              f"excs={s['n_exceptions']}")
    print()
    print(f"full report -> runs/v04_step2b_generated/{{report.json, report.md}}")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    main(n_cases=n)
