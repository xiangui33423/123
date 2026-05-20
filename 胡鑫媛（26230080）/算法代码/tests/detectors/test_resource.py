"""C-RES · 资源故障 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.resource import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events):
    return DetectorCtx(trace_summary={}, events=events, sut_spec={})


def test_exhaustion_exception_fires() -> None:
    e = [_E("exception", {"type": "RateLimitError", "msg": "429 rate limit exceeded"})]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-RES/exhaustion_exception" in rules


def test_tool_resource_error_fires() -> None:
    e = [_E("tool_result", {"func": "search", "ok": False, "err": "quota exceeded"})]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-RES/tool_resource_error" in rules


def test_agent_reported_busy_fires() -> None:
    e = [_E("reply", {"from_": "x", "content": "服务繁忙, 请稍后"})]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-RES/agent_reported_resource_issue" in rules


def test_clean_no_fire() -> None:
    e = [_E("reply", {"from_": "x", "content": "all good"})]
    assert detect(_ctx(e)) == []
