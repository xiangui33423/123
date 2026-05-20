# 故障报告 — SUT3: autogen-financial-analysis simple_autogen (金融分析)

## 1. 概览

- violation 总数: **76**
- 命中 ground truth: **9/11**
- recall: **0.818**
- precision 下界: **0.868**

## 2. 检测到的故障

| GT id | 故障描述 | 抓到的检测器 | 严重度 | 源码定位 | 运行时证据 |
|---|---|---|---|---|---|
| **F-01** | 负利润公司 ROE 被守卫成 0 | 输出 schema 校验 | M | — | ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE) |
| **F-04** | except 吞异常 → metrics 全 0 静默错误 | 流程不变量规则 (Oracle-A) / 输出 schema 校验 | M | — | financial_metrics 所有数值字段为 0（疑似静默故障） |
| **F-05** | 4 个 initiate_chat clear_history=True → 上下文丢失 | MAS 协作故障结构化检测 (C-*) | M | simple_autogen_system.py:253 | 上游 agent 从未发言, 下游 agent 已发言 |
| **F-06** | last_message()['content'] 为 None 污染下游 | 流程不变量规则 (Oracle-A) | M | simple_autogen_system.py:189 | shim 把空 reply 改 None；SUT 该 agent 真实输出为空 |
| **F-08** | UserProxyAgent 没设终止条件 | MAS-IR 多 pass 静态分析 | M | simple_autogen_system.py:189 | AssistantAgent 'data_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版… |
| **F-09** | AssistantAgent 没 max_consecutive_auto_reply 限制 | MAS-IR 多 pass 静态分析 | M | simple_autogen_system.py:189 | AssistantAgent 'data_analyst' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版… |
| **F-13** | LLM 返服务繁忙 / 空字段污染下游 | 流程不变量规则 (Oracle-A) | M | simple_autogen_system.py:189 | shim 把空 reply 改 None；SUT 该 agent 真实输出为空 |
| **F-15** | VaR 用 5% 分位数, 变量名 var_95 含义跟下游消费者预期可能不一致 (cold audit) | 输出 schema 校验 | M | — | ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_income 应给负 ROE) |
| **F-16** | max_drawdown cumprod 不防 NaN (cold audit) | MAS 协作故障结构化检测 (C-*) / MAS-IR 多 pass 静态分析 / 流程不变量规则 (Oracle-A) / 输出 schema 校验 | M | simple_autogen_system.py:253 | financial_metrics 所有数值字段为 0（疑似静默故障） |

## 3. 误报候选

| 规则 | 出现次数 | 来源方法 | 源码定位 | 运行时证据 |
|---|---|---|---|---|
| `C-CONC/concurrent_reply` | 5 | MAS 协作故障结构化检测 (C-*) | — | 两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步 |
| `C-DEAD/transition_never_taken` | 3 | MAS 协作故障结构化检测 (C-*) | simple_autogen_system.py:253 | SpecJSON 声明 agent_relationships 但 N 轮反思后仍未观察到此 speaker 转移 |
| `C-CONC/tool_race` | 1 | MAS 协作故障结构化检测 (C-*) | — | 同 tool 极短时窗内不同 agent 调用, 疑似并发竞争 |
| `C-DEAD/agent_never_activated` | 1 | MAS 协作故障结构化检测 (C-*) | simple_autogen_system.py:253 | 反思 N 轮 + metamorphic 后此 agent 仍从未发言, 疑触发条件不可达 |

## 4. 漏报

| GT id | 故障描述 | 严重度 |
|---|---|---|
| **F-03** | 硬编码 .loc 字段名遇 yfinance 变种字段挂 | H |
| **F-12** | 执行分析时出错没 raise → 错误吞了 | M |