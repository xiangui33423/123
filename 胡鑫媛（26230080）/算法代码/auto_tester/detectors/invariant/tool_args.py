"""I-INV/tool_args_parseable —— LLM 产的 tool 参数必须可 JSON 解析。

业内对应: TRAIL Formatting Errors / AgentRx #3 Invalid Invocation。
"""
from ...oracle import rule_tool_args_parseable

__all__ = ["rule_tool_args_parseable"]
