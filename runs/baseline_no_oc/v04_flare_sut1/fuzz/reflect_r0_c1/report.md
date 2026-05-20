# Test Report

- cases run: **1**
- violations: **2** (coordination=1, exception=1)
- aggregate score: **0.024**

## Cases
- **reflect_r0_c1** · ok=False · duration=0.00s · replies=0 · tools=0 (err 0) · excs=0 · ❗ TypeError: string indices must be integers

## Violations
- **reflect_r0_c1** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['write_settled_plan', 'write_latest_iteration'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **reflect_r0_c1** · `case_uncaught_exception` (H/unknown, conf=1.0) — {'type': 'TypeError: string indices must be integers'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [
      "manager",
      "planner",
      "programmer",
      "reviewer"
    ],
    "ratio": 0.0
  },
  "transition": {
    "covered": [],
    "missed": [
      [
        "manager",
        "planner"
      ],
      [
        "manager",
        "programmer"
      ],
      [
        "manager",
        "reviewer"
      ],
      [
        "planner",
        "manager"
      ]
    ],
    "ratio": 0.0
  },
  "tool": {
    "covered": [],
    "missed": [
      "write_latest_iteration",
      "write_settled_plan"
    ],
    "ratio": 0.0
  },
  "tool_param_buckets": {},
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 6,
    "rules_checked": 0,
    "violated_rules": [],
    "n_violations": 0,
    "violation_kinds_ratio": 0.0,
    "violations": {}
  },
  "fault_class": {
    "covered": [
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-LL",
      "C-ORD",
      "C-RD"
    ],
    "total": 9,
    "ratio": 0.1111111111111111
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [],
    "count": 0
  }
}
```