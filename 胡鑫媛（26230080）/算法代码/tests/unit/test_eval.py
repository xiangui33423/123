"""auto_tester.eval keyword grader 单元测试 (无 LLM)。"""
from auto_tester.eval import evaluate, match_violation, GROUND_TRUTH


def test_keyword_match_hits() -> None:
    gt = {"keywords": ["foo", "bar"]}
    assert match_violation({"rule": "X", "evidence": {"note": "contains FOO here"}}, gt)
    assert match_violation({"rule": "bar-related", "evidence": {}}, gt)
    assert not match_violation({"rule": "X", "evidence": {"note": "qux"}}, gt)


def test_evaluate_recall_precision() -> None:
    # sut1 GT 里 I-02 关键词 'max(version'
    vs = [{"rule": "X", "evidence": {"note": "max(version_numbers) raised ValueError"}}]
    r = evaluate(vs, "sut1")
    assert "I-02" in r["hit_ground_truth_ids"]
    assert r["recall"] > 0
    assert r["precision_lower_bound"] == 1.0    # 唯一 violation 命中, 100%


def test_evaluate_l_severity_excluded_by_default() -> None:
    # SUT1 GT 中 I-05 / I-09 是 L 级, 默认应被排除
    r = evaluate([], "sut1")
    assert all(g not in r["missed_ground_truth_ids"] for g in ("I-05", "I-09"))


def test_ground_truth_well_formed() -> None:
    """所有 GT entry 必须有 id / severity / category / keywords / desc。"""
    for sut, gts in GROUND_TRUTH.items():
        for g in gts:
            assert {"id", "severity", "category", "keywords", "desc"} <= g.keys(), \
                f"{sut} GT entry malformed: {g}"
            assert g["severity"] in ("H", "M", "L"), f"{g['id']}: bad sev"
            assert isinstance(g["keywords"], list) and g["keywords"]
