"""自定义覆盖率指标。

命题原话:
    "多智能体系统的语义不仅仅由软件控制流决定，因此单纯的代码覆盖率无法
    充分反应测试充分程度，需要自行设计若干测试覆盖率指标"

本模块定义 6 个维度，吃 instrument.Tracer 的 events，跨多次 run 聚合：

  1. code        : 行覆盖（coverage.py 库）
  2. agent       : 注册过的 agent 至少发言一次的比例
  3. transition  : speaker 转移对 (from, to) 的覆盖度
  4. tool        : 注册过的 function tool 被调用的比例
  5. tool_param  : 每个 tool 的不同参数模式（值的哈希桶）覆盖度
  6. exception   : 异常种类的覆盖度

每个维度都给一个 0~1 的数和一份未覆盖明细，最终用加权平均或单独展示。
"""
from __future__ import annotations

import hashlib
import inspect
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable


def _bucket(value: Any) -> str:
    """把任意参数压成 6 位摘要做桶。同一桶 ≈ 相似输入。"""
    s = repr(value) if not isinstance(value, str) else value
    return hashlib.md5(s.encode("utf-8", "replace")).hexdigest()[:6]


@dataclass
class TargetSpec:
    """用静态分析或人工填的"被测系统应该覆盖什么"。"""
    agents: set[str] = field(default_factory=set)
    tools: set[str] = field(default_factory=set)
    expected_transitions: set[tuple[str, str]] = field(default_factory=set)

    @classmethod
    def from_module(cls, mod) -> "TargetSpec":
        """从被测系统模块里扫 agent/tool 注册，能扫到啥算啥。"""
        agents, tools = set(), set()
        for name, obj in inspect.getmembers(mod):
            if hasattr(obj, "name") and hasattr(obj, "generate_reply"):
                agents.add(obj.name)
            if hasattr(obj, "function_map"):
                tools.update(obj.function_map.keys())
        return cls(agents=agents, tools=tools)


@dataclass
class CoverageAccumulator:
    """跨多次 run 聚合 trace。所有 add_* 都是幂等的并集操作。"""
    spec: TargetSpec
    seen_agents: set[str] = field(default_factory=set)
    seen_transitions: set[tuple[str, str]] = field(default_factory=set)
    seen_tools: set[str] = field(default_factory=set)
    seen_tool_params: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    seen_exceptions: set[str] = field(default_factory=set)
    code_lines_hit: set[tuple[str, int]] = field(default_factory=set)

    def feed(self, summary: dict) -> None:
        """summary 是 Tracer.summary() 的输出。"""
        self.seen_agents.update(summary.get("replies_per_agent", {}).keys())
        for k in summary.get("speaker_transitions", {}):
            if isinstance(k, tuple):
                self.seen_transitions.add(k)
        self.seen_tools.update(summary.get("tool_funcs", {}).keys())
        for ex in summary.get("exceptions", []):
            self.seen_exceptions.add(ex.get("type", "Unknown"))

    def feed_events(self, events: Iterable) -> None:
        """需要按 tool 参数分桶时直接吃 events。"""
        for e in events:
            if e.kind == "tool_call":
                fn = e.data.get("func", "?")
                self.seen_tool_params[fn].add(_bucket(e.data.get("args_preview", "")))

    def feed_code(self, files_lines: dict[str, set[int]]) -> None:
        for f, lines in files_lines.items():
            for ln in lines:
                self.code_lines_hit.add((f, ln))

    def report(self, code_total: int = 0) -> dict:
        def ratio(have: set, total: set) -> float:
            return len(have & total) / len(total) if total else 1.0
        return {
            "agent": {
                "covered": sorted(self.seen_agents & self.spec.agents),
                "missed":  sorted(self.spec.agents - self.seen_agents),
                "ratio":   ratio(self.seen_agents, self.spec.agents),
            },
            "transition": {
                "covered": sorted(self.seen_transitions),
                "missed":  sorted(self.spec.expected_transitions - self.seen_transitions),
                "ratio":   ratio(self.seen_transitions, self.spec.expected_transitions),
            },
            "tool": {
                "covered": sorted(self.seen_tools & self.spec.tools),
                "missed":  sorted(self.spec.tools - self.seen_tools),
                "ratio":   ratio(self.seen_tools, self.spec.tools),
            },
            "tool_param_buckets": {fn: len(b) for fn, b in self.seen_tool_params.items()},
            "exception_kinds": sorted(self.seen_exceptions),
            "code": {
                "lines_hit": len(self.code_lines_hit),
                "lines_total": code_total,
                "ratio": (len(self.code_lines_hit) / code_total) if code_total else None,
            },
        }


def aggregate_score(report: dict, weights: dict[str, float] | None = None) -> float:
    weights = weights or {"code": 0.2, "agent": 0.2, "transition": 0.2,
                          "tool": 0.2, "tool_param": 0.1, "exception": 0.1}
    parts = {
        "code":       report["code"]["ratio"] or 0.0,
        "agent":      report["agent"]["ratio"],
        "transition": report["transition"]["ratio"],
        "tool":       report["tool"]["ratio"],
        # 参数桶用 1 - 1/(1+桶数均值) 作为饱和度
        "tool_param": (lambda v: 1 - 1 / (1 + (sum(v.values()) / max(len(v), 1))))(report["tool_param_buckets"] or {0: 0}),
        "exception":  min(1.0, len(report["exception_kinds"]) / 3),
    }
    return sum(weights.get(k, 0) * v for k, v in parts.items())
