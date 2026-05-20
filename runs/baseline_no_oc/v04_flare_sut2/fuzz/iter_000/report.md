# Test Report

- cases run: **1**
- violations: **29** (coordination=14, oracle_a=12, static_lint=3)
- aggregate score: **0.127**

## Cases
- **fault_researcher_function_call_arguments_not_json_string_temp** · ok=True · duration=1.27s · replies=28 · tools=0 (err 0) · excs=0

## Violations
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 4}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 7}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 10}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 13}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 16}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 19}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 22}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-DUP/repeated_reply` (M/app, conf=1.0) — {'agent': 'checking_agent', 'consecutive': 3, 'content_prefix': '', 'first_event_index': 25}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'user_proxy', 'dep_type': 'reply', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'researcher', 'dep_type': 'reply', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'research_manager', 'dep_type': 'reply', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-ORD/upstream_missing` (M/framework, conf=1.0) — {'from': 'group_chat_manager', 'to': 'director', 'dep_type': 'reply', 'note': '上游 agent 从未发言, 下游 agent 已发言'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['web_scraping', 'google_search', 'get_airtable_records', 'update_single_airtable_record'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **fault_researcher_function_call_arguments_not_json_string_temp** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 28, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}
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
      "researcher",
      "user_proxy"
    ],
    "missed": [
      "get_airtable_records",
      "google_search",
      "group_chat_manager",
      "update_single_airtable_record",
      "web_scraping"
    ],
    "ratio": 0.4444444444444444
  },
  "transition": {
    "covered": [
      [
        "director",
        "user_proxy"
      ],
      [
        "research_manager",
        "director"
      ],
      [
        "researcher",
        "research_manager"
      ],
      [
        "user_proxy",
        "checking_agent"
      ]
    ],
    "missed": [
      [
        "director",
        "get_airtable_records"
      ],
      [
        "director",
        "update_single_airtable_record"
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
        "google_search"
      ],
      [
        "researcher",
        "web_scraping"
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
    "ratio": 0.333
```