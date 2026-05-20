"""C-ORD · 时序错 —— speaker 转移违反 SpecJSON 声明的依赖序。

SpecJSON `agent_relationships` 定义了 from→to 的 initiate_chat / function_call /
reply 边。这构成一个 (有向) 依赖图: 下游 agent 应该在上游 agent 至少发过一次声后
才出场。若运行 trace 里下游 agent 先于其唯一上游说话, 就是时序违规。

判定 (deterministic, confidence=1.0):
- 对每个 (from, to) initiate_chat / function_call 边: 在 trace replies 时序上,
  若 to agent 的首次出场早于 from agent 的首次出场 → 触发
- 退化 case: from 在 trace 里压根没出现, 但 to 出现了 → 触发 (上游缺失)
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx, _ordered_replies


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    rels = ctx.sut_spec.get("agent_relationships") or []
    if not rels:
        return out

    replies = _ordered_replies(ctx.events)
    first_seen: dict[str, int] = {}
    for i, e in enumerate(replies):
        ag = e.data.get("from_")
        if isinstance(ag, str) and ag and ag not in first_seen:
            first_seen[ag] = i

    for r in rels:
        if not isinstance(r, dict):
            continue
        dep_type = (r.get("dep_type") or "").lower()
        if dep_type not in {"initiate_chat", "function_call", "reply"}:
            continue
        fr, to = r.get("from"), r.get("to")
        if not (isinstance(fr, str) and isinstance(to, str)):
            continue
        if to not in first_seen:
            continue   # to 没出现就不能算时序错
        if fr not in first_seen:
            out.append(Violation(
                rule="C-ORD/upstream_missing",
                severity="M", category="framework",
                confidence=1.0,
                evidence={"from": fr, "to": to, "dep_type": dep_type,
                          "note": "上游 agent 从未发言, 下游 agent 已发言"},
            ))
        elif first_seen[to] < first_seen[fr]:
            out.append(Violation(
                rule="C-ORD/inverted_order",
                severity="M", category="framework",
                confidence=1.0,
                evidence={"from": fr, "to": to, "dep_type": dep_type,
                          "first_seen_from": first_seen[fr],
                          "first_seen_to": first_seen[to]},
            ))
    return out
