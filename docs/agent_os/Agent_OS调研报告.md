# Agent OS 调研报告：概念、架构、调度、交互与性能特征

> 本报告聚焦 Agent Operating System 概念、Agent Runtime、资源调度与隔离、与系统交互方式、性能数据，作为周五汇报的核心素材。
> 与"研究报告.md"（论文库全景）和"深度分析报告_原文精读版.md"（论文精读）互补。

---

## 目录

1. [Agent OS 概念与核心论文](#一-agent-os-概念与核心论文)
2. [Agent 与系统交互方式](#二-agent-与系统交互方式)
3. [Agent Runtime 与资源调度](#三-agent-runtime-与资源调度)
4. [沙箱隔离与安全](#四-沙箱隔离与安全)
5. [Agent 工作流与编排框架](#五-agent-工作流与编排框架)
6. [Agent 记忆管理](#六-agent-记忆管理)
7. [性能特征：延迟、计算、成本数据](#七-性能特征延迟计算成本数据)
8. [Agent 分类体系与Survey论文](#八-agent-分类体系与survey论文)
9. [主要开源项目对比](#九-主要开源项目对比)
10. [PPT 汇报建议框架](#十-ppt-汇报建议框架)

---

## 一、Agent OS 概念与核心论文

### 1.1 什么是 Agent OS？

**Agent OS（智能体操作系统）** 是借鉴传统操作系统思想，为 LLM Agent 提供调度、内存管理、上下文管理、权限控制、工具管理等系统级服务的软件层。核心思想：**将 LLM 视为"CPU"，Agent 视为"进程"，Agent OS 负责资源分配和生命周期管理。**

传统 OS 的类比：

| 传统 OS | Agent OS | 功能 |
|---------|----------|------|
| CPU | LLM | 核心计算单元 |
| 进程 | Agent | 应用实例 |
| 进程调度器 | Agent Scheduler | 决定哪个 Agent 获取 LLM 推理时间 |
| 虚拟内存 | Context Manager | 上下文窗口管理、快照恢复 |
| 文件系统 | Storage Manager | Agent 持久化存储 |
| 权限管理 | Access Manager | Agent 间隔离、数据安全 |
| 系统调用 | AIOS SDK | Agent 调用底层服务的接口 |

### 1.2 核心论文

#### ★★★★★ AIOS: LLM Agent Operating System
- **论文**: arXiv:2403.16971, **COLM 2025**
- **作者**: Kai Mei, Xi Zhu, Wujiang Xu, Wenyue Hua 等 (Rutgers University)
- **GitHub**: https://github.com/agiresearch/AIOS
- **链接**: https://arxiv.org/abs/2403.16971

**架构要点**：
- **AIOS Kernel** 独立于传统 OS Kernel，专门处理 LLM 相关服务
- **Agent Scheduler**: 调度 Agent 请求到 LLM，支持 FIFO/RR/优先级策略
- **Context Manager**: 支持 LLM 中间生成状态的快照(snapshot)和恢复(restore)，管理上下文窗口
- **Tool Manager**: 管理 Agent 对外部 API 工具的调用
- **Access Manager**: Agent 间的隐私和访问控制
- **AIOS SDK**: 支持 ReAct, Reflexion, Autogen, MetaGPT 等框架的 Agent

**关键数据**：
- 资源受限场景（单LLM、多Agent并发），AIOS 实现 **2.1x 加速**
- 支持最多 **250 个 Agent 并发**运行

**调度核心问题**（对应你 temp.md 里的问题）：
> "假设我现在只有一块GPU，一块GPU在一段时间内只能跑一个AI应用，对于Agent来说，如何调度他，才能使得AI Agent运行效率最高"

AIOS 的回答：类似 CPU 时间片轮转
- Agent A 发送 prompt → LLM 开始生成 → 生成到一半，Scheduler 暂停（snapshot KV-cache）
- 切换到 Agent B → 恢复 B 的 KV-cache → 继续生成
- 关键技术：**KV-Cache 快照与恢复**，类比 CPU 进程切换时保存/恢复寄存器

---

#### ★★★★★ UFO2: The Desktop AgentOS
- **论文**: arXiv:2504.14603, April 2025
- **作者**: Chaoyun Zhang 等 (Microsoft Research)
- **GitHub**: https://github.com/microsoft/UFO
- **链接**: https://arxiv.org/abs/2504.14603

**与 AIOS 的区别**: AIOS 聚焦"LLM 资源调度"，UFO2 聚焦"桌面应用操作自动化"

**架构要点**：
- **HostAgent**: 中央协调器，解析用户指令，分解为子任务，分派给 AppAgent
- **AppAgent**: 每个应用一个专用 Agent，运行 ReAct 循环
- **混合控制检测**: 融合 Windows UI Automation (UIA) API + 视觉模型解析
- **统一 GUI-API 动作层**: GUI 点击和原生 API 调用的混合执行
- **推测性多动作执行**: 预测动作序列，减少 LLM 调用次数
- **画中画(PiP)界面**: 隔离虚拟桌面，Agent 与用户可并行操作

**评测**: 覆盖 20+ Windows 应用，在稳健性和准确率上大幅优于先前 CUA

**演进路线**: UFO (2024.02) → UFO2 (2025.04) → UFO³ (跨设备)

---

#### ★★★★ OS-Copilot: Towards Generalist Computer Agents with Self-Improvement
- **论文**: arXiv:2402.07456, Feb 2024
- **作者**: XLANG Lab
- **GitHub**: https://github.com/OS-Copilot
- **链接**: https://arxiv.org/abs/2402.07456

**架构**: Planner → Configurator (工作记忆 + 工具检索) → Actor (执行 + 批判循环)
- 统一接口访问 Linux/macOS 上的异构应用
- 基于 OS-Copilot 构建了 FRIDAY 自改进 AI 助手

---

#### ★★★★ MemOS: A Memory OS for AI System
- **论文**: arXiv:2507.03724, July 2025; 短版 arXiv:2505.22101, May 2025
- **作者**: Zhiyu Li 等 (38位作者)
- **GitHub**: https://github.com/MemTensor/MemOS
- **链接**: https://arxiv.org/abs/2507.03724

**核心思想**: 将记忆视为可管理的系统资源（类比 OS 管理内存）

**三层架构**:
- **Interface Layer**: 对外 API
- **Operation Layer**: MemScheduler（调度）、Memory Layering（分层）、Memory Governance（治理）
- **Infrastructure Layer**: 存储后端

**关键组件**:
- **MemCube**: 记忆基本单元，封装内容+元数据（来源、版本）
- **MemScheduler**: 动态选择最相关的记忆（参数级/激活级/文本级），类比 OS 内存调度器

**性能数据**:
- LoCoMo 基准：时间推理能力比 OpenAI 全局记忆提升 **159%**
- 整体准确率提升 **38.97%**
- Token 开销减少 **60.95%**

---

#### ★★★ UMM / MindOS (2025)
- **论文**: arXiv:2503.03459
- **思想**: 统一心智模型，支持无编程创建专用智能体

---

### 1.3 Agent OS 概念图谱

```
                    ┌─────────────────────────────────┐
                    │         User / Application       │
                    └─────────┬───────────────────────┘
                              │
                    ┌─────────▼───────────────────────┐
                    │     Agent Framework Layer        │
                    │  (ReAct, LangGraph, CrewAI...)   │
                    └─────────┬───────────────────────┘
                              │
        ┌─────────────────────▼─────────────────────────┐
        │              Agent OS Kernel                   │
        │  ┌──────────┐ ┌──────────┐ ┌──────────┐      │
        │  │ Agent    │ │ Context  │ │ Memory   │      │
        │  │Scheduler │ │ Manager  │ │ Manager  │      │
        │  └──────────┘ └──────────┘ └──────────┘      │
        │  ┌──────────┐ ┌──────────┐ ┌──────────┐      │
        │  │ Tool     │ │ Access   │ │ Storage  │      │
        │  │ Manager  │ │ Manager  │ │ Manager  │      │
        │  └──────────┘ └──────────┘ └──────────┘      │
        └─────────────────┬──────────────────────────────┘
                          │
        ┌─────────────────▼──────────────────────────────┐
        │           LLM / Model Layer                     │
        │    (GPT-4, Claude, Llama, Gemini...)           │
        └─────────────────┬──────────────────────────────┘
                          │
        ┌─────────────────▼──────────────────────────────┐
        │         Hardware (GPU / CPU / Memory)           │
        └────────────────────────────────────────────────┘
```

---

## 二、Agent 与系统交互方式

Agent 与真实世界（系统）的交互分为三大类：

### 2.1 命令行交互 (CLI)

| 方式 | 代表 | 机制 |
|------|------|------|
| Bash/Shell 执行 | SWE-agent, Claude Code, OpenHands | Agent 生成 bash 命令 → 在沙箱执行 → 读取 stdout/stderr |
| MCP (Model Context Protocol) | Anthropic MCP | 标准化协议，Agent 通过 MCP Server 调用外部工具 |
| CodeAct | OpenHands/CodeAct | Agent 生成 Python 代码作为动作，在沙箱执行 |
| Tool/Function Calling | OpenAI Function Calling | Agent 生成结构化 JSON 调用预定义函数 |

**核心论文**:
- **SWE-agent**: arXiv:2405.15793 (Princeton NLP, 2024) — 专为软件工程设计的 CLI Agent
- **CodeAct**: arXiv:2402.01030 (ICML 2024) — 用可执行代码替代文本动作
- **OpenHands(原OpenDevin)**: GitHub 50k+ stars, 基于 CodeAct 的开源 Agent 平台

### 2.2 GUI 交互（模拟人手点击）

这是你提到的"手机UI模拟人手点击"方向，也是当前热门研究。

#### 桌面 GUI Agent

| 项目/论文 | 平台 | 机制 | 论文链接 |
|-----------|------|------|----------|
| UFO/UFO2/UFO³ | Windows | UIA API + 视觉检测混合 | arXiv:2402.07939, 2504.14603 |
| OS-Copilot/FRIDAY | Linux/macOS | Planner+Actor+Critic 循环 | arXiv:2402.07456 |
| Claude Computer Use | 跨平台 | 截屏→视觉理解→鼠标键盘操作 | Anthropic 2024.10 发布 |
| macOSWorld | macOS | GUI 评测基准（含多语言+安全子集） | 2025 |

#### 手机/移动 GUI Agent

| 项目/论文 | 平台 | 机制 | 论文链接 |
|-----------|------|------|----------|
| Mobile-Agent-v3/v3.5 | Android/iOS | 模块化 Agent（grounding+planning+action） | arXiv:2508.15144, 2602.16855 |
| AppAgent v2 | Android | 灵活动作空间 + 检索增强知识库 | 2024.08 |
| MobileUse | Android | 层级反思 + 物理设备操控 | arXiv:2507.16853 |
| UI-TARS | 跨平台 | 端到端原生 GUI Agent，处理截屏生成键鼠操作 | arXiv:2501.12326 |
| AutoGLM | 手机 | 智谱AI，模拟人类手机操作（点赞/购物/订票） | 2024.10 |
| InfiGUIAgent | 跨平台 | 多模态通用 GUI Agent | arXiv:2501.04575 |

**综述论文**:
- "GUI Agents: A Survey" (Dec 2024, arXiv:2412.13501)
- "AI Agents for Computer Use: A Review" (Jan 2025, arXiv:2501.16150)
- "LLM-Powered GUI Agents in Phone Automation" (Apr 2025, arXiv:2504.19838)
- "Large Language Model-Brained GUI Agents: A Survey" (Nov 2024, arXiv:2411.18279)
- **论文合集**: https://github.com/OSU-NLP-Group/GUI-Agents-Paper-List

#### GUI 交互技术链路

```
用户自然语言指令
      ↓
  Agent 规划（Planner）
      ↓
  截屏 → 多模态 LLM 理解界面
      ↓
  GUI Grounding（定位控件坐标）
      ↓
  生成动作（click(x,y) / type("text") / scroll / swipe）
      ↓
  执行 → 获取新截屏 → 循环
```

**关键 Benchmark**:
- **OSWorld** (NeurIPS 2024): 369个任务，真实 Ubuntu/Windows/macOS 环境
  - **人类成功率: 72.36%，最强模型: 12.24%** ← 重要数据
  - 论文: arXiv:2404.07972
  - 官网: https://os-world.github.io/
- **AndroidWorld/AndroidLab**: 移动设备评测
  - MobileUse: 成功率 62.9% (AndroidWorld), 44.2% (AndroidLab)
- **WebArena** (2024): Web 环境交互基准
  - 论文: arXiv:2307.13854

### 2.3 Web 交互

Agent 通过浏览器自动化操作网页：
- **WebGPT** (2022): GPT-3 + 浏览器辅助问答
- **WebArena**: 真实网站交互基准
- **Browser Use**: 各框架都支持的浏览器自动化能力

---

## 三、Agent Runtime 与资源调度

### 3.1 Agent 运行时的核心问题

```
问题场景（你 temp.md 里的问题）：
- 1块 GPU，多个 Agent (A, B, C, D, E) 需要 LLM 推理
- 每个 Agent 一次完整任务需要多次 LLM 调用（multi-turn）
- 如何调度使效率最高、公平性最好？
```

**解决方案对比**:

| 策略 | 类比 | 做法 | 优缺点 |
|------|------|------|--------|
| FIFO 串行 | 批处理 | A做完→B做完→C | 简单但不公平，E等50分钟 |
| 时间片轮转 | CPU RR | 每个Agent执行1步后切换 | 公平但切换开销大（KV-cache保存/恢复） |
| 优先级调度 | 优先级队列 | 紧急Agent优先 | 可能饿死低优先级Agent |
| 并发批处理 | GPU batch | 多个 prompt 组成一个 batch 同时推理 | 高吞吐但延迟增加 |
| 推测执行 | 分支预测 | UFO2: 预测多步动作序列，减少LLM调用 | 预测错需回滚 |

### 3.2 AIOS 的调度实现

AIOS 提出的调度方案：
1. Agent 通过系统调用发送 prompt 请求
2. **Agent Scheduler** 维护请求队列
3. 调度策略选择下一个请求
4. Context Manager 负责：
   - **暂停**: 保存当前 LLM 的 KV-cache 到内存/磁盘
   - **恢复**: 加载目标 Agent 的 KV-cache，继续生成
5. 生成完成后返回结果给 Agent

**关键技术挑战**：
- KV-cache 体积大（数GB），保存/恢复有时间开销
- GPU 内存有限，无法同时保存所有 Agent 的 KV-cache
- 需要权衡：公平性 vs 吞吐量 vs 响应延迟

### 3.3 GPU 调度的更深层问题

对应 temp.md 中的 "GPU调度→AI应用，多个AI代表多个应用，多个应用在多GPU之间是怎么调度的"

**当前工业实践**:
- **vLLM**: 连续批处理(continuous batching)，动态插入/移除请求
- **TGI (Text Generation Inference)**: HuggingFace 推理引擎
- **SGLang**: 高性能 LLM 推理运行时
- **PagedAttention**: vLLM 的核心技术，类比 OS 虚拟内存的分页机制管理 KV-cache

```
传统 OS 内存管理        →    LLM KV-cache 管理
页表 (Page Table)       →    KV Block Table
物理页帧               →    GPU 内存块
虚拟地址空间            →    逻辑 KV-cache 空间
页面置换 (Page Swap)    →    KV-cache 换入换出
写时复制 (CoW)          →    共享 Prefix KV-cache
```

---

## 四、沙箱隔离与安全

### 4.1 为什么需要沙箱？

Agent 需要执行代码、操作文件系统、发送网络请求 → 如果没有隔离，恶意或错误的 Agent 可以：
- 删除文件系统
- 泄露敏感数据
- 安装恶意软件
- 攻击其他服务

### 4.2 隔离方案对比

| 方案 | 安全等级 | 启动速度 | 代表 | 原理 |
|------|----------|----------|------|------|
| Docker 容器 | 中 | 快(~1s) | 通用方案 | 共享内核，namespace 隔离 |
| gVisor | 中高 | 较快 | Google | 用户态内核，拦截系统调用 |
| MicroVM (Firecracker) | 高 | 快(~150ms) | **E2B**, AWS Lambda | 硬件级虚拟化，独立内核 |
| 完整 VM | 最高 | 慢(~10s) | 传统虚拟机 | 完全隔离 |
| Kubernetes Pod | 中 | 中 | k8s agent-sandbox | 集群级隔离 |

### 4.3 E2B — Agent 沙箱的行业标准

- **GitHub**: https://github.com/e2b-dev/E2B (Apache-2.0)
- **技术**: Firecracker MicroVM
- **启动时间**: ~150-200ms
- **规模数据**:
  - 2024.03: 4万沙箱会话/月
  - 2025.03: **1500万沙箱会话/月** (增长 375x)
  - **~50% Fortune 500 公司**在运行 Agent 工作负载
- **Docker + E2B 合作**: 每个沙箱可直接访问 Docker MCP Catalog (200+ 工具)
- 支持后台命令、目录监控、持久卷、跨沙箱复用挂载

### 4.4 MicroVM 为何取代容器成为 Agent 安全边界

> "容器不是沙箱" — KubeCon EU 2026

- Linux 容器: namespace + cgroups 限制进程可见范围和资源
- **但共享内核**: 一个内核漏洞 → 逃逸到宿主机 → 访问所有租户数据
- 2024-2025 多个 CVE 证明容器逃逸不是假设
- **MicroVM**: 每个沙箱运行独立内核，通过硬件虚拟化隔离
- 收敛方向: Fly.io Sprites, E2B, AWS Lambda, Kata Containers 都采用 "VM 是安全边界" 模型

### 4.5 其他隔离方案

- **Kubernetes agent-sandbox**: https://github.com/kubernetes-sigs/agent-sandbox
- **Modal**: Serverless 计算沙箱
- **Daytona**: 持久化开发环境，冷启动最快
- **microsandbox**: 基于 libkrun 的自托管方案

---

## 五、Agent 工作流与编排框架

### 5.1 主流框架对比

| 框架 | Stars | 定位 | 核心特性 | 最佳场景 |
|------|-------|------|----------|----------|
| **LangGraph** | 高 | 图状态机 | DAG/有环图、精细状态控制、检查点 | 生产级复杂工作流 |
| **CrewAI** | 高 | 角色团队 | 角色/目标/背景、简单直觉 | 快速原型、业务自动化 |
| **MetaGPT** | 高 | 软件开发 | SOP 驱动、角色分工 | 代码生成项目 |
| **AutoGen(Microsoft)** | 高 | 对话框架 | ConversableAgent、人机混合 | 多Agent对话系统 |
| **OpenAI Agents SDK** | 中 | Handoff模式 | Agent 间显式控制转移 | OpenAI 生态 |
| **Google ADK** | 中 | 层级Agent树 | A2A协议、Vertex AI集成 | Google Cloud 生态 |

### 5.2 工业实践策略

```
                    原型阶段          →       生产阶段
                    CrewAI              →      LangGraph
                    (快速验证概念)              (状态管理+错误恢复)
```

**关键数据**:
- CrewAI: $18M 融资, 100K+ agent执行/天, 150+ 企业客户, 60% Fortune 500
- LangGraph: v1.0 (2024年底), 生产环境: LinkedIn, Uber, 400+ 公司
- MetaGPT: ICLR 2024, arXiv:2308.00352

### 5.3 相关论文

- "Exploration of LLM Multi-Agent Application Based on LangGraph+CrewAI" (arXiv:2411.18241)
- MetaGPT 原始论文 (arXiv:2308.00352, ICLR 2024)
- AutoGen (arXiv:2308.08155, COLM 2023)

---

## 六、Agent 记忆管理

### 6.1 记忆分类

| 记忆类型 | 类比 | 实现 | 代表论文 |
|----------|------|------|----------|
| 短期记忆(STM) | CPU 寄存器/L1 Cache | LLM 上下文窗口 | — |
| 工作记忆 | RAM | RAG 检索 + 上下文拼接 | MemGPT |
| 长期记忆(LTM) | 硬盘 | 向量数据库/参数化记忆 | A-Mem, Memory-R1 |
| 情景记忆 | 日记 | 交互轨迹存储 | EvolveR |
| 程序性记忆 | 技能 | 工具/代码/策略库 | KnowAgent |

### 6.2 核心论文

| 论文 | 年份 | 关键贡献 |
|------|------|----------|
| "Memory in the Age of AI Agents: A Survey" | 2025.12 | 首个系统性记忆综述，区分 Agent Memory vs RAG vs Context Engineering |
| "Memory for Autonomous LLM Agents" (arXiv:2603.07670) | 2026.03 | 发现 RAG 主要瓶颈从存储转向检索质量 |
| "Agentic Memory (AgeMem)" (arXiv:2601.01885) | 2026.01 | 统一 LTM+STM 管理，比静态 RAG 提升 +13.9%~+21.7% |
| "MemOS" (arXiv:2507.03724) | 2025.07 | Memory OS 概念，MemScheduler + MemCube |
| "A-Mem" (arXiv:2502.12110) | 2025.02 | Zettelkasten 笔记法启发的主动式记忆 |
| "Memory-R1" (arXiv:2508.19828) | 2025 | RL 驱动记忆管理 |

### 6.3 关键问题

- **上下文窗口瓶颈**: 记忆随交互线性增长，窗口有限
- **检索质量**: RAG 经常召回"看似相关但过时/离题"的内容
- **选择性遗忘**: 何时丢弃过时信息？目前几乎未解决
- **跨会话一致性**: 不同会话间保持知识一致 → 很大程度未解决

---

## 七、性能特征：延迟、计算、成本数据

### 7.1 Agent 任务延迟

| 基准 | 任务类型 | 平均步骤数 | 典型耗时 | 来源 |
|------|----------|-----------|----------|------|
| SWE-bench Verified | 软件Bug修复 | 多步CLI操作 | 分钟级~十分钟级 | vals.ai |
| OSWorld | 桌面GUI操作 | 多步GUI交互 | 分钟级 | arXiv:2404.07972 |
| WebArena | 网页操作 | ~10步 | 分钟级 | arXiv:2307.13854 |

每步延迟主要由 LLM 推理时间决定（数秒~十几秒），多步任务累积到分钟级。

### 7.2 成本数据 (2026年)

#### Token 定价 (每百万 Token)

| 模型 | 输入 | 输出 | 备注 |
|------|------|------|------|
| Claude Opus 4.6 | $5 | $25 | 旗舰 |
| Claude Sonnet 4.6 | $3 | $15 | 性价比 |
| Claude Haiku 4.5 | $1 | $5 | 轻量 |
| GPT-4o | $2.5 | $10 | — |
| DeepSeek V3 | $0.27 | $1.10 | 最便宜 |

**趋势**: 2024→2026 API 价格下降约 **80%**

#### Agent 实际成本

| 场景 | 成本 | 来源 |
|------|------|------|
| Claude Code 日常使用 | 90%用户 < $12/天 | Anthropic |
| Claude Code 重度使用 | $500-2000/月 | 开发者反馈 |
| 8个月日常使用 | 100亿 token, ~$15,000 | 开发者分析 |
| SWE-bench 单任务 (DeepSeek) | ~$1.30/任务 | vals.ai |
| 1000篇文档摘要 (Opus 4.6) | ~$32.50 | 估算 |

#### 成本爆炸问题

**上下文累积是最大成本驱动**:
- 第1轮: 14 token 问题 → $0.0018
- 第260轮: 同样问题 → **$2.41** (1339x)
- 第50条消息的成本是第1条的 **25.5x**
- 用户消息仅占 **~1.3%** 的总 token，**~98.7% 是系统提示和上下文重放**

### 7.3 SWE-bench Verified 排行榜数据 (2026年4月)

| 排名 | 模型/Agent | 成功率 |
|------|-----------|--------|
| 1 | Claude Opus 4.7 | **87.6%** |
| 2 | GPT-5.3-Codex | 85.0% |
| 3 | Gemini 3.1 Pro | 80.6% |
| 4 | MiniMax M2.5 (开源) | 80.2% |
| 5 | GPT-5.2 | 80.0% |
| 6 | Claude Sonnet 4.6 | 79.6% |

**趋势**: 2025初 ~65% → 2026.04 87.6%

**重要发现**: 自报成绩 vs 独立测试差距大
- xAI 自报 Grok 4: 72-75%
- vals.ai 独立测试: **58.6%** (差 ~15%)

### 7.4 GUI Agent 成功率

| 基准 | 人类成功率 | 最强模型成功率 | 差距 |
|------|-----------|---------------|------|
| OSWorld | **72.36%** | 12.24% (GPT-4V) | 6x 差距 |
| OSWorld (2026最新) | — | 65.8% (OS-Symphony) | 大幅缩小 |
| AndroidWorld | — | 62.9% (MobileUse) | — |
| AndroidLab | — | 44.2% (MobileUse) | — |

### 7.5 计算特征

对应 temp.md "ai计算就是矩阵，向量计算，计算量，访存量非常容易算出来的"

**Transformer 推理计算特征**:
- **Prefill 阶段**(处理 prompt): 计算密集 (compute-bound), 可并行
  - 计算量 ≈ 2 × n_layers × n_params × seq_len FLOPs
- **Decode 阶段**(逐 token 生成): 访存密集 (memory-bound), 串行
  - 每 token: 需读取全部模型参数 + KV-cache
  - 瓶颈: GPU 显存带宽
- **KV-cache 大小** ≈ 2 × n_layers × d_model × seq_len × sizeof(float16)
  - 例: Llama-70B, 4096 seq_len ≈ ~40GB KV-cache

**对 Agent 调度的启示**:
- Prefill 可以 batch → 多 Agent prompt 一起处理
- Decode 无法有效 batch → 单 Agent 独占 GPU
- KV-cache 是调度切换的关键开销
- 优化方向: PagedAttention, 推测解码, KV-cache 压缩

---

## 八、Agent 分类体系与Survey论文

### 8.1 Agent 分类维度

| 维度 | 分类 | 说明 |
|------|------|------|
| 模态 | 文本/多模态/具身 | 输入输出模态 |
| 数量 | 单 Agent / 多 Agent | 是否协作 |
| 交互目标 | CLI / GUI / Web / 移动 / 机器人 | 与什么系统交互 |
| 行动方式 | 工具调用 / 代码生成 / GUI 操作 | 如何执行动作 |
| 规划方式 | ReAct / CoT / Tree-of-Thought / RL | 如何规划 |
| 记忆机制 | 无状态 / RAG / 参数化记忆 | 如何记住信息 |
| 演化能力 | 静态 / 自改进 / RL 训练 | 是否能自我提升 |

### 8.2 核心 Survey 论文列表

| 论文 | 年份/Venue | 焦点 | arXiv |
|------|-----------|------|-------|
| "Large Language Model Agent: A Survey on Methodology, Applications and Challenges" | 2025.03 | **最全面综述**（对应Awesome-Agent-Papers仓库） | 2503.21460 |
| "Agentic AI: Architectures, Taxonomies, and Evaluation of LLM Agents" | 2026.01 | 6维度分类体系 | 2601.12560 |
| "A Survey on Large Language Model based Autonomous Agents" | 2023→2025更新 | 统一框架（感知/记忆/行动/规划） | 2308.11432 |
| "Evaluation and Benchmarking of LLM Agents: A Survey" | 2025.07 | Agent 评测方法论 | 2507.21504 |
| "A Survey on LLM-based Multi-Agent System" | 2024.12 | 多Agent系统 | 2412.17481 |
| "LLM-based Agentic Reasoning Frameworks: A Survey" | 2025.08 | Agent推理框架 | 2508.17692 |
| "A Survey on the Memory Mechanism of LLM-based Agents" | 2024 | 记忆机制 | — |
| "GUI Agents: A Survey" | 2024.12 | GUI Agent | 2412.13501 |
| "LLM-Powered GUI Agents in Phone Automation" | 2025.04 | 手机Agent | 2504.19838 |
| "A Survey of AI Agent Protocols" | 2025 | Agent协议标准化 | 2504.16736 |
| "A Comprehensive Survey of Self-Evolving AI Agents" | 2025 | 自演化Agent | — |

---

## 九、主要开源项目对比

### 9.1 Agent OS / Runtime 项目

| 项目 | Stars | 定位 | 关键特性 | GitHub |
|------|-------|------|----------|--------|
| **AIOS** | 4k+ | LLM Agent 操作系统 | Agent 调度/上下文/内存/权限管理 | agiresearch/AIOS |
| **UFO/UFO2/UFO³** | 高 | Windows Desktop AgentOS | GUI-API 混合、HostAgent+AppAgent | microsoft/UFO |
| **OpenClaw** | 74k+ | 个人 AI 助手平台 | 多渠道(WhatsApp/Telegram等)、多Agent路由、语音 | openclaw/openclaw |
| **MemOS** | — | AI 记忆操作系统 | MemScheduler、MemCube、记忆生命周期管理 | MemTensor/MemOS |
| **E2B** | 高 | Agent 沙箱云 | Firecracker MicroVM、~150ms启动 | e2b-dev/E2B |
| **OpenHands** | 50k+ | 开源 AI 开发平台 | CodeAct、Docker沙箱、多Agent | All-Hands-AI/OpenHands |

### 9.2 OpenClaw 详情

- **GitHub**: https://github.com/openclaw/openclaw (74k+ stars)
- **历史**: Clawdbot → Moltbot → OpenClaw (因 Anthropic 商标争议更名)
- **创始人**: Peter Steinberger (PSPDFKit 创始人)
- **核心能力**:
  - 多渠道收发: WhatsApp, Telegram, Slack, Discord, Teams, Signal, iMessage 等
  - 多 Agent 路由: 不同渠道/账号路由到不同 Agent（隔离 workspace + 独立 session）
  - 语音: macOS/iOS 唤醒词 + Android 连续语音
  - 工具: 浏览器、画布、Cron 定时任务
  - **Config-first**: 写 SOUL.md 即可创建 Agent，不需要写代码
- **相关项目**:
  - OpenClaw-RL (Gen-Verse): 用对话反馈做 RL 训练
  - Awesome OpenClaw Agents: 162+ 模板，19 个类别
  - OpenClaw Managed Agents: 程序化 Agent 服务

---

## 十、PPT 汇报建议框架

基于以上调研，建议周五 PPT 按如下结构组织：

### 建议 PPT 大纲 (约20-25页)

**Part 1: 引言 (3页)**
1. Agent 是什么？基本概念 + 发展时间线
2. 为什么需要 Agent OS？从单 Agent 到多 Agent 的挑战
3. 调研范围与方法

**Part 2: Agent OS 核心概念 (5页)**
4. Agent OS 架构总览（类比传统 OS）
5. AIOS 论文深度解读（调度、上下文管理）
6. UFO2 Desktop AgentOS（GUI 交互方向）
7. MemOS 记忆操作系统
8. Agent OS 项目对比表

**Part 3: Agent 与系统交互 (4页)**
9. 三种交互方式: CLI / GUI / Web
10. GUI Agent：桌面（UFO, Claude Computer Use）
11. GUI Agent：移动端（Mobile-Agent, AutoGLM）
12. OSWorld 基准数据：人类 72% vs 模型 12%→65%

**Part 4: 资源调度与安全 (4页)**
13. Agent 调度问题（类比 CPU 调度 + KV-cache 切换）
14. 沙箱隔离：容器 vs MicroVM（E2B）
15. Agent 安全攻防（提示注入/后门/传播攻击）
16. 工业实践：E2B 规模数据（4万→1500万/月）

**Part 5: 性能与工作流 (3页)**
17. 性能数据: SWE-bench 排行、成本分析
18. Agent 工作流框架对比（LangGraph vs CrewAI vs MetaGPT）
19. 计算特征: Transformer 推理的 compute vs memory bound

**Part 6: 总结与展望 (2页)**
20. 当前进展总结 + 六大趋势
21. 开放问题与未来方向

---

## 附录：所有引用论文完整列表

### Agent OS 方向
1. AIOS: LLM Agent Operating System (arXiv:2403.16971, COLM 2025)
2. UFO: A UI-Focused Agent for Windows OS Interaction (arXiv:2402.07939, 2024)
3. UFO2: The Desktop AgentOS (arXiv:2504.14603, 2025)
4. OS-Copilot: Towards Generalist Computer Agents (arXiv:2402.07456, 2024)
5. MemOS: A Memory OS for AI System (arXiv:2507.03724, 2025)
6. MemOS short version (arXiv:2505.22101, 2025)
7. UMM / MindOS (arXiv:2503.03459, 2025)

### GUI / 系统交互
8. OSWorld (arXiv:2404.07972, NeurIPS 2024)
9. Mobile-Agent-v3 (arXiv:2508.15144, 2025)
10. UI-TARS (arXiv:2501.12326, 2025)
11. MobileUse (arXiv:2507.16853, 2025)
12. InfiGUIAgent (arXiv:2501.04575, 2025)
13. AppAgent v2 (2024)
14. GUI Agents: A Survey (arXiv:2412.13501, 2024)
15. AI Agents for Computer Use: A Review (arXiv:2501.16150, 2025)
16. LLM-Powered GUI Agents in Phone Automation (arXiv:2504.19838, 2025)
17. OS-Symphony (ACL 2026)

### Agent 框架与工作流
18. MetaGPT (arXiv:2308.00352, ICLR 2024)
19. AutoGen (arXiv:2308.08155, COLM 2023)
20. SWE-agent (arXiv:2405.15793, 2024)
21. CodeAct (arXiv:2402.01030, ICML 2024)
22. LangGraph+CrewAI (arXiv:2411.18241, 2024)

### 记忆管理
23. Memory in the Age of AI Agents: A Survey (2025)
24. Memory for Autonomous LLM Agents (arXiv:2603.07670, 2026)
25. Agentic Memory (arXiv:2601.01885, 2026)
26. A-Mem (arXiv:2502.12110, 2025)
27. Memory-R1 (arXiv:2508.19828, 2025)
28. Memory Security Survey (arXiv:2604.16548, 2026)

### Survey 综述
29. Large Language Model Agent Survey (arXiv:2503.21460, 2025) — Awesome-Agent-Papers 仓库配套
30. Agentic AI Taxonomy (arXiv:2601.12560, 2026)
31. Autonomous Agents Survey (arXiv:2308.11432, 2023→2025更新)
32. Evaluation and Benchmarking Survey (arXiv:2507.21504, 2025)
33. Multi-Agent System Survey (arXiv:2412.17481, 2024)
34. Agent Protocols Survey (arXiv:2504.16736, 2025)

### Benchmark
35. SWE-bench (arXiv:2310.06770, 2023)
36. WebArena (arXiv:2307.13854, 2024)
37. AgentBench (ICLR 2024)
38. GAIA (2023)

### 安全
39. AgentPoison (NeurIPS 2024)
40. Agent Smith (arXiv:2402.08567, 2024)
41. SAGA (arXiv:2504.21034, 2025)
42. RTBAS (arXiv:2502.08966, 2025)

---

*报告生成时间: 2026-04-28*
*数据来源: arXiv, GitHub, vals.ai, Awesome-Agent-Papers, 网络搜索*
