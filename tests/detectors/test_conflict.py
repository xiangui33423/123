"""sample golden test —— C-CONF 决策冲突检测器。其他检测器照此模板。

约定 (pypto 风格): 一文件一检测器, 给最小合成 ctx, 断言:
  - 正例: 触发条件下 violation 必含该 rule
  - 负例: 干净 trace 下 violation 列表为空 (防假阳)
"""
from auto_tester.detectors import DetectorCtx
from auto_tester.detectors.coordination.conflict import detect


class _E:
    def __init__(self, kind, data): self.kind, self.data, self.ts = kind, data, 0


def _ctx(events, spec=None):
    return DetectorCtx(
        trace_summary={"speaker_transitions": [], "replies_per_agent": {},
                       "n_tool_calls": 0, "tool_funcs": {}, "exceptions": []},
        events=events,
        sut_spec=spec or {},
    )


def test_opposing_decision_fires() -> None:
    events = [
        _E("reply", {"from_": "reviewer", "content": "approve this draft"}),
        _E("reply", {"from_": "manager",  "content": "I reject the draft."}),
    ]
    vs = detect(_ctx(events))
    assert any(v.rule == "C-CONF/opposing_decision" for v in vs), \
        f"expected C-CONF/opposing_decision in {[v.rule for v in vs]}"


def test_same_side_no_fire() -> None:
    events = [
        _E("reply", {"from_": "a", "content": "I approve."}),
        _E("reply", {"from_": "b", "content": "I also approve."}),
    ]
    assert detect(_ctx(events)) == []


def test_same_agent_no_fire() -> None:
    """同 agent 自我矛盾不算冲突 (是其他故障类范畴)."""
    events = [
        _E("reply", {"from_": "x", "content": "approve"}),
        _E("reply", {"from_": "x", "content": "reject"}),
    ]
    assert detect(_ctx(events)) == []
