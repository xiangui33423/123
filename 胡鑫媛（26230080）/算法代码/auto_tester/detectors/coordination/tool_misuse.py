"""C-TMU · 工具输出误读 —— tool 报错但 agent 当成功继续 (AgentRx #4 结构子集)。

AgentRx 论文里"Misinterpretation of Tool Output" 24-34% 频率, 全行业最高频
MAS 故障。完整版需要语义判定 (oracle_c 覆盖), 但有一个**结构化子集可抓**:

  tool_result.ok = False
  → 下游 agent 的下一条 reply 不应该当作成功继续 (应错误处理 / 重试 / 报错)

判定 (heuristic, confidence=0.7):
- 找 tool_result.ok=False 事件
- 找紧接其后的下游 reply (跨 agent 算)
- 若该 reply 不含 error / fail / retry / cannot 等 acknowledgement 关键字
  → 触发 (agent 当成功在用错误的输出继续)
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx


_ERROR_ACK_TOKENS = (
    "error", "fail", "failed", "retry", "cannot", "could not", "unable",
    "出错", "失败", "重试", "无法", "异常",
)


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    events = list(ctx.events)
    for i, e in enumerate(events):
        if getattr(e, "kind", None) != "tool_result":
            continue
        if (e.data or {}).get("ok", True):
            continue
        # 找紧接其后的下游 reply
        next_reply = None
        for j in range(i + 1, min(i + 6, len(events))):
            if getattr(events[j], "kind", None) == "reply":
                next_reply = events[j]
                break
        if next_reply is None:
            continue
        content = str((next_reply.data or {}).get("content", "")).lower()
        if not content:
            continue
        if any(tok in content for tok in _ERROR_ACK_TOKENS):
            continue    # agent 已经 acknowledge 错误, OK
        out.append(Violation(
            rule="C-TMU/tool_error_ignored",
            severity="H", category="app",
            confidence=0.7,
            evidence={
                "tool": (e.data or {}).get("func"),
                "tool_err_preview": str((e.data or {}).get("err", ""))[:150],
                "downstream_agent": (next_reply.data or {}).get("from_"),
                "downstream_reply_preview": content[:150],
                "note": "tool 返错, 下游 agent 不 acknowledge 当成功继续 (AgentRx #4 结构变体)",
            },
        ))
    return out
