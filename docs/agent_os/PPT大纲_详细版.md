# Agent OS 调研汇报 — PPT 详细大纲

> 用途：把这份大纲交给生成 PPT 的 AI（Skywork/Gamma/MagicSlides 等）即可生成完整 PPTX
> 规范：每页包含【标题/副标题/正文要点/图表说明/数据来源】
> 共 20 页，预计汇报时长 20-25 分钟，建议每页 ~1分钟

---

## 全局风格建议

- **比例**: 16:9 横版
- **风格**: corporate（学术汇报）或 notion（清爽数据viz）
- **配色**: 深蓝主色 + 浅灰背景 + 橙色/红色高亮重要数据
- **字体**: 中文用思源黑体或苹方，英文用 Inter 或 Roboto
- **页脚**: 不放页码（学术汇报常见做法）
- **中英混排**: 中文为主，专业术语保留英文（如 Agent / KV-Cache / FLOPs）

---

# 第1页：封面

**标题**: Agent OS 调研汇报

**副标题**: 概念、架构、调度、交互与系统特征

**底部信息**:
- 汇报人：[你的名字]
- 日期：2026-04-30（周五，请改成实际日期）
- 单位：[你的实验室/学院]

**视觉建议**: 中央放一张简化的 "Agent OS 架构图"（应用层 → Agent OS Kernel → LLM → Hardware 四层堆叠图），或者放一组代表 Agent 的图标（机器人手 + 屏幕 + 命令行 + 手机）

---

# 第2页：目录

**标题**: 汇报内容

**正文（4列分组）**:

| 板块 | 页码 | 板块 | 页码 |
|------|-----|------|-----|
| 一、Agent 基础概念 | P3-4 | 五、工作流与工业扩展 | P13-14 |
| 二、Agent 分类体系 | P5-6 | **六、性能特征 ★** | **P15-18** |
| 三、与系统交互 | P7-9 | 七、隔离与安全 | P19 |
| 四、Agent 调度 | P10-12 | 八、总结与展望 | P20 |

**视觉建议**: 左侧文字目录 + 右侧一个简单的"知识地图"图（用思维导图样式展示8个主题的关系）

---

# 第3页：什么是 Agent

**标题**: Agent 不是聊天机器人，是能"做事"的智能体

**核心定义（顶部一句话）**:
> **LLM Agent = LLM + 感知 + 记忆 + 规划 + 行动**

**正文：传统软件 vs LLM Agent 对比表**

| 维度 | 传统软件 | LLM Agent |
|------|---------|-----------|
| 逻辑 | 硬编码规则 | LLM 概率推理 |
| 输入 | 结构化数据 | 自然语言+多模态 |
| 错误处理 | 预定义分支 | 自我反思+重试 |
| 扩展性 | 需改代码 | 换 prompt/工具即可 |
| 不确定性 | 确定性输出 | 概率性输出（同输入不同输出） |

**底部要点**:
- 能感知环境（读文件、看截屏、解析网页）
- 能规划多步任务（分解→排序→执行）
- 能记忆历史信息（上下文、经验、知识）
- 能行动改变环境（执行代码、点击按钮、调用API）
- 能自我反思修正错误（反馈→重试→改进）

**数据来源**: Wang et al., "A Survey on Large Language Model based Autonomous Agents" (arXiv:2308.11432, 2023→2025持续更新)

---

# 第4页：Agent 核心循环——ReAct 范式

**标题**: 想一步、做一步、看结果——Agent 的"大脑工作循环"

**核心概念**: ReAct = Reasoning + Acting，交替推理和行动

**正文：流程图（中央位置，重点视觉元素）**

```
        ┌──────────────┐
        │  感知环境     │ ← 截屏/文件/API返回/用户指令
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  LLM 推理    │ ← Thought: 思考下一步做什么
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  执行动作     │ ← Action: bash/点击/API调用/写代码
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  观察结果     │ ← Observation: 看执行后果
        └──────┬───────┘
               ▼
            循环 → 直到任务完成
```

**右侧：具体例子（举例 "查天气并发邮件"）**

```
Thought: 我需要先查天气
Action: 调用天气API → 查北京明天天气
Observation: 明天晴，25°C

Thought: 现在写邮件
Action: 写邮件内容 "老板好，北京明天晴25°C"
Observation: 邮件草稿已生成

Thought: 现在发送
Action: 发送邮件给 boss@company.com
Observation: 发送成功
```

**底部说明**: "ReAct 是目前最主流的范式，Claude Code、SWE-agent、Cursor 等都在用"

**数据来源**: Yao et al., ICLR 2023, arXiv:2210.03629

---

# 第5页：Agent 分类体系（一）——按交互目标

**标题**: Agent 用什么方式"操控"系统？

**正文：6种交互目标分类表**

| 类型 | 代表系统 | 交互方式 | 典型任务 |
|------|---------|----------|----------|
| **CLI Agent** | SWE-agent, Claude Code, OpenHands | 执行 bash/python | 写代码、修bug |
| **Web Agent** | WebGPT, Mind2Web, WebArena | 浏览器自动化 | 填表、搜索、购物 |
| **桌面 GUI Agent** | UFO2, Claude Computer Use | 截屏+鼠标键盘 | 操作 Word/Excel/浏览器 |
| **移动 GUI Agent** | Mobile-Agent, AutoGLM, MobileUse | 截屏+触控模拟 | 手机App操作 |
| **具身 Agent** | RoCo, SMART-LLM | 物理传感器+执行器 | 机器人操作 |
| **科研 Agent** | Coscientist, AlphaEvolve | 混合（代码+工具+实验） | 科研发现 |

**视觉建议**: 表格每行配一个小图标（终端/浏览器/桌面/手机/机器人/烧瓶）

**右下角小贴士**:
> 👉 大多数 Agent 是混合型，比如 Claude Code 主要是 CLI，但也能调浏览器

**数据来源**:
- "GUI Agents: A Survey" (arXiv:2412.13501, 2024)
- "Large Language Model Agent Survey" (arXiv:2503.21460, 2025)

---

# 第6页：Agent 分类体系（二）——按架构

**标题**: 一个 Agent 还是一群 Agent？

**正文：4种架构对比**

| 架构 | 特点 | 代表 | 适用场景 |
|------|------|------|----------|
| **单 Agent** | 一个 LLM 完成所有步骤 | SWE-agent, Claude Code | 单一明确任务 |
| **多 Agent 协作** | 多个 LLM 角色分工 | MetaGPT, AutoGen, ChatDev | 复杂跨域任务 |
| **层级 Agent** | HostAgent 分派 → AppAgent 执行 | UFO2 | 跨应用操作 |
| **竞争 Agent** | Agent 间辩论/投票 | ReConcile, ECON | 需要多视角决策 |

**视觉建议**: 4张迷你架构图横排，每张展示对应模式：
- 单 Agent：一个圆圈
- 多 Agent：3-4个圆圈相连
- 层级：树状结构（顶部一个 + 下面多个）
- 竞争：圆圈之间双向箭头表示辩论

**底部要点**:
- 多 Agent 系统失败率仍高达 **41%~86.7%**（来自 MAST 论文）
- 主要失败原因：任务规范不清晰、Agent 间对齐不足

**数据来源**:
- MetaGPT (arXiv:2308.00352, ICLR 2024)
- "Why Do Multi-Agent LLM Systems Fail?" MAST (arXiv:2503.13657, NeurIPS 2025)

---

# 第7页：与系统交互——CLI（命令行）

**标题**: Agent 通过命令行操纵电脑——最强大、最危险

**核心机制**:
> Agent 生成 bash/python 命令 → 沙箱执行 → 读取 stdout/stderr → 决定下一步

**正文：3种代表性方案**

**1. SWE-agent (Princeton, 2024)**
- arXiv:2405.15793
- **核心创新**: ACI (Agent-Computer Interface)
- 不直接给 bash，而是定制命令（`open`, `edit`, `search_dir`）
- 类比：HCI 让人更高效用电脑，ACI 让 Agent 更高效用电脑

**2. CodeAct (UIUC, ICML 2024)**
- arXiv:2402.01030
- **核心创新**: 用可执行 Python 代码替代文本描述动作
- 一段代码 = 多个动作 + 报错有 traceback + 可用变量循环
- Claude Code 默认就是这种模式

**3. OpenHands (开源, 50k+ stars)**
- 基于 CodeAct + Docker 沙箱
- 商业级开源 Agent 平台

**视觉建议**: 左侧三栏对比，右侧一段代码示例（CodeAct 风格）：
```python
# CodeAct 示例：Agent 一次执行完整任务
import requests
weather = requests.get(weather_api).json()
send_email(to="boss@", body=f"明天{weather['temp']}°C")
```

**数据来源**: SWE-agent (arXiv:2405.15793), CodeAct (arXiv:2402.01030)

---

# 第8页：与系统交互——桌面 GUI

**标题**: 让 Agent 像人一样用鼠标键盘

**核心技术链路（中央流程图）**:

```
自然语言指令 → LLM 规划 → 截屏 → 多模态 LLM 理解界面
                                          ↓
                          GUI Grounding (定位控件坐标)
                                          ↓
                          生成动作: click(x,y) / type("text") / scroll
                                          ↓
                          执行 → 新截屏 → 循环
```

**重点案例：UFO2 (Microsoft, 2025) — Desktop AgentOS**
- arXiv:2504.14603
- **架构**: HostAgent（总协调） → AppAgent（每个应用一个）
- **创新点**:
  1. **混合控制检测**: Windows UIA API + 视觉解析（比纯视觉更可靠）
  2. **统一 GUI-API 动作层**: 能点击也能调原生 API
  3. **推测性多动作执行**: 预测动作序列，减少 LLM 调用
  4. **画中画隔离**: Agent 和用户可并行操作桌面

**视觉建议**: 右侧放一张 UFO2 架构示意图（HostAgent 在顶部，下面分支到多个 AppAgent，每个 AppAgent 操作一个具体应用如 Word/Excel/Edge）

**对比**: Anthropic Claude Computer Use（2024.10）走的是纯视觉路线（只看截屏，不用 OS API）

**数据来源**: UFO2 (arXiv:2504.14603, Microsoft Research, 2025)

---

# 第9页：与系统交互——移动 GUI（模拟人手点击）

**标题**: Agent 操控手机：从点赞到点外卖

**核心挑战**:
- 屏幕小、控件密集
- 跨 App 操作复杂（如：从外卖 App 切到地图查路线）

**正文：5个代表系统对比表**

| 系统 | 平台 | 关键特性 | 论文 |
|------|------|---------|------|
| **Mobile-Agent-v3/v3.5** | Android/iOS | 模块化（grounding+planning+action） | arXiv:2508.15144 |
| **MobileUse** | Android | 层级反思 + 物理设备操控 | arXiv:2507.16853 |
| **UI-TARS** | 跨平台 | 端到端：截屏直接生成动作 | arXiv:2501.12326 |
| **AutoGLM** (智谱) | 手机 | 真实场景：点赞/购物/订票 | 2024.10 |
| **InfiGUIAgent** | 跨平台 | 多模态通用 GUI Agent | arXiv:2501.04575 |

**关键数据（高亮显示）**:

| 基准 | 平均步骤数 | 最高成功率 |
|------|-----------|-----------|
| AndroidWorld | ~14.3 步 | **>90%** （已饱和）|
| MobileWorld | ~27.8 步 | **51.7%** （仍有挑战） |

**底部洞察**:
> AndroidWorld 已被攻克 → 学术界推出更难的 MobileWorld（跨App任务62.2% vs 9.5%）

**数据来源**:
- MobileWorld (arXiv:2512.19432, 2025)
- "GUI Agents: A Survey" (arXiv:2412.13501)

---

# 第10页：Agent 调度——问题定义

**标题**: 多个 Agent 抢一块 GPU，怎么办？

**核心问题（顶部框）**:
> 1块 GPU + 多个 Agent (A,B,C,D,E) 同时需要 LLM 推理 → 如何调度最优？

**正文：传统 OS 类比表（重点视觉元素）**

| 传统 OS | Agent OS | 功能 |
|---------|----------|------|
| CPU | LLM (GPU) | 核心计算单元 |
| 进程 | Agent | 应用实例 |
| 进程调度器 | Agent Scheduler | 决定谁先用 LLM |
| 寄存器保存/恢复 | KV-Cache 保存/恢复 | 切换时保存进度 |
| 虚拟内存 | Context Manager | 上下文窗口管理 |
| 时间片轮转 | Round-Robin 调度 | 公平分配 LLM 时间 |

**两种调度策略对比（底部）**:

| FIFO | Round-Robin |
|------|-------------|
| A做完→B做完→C做完 | A做1步→B做1步→C做1步→A做1步 |
| 不公平（C等很久） | 公平（每人都快有响应） |
| 切换成本0 | 切换需保存/恢复 KV-Cache |

**视觉建议**: 左侧 FIFO 时序图（长长的串行块），右侧 Round-Robin 时序图（交错的小块）——一眼就能看出公平性差异

---

# 第11页：Agent 调度——AIOS 方案

**标题**: AIOS：第一个 Agent 操作系统（COLM 2025）

**论文信息**:
- **AIOS: LLM Agent Operating System** | arXiv:2403.16971 | COLM 2025
- 作者: Kai Mei et al. (Rutgers University)
- GitHub: agiresearch/AIOS

**正文：调度流程图（中央）**

```
   ┌──────────────────────────────────┐
   │   Application Layer (Agents)     │
   │   ReAct, Reflexion, AutoGen...   │
   └──────────────┬───────────────────┘
                  │ 系统调用
                  ▼
   ┌──────────────────────────────────┐
   │      AIOS Kernel                 │
   │  ┌─────────┐  ┌─────────┐       │
   │  │ Agent   │  │Context  │       │
   │  │Scheduler│  │ Manager │       │
   │  └─────────┘  └─────────┘       │
   │  ┌─────────┐  ┌─────────┐       │
   │  │ Memory  │  │ Tool    │       │
   │  │ Manager │  │ Manager │       │
   │  └─────────┘  └─────────┘       │
   └──────────────┬───────────────────┘
                  ▼
            LLM (GPU)
```

**关键性能数据（醒目显示）**:

| 指标 | 数据 |
|------|------|
| **加速比** | **2.1x** （vs FIFO 串行）|
| **最大并发 Agent** | **250** |
| **支持框架** | ReAct, Reflexion, AutoGen, MetaGPT |

**Context Manager 两种模式**:
- **Text-based** (闭源 LLM): 保存生成的文字，恢复时重新编码（慢但通用）
- **Logits-based** (开源 LLM): 直接保存 KV-Cache（快但需访问模型内部）

**为什么快 2.1x？**
> Agent 等 bash/API 时 LLM 闲着 → AIOS 让 LLM 立刻去服务别的 Agent，不浪费

**数据来源**: AIOS (arXiv:2403.16971, COLM 2025)

---

# 第12页：Agent 调度——GPU 层面（PagedAttention）

**标题**: KV-Cache 的"虚拟内存"——把 OS 思想搬进 GPU

**论文**: vLLM/PagedAttention | Kwon et al., **SOSP 2023**

**核心问题**:
- LLM 推理时 KV-Cache 巨大（Llama-70B @ 4096 tokens ≈ 40GB）
- 不同请求的 KV-Cache 大小不同 → GPU 显存碎片化严重

**核心方案（中央对比表）**:

| 传统 OS 内存管理 | LLM KV-Cache 管理（PagedAttention） |
|-----------------|---------------------------------------|
| 页表 (Page Table) | KV Block Table |
| 物理页帧 | GPU 内存块 |
| 虚拟地址空间 | 逻辑 KV-Cache 空间 |
| 页面置换 (Page Swap) | KV-Cache 换入换出 |
| 写时复制 (CoW) | 共享 Prefix KV-Cache |

**视觉建议**: 左侧 OS 虚拟内存示意图，右侧 PagedAttention KV 块管理图，中间用箭头连接表示"思想迁移"

**关键效益**:
- **吞吐量提升**: vLLM 比 HuggingFace Transformers **快 24x**
- **显存利用率**: 接近 100%（传统方式只有 20-40%）

**主流推理框架对比**:

| 框架 | 核心技术 | 出处 |
|------|---------|------|
| **vLLM** | PagedAttention + Continuous Batching | UC Berkeley, SOSP 2023 |
| **TGI** | 动态批处理 | HuggingFace |
| **SGLang** | RadixAttention（前缀树缓存） | Stanford |

**数据来源**: vLLM/PagedAttention (Kwon et al., SOSP 2023)

---

# 第13页：工作流模式

**标题**: Agent 怎么"组队工作"？

**正文：6种工作流模式表**

| 模式 | 说明 | 代表框架 | 适用场景 |
|------|------|----------|----------|
| **串行链** | A→B→C 顺序执行 | LangChain | 简单流程 |
| **DAG（有向无环图）** | 并行+依赖关系 | LangGraph | 复杂依赖 |
| **循环图** | 带反馈循环的状态机 | LangGraph | 需要重试/迭代 |
| **角色分工** | 每Agent一个角色 | MetaGPT, CrewAI | 软件开发 |
| **辩论/投票** | 多Agent讨论达成共识 | ReConcile | 决策问题 |
| **层级委派** | HostAgent → AppAgent | UFO2 | 跨应用操作 |

**主流框架对比表**:

| 框架 | 定位 | 数据 |
|------|------|------|
| **LangGraph** | 图状态机，生产级 | 400+ 公司用（LinkedIn, Uber） |
| **CrewAI** | 角色团队，快速原型 | $18M 融资，100K agent/天 |
| **MetaGPT** | 软件开发SOP | ICLR 2024 |
| **AutoGen** | 对话框架 | Microsoft，GitHub数万Stars |

**工业实践箴言（底部高亮）**:
> 原型阶段用 CrewAI（快），生产阶段迁移到 LangGraph（稳）

**数据来源**: MetaGPT (arXiv:2308.00352), AutoGen (arXiv:2308.08155)

---

# 第14页：工业扩展

**标题**: 从 Demo 到生产：Agent 已经规模化部署

**核心数据点（大字突出展示）**:

> 🚀 **E2B 沙箱使用量**：
>
> 2024.03 → 4 万会话/月
>
> 2025.03 → **1500 万会话/月**
>
> **= 375x 增长**
>
> ~50% Fortune 500 公司在用

**协议标准化趋势**:

| 协议 | 提出方 | 时间 | 作用 |
|------|--------|------|------|
| **MCP** (Model Context Protocol) | Anthropic | 2024.11 | Agent 调用工具的标准协议 |
| **A2A** (Agent-to-Agent) | Google | 2025 | Agent 间通信协议 |
| **Agent Protocol** | 社区 | 2024-2025 | 通用 Agent 接口 |

**2024→2026 关键变化（4个要点）**:
1. **从 Demo 到生产**: 沙箱量 375x 增长
2. **协议标准化**: MCP / A2A 让不同 Agent 互通
3. **从单到多 Agent**: MetaGPT/CrewAI 企业级部署
4. **安全意识觉醒**: Agent 安全研究成最大子方向（91/600+ 论文）

**视觉建议**: 中央放一个 E2B 增长曲线图（4万→1500万），用粗线条 + 醒目橙色

**数据来源**: E2B 官方数据 (2025.03), Anthropic MCP (2024.11), Google A2A (2025)

---

# 第15页：性能特征 ★ — 时间延迟

**标题**: Agent 比人慢 10 倍——准确率超人，效率远不及

**核心冲击数据（顶部大字）**:

> 同一任务在 OSWorld 基准上：
>
> 👤 **人类**: ~2 分钟
>
> 🤖 **AI Agent**: **>20 分钟** = **10 倍慢**

**OSWorld 成功率演进（左侧图表）**:

| 时间 | 系统 | 成功率 |
|------|------|--------|
| 2024 初 | GPT-4V | 12.24% |
| 2024 底 | Agent S | 20.58% |
| 2025.10 | OSAgent | **76.26%** |
| 人类基线 | — | 72.36% |

> 18个月内：12% → 76%，**已超越人类准确率，但延迟仍是 10 倍**

**延迟来源分解（右侧饼图）**:

| 来源 | 占比 |
|------|------|
| **LLM 推理（规划+反思）** | **75%~94%** |
| 环境执行（bash/GUI） | ~10% |
| 网络延迟 | ~5% |

**步骤数膨胀**:
- 最优路径：N 步
- Agent 实际：**1.4 × N 步**（多 40% 冗余）

**关键洞察（底部）**:
> "随着任务步骤增多，每一步的延迟可比开始时**增加 3 倍**"——因为上下文累积

**数据来源**:
- OSWorld (arXiv:2404.07972, NeurIPS 2024)
- OSWorld-Human (arXiv:2506.16042, ICML 2025)

---

# 第16页：性能特征 ★ — 计算特征

**标题**: Agent 计算的本质：矩阵乘法 + 注意力

**Transformer 推理两阶段（左侧）**:

| 阶段 | 特征 | 瓶颈 | 可并行 |
|------|------|------|--------|
| **Prefill**（处理 prompt） | 计算密集 (compute-bound) | GPU 算力 | ✅ 高度并行 |
| **Decode**（逐 token 生成） | 访存密集 (memory-bound) | GPU 显存带宽 | ❌ 串行 |

**关键公式（中央醒目）**:

```
LLM 推理 FLOPs ≈ 2 × 参数量 × 输入token数

例：Llama-70B @ 1000 tokens
  = 2 × 70G × 1000 = 140 TFLOPs
  H100 (~990 TFLOPS) → ~0.14 秒
```

**Attention 复杂度（右侧）**:

```
标准 Attention:  O(n²) ← 序列翻倍 → 计算翻4倍
Flash Attention: O(n²) FLOPs，但 O(n) 显存 + 2-4x 实际加速
                 (Tri Dao, NeurIPS 2022, arXiv:2205.14135)
```

**对 Agent 的影响（底部要点）**:
- Agent 多轮对话 → 上下文线性增长 → 计算量平方增长
- Prefill 可批处理 → 多 Agent prompt 一起处理（吞吐高）
- Decode 无法批处理 → 单 Agent 独占 GPU（延迟瓶颈）
- **优化方向**: PagedAttention, 推测解码, KV-Cache 压缩

**视觉建议**: 中央放一个曲线图——X轴是 token 数，Y轴是计算量，标准 Attention 是抛物线（O(n²)），Flash Attention 是接近直线（实际 O(n)）

**数据来源**:
- "Attention is All You Need" (Vaswani et al., 2017)
- Flash Attention (Tri Dao, NeurIPS 2022, arXiv:2205.14135)
- Long-Context Infrastructure (Introl, 2025)

---

# 第17页：性能特征 ★ — 内存特征

**标题**: Agent 内存层次：从 GPU 显存到向量数据库

**记忆层次架构图（中央，重点视觉元素）**:

```
              延迟低 / 容量小
                    ↑
    ┌──────────────────────────────┐
    │ KV-Cache（GPU 显存）          │ 0ms
    │ 推理引擎自动管理               │
    ├──────────────────────────────┤
    │ LLM 上下文窗口（短期记忆）     │ ~Attention延迟
    │ 128K - 1M tokens             │
    ├──────────────────────────────┤
    │ RAG 检索（工作记忆）          │ ~100ms
    │ 向量数据库                    │
    ├──────────────────────────────┤
    │ 持久化存储（长期记忆）         │ ~1-10s
    │ 数据库 / 文件系统              │
    └──────────────────────────────┘
                    ↓
              延迟高 / 容量大
```

**KV-Cache 大小公式**:

```
KV-Cache = 2 × num_layers × d_model × seq_len × sizeof(dtype)

实例：
- Llama-70B @ 4K tokens, fp16    → ~40 GB
- Llama-70B @ 128K tokens, fp16  → ~1.28 TB（爆炸）
- 1M tokens (优化后)              → ~15 GB/用户
```

**MemOS 性能数据（论文 arXiv:2507.03724, 2025）**:

| 指标 | 提升 |
|------|------|
| 时间推理能力 | **+159%** |
| 整体准确率 | **+38.97%** |
| Token 开销 | **-60.95%** |

**"Lost in the Middle" 现象**:
> 信息放在上下文中间位置时，模型性能下降 **~40%**——名义窗口 ≠ 有效窗口

**视觉建议**: 中央记忆层次图用渐变色（顶部冷色→底部暖色），对应"快但小→慢但大"

**数据来源**:
- MemOS (arXiv:2507.03724, 2025)
- Long-Context Infrastructure (Introl, 2025)
- "Lost in the Middle" (Liu et al., 2023)

---

# 第18页：性能特征 ★ — 成本特征

**标题**: 上下文越长，每一轮越贵——指数级膨胀

**冲击对比（顶部大字）**:

> 第 1 轮对话：14 token 问题 → **$0.0018**
>
> 第 260 轮对话：同样问题 → **$2.41**
>
> = **1339 倍价格**（仅因为上下文累积）

**Token 定价表（2026年）**:

| 模型 | 输入 ($/1M) | 输出 ($/1M) |
|------|-----------|-----------|
| Claude Opus 4.6 | $5 | $25 |
| Claude Sonnet 4.6 | $3 | $15 |
| GPT-4o | $2.5 | $10 |
| DeepSeek V3 | $0.27 | $1.10 |

**实际 Agent 任务成本**:

| 场景 | 成本 | 来源 |
|------|------|------|
| SWE-bench 单任务 (DeepSeek) | $1.30 | vals.ai |
| Claude Code 普通用户 | <$12/天 | Anthropic 官方 |
| Claude Code 重度使用 | $500-2000/月 | 开发者反馈 |

**关键洞察（底部高亮）**:
> 用户消息仅占 **~1.3%** 的总 token，**~98.7% 是系统提示和上下文重放**
>
> → 上下文管理是 Agent 成本控制的核心

**视觉建议**: 折线图：X轴是对话轮数，Y轴是单次成本，明显看到指数增长

**数据来源**: Rahul Powar, "The Hidden Cost of Hello" (Medium, 2025), vals.ai 2026

---

# 第19页：沙箱隔离与安全

**标题**: Agent 在执行代码前——必须先关进盒子

**沙箱隔离方案对比（左侧表）**:

| 方案 | 安全性 | 启动速度 | 代表 |
|------|-------|---------|------|
| Docker 容器 | 中（共享内核） | ~1s | 通用 |
| gVisor | 中高（用户态内核） | 较快 | Google |
| **MicroVM (Firecracker)** | **高（独立内核）** | **~150ms** | **E2B** ⭐ |
| 完整 VM | 最高 | ~10s | VMware |

**为什么是 MicroVM？**
> 容器共享内核 → 一个漏洞可逃逸到宿主机
>
> MicroVM 每个沙箱独立内核 → 硬件级隔离

**Agent 4类安全威胁（右侧表）**:

| 威胁 | 机制 | 代表论文 |
|------|------|---------|
| **提示注入** | 外部内容植入恶意指令 | INJECAGENT (2024) |
| **后门攻击** | 污染 RAG 知识库 | AgentPoison (NeurIPS 2024) |
| **多Agent传播** | 一张图感染百万 Agent | Agent Smith (arXiv:2402.08567) |
| **隐私泄露** | 从 Agent 记忆提取隐私 | MEXTRA (2025) |

**视觉建议**:
- 左侧用 4 层堆叠图展示隔离深度（Docker→gVisor→MicroVM→VM）
- 右侧用 4 个攻击图标 + 简短说明

**底部洞察**:
> Agent 安全是 Awesome-Agent-Papers 仓库**最大子方向**——**91/600+ 论文（15.2%）**

**数据来源**: AgentPoison (NeurIPS 2024), Agent Smith (arXiv:2402.08567), E2B 数据

---

# 第20页：总结与展望

**标题**: 6 大趋势 + 4 个开放问题

**6 大趋势（左侧）**:

1. 🔥 **从 Demo 到生产**: 沙箱使用量 375x 增长，企业级部署成熟
2. 🧠 **Agent OS 成型**: AIOS / UFO2 / MemOS — 把 OS 思想搬到 Agent 层
3. 🤖 **GUI Agent 突破**: OSWorld 成功率 12% → 76%（超越人类）
4. 🔗 **协议标准化**: MCP / A2A 让 Agent 互通
5. 🛡️ **安全研究爆发**: 占论文 15.2%，最大子方向
6. 💾 **记忆主动管理**: A-Mem / MemOS，从被动存储到主动调度

**4 个开放问题（右侧）**:

1. **效率瓶颈**: 准确率超越人类，但延迟仍 10 倍
2. **多 Agent 失败率高**: 41-86.7%（MAST 论文）
3. **成本爆炸**: 长对话成本指数增长
4. **安全防御不完善**: 提示注入仍无根本解

**研究脉络（底部时间线）**:

```
2022      →    2023      →    2024      →    2025      →    2026
ReAct        AutoGen        AIOS           UFO2/MemOS      Agentic AI
CoT          MetaGPT        OSWorld        SWE-bench↑     普及部署
                            CodeAct        Computer Use
```

**结尾金句（底部居中大字）**:
> Agent OS 不是单一技术，而是把**操作系统的智慧**重新搬到**智能体时代**

**数据来源**: 综合 600+ 论文（Awesome-Agent-Papers 仓库）

---

# 附录：交付给 PPT 生成 AI 的关键提示

**生成 PPT 时请告诉它**:

1. **页数**: 20 页
2. **比例**: 16:9 横版
3. **风格选择**: corporate（推荐）/ notion / minimal
4. **配色**: 深蓝 #1E3A8A 主色 + 浅灰 #F5F5F5 背景 + 橙色 #F97316 高亮数据
5. **字体**: 中文-思源黑体，英文-Inter
6. **不要**: 页码、AI 套话（如 "Let's dive into"、"Exciting"）、过度装饰
7. **要**: 每页一个核心观点 + 数据有来源 + 用图替代纯文字

**重点强调的页**:
- 第 11 页（AIOS 架构图）
- 第 15-18 页（性能特征 ★，是汇报核心）
- 第 20 页（总结，要有冲击力）

**所有数据来源已在每页标注**，请保留 arXiv ID 作为引用。

---

*生成时间: 2026-04-28*
*基于：本周汇报_Agent基础概念与系统特征.md + Agent_OS调研报告.md*
