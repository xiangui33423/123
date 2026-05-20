"""C-CTX · 上下文丢失 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.context_loss import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": 0, "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec=spec)


def test_no_token_carryover_fires() -> None:
    """A 说完, B 的 reply 跟 A 完全没共同 token."""
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    events = [_E("reply", {"from_": "A", "content": "purchase requisition number ABCDEF"}),
              _E("reply", {"from_": "B", "content": "hello world greeting only"})]
    rules = [v.rule for v in detect(_ctx(events, spec))]
    assert "C-CTX/no_token_carryover" in rules


def test_token_carryover_no_fire() -> None:
    spec = {"agent_relationships": [{"from": "A", "to": "B",
                                      "dep_type": "initiate_chat"}]}
    events = [_E("reply", {"from_": "A", "content": "summarize document foobar"}),
              _E("reply", {"from_": "B", "content": "document foobar summary follows"})]
    assert detect(_ctx(events, spec)) == []
