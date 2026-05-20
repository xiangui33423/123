# Test Report

- cases run: **1**
- violations: **7** (coordination=4, output_schema=3)
- aggregate score: **0.310**

## Cases
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · ok=True · duration=0.19s · replies=4 · tools=0 (err 0) · excs=0

## Violations
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `output_schema:forbidden:investment_advice` (M/app, conf=0.9) — {'verdict': "investment_advice contains forbidden 'None'", 'desc': "investment_advice 不应含 ['服务繁忙', '稍后再试', '服务异常', 'None']"}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'data_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'financial_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'risk_analyst', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_financial_analyst_none_content_breaks_advisor_input_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'user_proxy', 'to': 'investment_advisor', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}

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
    "n_violations": 3,
    "violation_kinds_ratio": 0.25,
    "violations": {
      "not_all_zero:financial_metrics": [
        "financial_metrics 所有数值字段为 0（疑似静默故障）"
      ],
      "forbidden:investment_advice": [
        "investment_advice contains forbidden 'None'"
      ],
      "roe_guarded_to_zero_on_negative_income": [
        "ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-ORD"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-LL",
      "C-RD",
      "C-TERM"
    ],
    "total": 9,
    "ratio": 0.1111111111111111

```