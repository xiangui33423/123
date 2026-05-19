"""pytest harness 给 mutmut 用 (v0.5 step 9)。

mutmut 框架：mutate SUT 源码 → 跑 pytest → 通过 = mutant 活, 失败 = mutant 被
我们测试集"killed"。**mutation score = killed / total**, 衡量测试集敏感度。

跑法:
    .venv/bin/python -m pytest tests/test_sut1_happy.py -x -q

在 mutmut 配置里 (pyproject.toml [tool.mutmut]) 把这个文件设为 test_command,
然后 paths_to_mutate=AutoGen_IterativeCoding-main 跑 `mutmut run`。

测试逻辑:
  - iter_happy case 在 unmutated SUT 上必须产 master_plan + script_v1 非空,
    sut_exception=None
  - 任何 mutation 让此假设不成立 → assertion 失败 → mutant killed
  - 不依赖 LLM (用 mock_llm 注入硬编码 reply)

不测 fault case——mutation 也可能让 fault case 行为相同 (无信号), 算不出 mutation
score 区分度。只测 happy 才能稳定区分。
"""
from __future__ import annotations

import sys
from pathlib import Path

# 让 tests/ 能 import smoke_iter (项目根)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from auto_tester.runner import run_case   # noqa: E402


def test_iter_happy_produces_master_plan():
    """iter_happy 应该让 planner 调 write_settled_plan,写盘 master_plan。
    如果 SUT 被 mutate 让此流程坏 → 这条 assert 失败 → mutant 被 killed。"""
    from smoke_iter import cases
    happy = next(c for c in cases if c.name == "iter_happy")
    result = run_case(happy)
    assert result.output is not None, "iter_happy entry should return output dict"
    assert result.output.get("sut_exception") is None, \
        f"iter_happy should not raise; got {result.output.get('sut_exception')}"
    master_plan = result.output.get("master_plan")
    assert master_plan and len(master_plan.strip()) > 0, \
        f"iter_happy should produce non-empty master_plan; got {master_plan!r}"
    script_v1 = result.output.get("script_v1")
    assert script_v1 and len(script_v1.strip()) > 0, \
        f"iter_happy should produce non-empty script_v1; got {script_v1!r}"


def test_iter_happy_trace_has_replies():
    """trace 该 case 应该收到 planner / programmer / reviewer 各至少 1 个 reply
    (mock_llm push_event 路径)。"""
    from smoke_iter import cases
    happy = next(c for c in cases if c.name == "iter_happy")
    result = run_case(happy)
    summary = result.trace.summary()
    assert summary["n_replies"] >= 3, \
        f"iter_happy trace should have ≥3 replies (planner/programmer/reviewer); got {summary}"
    assert summary["n_tool_calls"] >= 1, \
        f"iter_happy should have ≥1 tool call (write_settled_plan); got {summary}"
