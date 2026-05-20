"""C-CONC · 并发竞态 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.concurrency import detect


class _E:
    def __init__(self, kind, data, ts=0.0):
        self.kind, self.data, self.ts = kind, data, ts


def _ctx(events):
    return DetectorCtx(trace_summary={}, events=events, sut_spec={})


def test_tool_race_fires() -> None:
    e = [
        _E("reply", {"from_": "a", "content": "calling"}, ts=1.0),
        _E("tool_call", {"func": "shared_db", "args_preview": ""}, ts=1.001),
        _E("reply", {"from_": "b", "content": "calling too"}, ts=1.002),
        _E("tool_call", {"func": "shared_db", "args_preview": ""}, ts=1.05),
    ]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-CONC/tool_race" in rules


def test_concurrent_reply_fires() -> None:
    e = [
        _E("reply", {"from_": "a", "content": "x"}, ts=1.0),
        _E("reply", {"from_": "b", "content": "y"}, ts=1.005),
    ]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-CONC/concurrent_reply" in rules


def test_concurrency_exception_fires() -> None:
    e = [_E("exception", {"type": "RuntimeError", "msg": "Lock timeout while acquiring db lock"})]
    rules = [v.rule for v in detect(_ctx(e))]
    assert "C-CONC/concurrency_exception" in rules


def test_normal_no_fire() -> None:
    e = [
        _E("reply", {"from_": "a", "content": "x"}, ts=1.0),
        _E("reply", {"from_": "b", "content": "y"}, ts=2.0),    # 1s 间隔, 正常
    ]
    assert detect(_ctx(e)) == []
