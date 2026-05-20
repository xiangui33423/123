"""C-HS · 交互握手错 —— request 无对应 ack/response, 或 agent 输入被忽略。

MAS 协作有隐式握手协议: agent A 通过 initiate_chat / function_call 让 B 接管,
预期 B 至少回一次给 A (或调 A 期望的 tool)。若 B 沉默 / B 调了别的 / B 直接
转给 C 而不应答 A, 都属于握手破裂 (对应 MAST FM-2.5 Ignored Other Agent's
Input)。

判定 (deterministic, confidence=0.9):
- SpecJSON agent_relationships 里凡有 (A, B, initiate_chat) 边, 期望 trace 中
  存在 B→A 的 reply transition 至少一次 (或 B→A 的 tool result)
- 若 A→B 转移出现但 B→A 反向转移**零次** → 触发 missing_ack
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    rels = ctx.sut_spec.get("agent_relationships") or []
    transitions = ctx.trace_summary.get("speaker_transitions") or []
    if not rels or not transitions:
        return out

    observed_pairs: set[tuple[str, str]] = set()
    for t in transitions:
        if isinstance(t, dict):
            fr, to = t.get("from"), t.get("to")
            if isinstance(fr, str) and isinstance(to, str):
                observed_pairs.add((fr, to))

    for r in rels:
        if not isinstance(r, dict):
            continue
        if (r.get("dep_type") or "").lower() != "initiate_chat":
            continue
        a, b = r.get("from"), r.get("to")
        if not (isinstance(a, str) and isinstance(b, str)):
            continue
        if (a, b) in observed_pairs and (b, a) not in observed_pairs:
            out.append(Violation(
                rule="C-HS/missing_ack",
                severity="M", category="framework",
                confidence=0.9,
                evidence={
                    "initiator": a, "responder": b,
                    "forward_transition_seen": True,
                    "backward_transition_seen": False,
                    "note": "A initiate_chat B, B 没回到 A —— 握手未闭合",
                },
            ))
    return out
