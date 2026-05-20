"""I-INV/no_silent_error —— tool 异常必有 tool_result.ok=False (不能被吞)。

业内对应: 软件工程经典"静默错误" + F-04 类。
"""
from ...oracle import rule_no_silent_error

__all__ = ["rule_no_silent_error"]
