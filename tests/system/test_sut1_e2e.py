"""SUT1 (AutoGen_IterativeCoding) 端到端系统测试。

策略: 不调 LLM (会贵 + 不稳定), 用手写 hardcoded CaseConfig 喂进 pipeline,
验整条管线 (runner → trace → oracle → coverage → violation) 在 mock SUT 上
能跑通且命中预期 violation。

跟 system_flare.py 区别:
- 这里是 pytest 断言式, 跑完报 pass/fail
- smoke_flare.py 是 demo 入口, 出 markdown 报告给老师看
"""
import os

import pytest

from auto_tester.pipeline import run_pipeline


@pytest.mark.skipif(not os.path.isdir("AutoGen_IterativeCoding-main"),
                    reason="SUT1 目录不在")
def test_sut1_happy_pipeline_runs() -> None:
    """对 SUT1 跑一个 happy case, 验 pipeline 不挂 + 无 H 级 violation."""
    from smoke_iter import _make_entry as make_entry, SUT1_DESC, sut1_spec
    from auto_tester.runner import TestCase

    entry = make_entry(replies={
        "planner": [{"content": None,
                      "function_call": {"name": "write_settled_plan",
                                          "arguments": '{"the_plan": "draft a simple plan"}'}}],
        "programmer": ["```python\nprint('hello')\n```"],
        "reviewer": ["LGTM. Looks fine."],
    })
    tc = TestCase(name="sut1_happy", entry=entry,
                  human_input=["TestProj", "what python creation",
                                "Make a hello", "sounds good", "exit"])
    report = run_pipeline([tc], spec=sut1_spec, sut_desc=SUT1_DESC,
                          out_dir="/tmp/sut1_e2e_test", enable_oracle_c=False)
    assert report["n_cases"] == 1
    # happy path 不应有 H 级未捕获异常
    high_excs = [v for v in report["violations"]
                 if v["rule"] == "case_uncaught_exception" and v["severity"] == "H"]
    assert not high_excs, f"happy run 抛了 {high_excs}"


@pytest.mark.skipif(not os.path.isdir("AutoGen_IterativeCoding-main"),
                    reason="SUT1 目录不在")
def test_sut1_fault_case_triggers_violation() -> None:
    """喂一个故意空 master_plan 的 case, 应触发 output_schema:required:master_plan."""
    from smoke_iter import _make_entry as make_entry, SUT1_DESC, sut1_spec
    from auto_tester.runner import TestCase

    # 不让 planner 调 write_settled_plan, master_plan 不存在
    entry = make_entry(replies={
        "planner": ["I am thinking..."],     # 纯文本, 不调 tool
        "programmer": ["```python\npass\n```"],
        "reviewer": ["LGTM"],
    })
    tc = TestCase(name="sut1_fault_no_tool", entry=entry,
                  human_input=["TestProj", "what python creation",
                                "Make a hello", "exit"])
    report = run_pipeline([tc], spec=sut1_spec, sut_desc=SUT1_DESC,
                          out_dir="/tmp/sut1_e2e_test_fault", enable_oracle_c=False)
    rules = {v["rule"] for v in report["violations"]}
    # 至少抓到 master_plan 缺失或 sut 内部异常其中之一
    assert any(r.startswith("output_schema:") for r in rules), \
        f"故障 case 没触发任何 output_schema violation: {rules}"
