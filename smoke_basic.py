"""v0.2a smoke test —— 验证 trace → runner → oracle → pipeline 流通。

不跑真实 SUT（IterativeCoding 的 LLM mock 留 v0.2b）。
跑 3 个 case：
  1. happy_path  —— 两 agent + tool 成功，应该 0 violation
  2. tool_error  —— tool 抛异常，应触发 `no_silent_error`
  3. bad_args    —— LLM 输出非法 JSON args，应触发 `tool_args_parseable`

跑完打印 report 摘要。
"""
import json

import autogen
from auto_tester.runner import TestCase
from auto_tester.pipeline import run_pipeline


def safe_tool(x: int) -> int:
    return x * 2


def buggy_tool(x: int) -> int:
    raise ValueError(f"x={x} not allowed")


def _build_agents(reply_func):
    """每次构造新 agent，避免 trace 串扰。"""
    a = autogen.ConversableAgent(name="alice", llm_config=False, human_input_mode="NEVER",
                                 function_map={"safe_tool": safe_tool, "buggy_tool": buggy_tool},
                                 max_consecutive_auto_reply=2)
    b = autogen.ConversableAgent(name="bob", llm_config=False, human_input_mode="NEVER",
                                 function_map={"safe_tool": safe_tool, "buggy_tool": buggy_tool},
                                 max_consecutive_auto_reply=2)
    a.register_reply([autogen.Agent, None], reply_func=reply_func("alice"), position=0)
    b.register_reply([autogen.Agent, None], reply_func=reply_func("bob"), position=0)
    return a, b


def _case_happy():
    state = {"n": 0}
    def replies(who):
        def _r(*_a, **_kw):
            state["n"] += 1
            if who == "alice" and state["n"] == 1:
                return True, {"content": None,
                              "function_call": {"name": "safe_tool", "arguments": '{"x": 5}'}}
            return True, f"{who.upper()}: done"
        return _r
    a, b = _build_agents(replies)
    a.initiate_chat(b, message="hi", max_turns=2)


def _case_tool_error():
    # 走 chat 暖个场，然后显式 execute buggy_tool 模拟"function_call 实际被执行"
    def replies(who):
        return lambda *_a, **_kw: (True, f"{who.upper()}: ok")
    a, _ = _build_agents(replies)
    a.execute_function({"name": "buggy_tool", "arguments": '{"x": -1}'})


def _case_bad_args():
    # 非法 JSON args —— ag2 execute_function 内部会 json.loads，挂之前先记 tool_call span
    def replies(who):
        return lambda *_a, **_kw: (True, f"{who.upper()}: ok")
    a, _ = _build_agents(replies)
    try:
        a.execute_function({"name": "safe_tool", "arguments": '{"x": 5'})  # 缺右括号
    except Exception:
        pass


cases = [
    TestCase(name="happy_path",  entry=_case_happy),
    TestCase(name="tool_error",  entry=_case_tool_error),
    TestCase(name="bad_args",    entry=_case_bad_args),
]

if __name__ == "__main__":
    report = run_pipeline(cases, out_dir="runs/v02a_smoke")
    print("\n" + "=" * 60)
    print("PIPELINE REPORT SUMMARY")
    print("=" * 60)
    print(f"cases: {report['n_cases']} | violations: {report['n_violations']} "
          f"| score: {report['aggregate_score']}")
    for cn_v in report["violations"]:
        print(f"  · {cn_v['case']:12} · {cn_v['rule']:25} ({cn_v['severity']}/{cn_v['category']}) "
              f"— {json.dumps(cn_v['evidence'], ensure_ascii=False)}")
    print()
    print(f"full reports written to runs/v02a_smoke/{{report.json, report.md}}")
