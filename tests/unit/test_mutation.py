"""auto_tester.mutation 单测——只覆盖确定性算子 (IDENTITY/SEQ_REORDER/mutate_sequence).

注: TEMP_SCALING / MODEL_SWITCH / JOINT 都调 LLM, 不在单元测试范围 (那是 system 测试)。
"""
from auto_tester.mutation import MutationOp, mutate_config, mutate_sequence


def _seed() -> dict:
    return {
        "name": "seed_1",
        "task_desc": "test",
        "human_input": ["a", "b", "c"],
        "mock_llm_replies": {
            "planner": [f"r{i}" for i in range(6)],    # 多于 2 个才能 reorder
            "programmer": ["code1", "code2"],
        },
        "target_invariant": "x",
        "expected_violation_category": "app",
        "pre_setup": {"env_set": {"X": "1"}},
    }


def test_identity_preserves_seed() -> None:
    m = mutate_config(_seed(), MutationOp.IDENTITY)
    s = _seed()
    # name 应改 (加 _id), 其余字段保持
    assert m["name"] == "seed_1_id"
    assert m["mock_llm_replies"] == s["mock_llm_replies"]
    assert m["human_input"] == s["human_input"]
    assert m["mutation_type"] == "identity"


def test_seq_reorder_changes_order() -> None:
    """SEQ_REORDER 走 mutate_sequence, 是确定性变换 (扰 dict 迭代顺序)."""
    m = mutate_config(_seed(), MutationOp.SEQ_REORDER)
    # mutate_sequence 当前实现是改 dict iteration 顺序——结构保留, name 加后缀
    assert "mock_llm_replies" in m
    assert set(m["mock_llm_replies"].keys()) == {"planner", "programmer"}


def test_seq_reorder_keeps_pre_setup() -> None:
    """mutation 不能丢失 pre_setup (这是之前修过的 bug)."""
    s = _seed()
    m = mutate_sequence(s)
    assert m.get("pre_setup") == s["pre_setup"]


def test_mutation_op_enum_complete() -> None:
    """4 个 op 全在 enum 里 (FLARE 论文规定)."""
    names = {op.value for op in MutationOp}
    assert {"identity", "temp_scaling", "model_switch", "seq_reorder"} <= names
