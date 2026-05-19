"""C-DUP · 决策重复 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.duplication import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, transitions=None):
    return DetectorCtx(
        trace_summary={"speaker_transitions": transitions or [],
                       "replies_per_agent": {}, "n_tool_calls": 0,
                       "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec={})


def test_repeated_reply_fires() -> None:
    """同 agent 连续 3 条相同 reply → 触发 C-DUP/repeated_reply."""
    events = [_E("reply", {"from_": "x", "content": "ok done"})] * 3
    rules = [v.rule for v in detect(_ctx(events))]
    assert "C-DUP/repeated_reply" in rules, rules


def test_no_repeat_no_fire() -> None:
    events = [_E("reply", {"from_": "x", "content": f"reply {i}"}) for i in range(3)]
    assert detect(_ctx(events)) == []


def test_transition_repeat_fires() -> None:
    """同一 (from, to) 转移 5 次 → 触发 transition_repeat."""
    trans = [{"from": "a", "to": "b", "count": 5}]
    rules = [v.rule for v in detect(_ctx([], trans))]
    assert "C-DUP/transition_repeat" in rules
