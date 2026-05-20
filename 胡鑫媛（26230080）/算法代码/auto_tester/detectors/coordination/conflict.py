"""C-CONF · 决策冲突 —— 两 agent 对同一议题给矛盾结论。

老师明示算缺陷。语义比对纯规则做不到, 我们用**反义关键词对**启发式: 扫 reply
content, 凡两条出现于不同 agent 且包含一组反义 token (如 approve/reject) 的相邻
reply, 标 confidence=0.6 的冲突候选, 走 LLM-judge 复核 (不滤幻觉策略, 沿用)。

不取所有 reply 两两组合 (O(n^2) 噪声大), 只取**相邻** reply (协作场景里冲突
最可能体现在直接对话上下)。规则版输出能给 oracle_c 一个具体 case 焦点, 比让
judge 从头扫全 trace 高效。
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx, _ordered_replies


_OPPOSITE_PAIRS = [
    ("approve", "reject"),
    ("accept", "reject"),
    ("valid",   "invalid"),
    ("pass",    "fail"),
    ("yes",     "no"),
    ("ok",      "not ok"),
    ("correct", "incorrect"),
    ("agree",   "disagree"),
    ("true",    "false"),
    ("通过",     "拒绝"),
    ("通过",     "驳回"),
    ("同意",     "反对"),
    ("正确",     "错误"),
]


def _has_token(text: str, tok: str) -> bool:
    return tok.lower() in text.lower()


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    replies = _ordered_replies(ctx.events)
    for i in range(len(replies) - 1):
        a, b = replies[i], replies[i + 1]
        ag_a = a.data.get("from_"); ag_b = b.data.get("from_")
        if not ag_a or not ag_b or ag_a == ag_b:
            continue
        ca = a.data.get("content") or ""
        cb = b.data.get("content") or ""
        if not ca or not cb:
            continue
        for pos, neg in _OPPOSITE_PAIRS:
            if (_has_token(ca, pos) and _has_token(cb, neg)) or \
               (_has_token(ca, neg) and _has_token(cb, pos)):
                out.append(Violation(
                    rule="C-CONF/opposing_decision",
                    severity="M", category="app",
                    confidence=0.6,
                    evidence={
                        "agent_a": ag_a, "agent_b": ag_b,
                        "tokens": [pos, neg],
                        "preview_a": ca[:120],
                        "preview_b": cb[:120],
                        "note": "启发式: 反义 token 对; 需 LLM-judge 复核",
                    },
                ))
                break    # 一对 reply 只报一次
    return out
