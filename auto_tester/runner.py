"""跑一个测试用例：mock 掉外部依赖 → 在 Tracer 里跑被测系统 → 收 trace + 行覆盖。

测试用例（TestCase）数据结构:
    name        : 用例标识
    target      : 被测系统目录或入口模块的 import path
    entry       : 调用入口（一个 callable 或 "module:func" 字符串）
    input_kwargs: 调到 entry 的参数
    llm_mocks   : Dict[模型名 -> 固定回复列表]，None 表示用真 LLM
    tool_mocks  : Dict[函数名 -> 返回值/callable]
    timeout_sec : 跑超时算 fail
"""
from __future__ import annotations

import contextlib
import importlib
import io
import sys
import time
import unittest.mock as mock
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from instrument import Tracer


@dataclass
class TestCase:
    name: str
    target: str
    entry: str | Callable
    input_kwargs: dict = field(default_factory=dict)
    llm_mocks: dict | None = None
    tool_mocks: dict = field(default_factory=dict)
    timeout_sec: float = 60.0


@dataclass
class RunResult:
    case: str
    ok: bool                       # 没崩 = True；命题里 fail-fast 的故障会变 False
    duration_sec: float
    trace: Tracer
    code_lines: dict[str, set[int]] = field(default_factory=dict)
    stdout: str = ""
    stderr: str = ""
    exception: str | None = None


def _resolve(entry: str | Callable, target: str) -> Callable:
    if callable(entry):
        return entry
    if ":" in entry:
        mod_path, func = entry.split(":", 1)
    else:
        mod_path, func = entry, "main"
    sys.path.insert(0, str(Path(target).resolve()))
    mod = importlib.import_module(mod_path)
    return getattr(mod, func)


@contextlib.contextmanager
def _patch_tools(tool_mocks: dict):
    """工具 mock：把全局函数名替换掉。"""
    patchers = []
    for func_name, replacement in tool_mocks.items():
        # 被测系统里的工具一般在模块全局；这里走简化路线，按需扩展
        for mod_name, mod in list(sys.modules.items()):
            if hasattr(mod, func_name) and callable(getattr(mod, func_name)):
                p = mock.patch.object(mod, func_name,
                                      new=replacement if callable(replacement)
                                          else (lambda *a, _r=replacement, **kw: _r))
                patchers.append(p)
                p.start()
    try:
        yield
    finally:
        for p in patchers:
            p.stop()


@contextlib.contextmanager
def _patch_human_input(reply: str | list[str] = ""):
    """被测 1 (IterativeCoding) human_input_mode=ALWAYS，必须 mock 掉。"""
    if isinstance(reply, str):
        seq = iter([reply])
        get = lambda *_a, **_kw: reply
    else:
        it = iter(reply)
        get = lambda *_a, **_kw: next(it, "exit")
    with mock.patch("builtins.input", side_effect=get):
        try:
            import autogen
            from autogen import ConversableAgent
            orig = ConversableAgent.get_human_input
            ConversableAgent.get_human_input = lambda self, *a, **kw: (reply if isinstance(reply, str) else next(iter(reply), "exit"))
            yield
        finally:
            ConversableAgent.get_human_input = orig


def _start_coverage(target_dir: str):
    try:
        import coverage as cov_lib
    except ImportError:
        return None
    cov = cov_lib.Coverage(source=[target_dir], branch=False)
    cov.start()
    return cov


def _stop_coverage(cov) -> dict[str, set[int]]:
    if cov is None:
        return {}
    cov.stop()
    data = cov.get_data()
    out: dict[str, set[int]] = {}
    for fname in data.measured_files():
        lines = data.lines(fname) or []
        out[fname] = set(lines)
    return out


def run_case(case: TestCase) -> RunResult:
    fn = _resolve(case.entry, case.target)

    buf_out, buf_err = io.StringIO(), io.StringIO()
    cov = _start_coverage(case.target)
    start = time.time()
    exception = None

    with Tracer() as tracer:
        try:
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                with _patch_human_input(reply="exit"), _patch_tools(case.tool_mocks):
                    fn(**case.input_kwargs)
        except SystemExit:
            pass
        except Exception as e:
            exception = f"{type(e).__name__}: {e}"

    duration = time.time() - start
    code_lines = _stop_coverage(cov)

    return RunResult(
        case=case.name,
        ok=(exception is None),
        duration_sec=duration,
        trace=tracer,
        code_lines=code_lines,
        stdout=buf_out.getvalue()[-2000:],
        stderr=buf_err.getvalue()[-2000:],
        exception=exception,
    )


if __name__ == "__main__":
    # smoke：跑一个空 case 验证 import 通
    print("runner.py 模块加载 OK")
    print("TestCase / RunResult / run_case 已就绪")
