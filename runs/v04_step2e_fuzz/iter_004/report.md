# Test Report

- cases run: **1**
- violations: **4** (output_schema=1, shim_trigger=3)
- aggregate score: **0.540**

## Cases
- **fault_planner_calls_write_settled_plan_without_approval_temp** · ok=True · duration=0.21s · replies=0 · tools=1 (err 0) · excs=0

## Violations
- **fault_planner_calls_write_settled_plan_without_approval_temp** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_planner_calls_write_settled_plan_without_approval_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_calls_write_settled_plan_without_approval_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_planner_calls_write_settled_plan_without_approval_temp** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}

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
  "tool_param_buckets": {
    "write_settled_plan": 1
  },
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 5,
    "rules_checked": 5,
    "violated_rules": [
      "script_v1_no_undefined_names"
    ],
    "n_violations": 1,
    "violation_kinds_ratio": 0.2,
    "violations": {
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1"
      ]
    }
  }
}
```