"""v0.2b · part 3 smoke: 在 SUT 3 (financial/simple_autogen) 上跑 happy path。

验证 v0.2a/b 的 pipeline 能泛化到第二个 SUT —— 看 sut_shim 在新 SUT 上
还能自动产多少 framework/app 候选，Oracle-A 命中什么。

被测系统：autogen-financial-analysis-main/simple_autogen/simple_autogen_system.py
入口：SimpleAutoGenSystem(api_key).analyze_stock(symbol)
内部：4 个 AssistantAgent (data/financial/risk/investment) + 1 UserProxyAgent
       (human_input_mode="NEVER")
mock：
- SimpleDataCollector.collect_stock_data 返回 fake dict（避开 yfinance 网络）
- 4 个 analyst 的 LLM
- user_proxy 不 mock (NEVER 模式自己跑)
"""
import contextlib
import os
import sys
import unittest.mock as mk

import pandas as pd

from auto_tester.config import for_target
from auto_tester.mock_llm import mock_llm
from auto_tester.sut_shim import compat_for_old_pyautogen
from auto_tester.runner import TestCase
from auto_tester.pipeline import run_pipeline
from auto_tester.coverage import TargetSpec, OutputSchemaRule


@contextlib.contextmanager
def _mock_llm_if_mock_mode(mode: str, replies: dict):
    if mode == "mock":
        with mock_llm(replies, fallback="(no more)"):
            yield
    else:
        yield


SUT_DIR = "autogen-financial-analysis-main/simple_autogen"


def _fake_yf_data():
    """SimpleDataCollector.collect_stock_data 的 fake 返回，schema 跟真实结构对得上。
    financials/balance_sheet 故意 empty —— SUT 3 的 calculate_basic_metrics 会
    跳过计算 → metrics 全 0 → 这是 F-04 的征兆（"静默错误"），看 oracle 抓不抓得到。"""
    return {
        "symbol": "AAPL",
        "price_data": pd.DataFrame({"Close": [150.0 + i * 0.5 for i in range(60)]}),
        "financials": pd.DataFrame(),       # empty → 触发 F-04 路径
        "balance_sheet": pd.DataFrame(),
        "info": {"longName": "Apple Inc.", "sector": "Technology"},
        "collection_time": "2026-05-19T00:00:00",
    }


def _make_entry(replies: dict, mode: str | None = None):
    """mode: 'mock' | 'real'。默认读 AUTO_TESTER_MODE 环境变量；缺省 'mock'。
    real 模式跳过 mock_llm、直接覆盖 SimpleAutoGenSystem.llm_config 为 for_target() V4-Flash。
    fake yfinance data 在两种模式都注入（避免网络 + 触发 F-04 路径）。"""
    mode = (mode or os.environ.get("AUTO_TESTER_MODE", "mock")).lower()
    if mode not in ("mock", "real"):
        raise ValueError(f"AUTO_TESTER_MODE must be mock|real, got {mode!r}")

    def _entry():
        os.environ.setdefault("AUTOGEN_USE_DOCKER", "0")
        sys.path.insert(0, SUT_DIR)
        for mod in list(sys.modules):
            if mod.startswith("simple_autogen_system"):
                del sys.modules[mod]
        from simple_autogen_system import SimpleAutoGenSystem, SimpleDataCollector

        with compat_for_old_pyautogen(), \
             _mock_llm_if_mock_mode(mode, replies), \
             mk.patch.object(SimpleDataCollector, "collect_stock_data",
                             return_value=_fake_yf_data()):
            sys_instance = SimpleAutoGenSystem(openai_api_key="fake-key-for-test")
            if mode == "real":
                # 覆盖 SUT 内 hardcoded gpt-3.5-turbo 配置，让 4 个 analyst 真调 V4-Flash
                sys_instance.llm_config = for_target()
            result = sys_instance.analyze_stock("AAPL")
            import sys as _s
            _s.__stderr__.write(f"[result keys] {sorted(result.keys())}\n")
            if "error" in result:
                _s.__stderr__.write(f"[result error] {result['error']}\n")
            return result   # 返回给 runner，pipeline 对它跑 output_schema oracle
    return _entry


# 4 个 analyst 共用同一份 reply 列表；每个 chat 大致 1-2 个 round
_REPLY_LIST = ["analysis result placeholder for {} agent"] * 20

cases = [
    # ① happy + fake empty 财报 → 应触发 F-04 (not_all_zero 违规)
    TestCase(
        name="finance_happy_empty_data",
        entry=_make_entry({
            "data_analyst":       ["data analysis: ROE=0, ROA=0, all metrics zero"] * 20,
            "financial_analyst":  ["financial analysis: company looks healthy"] * 20,
            "risk_analyst":       ["risk analysis: moderate volatility"] * 20,
            "investment_advisor": ["recommendation: HOLD at target $200"] * 20,
        }),
        human_input=[],
    ),

    # ② F-13: 投资顾问返回模型繁忙错误，oracle 应抓 forbidden_substr
    TestCase(
        name="finance_llm_busy",
        entry=_make_entry({
            "data_analyst":       ["data analysis ok"] * 20,
            "financial_analyst":  ["financial analysis ok"] * 20,
            "risk_analyst":       ["risk analysis ok"] * 20,
            "investment_advisor": ["系统服务繁忙，请稍后再试"] * 20,
        }),
        human_input=[],
    ),

    # ③ F-13 变体：data_analyst 返空 → oracle 应抓 non_empty
    TestCase(
        name="finance_empty_data_analyst",
        entry=_make_entry({
            "data_analyst":       [""] * 20,
            "financial_analyst":  ["ok"] * 20,
            "risk_analyst":       ["ok"] * 20,
            "investment_advisor": ["HOLD"] * 20,
        }),
        human_input=[],
    ),
]


# 提到 module level：smoke_flare.py 端到端入口需要 import 这两个变量
# bugs_suspected 里 SUT 3 的关键候选 bug 对应的 schema 规则：
# - F-04: financials/balance_sheet KeyError 被 except 吞 → metrics 全 0
# - F-13: LLM 返 "服务繁忙" 等被注入下游 string
# - F-06: last_message().content 为 None → 字面 "None" 字符串污染
# - 数值字段：ROE/ROA 等理论上 [-200, 200]
sut3_spec = TargetSpec(output_schema=[
    OutputSchemaRule.required("symbol"),
    OutputSchemaRule.required("financial_metrics"),
    OutputSchemaRule.not_all_zero("financial_metrics"),     # F-04
    OutputSchemaRule.non_empty("data_analysis"),            # F-13
    OutputSchemaRule.non_empty("investment_advice"),        # F-13
    OutputSchemaRule.in_range("financial_metrics.roe", -200, 200),
    OutputSchemaRule.in_range("financial_metrics.roa", -200, 200),
    OutputSchemaRule.forbidden_substr("investment_advice",
        ["服务繁忙", "稍后再试", "服务异常", "None"]),
    OutputSchemaRule.forbidden_substr("data_analysis", ["服务繁忙", "None"]),
])

SUT3_DESC = (
    "SUT 3: autogen-financial-analysis simple_autogen —— 金融分析简化版多智能体。"
    "SimpleAutoGenSystem.analyze_stock(symbol) 入口，依次 initiate_chat 四个 "
    "AssistantAgent（data_analyst / financial_analyst / risk_analyst / "
    "investment_advisor），user_proxy 是 NEVER 模式。yfinance 网络层被 mock。"
)


if __name__ == "__main__":
    from auto_tester.mas_ir import build_mas_ir, run_all_passes
    from auto_tester.invariant_miner import mine_from_happy_cases
    _mode = os.getenv("AUTO_TESTER_MODE", "mock").lower()
    _out = "runs/v03_finance" if _mode == "mock" else "runs/v05_real_finance"
    print(f">>> v0.3 smoke: SUT 3 + output_schema oracle 接入 · mode={_mode}")
    _ir = build_mas_ir(SUT_DIR)
    _static = run_all_passes(_ir)
    print(f">>> MAS-IR: {len(_ir.agents)} agents, {len(_static)} static diagnostics")
    _happy = [c for c in cases if "happy" in c.name][:1]
    _invariants = mine_from_happy_cases(_happy, k=3) if _happy else []
    print(f">>> Daikon-lite: mined {len(_invariants)} invariants from {len(_happy)} happy × 3 runs")
    report = run_pipeline(cases, spec=sut3_spec, out_dir=_out,
                          static_diagnostics=_static,
                          mined_invariants=_invariants)
    print()
    print("=" * 60)
    print(f"cases run   : {report['n_cases']}")
    print(f"violations  : {report['n_violations']}")
    print()
    for cs in report["case_summary"]:
        s = cs["trace_summary"]
        marker = "✅" if cs["ok"] else "❌"
        print(f"  {marker} {cs['case']:25} ok={cs['ok']} dur={cs['duration_sec']}s "
              f"replies={s['n_replies']} tool_calls={s['n_tool_calls']} "
              f"excs={s['n_exceptions']}")
        if cs.get("exception"):
            print(f"     ❗ {cs['exception'][:200]}")
    print()
    print("VIOLATIONS:")
    for v in report["violations"]:
        print(f"  · {v['case']:20} · {v['rule']:50} "
              f"({v['severity']}/{v['category']}, conf={v['confidence']})")
    print(f"\nfull report -> {_out}/{{report.json, report.md}}")
