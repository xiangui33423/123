"""auto_tester.oracle 4 个流程不变量规则单测。"""
from dataclasses import dataclass

from auto_tester.oracle import (
    Violation, rule_max_round_respected, rule_tool_args_parseable,
    rule_no_silent_error, rule_agent_emitted_empty_reply, check_all,
)


@dataclass
class _Evt:
    kind: str
    data: dict


class _Tc:
    def __init__(self, events, summary_): self.events = events; self._s = summary_
    def summary(self): return self._s


def test_max_round_threshold() -> None:
    tc = _Tc(events=[], summary_={"speaker_transitions": [
        {"from": "a", "to": "b", "count": 30},
        {"from": "b", "to": "a", "count": 25},
    ]})
    vs = rule_max_round_respected(threshold=50).check(tc)
    assert vs and vs[0].rule == "max_round_respected"

    tc2 = _Tc(events=[], summary_={"speaker_transitions": [
        {"from": "a", "to": "b", "count": 5}
    ]})
    assert rule_max_round_respected(threshold=50).check(tc2) == []


def test_tool_args_parseable_catches_bad_json() -> None:
    tc = _Tc(events=[
        _Evt("tool_call", {"func": "f", "args_parseable": False, "args": "{broken"}),
        _Evt("tool_call", {"func": "g", "args_parseable": True}),
    ], summary_={})
    vs = rule_tool_args_parseable().check(tc)
    assert len(vs) == 1 and vs[0].evidence["func"] == "f"


def test_no_silent_error() -> None:
    tc = _Tc(events=[
        _Evt("tool_result", {"func": "f", "ok": False, "err": "boom"}),
        _Evt("tool_result", {"func": "g", "ok": True}),
    ], summary_={})
    vs = rule_no_silent_error().check(tc)
    assert len(vs) == 1 and "boom" in str(vs[0].evidence)


def test_empty_reply_only_on_llm_agents() -> None:
    tc = _Tc(events=[
        _Evt("shim_bypassed", {"type": "empty_to_none", "agent": "user_proxy", "has_llm": False}),
        _Evt("shim_bypassed", {"type": "empty_to_none", "agent": "programmer", "has_llm": True}),
    ], summary_={})
    vs = rule_agent_emitted_empty_reply().check(tc)
    # user_proxy (无 LLM, 返空是正常终止) 不报, programmer 报
    assert len(vs) == 1 and vs[0].evidence["agent"] == "programmer"


def test_check_all_dispatches_to_all_rules() -> None:
    tc = _Tc(events=[
        _Evt("tool_call", {"func": "f", "args_parseable": False}),
        _Evt("tool_result", {"func": "f", "ok": False, "err": "x"}),
    ], summary_={"speaker_transitions": []})
    vs = check_all(tc)
    rules = [v.rule for v in vs]
    assert "tool_args_parseable" in rules
    assert "no_silent_error" in rules
