# Test Report

- cases run: **1**
- violations: **8** (coordination=5, static_lint=3)
- aggregate score: **0.106**

## Cases
- **fault_missing_terminate_trigger_max_round_temp** · ok=True · duration=1.66s · replies=27 · tools=0 (err 0) · excs=0

## Violations
- **fault_missing_terminate_trigger_max_round_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'researcher', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_terminate_trigger_max_round_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'research_manager', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_terminate_trigger_max_round_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'director', 'dep_type': 'function_call', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_missing_terminate_trigger_max_round_temp** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['google_search', 'web_scraping', 'get_airtable_records', 'update_single_airtable_record'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **fault_missing_terminate_trigger_max_round_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 27, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'researcher', 'assistant_id': 'asst_qyvioid5My8K3SdFClaEnwmB', 'file': 'app.py', 'line': 150, 'msg': "GPTAssistantAgent 'researcher' 的 llm_config 硬编码 assistant_id='asst_qyvioid5My8K3SdFClaEnwmB' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'research_manager', 'assistant_id': 'asst_C1Ta5XmmEcYD6vnOSVflnwG9', 'file': 'app.py', 'line': 166, 'msg': "GPTAssistantAgent 'research_manager' 的 llm_config 硬编码 assistant_id='asst_C1Ta5XmmEcYD6vnOSVflnwG9' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'director', 'assistant_id': 'asst_zVBJGch5mOyCYl9H1J3L9Ime', 'file': 'app.py', 'line': 176, 'msg': "GPTAssistantAgent 'director' 的 llm_config 硬编码 assistant_id='asst_zVBJGch5mOyCYl9H1J3L9Ime' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}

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
    "covered": [],
    "missed": [
      "get_airtable_records",
      "google_search",
      "update_single_airtable_record",
      "web_scraping"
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
    "rules_total": 3,
    "rules_checked": 3,
    "violated_rules": [],
    "n_violations": 0,
    "violation_kinds_ratio": 0.0,
    "violations": {}
  },
  "fault_class": {
    "covered": [
      "C-ORD",
      "C-TERM"
    ],
    "missed": [
      "C-CONC",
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
    "ratio": 0.15384615384615385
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
        "research_manager"
      ]
    ],
   
```