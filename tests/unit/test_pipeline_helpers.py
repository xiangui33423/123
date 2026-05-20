"""auto_tester.pipeline 工具函数单测——_src 分类、static_diagnostic 转换。"""
from auto_tester.pipeline import _static_diagnostic_to_violation
from auto_tester.mas_ir import StaticDiagnostic, Location


def test_static_diagnostic_to_violation_keeps_evidence() -> None:
    d = StaticDiagnostic(
        rule="missing_max_consecutive_auto_reply",
        severity="M", message="agent X missing",
        loc=Location(file="f.py", line=10),
        evidence={"agent_name": "X", "kind": "AssistantAgent"},
        bug_id_hint="F-08",
    )
    v = _static_diagnostic_to_violation(d)
    assert v.rule.startswith("static_lint:")
    assert v.severity == "M"
    assert v.evidence["file"] == "f.py" and v.evidence["line"] == 10
    assert v.evidence["bug_id_hint"] == "F-08"
    assert v.confidence == 1.0    # AST 是确定性结果


def test_blocking_input_categorized_as_app() -> None:
    """blocking_input_in_speaker_selector 走业务路径, 是 app 类不是 framework."""
    d = StaticDiagnostic(
        rule="blocking_input_in_speaker_selector",
        severity="H", message="input in selector",
        loc=Location(file="f.py", line=20),
        evidence={"func": "select_speaker"},
    )
    v = _static_diagnostic_to_violation(d)
    assert v.category == "app"


def test_default_other_static_is_framework() -> None:
    d = StaticDiagnostic(
        rule="missing_max_consecutive_auto_reply",
        severity="M", message="",
        loc=Location(file="f.py", line=1),
        evidence={},
    )
    v = _static_diagnostic_to_violation(d)
    assert v.category == "framework"
