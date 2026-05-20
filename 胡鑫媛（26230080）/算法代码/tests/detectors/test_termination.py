"""C-TERM · 终止类 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.termination import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec, n_tool_calls=0):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": n_tool_calls,
                       "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec=spec)


def test_premature_no_tool_output_fires() -> None:
    """SpecJSON 说应调 tool, 但 trace 0 调用."""
    spec = {"tool_calls": [{"name": "save_result", "executed_by": "x"}]}
    rules = [v.rule for v in detect(_ctx([], spec, n_tool_calls=0))]
    assert "C-TERM/premature_no_tool_output" in rules


def test_unaware_of_termination_fires() -> None:
    """长 reply 但末尾无 TERMINATE/DONE 等结束信号."""
    spec = {"tool_calls": []}
    events = [_E("reply", {"from_": "x", "content": "let me continue working"})
              for _ in range(7)]
    rules = [v.rule for v in detect(_ctx(events, spec))]
    assert "C-TERM/unaware_of_termination" in rules


def test_terminated_no_fire() -> None:
    """末尾 reply 含 TERMINATE 不报警."""
    spec = {"tool_calls": []}
    events = [_E("reply", {"from_": "x", "content": "working..."})] * 5
    events += [_E("reply", {"from_": "y", "content": "TERMINATE - all done"})]
    assert detect(_ctx(events, spec)) == []
