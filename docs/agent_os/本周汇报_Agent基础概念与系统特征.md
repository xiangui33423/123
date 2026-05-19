# 本周汇报材料：Agent 基础概念与系统特征

> 聚焦学长要求的：Agent是什么、怎么调度、与系统交互(CLI/GUI)、工作流、工业扩展、分类、延迟、计算特征、内存特征
> 所有数据均来自真实论文/基准，标注了来源

---

## 一、Agent 是什么

### 1.1 定义

**LLM Agent = LLM + 感知 + 记忆 + 规划 + 行动**

一个 LLM Agent 不仅仅是一个聊天机器人，而是：
- 能**感知**环境（读取文件、看截屏、解析网页）
- 能**规划**多步任务（分解→排序→执行）
- 能**记忆**历史信息（上下文、经验、知识）
- 能**行动**改变环境（执行代码、点击按钮、调用API）
- 能**自我反思**并修正错误（反馈→重试→改进）

> 来源：Wang et al., "A Survey on Large Language Model based Autonomous Agents" (arXiv:2308.11432, 2023→2025持续更新), Frontiers of Computer Science

### 1.2 Agent 核心循环

```
             ┌──────────────┐
             │   感知环境    │ ← 截屏/文件/API返回/用户指令
             └──────┬───────┘
                    ▼
             ┌──────────────┐
             │   LLM 推理   │ ← 理解+规划+决策
             │  (ReAct循环)  │
             └──────┬───────┘
                    ▼
             ┌──────────────┐
             │   执行动作    │ ← bash命令/点击/API调用/写代码
             └──────┬───────┘
                    ▼
             ┌──────────────┐
             │  观察结果     │ ← stdout/新截屏/API响应
             └──────┬───────┘
                    ▼
                  循环 → 直到任务完成或失败
```

**ReAct 范式** (Yao et al., ICLR 2023, arXiv:2210.03629):
> Thought → Action → Observation → Thought → Action → ...

Agent 在每一步先"想"（Thought），再"做"（Action），然后"看"结果（Observation），循环往复。

### 1.3 与传统软件的区别

| 维度 | 传统软件 | LLM Agent |
|------|---------|-----------|
| 逻辑 | 硬编码规则 | LLM 概率推理 |
| 输入 | 结构化数据 | 自然语言+多模态 |
| 错误处理 | 预定义分支 | 自我反思+重试 |
| 扩展性 | 需改代码 | 换 prompt/工具即可 |
| 不确定性 | 确定性输出 | 概率性输出（同输入不同输出） |

---

## 二、Agent 分类体系

### 2.1 按交互目标分类

| 类型 | 代表 | 交互方式 | 典型任务 |
|------|------|----------|----------|
| **CLI Agent** | SWE-agent, Claude Code, OpenHands | 执行 bash/python | 写代码、修bug |
| **Web Agent** | WebGPT, Mind2Web | 浏览器自动化 | 填表、搜索、购物 |
| **桌面 GUI Agent** | UFO2, Claude Computer Use | 截屏+鼠标键盘 | 操作 Word/Excel/浏览器 |
| **移动 GUI Agent** | Mobile-Agent, AutoGLM, MobileUse | 截屏+触控模拟 | 手机App操作 |
| **具身 Agent** | RoCo, SMART-LLM | 物理传感器+执行器 | 机器人操作 |
| **科研 Agent** | Coscientist, AlphaEvolve | 混合（代码+工具+实验） | 科研发现 |

### 2.2 按架构分类

| 架构 | 说明 | 代表 |
|------|------|------|
| **单 Agent** | 一个 LLM 完成所有步骤 | SWE-agent, Claude Code |
| **多 Agent 协作** | 多个 LLM 角色分工 | MetaGPT, AutoGen, ChatDev |
| **层级 Agent** | HostAgent 分派 → AppAgent 执行 | UFO2 |
| **竞争 Agent** | Agent 间辩论/投票 | ReConcile, ECON |

### 2.3 按规划方式分类

| 方式 | 论文 | 核心思想 |
|------|------|----------|
| ReAct | Yao et al., ICLR 2023 | 交替推理和行动 |
| Chain-of-Thought | Wei et al., NeurIPS 2022 | 逐步推理 |
| Tree-of-Thought | Yao et al., NeurIPS 2023 | 搜索树式探索 |
| Reflexion | Shinn et al., NeurIPS 2023 | 失败后反思+重试 |
| CodeAct | Wang et al., ICML 2024 | 用代码替代文本动作 |

> 分类体系来源：
> - "Agentic AI: Architectures, Taxonomies, and Evaluation" (arXiv:2601.12560, 2026)
> - "Large Language Model Agent Survey" (arXiv:2503.21460, 2025)

---

## 三、Agent 与系统交互方式

### 3.1 命令行交互 (CLI)

**机制**: Agent 生成 bash/python 命令 → 沙箱执行 → 读取 stdout/stderr → 决定下一步

**代表系统**:

| 系统 | 论文/来源 | 特性 |
|------|----------|------|
| **SWE-agent** | arXiv:2405.15793 (Princeton, 2024) | 专为软件工程设计的 Agent-Computer Interface (ACI) |
| **Claude Code** | Anthropic, 2025 | 商业级 CLI agent，CodeAct 范式 |
| **OpenHands** | GitHub 50k+ stars | 开源，CodeAct + Docker 沙箱 |

**SWE-agent 的 ACI 设计** (重要概念):
> 就像人机交互(HCI)设计让人更高效使用电脑一样，ACI 设计让 Agent 更高效使用电脑。
> SWE-agent 不直接用 bash，而是提供定制命令（如 `open`、`edit`、`search_dir`），降低 Agent 出错概率。

### 3.2 GUI 交互——桌面 (模拟鼠标键盘)

**技术链路**:
```
自然语言指令 → LLM 规划 → 截屏 → 多模态 LLM 理解界面
                                          ↓
                          GUI Grounding (定位控件坐标)
                                          ↓
                          生成动作: click(x,y) / type("text") / scroll
                                          ↓
                          执行 → 新截屏 → 循环
```

**两种 Grounding 方式**:
1. **纯视觉**: 只看截屏 → 坐标检测（如 Claude Computer Use, UI-TARS）
2. **混合**: 视觉 + OS 辅助功能 API（如 UFO2 用 Windows UIA）→ 更准确

**UFO2: The Desktop AgentOS** (arXiv:2504.14603, Microsoft, 2025):
- HostAgent（总协调） → AppAgent（每个应用一个Agent）
- 统一 GUI 点击 + 原生 API 调用（比纯 GUI 更可靠）
- 推测性多动作执行：预测动作序列，减少 LLM 调用次数
- 画中画隔离：Agent 和用户可并行操作桌面

### 3.3 GUI 交互——移动端 (模拟人手点击)

**核心挑战**: 手机屏幕小、控件密集、跨 App 操作复杂

| 系统 | 论文 | 平台 | 关键数据 |
|------|------|------|----------|
| **Mobile-Agent-v3/v3.5** | arXiv:2508.15144 / 2602.16855 | Android/iOS | 模块化架构 |
| **MobileUse** | arXiv:2507.16853 | Android | 层级反思 + 物理设备操控 |
| **UI-TARS** | arXiv:2501.12326 | 跨平台 | 端到端：截屏→动作 |
| **AutoGLM** | 智谱AI, 2024.10 | 手机 | 点赞/购物/订票等真实场景 |
| **InfiGUIAgent** | arXiv:2501.04575 | 跨平台 | 多模态通用 GUI Agent |

**相关 Survey**:
- "GUI Agents: A Survey" (arXiv:2412.13501, 2024)
- "LLM-Powered GUI Agents in Phone Automation" (arXiv:2504.19838, 2025)
- 论文合集: https://github.com/OSU-NLP-Group/GUI-Agents-Paper-List

---

## 四、Agent 调度 (怎么调度)

### 4.1 核心问题

> 假设只有一块 GPU，多个 Agent (A, B, C...) 同时需要 LLM 推理，如何调度？

这和操作系统的 CPU 调度是**完全类比**的：

| 传统 OS | Agent OS |
|---------|----------|
| CPU | LLM (GPU) |
| 进程 | Agent |
| 进程调度器 | Agent Scheduler |
| 保存/恢复寄存器 | 保存/恢复 KV-Cache |
| 虚拟内存 | Context Manager |
| 时间片轮转 | Agent 轮转调度 |

### 4.2 AIOS 的调度方案

**论文**: "AIOS: LLM Agent Operating System" (arXiv:2403.16971, **COLM 2025**)

**调度流程**:
1. Agent 发送 prompt 请求 → 进入请求队列
2. **Agent Scheduler** 按策略（FIFO/Round-Robin/优先级）选择下一个请求
3. **Context Manager** 处理切换：
   - 暂停当前 Agent：**保存 KV-Cache 快照**到内存/磁盘
   - 恢复目标 Agent：**加载其 KV-Cache**，继续生成
4. 生成完成 → 返回结果给 Agent

**Context Manager 两种模式**:
- **Text-based**（适用于闭源 LLM）：保存已生成的文本，恢复时重新编码
- **Logits-based**（适用于开源 LLM）：保存 KV-Cache + 搜索树结构，恢复更精确

**★ 关键性能数据**:
- 资源受限场景（单 LLM、多 Agent 并发）：**2.1x 加速**
- 支持最多 **250 个 Agent 并发**
- 支持 ReAct, Reflexion, AutoGen, MetaGPT 等框架的 Agent

### 4.3 GPU 层面的推理调度

更底层的 LLM 推理框架也做调度优化：

| 技术 | 项目 | 核心思想 | 类比 |
|------|------|----------|------|
| **Continuous Batching** | vLLM | 动态插入/移除请求到 batch | 类比 CPU 抢占式调度 |
| **PagedAttention** | vLLM | 分页管理 KV-Cache | 类比 OS 虚拟内存分页 |
| **推测解码** | 多个 | 小模型预测+大模型验证 | 类比 CPU 分支预测 |
| **前缀缓存** | SGLang | 共享 prompt 前缀的 KV-Cache | 类比 OS 写时复制(CoW) |

**PagedAttention 的 OS 类比** (vLLM, Kwon et al., SOSP 2023):
```
传统 OS 内存管理            LLM KV-Cache 管理
页表 (Page Table)      →    KV Block Table
物理页帧               →    GPU 内存块
虚拟地址空间            →    逻辑 KV-Cache
页面置换               →    KV-Cache 换入换出
写时复制 (CoW)         →    共享 Prefix KV-Cache
```

---

## 五、工作流与工业扩展

### 5.1 Agent 工作流模式

| 模式 | 说明 | 代表框架 | 论文 |
|------|------|----------|------|
| **串行链** | A→B→C 顺序执行 | LangChain | — |
| **DAG(有向无环图)** | 并行+依赖关系 | LangGraph | — |
| **循环图** | 带反馈循环的状态机 | LangGraph | — |
| **角色分工** | 每个 Agent 一个角色 | MetaGPT, CrewAI | arXiv:2308.00352 |
| **辩论/投票** | 多 Agent 讨论达成共识 | ReConcile | ACL 2024 |
| **层级委派** | HostAgent → AppAgent | UFO2 | arXiv:2504.14603 |

### 5.2 工业级框架对比

| 框架 | 定位 | 适合场景 | 数据 |
|------|------|----------|------|
| **LangGraph** | 图状态机 | 生产级复杂工作流 | v1.0 (2024底), 400+ 公司(LinkedIn, Uber) |
| **CrewAI** | 角色团队 | 快速原型 | $18M 融资, 100K+ agent/天, 60% Fortune 500 |
| **MetaGPT** | 软件开发 | 代码生成 | ICLR 2024 |
| **AutoGen** | 对话框架 | 多Agent对话 | Microsoft, GitHub数万Stars |
| **OpenAI Agents SDK** | Handoff 模式 | OpenAI 生态 | 2025 |
| **Google ADK** | 层级Agent树 | Google Cloud | A2A 协议, 2025 |

### 5.3 工业扩展趋势

**2024→2026 关键变化**:
1. **从 Demo 到生产**: E2B 沙箱从 4万/月 → **1500万会话/月** (375x 增长)
2. **协议标准化**: MCP (Model Context Protocol, Anthropic) + A2A (Agent-to-Agent, Google)
3. **从单 Agent 到多 Agent**: MetaGPT/CrewAI 在企业中大规模部署
4. **安全意识**: Agent 安全研究从 2023 几乎没有 → 2025 最大子方向(91篇/600+总)

> E2B 数据来源: E2B 官方博客, 2025.03
> MCP: Anthropic, 2024.11 发布

---

## 六、时间延迟特征 ★★★（有数据）

### 6.1 OSWorld 人类 vs Agent 延迟

| 指标 | 人类 | AI Agent | 差距 |
|------|------|---------|------|
| **成功率** | 72.36% | 12.24% (2024初) → **76.26%** (2025.10) | 已超越人类 |
| **完成时间** | ~2 分钟/任务 | **>20 分钟/任务** | **10x 慢** |
| **步骤数** | 最优步数 | 1.4x 最优步数 | 多 40% 冗余步 |

> 来源:
> - OSWorld (arXiv:2404.07972, NeurIPS 2024)
> - OSWorld-Human (arXiv:2506.16042, ICML 2025)
> - Simular Agent S (2025.12), The AGI Company OSAgent (2025.10)

**关键发现** (OSWorld-Human 论文):
> "规划和反思步骤占总延迟的 **75%~94%**，因为它们需要调用 LLM"
> "随着任务步骤增多，每一步的延迟可比开始时 **增加 3 倍**"——因为上下文累积

### 6.2 SWE-bench Agent 延迟

每个软件 Bug 修复任务：
- 需要多次 LLM 调用（阅读代码→定位→修改→测试）
- 典型耗时：**数分钟到十几分钟**
- 主要瓶颈：LLM 推理延迟 × 步骤数

### 6.3 移动端 Agent 延迟

| 基准 | 平均步骤数 | 说明 |
|------|-----------|------|
| AndroidWorld | ~14.3 步 | 较简单，已接近饱和(>90%成功率) |
| MobileWorld | ~27.8 步 | 复杂跨App任务，成功率仅 51.7% |

> 来源: MobileWorld (arXiv:2512.19432, 2025)

### 6.4 延迟来源分解

```
Agent 单步延迟 = LLM 推理时间 + 环境执行时间 + 网络延迟

其中：
├─ LLM 推理 = Prefill时间 + Decode时间
│   ├─ Prefill (处理prompt): ~0.5-2秒 (取决于prompt长度)
│   └─ Decode (生成response): ~2-15秒 (取决于输出长度)
│       → 每token ~20-50ms (Cloud API)
│       → 每token ~5-15ms (本地GPU)
├─ 环境执行: ~0.1-5秒 (bash命令/GUI动作)
└─ 网络: ~50-200ms (API调用)

单步总延迟: ~3-20秒
多步任务 (10-30步): ~30秒 - 10分钟
```

---

## 七、计算特征 ★★★（有数据）

### 7.1 Transformer 推理的两阶段

| 阶段 | 特征 | 瓶颈 | 可并行 |
|------|------|------|--------|
| **Prefill** (处理输入prompt) | 计算密集 (compute-bound) | GPU 算力 | ✅ 高度并行 |
| **Decode** (逐token生成) | 访存密集 (memory-bound) | GPU 显存带宽 | ❌ 串行 |

**计算量公式**:
- Prefill FLOPs ≈ 2 × 参数量 × 输入序列长度
- Decode FLOPs ≈ 2 × 参数量 × 输出token数 (但每token需读取全部参数 → 带宽瓶颈)

**Attention 复杂度**:
- 标准 Attention: **O(n²)** — 序列长度翻倍 → 计算量翻四倍
- Flash Attention: 实际接近 **O(n)** — 但百万token级别仍昂贵

> 来源: Introl Blog, "Long-Context LLM Infrastructure" (2025.12)

### 7.2 KV-Cache 是关键资源

**KV-Cache 大小公式**:
```
KV-Cache = 2 × num_layers × d_model × seq_len × sizeof(dtype)

示例:
- Llama-70B, 4096 seq_len, fp16 → ~40 GB
- Llama-70B, 128K seq_len, fp16 → ~1.28 TB（！）
- 1M tokens 的 KV-Cache → ~15 GB/用户 (with 优化)
```

> 来源: Introl Blog (2025.12): "KV cache for 1M tokens requires ~15GB per user"

**对 Agent 的影响**:
- Agent 多轮对话 → 上下文线性增长 → KV-Cache 持续膨胀
- Agent 调度切换 → 需要保存/恢复 KV-Cache → 开销巨大
- **这就是为什么 AIOS 的 Context Manager 如此关键**

### 7.3 成本特征

| 模型 | 输入价格 ($/1M token) | 输出价格 ($/1M token) |
|------|---------------------|---------------------|
| Claude Opus 4.6 | $5 | $25 |
| Claude Sonnet 4.6 | $3 | $15 |
| GPT-4o | $2.5 | $10 |
| DeepSeek V3 | $0.27 | $1.10 |

**Agent 的成本爆炸问题**:

> "第1轮对话: $0.0018 → 第260轮: **$2.41** (1339x 增长)"
> "用户消息仅占 ~1.3% 的总 token，~98.7% 是系统提示和上下文重放"

> 来源: Rahul Powar, "The Hidden Cost of Hello" (Medium, 2025)

**实际 Agent 运行成本**:
- SWE-bench 单任务 (DeepSeek): ~$1.30
- Claude Code 日常使用: 90%用户 < $12/天
- 8个月重度使用: 100亿 token, ~$15,000

> 来源: vals.ai, Anthropic 官方数据

---

## 八、内存特征 ★★★（有数据）

### 8.1 Agent 记忆分层

类比计算机存储层次：

```
                延迟低/容量小
                    ↑
    ┌───────────────────────────────┐
    │   LLM 上下文窗口 (短期记忆)   │ ← 类比 CPU 寄存器/L1 Cache
    │   128K ~ 1M tokens            │    读取: 0ms (已在attention中)
    └───────────────┬───────────────┘
                    ↓
    ┌───────────────────────────────┐
    │   RAG 检索 (工作记忆)         │ ← 类比 RAM
    │   向量数据库 + 检索            │    读取: ~100ms (检索+拼接)
    └───────────────┬───────────────┘
                    ↓
    ┌───────────────────────────────┐
    │   持久化存储 (长期记忆)        │ ← 类比 硬盘/SSD
    │   数据库/文件系统               │    读取: ~1-10s (加载+处理)
    └───────────────────────────────┘
                    ↓
                延迟高/容量大
```

### 8.2 上下文窗口：Agent 最关键的内存约束

| 模型 | 上下文窗口 | 实际有效利用 |
|------|-----------|-------------|
| GPT-4o | 128K tokens | — |
| Claude Opus 4.6 | 1M tokens | — |
| Gemini 2.5 Pro | 1M tokens | — |

**但**: 名义窗口 ≠ 有效利用

> "Lost in the Middle" 现象: 信息放在上下文中间位置时，性能下降 **~40%**
> 来源: Liu et al., "Lost in the Middle" (2023); Introl Blog (2025)

**Agent 上下文膨胀问题**:
> 多轮对话 → 100K tokens 以上后，记忆系统比长上下文更划算 (约10轮后 break-even)
> 来源: "Beyond the Context Window" (arXiv:2603.04814, 2026)

### 8.3 MemOS：记忆操作系统

**论文**: "MemOS: A Memory OS for AI System" (arXiv:2507.03724, 2025)

**核心组件**:
- **MemCube**: 记忆基本单元，封装内容+元数据（来源、版本、置信度）
- **MemScheduler**: 动态调度最相关记忆（类比 OS 内存调度器）
- 三种记忆类型：参数级（模型权重）、激活级（KV-Cache）、文本级（RAG）

**★ 性能数据**:
- LoCoMo 基准时间推理：比 OpenAI 全局记忆 **提升 159%**
- 整体准确率：**提升 38.97%**
- Token 开销：**减少 60.95%**

### 8.4 记忆的核心论文

| 论文 | 年份 | 关键贡献 |
|------|------|----------|
| CoALA (arXiv:2309.02427) | TMLR 2024 | 认知架构框架，定义记忆/行动/决策模块 |
| A-Mem (arXiv:2502.12110) | 2025 | Zettelkasten 笔记法启发的主动式记忆 |
| Memory-R1 (arXiv:2508.19828) | 2025 | RL 驱动的记忆管理 |
| MemOS (arXiv:2507.03724) | 2025 | Memory OS 概念 |
| Agentic Memory (arXiv:2601.01885) | 2026 | 统一 LTM+STM, 比静态 RAG 提升 +13.9%~+21.7% |

---

## 九、隔离与安全

### 9.1 沙箱隔离

Agent 需要执行代码/操作系统 → 必须隔离

| 方案 | 安全等级 | 启动速度 | 代表 |
|------|----------|----------|------|
| Docker 容器 | 中（共享内核） | ~1s | 通用方案 |
| gVisor | 中高（用户态内核） | 较快 | Google |
| **MicroVM (Firecracker)** | **高**（独立内核） | **~150ms** | **E2B**, AWS Lambda |
| 完整 VM | 最高 | ~10s | 传统虚拟机 |

**E2B 规模数据**:
- 2024.03: 4万沙箱/月 → 2025.03: **1500万沙箱/月** (375x)
- ~50% Fortune 500 公司在用

> "容器不是安全边界" — 共享内核 → 一个漏洞可逃逸到所有租户
> MicroVM 每个沙箱独立内核 → 硬件级隔离

### 9.2 Agent 安全威胁分类

| 攻击类型 | 代表论文 | 机制 |
|----------|---------|------|
| 提示注入 | INJECAGENT (2024) | 外部内容植入恶意指令 |
| 后门攻击 | AgentPoison (NeurIPS 2024) | 污染 RAG 知识库 |
| 多Agent传播 | Agent Smith (2024) | 一张图感染百万 Agent |
| 隐私泄露 | MEXTRA (2025) | 从 Agent 记忆提取隐私 |

---

## 十、核心数据一览表 (汇报可直接引用)

| 指标 | 数据 | 来源 |
|------|------|------|
| SWE-bench 最高成功率 | 87.6% (Claude Opus 4.7) | vals.ai, 2026.04 |
| SWE-bench 2025初 | ~65% | vals.ai |
| OSWorld 人类成功率 | 72.36% | arXiv:2404.07972 |
| OSWorld 初始最高 | 12.24% (GPT-4V) | arXiv:2404.07972 |
| OSWorld 当前最高 | 76.26% (OSAgent) | AGI Company, 2025.10 |
| OSWorld Agent延迟 vs 人类 | 20分钟 vs 2分钟 (**10x**) | arXiv:2506.16042 |
| 延迟中LLM占比 | **75%~94%** | arXiv:2506.16042 |
| 步骤数膨胀 | Agent多用 **1.4x** 步 | arXiv:2506.16042 |
| 上下文成本膨胀 | 第1→260轮: **1339x** | Medium, 2025 |
| KV-Cache@1M tokens | ~15 GB/用户 | Introl, 2025 |
| 注意力复杂度 | O(n²) | Vaswani et al., 2017 |
| 上下文中间信息损失 | ~40% | Liu et al., 2023 |
| MemOS vs OpenAI记忆 | +159% 时间推理, -60.95% token | arXiv:2507.03724 |
| AIOS 加速比 | 2.1x | arXiv:2403.16971 |
| AIOS 最大并发 | 250 Agent | arXiv:2403.16971 |
| E2B 沙箱增长 | 4万→1500万/月 (375x) | E2B, 2025.03 |
| AndroidWorld 步骤数 | ~14.3 步/任务 | arXiv:2512.19432 |
| MobileWorld 步骤数 | ~27.8 步/任务 | arXiv:2512.19432 |
| AndroidWorld 成功率 | >90% (已饱和) | arXiv:2512.19432 |
| MobileWorld 成功率 | 51.7% | arXiv:2512.19432 |
| Agent 安全论文占比 | 91/600+ = **15.2%** (最大子方向) | Awesome-Agent-Papers |

---

## 附录：本报告引用的全部论文

### Agent OS / 调度
1. AIOS: LLM Agent Operating System — arXiv:2403.16971, COLM 2025
2. UFO2: The Desktop AgentOS — arXiv:2504.14603, Microsoft, 2025
3. MemOS: Memory OS for AI — arXiv:2507.03724, 2025
4. vLLM/PagedAttention — Kwon et al., SOSP 2023

### Agent 交互
5. SWE-agent — arXiv:2405.15793, Princeton, 2024
6. CodeAct — arXiv:2402.01030, ICML 2024
7. OSWorld — arXiv:2404.07972, NeurIPS 2024
8. OSWorld-Human — arXiv:2506.16042, ICML 2025
9. Mobile-Agent-v3 — arXiv:2508.15144, 2025
10. MobileUse — arXiv:2507.16853, 2025
11. UI-TARS — arXiv:2501.12326, 2025
12. MobileWorld — arXiv:2512.19432, 2025
13. GUI Agents Survey — arXiv:2412.13501, 2024
14. Phone Automation Survey — arXiv:2504.19838, 2025

### Agent 框架
15. MetaGPT — arXiv:2308.00352, ICLR 2024
16. AutoGen — arXiv:2308.08155, COLM 2023
17. ReAct — arXiv:2210.03629, ICLR 2023

### Agent 记忆
18. CoALA — arXiv:2309.02427, TMLR 2024
19. A-Mem — arXiv:2502.12110, 2025
20. Memory-R1 — arXiv:2508.19828, 2025
21. Agentic Memory — arXiv:2601.01885, 2026
22. Beyond the Context Window — arXiv:2603.04814, 2026

### Agent 安全
23. AgentPoison — NeurIPS 2024
24. Agent Smith — arXiv:2402.08567, 2024
25. INJECAGENT — 2024

### Survey 综述
26. Autonomous Agents Survey — arXiv:2308.11432, 2023→2025
27. LLM Agent Survey — arXiv:2503.21460, 2025 (Awesome-Agent-Papers 配套)
28. Agentic AI Taxonomy — arXiv:2601.12560, 2026

### 计算/成本
29. Lost in the Middle — Liu et al., 2023
30. Long-Context Infrastructure — Introl Blog, 2025
31. Context Engineering — Anthropic Blog, 2025
32. Token Cost Analysis — SiliconData, 2026

---

*生成时间: 2026-04-28*
*所有论文均为真实已发表/预印本，arXiv ID 可直接访问*
