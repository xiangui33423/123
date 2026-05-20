# Test Report

- cases run: **1**
- violations: **9** (coordination=7, oracle_a=2)
- aggregate score: **0.227**

## Cases
- **fault_researcher_empty_function_call_arguments_temp** · ok=True · duration=0.47s · replies=27 · tools=2 (err 1) · excs=0

## Violations
- **fault_researcher_empty_function_call_arguments_temp** · `tool_args_parseable` (M/app-llm-fallback, conf=1.0) — {'func': 'google_search', 'raw_args': '{\'_raw_unparseable\': \'""\'}'}
- **fault_researcher_empty_function_call_arguments_temp** · `no_silent_error` (M/app, conf=1.0) — {'func': 'google_search', 'err': 'Error: Expecting value: line 1 column 1 (char 0)\n The argument must be in JSON format.'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'researcher', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'research_manager', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'director', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-RD/tool_executor_mismatch` (M/app, conf=1.0) — {'tool': 'google_search', 'expected_executor': 'researcher', 'actual_caller': 'checking_agent', 'note': 'tool 被 SpecJSON 声明外的 agent 调用'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 27, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-CONC/tool_race` (H/framework, conf=0.6) — {'tool': 'google_search', 'callers': ['researcher', 'checking_agent'], 'ts_delta': 0.0007, 'note': '同 tool 极短时窗内不同 agent 调用, 疑似并发竞争'}
- **fault_researcher_empty_function_call_arguments_temp** · `C-INV/extra_tool_arg` (M/app-llm-fallback, conf=1.0) — {'tool': 'google_search', 'spec_params': ['search_keyword'], 'actual_keys': ['_raw_unparseable'], 'invented': ['_raw_unparseable'], 'note': 'tool_call 里有 SpecJSON 没声明的参数 (AgentRx #2 Invention of New Information 结构子集)'}

## Coverage
```json
{
  "agent": {
    "covered": [
      "director",
      "research_manager",
      "researcher"
    ],
    "missed": [
      "group_chat_manager",
      "user_proxy"
    ],
    "ratio": 0.6
  },
  "transition": {
    "covered": [
      [
        "director",
        "checking_agent"
      ],
      [
        "research_manager",
        "director"
      ],
      [
        "researcher",
        "research_manager"
      ]
    ],
    "missed": [
      [
        "director",
        "director"
      ],
      [
        "group_chat_manager",
        "director"
      ],
      [
        "group_chat_manager",
        "research_manager"
      ],
      [
        "group_chat_manager",
        "researcher"
      ],
      [
        "group_chat_manager",
        "user_proxy"
      ],
      [
        "researcher",
        "researcher"
      ],
      [
        "user_proxy",
        "group_chat_manager"
      ]
    ],
    "ratio": 0.0
  },
  "tool": {
    "covered": [
      "google_search"
    ],
    "missed": [
      "get_airtable_records",
      "update_single_airtable_record",
      "web_scraping"
    ],
    "ratio": 0.25
  },
  "tool_param_buckets": {
    "google_search": 1
  },
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 3,
    "rules_checked": 3,
    "violated_rules": [],
    "n_violations": 0,
    "violation_kinds_ratio": 0.0,
    "violations": {}
  },
  "fault_class": {
    "covered": [
      "C-CONC",
      "C-INV",
      "C-ORD",
      "C-RD",
      "C-TERM"
    ],
    "missed": [
      "C-CONF",
      "C-CTX",
      "C-DL",
      "C-DUP",
      "C-HS",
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
        "director",
        "checking_agent"
      ],
      [
        "research_manager",
        "director"
      ],
      [
        "researcher",
        "resea
```