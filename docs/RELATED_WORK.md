# RELATED_WORK — 面向多智能体系统的自动化测试（v2）

> v2 更新日期：2026-05-19
> 共扫描 ~60 篇论文/工程，**精读 9 篇全文 + 速读 8 篇**，盘点 30+ 开源工程
> 配套文件：
> - `论文阅读.md` — 17 篇论文逐篇精读 / 摘要笔记（read-paper 框架）
> - `工程生态盘点.md` — 5 类开源生态表 + 选型建议
> - 论文 PDF 不入仓库，直接从 arXiv 取（`arxiv.org/abs/{ID}`），`论文阅读.md` 顶部给了批量下载脚本

---

## 调研落地诚实分层（答辩口径，勿混淆"读过"与"用了"）

| 档 | 调研项 | 在我们代码里的真实状态 |
|---|---|---|
| **真用**（算法在 `auto_tester/` 能跑） | 规约引导的配置变异测试管线（spec→case→变异→fuzz 闭环）；动态不变量挖掘（`invariant_miner.py`）；MAS-IR 多 pass 静态分析（`mas_ir.py`）；蜕变测试（`metamorphic.py`） | 端到端跑通，有真实 violation 产出 |
| **浅用**（思路进了 prompt，算法未复刻） | 属性测试 6-step（写进 `case_generator.py` system prompt 当指令，无 step5→step4 反思回路那种严格闭环）；MAST/AgentRx 故障类（作 Stage2 检测器的分类参照，非接库） | prompt 级借鉴 |
| **参考**（文档列了，代码 0 行 — 标 future work，**不作卖点**） | Who&When Hybrid 失败归因（all-at-once+step-by-step+二分，我们 `oracle_c` 是**单次 LLM-as-Judge 5 类标签**，不是 Hybrid）；CFG/def-use 覆盖；符号执行；program slicing；OpenInference 标准字段对齐 | 仅启发，未实现 |

> 命名口径：对外（项目报告/算法说明/答辩）一律称本方法为「**规约引导的配置变异测试管线**（spec-guided configuration-mutation pipeline）」，思路参考 arXiv:2604.05289 一句带过，不通篇用论文名；`oracle_c` 一律称「**LLM-as-Judge（5 类标签，单次判定）**」，不称 Who&When/Hybrid/SOTA 归因。

---

## 0. v2 相比 v1 的关键更新

| 维度 | v1 | v2 |
|------|----|----|
| 文献深度 | 摘要 + WebSearch 总结 | 9 篇全文精读 + 抽具体公式/分类/数字 |
| 新论文 | 11 篇 | **+6 篇关键论文**：Dissecting Bugs / BMW 结构化测试 / MASEval / AgentVigil / 大规模 MAS 实证 / Causal RCA |
| 工程生态 | 简略提及 | 5 类 30+ 工具，含 star/license/活跃度 |
| 故障分类法 | 单引 MAST | **5 个 taxonomy 跨论文对比表** |
| 落地建议 | 4 条 | **9 条 + 选型 + 避坑** |

**v2 的最关键新发现**：

1. **Dissecting Bugs (arXiv 2604.08906)** —— 在 5 个 agentic framework 中，**AutoGen 是 bug 最多的（146 / 409）**，并给出 10 个具体 GitHub issue 案例
2. **BMW 结构化测试 (arXiv 2601.18827)** —— 工业级 trace+mock+assert 方案，Apache 2.0 开源，思路完全适配本课题
3. **MASEval 实证**：framework 选择对性能影响（avg 12.4 pp）与 model 选择（14.2 pp）几乎相当 —— 我们 3 个 AutoGen SUT 的覆盖率绝对值不能简单互比
4. **OpenInference 标准** 已覆盖 OpenAI/Anthropic/LangChain 等 15+ provider，比 OTel GenAI semconv 更成熟，**字段命名向 `gen_ai.*` / `openinference.*` 对齐零成本**
5. **`pip install agentdash`** —— MAST 14 类故障的官方 Python 包，可以直接 import 当故障标签

---

## 1. 问题域剖析

**任务定义**：给定一个基于 AutoGen / LangGraph / CrewAI 等框架的多智能体系统（MAS），自动生成测试用例 → 执行 → 判定故障 → 输出故障报告。故障范围限定在**应用层（业务代码）和框架层（AutoGen 协调逻辑）**，不查 LLM 本身的能力缺陷。

**关键挑战**（5 条，含来自论文的数字佐证）：

1. **非确定性**：LLM 输出概率性、不可重放。BMW 结构化测试论文用 "sed quis custodiet ipsos custodes?" 形容 LLM-as-Judge 的可信度问题。
2. **状态空间爆炸**：N agents × M tools × K 轮对话。代码覆盖率严重低估测试充分性 —— FLARE 实测 baseline 在 80-550 LoC 的 16 个 SUT 上跑出 76-87% statement coverage，但只能找到 2-6 个 crash bug（vs FLARE 的 61 个 MAS-specific failure）。
3. **故障是涌现的**：MAST 数据集显示 7 个 SOTA MAS 在 1642 trace 上的失败率 41-86.7%，其中 41.8% 是 system design 问题，36.9% 是 inter-agent 协调问题，21.3% 是验证问题 —— 都是单 agent 测不到。
4. **判定难（test oracle）**：自然语言输出没有"正确答案"。AgentFixer 数据：**38% 生产任务失败来自 parsing**。
5. **定位难（attribution）**：Who&When 在 GAIA+AssistantBench 上跑出 SOTA agent-level acc **仅 53.5%**, step-level acc **仅 14.2%**；TRAIL 上 Gemini-2.5-Pro joint acc **仅 11%**。

**边界**：
- 不是 LLM 鲁棒性测试（prompt injection / jailbreak）—— Promptfoo / Garak / AgentVigil 走那条线
- 不是单 agent 评测（AgentBench / GAIA）—— 我们关心**框架层缺陷**
- 不是机器人协同覆盖（physical multi-agent coverage control）—— 同名不同义

---

## 2. 方法分类树（v2 扩展）

按 insight 分四大类，对应"用例生成 → 运行 → 故障诊断"+ "覆盖率指标"。

```
[A. 故障分类法 / Failure Taxonomy] —— 先理解故障长什么样
  ├ A1. 通用 MAS 故障谱：MAST (NeurIPS'25) — 14 模式 / 3 类（设计/对齐/验证），可 pip install
  ├ A2. trace 上细粒度错误：TRAIL (Patronus) — 21 类，148 OpenTelemetry trace
  ├ A3. 失败归因任务化：Who&When (ICML'25 Spotlight) — 形式化"决定性错误"
  ├ A4. AutoGen 等框架内部 bug 实证：Dissecting Bugs (arXiv 2604) — 5 框架 409 bug, 5 层抽象
  └ A5. trajectory 跨域 9 类：AgentRx (Microsoft, 2026-02) — first unrecoverable failure
       └ 大规模仓库实证: When Agents Fail (2601.15232) + Large-Scale MAS Study (2601.07136)

[B. 测试用例生成 / Test Case Generation] —— 怎么产出有效输入
  ├ B1. Coverage-guided fuzzing：⭐FLARE (arXiv 2604.05289, ISSTA'26) — 本课题 SOTA，同机构
  │   └ 4 baseline: LLM-Fuzzer (USENIX'24) / PythonFuzz (AFL 移植) / Frelatage / Atheris
  ├ B2. Metamorphic testing：CodeMetaAgent / ASSURE / Metamorphic Age of LLMs
  ├ B3. Structural testing pyramid：BMW (arXiv 2601.18827) — trace + mock + assert, Apache 2.0
  ├ B4. Spec mining: Formal Spec (arXiv 2310.08535) / Process Observability (arXiv 2505.20127)
  └ B5. Tool-call 场景生成：ALMITA (arXiv 2409.15934)

[C. 覆盖率指标 / Coverage Metrics（命题硬性要求）] —— 区别于代码覆盖率
  ├ C1. Intra-agent coverage：FLARE 定义 — 单 agent 内部行为空间（含 3 类异常）
  ├ C2. Inter-agent coverage：FLARE 定义 — agent 间交互路径空间
  ├ C3. Trace-first per-agent：MASEval (arXiv 2603.08835) — 框架无关 + 独立 message history
  ├ C4. Test Automation Pyramid：BMW — unit (per agent/tool) / integration (multi-agent) / acceptance
  └ C5. 实践派指标：Galileo / GoClaw / Confident AI / AgentOps （非学术严谨，但落地友好）

[D. 故障诊断 / Root Cause Analysis] —— 拿到 trace 后怎么定位 bug
  ├ D1. Trace-based agent diagnosis：AgentRx (Microsoft) — constraint synthesis + auditable log
  ├ D2. Detection → Fix loop：AgentFixer (IBM, 2026) — 15 tool + 2 RC analyzer
  ├ D3. LLM-as-Judge 三方法：Who&When — All-at-once / Step-by-step / Binary search / Hybrid
  ├ D4. Causal inference：arXiv 2509.08682 — Who&When step-acc 推到 36.2%
  ├ D5. LLM-as-Judge 综述：Agent-as-a-Judge survey (arXiv 2601.05111)
  └ D6. Microservice RCA 迁移：MicroRCA-Agent / TAMO / GALR / RC-LLM（领域不同方法可借鉴）
```

---

## 3. 三档代表作清单（v2 扩展到 22 篇）

| 档位 | 年份 | 标题 (简) | 一句话定位 | 链接 | 精读笔记 |
|------|------|----------|-----------|------|---------|
| 经典 | 2023 | AgentBench | 第一个系统评测 LLM-as-agent 的 benchmark, 8 环境 | [arXiv:2308.03688](https://arxiv.org/abs/2308.03688) | - |
| 经典 | 2023 | Formally Specifying LLM Agent Behavior | declarative spec + decoding monitor 早期形式化 | [arXiv:2310.08535](https://arxiv.org/abs/2310.08535) | 论文阅读.md #16 |
| 经典 | 2024 | ALMITA - Automated Test Gen for Tool-Aug LLMs | 客服 agent 测试形式化为 dataset 任务 | [arXiv:2409.15934](https://arxiv.org/abs/2409.15934) | 论文阅读.md #15 |
| 经典 | 2025-03 | **MAST** | **本领域第一份系统故障分类法**，14 模式 / 3 类 | [arXiv:2503.13657](https://arxiv.org/abs/2503.13657) | **论文阅读.md #2** ⭐⭐⭐ |
| SOTA | 2025-05 | TRAIL | OpenTelemetry trace + 21 类错误 + SOTA 仅 11% | [arXiv:2505.08638](https://arxiv.org/abs/2505.08638) | **论文阅读.md #6** ⭐⭐ |
| SOTA | 2025-05 | **Who&When** | **ICML'25 Spotlight**，自动失败归因正式立题，AG2 团队 | [arXiv:2505.00212](https://arxiv.org/abs/2505.00212) | **论文阅读.md #3** ⭐⭐⭐ |
| SOTA | 2025-05 | AgentVigil/AgentFuzzer | MCTS 黑盒红队 fuzz, 71% / 70% 成功率 | [arXiv:2505.05849](https://arxiv.org/abs/2505.05849) | 论文阅读.md #10 |
| SOTA | 2025-05 | Process Observability (agentic) | Process mining + causal discovery on agent trajectory | [arXiv:2505.20127](https://arxiv.org/abs/2505.20127) | 论文阅读.md #14 |
| SOTA | 2025-09 | Causal Inference for Failure Attribution | Who&When step-acc 推到 36.2% | [arXiv:2509.08682](https://arxiv.org/abs/2509.08682) | 论文阅读.md #11 |
| 最新 | 2026-01 | **BMW 结构化测试** | trace + mock + assert + test pyramid, **Apache 2.0 开源** | [arXiv:2601.18827](https://arxiv.org/abs/2601.18827) | **论文阅读.md #8** ⭐ |
| 最新 | 2026-01 | A Survey on Agent-as-a-Judge | LLM-as-Judge → Agent-as-Judge 综述 | [arXiv:2601.05111](https://arxiv.org/abs/2601.05111) | - |
| 最新 | 2026-01 | When Agents Fail (1891 repos) | LangChain/AutoGen/CrewAI 等 100 commits/lib | [arXiv:2601.15232](https://arxiv.org/abs/2601.15232) | 论文阅读.md #12 |
| 最新 | 2026-01 | Large-Scale MAS Study (4.7K issues) | 8 framework, perfective 40.8%, bug 22% | [arXiv:2601.07136](https://arxiv.org/abs/2601.07136) | 论文阅读.md #13 |
| 最新 | 2026-02 | **AgentRx** (Microsoft) | constraint synthesis + 9 类 cross-domain taxonomy | [arXiv:2602.02475](https://arxiv.org/abs/2602.02475) | **论文阅读.md #5** ⭐⭐ |
| 最新 | 2026-03 | **MASEval** | 框架无关评测层 (smolagents/LangGraph/LlamaIndex/CAMEL) | [arXiv:2603.08835](https://arxiv.org/abs/2603.08835) | **论文阅读.md #9** ⭐ |
| 最新 | 2026-03 | AgentFixer (IBM) | 15 validation tool + 2 RC analyzer, 38% failure = parsing | [arXiv:2603.29848](https://arxiv.org/abs/2603.29848) | **论文阅读.md #7** ⭐ |
| 最新 | 2026-03 | Metamorphic Testing in Age of LLMs | agent invocation ordering 不变性 | [arXiv:2603.24774](https://arxiv.org/abs/2603.24774) | 论文阅读.md #17 |
| 最新 | 2026-04 | ⭐⭐⭐ **FLARE** (ISSTA'26 投稿) | **"题目对答案"**：16 AutoGen SUT, 61 unique bug, intra/inter coverage | [arXiv:2604.05289](https://arxiv.org/abs/2604.05289) | **论文阅读.md #1** ⭐⭐⭐ |
| 最新 | 2026-04 | ⭐⭐ **Dissecting Bug Triggers** | **AutoGen 是 5 框架中 bug 最多的（146/409）**, 5 层抽象 | [arXiv:2604.08906](https://arxiv.org/abs/2604.08906) | **论文阅读.md #4** ⭐⭐ |

---

## 4. 工程生态盘点（v2 新增）

详细见 `工程生态盘点.md`。核心结论：

| 类别 | 首推 | 备选 | 避坑 |
|------|------|------|------|
| Observability | AgentOps (AutoGen 官推) | OpenInference + 自己 OTel collector | Langfuse/LangSmith/Phoenix 太重 |
| Eval framework | MASEval 思路参考 | DeepEval / Inspect AI | Promptfoo（偏红队） |
| Trace 标准 | OpenInference (Apache 2.0, 已覆盖 15+ provider) | OTel GenAI semconv | 当前还 experimental 不要全押 |
| 故障分类 | MAST `pip install agentdash` | TRAIL 21 类作补充 | AgentRx 9 类需自实现 |
| Fuzzer | coverage.py + 自实现 fuzz 循环 | Frelatage (type-aware) | LLM-Fuzzer/AgentVigil 红队向 |
| AutoGen | pyautogen ≤0.4 锁版本 | AG2 (ag2ai/ag2) 社区分叉 | autogen v0.4+ 已 maintenance mode |

**关键安装清单**：
```bash
pip install pyautogen==0.4.* coverage agentdash agentops
pip install openinference-instrumentation-openai  # 可选
git clone https://github.com/ag2ai/Agents_Failure_Attribution
git clone https://github.com/multi-agent-systems-failure-taxonomy/MAST
```

---

## 5. 跨论文故障分类法对比（v2 新增）

| 故障维度 | MAST (14类) | FLARE (12根因) | AgentRx (9类) | TRAIL (21类) | Dissecting Bugs (5 root + 9 symptoms) |
|---------|-------------|---------------|--------------|--------------|--------------------------------------|
| 提前结束 | FM-3.1 | System Termination | Plan Adherence | Task Orchestration | Unexpected Execution Sequence |
| 死循环/重复 | FM-1.3 (15.7%) | Max Round / Repetitive Execution | — | Resource Abuse | Concurrency / Unexpected Sequence |
| 工具误用 | — | Tool Invocation (3 子类) | Invalid Invocation / Misinterp Output | Tool Selection / API Error | Action layer faults |
| 信息丢失 | FM-1.4 / FM-2.4 | — | Invention of Information | Context Handling | Cognitive Context Mismanagement |
| 任务跑偏 | FM-2.3 | Prompt Deviation | Intent-Plan Misalignment | Instruction Non-compliance | Orchestration Fault |
| 验证不足 | FM-3.2/3.3 | — | — | — | Missing Check |
| Hallucination | (不专门) | — | Invention of Information | Language-only | Model-Related Fault |

**结论**：没有一个分类法完备。**建议方案**：以 MAST 为主框架（14 类）+ FLARE 12 根因作为子标签 + AutoGen 特定标签（从 Dissecting Bugs 抽出来的）。

---

## 6. 工程落地小结（针对本课题：3 个 AutoGen SUT）

### 可借鉴（直接拿来用）

1. **FLARE 整体 pipeline 是最稳妥路线**（精读笔记见 `论文阅读.md` #1）：
   - 输入 = MAS 源码
   - 步骤 = **Specification Agent + Space Agent 抽 spec → coverage-guided fuzzing → Failure Agent + Judge Agent 双重判定**
   - 4 类故障（Agent Task Execution / Tool Invocation / Agent Relationships / System Termination）+ 12 个子根因
   - 建议复刻"轻量版"，把 intra-agent / inter-agent coverage 直接作为主指标

2. **MAST 14 类故障作为故障报告 schema 底板**：
   - 三大类比例：System Design 41.8% / Inter-Agent Misalignment 36.9% / Task Verification 21.3%
   - `pip install agentdash` 直接用
   - 加 AutoGen-specific tag（从 Dissecting Bugs 抽的 10 个 GitHub issue 抽样：6116 / 6710 / 6308 / 6855 / 5518 / 6730 / 6336 / 4490 / 6531 / 6746）

3. **覆盖率指标用 FLARE 2 维 + 现有 4 维**：
   - 来自 FLARE: intra-agent coverage / inter-agent coverage
   - 来自现有 `coverage_metrics.py`: code / agent / transition / tool / tool_param / exception
   - 来自 BMW Test Pyramid: 区分 unit / integration / acceptance 层
   - 现有 6 维 + FLARE 2 维 = "8 维加权" — 这本身是亮点
   - 建议在报告中画出 coverage-vs-bug-found 曲线证明指标合理性

4. **Trace 采集向 OpenInference 字段命名对齐**（不上 collector）：
   - 当前 `instrument.py` 走 monkey-patch，保留
   - 字段命名向 `gen_ai.tool.name` / `openinference.span.kind="agent"` / `gen_ai.client.token.usage` 等对齐
   - 未来如答辩反馈要求标准化，可平滑迁移到 OTel/OpenInference

5. **故障诊断现状与参考**（诚实口径）：
   - **已实现**：`oracle_c` = 单次 LLM-as-Judge，输出 (category 5 类, severity, confidence, evidence, rationale)，与规则版 Oracle-A / 蜕变 Oracle-B 并行
   - **参考未实现**（future work，不作卖点）：AgentRx 的 constraint synthesis（从文档/代码合成约束逐步检查）；Who&When 的 Hybrid 归因（All-at-once 找 agent + Step-by-step 找 step）—— 我们没做 Hybrid，勿在答辩中宣称

6. **BMW 的 Expect DSL 思路写 oracle**：
   ```python
   Expect(traces).tool_invocations.to_include("get_weather").with_input({"city": "Munich"})
   ```

7. **3 个 SUT 不能横向比较**（MASEval 教训）：
   - framework 选择对性能影响和 model 选择相当（12.4 pp vs 14.2 pp）
   - 3 个 AutoGen SUT 的绝对值不能直接互比，要看 SUT-specific baseline
   - **建议**：每个 SUT 跑覆盖率前先建立"无 fuzz 时的 baseline"，对比的是 delta

### 不适用（看起来对但其实不能直接用）

- **微服务 RCA 系列**（MicroRCA-Agent / TAMO / GALR / RC-LLM）：领域不同，依赖 Prometheus/Jaeger，方法论可借不能搬
- **TRAIL benchmark**：trace 上找 bug 的能力 benchmark，不是测试用例
- **REALM-Bench / AgentBench**：测 LLM 在 agent 任务上的能力，不是测 agent 实现 bug
- **Promptfoo / Garak / AgentVigil**：红队方向，本课题不要求；攻击 prompt 可作 fuzz 变异种子
- **Inspect AI / HAL**：UK AISI 的 frontier eval，方向不一致
- **完全靠 LLM-as-Judge**：Adaline 2025 数据 + Who&When 数据 + TRAIL 数据三方印证 —— **必须混合规则 + heuristic**

### 开放点 / 机会

1. **AutoGen 特定故障谱仍未系统盘点**：
   - Dissecting Bugs 给了 146 个 AutoGen bug 案例，按 5 层抽象分到 Intelligence (25%) / Orchestration (20%) / Action (15%)
   - 我们可专门列一节 "AutoGen-framework-specific failure modes"（GroupChat speaker selection / human_input_mode=ALWAYS 死锁 / register_function 签名不匹配 / 6 个 known AutoGen issue 复现）—— **差异化产出点**

2. **覆盖率聚合分公认配方缺失**：
   - FLARE 给 intra/inter 两独立数字，无 aggregate score
   - 现有 `coverage_metrics.py` 走 6 维加权平均 —— 实际**领先**
   - 配合 BMW Test Pyramid 分层呈现，可作方案设计亮点

3. **Coverage-vs-bug-found 曲线是空白**：
   - 没人画过；高覆盖率不等于高检出率
   - **机会**：在 3 个 SUT 上跑出曲线，证明指标设计合理性

4. **3 SUT × 故障预埋 → 真正复盘**：
   - 命题方说"每个系统都预埋了若干故障"
   - 用 MAST 14 类 / FLARE 12 根因 / Dissecting Bugs 16 根因 三套 schema 对预埋 bug 打标签 → 比较 schema 覆盖度
   - **机会**：方案报告中讨论"哪套 schema 最适合 AutoGen"

5. **IterativeCoding SUT 的 `human_input_mode=ALWAYS` 是坑**：
   - mock 内容直接影响测试有效性
   - **建议**：把 human input mock 策略本身当作"测试输入空间"一个维度，参数化扫描

6. **DeepSeek V4 pro 备选**：
   - API 拿不到时用 codex/Gemini-3-Pro 替代
   - FLARE 论文实证：Gemini-3-Pro 与 GPT-4.1 性能差 <1%（model-agnostic）—— 替代不会大幅影响结果

---

## 7. 检索日志（v2 累计）

| 工具 | 查询 | 关键命中 |
|------|------|---------|
| WebSearch | multi-agent LLM failure taxonomy MAST | MAST 2503.13657 |
| WebSearch | LLM agent fuzzing metamorphic 2024-2025 | FLARE, ASSURE, CodeMetaAgent |
| WebSearch | multi-agent coverage metric | MASEval, Petri net (不相关) |
| WebSearch | LLM agent RCA log trace | MicroRCA-Agent, TAMO, GALR, RC-LLM |
| WebSearch | AutoGen testing benchmark 2025 | REALM-Bench, MASEval, MAESTRO |
| WebSearch | AgentBench tau-bench WebArena | AgentBench, 综述 2503.16416 / 2507.21504 |
| WebSearch | FLARE coverage fuzzing | **FLARE 2604.05289** |
| WebSearch | LLM-as-judge agent failure | Who&When, AgentRx, AgentFixer, TRAIL |
| WebSearch | TRAIL Patronus | TRAIL 2505.08638 |
| WebSearch | Who&When multi-agent attribution | Who&When 2505.00212 (ICML'25) |
| WebSearch | conversation FSM coverage LLM | 结构化测试 2601.18827, ALMITA |
| WebSearch | AutoGen bug GitHub issue empirical | **Dissecting Bugs 2604.08906** (146 AutoGen bug) |
| WebSearch | LLM agent red team prompt injection | AgentVigil 2505.05849 |
| WebSearch | specification mining agent invariant | Formal Spec / Process Observability |
| WebSearch | agent debugging LangSmith Phoenix | observability 工具对比 |
| WebSearch | LangSmith LangFuse Phoenix stars 2026 | Langfuse 21k MIT |
| WebSearch | DeepEval RAGAS Promptfoo Inspect stars | 四家 star + license |
| WebSearch | OpenTelemetry GenAI OpenInference Python | 标准对比 |
| WebSearch | AutoGen AG2 AgentOps Studio | AgentOps 官方推荐 |
| WebFetch | arxiv.org/abs/2604.05289 | FLARE 细节核实 |
| Read (本地) | 17 篇 PDF 文本提取 | 9 篇全文精读 + 8 篇速读 |

---

## 8. 下一步建议（按优先级）

1. **写《方案设计 v0》文档** —— 落到 `auto_tester/` 现状（4 模块：config/instrument/runner/coverage_metrics），把"FLARE pipeline 复刻 + MAST schema + AutoGen 特定标签"具体到模块边界
2. **跑通"FLARE-lite"端到端原型** —— 在 IterativeCoding SUT（最简单）上验证管线
3. **建立 AutoGen-specific 故障种子库** —— 从 Dissecting Bugs 论文给出的 10 个具体 GitHub issue 提取 bug 模式
4. **画 Coverage-vs-Bug-found 曲线** —— 3 SUT 上分别跑，证明 6+2 维加权覆盖率的合理性
5. **跑 MAST 14 类故障打标实验** —— 用 `agentdash` 给 3 SUT 的预埋 bug 自动打 MAST 标签，比较与 FLARE 12 根因 / Dissecting Bugs 16 根因的覆盖差异
6. **DeepSeek V4 pro 不可用兜底**：codex（OpenAI 兼容） + Gemini-3-Pro 备选

---

## 9. 参考文件清单

| 文件 | 内容 | 何时看 |
|------|------|--------|
| `RELATED_WORK.md`（本文） | v2 综合报告 | 写方案设计 / 答辩 / 写报告时 |
| `论文阅读.md` | 17 篇论文精读 + 速读笔记 | 需要某篇论文具体细节时 |
| `工程生态盘点.md` | 5 类 30+ 开源工具 | 选型 / 安装依赖时 |
| arXiv 公开预印本 | 论文原文（仓库不入，给链接） | 验证引用 / 抄公式时直接从 `arxiv.org/abs/{ID}` 取 |
| `2026夏令营命题-软件测试.pdf` | 命题原文 | 检查约束 |
