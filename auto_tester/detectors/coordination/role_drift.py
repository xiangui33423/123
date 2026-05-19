"""C-RD · 角色漂移 —— agent 执行了 SpecJSON 声明外的动作。

SpecJSON `tool_calls[].executed_by` 给了每个 tool 应该被哪个 agent 执行。若
trace 里某 tool 被**别的** agent 调了, 就是越权 (对应 MAST FM-1.2 Disobey
Role Specification)。

判定 (deterministic, confidence=1.0):
- 对每个 tool_call 事件, 查谁是 calling agent (取该事件之前最近一条 reply
  的 from_), 与 SpecJSON 期望 executor 不匹配 → 触发
- 没有 calling agent 上下文 (tool_call 在 reply 之前) 不报 (避免噪声)
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx, _tool_executor_map


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    expected = _tool_executor_map(ctx.sut_spec)
    if not expected:
        return out

    # 按时序遍历, 每见 tool_call 取最近一条 reply 的 agent 作为调用者
    last_speaker: str | None = None
    for e in ctx.events:
        k = getattr(e, "kind", None)
        if k == "reply":
            ag = (e.data or {}).get("from_")
            if isinstance(ag, str) and ag:
                last_speaker = ag
        elif k == "tool_call":
            func = (e.data or {}).get("func")
            if not isinstance(func, str) or func not in expected:
                continue
            if last_speaker is None:
                continue
            exp = expected[func]
            if last_speaker != exp:
                out.append(Violation(
                    rule="C-RD/tool_executor_mismatch",
                    severity="M", category="app",
                    confidence=1.0,
                    evidence={"tool": func, "expected_executor": exp,
                              "actual_caller": last_speaker,
                              "note": "tool 被 SpecJSON 声明外的 agent 调用"},
                ))
    return out
