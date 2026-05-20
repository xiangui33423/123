# Test Report

- cases run: **1**
- violations: **3** (coordination=2, oracle_a=1)
- aggregate score: **0.017**

## Cases
- **reflect_case_1_unnamed** · ok=True · duration=0.25s · replies=6 · tools=0 (err 0) · excs=0

## Violations
- **reflect_case_1_unnamed** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'researcher', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_case_1_unnamed** · `C-TERM/premature_no_tool_output` (M/app, conf=1.0) — {'expected_tools': ['google_search', 'web_scraping', 'get_airtable_records', 'update_single_airtable_record'], 'n_tool_calls_observed': 0, 'note': 'SpecJSON 声明应调 tool 产产物, 但 trace 零调用'}
- **reflect_case_1_unnamed** · `C-TERM/unaware_of_termination` (M/framework, conf=0.7) — {'n_replies': 6, 'tail_preview': '  ', 'note': '末尾 3 条 reply 无 TERMINATE/DONE 等终止信号'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [
      "director",
      "group_chat_manager",
      "research_manager",
      "researcher",
      "user_proxy"
    ],
    "ratio": 0.0
  },
  "transition": {
    "covered": [],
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
      "C-ORD",
      "C-RD",
      "C-RES",
      "C-TMU"
    ],
    "total": 13,
    "ratio": 0.07692307692307693
  },
  "unexpected_transitions": {
    "observed_not_in_spec": [],
    "count": 0
  }
}
```