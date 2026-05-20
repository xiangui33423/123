"""集成测试: pipeline.run_pipeline 接 detectors.run_all 全链路。

验 (case → runner → trace → 多源 oracle 含协作检测器 → coverage) 这条链路上
- raw_spec 喂进来后 detectors 会真跑
- violation 列表里有 source='coordination' 的条目 (合成 trace 触发条件下)
- coverage.fault_class 维度被填
"""
from auto_tester.pipeline import run_pipeline
from auto_tester.coverage import TargetSpec
from auto_tester.runner import TestCase


def _make_entry_with_inverted_order():
    """合成 entry: 让 'programmer' 比 'planner' 先发言, 触发 C-ORD/inverted_order."""
    from auto_tester.trace import push_event, Event
    import time

    def _entry():
        # 直接 push 事件模拟 agent reply 序列 (绕过真 SUT, 测 pipeline 集成)
        push_event(Event(ts=time.time(), kind="reply",
                          data={"from_": "programmer", "content": "I'll code first."}))
        push_event(Event(ts=time.time(), kind="reply",
                          data={"from_": "planner", "content": "Wait, plan first."}))
        return {"ok": True}
    return _entry


def test_pipeline_runs_detectors_and_fills_fault_class() -> None:
    spec_json = {
        "agent_relationships": [{"from": "planner", "to": "programmer",
                                  "dep_type": "initiate_chat"}],
        "agent_tasks": [{"agent": "planner"}, {"agent": "programmer"}],
        "tool_calls": [],
    }
    sut_spec = TargetSpec()
    tc = TestCase(name="inverted_order_synth", entry=_make_entry_with_inverted_order())
    report = run_pipeline([tc], spec=sut_spec,
                          out_dir="/tmp/integration_test",
                          enable_oracle_c=False,
                          raw_spec=spec_json)
    rules = {v["rule"] for v in report["violations"]}
    # 应触发 C-ORD/inverted_order (programmer 比 planner 先发言)
    assert any(r.startswith("C-ORD") for r in rules), \
        f"协作检测器没接入 pipeline, rules: {rules}"
    # fault_class 维度应有 C-ORD 被记
    fc_cov = report["coverage"].get("fault_class", {})
    assert "C-ORD" in (fc_cov.get("covered") or []), f"fault_class 没记到 C-ORD: {fc_cov}"


def test_pipeline_without_raw_spec_skips_detectors() -> None:
    """没传 raw_spec 时, detectors 应跳过 (不需要 spec 的检测器都跳过 - 避免噪声)."""
    entry = _make_entry_with_inverted_order()
    tc = TestCase(name="no_spec", entry=entry)
    report = run_pipeline([tc], spec=TargetSpec(),
                          out_dir="/tmp/integration_test_nospec",
                          enable_oracle_c=False)
    # raw_spec=None 时 detectors 被跳过, 不应有 C-* violation
    rules = {v["rule"] for v in report["violations"]}
    assert not any(r.startswith("C-") for r in rules), \
        f"无 raw_spec 时不该有 C-*, 却有: {[r for r in rules if r.startswith('C-')]}"
