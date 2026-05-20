# 故障报告 — SUT3: autogen-financial-analysis simple_autogen (金融分析)

> 来源: FLARE 自动产线 (通用 pipeline)
> 测试方案完全自动化, 从生成用例到本报告无人工干预

## 1. 测试覆盖率 (7 维自定义指标)

- **综合覆盖率 (aggregate_score)**: **0.145** (取自 reflect_r0_c2)

| 维度 | 覆盖情况 |
|---|---|
| agent | ratio=0.0, covered=0 项 |
| transition | ratio=0.0, covered=0 项 |
| tool | ratio=1.0, covered=0 项 |
| tool_param_buckets | {} |
| exception_kinds | [] |
| code | ratio=None, covered=0 项 |
| output_schema | {"rules_total": 12, "rules_checked": 12, "violated_rules": ["not_all_zero:financial_metrics", "roe_guarded_to_zero_on_ne |
| fault_class | ratio=0.0, covered=0 项 |
| unexpected_transitions | {"observed_not_in_spec": [], "count": 0} |

跨所有 fuzz iter 累计覆盖 (并集):
- agent: 4 项
- transition: 3 项
- tool: 0 项
- tool_param_buckets: 1 项
- exception_kinds: 0 项
- output_schema_violated: 3 项

## 2. 故障报告

- violation 总数: **70** (按 (rule, 来源) 去重后 = **11 个不同根因簇**)
- 命中 ground truth (真实故障): **9/11** (recall=0.818)
- precision 下界: **0.9** (假设所有未匹 GT 的 violation 都是误报, 实际更高)

### 2.0 根因簇概览 (top 8)

| 出现次数 | 规则 | 来源方法 |
|---|---|---|
| 20 | `C-ORD/upstream_missing` | MAS 协作故障结构化检测 (C-*) |
| 13 | `agent_emitted_empty_reply` | 流程不变量规则 (Oracle-A) |
| 8 | `output_schema:not_all_zero:financial_metrics` | 输出 schema 校验 |
| 8 | `output_schema:roe_guarded_to_zero_on_negative_income` | 输出 schema 校验 |
| 6 | `C-DEAD/transition_never_taken` | MAS 协作故障结构化检测 (C-*) |
| 5 | `static_lint:missing_max_consecutive_auto_reply` | MAS-IR 多 pass 静态分析 |
| 4 | `no_silent_error` | 流程不变量规则 (Oracle-A) |
| 2 | `C-DUP/repeated_reply` | MAS 协作故障结构化检测 (C-*) |

### 2.1 检测到的真实故障 (匹配 ground truth)

| 命中 GT | 规则 | 来源方法 | 严重度 | 类别 | 置信度 | 证据摘录 |
|---|---|---|---|---|---|---|
| **F-01** | `output_schema:roe_guarded_to_zero_on_negative_income` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_in |
| **F-04** | `output_schema:not_all_zero:financial_metrics` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "financial_metrics 所有数值字段为 0（疑似静默故障）", "desc": "financial_metrics 非全 |
| **F-05** | `C-ORD/upstream_missing` | MAS 协作故障结构化检测 (C-*) | M | framework | 1.0 | {"from": "user_proxy", "to": "data_analyst", "dep_type": "initiate_chat", "note" |
| **F-06** | `agent_emitted_empty_reply` | 流程不变量规则 (Oracle-A) | M | app | 0.95 | {"agent": "data_analyst", "note": "shim 把空 reply 改 None；SUT 该 agent 真实输出为空"} |
| **F-08** | `C-TERM/unaware_of_termination` | MAS 协作故障结构化检测 (C-*) | M | framework | 0.7 | {"n_replies": 6, "tail_preview": "  ", "note": "末尾 3 条 reply 无 TERMINATE/DONE 等终 |
| **F-09** | `static_lint:missing_max_consecutive_auto_reply` | MAS-IR 多 pass 静态分析 | M | framework | 1.0 | {"agent_name": "data_analyst", "kind": "AssistantAgent", "file": "simple_autogen |
| **F-13** | `no_silent_error` | 流程不变量规则 (Oracle-A) | M | app | 1.0 | {"func": "finalize_investment_advice", "err": "Error: Function finalize_investme |
| **F-15** | `output_schema:roe_guarded_to_zero_on_negative_income` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "ROE/ROA/debt_ratio etc 多个 = 0.0 (F-01 守卫成 0 bug 特征, negative net_in |
| **F-16** | `output_schema:not_all_zero:financial_metrics` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "financial_metrics 所有数值字段为 0（疑似静默故障）", "desc": "financial_metrics 非全 |

### 2.2 误报候选 (7 条, 需人工 review)

_这些 violation 没匹到 ground truth 关键词。可能是误报, 也可能是 GT 清单没列的真 bug (cold audit 已证 GT 不全)。precision 下界把它们全算误报。_

| 规则 | 来源方法 | 严重度 | 类别 | 置信度 |
|---|---|---|---|---|
| `C-DEAD/transition_never_taken` ×4 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-DUP/repeated_reply` ×2 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-DEAD/agent_never_activated` | MAS 协作故障结构化检测 (C-*) | M | - | - |

### 2.3 漏报 (ground truth 未被任何方法检出)

`F-03`, `F-12`

## 3. LLM 反思迭代记录 (自动闭环)

主 fuzz 循环跑完后, 测试方案自动聚合覆盖缺口喂回 V4-Pro 产针对性补充用例:

| 轮 | 反思产的 case | 任务 | 新增覆盖Δ | violation |
|---|---|---|---|---|
| 0 | reflect_r0_c0 | 覆盖缺口攻击点：[user_proxy] human_input_mode 必须为 'NEVER'  | +0 | 6 |
| 0 | reflect_r0_c1 | 覆盖缺口攻击点：[financial_analyst]/[risk_analyst] investm | +0 | 6 |
| 0 | reflect_r0_c2 | 覆盖缺口攻击点：coverage dim 'tool'（系统声明未使用 tool，但需覆盖到“错误  | +0 | 6 |
