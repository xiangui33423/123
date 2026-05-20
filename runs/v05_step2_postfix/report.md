# Test Report

- cases run: **3**
- violations: **15** (output_schema=9, shim_trigger=6)
- aggregate score: **0.570**

## Cases
- **happy_path_clock_app** · ok=True · duration=1.32s · replies=3 · tools=0 (err 0) · excs=0
- **fault_planner_no_function_call** · ok=True · duration=0.20s · replies=3 · tools=0 (err 0) · excs=0
- **fault_programmer_no_code_block** · ok=True · duration=0.19s · replies=2 · tools=0 (err 0) · excs=0

## Violations
- **happy_path_clock_app** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **happy_path_clock_app** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **happy_path_clock_app** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': "script_v1 引用未定义变量 ['iat']（疑似 fence 切片 bug）", 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **happy_path_clock_app** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **happy_path_clock_app** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_planner_no_function_call** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_planner_no_function_call** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_planner_no_function_call** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_planner_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_programmer_no_code_block** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_programmer_no_code_block** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_programmer_no_code_block** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_programmer_no_code_block** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_programmer_no_code_block** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}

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
        "planner",
        "programmer"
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
    "rules_total": 5,
    "rules_checked": 5,
    "violated_rules": [
      "non_empty:master_plan",
      "required:master_plan",
      "script_v1_no_undefined_names"
    ],
    "n_violations": 9,
    "violation_kinds_ratio": 0.6,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ],
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid syntax @ line 1",
        "script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1",
        "script_v1 引用未定义变量 ['iat']（疑似 fence 切片 bug）"
      ]
    }
  }
}
```