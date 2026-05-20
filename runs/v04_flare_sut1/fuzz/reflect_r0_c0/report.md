# Test Report

- cases run: **1**
- violations: **2** (coordination=1, exception=1)
- aggregate score: **0.017**

## Cases
- **reflect_case_0_unnamed** · ok=False · duration=0.00s · replies=0 · tools=0 (err 0) · excs=0 · ❗ AttributeError: 'list' object has no attribute 'get'

## Violations
- **reflect_case_0_unnamed** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['write_settled_plan', 'write_latest_iteration'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **reflect_case_0_unnamed** · `case_uncaught_exception` (H/unknown, conf=1.0) — {'type': "AttributeError: 'list' object has no attribute 'get'"}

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
      ],
      [
        "programmer",
        "manager"
      ],
      [
        "reviewer",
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
      "C-CONC",
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-INV",
      "C-LL",
      "C-ORD",
      "C-RD",
      "C-RES",
      "C-TMU"
    ],
    "total": 13,
    "ratio": 0.07692307692307693
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [],
    "count": 0
  }
}
```