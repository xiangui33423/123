"""auto_tester.runner 单测——验证 entry 调用、异常捕获、SIGALRM 超时兜底。"""
import os
import time

from auto_tester.runner import TestCase, RunResult, run_case


def test_run_case_happy() -> None:
    tc = TestCase(name="happy", entry=lambda: {"ok": True})
    rr = run_case(tc)
    assert rr.ok and rr.output == {"ok": True} and rr.exception is None


def test_run_case_exception_captured() -> None:
    def _boom():
        raise ValueError("nope")
    tc = TestCase(name="boom", entry=_boom)
    rr = run_case(tc)
    assert not rr.ok and "ValueError" in rr.exception


def test_run_case_human_input_patched() -> None:
    """human_input 通过 _patch_human_input 注入。"""
    def _entry():
        return input("?")
    tc = TestCase(name="echo", entry=_entry, human_input="ECHO")
    rr = run_case(tc)
    assert rr.output == "ECHO"


def test_run_case_timeout_alarms(monkeypatch) -> None:
    """SIGALRM 在 AUTO_TESTER_CASE_TIMEOUT 秒后 raise TimeoutError 兜底."""
    monkeypatch.setenv("AUTO_TESTER_CASE_TIMEOUT", "1")    # 1s
    def _hang():
        time.sleep(5)
    tc = TestCase(name="hang", entry=_hang)
    t0 = time.time()
    rr = run_case(tc)
    elapsed = time.time() - t0
    assert elapsed < 3, f"timeout 没生效, 跑了 {elapsed:.1f}s"
    assert "TimeoutError" in (rr.exception or "")


def test_run_case_timeout_disabled_when_zero(monkeypatch) -> None:
    monkeypatch.setenv("AUTO_TESTER_CASE_TIMEOUT", "0")
    tc = TestCase(name="quick", entry=lambda: 42)
    rr = run_case(tc)
    assert rr.ok and rr.output == 42
