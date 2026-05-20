"""C-INV · 信息捏造 —— agent 在 tool_call 里编 SpecJSON 没声明的参数。

AgentRx 论文里 "Invention of New Information" 类的结构子集: agent 凭空
造 tool 不接受的字段 / 编额外 arg。

判定 (deterministic, confidence=1.0):
- 取 SpecJSON tool_calls[].name → params 列表
- 遍历 trace tool_call, 看 args 里有 SpecJSON 没声明的字段名 → invent
"""
from __future__ import annotations

import json

from ...oracle import Violation
from ..base import DetectorCtx


def _spec_tool_params(spec: dict) -> dict[str, set[str]]:
    """SpecJSON → {tool_name: {param names declared in spec}}."""
    out: dict[str, set[str]] = {}
    for t in spec.get("tool_calls") or []:
        if not isinstance(t, dict):
            continue
        name = t.get("name")
        params = t.get("params") or []
        if isinstance(name, str) and isinstance(params, list):
            out[name] = {str(p) for p in params if isinstance(p, str)}
    return out


def detect(ctx: DetectorCtx) -> list[Violation]:
    out: list[Violation] = []
    declared = _spec_tool_params(ctx.sut_spec)
    if not declared:
        return out

    for e in ctx.events:
        if getattr(e, "kind", None) != "tool_call":
            continue
        func = (e.data or {}).get("func")
        if not isinstance(func, str) or func not in declared:
            continue
        spec_params = declared[func]
        if not spec_params:
            continue    # spec 没明确声明 params, 不能判 invent
        # 解析 args
        args = (e.data or {}).get("args")
        actual_keys: set = set()
        try:
            if isinstance(args, str):
                obj = json.loads(args)
                if isinstance(obj, dict):
                    actual_keys = set(obj.keys())
            elif isinstance(args, dict):
                actual_keys = set(args.keys())
        except (json.JSONDecodeError, TypeError):
            continue    # args 无法解析交给 tool_args_parseable 报
        extra = actual_keys - spec_params
        if extra:
            out.append(Violation(
                rule="C-INV/extra_tool_arg",
                severity="M", category="app-llm-fallback",
                confidence=1.0,
                evidence={
                    "tool": func,
                    "spec_params": sorted(spec_params),
                    "actual_keys": sorted(actual_keys),
                    "invented": sorted(extra),
                    "note": "tool_call 里有 SpecJSON 没声明的参数 (AgentRx #2 Invention of New Information 结构子集)",
                },
            ))
    return out
