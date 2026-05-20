"""C-STATIC/dead_agent —— LLM-backed agent 构造了但从未在 initiate_chat / GroupChat 引用。

业内对应: 软件工程经典 dead code; MAS-specific (注册了不让说话 = 设计意图错)。
"""
from ...mas_ir import pass_dead_agent as detect

__all__ = ["detect"]
