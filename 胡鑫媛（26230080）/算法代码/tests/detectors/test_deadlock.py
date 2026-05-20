"""C-DL · 死锁 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.deadlock import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": 0, "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec={})


def test_blocking_exception_fires() -> None:
    events = [_E("exception", {"type": "TimeoutError", "msg": "stuck"})]
    rules = [v.rule for v in detect(_ctx(events))]
    assert "C-DL/blocking_exception" in rules


def test_blocking_input_bypassed_fires() -> None:
    events = [_E("shim_bypassed", {"type": "input_to_default", "where": "main"})]
    rules = [v.rule for v in detect(_ctx(events))]
    assert "C-DL/blocking_input_bypassed" in rules


def test_clean_trace_no_fire() -> None:
    events = [_E("reply", {"from_": "x", "content": "hi"})]
    assert detect(_ctx(events)) == []
