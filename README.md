# sii-autogen-tester-2026

上海创智学院 2026 夏令营 · **面向多智能体系统的自动化测试方法** 课题实现。

> 这个 README 同时充当交付文档（HANDOFF）。clone 后按"快速开始"一节就能跑通 smoke。
> 详细做题过程见 `DEVLOG.md`（按时间倒序记录每一版的决策、踩坑、改进方向）。

## 课题目标

为基于 AutoGen 框架的多智能体系统设计一套通用自动化测试方案，含 3 个核心环节：

1. **测试用例生成** —— 自动解析被测系统的代码与文档，生成覆盖不同状态/行为的用例
2. **测试运行** —— 自动执行用例并判定通过与否
3. **故障诊断** —— 根据运行结果判定系统是否含故障，生成故障报告

**故障范围**：仅限**应用层（业务代码）**与**框架层（AutoGen）**，不查 LLM 本身的幻觉。

## 当前完成度 (v0.3 step 3)

| 模块 | 状态 |
|---|---|
| **runner** (跑 SUT + mock + 行覆盖) | ✅ in-process（subprocess 隔离推 v0.4） |
| **trace** (OpenInference + OTel 采集) | ✅（reply span 缺数据，known limitation） |
| **Oracle-A** (4 条流程不变量) | ✅ |
| **`shim 即 oracle`** (兼容层触发自动产 violation) | ✅ |
| **output_schema** (字段/语法/值约束) | ✅ |
| **coverage** (7 维：code/agent/transition/tool/tool_param/exception/output_schema) | ✅ |
| **pipeline** (cases→runner→oracle→coverage→JSON+MD report) | ✅ |
| **Oracle-B** 变形 / mutation testing | ❌ v0.4 |
| **Oracle-C** LLM-as-judge / generator 自动产 case | ❌ v0.4（**需 SII 网络**接 DeepSeek） |

**实测命中（SUT 1 IterativeCoding + SUT 3 simple_autogen 共 7 个 case）**：

| Case | 故意做错 | oracle 直接命中 | 评级 |
|---|---|---|---|
| `iter_happy` | (无) | 3 compat_shim | 0 真违规 |
| `iter_no_function_call` | I-04 | `required/non_empty:master_plan` | ✅ |
| `iter_empty_coder` | I-19 | `script_v1_no_undefined_names` + `agent_emitted_empty_reply` | ✅ |
| `iter_bad_fence` | I-01 silent | `script_v1_no_undefined_names` (AST 检 undefined `nt`) | ✅ |
| `finance_happy_empty_data` | F-04 | `not_all_zero:financial_metrics` | ✅ |
| `finance_llm_busy` | F-13 | `forbidden:investment_advice` ("服务繁忙") + F-04 | ✅ |
| `finance_empty_data_analyst` | F-13 变体 | `agent_emitted_empty_reply` | ✅ |

跨 2 SUT 共 7 case 全部命中，**0 误报**。SUT 2 (research-agents) 因 hardcoded `assistant_id` + 私有 Airtable URL 本身就跑不起来——这本身是其 H 级 bug，记录在 `bugs_suspected.md`。

## 仓库结构

```
.
├── auto_tester/             # 我们的测试方案本体
│   ├── __init__.py          # 模块说明
│   ├── config.py            # LLM 后端配置（含 sii_pro / sii_flash preset）
│   ├── trace.py             # OpenInference + OTel → 归一化 Event 流
│   ├── runner.py            # 跑单 case + mock human input/tools + 行覆盖
│   ├── mock_llm.py          # patch ConversableAgent.generate_oai_reply 派发固定 reply
│   ├── sut_shim.py          # 旧 pyautogen 0.2.x SUT 在 ag2 0.12 下的兼容层 (+ shim 即 oracle)
│   ├── oracle.py            # Oracle-A 流程不变量（4 条）
│   ├── coverage.py          # 7 维覆盖率聚合（含 output_schema）
│   └── pipeline.py          # 串通 cases → runner → oracle → coverage → JSON+MD report
│
├── AutoGen_IterativeCoding-main/    # SUT 1（迭代式代码生成，pyautogen 0.2.x 风格）
├── research-agents-3.0-main/        # SUT 2（研究 agent，跑不起来，bug 状态）
├── autogen-financial-analysis-main/ # SUT 3（金融分析，含 simple_autogen/ 简化版）
├── *.zip                            # 三个 SUT 的官方 zip 副本（重解可还原原版）
│
├── bugs_suspected.md        # 三 SUT 共 37+ 条候选故障，5 类标签 + H/M/L 严重度，pipeline 调参的 ground truth
├── DEVLOG.md                # 按时间倒序的过程记录，每个 v0.x 一段
├── docs/sii_openapi.md      # SII 学院 OpenAPI 模型清单 + 调用模板（无 key）
├── 2026夏令营命题-软件测试.pdf       # 命题原文
├── requirements.txt         # pip 依赖
└── README.md                # 这个文件
```

## 快速开始

```bash
# 0. 如果之前 shell / git 配过代理（典型症状：clone 报 "Connection refused" 7890 端口），
#    先清掉（SII 平台和 GitHub 都不应该走本机代理）
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
git config --global --unset http.proxy 2>/dev/null
git config --global --unset https.proxy 2>/dev/null

# 1. clone
git clone https://github.com/huxinyuan1215/sii-autogen-tester-2026.git
cd sii-autogen-tester-2026

# 2. venv（Python 3.10+）
#    Debian/Ubuntu 系统第一次跑可能要：sudo apt install -y python3-venv
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

# 3. 跑 smoke 验证 pipeline 端到端（不需要真 LLM，全部 mock）
.venv/bin/python smoke_basic.py     # 简化 case：双 ConversableAgent + tool error
.venv/bin/python smoke_iter.py      # SUT 1: IterativeCoding × 4 case
.venv/bin/python smoke_finance.py   # SUT 3: simple_autogen × 3 case

# 4. 看报告
cat runs/v03_iter_full/report.md
cat runs/v02b_finance/report.md
```

完整 pipeline 离线运行——**不需要真 LLM**，所有 LLM 调用被 `mock_llm.py` 替换为固定 reply。

### setup 常见报错

| 报错 | 原因 | 解法 |
|---|---|---|
| `Failed to connect to 127.0.0.1:7890` 或 `172.x:7890` | shell/git 配了代理但代理没开 | 执行步骤 0 清代理 |
| `ensurepip is not available` / `apt install python3.10-venv` | 系统没装 venv 工具 | `sudo apt install -y python3-venv` |
| `error: externally-managed-environment` (PEP 668) | 没用 venv 直接 pip | 必须先 `python3 -m venv .venv` 再用 `.venv/bin/pip` |
| `SSL_ERROR_SYSCALL` 调 SII endpoint | DNS 走 Tailscale / 公网解析不到 SII 内网域名 | 必须在 **SII 校园网** 下跑（公网 DNS 查不到 `*.openapi-sj.sii.edu.cn`） |

## 在 SII 网络下激活真 LLM

> 当前所有 LLM 调用都是 mock。SII 学院 OpenAPI endpoint（`*.openapi-sj.sii.edu.cn`）的域名**只在 SII 校园网内可解析**，外网 DNS 查不到。所以真接 LLM 必须在 SII 网络下跑。
>
> v0.4 上 Oracle-C / generator 时才真用 LLM；当前阶段配 key 后不影响行为。

题目方给的两个模型分工（已写在 `config.py` 的 `_PRESETS`）：

| 角色 | model | endpoint |
|---|---|---|
| **被测系统侧** (SUT 内部 LLM) | `ds-v4-flash` | `https://ds-v4-flash-w8a8-vllm-ascend.openapi-sj.sii.edu.cn/v1` |
| **测试方案侧** (Oracle-C / generator) | `ds-v4-pro` | `https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1` |

激活步骤（SII 网络下）：

```bash
# 1. 把题目方文档里的两个 INF_API_KEY 设为环境变量
export TARGET_LLM_API_KEY="<flash key 从题目方文档复制>"
export TESTER_LLM_API_KEY="<pro key 从题目方文档复制>"

# 2. 验证连通（v0.4 之前可手动验证一下；v0.4 上 Oracle-C 时会自动调）
curl https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TESTER_LLM_API_KEY" \
  -d '{"model":"ds-v4-pro","messages":[{"role":"user","content":"ping"}],"max_tokens":5}'

# 3. 切到本地 ollama 跑 qwen2.5-coder（备用，命题指定的本地后端）
export TARGET_LLM_BACKEND=ollama   # 用 http://localhost:11434/v1 + qwen2.5-coder:7b
```

**注意：API key 严禁 commit 进 git**——只用环境变量传，不写代码 / 文档。

## 已知限制（v0.4 待修）

1. **OpenInference 采不到 reply span**：`mock_llm` patch 在 `ConversableAgent.generate_oai_reply`，覆盖了 OpenInference 的 hook 链。所以覆盖率维度 `transition` / `agent` 在 mock 模式下数据缺失（trace 里只有 tool/exception，没 reply）。修法：mock 改 patch 更低层 `OpenAIWrapper.create`，让 OpenInference instrument 链跑完整。
2. **subprocess 隔离没做**：runner 是 in-process，SUT 极端崩可能挂主进程（目前没观察到）。v0.4 加 subprocess + timeout。
3. **generator 还是 hardcoded `TestCase`**：v0.4 接 DeepSeek V4 pro 后让 LLM 静态扫 SUT 自动产 case。
4. **Oracle-B / Oracle-C 未做**：变形测试 / mutation / LLM-as-judge 都是 v0.4。
5. **SUT 1 的 `n_code_iterations=1`**：smoke 把 SUT 1 默认的 10 轮迭代砍成 1 轮（不动 SUT 源码，改 instance attr），避免 mock 序列爆炸。真 LLM 模式可以恢复 10 轮。

## 三个 SUT 的特殊情况

| SUT | 状态 | 备注 |
|---|---|---|
| **SUT 1** IterativeCoding | 老 pyautogen 0.2.x 风格 | 多处 ag2 0.12 不兼容（`request_timeout` / `model` 顶层 kwarg / `code_execution_config` 默认 docker），靠 `sut_shim` 抹平 |
| **SUT 2** research-agents | **不能跑** | hardcoded `assistant_id`（别人 OpenAI 账号下不存在）+ 私有 Airtable URL，本身是 H 级 bug；oracle 看到的就是"系统初始化都崩" |
| **SUT 3** simple_autogen | 较新 ag2 风格 | 题目方手写的简化版，蕞少不兼容；shim 几乎不触发，业务 bug 靠 output_schema 抓 |

`bugs_suspected.md` 里 37+ 条候选故障按 5 类标签（`app` / `framework` / `app-llm-fallback` / `pure-llm` / `unknown`）+ H/M/L 严重度全部列了，作为 pipeline 调参的 ground truth。

## 设计要点

**3 类 Oracle 并行（v0.3 已做 A，B/C 待 v0.4）**：

- **Oracle-A · 流程不变量**：跟 LLM 输出无关、必须为真的硬约束（max_round / tool args parseable / no silent error / agent not empty reply）—— 抓应用层 + 框架层 bug 的主力
- **Oracle-B · 变形测试**：同 SUT 跑 N 次输入变换，比较输出关系；mutation testing 度量测试集发现 bug 能力
- **Oracle-C · LLM-as-judge**：DeepSeek V4 pro 看 trace + 任务描述，结构化输出 5 类标签 + 置信度 + 证据，**幻觉不滤掉而是分类记录**

**3 类覆盖率分开看，不做单一加权 score**（评审看分项比看总分有用）：

- 结构覆盖：代码行 / agent 激活率 / speaker 转移
- 行为覆盖：工具调用 / 异常类型 / 终止路径分布
- 故障空间覆盖：oracle 违反多样性 / 模式库命中 / mutation 存活率

**关键发现 · "shim 即 oracle"**：测试方案为兼容老 SUT 在新 ag2 上做的 monkey-patch（`sut_shim.py`），**每次触发都暗示一个 SUT 兼容性 bug**——把 `COMPAT_TRIGGERS` 转 `Violation` 直接进报告，意外强大。具体看 `DEVLOG.md` v0.2b · part 2 段。

## 设计文档 / 过程记录

- `DEVLOG.md` —— 按时间倒序的版本日志，每个 v0.x 一段（决策 / 实测 / 踩坑 / 后续）
- `bugs_suspected.md` —— 候选故障 ground truth（37+ 条）
- `docs/sii_openapi.md` —— SII OpenAPI 模型清单 + 调用模板
- `2026夏令营命题-软件测试.pdf` —— 命题原文（水印过的个人副本，**不要外传**）

## 当前 git log

```
v0.3 step 3: SUT 1 output_schema 规则（AST undefined names 抓 I-01 silent bug）
v0.3 step 2: shim 注入 trace event 修屏蔽 bug + SII endpoint 接入
v0.3 step 1: output_schema 接入 pipeline → 抓到 F-04 + F-13
v0.2b · part 3: SUT 3 (simple_autogen) 零修改泛化跑通
v0.2b · part 2: 4 故障注入 + COMPAT_TRIGGERS 接入 → "shim 即 oracle"
v0.2b · part 1: IterativeCoding happy-path 跑通 + 4 个 SUT bug 候选
v0.2a: oracle-centric 重组 + 最小端到端 pipeline 跑通
v0.1.1: SUT 还原 + ground truth 草稿 + output_schema 第 7 维
v0.1: scaffold — trace 插桩 / runner / 6 维覆盖率 / 多 backend 配置
```

## v0.4 接力点

按价值/工作量排序：

1. **修 OpenInference 兼容**：mock_llm 改 patch `OpenAIWrapper.create`，让 reply span 恢复，coverage 报告完整
2. **接 SII 真 LLM**（要在 SII 网络下）：先 Oracle-C 的 LLM-as-judge（用 DeepSeek V4 pro 看 trace 给 5 类标签 + 置信度），再 generator（让 LLM 静态扫 SUT 源码自动产 case）
3. **Oracle-B 变形 + mutmut mutation testing**：故意改 SUT 一行，看测试集能否检出，给出 mutation score 作为方案有效性硬指标
4. **subprocess 隔离 + 超时**：让 runner 安全跑可能崩主进程的 SUT
5. **报告生成**：把交付要求的项目报告（方案设计 / 覆盖率指标 / 三 SUT 结果 / 效果分析 + 改进计划）从 DEVLOG 提炼成正式版

## 工作流约定

- **不改 SUT 源码**（命题强约束）—— 所有兼容性问题通过 `sut_shim.py` 在测试方案侧解决
- **不 commit secrets**（API key 等靠环境变量传）
- **每个版本必须有 DEVLOG 段**（启动时写 in-progress，完成定稿，commit message 对齐版本号）
- **不报"自测分数"为评测分数**：当前 7/7 命中是我们自造 case + ground truth 是静态扫的猜测，真实评测由评委对照他们的预埋清单算，记录在报告里时要明确标注
