# Test Report

- cases run: **1**
- violations: **15** (coordination=6, oracle_a=2, output_schema=2, static_lint=5)
- aggregate score: **0.387**

## Cases
- **fault_investment_advisor_nontext_function_call_reply_temp** · ok=True · duration=1.01s · replies=6 · tools=4 (err 2) · excs=0

## Violations
- **fault_investment_advisor_nontext_function_call_reply_temp** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `no_silent_error` (M/app, conf=1.0) — {'func': 'finalize_investment_advice', 'err': 'Error: Function finalize_investment_advice not found.'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `no_silent_error` (M/app, conf=1.0) — {'func': 'finalize_investment_advice', 'err': 'Error: Function finalize_investment_advice not found.'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'investment_advisor', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 3}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'data_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'financial_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'risk_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'investment_advisor', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_investment_advisor_nontext_function_call_reply_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 6, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'data_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 189, 'msg': "AssistantAgent 'data_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'financial_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 205, 'msg': "AssistantAgent 'financial_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'risk_analyst', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 221, 'msg': "AssistantAgent 'risk_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'investment_advisor', 'kind': 'AssistantAgent', 'file': 'simple_autogen_system.py', 'line': 237, 'msg': "AssistantAgent 'investment_advisor' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'user_proxy', 'kind': 'UserProxyAgent', 'file': 'simple_autogen_system.py', 'line': 253, 'msg': "UserProxyAgent 'user_proxy' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-08'}

## Coverage
```json
{
  "agent": {
    "covered": [
      "data_analyst",
      "financial_analyst",
      "investment_advisor",
      "risk_analyst"
    ],
    "missed": [
      "user_proxy"
    ],
    "ratio": 0.8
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
    "missed": [
      [
        "data_analyst",
        "risk_analyst"
      ],
      [
        "financial_analyst",
        "investment_advisor"
      ],
      [
        "user_proxy",
        "data_analyst"
      ],
      [
        "user_proxy",
        "financial_analyst"
      ],
      [
        "user_proxy",
        "investment_advisor"
      ],
      [
        "user_proxy",
        "risk_analyst"
      ]
    ],
    "ratio": 0.25
  },
  "tool": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "tool_param_buckets": {
    "finalize_investment_advice": 1
  },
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
      "not_all_zero:financial_metrics",
      "roe_guarded_to_zero_on_negative_income"
    ],
    "n_violations": 2,
    "violation_kinds_ratio": 0.16666666666666666,
    "violations": {
      "not_all_zero:financial_metrics": [
        "financial_metrics 所有数值字段为 0（疑似静默故障）"
      ],
      "roe_guarded_to_zero_on_negative_income": [
        "ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-DUP",
      "C-ORD",
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-HS",
      "C-LL",
      "C-RD"
    ],
    "total": 9,
    "ratio": 0.3333333333333333
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [
      [
        "fin
```