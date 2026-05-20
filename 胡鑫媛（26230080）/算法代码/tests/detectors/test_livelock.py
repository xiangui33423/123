"""C-LL · 活锁 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.livelock import detect


def _ctx(transitions, n_tools, replies_per_agent=None):
    return DetectorCtx(
        trace_summary={
            "speaker_transitions": transitions,
            "replies_per_agent": replies_per_agent or {},
            "n_tool_calls": n_tools, "tool_funcs": {}, "exceptions": [],
        },
        events=[], sut_spec={})


def test_transitions_no_tools_fires() -> None:
    """转移 10 次但 tool 调 0 次 → 活锁信号."""
    trans = [{"from": "a", "to": "b", "count": 10}]
    rules = [v.rule for v in detect(_ctx(trans, n_tools=0))]
    assert "C-LL/transitions_no_tools" in rules


def test_two_agent_pingpong_fires() -> None:
    """对话集中在 2 agent 来回 (90%+) 且无 tool."""
    trans = [{"from": "a", "to": "b", "count": 5},
             {"from": "b", "to": "a", "count": 5}]
    rpa = {"a": 5, "b": 5}
    rules = [v.rule for v in detect(_ctx(trans, n_tools=0, replies_per_agent=rpa))]
    assert "C-LL/two_agent_pingpong" in rules


def test_low_transitions_no_fire() -> None:
    trans = [{"from": "a", "to": "b", "count": 2}]
    assert detect(_ctx(trans, n_tools=0)) == []


def test_has_tools_no_fire() -> None:
    """转移多但有 tool 调用 = 有产出 = 不算活锁."""
    trans = [{"from": "a", "to": "b", "count": 10}]
    assert detect(_ctx(trans, n_tools=3)) == []
