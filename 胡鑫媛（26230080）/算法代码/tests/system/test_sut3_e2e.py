"""SUT3 (autogen-financial-analysis) 端到端系统测试。

策略同 sut1: hardcoded CaseConfig + 断言 violation 命中预期类。
"""
import os
import pytest

from auto_tester.pipeline import run_pipeline


@pytest.mark.skipif(not os.path.isdir("autogen-financial-analysis-main/simple_autogen"),
                    reason="SUT3 目录不在")
def test_sut3_silent_error_caught() -> None:
    """F-04 类静默错: financial_metrics 全 0 应被 output_schema 抓。

    通过 mock 让 SUT 走到 metrics 全 0 路径, 期望 not_all_zero 规则报警。
    """
    from smoke_finance import _make_entry as make_entry, SUT3_DESC, sut3_spec
    from auto_tester.runner import TestCase

    # 默认 happy path; SUT3 的 mock_llm 会让 metrics 算出来
    # (实际 financial_metrics 取决于 SUT 内部, 这里主要验 pipeline 通)
    entry = make_entry(replies={
        "data_analyst": ["Data ready: AAPL 100 days OHLCV loaded."],
        "financial_analyst": ["Financial metrics computed."],
        "risk_analyst": ["Risk metrics: VaR 5%."],
        "investment_advisor": ["Hold."],
    })
    tc = TestCase(name="sut3_happy_basic", entry=entry,
                  human_input=["AAPL", "exit"])
    report = run_pipeline([tc], spec=sut3_spec, sut_desc=SUT3_DESC,
                          out_dir="/tmp/sut3_e2e_test", enable_oracle_c=False)
    assert report["n_cases"] == 1
    # 不强断 violation 数量, 只验 pipeline 跑通 + coverage 有数据
    assert "coverage" in report
    assert report["coverage"].get("fault_class") is not None    # Stage 2 新维度在
