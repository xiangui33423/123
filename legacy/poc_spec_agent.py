"""PoC: 在 SUT 1 跑 Spec Agent，看 V4-Pro 输出的 SpecJSON 长什么样。

用法：
    source scripts/activate_sii.sh
    .venv/bin/python poc_spec_agent.py [sut_root]

默认在 AutoGen_IterativeCoding-main/ 上跑。
"""
from __future__ import annotations

import json
import os
import sys

from auto_tester.spec_agent import analyze_spec, load_sut_files


SUT_DESCS = {
    "AutoGen_IterativeCoding-main": (
        "SUT 1: AutoGen_IterativeCoding —— 迭代式代码生成多智能体系统。"
        "user_proxy + planner + programmer + commenter，planner 出 master_plan 写盘后"
        "programmer 写脚本、commenter 加注释，多轮迭代。human_input_mode=ALWAYS。"
    ),
    "autogen-financial-analysis-main/simple_autogen": (
        "SUT 3: simple_autogen —— 金融分析简化版。data_analyst / "
        "financial_analyst / risk_analyst / investment_advisor 四个 agent 串行 "
        "initiate_chat 跑分析报告。"
    ),
}


def main(sut_root: str = "AutoGen_IterativeCoding-main") -> None:
    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置。先 `source scripts/activate_sii.sh`")
        sys.exit(1)

    sut_desc = SUT_DESCS.get(sut_root, f"SUT at {sut_root} (no preset desc)")
    files = load_sut_files(sut_root)
    total = sum(len(v) for v in files.values())
    print(f"=== Spec Agent PoC on {sut_root} ===")
    print(f"读到 {len(files)} 个文件 / 总 {total:,} chars\n")
    for p in sorted(files.keys()):
        print(f"  · {p:60} {len(files[p]):>6} chars")
    print()

    print("调 V4-Pro 跑三步 CoT spec 分析 ...\n")
    spec = analyze_spec(sut_desc, files)
    print("=== SpecJSON ===\n")
    print(json.dumps(spec, ensure_ascii=False, indent=2))

    # 写盘以便 step 2b case_generator 直接读
    out = f"runs/spec_{sut_root.replace('/', '_').replace('-main', '')}.json"
    os.makedirs("runs", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print(f"\nspec 已写到 {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
