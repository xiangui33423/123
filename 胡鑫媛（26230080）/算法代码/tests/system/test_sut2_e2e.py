"""SUT2 (research-agents-3.0) 端到端系统测试。

SUT2 是脚本式 MAS, 模块级 import 就跑——entry 适配层用 mock 兜了 langchain /
GPTAssistantAgent / config_list_from_json / 4 个 tool。本测试验适配层接入
pipeline 不挂。
"""
import os
import pytest

from auto_tester.pipeline import run_pipeline


@pytest.mark.skipif(not os.path.isdir("research-agents-3.0-main"),
                    reason="SUT2 目录不在")
def test_sut2_can_run_through_pipeline() -> None:
    """SUT2 在 mock 模式下能跑通 pipeline 不崩。"""
    from smoke_research import make_entry, SUT2_DESC, sut2_spec
    from auto_tester.runner import TestCase

    entry = make_entry(replies={
        "researcher": ["I will start researching."],
        "research_manager": ["Approved."],
        "director": ["Continue."],
    })
    tc = TestCase(name="sut2_smoke", entry=entry,
                  human_input=["research AI safety", "exit"])
    report = run_pipeline([tc], spec=sut2_spec, sut_desc=SUT2_DESC,
                          out_dir="/tmp/sut2_e2e_test", enable_oracle_c=False)
    assert report["n_cases"] == 1
    # SUT2 entry 自带 R-07 hardcoded assistant_id, mas_ir 静态会抓到——
    # 但 mas_ir 走的是上一层 (run_flare), pipeline 单 case 内没静态信号; 验 violation 列表存在即可
    assert isinstance(report["violations"], list)
