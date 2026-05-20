# Test Report

- cases run: **1**
- violations: **15** (oracle_a=12, static_lint=3)
- aggregate score: **0.450**

## Cases
- **research_happy** · ok=True · duration=1.27s · replies=28 · tools=0 (err 0) · excs=0

## Violations
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **research_happy** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'speaker_selection_agent', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'researcher', 'assistant_id': 'asst_qyvioid5My8K3SdFClaEnwmB', 'file': 'app.py', 'line': 150, 'msg': "GPTAssistantAgent 'researcher' 的 llm_config 硬编码 assistant_id='asst_qyvioid5My8K3SdFClaEnwmB' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'research_manager', 'assistant_id': 'asst_C1Ta5XmmEcYD6vnOSVflnwG9', 'file': 'app.py', 'line': 166, 'msg': "GPTAssistantAgent 'research_manager' 的 llm_config 硬编码 assistant_id='asst_C1Ta5XmmEcYD6vnOSVflnwG9' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}
- **<static>** · `static_lint:hardcoded_assistant_id` (H/framework, conf=1.0) — {'agent_name': 'director', 'assistant_id': 'asst_zVBJGch5mOyCYl9H1J3L9Ime', 'file': 'app.py', 'line': 176, 'msg': "GPTAssistantAgent 'director' 的 llm_config 硬编码 assistant_id='asst_zVBJGch5mOyCYl9H1J3L9Ime' —— 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在, 系统无法原样跑通。", 'bug_id_hint': 'R-07'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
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
    "missed": [],
    "ratio": 1.0
  },
  "tool": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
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