"""Daikon-lite · 从 happy run 挖 invariant,反向当 oracle 新规则 (v0.5 step 7)。

灵感: Ernst 2001 Daikon — dynamic invariant detection from program trace。
经典 Daikon 跑同一程序 N 次 (输入不同), 统计每个变量在所有 trace 上是否
hold 某个 invariant 模板, 100% hold 的留下。

我们的简化版:
  · 跑 SUT happy case K 次, 每次抓 trace_summary + output
  · 抽 (variable_path, value) 对集合 (path 形如 "trace.n_replies",
    "trace.replies_per_agent.planner", "output.master_plan.non_empty")
  · 对每个 path 上的 value 集合, 套常见 invariant 模板:
    - ==const (所有跑值一致)
    - >0      (所有跑值 > 0)
    - !=0     (所有跑值非 0)
    - non_empty (字符串/dict/list 非空)
  · 留下 100% hold 的 → MinedInvariant
  · 跑 fault case 时违反这些 → Violation('daikon:<predicate>(<path>)')

为啥 mock 模式仍有意义：即使 mock 模式 K 次 happy 跑结果完全一致 (确定性), 我们仍可
mine 出 "==4" 这类强 invariant. 跑 fault case 时, n_replies=0 (或 n_replies=2 但
write_settled_plan 缺) 就触发违反。这是 happy oracle 的差分式应用。

未来 v0.5 step 7.5: real-mode mining (LLM 真调产变异), 能 mine 出 ">=2 <=8"
这种范围 invariant, 比 mock 模式有统计意义。

实现: 单文件; 输入 RunResult 列表 → 输出 list[MinedInvariant];
另一函数 check_against_invariants 接 RunResult + invariants → list[Violation]。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Any, Iterable

from .oracle import Violation
from .runner import RunResult


# ============================================================
# Variable extraction (RunResult → 扁平 path-value dict)
# ============================================================

def _extract_variables(rr: RunResult) -> dict[str, Any]:
    """从 RunResult 抽 (path, value) 对——只抽对 oracle 有意义的字段。

    path 命名约定:
      trace.n_replies / trace.n_tool_calls / trace.n_exceptions
      trace.replies_per_agent.<agent_name>
      trace.tool_funcs.<func_name>
      trace.has_transition.<from>__<to>     (1 / 0)
      output.<key>.type                      (str of type)
      output.<key>.non_empty                 (bool)
      output.<key>.is_none                   (bool)
    """
    out: dict[str, Any] = {}
    s = rr.trace.summary()
    out["trace.n_replies"]    = s.get("n_replies", 0)
    out["trace.n_tool_calls"] = s.get("n_tool_calls", 0)
    out["trace.n_tool_errors"] = s.get("n_tool_errors", 0)
    out["trace.n_exceptions"] = s.get("n_exceptions", 0)
    for agent, cnt in (s.get("replies_per_agent") or {}).items():
        out[f"trace.replies_per_agent.{agent}"] = cnt
    for func, cnt in (s.get("tool_funcs") or {}).items():
        out[f"trace.tool_funcs.{func}"] = cnt
    for t in (s.get("speaker_transitions") or []):
        key = f"trace.has_transition.{t.get('from')}__{t.get('to')}"
        out[key] = 1 if t.get("count", 0) > 0 else 0

    # output 是 SUT entry 返回值; 通常是 dict, 也可能是 None / str
    output = getattr(rr, "output", None) or {}
    if isinstance(output, dict):
        for k, v in output.items():
            if k == "sut_exception":
                out[f"output.{k}.is_none"] = v is None
                continue
            out[f"output.{k}.type"] = type(v).__name__
            out[f"output.{k}.is_none"] = v is None
            if isinstance(v, str):
                out[f"output.{k}.non_empty"] = len(v.strip()) > 0
                out[f"output.{k}.len"] = len(v)
            elif isinstance(v, (list, dict)):
                out[f"output.{k}.non_empty"] = len(v) > 0
                out[f"output.{k}.len"] = len(v)
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                out[f"output.{k}.is_zero"] = (v == 0)
    return out


# ============================================================
# Invariant 数据结构 + 模板
# ============================================================

@dataclass
class MinedInvariant:
    """挖到的不变量——happy 跑里 100% hold,反向当 oracle 规则。"""
    path: str                # 'trace.n_replies' / 'output.master_plan.non_empty' / ...
    predicate: str           # 'eq' / 'ge' / 'ne_zero' / 'non_empty' / 'in_set'
    value: Any               # predicate 参数: eq → 常量; in_set → list; non_empty → True
    support_n: int = 0       # 多少次 happy 跑产生此 invariant
    severity: str = "M"
    category: str = "app"

    def describe(self) -> str:
        return f"{self.predicate}({self.path}, {self.value!r})"


def _mine_for_path(path: str, values: list[Any]) -> list[MinedInvariant]:
    """对一个 path 上的 K 个观测值,套模板找 invariant。"""
    if not values:
        return []
    out: list[MinedInvariant] = []
    n = len(values)

    # === 一致性模板 ===
    if len(set(_hashable(v) for v in values)) == 1:
        out.append(MinedInvariant(path=path, predicate="eq", value=values[0], support_n=n))

    # === 数值模板 ===
    nums = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if nums and len(nums) == n:
        if all(v > 0 for v in nums):
            out.append(MinedInvariant(path=path, predicate="gt_zero", value=0, support_n=n))
        if all(v != 0 for v in nums):
            out.append(MinedInvariant(path=path, predicate="ne_zero", value=0, support_n=n))
        # 区间 (仅当所有相等过滤掉后还想留)
        if len(set(nums)) > 1:
            out.append(MinedInvariant(path=path, predicate="ge", value=min(nums), support_n=n))
            out.append(MinedInvariant(path=path, predicate="le", value=max(nums), support_n=n))

    # === 布尔模板 ===
    if all(v is True for v in values):
        out.append(MinedInvariant(path=path, predicate="is_true", value=True, support_n=n))
    if all(v is False for v in values):
        out.append(MinedInvariant(path=path, predicate="is_false", value=False, support_n=n))

    # === 集合模板 ===
    str_vals = [v for v in values if isinstance(v, str)]
    if str_vals and len(str_vals) == n and len(set(str_vals)) <= max(3, n // 2):
        out.append(MinedInvariant(path=path, predicate="in_set",
                                   value=sorted(set(str_vals)), support_n=n))

    return out


def _hashable(v: Any) -> Any:
    """把 list/dict 转 tuple/frozenset 让 set() 能去重。"""
    if isinstance(v, list):
        return tuple(_hashable(x) for x in v)
    if isinstance(v, dict):
        return tuple(sorted((k, _hashable(x)) for k, x in v.items()))
    return v


def mine_invariants(happy_runs: list[RunResult],
                    *,
                    require_full_support: bool = True) -> list[MinedInvariant]:
    """从 K 个 happy RunResult 挖 invariant。

    require_full_support=True: 一个 invariant 必须在所有 K 次 happy 跑都 hold
    才留下 (Daikon 默认行为). False 时降到 hold_ratio>=0.8 也留 (适合多 happy
    case 但不完全等价的场景)。
    """
    if not happy_runs:
        return []

    all_vars: list[dict[str, Any]] = [_extract_variables(rr) for rr in happy_runs]
    # 所有 path 的并集 (path 可能只在部分 run 出现, 如 tool_funcs 不一定每 run 都触发)
    all_paths = set().union(*(v.keys() for v in all_vars))

    out: list[MinedInvariant] = []
    for path in sorted(all_paths):
        # require_full_support 时: path 必须在所有 run 出现
        values = [v.get(path) for v in all_vars]
        if require_full_support and any(val is None and val_dict.get(path, "<MISSING>") == "<MISSING>"
                                          for val, val_dict in zip(values, all_vars)):
            continue
        # 缺失值跳过 (path 不在某 run 里)
        present = [v for v in values if v is not None or path in {f for f, _ in
                   ((p, val) for p, val in zip(values, values))}]
        present = [v for v, src in zip(values, all_vars) if path in src]
        if len(present) < (len(happy_runs) if require_full_support else max(1, len(happy_runs) // 2)):
            continue
        out.extend(_mine_for_path(path, present))
    return out


# ============================================================
# 反向当 oracle: 把 mined invariant 用在新 case 上
# ============================================================

def check_against_invariants(rr: RunResult,
                              invariants: list[MinedInvariant]) -> list[Violation]:
    """对一个 RunResult 跑所有 invariant,违反的产 Violation。"""
    obs = _extract_variables(rr)
    out: list[Violation] = []
    for inv in invariants:
        if inv.path not in obs:
            # path 不存在也是违反 (happy 时 path 存在, 现在缺 → 系统行为变了)
            out.append(Violation(
                rule=f"daikon:missing_var({inv.path})",
                severity=inv.severity, category=inv.category,
                evidence={"path": inv.path, "expected": inv.describe(),
                          "actual": "<missing in this run>"},
                confidence=0.9,
            ))
            continue
        v = obs[inv.path]
        if not _check_predicate(inv.predicate, v, inv.value):
            out.append(Violation(
                rule=f"daikon:{inv.predicate}({inv.path})",
                severity=inv.severity, category=inv.category,
                evidence={"path": inv.path,
                          "expected": f"{inv.predicate}={inv.value!r}",
                          "actual": v},
                confidence=0.9,
            ))
    return out


def _check_predicate(pred: str, actual: Any, expected: Any) -> bool:
    """predicate hold ? True = hold (no violation)."""
    if pred == "eq":
        return actual == expected
    if pred == "ne_zero":
        try: return actual != 0
        except: return True
    if pred == "gt_zero":
        try: return actual > 0
        except: return True
    if pred == "ge":
        try: return actual >= expected
        except: return True
    if pred == "le":
        try: return actual <= expected
        except: return True
    if pred == "is_true":
        return actual is True
    if pred == "is_false":
        return actual is False
    if pred == "in_set":
        return actual in (expected or [])
    return True   # 未知 predicate 不报违反


# ============================================================
# 导出
# ============================================================

def mine_from_happy_cases(happy_cases: list, k: int = 3) -> list[MinedInvariant]:
    """便捷入口：把若干个 happy TestCase 各跑 k 次,mine + filter。

    happy_cases 是 list[TestCase],典型只放 1 个 (smoke_iter 的 iter_happy
    或 smoke_finance 的 finance_happy_empty_data),跑 k 次。
    """
    from .runner import run_case
    runs: list[RunResult] = []
    for case in happy_cases:
        for _ in range(k):
            runs.append(run_case(case))
    if not runs:
        return []
    invs = mine_invariants(runs)
    return filter_useful(invs)


def invariants_to_dict(invariants: Iterable[MinedInvariant]) -> list[dict]:
    return [asdict(i) for i in invariants]


def filter_useful(invariants: list[MinedInvariant],
                  *,
                  max_per_path: int = 1,
                  exclude_paths: tuple[str, ...] = ()) -> list[MinedInvariant]:
    """过滤冗余 invariant: 同 path 太多 predicate 留最有信息的。

    eq 优先 (最强), 然后 gt_zero / ne_zero, 然后 ge/le 区间。
    """
    rank = {"eq": 0, "is_true": 1, "is_false": 1, "gt_zero": 2, "ne_zero": 3,
            "non_empty": 4, "in_set": 5, "ge": 6, "le": 6}
    excl = set(exclude_paths)
    by_path: dict[str, list[MinedInvariant]] = {}
    for inv in invariants:
        if inv.path in excl:
            continue
        by_path.setdefault(inv.path, []).append(inv)
    out: list[MinedInvariant] = []
    for path, lst in by_path.items():
        lst.sort(key=lambda x: rank.get(x.predicate, 9))
        out.extend(lst[:max_per_path])
    return out


if __name__ == "__main__":
    # demo: 跑 N 次 happy SUT 1, mine invariant, dump
    import sys
    sys.path.insert(0, ".")
    from auto_tester.runner import run_case
    from smoke_iter import cases as iter_cases

    happy = [c for c in iter_cases if "happy" in c.name][:1]
    if not happy:
        print("no happy case in smoke_iter")
        sys.exit(1)

    K = 3
    happy_results = []
    for i in range(K):
        rr = run_case(happy[0])
        happy_results.append(rr)
        print(f"  · run {i}: ok={rr.ok} n_replies={rr.trace.summary()['n_replies']}")

    inv = mine_invariants(happy_results)
    inv = filter_useful(inv)
    print(f"\nmined {len(inv)} invariants:")
    for i in inv[:30]:
        print(f"  · {i.describe()}  (support {i.support_n})")
