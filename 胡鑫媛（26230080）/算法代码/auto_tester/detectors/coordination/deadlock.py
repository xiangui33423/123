"""C-DL · 死锁 —— 运行期 SUT 卡住或被外部资源阻塞。

`mas_ir.pass_blocking_input_in_speaker_selector` 已经静态扫出 `input()` 在
speaker_selector 里的情况。本检测器补**运行期**信号:

判定:
- 异常事件里出现 TimeoutError / BlockingIOError / EOFError → confidence=1.0
- shim_bypassed 事件 type=input_to_default (我们 mock 兜了 input 阻塞) → 暗示
  SUT 原本要阻塞在 input(), confidence=0.8
- 全 trace 仅 ≤ 1 条 reply 且总 events <= 3 + case 跑超时 (runner 记 duration_sec
  在 case_output 不可见这里——退化用 events 极端少作启发)
"""
from __future__ import annotations

from ...oracle import Violation
from ..base import DetectorCtx


_BLOCKING_EXC = {"TimeoutError", "BlockingIOError", "EOFError",
                 "ConcurrentTimeoutError"}


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []

    # 1) trace 直接抓到阻塞型异常
    for e in ctx.events:
        if getattr(e, "kind", None) == "exception":
            t = (e.data or {}).get("type", "")
            if t in _BLOCKING_EXC:
                out.append(Violation(
                    rule="C-DL/blocking_exception",
                    severity="H", category="app",
                    confidence=1.0,
                    evidence={"exc_type": t, "msg": (e.data or {}).get("msg", "")[:200]},
                ))

    # 2) shim 替了 input() 阻塞 (说明 SUT 原本会卡在交互式 input)
    for e in ctx.events:
        if getattr(e, "kind", None) == "shim_bypassed":
            t = (e.data or {}).get("type", "")
            if t in {"input_to_default", "get_human_input_to_default"}:
                out.append(Violation(
                    rule="C-DL/blocking_input_bypassed",
                    severity="H", category="framework",
                    confidence=0.85,
                    evidence={
                        "shim_type": t,
                        "where": (e.data or {}).get("where", "?"),
                        "note": "shim 兜了同步 input/human_input 阻塞, SUT 原会死等用户",
                    },
                ))

    return out
