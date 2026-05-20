"""C-RES · 资源类故障 —— quota/rate limit/token/timeout。

老师 Q4 提的"环境配置 + 资源"类: 部分 SUT bug 是 quota/timeout/rate limit,
通用代码层抓不到 (异常吞了或返回 error string), 只能从 trace 关键字识。

判定 (deterministic, confidence=0.9):
- exception 事件 type ∈ {RateLimitError, TimeoutError, APITimeoutError, ConnectionError}
- tool_result.err / reply.content 含关键字: quota exceeded / rate limit / 429 /
  too many requests / token limit / max_tokens / context length
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx


_RESOURCE_EXC_TYPES = {"RateLimitError", "APITimeoutError", "ConnectionError",
                       "QuotaExceeded", "TokenLimitExceeded"}
_RESOURCE_KEYWORDS = (
    "quota", "rate limit", "rate_limit", "429", "too many requests",
    "token limit", "max_tokens", "context length", "context_length",
    "billing", "insufficient_quota", "服务繁忙",
)


def _has_resource_signal(text: str) -> bool:
    if not isinstance(text, str):
        return False
    t = text.lower()
    return any(k in t for k in _RESOURCE_KEYWORDS)


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    # 1) 异常事件直接命中
    for e in ctx.events:
        if getattr(e, "kind", None) == "exception":
            t = (e.data or {}).get("type", "")
            msg = (e.data or {}).get("msg", "")
            if t in _RESOURCE_EXC_TYPES or _has_resource_signal(msg):
                out.append(Violation(
                    rule="C-RES/exhaustion_exception",
                    severity="H", category="framework",
                    confidence=0.95,
                    evidence={"exc_type": t, "msg": msg[:200]},
                ))
    # 2) tool 结果 err 字段含资源关键字
    for e in ctx.events:
        if getattr(e, "kind", None) == "tool_result":
            err = (e.data or {}).get("err", "")
            if _has_resource_signal(err):
                out.append(Violation(
                    rule="C-RES/tool_resource_error",
                    severity="M", category="app",
                    confidence=0.9,
                    evidence={"func": (e.data or {}).get("func"),
                              "err_preview": str(err)[:200]},
                ))
    # 3) agent reply content 含资源关键字 (LLM 输出"服务繁忙"这种)
    for e in ctx.events:
        if getattr(e, "kind", None) == "reply":
            content = (e.data or {}).get("content", "")
            if _has_resource_signal(content):
                out.append(Violation(
                    rule="C-RES/agent_reported_resource_issue",
                    severity="M", category="app-llm-fallback",
                    confidence=0.7,
                    evidence={"agent": (e.data or {}).get("from_"),
                              "content_preview": str(content)[:150]},
                ))
    return out
