"""auto_tester：面向 AutoGen 多智能体系统的自动化测试方案。

模块（扁平结构，按职责分文件，不分包）:
    config       LLM 后端配置（DeepSeek V4 pro/flash、qwen 本地、codex 临时顶替）
    trace        OpenInference + OTel 采集多智能体 trace，吐归一化事件流
    runner       挂 trace + mock 跑单个 TestCase，吐 RunResult
    oracle       三类判定器（不变量 / 变形 / LLM-as-judge）
    coverage     三类覆盖率指标（结构 / 行为 / 故障空间），含 output_schema
    pipeline     串通 generator → runner → oracle → report
"""

__version__ = "0.2.0a"
