# Test Report

- cases run: **1**
- violations: **8** (coordination=1, oracle_a=2, output_schema=3, shim_trigger=2)
- aggregate score: **0.099**

## Cases
- **reflect_r0_c2** · ok=True · duration=0.19s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **reflect_r0_c2** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **reflect_r0_c2** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **reflect_r0_c2** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'planner', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'programmer', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['write_settled_plan', 'write_latest_iteration'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **reflect_r0_c2** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **reflect_r0_c2** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}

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
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
      "C-LL",
      "C-ORD",
      "C-RD"
    ],
    "total": 9,
    "ratio": 0.1111111111111111
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [],
    "count": 0
  }
}
```