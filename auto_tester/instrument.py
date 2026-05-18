"""无侵入收集 AutoGen 运行 trace。

通过 monkey-patch 三个关键 hook 点：
    1. ConversableAgent.generate_reply  -> 谁说了什么
    2. GroupChat.select_speaker         -> speaker 转移
    3. ConversableAgent.execute_function -> 工具调用与参数

用法:
    with Tracer() as tr:
        user_proxy.initiate_chat(...)
    tr.events       # 时序事件列表
    tr.summary()    # 聚合视图，供 coverage / diagnoser 用
"""
from __future__ import annotations

import time
import json
import traceback
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class Event:
    ts: float
    kind: str           # "reply" | "speaker" | "tool_call" | "tool_result" | "exception"
    agent: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class Tracer:
    events: list[Event] = field(default_factory=list)
    _patches: list[tuple] = field(default_factory=list, repr=False)

    def record(self, kind: str, agent: str = "", **data: Any) -> None:
        self.events.append(Event(ts=time.time(), kind=kind, agent=agent, data=data))

    def __enter__(self) -> "Tracer":
        self._install()
        return self

    def __exit__(self, exc_type, exc_val, tb):
        if exc_type is not None:
            self.record("exception", data={
                "type": exc_type.__name__,
                "msg": str(exc_val),
                "tb": "".join(traceback.format_tb(tb))[-2000:],
            })
        self._uninstall()
        return False

    def _install(self) -> None:
        import autogen
        from autogen import ConversableAgent, GroupChat

        orig_reply = ConversableAgent.generate_reply
        def _reply(self_a, *a, **kw):
            out = orig_reply(self_a, *a, **kw)
            content = out if isinstance(out, str) else (out.get("content") if isinstance(out, dict) else None)
            tracer.record("reply", agent=getattr(self_a, "name", "?"),
                          content_len=len(content or ""),
                          has_function_call=isinstance(out, dict) and "function_call" in out)
            return out
        self._patch(ConversableAgent, "generate_reply", _reply, orig_reply)

        orig_select = GroupChat.select_speaker
        def _select(self_g, last_speaker, selector):
            nxt = orig_select(self_g, last_speaker, selector)
            tracer.record("speaker",
                          agent=getattr(nxt, "name", "?"),
                          from_=getattr(last_speaker, "name", "?"))
            return nxt
        self._patch(GroupChat, "select_speaker", _select, orig_select)

        orig_exec = ConversableAgent.execute_function
        def _exec(self_a, func_call, **kw):
            name = func_call.get("name", "?") if isinstance(func_call, dict) else "?"
            args = func_call.get("arguments") if isinstance(func_call, dict) else None
            tracer.record("tool_call", agent=getattr(self_a, "name", "?"),
                          func=name, args_preview=str(args)[:200])
            try:
                result = orig_exec(self_a, func_call, **kw)
                tracer.record("tool_result", agent=getattr(self_a, "name", "?"),
                              func=name, ok=True,
                              result_preview=str(result)[:200])
                return result
            except Exception as e:
                tracer.record("tool_result", agent=getattr(self_a, "name", "?"),
                              func=name, ok=False, err=str(e))
                raise
        self._patch(ConversableAgent, "execute_function", _exec, orig_exec)

        # 暴露给闭包
        global tracer
        tracer = self

    def _patch(self, cls, attr, new, orig):
        setattr(cls, attr, new)
        self._patches.append((cls, attr, orig))

    def _uninstall(self) -> None:
        for cls, attr, orig in self._patches:
            setattr(cls, attr, orig)
        self._patches.clear()

    def summary(self) -> dict:
        speakers = [e for e in self.events if e.kind == "speaker"]
        replies = [e for e in self.events if e.kind == "reply"]
        tools = [e for e in self.events if e.kind == "tool_call"]
        excs = [e for e in self.events if e.kind == "exception"]

        transitions = Counter((e.data.get("from_"), e.agent) for e in speakers)
        agent_replies = Counter(e.agent for e in replies)
        tool_funcs = Counter(e.data.get("func") for e in tools)

        return {
            "n_events": len(self.events),
            "n_replies": len(replies),
            "n_tool_calls": len(tools),
            "n_exceptions": len(excs),
            "speaker_transitions": dict(transitions),
            "replies_per_agent": dict(agent_replies),
            "tool_funcs": dict(tool_funcs),
            "exceptions": [e.data for e in excs],
        }

    def dump(self, path: str) -> None:
        with open(path, "w") as f:
            json.dump({"events": [asdict(e) for e in self.events],
                       "summary": self.summary()}, f, ensure_ascii=False, indent=2)
