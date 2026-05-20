# Test Report

- cases run: **1**
- violations: **9** (coordination=4, output_schema=3, shim_trigger=2)
- aggregate score: **0.303**

## Cases
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · ok=True · duration=0.29s · replies=6 · tools=0 (err 0) · excs=0

## Violations
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'planner', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 0}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `C-ORD/inverted_order` (M/framework, conf=1.0) — {'from': 'manager', 'to': 'planner', 'dep_type': 'initiate_chat', 'first_seen_from': 3, 'first_seen_to': 0}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['write_settled_plan', 'write_latest_iteration'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 6, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan_temp** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}

## Coverage
```json
{
  "agent": {
    "covered": [
      "manager",
      "planner",
      "programmer"
    ],
    "missed": [
      "reviewer"
    ],
    "ratio": 0.75
  },
  "transition": {
    "covered": [
      [
        "manager",
        "planner"
      ],
      [
        "planner",
        "manager"
      ],
      [
        "planner",
        "programmer"
      ]
    ],
    "missed": [
      [
        "manager",
        "programmer"
      ],
      [
        "manager",
        "reviewer"
      ]
    ],
    "ratio": 0.5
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
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-HS",
      "C-LL",
      "C-RD"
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