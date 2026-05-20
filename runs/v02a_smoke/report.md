# Test Report (v0.2a)

- cases run: **3**
- violations: **3**
- aggregate score: **0.500**

## Cases
- **happy_path** · ok=True · duration=0.06s · replies=3 · tools=0 (err 0) · excs=0
- **tool_error** · ok=True · duration=0.00s · replies=0 · tools=1 (err 1) · excs=0
- **bad_args** · ok=True · duration=0.00s · replies=0 · tools=1 (err 1) · excs=0

## Violations
- **tool_error** · `no_silent_error` (M/app, conf=1.0) — {'func': 'buggy_tool', 'err': 'Error: x=-1 not allowed'}
- **bad_args** · `tool_args_parseable` (M/app-llm-fallback, conf=1.0) — {'func': 'safe_tool', 'raw_args': '{\'_raw_unparseable\': \'"{\\\\"x\\\\": 5"\'}'}
- **bad_args** · `no_silent_error` (M/app, conf=1.0) — {'func': 'safe_tool', 'err': "Error: Expecting ',' delimiter: line 1 column 8 (char 7)\n The argument must be in JSON format."}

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
        "alice",
        "bob"
      ],
      [
        "bob",
        "alice"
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
  "tool_param_buckets": {
    "buggy_tool": 1,
    "safe_tool": 1
  },
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 0,
    "rules_checked": 0,
    "violated_rules": [],
    "n_violations": 0,
    "violation_kinds_ratio": 0.0,
    "violations": {}
  }
}
```