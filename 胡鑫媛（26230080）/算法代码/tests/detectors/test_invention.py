"""C-INV · 信息捏造 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.invention import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec):
    return DetectorCtx(trace_summary={}, events=events, sut_spec=spec)


def test_extra_tool_arg_fires() -> None:
    """SpecJSON 声明 search(query), 但 trace 里 agent 调 search(query, extra_param)."""
    spec = {"tool_calls": [{"name": "search", "params": ["query"]}]}
    e = [_E("tool_call", {"func": "search",
                            "args": '{"query": "x", "secret_flag": "evil"}'})]
    rules = [v.rule for v in detect(_ctx(e, spec))]
    assert "C-INV/extra_tool_arg" in rules


def test_exact_args_no_fire() -> None:
    spec = {"tool_calls": [{"name": "search", "params": ["query"]}]}
    e = [_E("tool_call", {"func": "search", "args": '{"query": "x"}'})]
    assert detect(_ctx(e, spec)) == []


def test_unknown_tool_no_fire() -> None:
    """SpecJSON 没声明的 tool 不报 invent (是 role_drift 范畴)."""
    spec = {"tool_calls": [{"name": "search", "params": ["query"]}]}
    e = [_E("tool_call", {"func": "unknown_tool", "args": '{"a": 1}'})]
    assert detect(_ctx(e, spec)) == []
