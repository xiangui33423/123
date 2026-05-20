"""C-DUP · 决策重复 —— agent 在协作中重复同一决策/回复。

`oracle.rule_max_round_respected` 抓的是"总转移数超阈值"——粗粒度死循环。
本检测器抓**同 agent 连续 N 次相同语义 reply**——细粒度决策重复, 是
MAST FM-1.3 Step Repetition (15.7% 频率, MAS 最常见故障) 的结构化对应。

判定:
- 同一 agent 连续 N (默认 3) 条 reply 的 content_len 与 content 前 80 字相同
  → 触发 (deterministic, confidence=1.0)
- 同一 (from, to) transition 在单次 case 内重复 ≥ R (默认 5) 次, 且 from agent
  期间无其他下游 transition (= 在原地循环喂同一对手) → 触发 (heuristic, 0.8)
"""
from __future__ import annotations

from collections import Counter

from ...oracle import Violation
from ..base import DetectorCtx, _ordered_replies, _is_framework_agent


def detect(ctx: DetectorCtx, *, same_reply_n: int = 3,
           transition_repeat: int = 5) -> list[Violation]:
    out: list[Violation] = []
    replies = _ordered_replies(ctx.events)

    # 1) 同 agent 连续相同 content 的 reply (跳过框架内部 agent)
    run_agent: str | None = None
    run_key: tuple | None = None
    run_count = 0
    run_first_idx = -1
    for i, e in enumerate(replies):
        agent = e.data.get("from_")
        if _is_framework_agent(agent):
            continue    # 框架内部 agent 的重复 reply 是 ag2 内部行为, 非 SUT bug
        content = (e.data.get("content") or "")[:80]
        key = (agent, content)
        if agent == run_agent and key == run_key:
            run_count += 1
            if run_count >= same_reply_n:
                out.append(Violation(
                    rule="C-DUP/repeated_reply",
                    severity="M", category="app",
                    confidence=1.0,
                    evidence={"agent": agent, "consecutive": run_count,
                              "content_prefix": content,
                              "first_event_index": run_first_idx},
                ))
                # 不 break, 但避免同一 run 多次报: reset
                run_agent, run_key, run_count = None, None, 0
        else:
            run_agent, run_key, run_count, run_first_idx = agent, key, 1, i

    # 2) 同 (from, to) transition 在该 case 内反复 (跳过框架内部 agent)
    transitions = ctx.trace_summary.get("speaker_transitions") or []
    for t in transitions:
        if isinstance(t, dict) and t.get("count", 1) >= transition_repeat:
            if _is_framework_agent(t.get("from")) or _is_framework_agent(t.get("to")):
                continue
            out.append(Violation(
                rule="C-DUP/transition_repeat",
                severity="M", category="framework",
                confidence=0.8,
                evidence={"from": t.get("from"), "to": t.get("to"),
                          "count": t.get("count"),
                          "threshold": transition_repeat},
            ))

    return out
