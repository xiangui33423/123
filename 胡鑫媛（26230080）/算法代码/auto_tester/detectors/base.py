"""检测器协议与上下文 —— 一文件一故障 (one-file-per-fault-class)，全部检测器走相同接口。

每个检测器是一个纯函数 `detect(ctx: DetectorCtx) -> list[Violation]`。
- `ctx` 一处封装好所有可读输入: trace summary / events / SpecJSON / case_config / 静态诊断
- 复用 `auto_tester.oracle.Violation` dataclass (5 类标签+confidence+evidence), 不新建类型
- `rule` 字段用我们自编故障号 `C-DUP/C-CONF/...` (不出现 paper 名)
- 不确定的检测降 confidence (deterministic=1.0 / heuristic=0.6~0.8) 走 LLM-judge 复核策略
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from ..oracle import Violation


@dataclass
class DetectorCtx:
    """单 case 的检测上下文。pipeline.run_pipeline 每个 case 末构造一次。

    所有字段都是 trace 已采到 / spec 已产 / case 已知的, 检测器不调外部 LLM
    (LLM-judge 由 oracle_c 单独走, 不混在结构化检测器里)。
    """
    trace_summary: dict       # TraceCollector.summary() 输出
    events: list              # list[Event] —— 必要时按 ts 排序遍历
    sut_spec: dict            # SpecJSON: framework / agent_relationships /
                              #           agent_tasks / tool_calls / termination_patterns
    case_config: dict | None = None    # CaseConfig dict (用于看 mock_replies / pre_setup)
    case_output: Any = None            # entry 返回值 (output_schema 检 dict 类)
    static_diagnostics: list = field(default_factory=list)  # MAS-IR 静态结果, 跨检测器复用


Detector = Callable[[DetectorCtx], list]   # 返回 list[Violation]


def _agents_from_spec(spec: dict) -> set[str]:
    """SpecJSON → 期望出现的 agent 名集合 (用于 role_drift / ordering 等)。"""
    out: set[str] = set()
    for a in spec.get("agent_tasks") or []:
        n = (a or {}).get("agent")
        if isinstance(n, str) and n:
            out.add(n)
    for r in spec.get("agent_relationships") or []:
        for k in ("from", "to"):
            v = (r or {}).get(k)
            if isinstance(v, str) and v:
                out.add(v)
    return out


def _ordered_replies(events: list) -> list:
    """按时序取 reply 事件 (events 已按 ts 收, 这里返回 reply 子列, 带 from_ / content)."""
    return [e for e in events if getattr(e, "kind", None) == "reply"]


# ag2 / AutoGen 框架内部 agent (不是 SUT 业务 agent), 检测器应跳过
# 这些 agent 由框架本身创建 (GroupChat selector / stop checker / manager 包装),
# 它们的"空 reply / 重复 reply / 短时间戳"都是框架行为, 不是 SUT 缺陷。
FRAMEWORK_INTERNAL_AGENTS: set[str] = {
    "speaker_selection_agent",       # GroupChat 选下一个 agent 的内部 agent
    "checking_agent",                # ag2 检 stop 信号的内部 agent
    # group_chat_manager 是 SUT 创建的 GroupChatManager 实例的默认 name,
    # 但 SUT 也可能给业务 agent 起这个 name, 不能盲滤; 暂留判断给具体检测器
}


def _is_framework_agent(name: str | None) -> bool:
    return isinstance(name, str) and name in FRAMEWORK_INTERNAL_AGENTS


def _tool_executor_map(spec: dict) -> dict[str, str]:
    """SpecJSON tool_calls → {tool_name: executed_by agent}, 用于 role_drift。"""
    out: dict[str, str] = {}
    for t in spec.get("tool_calls") or []:
        name = (t or {}).get("name")
        execr = (t or {}).get("executed_by")
        if isinstance(name, str) and isinstance(execr, str) and "No agent" not in execr:
            out[name] = execr.strip()
    return out
