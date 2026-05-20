# Test Report

- cases run: **1**
- violations: **14** (daikon=10, oracle_a=4)
- aggregate score: **0.000**

## Cases
- **reflect_r0_c2** · ok=True · duration=0.34s · replies=6 · tools=0 (err 0) · excs=0

## Violations
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'researcher', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **reflect_r0_c2** · `daikon:eq(output.chat_messages.len)` (M/app, conf=0.9) — {'path': 'output.chat_messages.len', 'expected': 'eq=4', 'actual': 1}
- **reflect_r0_c2** · `daikon:eq(output.final_summary.len)` (M/app, conf=0.9) — {'path': 'output.final_summary.len', 'expected': 'eq=54', 'actual': 162}
- **reflect_r0_c2** · `daikon:missing_var(trace.has_transition.director__checking_agent)` (M/app, conf=0.9) — {'path': 'trace.has_transition.director__checking_agent', 'expected': 'eq(trace.has_transition.director__checking_agent, 1)', 'actual': '<missing in this run>'}
- **reflect_r0_c2** · `daikon:missing_var(trace.has_transition.research_manager__director)` (M/app, conf=0.9) — {'path': 'trace.has_transition.research_manager__director', 'expected': 'eq(trace.has_transition.research_manager__director, 1)', 'actual': '<missing in this run>'}
- **reflect_r0_c2** · `daikon:missing_var(trace.has_transition.researcher__research_manager)` (M/app, conf=0.9) — {'path': 'trace.has_transition.researcher__research_manager', 'expected': 'eq(trace.has_transition.researcher__research_manager, 1)', 'actual': '<missing in this run>'}
- **reflect_r0_c2** · `daikon:eq(trace.n_replies)` (M/app, conf=0.9) — {'path': 'trace.n_replies', 'expected': 'eq=27', 'actual': 6}
- **reflect_r0_c2** · `daikon:eq(trace.replies_per_agent.checking_agent)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.checking_agent', 'expected': 'eq=24', 'actual': 6}
- **reflect_r0_c2** · `daikon:missing_var(trace.replies_per_agent.director)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.director', 'expected': 'eq(trace.replies_per_agent.director, 1)', 'actual': '<missing in this run>'}
- **reflect_r0_c2** · `daikon:missing_var(trace.replies_per_agent.research_manager)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.research_manager', 'expected': 'eq(trace.replies_per_agent.research_manager, 1)', 'actual': '<missing in this run>'}
- **reflect_r0_c2** · `daikon:missing_var(trace.replies_per_agent.researcher)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.researcher', 'expected': 'eq(trace.replies_per_agent.researcher, 1)', 'actual': '<missing in this run>'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [
      "director",
      "get_airtable_records",
      "google_search",
      "group_chat_manager",
      "research_manager",
      "researcher",
      "update_single_airtable_record",
      "user_proxy",
      "web_scraping"
    ],
    "ratio": 0.0
  },
  "transition": {
    "covered": [],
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
  }
}
```