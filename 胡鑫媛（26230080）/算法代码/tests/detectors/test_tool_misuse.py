"""C-TMU · 工具输出误读 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.tool_misuse import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events):
    return DetectorCtx(trace_summary={}, events=events, sut_spec={})


def test_tool_error_ignored_fires() -> None:
    """tool 报错, 下游 agent reply 不 acknowledge error → 触发."""
    e = [
        _E("tool_call", {"func": "search"}),
        _E("tool_result", {"func": "search", "ok": False, "err": "API key invalid"}),
        _E("reply", {"from_": "agent2", "content": "Got the search results, proceeding with analysis."}),
    ]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-TMU/tool_error_ignored" in rules


def test_tool_error_acked_no_fire() -> None:
    """agent 已 acknowledge tool 失败, OK."""
    e = [
        _E("tool_call", {"func": "search"}),
        _E("tool_result", {"func": "search", "ok": False, "err": "API key invalid"}),
        _E("reply", {"from_": "agent2", "content": "The search tool failed with an error, I'll retry."}),
    ]
    assert detect(_ctx(e)) == []


def test_tool_success_no_fire() -> None:
    e = [
        _E("tool_call", {"func": "search"}),
        _E("tool_result", {"func": "search", "ok": True}),
        _E("reply", {"from_": "agent2", "content": "Proceeding."}),
    ]
    assert detect(_ctx(e)) == []
