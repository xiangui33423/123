"""C-LL · 活锁 —— 转移持续推进但无新进展。

跟死锁不同, 活锁里 agent 还在说话、speaker 一直在转, 但没产新工具结果 / 新产
物 / 新状态。MAS 里常见为 reviewer/programmer 反复"再来一版"但没出 final
artifact。

判定 (heuristic, confidence=0.7):
- n_transitions 高 (>= threshold, 默认 8) **且** 整个 case n_tool_calls=0
  且 case_output 是 None / 空 dict / 缺关键字段
- 或 transitions 高但 replies_per_agent 集中在 2 agent 来回 (90%+) 且无 tool
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx


def detect(ctx: DetectorCtx, *, transition_threshold: int = 8,
           pair_dominance: float = 0.9) -> list[Violation]:
    out: list[Violation] = []
    s = ctx.trace_summary or {}
    transitions = s.get("speaker_transitions") or []
    n_trans = sum((t.get("count", 1) if isinstance(t, dict) else 1)
                  for t in transitions)
    n_tools = s.get("n_tool_calls", 0)

    if n_trans < transition_threshold:
        return out

    # 1) 转移多但 tool 0
    if n_tools == 0:
        out.append(Violation(
            rule="C-LL/transitions_no_tools",
            severity="M", category="app",
            confidence=0.7,
            evidence={"n_transitions": n_trans, "n_tool_calls": 0,
                      "note": "对话进行多轮但没调用任何 tool / 产出工具结果"},
        ))

    # 2) 转移高度集中在 2 agent
    rpa = s.get("replies_per_agent") or {}
    total_replies = sum(rpa.values()) if rpa else 0
    if total_replies >= transition_threshold:
        top2 = sorted(rpa.values(), reverse=True)[:2]
        if total_replies and sum(top2) / total_replies >= pair_dominance \
                and n_tools == 0:
            out.append(Violation(
                rule="C-LL/two_agent_pingpong",
                severity="M", category="app",
                confidence=0.7,
                evidence={"replies_per_agent": dict(rpa),
                          "top2_share": round(sum(top2) / total_replies, 2),
                          "note": "对话集中在 2 agent 之间反复, 无产物"},
            ))

    return out
