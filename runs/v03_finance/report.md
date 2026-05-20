# Test Report

- cases run: **6**
- violations: **39** (daikon=20, oracle_a=1, output_schema=13, static_lint=5)
- aggregate score: **0.500**

## Cases
- **finance_happy_empty_data** · ok=True · duration=0.20s · replies=4 · tools=0 (err 0) · excs=0
- **finance_llm_busy** · ok=True · duration=0.19s · replies=4 · tools=0 (err 0) · excs=0
- **finance_empty_data_analyst** · ok=True · duration=0.28s · replies=4 · tools=0 (err 0) · excs=0
- **finance_negative_net_income_F01** · ok=True · duration=0.19s · replies=4 · tools=0 (err 0) · excs=0
- **finance_missing_net_income_F03** · ok=True · duration=0.22s · replies=4 · tools=0 (err 0) · excs=0
- **finance_nan_returns_F15_F16** · ok=True · duration=0.21s · replies=4 · tools=0 (err 0) · excs=0

## Violations
- **finance_happy_empty_data** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_happy_empty_data** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_llm_busy** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_llm_busy** · `output_schema:forbidden:investment_advice` (M/app, conf=0.9) — {'verdict': "investment_advice contains forbidden '服务繁忙'", 'desc': "investment_advice 不应含 ['服务繁忙', '稍后再试', '服务异常', 'None']"}
- **finance_llm_busy** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_llm_busy** · `daikon:eq(output.data_analysis.len)` (M/app, conf=0.9) — {'path': 'output.data_analysis.len', 'expected': 'eq=45', 'actual': 16}
- **finance_llm_busy** · `daikon:eq(output.financial_analysis.len)` (M/app, conf=0.9) — {'path': 'output.financial_analysis.len', 'expected': 'eq=41', 'actual': 21}
- **finance_llm_busy** · `daikon:eq(output.investment_advice.len)` (M/app, conf=0.9) — {'path': 'output.investment_advice.len', 'expected': 'eq=35', 'actual': 12}
- **finance_llm_busy** · `daikon:eq(output.risk_analysis.len)` (M/app, conf=0.9) — {'path': 'output.risk_analysis.len', 'expected': 'eq=34', 'actual': 16}
- **finance_empty_data_analyst** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_empty_data_analyst** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_empty_data_analyst** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'data_analyst', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **finance_empty_data_analyst** · `daikon:eq(output.data_analysis.len)` (M/app, conf=0.9) — {'path': 'output.data_analysis.len', 'expected': 'eq=45', 'actual': 298}
- **finance_empty_data_analyst** · `daikon:eq(output.financial_analysis.len)` (M/app, conf=0.9) — {'path': 'output.financial_analysis.len', 'expected': 'eq=41', 'actual': 2}
- **finance_empty_data_analyst** · `daikon:eq(output.investment_advice.len)` (M/app, conf=0.9) — {'path': 'output.investment_advice.len', 'expected': 'eq=35', 'actual': 4}
- **finance_empty_data_analyst** · `daikon:eq(output.risk_analysis.len)` (M/app, conf=0.9) — {'path': 'output.risk_analysis.len', 'expected': 'eq=34', 'actual': 2}
- **finance_negative_net_income_F01** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_negative_net_income_F01** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_negative_net_income_F01** · `daikon:eq(output.data_analysis.len)` (M/app, conf=0.9) — {'path': 'output.data_analysis.len', 'expected': 'eq=45', 'actual': 40}
- **finance_negative_net_income_F01** · `daikon:eq(output.financial_analysis.len)` (M/app, conf=0.9) — {'path': 'output.financial_analysis.len', 'expected': 'eq=41', 'actual': 29}
- **finance_negative_net_income_F01** · `daikon:eq(output.investment_advice.len)` (M/app, conf=0.9) — {'path': 'output.investment_advice.len', 'expected': 'eq=35', 'actual': 19}
- **finance_negative_net_income_F01** · `daikon:eq(output.risk_analysis.len)` (M/app, conf=0.9) — {'path': 'output.risk_analysis.len', 'expected': 'eq=34', 'actual': 19}
- **finance_missing_net_income_F03** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_missing_net_income_F03** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_missing_net_income_F03** · `daikon:eq(output.data_analysis.len)` (M/app, conf=0.9) — {'path': 'output.data_analysis.len', 'expected': 'eq=45', 'actual': 28}
- **finance_missing_net_income_F03** · `daikon:eq(output.financial_analysis.len)` (M/app, conf=0.9) — {'path': 'output.financial_analysis.len', 'expected': 'eq=41', 'actual': 24}
- **finance_missing_net_income_F03** · `daikon:eq(output.investment_advice.len)` (M/app, conf=0.9) — {'path': 'output.investment_advice.len', 'expected': 'eq=35', 'actual': 21}
- **finance_missing_net_income_F03** · `daikon:eq(output.risk_analysis.len)` (M/app, conf=0.9) — {'path': 'output.risk_analysis.len', 'expected': 'eq=34', 'actual': 33}
- **finance_nan_returns_F15_F16** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_nan_returns_F15_F16** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **finance_nan_returns_F15_F16** · `daikon:eq(output.data_analysis.len)` (M/app, conf=0.9) — {'path': 'output.data_analysis.len', 'expected': 'eq=45', 'actual': 8}
- **finance_nan_returns_F15_F16** · `daikon:eq(output.financial_analysis.len)` (M/app, conf=0.9) — {'path': 'output.financial_analysis.len', 'expected': 'eq=41', 'actual': 18}
- **finance_nan_returns_F15_F16** · `daikon:eq(output.investment_advice.len)` (M/app, conf=0.9) — {'path': 'output.investment_advice.len', 'expected': 'eq=35', 'actual': 5}
- **finance_nan_returns_F15_F16** · `daikon:eq(output.risk_analysis.len)` (M/app, conf=0.9) — {'path': 'output.risk_analysis.len', 'expected': 'eq=34', 'actual': 40}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'data_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 189, 'msg': "AssistantAgent 'data_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'financial_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 205, 'msg': "AssistantAgent 'financial_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'risk_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 221, 'msg': "AssistantAgent 'risk_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'investment_advisor', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 237, 'msg': "AssistantAgent 'investment_advisor' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'user_proxy', 'kind': 'UserProxyAgent', 'file': 'simple_autogen_system.py', 'line': 253, 'msg': "UserProxyAgent 'user_proxy' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-08'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "transition": {
    "covered": [
      [
        "data_analyst",
        "financial_analyst"
      ],
      [
        "financial_analyst",
        "risk_analyst"
      ],
      [
        "risk_analyst",
        "investment_advisor"
      ]
    ],
    "missed": [],
    "ratio": 1.0
  },
  "tool": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "tool_param_buckets": {},
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 12,
    "rules_checked": 12,
    "violated_rules": [
      "forbidden:investment_advice",
      "not_all_zero:financial_metrics",
      "roe_guarded_to_zero_on_negative_income"
    ],
    "n_violations": 13,
    "violation_kinds_ratio": 0.25,
    "violations": {
      "not_all_zero:financial_metrics": [
        "financial_metrics 所有数值字段为 0（疑似静默故障）"
      ],
      "roe_guarded_to_zero_on_negative_income": [
        "ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)"
      ],
      "forbidden:investment_advice": [
        "investment_advice contains forbidden '服务繁忙'"
      ]
    }
  }
}
```