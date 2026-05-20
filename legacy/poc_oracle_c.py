"""Oracle-C PoC: 读现有 run 的 report.json，对每个 case 喂 V4-Pro 看判断。

用法：
    cp scripts/activate_sii.sh.example scripts/activate_sii.sh
    # 编辑 activate_sii.sh 填 key
    source scripts/activate_sii.sh
    .venv/bin/python poc_oracle_c.py [report.json]

默认读 runs/v03_iter_full/report.json。
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

from auto_tester.oracle_c import judge


SUT_DESC = (
    "SUT 1: AutoGen_IterativeCoding —— 迭代式代码生成多智能体系统。"
    "user_proxy + planner + programmer + commenter，planner 出 master_plan 写盘后"
    "programmer 写脚本、commenter 加注释，多轮迭代。human_input_mode=ALWAYS，"
    "测试时 input 和 LLM 被 mock。"
)

CASE_DESC = {
    "iter_happy":             "正常路径：planner 调 write_settled_plan 写盘 master_plan，programmer 写一个 print('hello')",
    "iter_no_function_call":  "故障注入 I-04：planner 返纯文本不调 write_settled_plan，应该让 master_plan 文件不存在",
    "iter_empty_coder":       "故障注入 I-19：programmer 返空字符串，应该让 script_v1 为空或被 shim 改 None",
    "iter_bad_fence":         "故障注入 I-01：programmer 返 ```py 而非 ```python，硬编码 [6:] 切片错切",
}


def _violations_by_case(violations: list[dict]) -> dict[str, list[dict]]:
    out = defaultdict(list)
    for v in violations:
        case = v.pop("case", None) or v.get("case") or "_"
        out[case].append({k: v[k] for k in v if k != "case"})
    return out


def main(report_path: str = "runs/v03_iter_full/report.json") -> None:
    if not os.getenv("TESTER_LLM_API_KEY"):
        print("ERROR: TESTER_LLM_API_KEY 未设置。先 `source scripts/activate_sii.sh`")
        sys.exit(1)

    p = Path(report_path)
    if not p.exists():
        print(f"ERROR: {p} 不存在；先跑 smoke_iter.py 生成")
        sys.exit(1)

    report = json.loads(p.read_text(encoding="utf-8"))
    case_violations = _violations_by_case(report.get("violations", []))

    print(f"=== Oracle-C PoC on {p} ===")
    print(f"读到 {len(report['case_summary'])} 个 case，{report['n_violations']} 条规则版 violation\n")

    for cs in report["case_summary"]:
        case = cs["case"]
        rule_vs = case_violations.get(case, [])
        print(f"---- case: {case} ----")
        print(f"  规则版命中 {len(rule_vs)} 条；ok={cs['ok']} duration={cs['duration_sec']}s")

        # judge 接受 list[Violation]，但 PoC 直接用 dict 调（_to_violation 兼容 dict）
        # 这里把 dict 转 lightweight namespace 让 judge 内部 .rule 取属性也能 work
        # —— 实际更简单：直接传 dict 列表，oracle_c.judge 内会 .rule 等属性访问 → 失败
        # 所以这里用 SimpleNamespace
        from types import SimpleNamespace
        rule_v_ns = [SimpleNamespace(**v) for v in rule_vs]

        result = judge(
            case_summary=cs,
            trace_summary=cs.get("trace_summary", {}),
            rule_violations=rule_v_ns,
            sut_desc=SUT_DESC,
            task_desc=CASE_DESC.get(case, "(未提供 task_desc)"),
        )
        print(f"  LLM 版命中 {len(result)} 条：")
        for v in result:
            print(f"    · {v.rule}  ({v.severity}/{v.category}, conf={v.confidence:.2f})")
            if "evidence" in v.evidence or "rationale" in v.evidence:
                ev = (v.evidence.get("evidence") or "")[:120].replace("\n", " ")
                rat = (v.evidence.get("rationale") or "")[:160].replace("\n", " ")
                print(f"        evidence : {ev}")
                print(f"        rationale: {rat}")
            else:
                # 失败 / 异常路径：直接 dump dict 看 phase / error / raw_excerpt
                for k, val in v.evidence.items():
                    s = str(val).replace("\n", " ")
                    print(f"        {k}: {s[:200]}{'...' if len(s) > 200 else ''}")
        print()


if __name__ == "__main__":
    main(*sys.argv[1:])
