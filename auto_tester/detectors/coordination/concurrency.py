"""C-CONC · 并发竞态 —— 多 agent 异步竞争 / 同步缺失。

agent 互联场景下, 两 agent 同时操作同一资源是经典并发 bug。本检测器从
trace 时间戳找 race signal:

判定 (heuristic, confidence=0.6 因时间戳精度有限):
- 同一 tool 在极短时间窗 (< 0.1s) 内被两次调用且 caller agent 不同 → race
- 两 reply 时间戳差 < 0.01s 且 agent 不同 → 异步并发 (AutoGen 框架通常
  同步轮转, 极短间隔疑似异步竞争)
- exception type 含 'lock' / 'race' / 'concurrent' 关键字
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx, _is_framework_agent


def detect(ctx: DetectorCtx, *, tool_race_window: float = 0.1,
           reply_race_window: float = 0.01) -> list[Violation]:
    out: list[Violation] = []

    # 1) 同 tool 短时间窗内不同 caller
    tool_calls = [e for e in ctx.events if getattr(e, "kind", None) == "tool_call"]
    for i in range(len(tool_calls) - 1):
        a, b = tool_calls[i], tool_calls[i + 1]
        if a.data.get("func") == b.data.get("func") and \
           abs(b.ts - a.ts) < tool_race_window:
            # 找 caller (上一个 reply 的 from_)
            ca_idx = max((j for j in range(len(ctx.events))
                          if ctx.events[j] is a), default=-1)
            cb_idx = max((j for j in range(len(ctx.events))
                          if ctx.events[j] is b), default=-1)
            ca = None; cb = None
            for j in range(ca_idx - 1, -1, -1):
                if getattr(ctx.events[j], "kind", None) == "reply":
                    ca = ctx.events[j].data.get("from_"); break
            for j in range(cb_idx - 1, -1, -1):
                if getattr(ctx.events[j], "kind", None) == "reply":
                    cb = ctx.events[j].data.get("from_"); break
            if ca and cb and ca != cb:
                out.append(Violation(
                    rule="C-CONC/tool_race",
                    severity="H", category="framework",
                    confidence=0.6,
                    evidence={"tool": a.data.get("func"),
                              "callers": [ca, cb],
                              "ts_delta": round(b.ts - a.ts, 4),
                              "note": "同 tool 极短时窗内不同 agent 调用, 疑似并发竞争"},
                ))

    # 2) 相邻 reply 异常短间隔 (跳过框架内部 agent)
    replies = [e for e in ctx.events if getattr(e, "kind", None) == "reply"]
    for i in range(len(replies) - 1):
        a, b = replies[i], replies[i + 1]
        ag_a = a.data.get("from_"); ag_b = b.data.get("from_")
        if _is_framework_agent(ag_a) or _is_framework_agent(ag_b):
            continue
        if ag_a and ag_b and ag_a != ag_b and \
           (b.ts - a.ts) < reply_race_window and (b.ts - a.ts) >= 0:
            out.append(Violation(
                rule="C-CONC/concurrent_reply",
                severity="M", category="framework",
                confidence=0.6,
                evidence={"agents": [ag_a, ag_b],
                          "ts_delta": round(b.ts - a.ts, 4),
                          "note": "两 agent 极短间隔 reply, AutoGen 一般同步轮转, 疑异步"},
            ))

    # 3) 异常含并发关键字
    for e in ctx.events:
        if getattr(e, "kind", None) == "exception":
            msg = str((e.data or {}).get("msg", "")).lower()
            if any(k in msg for k in ("race condition", "deadlock", "lock timeout",
                                       "concurrent modification", "wasn't released")):
                out.append(Violation(
                    rule="C-CONC/concurrency_exception",
                    severity="H", category="framework",
                    confidence=0.9,
                    evidence={"exc_type": (e.data or {}).get("type"),
                              "msg": msg[:200]},
                ))
    return out
