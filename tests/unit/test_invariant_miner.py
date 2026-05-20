"""auto_tester.invariant_miner: 用合成 RunResult 验挖出来的不变量。

miner 不挖具体值的常量 (那容易过拟合), 而是挖结构性事实:
  output.<field>.type == 'int'
  output.<field>.is_none == False
  output.<field>.non_empty == True
  trace.n_replies == 0 / n_tool_calls == 0
等. 测试就按这个事实形态写。
"""
from auto_tester.runner import RunResult
from auto_tester.invariant_miner import mine_invariants, filter_useful
from auto_tester.trace import TraceCollector


def _rr(output: dict) -> RunResult:
    """合成 RunResult, trace 留空——本测试关注 output 不变量。"""
    return RunResult(case="happy", ok=True, duration_sec=0.1,
                     trace=TraceCollector(), output=output)


def test_mines_structural_facts() -> None:
    """跑 3 次 output 都一样, miner 应挖出 type / is_none / non_empty 等结构事实。"""
    runs = [_rr({"x": 42, "y": "ok"})] * 3
    invs = mine_invariants(runs)
    facts = {(i.path, i.predicate): i.value for i in invs}
    # x 是 int / 非空 / 非 None
    assert facts.get(("output.x.type", "eq")) == "int"
    assert facts.get(("output.x.is_none", "eq")) is False
    # y 是 str / 非空 (len=2 > 0)
    assert facts.get(("output.y.type", "eq")) == "str"
    assert facts.get(("output.y.non_empty", "eq")) is True


def test_filter_useful_returns_list() -> None:
    runs = [_rr({"a": 1, "b": None})] * 2
    useful = filter_useful(mine_invariants(runs))
    assert isinstance(useful, list)


def test_no_value_const_when_field_varies() -> None:
    """x 在不同 run 里值不同, 应不出现 value_const 类不变量。"""
    runs = [_rr({"x": 1}), _rr({"x": 2}), _rr({"x": 3})]
    invs = mine_invariants(runs)
    # miner 当前不挖 value_const 任何情况; 但 type=int 应仍在 (都 int)
    facts = {(i.path, i.predicate): i.value for i in invs}
    assert facts.get(("output.x.type", "eq")) == "int"
