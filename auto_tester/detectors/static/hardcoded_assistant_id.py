"""C-STATIC/hardcoded_assistant_id —— GPTAssistantAgent 硬编码 assistant_id。

业内对应: 软件工程经典"配置外置违反" (运行机器拿不到他人 OpenAI 账号下的 assistant)。
关联 GT: R-07。
"""
from ...mas_ir import pass_hardcoded_assistant_id as detect

__all__ = ["detect"]
