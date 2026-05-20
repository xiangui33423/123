# Test Report

- cases run: **1**
- violations: **14** (coordination=7, output_schema=2, static_lint=5)
- aggregate score: **0.275**

## Cases
- **fault_bad_schema_long_reply_loop_temp** · ok=True · duration=1.56s · replies=4 · tools=0 (err 0) · excs=0

## Violations
- **fault_bad_schema_long_reply_loop_temp** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **fault_bad_schema_long_reply_loop_temp** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **fault_bad_schema_long_reply_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'data_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_bad_schema_long_reply_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'financial_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_bad_schema_long_reply_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'risk_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_bad_schema_long_reply_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'investment_advisor', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_bad_schema_long_reply_loop_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['data_analyst', 'financial_analyst'], 'ts_delta': 0.001, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_bad_schema_long_reply_loop_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['financial_analyst', 'risk_analyst'], 'ts_delta': 0.0008, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_bad_schema_long_reply_loop_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['risk_analyst', 'investment_advisor'], 'ts_delta': 0.0008, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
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
    "ratio": 0.0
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
      "C-CONC",
      "C-ORD"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-INV",
      "C-LL",
      "C-RD",
      "C-RES",
      "C-TERM",
      "C-TMU"
    ],
    "total": 13,
    "ratio": 0.15384615384615385
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [
      [
        "data_analyst",
        "financial_analyst"
      ],
      [
        "financial_analyst",
        "risk_analyst"
      ]
```