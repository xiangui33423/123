# Test Report

- cases run: **1**
- violations: **6** (oracle_a=4, output_schema=2)
- aggregate score: **0.145**

## Cases
- **reflect_r0_c2** · ok=True · duration=0.20s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **reflect_r0_c2** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **reflect_r0_c2** · `output_schema:roe_guarded_to_zero_on_negative_income` (M/app, conf=0.9) — {'verdict': 'ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE)', 'desc': 'F-01: 亏损公司 ROE 被守卫成 0'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'data_analyst', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'financial_analyst', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'risk_analyst', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'investment_advisor', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [
      "data_analyst",
      "financial_analyst",
      "investment_advisor",
      "risk_analyst",
      "user_proxy"
    ],
    "ratio": 0.0
  },
  "transition": {
    "covered": [],
    "missed": [
      [
        "data_analyst",
        "financial_analyst"
      ],
      [
        "data_analyst",
        "risk_analyst"
      ],
      [
        "financial_analyst",
        "investment_advisor"
      ],
      [
        "risk_analyst",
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
    "covered": [],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-LL",
      "C-ORD",
      "C-RD",
      "C-TERM"
    ],
    "total": 9,
    "ratio": 0.0
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [],
    "count": 0
  }
}
```