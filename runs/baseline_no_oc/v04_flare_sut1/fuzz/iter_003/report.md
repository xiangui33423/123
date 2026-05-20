# Test Report

- cases run: **1**
- violations: **10** (coordination=6, output_schema=1, shim_trigger=3)
- aggregate score: **0.375**

## Cases
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · ok=True · duration=0.17s · replies=8 · tools=2 (err 0) · excs=0

## Violations
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': "script_v1 SyntaxError: invalid character '—' (U+2014) @ line 1", 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'planner', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 0}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-ORD/inverted_order` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'first_seen_from': 5, 'first_seen_to': 0}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-ORD/inverted_order` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'programmer', 'dep_type': 'initiate_chat', 'first_seen_from': 5, 'first_seen_to': 4}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'reviewer', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 8, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_programmer_not_code_fence_breaks_runnable_iteration_temp** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}

## Coverage
```json
{
  "agent": {
    "covered": [
      "manager",
      "planner",
      "programmer",
      "reviewer"
    ],
    "missed": [],
    "ratio": 1.0
  },
  "transition": {
    "covered": [
      [
        "manager",
        "programmer"
      ],
      [
        "planner",
        "programmer"
      ],
      [
        "programmer",
        "manager"
      ],
      [
        "programmer",
        "reviewer"
      ]
    ],
    "missed": [
      [
        "manager",
        "planner"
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
    "ratio": 0.25
  },
  "tool": {
    "covered": [
      "write_settled_plan"
    ],
    "missed": [
      "write_latest_iteration"
    ],
    "ratio": 0.5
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
    "rules_total": 6,
    "rules_checked": 6,
    "violated_rules": [
      "script_v1_no_undefined_names"
    ],
    "n_violations": 1,
    "violation_kinds_ratio": 0.16666666666666666,
    "violations": {
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid character '—' (U+2014) @ line 1"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-DUP",
      "C-ORD",
      "C-RD",
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-HS",
      "C-LL"
    ],
    "total": 9,
    "ratio": 0.4444444444444444
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [
      [
        "planner",
        "programmer"
      ],
      [
        "programmer",
        "manager"
      ],
      [
        "programmer",
        "reviewer"
      ]
    ],
    "count": 3
  }
}
```