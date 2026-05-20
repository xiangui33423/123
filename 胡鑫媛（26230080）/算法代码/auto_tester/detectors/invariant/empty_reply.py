"""I-INV/agent_emitted_empty_reply —— LLM-backed agent 不应产空 reply。

业内对应: 应用层输出兜底缺失 (LLM 输出空 → 下游 IndexError)。
关联 GT: I-19。
"""
from ...oracle import rule_agent_emitted_empty_reply

__all__ = ["rule_agent_emitted_empty_reply"]
