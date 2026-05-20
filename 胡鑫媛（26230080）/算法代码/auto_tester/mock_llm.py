"""LLM mock for ag2 ConversableAgent —— 按 agent.name 派发固定回复序列。

不真调 OpenAI。patch `ConversableAgent.generate_oai_reply`，让 SUT 在确定的对话
脚本下跑，便于：
- 复现性：同一 case 多次跑 trace 一致，metamorphic / mutation 测试可比对
- 故障注入：mock 故意输出非法 JSON args / 跳过 function_call / 重复死循环 reply，
  触发 bugs_suspected 里 app-llm-fallback 类故障

用法:
    replies = {
        "planner":    [{"content": None, "function_call": {"name": "write_settled_plan",
                                                            "arguments": '{"the_plan": "1. ..."}'}}],
        "programmer": ["```python\\nprint('hi')\\n```"] * 30,
        "reviewer":   ["LGTM"] * 30,
    }
    with mock_llm(replies, fallback="(no more responses)"):
        sut.run()

每个 agent 的 reply 序列耗尽后取 fallback。需要把序列设得足够长以覆盖循环。
"""
from __future__ import annotations

import contextlib
import time as _time
from typing import Any

from .trace import Event, push_event


def _emit_trace_events(agent_name: str, sender: Any, reply: Any) -> None:
    """mock 替换了 ConversableAgent.generate_oai_reply，OpenInference 的 AGENT span
    就不会产生。手动 push 等价 Event 到当前活跃 TraceCollector，让 oracle / coverage
    在 mock 模式下也能看到 reply / tool_call 数据（否则 trace_summary 全 0）。"""
    sender_name = getattr(sender, "name", "?") if sender is not None else "?"
    ts = _time.time()
    if isinstance(reply, dict):
        content = reply.get("content")
        function_call = reply.get("function_call")
    else:
        content = reply if isinstance(reply, str) else None
        function_call = None
    push_event(Event(ts=ts, kind="reply", data={
        "from_": agent_name,
        "to": sender_name,
        "content_len": len(str(content or "")),
        "has_function_call": function_call is not None,
        "function_call": function_call,
        "_source": "mock_llm",
    }))
    if function_call:
        push_event(Event(ts=ts, kind="tool_call", data={
            "func": function_call.get("name", "?"),
            "args": function_call.get("arguments"),
            "args_parseable": isinstance(function_call.get("arguments"), str),
            "_source": "mock_llm",
        }))


@contextlib.contextmanager
def mock_llm(replies: dict, fallback: Any = "OK"):
    """patch `ConversableAgent.generate_oai_reply` + 异步版。

    replies 的 value 可以是:
        - str            -> 该轮回复 content
        - dict           -> 完整 reply（如 {"content": None, "function_call": {...}}）
        - callable       -> 收 messages → 返回 reply（按需动态决定）
    """
    import autogen

    iters = {name: iter(seq) for name, seq in replies.items()}
    counters = {name: 0 for name in replies}

    def _next(name: str, messages):
        counters[name] = counters.get(name, 0) + 1
        try:
            r = next(iters[name])
        except (KeyError, StopIteration):
            r = fallback
        if callable(r):
            try:
                return r(messages)
            except Exception as e:
                return f"<mock callable error: {e}>"
        return r

    def _mock_reply(self, messages=None, sender=None, config=None, **kw):
        name = getattr(self, "name", "?")
        if name not in replies:
            # 不在 replies 里的 agent（典型如 user_proxy）—— 返回 (False, None)
            # 让 ag2 继续走 reply chain 的下一个：generate_function_call_reply /
            # check_termination_and_human_reply 等，保留 user_proxy 的 function 执行能力
            return False, None
        reply = _next(name, messages or [])
        _emit_trace_events(name, sender, reply)
        return True, reply

    async def _mock_areply(self, messages=None, sender=None, config=None, **kw):
        name = getattr(self, "name", "?")
        if name not in replies:
            return False, None
        reply = _next(name, messages or [])
        _emit_trace_events(name, sender, reply)
        return True, reply

    orig_sync = autogen.ConversableAgent.generate_oai_reply
    orig_async = autogen.ConversableAgent.a_generate_oai_reply
    autogen.ConversableAgent.generate_oai_reply = _mock_reply
    autogen.ConversableAgent.a_generate_oai_reply = _mock_areply
    try:
        yield counters    # 让调用方能看每个 agent 实际被调几次
    finally:
        autogen.ConversableAgent.generate_oai_reply = orig_sync
        autogen.ConversableAgent.a_generate_oai_reply = orig_async
