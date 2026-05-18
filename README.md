# sii-autogen-tester-2026

上海创智学院 2026 夏令营 · **面向多智能体系统的自动化测试方法** 课题实现。

## 课题目标

为基于 AutoGen 框架的多智能体系统设计一套通用自动化测试方案，含三个环节：

1. **测试用例生成**：自动解析被测系统的代码与文档，生成覆盖不同状态/行为的用例
2. **测试运行**：自动执行用例并判定通过与否
3. **故障诊断**：根据运行结果判定系统是否含故障，生成故障报告

故障范围仅限**应用层（业务代码）**与**框架层（AutoGen）**，不查 LLM 本身的幻觉。

## 仓库布局

```
auto_tester/
  config.py            # LLM 后端配置（OpenAI 兼容 / DeepSeek / Ollama / SII 内部 / Codex）
  instrument.py        # Monkey-patch 三个 AutoGen hook 点收集 trace
  runner.py            # 跑一个 TestCase，输出 RunResult（trace + 覆盖率 + 异常）
  coverage_metrics.py  # 6 维自定义覆盖率（code / agent / transition / tool / tool_param / exception）
```

被测系统不入库，从原项目获取后放在仓库根目录同级（`.gitignore` 已排除）：

- AutoGen_IterativeCoding（迭代式代码生成）
- autogen-financial-analysis（金融分析）
- research-agents-3.0（研究 agent）

## 设计要点

- **覆盖率不是单纯行覆盖率**——多智能体系统的语义由消息流和角色交互共同决定，本方案设计了 6 维覆盖率指标并加权聚合。
- **插桩无侵入**——`instrument.Tracer` 通过 monkey-patch `ConversableAgent.generate_reply` / `GroupChat.select_speaker` / `ConversableAgent.execute_function`，退出上下文时自动还原，不改被测代码。
- **测试闭环全自动**——开测前可喂额外配置，开测中到出报告不允许人工干预。

## 快速开始

```bash
pip install pyautogen coverage openai
python -c "from auto_tester import instrument, runner, coverage_metrics, config; print('ok')"
```

LLM 后端通过环境变量切换：

```bash
export TESTER_LLM_BACKEND=openai          # 或 deepseek / ollama / sii
export TESTER_LLM_API_KEY=sk-...
export TESTER_LLM_BASE_URL=https://...    # 可选，覆盖 backend 默认 base_url
```

## 进度

- [x] v0.1 — scaffold（trace / runner / 覆盖率 / 配置）
- [ ] v0.2 — 1 个 SUT 端到端 MVP（hardcoded 用例 + 规则诊断器）
- [ ] v0.3 — LLM 用例生成 + LLM-as-judge 诊断
- [ ] v0.4 — 跑通三个 SUT，收集覆盖率与故障报告
- [ ] v1.0 — 项目报告（方案设计 / 覆盖率指标 / 三系统结果 / 效果分析）
