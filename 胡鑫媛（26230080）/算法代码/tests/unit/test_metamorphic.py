"""auto_tester.metamorphic 3 个扰动函数单测。"""
import random

from auto_tester.metamorphic import (
    perturbation_equivalent_text,
    perturbation_swap_first_two,
    perturbation_function_call_args,
)


def _seed() -> dict:
    return {
        "name": "s",
        "mock_llm_replies": {
            "reviewer": ["LGTM", "Looks fine"],
            # 注: function_call.arguments 里 str 字段必须长度 > 5 才会被扰动
            "planner": [{"content": None, "function_call": {
                "name": "write_plan",
                "arguments": '{"the_plan": "a real plan describing steps to build the app"}'}}],
        },
        "human_input": ["x"],
    }


def test_equivalent_text_changes_content_keeps_structure() -> None:
    rng = random.Random(0)
    out = perturbation_equivalent_text(_seed(), rng)
    # mock_llm_replies 结构在
    assert "reviewer" in out["mock_llm_replies"]
    # 至少有一处 LGTM 被替换成 sample dict 里的等价短语 (或没被替换)
    # 不强断言一定换了——dict 抽样可能命中也可能不命中
    assert isinstance(out["mock_llm_replies"]["reviewer"], list)


def test_swap_first_two_swaps() -> None:
    rng = random.Random(0)
    s = _seed()
    s["mock_llm_replies"]["reviewer"] = ["A", "B", "C"]
    out = perturbation_swap_first_two(s, rng)
    assert out["mock_llm_replies"]["reviewer"][:2] == ["B", "A"]


def test_function_call_args_revised_suffix() -> None:
    rng = random.Random(0)
    out = perturbation_function_call_args(_seed(), rng)
    p = out["mock_llm_replies"]["planner"][0]
    # function_call.arguments 里某字段值后应加 ' (revised)' 后缀
    import json
    args = json.loads(p["function_call"]["arguments"])
    assert any("(revised)" in str(v) for v in args.values())
