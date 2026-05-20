"""自定义覆盖率指标。

命题原话:
    "多智能体系统的语义不仅仅由软件控制流决定，因此单纯的代码覆盖率无法
    充分反应测试充分程度，需要自行设计若干测试覆盖率指标"

本模块定义 7 个维度，吃 instrument.Tracer 的 events，跨多次 run 聚合：

  1. code           : 行覆盖（coverage.py 库）
  2. agent          : 注册过的 agent 至少发言一次的比例
  3. transition     : speaker 转移对 (from, to) 的覆盖度
  4. tool           : 注册过的 function tool 被调用的比例
  5. tool_param     : 每个 tool 的不同参数模式（值的哈希桶）覆盖度
  6. exception      : 异常种类的覆盖度
  7. output_schema  : 输出结构/值约束的违规种类覆盖度
                     —— 专门抓"静默错误"：异常被吞、metrics 全 0、字段值是
                     "服务繁忙"/None 字符串污染等。code/exception 维度看不到这类，
                     因为没有异常抛出，但语义已经错。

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


def _get_at_path(obj: Any, path: str) -> Any:
    """点分式路径访问：'financial_metrics.roe' → obj['financial_metrics']['roe']。
    dict / dataclass / 对象属性都支持。"""
    if not path:
        return obj
    cur = obj
    for part in path.split("."):
        if cur is None:
            return None
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif hasattr(cur, part):
            cur = getattr(cur, part)
        else:
            return None
    return cur


@dataclass
class OutputSchemaRule:
    """单条输出 schema 规则。check(output) 返回 None=通过，str=违规描述。

    用工厂方法构造常见规则；自定义用 `custom`。
        OutputSchemaRule.required("symbol")
        OutputSchemaRule.non_empty("data_analysis")
        OutputSchemaRule.in_range("financial_metrics.roe", -200, 200)
        OutputSchemaRule.forbidden_substr("investment_advice", ["服务繁忙", "None"])
    """
    name: str
    kind: str
    check: Any = field(repr=False)
    description: str = ""

    @classmethod
    def required(cls, path: str) -> "OutputSchemaRule":
        return cls(
            name=f"required:{path}", kind="required_field",
            description=f"output 必须包含字段 {path}",
            check=lambda o, _p=path: None if _get_at_path(o, _p) is not None else f"missing {_p}",
        )

    @classmethod
    def non_empty(cls, path: str) -> "OutputSchemaRule":
        def _c(o, _p=path):
            v = _get_at_path(o, _p)
            if v is None or v == "":
                return f"{_p} is empty/null"
            if isinstance(v, (list, dict, tuple, set)) and len(v) == 0:
                return f"{_p} is empty collection"
            return None
        return cls(name=f"non_empty:{path}", kind="non_empty",
                   description=f"{path} 非空", check=_c)

    @classmethod
    def not_all_zero(cls, path: str) -> "OutputSchemaRule":
        """专门抓 F-04 类静默错误：metrics dict 字段全为 0（异常被 except 吞掉）。"""
        def _c(o, _p=path):
            v = _get_at_path(o, _p)
            if isinstance(v, dict) and v and all(x == 0 for x in v.values()):
                return f"{_p} 所有数值字段为 0（疑似静默故障）"
            return None
        return cls(name=f"not_all_zero:{path}", kind="not_all_zero",
                   description=f"{path} 非全零", check=_c)

    @classmethod
    def in_range(cls, path: str, lo: float, hi: float) -> "OutputSchemaRule":
        def _c(o, _p=path, _l=lo, _h=hi):
            v = _get_at_path(o, _p)
            if v is None:
                return None  # required 规则负责缺失
            try:
                vf = float(v)
            except (TypeError, ValueError):
                return f"{_p}={v!r} 非数值"
            if not (_l <= vf <= _h):
                return f"{_p}={vf} 超出 [{_l}, {_h}]"
            return None
        return cls(name=f"range:{path}[{lo},{hi}]", kind="range",
                   description=f"{path} ∈ [{lo}, {hi}]", check=_c)

    @classmethod
    def forbidden_substr(cls, path: str, tokens: list) -> "OutputSchemaRule":
        def _c(o, _p=path, _t=tokens):
            v = _get_at_path(o, _p)
            if not isinstance(v, str):
                return None
            for tok in _t:
                if tok in v:
                    return f"{_p} contains forbidden {tok!r}"
            return None
        return cls(name=f"forbidden:{path}", kind="forbidden_substring",
                   description=f"{path} 不应含 {tokens}", check=_c)

    @classmethod
    def custom(cls, name: str, check: Any, description: str = "") -> "OutputSchemaRule":
        return cls(name=name, kind="custom", check=check, description=description)


@dataclass
class TargetSpec:
    """用静态分析或人工填的"被测系统应该覆盖什么"。"""
    agents: set[str] = field(default_factory=set)
    tools: set[str] = field(default_factory=set)
    expected_transitions: set[tuple[str, str]] = field(default_factory=set)
    output_schema: list = field(default_factory=list)  # list[OutputSchemaRule]

    @classmethod
    def from_module(cls, mod) -> "TargetSpec":
        """从被测系统模块里扫 agent/tool 注册，能扫到啥算啥。"""
        agents, tools = set(), set()
        for _, obj in inspect.getmembers(mod):
            if hasattr(obj, "name") and hasattr(obj, "generate_reply"):
                agents.add(obj.name)
            if hasattr(obj, "function_map"):
                tools.update(obj.function_map.keys())
        return cls(agents=agents, tools=tools)


def enrich_target_spec(base: "TargetSpec", specjson: dict) -> "TargetSpec":
    """用 spec_agent 产的 SpecJSON 填 base 的 agents/tools/expected_transitions。

    实现"自动从代码 + 文档解析目标集"——不靠人工硬编码。output_schema 保留 base 的
    (那是人工设计的语义规则, LLM 抽不出)。

    SpecJSON 来源:
      - agents: agent_tasks[*].agent ∪ agent_relationships[*].{from,to}
      - tools:  tool_calls[*].name (非空)
      - expected_transitions: agent_relationships[*] 的 (from,to) 对

    返回新 TargetSpec, 不改 base。
    """
    agents = set(base.agents)
    tools = set(base.tools)
    transitions = set(base.expected_transitions)

    for a in specjson.get("agent_tasks", []) or []:
        n = (a or {}).get("agent")
        if n and isinstance(n, str) and n not in {"?", "unknown", "None"}:
            agents.add(n)

    for r in specjson.get("agent_relationships", []) or []:
        fr, to = (r or {}).get("from"), (r or {}).get("to")
        if fr and isinstance(fr, str):
            agents.add(fr)
        if to and isinstance(to, str):
            agents.add(to)
        if fr and to and isinstance(fr, str) and isinstance(to, str):
            transitions.add((fr, to))

    for t in specjson.get("tool_calls", []) or []:
        n = (t or {}).get("name")
        if n and isinstance(n, str):
            tools.add(n)

    return TargetSpec(
        agents=agents,
        tools=tools,
        expected_transitions=transitions,
        output_schema=list(base.output_schema),
    )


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
    seen_schema_violations: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    schema_rules_checked: set[str] = field(default_factory=set)
    n_schema_violations: int = 0
    # Stage 2 · 故障类覆盖 (case set 触发了几类 MAS 协作故障 / 类比 mutation kill ratio)
    seen_fault_classes: set[str] = field(default_factory=set)
    # 协作 fault-class 全集 (与 detectors.coordination.RULE_PREFIXES 对齐)
    _FAULT_CLASS_TOTAL: tuple = (
        "C-DUP", "C-CONF", "C-ORD", "C-HS", "C-DL",
        "C-LL", "C-RD", "C-CTX", "C-TERM",
        "C-RES", "C-CONC", "C-TMU", "C-INV",
    )

    def feed(self, summary: dict) -> None:
        """summary 是 TraceCollector.summary() 的输出。"""
        self.seen_agents.update(summary.get("replies_per_agent", {}).keys())
        # v0.2a 起 speaker_transitions 是 list[{"from","to","count"}]（JSON-safe）
        for t in summary.get("speaker_transitions", []):
            if isinstance(t, dict) and "from" in t and "to" in t:
                self.seen_transitions.add((t["from"], t["to"]))
            elif isinstance(t, tuple):  # 兼容旧 v0.1 输出
                self.seen_transitions.add(t)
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

    def feed_violations(self, violations: Iterable) -> None:
        """记录被 case 集触发的 MAS 协作故障类 (C-DUP/CONF/ORD/...).
        violations: Iterable[Violation] 或 Iterable[dict-with-rule]。
        每条 violation.rule 前缀 'C-XXX/' → 加入 seen_fault_classes."""
        for v in violations:
            rule = getattr(v, "rule", None) or (v.get("rule") if isinstance(v, dict) else None)
            if not isinstance(rule, str):
                continue
            for prefix in self._FAULT_CLASS_TOTAL:
                if rule.startswith(prefix):
                    self.seen_fault_classes.add(prefix)
                    break

    def feed_output(self, output: Any) -> None:
        """对所有 schema 规则检查一遍 output；每次 run 跑完调一次。
        output 可以是 dict / dataclass / 对象——路径访问由 _get_at_path 处理。"""
        for rule in self.spec.output_schema:
            self.schema_rules_checked.add(rule.name)
            try:
                verdict = rule.check(output)
            except Exception as e:
                verdict = f"rule check raised {type(e).__name__}: {e}"
            if verdict is not None:
                self.seen_schema_violations[rule.name].add(verdict)
                self.n_schema_violations += 1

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
            "output_schema": {
                "rules_total": len(self.spec.output_schema),
                "rules_checked": len(self.schema_rules_checked),
                "violated_rules": sorted(self.seen_schema_violations.keys()),
                "n_violations": self.n_schema_violations,
                # violation_kinds_ratio：测试集触发了多少种 schema 违规（覆盖率视角）
                "violation_kinds_ratio": (
                    len(self.seen_schema_violations) / len(self.spec.output_schema)
                    if self.spec.output_schema else 0.0
                ),
                "violations": {k: sorted(v) for k, v in self.seen_schema_violations.items()},
            },
            # Stage 2 · 协作故障类覆盖 (case set 强度, mutation kill ratio 思路)
            "fault_class": {
                "covered": sorted(self.seen_fault_classes),
                "missed":  sorted(set(self._FAULT_CLASS_TOTAL) - self.seen_fault_classes),
                "total":   len(self._FAULT_CLASS_TOTAL),
                "ratio":   len(self.seen_fault_classes) / len(self._FAULT_CLASS_TOTAL),
            },
            # Stage 2 · 协作状态对——观察到但未在 SpecJSON 期望集里的 transition
            # (信号: 要么 SpecJSON 漏边, 要么 SUT 运行出乎意料, 都是诊断线索)
            "unexpected_transitions": {
                "observed_not_in_spec": sorted(
                    self.seen_transitions - self.spec.expected_transitions
                ),
                "count": len(self.seen_transitions - self.spec.expected_transitions),
            },
        }


def aggregate_score(report: dict, weights: dict[str, float] | None = None) -> float:
    """Stage 2 后权重表 (8 项, 和 = 1.0):
       code 0.10 / agent 0.12 / transition 0.13 / tool 0.12 / tool_param 0.08
       / exception 0.08 / output_schema 0.15 / fault_class 0.22
    fault_class 权重最高——它直接衡量 case 集触发的 MAS 故障类多样性 (类比 mutation
    kill ratio), 是 case-set 强度的硬指标, 比"覆盖了多少行/agent"更对得上"测试充分度"。
    """
    weights = weights or {"code": 0.10, "agent": 0.12, "transition": 0.13,
                          "tool": 0.12, "tool_param": 0.08, "exception": 0.08,
                          "output_schema": 0.15, "fault_class": 0.22}
    parts = {
        "code":       report["code"]["ratio"] or 0.0,
        "agent":      report["agent"]["ratio"],
        "transition": report["transition"]["ratio"],
        "tool":       report["tool"]["ratio"],
        # 参数桶用 1 - 1/(1+桶数均值) 作为饱和度
        "tool_param": (lambda v: 1 - 1 / (1 + (sum(v.values()) / max(len(v), 1))))(report["tool_param_buckets"] or {0: 0}),
        "exception":  min(1.0, len(report["exception_kinds"]) / 3),
        "output_schema": report["output_schema"]["violation_kinds_ratio"],
        "fault_class": report.get("fault_class", {}).get("ratio", 0.0),
    }
    return sum(weights.get(k, 0) * v for k, v in parts.items())
