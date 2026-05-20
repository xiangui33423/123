# 故障报告 — SUT1: AutoGen_IterativeCoding (迭代式代码生成)

> 来源: FLARE 自动产线 (通用 pipeline)
> 测试方案完全自动化, 从生成用例到本报告无人工干预

## 1. 测试覆盖率 (7 维自定义指标)

- **综合覆盖率 (aggregate_score)**: **0.0994** (取自 reflect_r0_c2)

| 维度 | 覆盖情况 |
|---|---|
| agent | ratio=0.0, covered=0 项 |
| transition | ratio=0.0, covered=0 项 |
| tool | ratio=0.0, covered=0 项 |
| tool_param_buckets | {} |
| exception_kinds | [] |
| code | ratio=None, covered=0 项 |
| output_schema | {"rules_total": 6, "rules_checked": 6, "violated_rules": ["non_empty:master_plan", "required:master_plan", "sut_internal |
| fault_class | ratio=0.1111111111111111, covered=1 项 |
| unexpected_transitions | {"observed_not_in_spec": [], "count": 0} |

跨所有 fuzz iter 累计覆盖 (并集):
- agent: 4 项
- transition: 6 项
- tool: 1 项
- tool_param_buckets: 1 项
- exception_kinds: 0 项
- output_schema_violated: 4 项

## 2. 故障报告

- violation 总数: **66** (按 (rule, 来源) 去重后 = **18 个不同根因簇**)
- 命中 ground truth (真实故障): **10/12** (recall=0.833)
- precision 下界: **0.727** (假设所有未匹 GT 的 violation 都是误报, 实际更高)

### 2.0 根因簇概览 (top 8)

| 出现次数 | 规则 | 来源方法 |
|---|---|---|
| 12 | `compat_shim:LLMConfig.dropped` | 兼容 shim 触发 (框架版本问题) |
| 6 | `C-TERM/premature_no_tool_output` | MAS 协作故障结构化检测 (C-*) |
| 5 | `output_schema:required:master_plan` | 输出 schema 校验 |
| 5 | `output_schema:non_empty:master_plan` | 输出 schema 校验 |
| 5 | `output_schema:sut_internal_exception` | 输出 schema 校验 |
| 5 | `C-DUP/repeated_reply` | MAS 协作故障结构化检测 (C-*) |
| 5 | `C-ORD/inverted_order` | MAS 协作故障结构化检测 (C-*) |
| 4 | `C-TERM/unaware_of_termination` | MAS 协作故障结构化检测 (C-*) |

### 2.1 检测到的真实故障 (匹配 ground truth)

| 命中 GT | 规则 | 来源方法 | 严重度 | 类别 | 置信度 | 证据摘录 |
|---|---|---|---|---|---|---|
| **I-01** | `output_schema:script_v1_no_undefined_names` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "script_v1 SyntaxError: invalid character '—' (U+2014) @ line 1", "d |
| **I-02** | `output_schema:sut_internal_exception` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "SUT internal exception caught: TypeError: unsupported operand type( |
| **I-03** | `output_schema:sut_internal_exception` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "SUT internal exception caught: TypeError: unsupported operand type( |
| **I-04** | `output_schema:required:master_plan` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "missing master_plan", "desc": "output 必须包含字段 master_plan"} |
| **I-10** | `static_lint:blocking_input_in_speaker_selector` | MAS-IR 多 pass 静态分析 | H | app | 1.0 | {"func": "select_speaker", "file": "AndyTools.py", "line": 74, "msg": "函数 'selec |
| **I-13** | `output_schema:sut_internal_exception` | 输出 schema 校验 | M | app | 0.9 | {"verdict": "SUT internal exception caught: TypeError: unsupported operand type( |
| **I-16** | `compat_shim:LLMConfig.dropped` | 兼容 shim 触发 (框架版本问题) | M | framework | 0.8 | {"trigger": "LLMConfig.dropped:request_timeout", "count": 1} |
| **I-17** | `compat_shim:LLMConfig.dropped` | 兼容 shim 触发 (框架版本问题) | M | framework | 0.8 | {"trigger": "LLMConfig.dropped:model", "count": 1} |
| **I-18** | `C-TERM/premature_no_tool_output` | MAS 协作故障结构化检测 (C-*) | M | app | 1.0 | {"expected_tools": ["write_settled_plan", "write_latest_iteration"], "n_tool_cal |
| **I-19** | `static_lint:missing_max_consecutive_auto_reply` | MAS-IR 多 pass 静态分析 | M | framework | 1.0 | {"agent_name": "programmer", "kind": "AssistantAgent", "file": "IterativeTools.p |

### 2.2 误报候选 (18 条, 需人工 review)

_这些 violation 没匹到 ground truth 关键词。可能是误报, 也可能是 GT 清单没列的真 bug (cold audit 已证 GT 不全)。precision 下界把它们全算误报。_

| 规则 | 来源方法 | 严重度 | 类别 | 置信度 |
|---|---|---|---|---|
| `C-DUP/repeated_reply` ×5 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-ORD/inverted_order` ×4 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-TERM/unaware_of_termination` ×4 | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `static_lint:missing_max_consecutive_auto_reply` ×3 | MAS-IR 多 pass 静态分析 | M | - | - |
| `C-ORD/upstream_missing` | MAS 协作故障结构化检测 (C-*) | M | - | - |
| `C-DEAD/transition_never_taken` | MAS 协作故障结构化检测 (C-*) | M | - | - |

### 2.3 漏报 (ground truth 未被任何方法检出)

`I-08`, `I-15`

## 3. LLM 反思迭代记录 (自动闭环)

主 fuzz 循环跑完后, 测试方案自动聚合覆盖缺口喂回 V4-Pro 产针对性补充用例:

| 轮 | 反思产的 case | 任务 | 新增覆盖Δ | violation |
|---|---|---|---|---|
| 0 | reflect_r0_c0 | 攻击覆盖缺口：[manager] 在迭代阶段读取 MasterPlan.txt 之前必须已存在；构造 | +0 | 2 |
| 0 | reflect_r0_c1 | 攻击覆盖缺口：[manager] retrieve_latest_iteration()/retri | +0 | 2 |
| 0 | reflect_r0_c2 | 攻击覆盖缺口：[planner] write_settled_plan(the_plan) 调用参数 | +0 | 8 |
