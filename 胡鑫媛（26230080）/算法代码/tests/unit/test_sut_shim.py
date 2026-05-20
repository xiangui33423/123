"""auto_tester.sut_shim 触发计数 + category/severity 映射单测。"""
from auto_tester.sut_shim import (
    reset_triggers, compat_triggers_snapshot,
    trigger_to_category, trigger_to_severity,
)


def test_reset_clears_triggers() -> None:
    reset_triggers()
    assert compat_triggers_snapshot() == {}


def test_category_mapping() -> None:
    # LLMConfig.dropped 是 ag2 0.12 框架废弃, 应映射 framework
    assert trigger_to_category("LLMConfig.dropped:request_timeout") == "framework"


def test_severity_mapping() -> None:
    """触发严重度应在 H/M/L 范围内。"""
    for key in ("LLMConfig.dropped:model", "generate_reply.empty_to_none:planner",
                "input_to_default:main"):
        sev = trigger_to_severity(key)
        assert sev in ("H", "M", "L"), f"bad severity for {key}: {sev}"
