"""C-TERM · 终止类故障 —— premature / unaware-of-termination。

整合 MAST FM-3.1 (Premature Termination) 与 FM-1.5 (Unaware of Termination
Conditions)。`oracle.rule_max_round_respected` 抓的是"超阈值死循环", 本检测器
抓**结束姿势**问题:

判定:
- premature_no_tool_output (deterministic, 1.0): SpecJSON `tool_calls` 非空,
  但 trace n_tool_calls = 0 且 case_output 缺关键字段 → 没出产物就结束
- unaware_max_replies (heuristic, 0.7): replies_per_agent 中**最末** agent 的
  reply 在 last_n 条里仍持续 (即仍在生成) 但 case 因外部停止 (trace 收尾无 exit
  /TERMINATE 关键词) → 不懂何时停
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx, _ordered_replies


_TERMINATE_TOKENS = ("TERMINATE", "DONE", "FINISHED", "EXIT", "完成", "结束")


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    s = ctx.trace_summary or {}
    tool_calls_spec = ctx.sut_spec.get("tool_calls") or []
    expected_tools = [(t or {}).get("name") for t in tool_calls_spec
                      if isinstance(t, dict)]
    expected_tools = [n for n in expected_tools if isinstance(n, str)]

    # 1) premature: 期望 tool 调用但 trace 一次都没
    if expected_tools and s.get("n_tool_calls", 0) == 0:
        out.append(Violation(
            rule="C-TERM/premature_no_tool_output",
            severity="M", category="app",
            confidence=1.0,
            evidence={"expected_tools": expected_tools,
                      "n_tool_calls_observed": 0,
                      "note": "SpecJSON 声明应调 tool 产产物, 但 trace 零调用"},
        ))

    # 2) unaware: 末尾 reply 无终止 token, 且 n_replies 大 (说明聊到底也没主动结束)
    replies = _ordered_replies(ctx.events)
    if len(replies) >= 6:
        tail = " ".join(((e.data or {}).get("content") or "")
                        for e in replies[-3:])
        if not any(tok.lower() in tail.lower() for tok in _TERMINATE_TOKENS):
            out.append(Violation(
                rule="C-TERM/unaware_of_termination",
                severity="M", category="framework",
                confidence=0.7,
                evidence={"n_replies": len(replies),
                          "tail_preview": tail[:200],
                          "note": "末尾 3 条 reply 无 TERMINATE/DONE 等终止信号"},
            ))

    return out
