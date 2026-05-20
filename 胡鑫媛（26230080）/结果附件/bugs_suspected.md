# Bugs Suspected · 三个 SUT 的可疑故障清单（v0 静态分析）

这是 **Claude 静态走读代码** 后列出的候选故障清单，作为 v0.2 pipeline 的 ground truth 草稿。**所有条目均待验证**——v0.2 跑通端到端后，用真实 trace 复核每一条：能被 pipeline 命中的留下，命不中的分析原因，跑出来但本表没列的视为新发现。

## 故障类别（与诊断器输出一致）

| 标签 | 含义 | 修复方式 |
|---|---|---|
| `app` | 应用层 bug（业务代码逻辑/兜底/边界错） | 改业务代码 |
| `framework` | AutoGen 框架使用错误（注册错位、API 误用、状态管理错） | 改框架使用方式 |
| `app-llm-fallback` | LLM 幻觉会触发，但根因是应用层未对 LLM 输出兜底 | 改业务代码加校验 |
| `pure-llm` | 纯 LLM 输出错误，代码逻辑无瑕疵 | **不是我们目标**，但需记录 |
| `unknown` | 跨边界 / 待 trace 确认 | 留人工识别 |

严重程度：**H**=直接 crash 或返回明显错误；**M**=偶发或污染下游；**L**=cosmetic / 死代码 / 配置耦合。

应被发现的"信号"对应 `auto_tester/coverage_metrics.py` 的 6 维或诊断器规则：
`code` / `agent` / `transition` / `tool` / `tool_param` / `exception` / `output_schema` / `flow_terminate`。

---

## SUT 1 · research-agents-3.0/app.py（单文件 demo）

| ID | 位置 | 可疑点 | 类别 | 严重 | 应被发现的信号 |
|---|---|---|---|---|---|
| R-01 | line 17-20 | `BROWSERLESS_API_KEY` / `SERP_API_KEY` / `AIRTABLE_API_KEY` / `OAI_CONFIG_LIST` 缺一不报错，运行时调 tool 才挂 | `app` | M | `exception`（HTTP 401/缺 key），`tool_param`（args 里 key=None） |
| R-02 | line 88-101 (`web_scraping`) | HTTP 非 200 时只 `print`，**不显式 return** → 返回 None 污染下游 | `app` | M | `tool` 调用 ok=True 但 result_preview="None" |
| R-03 | line 17 | `brwoserless_api_key` 拼写错（browserless） | `app` | L | 静态扫描 / cosmetic |
| R-04 | line 20 | `config_list_from_json("OAI_CONFIG_LIST")` 假设 cwd 有此文件，路径硬编码 | `app` | M | `exception=FileNotFoundError` |
| R-05 | line 144 | `is_termination_msg=lambda msg: "TERMINATE" in msg["content"]` —— content 可能为 None（function-call message） → TypeError | `app-llm-fallback` | H | `exception=TypeError`，需注入 None content 消息 |
| R-06 | line 143-147 | `max_consecutive_auto_reply=1` + `human_input_mode="ALWAYS"`：mock input 后 1 轮就退，覆盖差 | `framework` | L | `transition`（speaker 序列短） |
| R-07 | line 150-189 | `GPTAssistantAgent(assistant_id="asst_xxx")` 三处硬编码 assistant_id，**别人账号下不存在** → 系统几乎无法在评测机器上原样跑通 | `app` | H | `exception` 在 agent 构造阶段；也意味着测试方案必须支持 mock GPTAssistantAgent |
| R-08 | line 193 | `max_round=15` × 4 agents × tool calls：未 mock LLM 时极易 quota 超 | `app` | M | duration 超时；预算监控（新增维度） |
| R-09 | line 198-200 | hardcoded Airtable URL 指向私有 base，外人无法访问 | `app` | M | `tool` `get_airtable_records` 返回 401 |
| R-10 | line 158-163 / 184-189 | `register_function` 是 `ConversableAgent` 接口，但 `GPTAssistantAgent` 走的是 **OpenAI Assistants API 自带 tool 机制**——两套机制混用，注册的 function 可能根本不被调用 | `framework` | H | `tool` 维度：trace 里看不到 web_scraping/get_airtable_records 被 invoke，但 LLM 输出里却引用了它们 |
| R-11 | line 26-115 | 所有 tool 函数无任何异常处理，请求超时直接抛 | `app` | M | `exception` |

---

## SUT 2 · AutoGen_IterativeCoding（双 agent + 历史文件迭代）

| ID | 位置 | 可疑点 | 类别 | 严重 | 应被发现的信号 |
|---|---|---|---|---|---|
| I-01 | `IterativeTools.py` 134-146 (`write_latest_iteration_manual`) | `code_message[6:]` 硬编码假设 fence 是 ` ```python `（刚好 6 字符）。若 LLM 输出 ` ```py ` / ` ``` ` 无语言标识，切错前 N 字符 | `app-llm-fallback` | M | 写出来的 `script_vN.py` 文件首行残留 fence；用 `tool_param` 维度看 code_block 内容 |
| I-02 | `IterativeTools.py` 168, 226 | `max(version_numbers)` 空列表 → `ValueError` | `app` | H | `exception=ValueError`；用例：进 resumed 流程但目录空 |
| I-03 | `IterativeTools.py` 251 / 262 / 269 | `int(user_selection[0])` 直接索引：空输入 → `IndexError`；非数字 → `ValueError` | `app` | H | `exception`；mock human input 返回 "" 或 "abc" |
| I-04 | `IterativeTools.py` 290 / 314 / 326 / 338 + `read_text_file` 123-132 | 如果 LLM Planner 没调用 `write_settled_plan`（很常见，LLM 会忘 function call），`MasterPlan.txt` 不存在；`read_text_file` 隐式返回 None；下行 `plan_message + '...'` → `TypeError` | `app-llm-fallback` | H | `exception=TypeError`；mock LLM 让 planner 跳过 function call |
| I-05 | `IterativeTools.py` 18-23 + 34-49 | `manager.function_map` 注册 `write_settled_plan`、`planner.llm_config.functions` 声明同名 function。AutoGen 模式：声明在发起方，执行在接收方。实际跑路径 `user_proxy.initiate_chat(planner)`：planner 产生 function_call → user_proxy 执行 → **OK** | `framework` | L | 不算 bug，记录避免误报 |
| I-06 | `IterativeTools.py` 287-346 | `one_done` 在循环里没回滚（line 312 分支与 324 分支），但功能上影响小 | `app` | L | `code` 行覆盖 + 跨轮 `transition` 模式 |
| I-07 | `IterativeTools.py` 150 vs 155 | 路径拼接不一致：`self.working_dir+"comments_v1.log"` vs `f"{self.working_dir}/comments_v{version}.log"`——working_dir 末尾已有 `/`，后者拼出 `xxx//comments_v{}.log`。OS 容忍但脏 | `app` | L | static lint |
| I-08 | `IterativeTools.py` 21 | `code_execution_config={"work_dir": "IterativeCoding_AutoReply"}` 目录未事先创建。若 LLM 触发代码执行，可能报错 | `app` | M | `exception`；用例：让 coder 输出可执行片段触发 execute |
| I-09 | `AndyTools.py` 整文件 | `ManualManager` / `ManualGroupChat` 在 IterativeTools 里**完全未引用** → 死代码 | `app` | L | 静态扫描；`code` 维度永远为 0 覆盖 |
| I-10 | `AndyTools.py` 74 | `select_speaker` 用 `input("Who speaks next:")` 阻塞。当前不触发；若启用 → 自动测试死锁 | `framework` | M（潜在） | `flow_terminate`；mock input 必须覆盖此处 |
| I-11 | `AndyTools.py` 73-78 | `final = True` 硬编码 + `if not final` 永远 False → 注释掉的 LLM 推理分支彻底失效。语义已被改死 | `framework` | L（死代码） | trace 无信号；静态扫描 |
| I-12 | `main.py` 9 | api_key=`'YOUR API KEY HERE'`——预期需手改，不算 bug 但影响自动跑 | - | L | env 检查 |
| **I-13** | `IterativeTools.py` 296 / 302 | `self.coder.last_message()['content']` / `self.reviewer.last_message()` 取 `['content']` 不防 None：ag2 last_message 在 agent 未被调用或返 function_call 时 content 可能 None → TypeError | `app-llm-fallback` | M | **来源 V4-Pro cold audit (v0.5 step 10b)**；触发条件: mock 让某轮 LLM 返 function_call 后下一轮 last_message['content'] 是 None |

---

## SUT 3 · autogen-financial-analysis/simple_autogen（4 agent 串行 + yfinance）

| ID | 位置 | 可疑点 | 类别 | 严重 | 应被发现的信号 |
|---|---|---|---|---|---|
| F-01 | `simple_autogen_system.py` 130-139 | 财务比率全部加 `if net_income != 0 else 0` 守卫——把**负利润公司**直接判 ROE=0，业务上是错的（亏损公司 ROE 应为负）。同理 ROA/debt_ratio/gross_margin/net_margin/current_ratio 全部受影响 | `app` | H | 注入 mock 数据 net_income=-1000，输出比对 |
| F-02 | 同上 | `if total_liabilities != 0` 守卫 debt_ratio：极少数公司零负债时 debt_ratio=0 反而是对的，但代码意图模糊 | `app` | M | 同上 |
| F-03 | line 112, 114, 116, 118, 120, 122, 124, 126 | `financials.loc['Net Income']` / `.loc['Total Stockholder Equity']` 等硬编码字段名。yfinance 不同股票/不同时段字段名会变（`Stockholders Equity` vs `Total Stockholder Equity` vs `Total Equity Gross Minority Interest`） → `KeyError` 被外层 except 捕获 → metrics 全 0，**静默错误** | `app` | H | mock financials DataFrame 缺少某字段；`exception` 维度可能看不到（被 except 吞了），需 `output_schema`（metrics 全 0 但 data 非空） |
| F-04 | line 141-142 | `except Exception as e: self.logger.error(...)` 把所有异常吞掉，返回空 metrics → 下游无法知道分析失败 | `app` | H | 同 F-03；诊断器规则："metrics 全为 0 但 data 非空 → 静默故障" |
| F-05 | `AgentOrchestrator.orchestrate_analysis` line 277-316 | 4 次独立 `initiate_chat`，AutoGen 默认 `clear_history=True`——4 个 analyst **互相不知道对话上下文**，只靠 `last_message()['content']` 文本传递 | `framework` | M | `transition` 维度看不到 cross-agent 真正交互；语义传递质量低 |
| F-06 | line 293 / 302 / 311 / 312 | `data_analyst.last_message()['content']` 若上一轮以 function_call 结束 → content=None → 下一条 prompt 文本里出现字面 `None` | `app-llm-fallback` | M | `tool_param`（args 里含 "None"）；mock 让某轮 LLM 输出 function_call |
| F-07 | line 65-85 | `yf.Ticker(symbol).history(...)` / `stock.financials` 等网络依赖无 mock 钩子。yfinance 限流/超时 → 整个 pipeline 失败 | `app` | M | `exception`；测试可控性问题 |
| F-08 | line 251-258 | `UserProxyAgent` 没设 `max_consecutive_auto_reply` 和 `is_termination_msg`——依赖 AutoGen 默认行为，跨版本不稳定 | `framework` | M | `flow_terminate`；不同 AutoGen 版本行为可能不同 |
| F-09 | line 187-249 | 4 个 `AssistantAgent` 全无 `max_consecutive_auto_reply` 限制 | `framework` | M | `transition` 死循环检测 |
| F-10 | line 339-347 | `llm_config` 硬编码 `gpt-3.5-turbo` + 无 `base_url`，与命题指定的 DeepSeek-V4-flash / qwen 本地 base_url 不兼容 → 测试时必改 | `app` | L | env 检查 |
| F-11 | `main.py` 53-57 | `value:.2f%` 格式：current_ratio 不是百分比却被格式化为 `:.2f`（不带 `%`），其他都带 `%`。一致性可接受 | - | L | output 校验 |
| F-12 | `main.py` 96 | `logger.error(f"执行分析时出错: {str(e)}")` 但**没 raise**——错误吞了，调用方返回正常退出码 | `app` | M | exit code = 0 但 stderr 有 ERROR；需 `output_schema` |
| F-13 | `simple_autogen_system.py` 320-325 | 返回的 `data_analysis` / `financial_analysis` 等字段直接是 LLM 自然语言段落，**无结构化校验**。若 LLM 返回 "服务繁忙" → 字段值 = "服务繁忙"，下游报告生成不会觉察 | `pure-llm` + `app-llm-fallback` | M | LLM 输出值过短 / 包含特定词；`output_schema` |
| F-14 | `main.py` 28-33 | `args.api_key` fallback 到 `OPENAI_API_KEY` 环境变量。但传 fake key 不报错，最终 LLM 调用才挂 | `app` | L | env 检查 |
| **F-15** | `simple_autogen_system.py` 143 | `var_95 = np.percentile(returns, 5)` —— VaR (Value at Risk) 业务上应为负值或绝对值表示损失，这里直接存 5% 分位数（returns 的负数百分位），但变量名 var_95 表示 95% 置信度 VaR；语义跟下游消费者预期可能不一致 | `app` | M | **来源 V4-Pro cold audit (v0.5 step 10b)**；mock returns 数据,验证 var_95 符号/数值范围 |
| **F-16** | `simple_autogen_system.py` 147 | `max_drawdown` 计算用 `cumprod` —— 若 returns 中包含 NaN, cumprod 全为 NaN, 最终 max_drawdown 为 NaN, 下游 metrics 数值崩 | `app` | M | **来源 V4-Pro cold audit (v0.5 step 10b)**；mock returns 含 NaN, output_schema 看 metrics.max_drawdown 是否 NaN |

---

## 全局观察

1. **SUT 1 几乎跑不起来**（R-07 + R-09），需要测试方案先完全 mock 掉 GPTAssistantAgent 才能进入有意义的测试阶段——这意味着我们对 `runner._patch_tools` 还不够，得加 `_patch_assistant_agent` 这一层。

2. **三个 SUT 都缺 LLM 输出兜底**（R-05 / I-04 / F-06 / F-13）——这是 `app-llm-fallback` 类故障的主战场，也最能体现"多智能体测试"区别于普通单元测试的价值。

3. **死代码 / 历史残留**（I-09 / I-11）不算严格 bug 但污染覆盖率分母——`TargetSpec` 在扫 agent 时要注意排除。

4. **静默错误**（F-04）最危险——异常被 except 吞、metrics 全 0 但流程正常退出。诊断器**不能只看 exception**，要看输出 schema。这条直接驱动了一个新增覆盖率维度：`output_schema`。

5. **跨 agent 状态传递靠 `last_message().content`** 是 AutoGen 项目的常见反模式（SUT 3 整个 orchestrator 全靠这个）——`transition` 维度配合 `tool_param` 桶可以暴露此类问题。

---

## 与 v0.2 计划的对齐

- **首选 SUT**：DEVLOG 倾向 `research-agents-3.0`，但 R-07/R-09 让它**不适合做端到端 MVP 首选**。**改推荐 `AutoGen_IterativeCoding`**：双 agent 简单、I-01/I-02/I-03/I-04 四个 H 级 bug 都能用 hardcoded case 精准触发、无网络/无外部 assistant_id 依赖。
- **5 条 hardcoded TestCase 草案**（针对 IterativeCoding）：
  1. 正常 happy path：mock LLM 让 planner 走完整流程 + 调 write_settled_plan
  2. 触发 I-03：mock human input 返回 `""`
  3. 触发 I-04：mock LLM 让 planner 跳过 function call
  4. 触发 I-02：进入 resumed 流程但目录空
  5. 触发 I-01：mock LLM 返回 ` ```py ` 风格代码块
- **诊断器 v0.2 规则**：基于上表的 `应被发现的信号` 列直接写规则（exception 类型匹配、output schema、duration 超时、transition 异常模式）。

---

## 待补 / 待人工 review

- 框架层 bug 还需要扫一遍 AutoGen 源码版本对应——比如 `chat_messages[agent]` 在 0.2.x vs 1.x 行为不同。本表只标了"使用习惯可疑"，没标 AutoGen 框架本身的 bug。
- `pure-llm` 类目前空着——这类只能跑通后从 trace 里发现。
- 所有 `app-llm-fallback` 类在 mock LLM 模式下的行为可能与真 LLM 不同，要至少抽样跑一次真 LLM 验证。
