"""auto_tester.isolation 单测——subprocess 隔离 + LLM record/replay。"""
import time

from auto_tester.runner import TestCase
from auto_tester.isolation import (
    run_case_subprocess, SubprocResult, LLMRecorder, LLMReplayer, _cache_key,
)


def test_subprocess_runs_happy() -> None:
    tc = TestCase(name="happy", entry=lambda: {"ok": True, "value": 42})
    r = run_case_subprocess(tc, timeout=10)
    assert isinstance(r, SubprocResult)
    assert r.ok and r.output == {"ok": True, "value": 42}
    assert r.exception is None


def test_subprocess_captures_exception() -> None:
    def _boom():
        raise ValueError("expected")
    tc = TestCase(name="boom", entry=_boom)
    r = run_case_subprocess(tc, timeout=10)
    assert not r.ok and "ValueError" in r.exception


def test_subprocess_timeout_kills_hang() -> None:
    def _hang():
        time.sleep(30)
    tc = TestCase(name="hang", entry=_hang)
    t0 = time.time()
    r = run_case_subprocess(tc, timeout=2)
    elapsed = time.time() - t0
    assert elapsed < 10, f"timeout 没生效, 跑了 {elapsed:.1f}s"
    assert r.timeout_killed
    assert "TimeoutError" in r.exception


def test_cache_key_deterministic() -> None:
    msgs = [{"role": "user", "content": "hi"}]
    assert _cache_key("m1", msgs) == _cache_key("m1", msgs)
    assert _cache_key("m1", msgs) != _cache_key("m2", msgs)
    assert _cache_key("m1", msgs) != _cache_key(
        "m1", [{"role": "user", "content": "bye"}])


def test_recorder_replayer_roundtrip(tmp_path) -> None:
    """Record 然后 Replay 应能用缓存返同样 response (不真调 LLM)。"""
    # 不真用 openai client (没装/没 key 都行), 用一个假的 client 模拟接口
    # 这里只验 Recorder 的开/关 不破坏现有调用
    rec_path = tmp_path / "rec.jsonl"
    with LLMRecorder(rec_path):
        pass    # 没真调 LLM, 录空
    assert rec_path.exists()

    with LLMReplayer(rec_path):
        pass    # 空 cache, 正常退出
