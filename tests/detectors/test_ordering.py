"""C-ORD · 时序错 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.ordering import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": 0, "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec=spec)


def test_inverted_order_fires() -> None:
    """SpecJSON 说 A→B initiate_chat, trace 里 B 先于 A 发言."""
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    events = [_E("reply", {"from_": "B", "content": "x"}),
              _E("reply", {"from_": "A", "content": "y"})]
    rules = [v.rule for v in detect(_ctx(events, spec))]
    assert "C-ORD/inverted_order" in rules, rules


def test_upstream_missing_fires() -> None:
    """A→B 但 trace 里只有 B 发言, A 从未发言."""
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    events = [_E("reply", {"from_": "B", "content": "x"})]
    rules = [v.rule for v in detect(_ctx(events, spec))]
    assert "C-ORD/upstream_missing" in rules


def test_correct_order_no_fire() -> None:
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    events = [_E("reply", {"from_": "A", "content": "x"}),
              _E("reply", {"from_": "B", "content": "y"})]
    assert detect(_ctx(events, spec)) == []
