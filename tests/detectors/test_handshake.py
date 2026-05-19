"""C-HS · 握手错 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.handshake import detect


def _ctx(transitions, spec):
    return DetectorCtx(
        trace_summary={"speaker_transitions": transitions,
                       "replies_per_agent": {}, "n_tool_calls": 0,
                       "tool_funcs": {}, "exceptions": []},
        events=[], sut_spec=spec)


def test_missing_ack_fires() -> None:
    """A initiate_chat B, A→B 转移有但 B→A 应答没有."""
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    trans = [{"from": "A", "to": "B", "count": 1}]
    rules = [v.rule for v in detect(_ctx(trans, spec))]
    assert "C-HS/missing_ack" in rules


def test_acked_no_fire() -> None:
    """有 B→A 应答, 握手闭合, 不报警."""
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    trans = [{"from": "A", "to": "B", "count": 1},
             {"from": "B", "to": "A", "count": 1}]
    assert detect(_ctx(trans, spec)) == []
