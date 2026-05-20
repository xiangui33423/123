# Test Report

- cases run: **1**
- violations: **10** (coordination=4, output_schema=4, shim_trigger=2)
- aggregate score: **0.211**

## Cases
- **fault_planner_no_function_call_temp** · ok=True · duration=0.28s · replies=4 · tools=0 (err 0) · excs=0

## Violations
- **fault_planner_no_function_call_temp** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_planner_no_function_call_temp** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_planner_no_function_call_temp** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_planner_no_function_call_temp** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **fault_planner_no_function_call_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_planner_no_function_call_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'programmer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_planner_no_function_call_temp** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['write_settled_plan', 'write_latest_iteration'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **fault_planner_no_function_call_temp** · `C-CONC/concurrent_reply` (M/framework, conf=0.6) — {'agents': ['planner', 'programmer'], 'ts_delta': 0.0012, 'note': '两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步'}
- **fault_planner_no_function_call_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_no_function_call_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}

## Coverage
```json
{
  "agent": {
    "covered": [
      "planner",
      "programmer"
    ],
    "missed": [
      "manager",
      "reviewer"
    ],
    "ratio": 0.5
  },
  "transition": {
    "covered": [
      [
        "planner",
        "programmer"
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
    "rules_checked": 6,
    "violated_rules": [
      "non_empty:master_plan",
      "required:master_plan",
      "script_v1_no_undefined_names",
      "sut_internal_exception"
    ],
    "n_violations": 4,
    "violation_kinds_ratio": 0.6666666666666666,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ],
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid syntax @ line 1"
      ],
      "sut_internal_exception": [
        "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-CONC",
      "C-ORD",
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-INV",
      "C-LL",
      "C-RD",
      "C-RES",
      "C-TMU"
    ],
    "total": 13,
    "ratio": 0.23076923076923078
  },
  "unexpected_transitions": {
    "observed_not_in_spec": 
```