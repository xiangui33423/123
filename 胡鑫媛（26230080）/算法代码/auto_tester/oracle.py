"""Oracle-A · 流程不变量（process invariants）。

跟 LLM 输出无关、必须为真的硬约束——抓应用层 + 框架层 bug 的主力。
每条规则 → list[Violation]，diagnose 阶段汇总。

v0.2a 起步 3 条（足以覆盖 bugs_suspected.md 里的 I-02 / I-03 / F-04 一类）:
  1. max_round_respected     —— 转移数 < 阈值，防死循环
  2. tool_args_parseable     —— LLM 编出非法 JSON 立刻被抓
  3. no_silent_error         —— tool 异常→必有 tool_result.ok=False，没静默吞

v0.2b 候选: agent 激活率 / function_map 一致性 / exception 必传播
v0.3 上 Oracle-B（变形）/ Oracle-C（LLM-as-judge）
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .trace import TraceCollector


@dataclass
class Violation:
    """每条违规带 5 类标签 + 置信度 + 证据 —— 让人工 review 时能快速分真故障/幻觉。"""
    rule: str
    severity: str              # "H" | "M" | "L"
    category: str              # app | framework | app-llm-fallback | pure-llm | unknown
    evidence: dict = field(default_factory=dict)
    confidence: float = 1.0    # invariant 默认 1.0；变形 / judge 会降


@dataclass
class InvariantRule:
    name: str
    severity: str
    category: str
    check: Callable            # (TraceCollector) -> list[Violation]


def rule_max_round_respected(threshold: int = 50) -> InvariantRule:
    def _c(tc: TraceCollector) -> list:
        summary = tc.summary()
        # speaker_transitions 是 list[{"from","to","count"}]
        n = sum(t.get("count", 1) for t in summary.get("speaker_transitions", []))
        if n > threshold:
            return [Violation(
                rule="max_round_respected", severity="H", category="framework",
                evidence={"n_transitions": n, "threshold": threshold},
            )]
        return []
    return InvariantRule("max_round_respected", "H", "framework", _c)


def rule_tool_args_parseable() -> InvariantRule:
    def _c(tc: TraceCollector) -> list:
        bad = [e for e in tc.events
               if e.kind == "tool_call" and not e.data.get("args_parseable", True)]
        return [Violation(
            rule="tool_args_parseable", severity="M", category="app-llm-fallback",
            evidence={"func": e.data.get("func"), "raw_args": str(e.data.get("args"))[:200]},
        ) for e in bad]
    return InvariantRule("tool_args_parseable", "M", "app-llm-fallback", _c)


def rule_no_silent_error() -> InvariantRule:
    def _c(tc: TraceCollector) -> list:
        return [Violation(
            rule="no_silent_error", severity="M", category="app",
            evidence={"func": e.data.get("func"), "err": e.data.get("err")},
        ) for e in tc.events
            if e.kind == "tool_result" and not e.data.get("ok", True)]
    return InvariantRule("no_silent_error", "M", "app", _c)


def rule_agent_emitted_empty_reply() -> InvariantRule:
    """sut_shim 的 generate_reply.empty_to_none patch 会把空 reply 改成 None
    防止 ag2 0.12 send 失败 —— 但这会**屏蔽 SUT 真实的输出层 bug**（agent 输出空
    reply 意味着 LLM 调用 / agent 逻辑出问题）。
    pipeline 把屏蔽事件注入 trace（kind=shim_bypassed），oracle 在这里只对
    has_llm=True 的 agent 报警（user_proxy 类走 reply chain 末尾返 "" 是正常
    终止机制，不算 bug）。

    **跳过 ag2 框架内部 agent** (speaker_selection_agent / checking_agent 等),
    它们的空 reply 是框架行为, 不是 SUT 缺陷。"""
    _FRAMEWORK_INTERNAL = {"speaker_selection_agent", "checking_agent"}

    def _c(tc: TraceCollector) -> list:
        return [Violation(
            rule="agent_emitted_empty_reply", severity="M", category="app",
            evidence={"agent": e.data.get("agent"),
                      "note": "shim 把空 reply 改 None；SUT 该 agent 真实输出为空"},
            confidence=0.95,
        ) for e in tc.events
            if e.kind == "shim_bypassed"
               and e.data.get("type") == "empty_to_none"
               and e.data.get("has_llm")
               and e.data.get("agent") not in _FRAMEWORK_INTERNAL]
    return InvariantRule("agent_emitted_empty_reply", "M", "app", _c)


def default_invariants() -> list:
    return [
        rule_max_round_respected(),
        rule_tool_args_parseable(),
        rule_no_silent_error(),
        rule_agent_emitted_empty_reply(),
    ]


def check_all(tc: TraceCollector, rules: list | None = None) -> list:
    rules = rules or default_invariants()
    out: list = []
    for r in rules:
        out.extend(r.check(tc))
    return out
