"""C-CTX · 上下文丢失 —— 下游 agent 没拿到上游产物。

`mas_ir.pass_*` 静态扫 `clear_history=True` (F-05 类), 但运行期信号也要补:
若 SpecJSON 声明 A→B 的依赖, 但 trace 里 B 的 reply content 完全不引用 A 的
任何 reply token, 即"上下文断了"嫌疑。

判定 (heuristic, confidence=0.6 — 噪声大, 让 LLM-judge 复核):
- 对每条 `agent_relationships` 中 dep_type ∈ {initiate_chat, function_call}
  的 (A, B) 边: 找 trace 中第一条 A 的 reply 和紧接其后 B 的第一条 reply,
  对比是否有 ≥1 个长度 ≥4 的公共 token (字母/数字串)
- 完全无公共 token 且 A 的 content 非空 → 触发
"""
from __future__ import annotations

import re

from ...oracle import Violation
from ..base import DetectorCtx, _ordered_replies


_TOKEN_RE = re.compile(r"[A-Za-z0-9_一-龥]{4,}")


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text or ""))


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    rels = ctx.sut_spec.get("agent_relationships") or []
    if not rels:
        return out
    replies = _ordered_replies(ctx.events)
    if len(replies) < 2:
        return out

    # 按 agent 索引每个 agent 第一条 reply
    first_reply: dict[str, tuple[int, str]] = {}
    for i, e in enumerate(replies):
        ag = (e.data or {}).get("from_")
        if isinstance(ag, str) and ag and ag not in first_reply:
            content = (e.data or {}).get("content") or ""
            first_reply[ag] = (i, content)

    for r in rels:
        if not isinstance(r, dict):
            continue
        if (r.get("dep_type") or "").lower() not in {"initiate_chat",
                                                       "function_call"}:
            continue
        a, b = r.get("from"), r.get("to")
        if not (isinstance(a, str) and isinstance(b, str)):
            continue
        ra, rb = first_reply.get(a), first_reply.get(b)
        if not ra or not rb:
            continue
        idx_a, ca = ra
        idx_b, cb = rb
        if idx_b <= idx_a or not ca.strip() or not cb.strip():
            continue   # B 没在 A 之后说过, 或一方空
        toks_a = _tokens(ca)
        toks_b = _tokens(cb)
        if toks_a and not (toks_a & toks_b):
            out.append(Violation(
                rule="C-CTX/no_token_carryover",
                severity="M", category="app-llm-fallback",
                confidence=0.6,
                evidence={
                    "upstream": a, "downstream": b,
                    "upstream_first_reply_preview": ca[:100],
                    "downstream_first_reply_preview": cb[:100],
                    "note": "下游 agent 首条 reply 与上游无任何公共长 token, 疑上下文丢失",
                },
            ))
    return out
