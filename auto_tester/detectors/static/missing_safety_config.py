"""C-STATIC/missing_safety_config (静态) —— AssistantAgent/UserProxyAgent 缺 max_consecutive_auto_reply。

业内对应: MAST FM-1.5 Unaware of Termination + Dissecting Bugs 配置类。
关联 GT: F-08 / F-09。
"""
from ...mas_ir import pass_lint_missing_safety_config as detect

__all__ = ["detect"]
