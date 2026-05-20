"""C-STATIC/tool_schema_consistency —— function 在 function_map 注册但未在 llm_config.functions 声明。

业内对应: TRAIL Tool Selection Error / AgentRx #3 Invalid Invocation 的 schema 子类。
"""
from ...mas_ir import pass_tool_schema_consistency as detect

__all__ = ["detect"]
