# Test Report

- cases run: **1**
- violations: **11** (coordination=5, oracle_a=1, output_schema=3, shim_trigger=2)
- aggregate score: **0.308**

## Cases
- **fault_planner_missing_required_the_plan_field_temp** · ok=True · duration=0.21s · replies=5 · tools=2 (err 1) · excs=0

## Violations
- **fault_planner_missing_required_the_plan_field_temp** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_planner_missing_required_the_plan_field_temp** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_planner_missing_required_the_plan_field_temp** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **fault_planner_missing_required_the_plan_field_temp** · `no_silent_error` (M/app, conf=1.0) — {'func': 'write_settled_plan', 'err': "Error: IterativeCoding.write_settled_plan() got an unexpected keyword argument 'plan'"}
- **fault_planner_missing_required_the_plan_field_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'planner', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 0}
- **fault_planner_missing_required_the_plan_field_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_planner_missing_required_the_plan_field_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'programmer', 'dep_type': 'initiate_chat', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_planner_missing_required_the_plan_field_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'planner', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_planner_missing_required_the_plan_field_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'write_settled_plan', 'expected_executor': 'manager', 'actual_caller': 'programmer', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_planner_missing_required_the_plan_field_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_missing_required_the_plan_field_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}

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
      "non_empty:master_plan",
      "required:master_plan",
      "sut_internal_exception"
    ],
    "n_violations": 3,
    "violation_kinds_ratio": 0.5,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ],
      "sut_internal_exception": [
        "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'"
      ]
    }
  },
  "fault_class": {
    "covered": [
      "C-DUP",
      "C-ORD",
      "C-RD"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-HS",
      "C-LL",
      "C-TERM"
    ],
    "total": 9,
    "ratio": 0.3333333333333333
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [
      [
        "planner",
        "programmer"
      ]
    ],
    "count": 1
  }
}
```