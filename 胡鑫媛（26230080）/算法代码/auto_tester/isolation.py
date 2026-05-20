"""Subprocess 隔离 + record-replay 模块 —— 防 SUT 死锁拖死整体 + 故障可复现。

两个功能:

## 1. run_case_subprocess (subprocess 隔离)
- 在独立 multiprocessing.Process 跑 case.entry, 通过 Queue 取结果
- 超时 process.terminate() 而非 SIGALRM, 跨平台
- 子进程崩 (segfault / OOM / 死锁超时) 不传染主 pipeline
- 代价: trace 跨进程边界丢失 (OTel SimpleSpanProcessor 在子进程; 子进程结束
  trace 也消失) —— 只用于"高风险 SUT 必须隔离"场景, 普通跑还走 run_case

启用: AUTO_TESTER_USE_SUBPROCESS=1 (默认关) 或 run_pipeline(subprocess=True)

## 2. record_llm / replay_llm (LLM 调用录制/重放)
- record 模式: 真调 LLM 时把 (model, messages) → response 落盘 JSONL
- replay 模式: 读 JSONL, 同样 (model, messages) 直接返存的 response, 不真调
- 故障复现: 跑一次崩了, 把 record JSONL 喂回 replay 跑 → 确定性重现

启用: AUTO_TESTER_LLM_RECORD_FILE=<path> (record), AUTO_TESTER_LLM_REPLAY_FILE=<path> (replay)
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


# ============================================================
# 1. Subprocess 隔离
# ============================================================

@dataclass
class SubprocResult:
    """子进程跑出的精简 RunResult (不含 trace, 含 output/exc/stdout/stderr)."""
    case: str
    ok: bool
    duration_sec: float
    output: Any
    exception: str | None = None
    stdout: str = ""
    stderr: str = ""
    timeout_killed: bool = False


def _subprocess_worker(entry: Callable, q: mp.Queue) -> None:
    """子进程入口: 跑 entry, 把结果塞 Queue."""
    import io, contextlib, time
    buf_out, buf_err = io.StringIO(), io.StringIO()
    t0 = time.time()
    exc, output = None, None
    try:
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            output = entry()
    except SystemExit:
        pass
    except Exception as e:
        exc = f"{type(e).__name__}: {e}"
    q.put({
        "ok": exc is None,
        "duration_sec": time.time() - t0,
        "output": output,
        "exception": exc,
        "stdout": buf_out.getvalue()[-2000:],
        "stderr": buf_err.getvalue()[-2000:],
    })


def run_case_subprocess(case, *, timeout: int = 180,
                          method: str = "fork") -> SubprocResult:
    """子进程跑 case.entry, 防死锁/段错误传染主 pipeline。

    method:
      - "fork" (默认 linux): 继承父进程内存, lambda/closure 都能跑;
        代价是继承父进程的 lock/thread 状态 (偶发死锁)
      - "spawn": 全新子进程, entry 必须可 pickle (top-level function); 干净

    Note: trace 跨进程边界丢失 (OTel + monkey-patch 都在子进程内, 子进程结束
    trace 数据消失)。本函数适合"宁可丢 trace 也别拖死整体"的高风险 SUT。
    """
    ctx = mp.get_context(method)
    q: mp.Queue = ctx.Queue()
    p = ctx.Process(target=_subprocess_worker, args=(case.entry, q))
    p.start()
    p.join(timeout=timeout)

    if p.is_alive():
        p.terminate(); p.join(5)
        if p.is_alive():
            p.kill(); p.join()
        return SubprocResult(case=case.name, ok=False, duration_sec=float(timeout),
                              output=None,
                              exception=f"TimeoutError: subprocess exceeded {timeout}s, killed",
                              timeout_killed=True)

    try:
        data = q.get(timeout=5)
    except Exception:
        return SubprocResult(case=case.name, ok=False, duration_sec=0.0,
                              output=None,
                              exception="subprocess: no result returned",
                              timeout_killed=False)

    return SubprocResult(
        case=case.name,
        ok=data["ok"],
        duration_sec=data["duration_sec"],
        output=data["output"],
        exception=data.get("exception"),
        stdout=data.get("stdout", ""),
        stderr=data.get("stderr", ""),
    )


# ============================================================
# 2. LLM 调用 record / replay
# ============================================================

def _normalize_messages(messages: list) -> str:
    """messages list 归一化成可哈希字符串 (用于 cache key)。"""
    parts = []
    for m in messages or []:
        if isinstance(m, dict):
            parts.append(f"{m.get('role','?')}:{m.get('content','')}")
    return "\n".join(parts)


def _cache_key(model: str, messages: list) -> str:
    s = f"{model}|{_normalize_messages(messages)}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


class LLMRecorder:
    """录 (model, messages) → response 到 JSONL。

    使用方式: 与 with 一起包住调 LLM 的代码块:
        with LLMRecorder("recordings.jsonl"):
            run_case(case)    # 内部所有 OpenAI client.chat.completions.create 都被录
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._orig_create = None
        self._fp = None

    def __enter__(self) -> "LLMRecorder":
        try:
            from openai.resources.chat.completions import Completions
            self._orig_create = Completions.create
            self._fp = self.path.open("a", encoding="utf-8")

            recorder = self

            def _recording_create(self_inner, **kwargs):
                resp = recorder._orig_create(self_inner, **kwargs)
                try:
                    record = {
                        "model": kwargs.get("model"),
                        "messages": kwargs.get("messages"),
                        "key": _cache_key(kwargs.get("model", ""), kwargs.get("messages", [])),
                        "response": {
                            "content": resp.choices[0].message.content if resp.choices else "",
                            "finish_reason": getattr(resp.choices[0], "finish_reason", None) if resp.choices else None,
                        },
                    }
                    recorder._fp.write(json.dumps(record, ensure_ascii=False) + "\n")
                    recorder._fp.flush()
                except Exception:
                    pass    # 录失败不打断真调用
                return resp

            Completions.create = _recording_create
        except ImportError:
            pass
        return self

    def __exit__(self, *exc) -> None:
        try:
            from openai.resources.chat.completions import Completions
            if self._orig_create is not None:
                Completions.create = self._orig_create
        except ImportError:
            pass
        if self._fp:
            self._fp.close()


class LLMReplayer:
    """重放 JSONL 录制的 (model, messages) → response。

    匹配规则: (model, messages) 哈希精确命中 → 返存的 response; 不命中 → 真调。
    """

    def __init__(self, path: str | Path, strict: bool = False):
        self.path = Path(path)
        self.strict = strict    # True: 不命中 raise; False: fallback 真调
        self._cache: dict[str, dict] = {}
        self._orig_create = None

    def __enter__(self) -> "LLMReplayer":
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                    self._cache[r["key"]] = r["response"]
                except json.JSONDecodeError:
                    continue

        try:
            from openai.resources.chat.completions import Completions
            self._orig_create = Completions.create

            replayer = self

            def _replaying_create(self_inner, **kwargs):
                k = _cache_key(kwargs.get("model", ""), kwargs.get("messages", []))
                if k in replayer._cache:
                    cached = replayer._cache[k]
                    # 构造一个最简 mock response
                    class _M: pass
                    msg = _M(); msg.content = cached.get("content", "")
                    choice = _M(); choice.message = msg
                    choice.finish_reason = cached.get("finish_reason", "stop")
                    resp = _M(); resp.choices = [choice]
                    return resp
                if replayer.strict:
                    raise RuntimeError(f"LLMReplayer strict mode: key {k} not in cache")
                return replayer._orig_create(self_inner, **kwargs)

            Completions.create = _replaying_create
        except ImportError:
            pass
        return self

    def __exit__(self, *exc) -> None:
        try:
            from openai.resources.chat.completions import Completions
            if self._orig_create is not None:
                Completions.create = self._orig_create
        except ImportError:
            pass


# ============================================================
# Env var 自动启用 (在 pipeline 入口 import 此模块即可)
# ============================================================

def auto_enable_from_env():
    """读 AUTO_TESTER_LLM_RECORD_FILE / REPLAY_FILE env, 返 ctx manager 或 None。
    在 run_e2e / pipeline 入口包一层:
        with (rr := record_replay.auto_enable_from_env()) or contextlib.nullcontext():
            ...
    """
    record = os.environ.get("AUTO_TESTER_LLM_RECORD_FILE")
    replay = os.environ.get("AUTO_TESTER_LLM_REPLAY_FILE")
    if record and replay:
        raise ValueError("不能同时 record 和 replay; 二选一")
    if record:
        return LLMRecorder(record)
    if replay:
        return LLMReplayer(replay,
                            strict=os.environ.get("AUTO_TESTER_LLM_REPLAY_STRICT", "0") == "1")
    return None
