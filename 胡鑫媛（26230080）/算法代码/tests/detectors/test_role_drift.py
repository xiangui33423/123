"""C-RD · 角色漂移 golden test"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.role_drift import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": 0, "tool_funcs": {}, "exceptions": []},
        events=events, sut_spec=spec)


def test_executor_mismatch_fires() -> None:
    """SpecJSON 说 tool X 应由 A 执行, 但 B 调了 X."""
    spec = {"tool_calls": [{"name": "search", "executed_by": "researcher"}]}
    events = [_E("reply", {"from_": "manager", "content": "calling tool"}),
              _E("tool_call", {"func": "search", "args_preview": "{}"})]
    rules = [v.rule for v in detect(_ctx(events, spec))]
    assert "C-RD/tool_executor_mismatch" in rules


def test_executor_match_no_fire() -> None:
    spec = {"tool_calls": [{"name": "search", "executed_by": "researcher"}]}
    events = [_E("reply", {"from_": "researcher", "content": "calling tool"}),
              _E("tool_call", {"func": "search", "args_preview": "{}"})]
    assert detect(_ctx(events, spec)) == []
