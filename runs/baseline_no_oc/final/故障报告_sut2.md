# 故障报告 — SUT2: research-agents-3.0 (研究类多智能体, 脚本式)

> 来源: FLARE 自动产线 (通用 pipeline)
> 测试方案完全自动化, 从生成用例到本报告无人工干预

## 1. 测试覆盖率 (7 维自定义指标)

- **综合覆盖率 (aggregate_score)**: **0.0** (取自 reflect_r0_c2)

| 维度 | 覆盖情况 |
|---|---|
| agent | ratio=0.0, covered=0 项 |
| transition | ratio=0.0, covered=0 项 |
| tool | ratio=0.0, covered=0 项 |
| tool_param_buckets | {} |
| exception_kinds | [] |
| code | ratio=None, covered=0 项 |
| output_schema | {"rules_total": 3, "rules_checked": 3, "violated_rules": [], "n_violations": 0, "violation_kinds_ratio": 0.0, "violation |
| fault_class | null |
| unexpected_transitions | null |

跨所有 fuzz iter 累计覆盖 (并集):
- agent: 4 项
- transition: 4 项
- tool: 0 项
- tool_param_buckets: 0 项
- exception_kinds: 0 项
- output_schema_violated: 0 项

## 2. 故障报告

- violation 总数: **149** (按 (rule, 来源) 去重后 = **9 个不同根因簇**)
- 命中 ground truth (真实故障): **4/7** (recall=0.571)
- precision 下界: **0.134** (假设所有未匹 GT 的 violation 都是误报, 实际更高)

### 2.0 根因簇概览 (top 8)

| 出现次数 | 规则 | 来源方法 |
|---|---|---|
| 60 | `agent_emitted_empty_reply` | 流程不变量规则 (Oracle-A) |
| 40 | `C-DUP/repeated_reply` | MAS 协作故障结构化检测 (C-*) |
| 20 | `C-ORD/upstream_missing` | MAS 协作故障结构化检测 (C-*) |
| 9 | `C-DEAD/transition_never_taken` | MAS 协作故障结构化检测 (C-*) |
| 5 | `C-TERM/premature_no_tool_output` | MAS 协作故障结构化检测 (C-*) |
| 5 | `C-TERM/unaware_of_termination` | MAS 协作故障结构化检测 (C-*) |
| 5 | `C-DEAD/agent_never_activated` | MAS 协作故障结构化检测 (C-*) |
| 3 | `static_lint:hardcoded_assistant_id` | MAS-IR 多 pass 静态分析 |

### 2.1 检测到的真实故障 (匹配 ground truth)

| 命中 GT | 规则 | 来源方法 | 严重度 | 类别 | 置信度 | 证据摘录 |
|---|---|---|---|---|---|---|
| **R-02** | `C-TERM/premature_no_tool_output` | MAS 协作故障结构化检测 (C-*) | M | app | 1.0 | {"expected_tools": ["web_scraping", "google_search", "get_airtable_records", "up |
| **R-05** | `C-TERM/unaware_of_termination` | MAS 协作故障结构化检测 (C-*) | M | framework | 0.7 | {"n_replies": 28, "tail_preview": "  ", "note": "末尾 3 条 reply 无 TERMINATE/DONE 等 |
| **R-07** | `static_lint:hardcoded_assistant_id` | MAS-IR 多 pass 静态分析 | H | framework | 1.0 | {"agent_name": "researcher", "assistant_id": "asst_qyvioid5My8K3SdFClaEnwmB", "f |
| **R-09** | `C-TERM/premature_no_tool_output` | MAS 协作故障结构化检测 (C-*) | M | app | 1.0 | {"expected_tools": ["web_scraping", "google_search", "get_airtable_records", "up |

### 2.2 误报候选 (129 条, 需人工 review)

_这些 violation 没匹到 ground truth 关键词。可能是误报, 也可能是 GT 清单没列的真 bug (cold audit 已证 GT 不全)。precision 下界把它们全算误报。_

| 规则 | 来源方法 | 严重度 | 类别 | 置信度 |
|---|---|---|---|---|
| `agent_emitted_empty_reply` ×60 | 流程不变量规则 (Oracle-A) | M | - | - |
| `C-DUP/repeated_reply` ×40 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-ORD/upstream_missing` ×20 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-DEAD/transition_never_taken` ×6 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-DEAD/agent_never_activated` ×2 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `metamorphic:swap_first_two_replies` | 蜕变测试 (Oracle-B) | M | - | - |

### 2.3 漏报 (ground truth 未被任何方法检出)

`R-01`, `R-04`, `R-08`
