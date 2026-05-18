# DEVLOG · 做题过程与优化方案

按时间倒序记录设计决策、踩坑、优化思路。每次有新想法或方向调整也补在这里。

---

## v0.1 — scaffold（当前）

**已有组件**

- `auto_tester/instrument.py` — 通过 monkey-patch 三个 hook 点（`ConversableAgent.generate_reply` / `GroupChat.select_speaker` / `ConversableAgent.execute_function`）无侵入收集 trace。退出 with 自动还原。`tracer` 用模块级全局变量在闭包间共享。
- `auto_tester/runner.py` — `TestCase`/`RunResult` 数据类 + `run_case`。挂 `coverage.py` 收行覆盖；mock 掉 `builtins.input` + `ConversableAgent.get_human_input`（应对 IterativeCoding 那个 `human_input_mode=ALWAYS`）；`_patch_tools` 走"全 sys.modules 扫名字替换"的简化路径。
- `auto_tester/coverage_metrics.py` — 6 维覆盖率：`code / agent / transition / tool / tool_param / exception`；`TargetSpec` 描述理论该覆盖什么，`CoverageAccumulator` 跨多 run 用并集聚合，`aggregate_score` 给 0~1 加权总分。
- `auto_tester/config.py` — 4 个 LLM backend preset：`openai / deepseek / ollama / sii`。课题指定**被测系统**走 DS-V4-flash + qwen2.5-coder:7b 本地，**测试方案**走 DS-V4-pro。DeepSeek API 暂未拿到，临时用 codex（OpenAI 兼容接口，`~/.codex/config.toml` 已配，`env_key=OPENAI_API_KEY`）顶替。

**关键决策**

- **为什么不用 pytest 风格**：被测对象是非确定性的 LLM-driven 多智能体系统，单 case 单断言的模式太脆。采用"跑 trace + 跨 case 聚合覆盖率 + LLM-as-judge 诊断"的流水线更合适。
- **为什么覆盖率分 6 维**：命题原话"单纯代码覆盖率无法充分反应测试充分程度"。多智能体的关键状态空间是消息流和角色交互，不是控制流。
- **为什么 mock LLM 是可选的**：完全 mock 会失去对真实 LLM 行为下故障的检测能力；完全不 mock 又会有不可复现性和 quota 问题。所以 runner 留口子可配。

**踩坑记录**

- 上次会话在 `auto_tester/` 里多 init 了一个 `.git`，导致外层 repo 把它当 submodule。v0.1 收尾时清掉，把 git root 提到 `test/`。
- `/home/hahaha/` 这一层也有个孤立的 `.git`（无 commit），先不动，但需要警惕：在 test/ 子目录之外执行 git 命令会被它捕获，所以所有 git 操作都用 `git -C /home/hahaha/Document/cz/test` 显式锁定路径。

**遗留**

- `runner._patch_tools` 当前过于宽松（全 sys.modules 扫名字），可能误 patch 同名函数；后续按"按 SUT 显式声明 module" 收紧。
- 6 维覆盖率的权重是拍脑袋的（各 0.2 / 0.1），v0.4 之后用三个 SUT 的实际数据校准。

---

## v0.2 计划（下一步）

目标：选一个最简单的 SUT，把"生成 → 运行 → 诊断"端到端打通。

- 候选 SUT：`AutoGen_IterativeCoding-main`（双 agent，结构最简单，但需要 mock 文件系统）或 `research-agents-3.0-main`（单文件，最易上手）。倾向后者。
- 用例生成 v0.2：先 hardcoded 3-5 条 `TestCase`（覆盖正常路径、边界、空输入、异常输入）。
- 诊断器 v0.2：纯规则——`exception != None` / `timeout` / 没产生任何 reply / agent 反复 self-loop 无收敛 → 标记为故障。
- pipeline.py 串起来：`generate → run → diagnose → emit report (JSON + Markdown)`。

---

## 优化方向池（待 v0.2 之后看实际效果选）

- **测试用例生成**：LLM 读 SUT 代码/文档生 case 时，按"应用层 vs 框架层故障"分类提示词；引入 metamorphic relations（同义改写 prompt 应产生语义相同的输出轨迹）。
- **故障诊断**：LLM-as-judge + few-shot 故障样例；引入"故障模式库"（如：循环不收敛、工具调用参数错误、speaker 选择死锁、超时）。
- **覆盖率**：增加"消息长度分布""tool 调用顺序模式""错误恢复路径"三个维度；用 information gain 给维度自动权重。
- **mutation testing**：对 SUT 做小幅变异（改 system prompt 关键词、删 tool、改 max_turns），看测试套件能否发现，给出 mutation score。
- **报告**：故障报告附带最小复现 trace；误报判定的依据写清楚。

---

## 调研待办（用户后续会给指令）

- AutoGen 官方测试实践（有没有 hooks API 比 monkey-patch 干净）
- 多智能体测试相关论文关键词：metamorphic testing、LLM-as-judge、agent simulation、property-based testing for stateful systems
- DeepSeek V4 API 接入文档（用户拿到 key 后切回去）
