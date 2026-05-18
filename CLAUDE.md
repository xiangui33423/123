# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 这个目录是什么

SII 2026 夏令营**软件测试课题**的工作区。任务是：给 AutoGen 多智能体系统设计一套自动化测试方案，跑通"用例生成 → 运行 → 故障诊断"三步。课题描述见 `2026夏令营命题-软件测试.pdf`。

父目录 `../CLAUDE.md` 是整个夏令营备考材料的总览（中文回答、平台工具链 Python 3.7 / Java 8 / gcc 7.3.0 等）；本文件只覆盖 test/ 子项目的细节。

## 三个被测系统（SUT）

每个都是从 GitHub 拿的真实 AutoGen 项目，课题方在其中**预埋了故障**，自动化测试方案要把这些故障找出来：

- `AutoGen_IterativeCoding-main/` — 迭代式代码生成（commenter + scripter 双 agent，human_input_mode=ALWAYS，跑的时候必须 mock 掉 input）。入口 `main.py`，业务在 `IterativeTools.py` / `AndyTools.py`。
- `autogen-financial-analysis-main/` — 金融分析多智能体系统。实际跑的简化版在 `simple_autogen/`，比顶层那一坨 Docker/k8s/Prometheus 配置文件相关性强得多。该子目录里**自带 CLAUDE.md / QWEN.md**，需要时再读。
- `research-agents-3.0-main/research-agents-3.0-main/app.py` — 研究类 agent 系统，单文件 demo。

**注意**：这些项目是从 Windows 解压过来的，每个文件旁边都有同名 `*:Zone.Identifier` 元数据文件，可以忽略。

## 我们自己的代码：`auto_tester/`

这是要交付的测试方案本体。当前 4 个模块，全部在写作中：

```
auto_tester/
  config.py            # LLM 后端配置（多 backend：openai / deepseek / ollama / sii）
  instrument.py        # 用 monkey-patch 在 AutoGen 上挂 trace 钩子
  runner.py            # 跑单个 TestCase，吐 RunResult
  coverage_metrics.py  # 6 维自定义覆盖率（代码/agent/transition/tool/tool_param/exception）
```

### 关键架构决策

1. **无侵入插桩**：`instrument.Tracer` 通过 monkey-patch 三个 hook 点收集 trace，不改 SUT 代码：
   - `ConversableAgent.generate_reply` → 谁发言
   - `GroupChat.select_speaker` → speaker 转移对
   - `ConversableAgent.execute_function` → 工具调用 + 参数
   退出 with 块时自动还原。所有 `tracer` 通过模块级全局变量在闭包里共享。

2. **覆盖率是"6 维加权平均"，不是单纯行覆盖率**——这是命题硬性要求（"单纯代码覆盖率无法充分反应测试充分程度"）。`TargetSpec` 描述"理论上应覆盖什么"，`CoverageAccumulator` 跨多次 run 用并集聚合实际覆盖。`aggregate_score` 给一个 0~1 的总分。

3. **LLM 后端可切**：`config.py` 里 4 个 preset。课题指定**被测系统**用 DeepSeek V4 flash + qwen2.5-coder:7b 本地，**测试方案本身**用 DeepSeek V4 pro。DeepSeek API 暂时拿不到，目前用 codex（OpenAI 兼容接口，配置在 `~/.codex/config.toml`，env_key=OPENAI_API_KEY）替代，后续要换回去。

4. **runner 里的 mock 链**：被测系统跑起来一般要 mock 掉三类东西——`builtins.input` + `ConversableAgent.get_human_input`（应对 human_input_mode=ALWAYS）、LLM、tool 函数。`_patch_tools` 走的是"全 sys.modules 扫名字替换"的偷懒路径，按需扩展。

## 常用命令

```bash
# 跑 auto_tester 自检（不依赖 LLM）
cd /home/hahaha/Document/cz/test/auto_tester
python -c "import config, instrument, runner, coverage_metrics; print('OK')"

# 验配置加载
python -m auto_tester.config   # __main__ 里打印 ollama backend 配置

# 装依赖（AutoGen + 覆盖率）
pip install pyautogen coverage

# 单独跑某个 SUT（验证它能起来）
cd AutoGen_IterativeCoding-main && python main.py        # 会要 OpenAI key + 真人交互
cd autogen-financial-analysis-main/simple_autogen && python main.py
cd research-agents-3.0-main/research-agents-3.0-main && python app.py
```

## 命题里的硬约束（写代码时不要违反）

- 故障目标**仅限应用层 + AutoGen 框架层**，不查 LLM 本身的幻觉。判定故障"能否通过改代码缓解"是判别标准。
- 自动化流程必须**端到端无人工**：开测前可以喂额外配置/元数据，开测之后到出报告中间不能 prompt 用户。
- 平台环境是老的（Python 3.7 / Java 8 / gcc 7.3.0），但本课题代码在本地 WSL 上跑，可以用更新的语法——交付给评审时再考虑兼容性。
- PDF 是水印过的个人副本，**不要往外传**，只作为参考。
