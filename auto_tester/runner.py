"""跑单个 TestCase —— 挂 trace / mock / 行覆盖。

v0.2a 范围（in-process，最小骨架）:
- 用 TraceCollector 收 OpenInference span 流
- mock human input（应对 IterativeCoding 那种 human_input_mode=ALWAYS）
- mock tool（按需替换 SUT 模块内同名 callable）
- 行覆盖（coverage.py 库）
- 返回 RunResult 给 oracle / coverage 用

不在 v0.2a 范围（推 v0.2b）:
- subprocess 隔离 + 超时
- LLM 通用 mock 方案（ag2 OpenAIWrapper.create 层）
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import time
import unittest.mock as mock
from dataclasses import dataclass, field
from typing import Any, Callable

from .trace import TraceCollector


@dataclass
class TestCase:
    name: str
    entry: Callable                              # 调起 SUT 的零参数 callable（用 lambda 闭包传参）
    target_dir: str = ""                         # 行覆盖根目录；空串则不收行覆盖
    human_input: Any = "exit"                    # str | list[str]，注入 input() / get_human_input
    tool_mocks: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)  # 自由扩展：task_desc / expected_bug_id / 故障注入说明等
                                                  # （oracle_c 会读 metadata["task_desc"] 喂给 LLM judge）


@dataclass
class RunResult:
    case: str
    ok: bool                                     # entry 没抛 = True
    duration_sec: float
    trace: TraceCollector
    output: Any = None                           # entry() 的返回值，喂给 output_schema oracle
    code_lines: dict = field(default_factory=dict)
    exception: str | None = None
    stdout: str = ""
    stderr: str = ""


@contextlib.contextmanager
def _patch_human_input(reply: Any):
    """mock builtins.input + ConversableAgent.get_human_input。

    重要约定：ag2 reply chain 中 `check_termination_and_human_reply` 优先级高于
    `generate_function_call_reply` / `generate_oai_reply`。
    - human input 返 "exit" → 立刻终止 chat（function_call 永远没机会执行）
    - human input 返 ""    → 让 chain 继续走 function_call → tool → LLM
    - human input 返其他文本 → 用作 reply 继续 chat

    所以 mock 时调用方需要精确控制序列：每个 chat 中需要 function_call 执行的
    那一轮用 ""，要终止 chat 时用 "exit"。
    fallback 取序列末尾元素（多半是 "exit"）。"""
    seq = [reply] if isinstance(reply, str) else list(reply)
    it = iter(seq)
    fallback = seq[-1] if seq else ""
    _stats = {"i": 0, "used": []}

    def _next(*_a, **_kw):
        _stats["i"] += 1
        try:
            v = next(it)
        except StopIteration:
            v = fallback
        _stats["used"].append(v)
        if os.environ.get("AUTO_TESTER_DEBUG"):
            import sys as _s
            _s.__stderr__.write(f"[input #{_stats['i']}] → {v!r}\n")
        return v

    with mock.patch("builtins.input", side_effect=_next):
        try:
            import autogen
            orig = autogen.ConversableAgent.get_human_input
            autogen.ConversableAgent.get_human_input = lambda self, *a, **kw: _next()
            try:
                yield
            finally:
                autogen.ConversableAgent.get_human_input = orig
        except ImportError:
            # autogen 没装也允许跑（虽然几乎不可能）
            yield


@contextlib.contextmanager
def _patch_tools(tool_mocks: dict):
    """按函数名扫 sys.modules，替换同名 callable。粗糙但够 v0.2a 用，v0.2b 收紧到按 SUT 模块。"""
    patchers = []
    for name, repl in tool_mocks.items():
        new_fn = repl if callable(repl) else (lambda *a, _r=repl, **kw: _r)
        for mod_name, mod in list(sys.modules.items()):
            if mod is None:
                continue
            if hasattr(mod, name) and callable(getattr(mod, name, None)):
                p = mock.patch.object(mod, name, new=new_fn)
                patchers.append(p)
                p.start()
    try:
        yield
    finally:
        for p in patchers:
            try:
                p.stop()
            except RuntimeError:
                pass


def _start_coverage(target_dir: str):
    if not target_dir:
        return None
    try:
        import coverage as cov_lib
    except ImportError:
        return None
    cov = cov_lib.Coverage(source=[target_dir], branch=False)
    cov.start()
    return cov


def _stop_coverage(cov) -> dict:
    if cov is None:
        return {}
    cov.stop()
    data = cov.get_data()
    return {f: set(data.lines(f) or []) for f in data.measured_files()}


def run_case(case: TestCase) -> RunResult:
    buf_out, buf_err = io.StringIO(), io.StringIO()
    cov = _start_coverage(case.target_dir)
    start = time.time()
    exc: str | None = None
    output: Any = None

    # SIGALRM 兜底防 SUT entry 死锁拖死整个 pipeline (in-process 跑无法 subprocess 隔离时的最低成本守护).
    # 默认 180s/case; AUTO_TESTER_CASE_TIMEOUT 可调; <=0 关。Windows 不支持 SIGALRM, 自动 noop。
    import os as _os, signal as _signal
    timeout_sec = int(_os.environ.get("AUTO_TESTER_CASE_TIMEOUT", "180"))
    use_alarm = timeout_sec > 0 and hasattr(_signal, "SIGALRM")
    if use_alarm:
        def _on_alarm(_sig, _frm):
            raise TimeoutError(f"run_case exceeded {timeout_sec}s")
        _prev_handler = _signal.signal(_signal.SIGALRM, _on_alarm)
        _signal.alarm(timeout_sec)

    with TraceCollector() as tc:
        try:
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                with _patch_human_input(case.human_input), _patch_tools(case.tool_mocks):
                    output = case.entry()
        except SystemExit:
            pass
        except Exception as e:
            exc = f"{type(e).__name__}: {e}"
        finally:
            if use_alarm:
                _signal.alarm(0)
                _signal.signal(_signal.SIGALRM, _prev_handler)

    return RunResult(
        case=case.name,
        ok=(exc is None),
        duration_sec=time.time() - start,
        trace=tc,
        output=output,
        code_lines=_stop_coverage(cov),
        exception=exc,
        stdout=buf_out.getvalue()[-2000:],
        stderr=buf_err.getvalue()[-2000:],
    )
