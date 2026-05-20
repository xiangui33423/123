# Test Report

- cases run: **1**
- violations: **16** (coordination=12, output_schema=1, shim_trigger=3)
- aggregate score: **0.300**

## Cases
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · ok=True · duration=0.21s · replies=6 · tools=4 (err 0) · excs=0

## Violations
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: unterminated string literal (detected at line 1) @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'planner', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 0}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'programmer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'reviewer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'reviewer', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 6, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-CONC/tool_race` (H/framework, conf=0.6) — {'tool': 'write_settled_plan', 'callers': ['planner', 'reviewer'], 'ts_delta': -0.0013, 'note': '同 tool 极短时窗内不同 agent 调用, 疑似并发竞争'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['planner', 'programmer'], 'ts_delta': 0.0023, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['programmer', 'reviewer'], 'ts_delta': 0.0026, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_missing_max_auto_reply_infinite_loop_temp_model** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}

## Coverage
```json
{
  "agent": {
    "covered": [
      "planner",
      "programmer",
      "reviewer"
    ],
    "missed": [
      "manager"
    ],
    "ratio": 0.75
  },
  "transition": {
    "covered": [
      [
        "planner",
        "programmer"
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
        "script_v1 SyntaxError: unterminated string literal (detected at line 1) @ line 1"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-CONC",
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
      "C-INV",
      "C-LL",
      "C-RES",
      "C-TMU"
    ],
    "total": 13,
    "ratio": 0.38461538461538464
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [
      [
        "planner",
        "programmer"
      ],
      [
        "programmer",
        "reviewer"
      ]
    ],
    "count": 2
  }
}
```