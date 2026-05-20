# 故障报告 — SUT1: AutoGen_IterativeCoding (迭代式代码生成)

## 1. 概览

- violation 总数: **81**
- 命中 ground truth: **11/13**
- recall: **0.846**
- precision 下界: **0.753**

## 2. 检测到的故障

| GT id | 故障描述 | 抓到的检测器 | 严重度 | 源码定位 | 运行时证据 |
|---|---|---|---|---|---|
| **I-01** | code_message[6:] 硬编码假设 ```python fence；遇 ```py 切错; 下游 script_v1 缺失/空 | 输出 schema 校验 | M | — | script_v1 SyntaxError: invalid syntax @ line 1 |
| **I-02** | max(version_numbers) 空列表 → ValueError | 输出 schema 校验 | M | — | SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'No… |
| **I-03** | int(user_selection[0]) 空输入索引 | 输出 schema 校验 | M | — | SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'No… |
| **I-04** | planner 跳 function call → master_plan 不存在 → TypeError | MAS 协作故障结构化检测 (C-*) / 兼容 shim 触发 (框架版本问题) / 输出 schema 校验 | M | IterativeTools.py:26 | tool 被 SpecJSON 声明外的 agent 调用 |
| **I-10** | AndyTools.select_speaker 用 input() 阻塞 | MAS-IR 多 pass 静态分析 | H | AndyTools.py:74 | 函数 'select_speaker' 调 input() —— 在 speaker selection / register_reply hook 里阻塞会让… |
| **I-13** | run() 里 last_message()['content'] 取值不防 None (cold audit 新发现) | 兼容 shim 触发 (框架版本问题) / 输出 schema 校验 | M | — | SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'No… |
| **I-16** | request_timeout kwarg 不再认 | 兼容 shim 触发 (框架版本问题) | M | — | — |
| **I-17** | model 顶层 kwarg 不再认 | 兼容 shim 触发 (框架版本问题) | M | — | — |
| **I-18** | write_settled_plan 没 return → function result None | MAS 协作故障结构化检测 (C-*) / 兼容 shim 触发 (框架版本问题) | M | IterativeTools.py:26 | tool 被 SpecJSON 声明外的 agent 调用 |
| **I-19** | programmer 空 reply / code_message[0] IndexError | MAS 协作故障结构化检测 (C-*) / MAS-IR 多 pass 静态分析 | M | IterativeTools.py:18 | 上游 agent 从未发言, 下游 agent 已发言 |
| **I-20** | manager/planner/coder/reviewer 4 agent 都没设 max_consecutive_auto_reply (IterativeTools.py:18/26/89/103); 跨 ag2 版本框架默认值不稳定 (F-08/F-09 同类隐患) | MAS-IR 多 pass 静态分析 | M | IterativeTools.py:18 | UserProxyAgent 'manager' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳… |

## 3. 误报候选

| 规则 | 出现次数 | 来源方法 | 源码定位 | 运行时证据 |
|---|---|---|---|---|
| `C-ORD/upstream_missing` | 7 | MAS 协作故障结构化检测 (C-*) | IterativeTools.py:18 | 上游 agent 从未发言, 下游 agent 已发言 |
| `C-DEAD/transition_never_taken` | 4 | MAS 协作故障结构化检测 (C-*) | IterativeTools.py:18 | SpecJSON 声明 agent_relationships 但 N 轮反思后仍未观察到此 speaker 转移 |
| `case_uncaught_exception` | 3 | 未捕获异常 | — | — |
| `C-DUP/repeated_reply` | 2 | MAS 协作故障结构化检测 (C-*) | IterativeTools.py:26 | agent=planner |
| `C-TERM/unaware_of_termination` | 2 | MAS 协作故障结构化检测 (C-*) | — | 末尾 3 条 reply 无 TERMINATE/DONE 等终止信号 |
| `metamorphic:swap_first_two_replies` | 1 | 蜕变测试 (Oracle-B) | — | — |
| `C-DEAD/agent_never_activated` | 1 | MAS 协作故障结构化检测 (C-*) | IterativeTools.py:18 | 反思 N 轮 + metamorphic 后此 agent 仍从未发言, 疑触发条件不可达 |

## 4. 漏报

| GT id | 故障描述 | 严重度 |
|---|---|---|
| **I-08** | code_execution_config 不显式 use_docker=False | M |
| **I-15** | ag2 0.12 默认 use_docker=True 不显式时挂 | M |