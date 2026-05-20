# Test Report

- cases run: **1**
- violations: **21** (coordination=12, output_schema=1, shim_trigger=3, static_lint=5)
- aggregate score: **0.300**

## Cases
- **fault_missing_max_auto_reply_infinite_loop_temp** · ok=True · duration=1.14s · replies=6 · tools=4 (err 0) · excs=0

## Violations
- **fault_missing_max_auto_reply_infinite_loop_temp** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'planner', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 0}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'programmer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'reviewer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'reviewer', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 6, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-CONC/tool_race` (H/framework, conf=0.6) — {'tool': 'write_settled_plan', 'callers': ['planner', 'reviewer'], 'ts_delta': -0.001, 'note': '同 tool 极短时窗内不同 agent 调用, 疑似并发竞争'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['planner', 'programmer'], 'ts_delta': 0.0009, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['programmer', 'reviewer'], 'ts_delta': 0.0013, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_missing_max_auto_reply_infinite_loop_temp** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'manager', 'kind': 'UserProxyAgent', 'file': 'IterativeTools.py', 'line': 18, 'msg': "UserProxyAgent 'manager' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-08'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'planner', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 26, 'msg': "AssistantAgent 'planner' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'programmer', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 89, 'msg': "AssistantAgent 'programmer' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'reviewer', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 103, 'msg': "AssistantAgent 'reviewer' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:blocking_input_in_speaker_selector` (H/app, conf=1.0) — {'func': 'select_speaker', 'file': 'AndyTools.py', 'line': 74, 'msg': "函数 'select_speaker' 调 input() —— 在 speaker selection / register_reply hook 里阻塞会让 mock 模式失效、real 模式死锁。I-10 类。", 'bug_id_hint': 'I-10'}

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
        "script_v1 SyntaxError: invalid syntax @ line 1"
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