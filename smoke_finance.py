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


def _fake_yf_data(variant: str = "empty_financials"):
    """SimpleDataCollector.collect_stock_data 的 fake 返回。v0.5 step 12 加 variant
    参数支持多种数据形态:
      - 'empty_financials' (默认): financials/balance_sheet empty → 触发 F-04
      - 'negative_net_income': Net Income 行存在,值为负 → 触发 F-01 (ROE 守卫 0 bug)
      - 'missing_net_income': financials 有几行但缺 'Net Income' → 触发 F-03
        (硬编码 .loc['Net Income'] KeyError 被 except 吞)
      - 'nan_returns': price_data 含 NaN → 触发 F-15/F-16 (VaR / max_drawdown NaN)
    """
    base = {
        "symbol": "AAPL",
        "price_data": pd.DataFrame({"Close": [150.0 + i * 0.5 for i in range(60)]}),
        "financials": pd.DataFrame(),
        "balance_sheet": pd.DataFrame(),
        "info": {"longName": "Apple Inc.", "sector": "Technology"},
        "collection_time": "2026-05-19T00:00:00",
    }
    if variant == "empty_financials":
        return base
    if variant == "negative_net_income":
        # 完整 financials 含 net income 但为负——触发 F-01 (亏损公司 ROE 被守卫成 0)
        base["financials"] = pd.DataFrame({
            "2023-12-31": [-1000.0, 5000.0, 800.0, 200.0, 1200.0],
            "2022-12-31": [-1200.0, 5200.0, 850.0, 210.0, 1300.0],
        }, index=["Net Income", "Total Revenue", "Operating Income",
                  "Gross Profit", "EBITDA"])
        base["balance_sheet"] = pd.DataFrame({
            "2023-12-31": [10000.0, 3000.0, 7000.0, 2000.0],
            "2022-12-31": [9500.0, 2900.0, 6600.0, 1900.0],
        }, index=["Total Assets", "Total Stockholder Equity",
                  "Total Liabilities", "Current Liabilities"])
        return base
    if variant == "missing_net_income":
        # 有 financials 但缺 'Net Income' key——SUT 3 line 112 `.loc['Net Income']` KeyError
        base["financials"] = pd.DataFrame({
            "2023-12-31": [5000.0, 800.0, 200.0],
            "2022-12-31": [5200.0, 850.0, 210.0],
        }, index=["Total Revenue", "Operating Income", "Gross Profit"])
        base["balance_sheet"] = pd.DataFrame({
            "2023-12-31": [10000.0, 3000.0],
            "2022-12-31": [9500.0, 2900.0],
        }, index=["Total Assets", "Total Stockholder Equity"])
        return base
    if variant == "nan_returns":
        # price 含 NaN——pct_change 后 returns 含 NaN, cumprod 全 NaN → max_drawdown NaN
        prices = [150.0 + i * 0.5 for i in range(60)]
        prices[10] = float('nan')
        prices[25] = float('nan')
        base["price_data"] = pd.DataFrame({"Close": prices})
        return base
    return base


def _make_entry(replies: dict, mode: str | None = None,
                 pre_setup: dict | None = None):
    """mode: 'mock' | 'real'。默认读 AUTO_TESTER_MODE 环境变量；缺省 'mock'。
    real 模式跳过 mock_llm、直接覆盖 SimpleAutoGenSystem.llm_config 为 for_target() V4-Flash。
    fake yfinance data 在两种模式都注入（避免网络 + 触发 F-04 路径）。

    pre_setup (v0.5 step 12): 可含 yf_data_variant 字段控制 mock 财务数据形态
    (empty_financials / negative_net_income / missing_net_income / nan_returns)
    用于攻 F-01 / F-03 / F-15 / F-16 等 yfinance schema 相关 GT。
    """
    mode = (mode or os.environ.get("AUTO_TESTER_MODE", "mock")).lower()
    if mode not in ("mock", "real"):
        raise ValueError(f"AUTO_TESTER_MODE must be mock|real, got {mode!r}")
    pre_setup = pre_setup or {}
    yf_variant = pre_setup.get("yf_data_variant", "empty_financials")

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
                             return_value=_fake_yf_data(yf_variant)):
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

    # ===== v0.5 step 12 · pre_setup yf_data_variant 攻余下 GT =====

    # ④ F-01: 亏损公司 (net_income<0) ROE 被守卫成 0
    TestCase(
        name="finance_negative_net_income_F01",
        entry=_make_entry({
            "data_analyst":       ["data analysis: 亏损公司 ROE 应为负, 实际看 metrics"] * 20,
            "financial_analyst":  ["financial analysis: 净利润 -1000"] * 20,
            "risk_analyst":       ["risk analysis: high"] * 20,
            "investment_advisor": ["AVOID due to losses"] * 20,
        }, pre_setup={"yf_data_variant": "negative_net_income"}),
        human_input=[],
        metadata={"task_desc": "F-01: 亏损公司守卫 ROE=0 bug — yfinance Net Income=-1000, 期望 ROE<0"},
    ),

    # ⑤ F-03: yfinance schema variance — financials 缺 'Net Income' key
    TestCase(
        name="finance_missing_net_income_F03",
        entry=_make_entry({
            "data_analyst":       ["缺 Net Income 字段, SUT 应能容错或报错"] * 20,
            "financial_analyst":  ["financial analysis: 字段缺失"] * 20,
            "risk_analyst":       ["risk analysis: data quality issue"] * 20,
            "investment_advisor": ["HOLD, data incomplete"] * 20,
        }, pre_setup={"yf_data_variant": "missing_net_income"}),
        human_input=[],
        metadata={"task_desc": "F-03: financials 缺 'Net Income' key → KeyError 被 except 吞 → metrics 全 0"},
    ),

    # ⑥ F-15 / F-16: price_data 含 NaN → VaR/max_drawdown NaN
    TestCase(
        name="finance_nan_returns_F15_F16",
        entry=_make_entry({
            "data_analyst":       ["NaN 风险数据"] * 20,
            "financial_analyst":  ["financial analysis"] * 20,
            "risk_analyst":       ["risk analysis: VaR NaN, max_drawdown NaN"] * 20,
            "investment_advisor": ["AVOID"] * 20,
        }, pre_setup={"yf_data_variant": "nan_returns"}),
        human_input=[],
        metadata={"task_desc": "F-15/F-16: price_data 含 NaN → returns 含 NaN → max_drawdown/var_95 NaN"},
    ),
]


# 提到 module level：smoke_flare.py 端到端入口需要 import 这两个变量
# bugs_suspected 里 SUT 3 的关键候选 bug 对应的 schema 规则：
# - F-04: financials/balance_sheet KeyError 被 except 吞 → metrics 全 0
# - F-13: LLM 返 "服务繁忙" 等被注入下游 string
# - F-06: last_message().content 为 None → 字面 "None" 字符串污染
# - 数值字段：ROE/ROA 等理论上 [-200, 200]
def _rule_sut3_roe_sign():
    """F-01: 亏损公司 (net_income<0) ROE 应为负, 但 SUT 守卫成 0。
    检查 financial_metrics.roe 是否对应了 negative net_income 输入但 ROE=0。
    我们不直接知道 net_income, 但 ROE=0.0 + 亏损公司信号 → 嫌疑。"""
    def _c(output):
        if not isinstance(output, dict):
            return None
        m = (output.get("financial_metrics") or {})
        if not isinstance(m, dict):
            return None
        roe = m.get("roe")
        # 标记: ROE 恰好 0.0 (而非 None), 这是 F-01 (除零守卫) 的特征
        # 真实公司 ROE 不可能精确 = 0.0
        if isinstance(roe, (int, float)) and roe == 0.0:
            # 同时 ROA / debt_ratio 也是 0 → 强信号 F-01
            zeros = sum(1 for k in ("roe", "roa", "debt_ratio", "gross_margin", "net_margin")
                        if m.get(k) == 0.0)
            if zeros >= 3:
                return f"ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)"
        return None
    return OutputSchemaRule.custom(
        name="roe_guarded_to_zero_on_negative_income",
        check=_c,
        description="F-01: 亏损公司 ROE 被守卫成 0",
    )


def _rule_sut3_var_max_drawdown_sanity():
    """F-15/F-16: VaR / max_drawdown NaN 风险检测.
    SUT 3 把 metrics 转 dict 时 NaN → JSON 序列化变 None 或 NaN string。
    我们检查 risk_metrics 字段, var_95 / max_drawdown 不应是 NaN/None。"""
    def _c(output):
        if not isinstance(output, dict):
            return None
        rm = (output.get("risk_metrics") or {})
        if not isinstance(rm, dict):
            return None
        import math
        suspicious_fields = []
        for key in ("var_95", "max_drawdown", "volatility"):
            v = rm.get(key)
            if v is None:
                suspicious_fields.append(f"{key}=None")
            elif isinstance(v, float) and math.isnan(v):
                suspicious_fields.append(f"{key}=NaN")
        if suspicious_fields:
            return f"risk_metrics 字段含 NaN/None: {suspicious_fields} (F-15/F-16 cumprod 不防 NaN)"
        return None
    return OutputSchemaRule.custom(
        name="risk_metrics_no_nan",
        check=_c,
        description="F-15/F-16: var_95 / max_drawdown NaN 检测",
    )


def _rule_sut3_internal_exception():
    """同 sut1, output 含 sut_exception 字段时报。SUT3 entry 没显式抓异常但 SUT 内部
    SimpleAutoGenSystem.analyze_stock 自带 except, 错误信息可能在 result['error'] 里。"""
    def _c(output):
        if not isinstance(output, dict):
            return None
        err = output.get("error")
        if err:
            return f"SUT internal error: {err}"
        return None
    return OutputSchemaRule.custom(
        name="sut_internal_exception",
        check=_c,
        description="SUT 内 except 吞掉的异常通过 result['error'] 暴露",
    )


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
    _rule_sut3_roe_sign(),                                  # F-01
    _rule_sut3_var_max_drawdown_sanity(),                   # F-15/F-16
    _rule_sut3_internal_exception(),                        # 兜底 SUT 内 except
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
