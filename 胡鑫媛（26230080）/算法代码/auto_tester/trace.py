"""采集多智能体 trace —— 用 openinference-instrumentation-autogen + OTel。

PoC 已验证 OpenInference 给到 4/5 关键信号（reply.content / speaker / tool 函数名 /
tool 参数），剩 tool 异常需从 output.value 的 [false, ...] 模式自己解析。

用法:
    with TraceCollector() as tc:
        run_sut(...)
    tc.events     # 归一化 Event 流
    tc.summary()  # 聚合视图供 oracle / coverage 用

设计:
- AutogenInstrumentor.instrument() 全局只调一次（懒加载 + 标记）
- 每次 with 创建新 InMemorySpanExporter，避免跨 case 串扰
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any

from openinference.instrumentation.autogen import AutogenInstrumentor
from opentelemetry import trace as otel_trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


_PROVIDER = None
_EXPORTER = None
_INSTRUMENTED = False
_CURRENT_TC: "TraceCollector | None" = None     # mock_llm / 其他 mock 层用 push_event 推 event 时用


def push_event(event: "Event") -> None:
    """对外 API：让 mock_llm 等替换层在 OpenInference hook 链被覆盖时，
    手动把 reply / tool_call 事件推进当前活跃 TraceCollector。

    背景：mock_llm patch `ConversableAgent.generate_oai_reply` 整个换掉，
    OpenInference 的 AGENT span 不再产生 → TraceCollector._normalize 收到 0 span。
    解决：mock_llm 在替换 reply 时直接 push 一条等价 Event。
    """
    if _CURRENT_TC is not None:
        _CURRENT_TC.events.append(event)


def _ensure_setup() -> None:
    """OTel 全局 provider 只能 set 一次；instrumentor 也是。所以共享 + clear。"""
    global _PROVIDER, _EXPORTER, _INSTRUMENTED
    if _PROVIDER is None:
        _EXPORTER = InMemorySpanExporter()
        _PROVIDER = TracerProvider()
        _PROVIDER.add_span_processor(SimpleSpanProcessor(_EXPORTER))
        otel_trace.set_tracer_provider(_PROVIDER)
    if not _INSTRUMENTED:
        AutogenInstrumentor().instrument()
        _INSTRUMENTED = True


@dataclass
class Event:
    """归一化事件。原始 OTel span 太啰嗦，oracle/coverage 用这个就够。"""
    ts: float
    kind: str           # "reply" | "tool_call" | "tool_result" | "exception"
    data: dict = field(default_factory=dict)


@dataclass
class TraceCollector:
    """OTel span → Event 流。一次 with 一次 case，互不影响。"""
    events: list = field(default_factory=list)
    spans_raw: list = field(default_factory=list, repr=False)  # 留底供调试
    _exporter: Any = field(default=None, repr=False)
    _provider: Any = field(default=None, repr=False)

    def __enter__(self) -> "TraceCollector":
        global _CURRENT_TC
        _ensure_setup()
        _EXPORTER.clear()  # 清前一个 case 的 span
        _CURRENT_TC = self
        return self

    def __exit__(self, exc_type, exc_val, tb):
        global _CURRENT_TC
        if exc_type is not None:
            self.events.append(Event(
                ts=time.time(), kind="exception",
                data={"type": exc_type.__name__, "msg": str(exc_val), "where": "run"},
            ))
        self._normalize()
        _CURRENT_TC = None
        return False  # 让异常往外抛，runner 自己决定要不要吞

    def _normalize(self) -> None:
        self.spans_raw = list(_EXPORTER.get_finished_spans())
        for s in sorted(self.spans_raw, key=lambda x: x.start_time):
            attrs = dict(s.attributes or {})
            kind = attrs.get("openinference.span.kind", "")
            if kind == "AGENT" and s.name == "ConversableAgent":
                self._emit_agent(s, attrs)
            elif kind == "TOOL":
                self._emit_tool(s, attrs)

    def _emit_agent(self, span, attrs: dict) -> None:
        # input.value: JSON list of messages, 最后一条的 name 是这次"发起方"
        # output.value: 本 agent 的回复（str 或 {content, function_call} JSON）
        try:
            input_msgs = json.loads(attrs.get("input.value", "[]"))
        except Exception:
            input_msgs = []
        out_raw = attrs.get("output.value", "")
        try:
            output = json.loads(out_raw) if out_raw and out_raw[0] in '{[' else out_raw
        except Exception:
            output = out_raw

        from_agent = input_msgs[-1].get("name", "?") if input_msgs else "?"
        if isinstance(output, dict):
            content = output.get("content")
            function_call = output.get("function_call")
        else:
            content = output if isinstance(output, str) else None
            function_call = None
        # 去掉 json 字符串两边的引号
        if isinstance(content, str) and len(content) >= 2 and content[0] == content[-1] == '"':
            content = content[1:-1]
        self.events.append(Event(
            ts=span.start_time / 1e9, kind="reply",
            data={
                "from_": from_agent,
                "content_len": len(str(content or "")),
                "has_function_call": function_call is not None,
                "function_call": function_call,
            },
        ))

    @staticmethod
    def _parse_double_json(raw: str) -> Any:
        """OpenInference 的 tool args 双重 JSON 编码：'"{\\"x\\": 5}"' → {"x": 5}。
        单层编码也兼容。返回 {"_raw_unparseable": raw} 表示真正解析失败。"""
        if not raw:
            return {}
        try:
            first = json.loads(raw)
        except Exception:
            return {"_raw_unparseable": raw}
        if isinstance(first, dict):
            return first       # 单层编码
        if isinstance(first, str):
            try:
                return json.loads(first)
            except Exception:
                return {"_raw_unparseable": raw}
        return {"_raw_unparseable": raw}

    def _emit_tool(self, span, attrs: dict) -> None:
        name = attrs.get("tool.name") or attrs.get("tool_call.function.name") or "?"
        raw_args = attrs.get("tool_call.function.arguments", "")
        # OpenInference 给 args 用双重 JSON 编码：外层是 JSON-string，内层是真正的参数 dict-JSON
        # 例 raw_args = '"{\\"x\\": -1}"' → loads 一次得到 '{"x": -1}' → 再 loads 得到 {"x": -1}
        args_obj: Any = self._parse_double_json(raw_args)

        self.events.append(Event(
            ts=span.start_time / 1e9, kind="tool_call",
            data={"func": name, "args": args_obj, "args_parseable": "_raw_unparseable" not in (args_obj or {})},
        ))
        # output.value 形如 '[false, {"content": "Error: ..."}]' 或 '[true, ...]'
        ok, err = True, None
        try:
            out = json.loads(attrs.get("output.value", "null"))
            if isinstance(out, list) and len(out) >= 1 and out[0] is False:
                ok = False
                if len(out) >= 2 and isinstance(out[1], dict):
                    err = out[1].get("content", "?")
        except Exception:
            pass
        self.events.append(Event(
            ts=span.end_time / 1e9, kind="tool_result",
            data={"func": name, "ok": ok, "err": err},
        ))

    def summary(self) -> dict:
        from collections import Counter
        replies = [e for e in self.events if e.kind == "reply"]
        tools = [e for e in self.events if e.kind == "tool_call"]
        tool_results = [e for e in self.events if e.kind == "tool_result"]
        excs = [e for e in self.events if e.kind == "exception"]
        speakers = [r.data.get("from_") for r in replies]
        transitions = Counter((speakers[i], speakers[i+1]) for i in range(len(speakers)-1)
                              if speakers[i] != speakers[i+1])
        return {
            "n_events": len(self.events),
            "n_replies": len(replies),
            "n_tool_calls": len(tools),
            "n_tool_errors": sum(1 for r in tool_results if not r.data.get("ok", True)),
            "n_exceptions": len(excs),
            # JSON-safe：tuple → list；coverage.feed 也要按这个格式吃
            "speaker_transitions": [
                {"from": fr, "to": to, "count": n} for (fr, to), n in transitions.items()
            ],
            "replies_per_agent": dict(Counter(speakers)),
            "tool_funcs": dict(Counter(t.data.get("func") for t in tools)),
            "exceptions": [e.data for e in excs],
        }

    def dump(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"events": [asdict(e) for e in self.events],
                       "summary": self.summary()}, f, ensure_ascii=False, indent=2)
