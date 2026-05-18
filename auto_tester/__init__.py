"""auto_tester：面向 AutoGen 多智能体系统的自动化测试方案。

子模块:
    config             LLM 后端配置
    instrument         无侵入 trace（monkey-patch AutoGen 三个 hook 点）
    runner             跑单个 TestCase，吐 RunResult
    coverage_metrics   6 维自定义覆盖率聚合
"""

__version__ = "0.1.0"
