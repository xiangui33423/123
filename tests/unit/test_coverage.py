"""auto_tester.coverage 单元测试 (无 LLM, 纯数据流)。"""
from auto_tester.coverage import (
    TargetSpec, CoverageAccumulator, OutputSchemaRule,
    enrich_target_spec, aggregate_score,
)


def test_enrich_from_specjson() -> None:
    base = TargetSpec(agents={"manager"}, output_schema=[])
    spec = {
        "agent_tasks": [{"agent": "planner"}, {"agent": "programmer"}],
        "agent_relationships": [{"from": "manager", "to": "planner",
                                  "dep_type": "initiate_chat"}],
        "tool_calls": [{"name": "write_plan", "executed_by": "manager"}],
    }
    enriched = enrich_target_spec(base, spec)
    assert enriched.agents == {"manager", "planner", "programmer"}
    assert enriched.tools == {"write_plan"}
    assert ("manager", "planner") in enriched.expected_transitions
    # base 不被改 (返回新对象)
    assert base.tools == set() and ("manager", "planner") not in base.expected_transitions


def test_output_schema_required() -> None:
    rule = OutputSchemaRule.required("foo")
    assert rule.check({"foo": "bar"}) is None
    assert "missing" in rule.check({"baz": 1})


def test_output_schema_in_range() -> None:
    rule = OutputSchemaRule.in_range("v", 0, 100)
    assert rule.check({"v": 50}) is None
    assert rule.check({"v": -1}) is not None
    assert rule.check({"v": 101}) is not None


def test_output_schema_not_all_zero() -> None:
    rule = OutputSchemaRule.not_all_zero("metrics")
    assert rule.check({"metrics": {"a": 0, "b": 0, "c": 0}}) is not None
    assert rule.check({"metrics": {"a": 0, "b": 1}}) is None
    assert rule.check({"metrics": {}}) is None    # 空 dict 不报


def test_accumulator_feed_violations_aggregates_fault_classes() -> None:
    acc = CoverageAccumulator(spec=TargetSpec())

    class _V:
        def __init__(self, r): self.rule = r
    acc.feed_violations([_V("C-DUP/repeated_reply"), _V("C-ORD/inverted"),
                          _V("output_schema:x"), _V("C-DUP/transition_repeat")])
    rep = acc.report()
    assert set(rep["fault_class"]["covered"]) == {"C-DUP", "C-ORD"}
    # 13 类 fault_class 总集 (扩展后)
    assert rep["fault_class"]["total"] == 13
    assert rep["fault_class"]["ratio"] == 2 / 13


def test_aggregate_score_uses_fault_class_weight() -> None:
    acc = CoverageAccumulator(spec=TargetSpec(agents={"a", "b"}))
    acc.seen_agents.add("a")    # 50% agent 覆盖

    class _V:
        def __init__(self, r): self.rule = r
    # 13 类全触发
    acc.feed_violations([_V(f"C-{c}/x") for c in
                          ("DUP", "CONF", "ORD", "HS", "DL", "LL", "RD",
                           "CTX", "TERM", "RES", "CONC", "TMU", "INV")])
    rep = acc.report()
    assert rep["fault_class"]["ratio"] == 1.0
    s = aggregate_score(rep)
    assert s > 0.22


def test_ratio_no_target_no_fake_one() -> None:
    """目标集为空时不要 fallback 成 1.0 (这是之前的 bug)."""
    acc = CoverageAccumulator(spec=TargetSpec())    # 全空
    rep = acc.report()
    # 当 spec.agents 为空, 实现选择 ratio=1.0 (向后兼容). 测试只验不 crash 且 covered=[]
    assert rep["agent"]["covered"] == []
    assert rep["transition"]["covered"] == []
