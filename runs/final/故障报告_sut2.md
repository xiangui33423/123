# 故障报告 — SUT2: research-agents-3.0 (研究类多智能体, 脚本式)

## 1. 概览

- violation 总数: **55**
- 命中 ground truth: **4/7**
- recall: **0.571**
- precision 下界: **0.309**

## 2. 检测到的故障

| GT id | 故障描述 | 抓到的检测器 | 严重度 | 源码定位 | 运行时证据 |
|---|---|---|---|---|---|
| **R-02** | web_scraping HTTP 非 200 只 print 不 return → None 污染下游 | MAS 协作故障结构化检测 (C-*) | M | — | SpecJSON 声明应调 tool 产产物, 但 trace 零调用 |
| **R-05** | is_termination_msg 检查 'TERMINATE' in msg['content'], content None 时 TypeError | MAS 协作故障结构化检测 (C-*) | M | — | 末尾 3 条 reply 无 TERMINATE/DONE 等终止信号 |
| **R-07** | GPTAssistantAgent(assistant_id='asst_xxx') 三处硬编码, 别人账号下不存在 | MAS-IR 多 pass 静态分析 | H | app.py:150 | GPTAssistantAgent 'researcher' 的 llm_config 硬编码 assistant_id='asst_qyvioid5My8K3… |
| **R-09** | hardcoded Airtable URL 指向私有 base, 外人无法访问 | MAS 协作故障结构化检测 (C-*) | M | — | SpecJSON 声明应调 tool 产产物, 但 trace 零调用 |

## 3. 误报候选

| 规则 | 出现次数 | 来源方法 | 源码定位 | 运行时证据 |
|---|---|---|---|---|
| `C-ORD/upstream_missing` | 15 | MAS 协作故障结构化检测 (C-*) | app.py:150 | 上游 agent 从未发言, 下游 agent 已发言 |
| `C-DEAD/transition_never_taken` | 7 | MAS 协作故障结构化检测 (C-*) | app.py:176 | SpecJSON 声明 agent_relationships 但 N 轮反思后仍未观察到此 speaker 转移 |
| `agent_emitted_empty_reply` | 3 | 流程不变量规则 (Oracle-A) | app.py:150 | shim 把空 reply 改 None；SUT 该 agent 真实输出为空 |
| `tool_args_parseable` | 2 | 流程不变量规则 (Oracle-A) | app.py:26 | func=google_search |
| `no_silent_error` | 2 | 流程不变量规则 (Oracle-A) | app.py:26 | Error: Expecting value: line 1 column 1 (char 0)  The argument must be in JSON f… |
| `C-RD/tool_executor_mismatch` | 2 | MAS 协作故障结构化检测 (C-*) | app.py:26 | tool 被 SpecJSON 声明外的 agent 调用 |
| `C-CONC/tool_race` | 2 | MAS 协作故障结构化检测 (C-*) | app.py:26 | 同 tool 极短时窗内不同 agent 调用, 疑似并发竞争 |
| `C-INV/extra_tool_arg` | 2 | MAS 协作故障结构化检测 (C-*) | app.py:26 | tool_call 里有 SpecJSON 没声明的参数 (AgentRx #2 Invention of New Information 结构子集) |
| `C-DEAD/agent_never_activated` | 2 | MAS 协作故障结构化检测 (C-*) | — | 反思 N 轮 + metamorphic 后此 agent 仍从未发言, 疑触发条件不可达 |
| `metamorphic:swap_first_two_replies` | 1 | 蜕变测试 (Oracle-B) | — | — |

## 4. 漏报

| GT id | 故障描述 | 严重度 |
|---|---|---|
| **R-01** | BROWSERLESS_API_KEY/SERP_API_KEY/AIRTABLE_API_KEY/OAI_CONFIG_LIST 缺一不报错, 调 tool 才挂 | M |
| **R-04** | config_list_from_json 假设 cwd 有 OAI_CONFIG_LIST 文件, 路径硬编码 | M |
| **R-08** | max_round=15 × 4 agents × tool calls, 未 mock LLM 时极易 quota 超 | M |