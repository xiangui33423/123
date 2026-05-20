# Test Report

- cases run: **3**
- violations: **3** (output_schema=3)
- aggregate score: **0.472**

## Cases
- **finance_happy_empty_data** · ok=True · duration=161.72s · replies=0 · tools=0 (err 0) · excs=0
- **finance_llm_busy** · ok=True · duration=192.09s · replies=0 · tools=0 (err 0) · excs=0
- **finance_empty_data_analyst** · ok=True · duration=179.43s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **finance_happy_empty_data** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_llm_busy** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}
- **finance_empty_data_analyst** · `output_schema:not_all_zero:financial_metrics` (M/app, conf=0.9) — {'verdict': 'financial_metrics 所有数值字段为 0（疑似静默故障）', 'desc': 'financial_metrics 非全零'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "transition": {
    "covered": [],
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
    "rules_total": 9,
    "rules_checked": 9,
    "violated_rules": [
      "not_all_zero:financial_metrics"
    ],
    "n_violations": 3,
    "violation_kinds_ratio": 0.1111111111111111,
    "violations": {
      "not_all_zero:financial_metrics": [
        "financial_metrics 所有数值字段为 0（疑似静默故障）"
      ]
    }
  }
}
```