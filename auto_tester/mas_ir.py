"""MAS-IR · 编译原理 multi-pass 静态分析（v0.5 step 6）。

灵感：编译器多 pass 静态分析思路 —— 把 Python 源码先抽到自定义 IR，再多 pass 重写/分析。
我们对 AutoGen SUT 做同样的事——AST 抽出 agent / llm_config / tool / chat
五类 declaration node + 边，然后多 pass 产 StaticDiagnostic。

为啥不是 LLM 抽 spec：spec_agent (FLARE §3.2) 把整份 SUT 塞 V4-Pro 让 LLM
猜，结果有 hallucination 风险且贵；MAS-IR 走 ast.parse 全程 deterministic，
和 LLM-side 互补（spec_agent 提取行为 spec，MAS-IR 提取结构 spec）。

最终交付里的角色：
  - 报告"编译原理"章节的主要落地
  - 静态 oracle 第 N source：抓 F-08/F-09 (missing max_consecutive_auto_reply)、
    I-10 (blocking input in select_speaker)、F-03 候选 (output schema 字段缺)
  - Daikon-lite (step 7) / PBT generator (step 8) 都基于这个 IR 工作

实现：单文件，5 类 Node + Builder + 3 个 Pass。
"""
from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterable


# ============================================================
# IR Node 定义
# ============================================================

@dataclass
class Location:
    """源码位置——用于 diagnostic 报错指向。"""
    file: str
    line: int
    col: int = 0

    def __str__(self) -> str:
        return f"{self.file}:{self.line}"


@dataclass
class LLMConfigNode:
    """`llm_config={...}` 一个声明。

    binding_name 是 Python 变量名（如 self.gpt_config / module-level llm_config）；
    匿名 dict literal 用 `<inline@file:line>` 占位。"""
    binding_name: str
    loc: Location
    config_list: list[dict] = field(default_factory=list)   # [{model, api_key, base_url, ...}, ...]
    extras: dict = field(default_factory=dict)              # temperature / seed / timeout / functions / etc.

    @property
    def declared_functions(self) -> list[str]:
        """llm_config["functions"] 里声明的 function name 列表（OpenAI legacy schema）。"""
        funcs = self.extras.get("functions") or []
        return [f.get("name") for f in funcs if isinstance(f, dict) and "name" in f]


@dataclass
class AgentNode:
    """`autogen.*Agent(name=..., llm_config=...)` 一个构造。"""
    name: str                              # AutoGen 内的 agent name (kwarg `name=`)
    kind: str                              # 'AssistantAgent' / 'UserProxyAgent' / 'ConversableAgent' / 'GroupChatManager'
    loc: Location
    var_binding: str | None = None         # 'self.user_proxy' / 'planner' / None (匿名)——initiate_chat 引用的是这个
    llm_config_ref: str | None = None      # 引用的 LLMConfigNode.binding_name；None 表示 no llm_config (像 UserProxy)
    system_message: str | None = None
    human_input_mode: str | None = None    # 'NEVER' / 'TERMINATE' / 'ALWAYS' / None
    max_consecutive_auto_reply: int | None = None
    code_execution_config: Any = None      # dict | False | None
    function_map_keys: list[str] = field(default_factory=list)   # 注册到 function_map 的 key 名

    @property
    def aliases(self) -> set[str]:
        """所有可能被引用的名字：kwarg name + var_binding 的 last segment。"""
        out = {self.name}
        if self.var_binding:
            out.add(self.var_binding.split(".")[-1])
            out.add(self.var_binding)
        return out


@dataclass
class ToolFunctionNode:
    """SUT 内定义的 tool function (Python def)。register_function 时 caller 引用此名。"""
    name: str
    loc: Location
    params: list[str] = field(default_factory=list)
    has_return: bool = False


@dataclass
class RegisterCallNode:
    """`some_agent.register_function(function_map={"name": fn})` 或
    `register_function(fn, caller=A, executor=B, name=..., description=...)` 一次调用。

    executor_agent: 真正执行 fn 的 agent name（typically user_proxy）
    declarer_agent: 在 llm_config.functions 里声明 fn schema 的 agent name
    fn_name:       tool 函数名"""
    fn_name: str
    loc: Location
    executor_agent: str | None = None
    declarer_agent: str | None = None


@dataclass
class ChatInitNode:
    """`X.initiate_chat(recipient=Y, message=...)` 一次调用——agent 间通信边。"""
    initiator: str
    recipient: str
    loc: Location


@dataclass
class GroupChatNode:
    """`autogen.GroupChat(agents=[a, b, c], speaker_selection_method=...)` 一个构造。"""
    loc: Location
    member_agents: list[str] = field(default_factory=list)
    speaker_selection_method: str | None = None    # 'round_robin' / 'auto' / 'manual' / callable


@dataclass
class MASModule:
    """整份 SUT 抽出的 IR——多个文件的 node 聚合，跨文件引用按 name 解析。"""
    sut_root: str
    files_scanned: list[str] = field(default_factory=list)
    agents: list[AgentNode] = field(default_factory=list)
    llm_configs: list[LLMConfigNode] = field(default_factory=list)
    tool_functions: list[ToolFunctionNode] = field(default_factory=list)
    register_calls: list[RegisterCallNode] = field(default_factory=list)
    chat_inits: list[ChatInitNode] = field(default_factory=list)
    group_chats: list[GroupChatNode] = field(default_factory=list)

    def agent_by_name(self, name: str) -> AgentNode | None:
        for a in self.agents:
            if a.name == name:
                return a
        return None

    def llm_config_by_binding(self, binding: str) -> LLMConfigNode | None:
        for c in self.llm_configs:
            if c.binding_name == binding:
                return c
        return None


@dataclass
class StaticDiagnostic:
    """一条静态分析结论——后续被 oracle 当 source。"""
    rule: str           # 'missing_max_consecutive_auto_reply' / 'blocking_input_in_speaker_selector' / ...
    severity: str       # 'H' / 'M' / 'L'
    loc: Location
    message: str
    bug_id_hint: str | None = None   # 关联到 bugs_suspected.md 的 ID（如 'F-08'）；只是 hint 不强制
    evidence: dict = field(default_factory=dict)


# ============================================================
# Pass 1 · AST → IR Builder
# ============================================================

_AGENT_CLASSES = {"AssistantAgent", "UserProxyAgent", "ConversableAgent",
                  "GroupChatManager", "GPTAssistantAgent"}
_BLOCKING_INPUT_FUNCS = {"input"}        # builtins.input
_SPEAKER_SELECTOR_NAMES = {"select_speaker", "speaker_selection_method", "_select_speaker"}


def _str_value(node: ast.AST) -> str | None:
    """从 AST 节点抽字符串字面量；非字面量返 None。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _int_value(node: ast.AST) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return node.value
    return None


def _name_of(node: ast.AST) -> str | None:
    """从 AST 节点提一个可引用的 name：
    - Name(x) → 'x'
    - Attribute(self.x) → 'self.x'
    - Attribute(self.gpt_config) → 'self.gpt_config'
    """
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _name_of(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return None


def _resolve_class_name(call_func: ast.AST) -> str | None:
    """提 call 的目标类名：
    - autogen.AssistantAgent(...) → 'AssistantAgent'
    - AssistantAgent(...)         → 'AssistantAgent'
    - ag.GroupChat(...)           → 'GroupChat'"""
    if isinstance(call_func, ast.Attribute):
        return call_func.attr
    if isinstance(call_func, ast.Name):
        return call_func.id
    return None


def _dict_to_simple(node: ast.Dict) -> dict:
    """把 ast.Dict 转成 Python dict（best-effort，看不懂的 value 用 '<expr>' 占位）。"""
    out: dict = {}
    for k, v in zip(node.keys, node.values):
        key = _str_value(k) if k is not None else None
        if key is None:
            continue
        if isinstance(v, ast.Constant):
            out[key] = v.value
        elif isinstance(v, ast.Dict):
            out[key] = _dict_to_simple(v)
        elif isinstance(v, (ast.List, ast.Tuple)):
            out[key] = [_dict_to_simple(e) if isinstance(e, ast.Dict)
                        else (e.value if isinstance(e, ast.Constant) else f"<{type(e).__name__}>")
                        for e in v.elts]
        else:
            out[key] = f"<{type(e := v).__name__}>"
    return out


class _MASIRBuilder(ast.NodeVisitor):
    """单文件 AST → 局部 IR 节点列表，最后 Builder 把多文件聚合。"""

    def __init__(self, module: MASModule, current_file: str):
        self.module = module
        self.file = current_file
        self._current_func_blocking_inputs: list[Location] = []
        self._in_speaker_selector_func: bool = False

    # ----- agent / llm_config / groupchat ----------------------------------

    def visit_Assign(self, node: ast.Assign) -> None:
        # 抽 `self.gpt_config = {...}` / `llm_config = {...}` 这种 binding
        if len(node.targets) == 1 and isinstance(node.value, ast.Dict):
            target_name = _name_of(node.targets[0])
            d = _dict_to_simple(node.value)
            if target_name and ("config_list" in d or "model" in d):
                cfg = LLMConfigNode(
                    binding_name=target_name,
                    loc=Location(self.file, node.lineno, node.col_offset),
                    config_list=d.get("config_list") if isinstance(d.get("config_list"), list) else [],
                    extras={k: v for k, v in d.items() if k != "config_list"},
                )
                self.module.llm_configs.append(cfg)
        # 抽 `self.user_proxy = autogen.UserProxyAgent(...)` 的 var binding,
        # 让 visit_Call 产 AgentNode 后回头补 var_binding 字段
        target_name = (_name_of(node.targets[0])
                       if len(node.targets) == 1 else None)
        if target_name and isinstance(node.value, ast.Call):
            cls = _resolve_class_name(node.value.func)
            if cls in _AGENT_CLASSES:
                pre_count = len(self.module.agents)
                self.generic_visit(node)
                # visit_Call 应该已经 append 了新 AgentNode 在末尾
                if len(self.module.agents) > pre_count:
                    self.module.agents[-1].var_binding = target_name
                return
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        cls = _resolve_class_name(node.func)
        loc = Location(self.file, node.lineno, node.col_offset)

        if cls in _AGENT_CLASSES:
            self._handle_agent_call(node, cls, loc)
        elif cls == "GroupChat":
            self._handle_groupchat_call(node, loc)
        elif cls == "register_function":
            self._handle_register_function(node, loc)
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "initiate_chat":
            self._handle_initiate_chat(node, loc)
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "register_function":
            # bound method form: agent.register_function(...)
            self._handle_register_function(node, loc, caller_name=_name_of(node.func.value))
        elif isinstance(node.func, ast.Name) and node.func.id == "input":
            # 抓 input() 调用，可能是 I-10 blocking input
            if self._in_speaker_selector_func:
                self._current_func_blocking_inputs.append(loc)

        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # 记录 tool function 候选（最后由 register_function 决定哪些真是 tool）
        self.module.tool_functions.append(ToolFunctionNode(
            name=node.name,
            loc=Location(self.file, node.lineno, node.col_offset),
            params=[arg.arg for arg in node.args.args],
            has_return=any(isinstance(n, ast.Return) and n.value is not None
                           for n in ast.walk(node)),
        ))

        # 进 speaker selector 函数时,开始抓 input() 调用
        prev_flag = self._in_speaker_selector_func
        prev_inputs = self._current_func_blocking_inputs
        if node.name in _SPEAKER_SELECTOR_NAMES:
            self._in_speaker_selector_func = True
            self._current_func_blocking_inputs = []
        try:
            self.generic_visit(node)
        finally:
            if self._in_speaker_selector_func and self._current_func_blocking_inputs:
                # 记录在 module 的隐藏 attr 上,passes 阶段读
                blocking = getattr(self.module, "_blocking_inputs_in_selectors", [])
                blocking.extend([(node.name, loc) for loc in self._current_func_blocking_inputs])
                setattr(self.module, "_blocking_inputs_in_selectors", blocking)
            self._in_speaker_selector_func = prev_flag
            self._current_func_blocking_inputs = prev_inputs

    def _handle_agent_call(self, node: ast.Call, cls: str, loc: Location) -> None:
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        name = _str_value(kwargs.get("name")) or f"<anon@{loc}>"

        llm_cfg_ref = None
        if "llm_config" in kwargs:
            val = kwargs["llm_config"]
            if isinstance(val, ast.Dict):
                # inline dict literal——抽成 LLMConfigNode 用 inline binding name
                binding = f"<inline@{loc}>"
                d = _dict_to_simple(val)
                self.module.llm_configs.append(LLMConfigNode(
                    binding_name=binding,
                    loc=loc,
                    config_list=d.get("config_list") if isinstance(d.get("config_list"), list) else [],
                    extras={k: v for k, v in d.items() if k != "config_list"},
                ))
                llm_cfg_ref = binding
            else:
                llm_cfg_ref = _name_of(val)

        agent = AgentNode(
            name=name,
            kind=cls,
            loc=loc,
            llm_config_ref=llm_cfg_ref,
            system_message=_str_value(kwargs.get("system_message")),
            human_input_mode=_str_value(kwargs.get("human_input_mode")),
            max_consecutive_auto_reply=_int_value(kwargs.get("max_consecutive_auto_reply")),
            code_execution_config=(
                False if isinstance(kwargs.get("code_execution_config"), ast.Constant)
                       and kwargs["code_execution_config"].value is False
                else _dict_to_simple(kwargs["code_execution_config"])
                       if isinstance(kwargs.get("code_execution_config"), ast.Dict)
                else None
            ),
            function_map_keys=(
                list(_dict_to_simple(kwargs["function_map"]).keys())
                if isinstance(kwargs.get("function_map"), ast.Dict) else []
            ),
        )
        self.module.agents.append(agent)

    def _handle_groupchat_call(self, node: ast.Call, loc: Location) -> None:
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        members: list[str] = []
        if isinstance(kwargs.get("agents"), (ast.List, ast.Tuple)):
            for elt in kwargs["agents"].elts:
                n = _name_of(elt)
                if n:
                    members.append(n)
        gc = GroupChatNode(
            loc=loc,
            member_agents=members,
            speaker_selection_method=_str_value(kwargs.get("speaker_selection_method"))
                                     or (_name_of(kwargs["speaker_selection_method"])
                                         if "speaker_selection_method" in kwargs else None),
        )
        self.module.group_chats.append(gc)

    def _handle_register_function(self, node: ast.Call, loc: Location,
                                   caller_name: str | None = None) -> None:
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        fn_name = _str_value(kwargs.get("name"))
        # caller= / executor= 也可能存在
        executor = _name_of(kwargs.get("executor")) or caller_name
        declarer = _name_of(kwargs.get("caller"))
        if not fn_name and node.args:
            # 位置参数形式：register_function(fn, ...)
            fn_name = _name_of(node.args[0])
        if fn_name:
            self.module.register_calls.append(RegisterCallNode(
                fn_name=fn_name,
                loc=loc,
                executor_agent=executor,
                declarer_agent=declarer,
            ))

    def _handle_initiate_chat(self, node: ast.Call, loc: Location) -> None:
        if not isinstance(node.func, ast.Attribute):
            return
        initiator = _name_of(node.func.value)
        kwargs = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        recipient = _name_of(kwargs.get("recipient")) if "recipient" in kwargs else (
            _name_of(node.args[0]) if node.args else None)
        if initiator and recipient:
            self.module.chat_inits.append(ChatInitNode(
                initiator=initiator, recipient=recipient, loc=loc))


def build_mas_ir(sut_root: str | Path,
                 *,
                 include_glob: tuple[str, ...] = ("*.py",),
                 exclude_dirs: tuple[str, ...] = ("__pycache__", ".git", "node_modules",
                                                   "tests", "test", ".venv", "venv",
                                                   "build", "dist")) -> MASModule:
    """扫 SUT 目录所有 .py → ast.parse → 走 _MASIRBuilder → 聚合 MASModule。"""
    root = Path(sut_root)
    module = MASModule(sut_root=str(root))
    for pat in include_glob:
        for p in sorted(root.rglob(pat)):
            if any(d in p.parts for d in exclude_dirs):
                continue
            if any(part.startswith(".") and len(part) > 1 for part in p.parts):
                continue
            if p.name.endswith(":Zone.Identifier"):
                continue
            try:
                src = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            try:
                tree = ast.parse(src, filename=str(p))
            except SyntaxError:
                continue
            rel = str(p.relative_to(root))
            module.files_scanned.append(rel)
            _MASIRBuilder(module, rel).visit(tree)
    return module


# ============================================================
# Pass 2-4 · IR → StaticDiagnostic
# ============================================================

def pass_lint_missing_safety_config(module: MASModule) -> list[StaticDiagnostic]:
    """Pass · 编译原理"missing required attr" 类 lint.

    规则:
    - LLM-backed agent (AssistantAgent / ConversableAgent w/ llm_config) 没设
      max_consecutive_auto_reply → 框架默认能跑无限轮，跨版本不稳定。F-08/F-09 类。
    - UserProxyAgent 没设 is_termination_msg AND 没设 max_consecutive_auto_reply
      → 同上 (F-08)。我们的 AST 看不到 is_termination_msg dict-arg 时,只能给警告。
    """
    out: list[StaticDiagnostic] = []
    for a in module.agents:
        is_llm_backed = a.kind in ("AssistantAgent", "ConversableAgent") and a.llm_config_ref
        is_user_proxy = a.kind == "UserProxyAgent"
        if (is_llm_backed or is_user_proxy) and a.max_consecutive_auto_reply is None:
            out.append(StaticDiagnostic(
                rule="missing_max_consecutive_auto_reply",
                severity="M",
                loc=a.loc,
                message=(f"{a.kind} '{a.name}' 没设 max_consecutive_auto_reply,"
                         f"会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。"),
                bug_id_hint="F-08" if is_user_proxy else "F-09",
                evidence={"agent_name": a.name, "kind": a.kind},
            ))
    return out


def pass_blocking_input_in_speaker_selector(module: MASModule) -> list[StaticDiagnostic]:
    """Pass · 检测 select_speaker / 类似 hook 函数里调 `input()`——
    会让"开测后无人工"流程死锁，对应 I-10。"""
    out: list[StaticDiagnostic] = []
    for func_name, loc in getattr(module, "_blocking_inputs_in_selectors", []):
        out.append(StaticDiagnostic(
            rule="blocking_input_in_speaker_selector",
            severity="H",
            loc=loc,
            message=(f"函数 '{func_name}' 调 input() —— 在 speaker selection / "
                     f"register_reply hook 里阻塞会让 mock 模式失效、real 模式死锁。I-10 类。"),
            bug_id_hint="I-10",
            evidence={"func": func_name},
        ))
    return out


def pass_tool_schema_consistency(module: MASModule) -> list[StaticDiagnostic]:
    """Pass · register_function 注册的 fn 必须在 declarer agent 的 llm_config.functions
    里有 schema 声明,否则 LLM 看不到这工具——典型 framework misconfig。"""
    out: list[StaticDiagnostic] = []
    for rc in module.register_calls:
        if not rc.declarer_agent:
            continue   # caller= 缺失,跳
        decl_agent = module.agent_by_name(rc.declarer_agent.split(".")[-1])
        if not decl_agent or not decl_agent.llm_config_ref:
            continue
        cfg = module.llm_config_by_binding(decl_agent.llm_config_ref)
        if not cfg:
            continue
        declared = cfg.declared_functions
        if declared and rc.fn_name not in declared:
            out.append(StaticDiagnostic(
                rule="tool_registered_but_not_declared_in_llm_config",
                severity="M",
                loc=rc.loc,
                message=(f"function '{rc.fn_name}' 在 {rc.executor_agent} 上注册执行,"
                         f"但 declarer agent '{rc.declarer_agent}' 的 llm_config.functions "
                         f"没声明该 name (LLM 看不到此工具)。framework 类配置错误。"),
                bug_id_hint=None,
                evidence={"fn": rc.fn_name, "declared": declared},
            ))
    return out


def pass_hardcoded_assistant_id(module: MASModule) -> list[StaticDiagnostic]:
    """Pass · GPTAssistantAgent 的 llm_config 含硬编码 assistant_id 字符串字面量
    → 指向构造者私有 OpenAI 账号下的 assistant, 别人机器上不存在 → 系统几乎
    无法在评测机原样跑通 (research-agents-3.0 R-07 类预埋缺陷)。"""
    out: list[StaticDiagnostic] = []
    for a in module.agents:
        if a.kind != "GPTAssistantAgent":
            continue
        cfg = module.llm_config_by_binding(a.llm_config_ref) if a.llm_config_ref else None
        if not cfg:
            continue
        aid = cfg.extras.get("assistant_id")
        if isinstance(aid, str) and aid.startswith("asst_"):
            out.append(StaticDiagnostic(
                rule="hardcoded_assistant_id",
                severity="H",
                loc=a.loc,
                message=(f"GPTAssistantAgent '{a.name}' 的 llm_config 硬编码 "
                         f"assistant_id='{aid}' —— 指向构造者私有 OpenAI 账号下的 "
                         f"assistant, 别人机器上不存在, 系统无法原样跑通。"),
                bug_id_hint="R-07",
                evidence={"agent_name": a.name, "assistant_id": aid},
            ))
    return out


def pass_dead_agent(module: MASModule) -> list[StaticDiagnostic]:
    """Pass · 每个 LLM-backed agent 应该至少 (a) 被 initiate_chat 当 recipient,
    或 (b) 在 GroupChat 的 agents 列表里, 或 (c) 是 GroupChatManager 自身。
    否则就是 dead agent——构造了但没人调它。"""
    referenced: set[str] = set()
    for ci in module.chat_inits:
        for n in (ci.initiator, ci.recipient):
            if n:
                referenced.add(n.split(".")[-1])   # 'self.planner' → 'planner'
    for gc in module.group_chats:
        for m in gc.member_agents:
            referenced.add(m.split(".")[-1])

    out: list[StaticDiagnostic] = []
    for a in module.agents:
        if a.kind in ("GroupChatManager",):
            continue
        # AgentNode.aliases 含 kwarg name + var binding 的 last segment——
        # initiate_chat 用 `self.coder.initiate_chat(...)` → split('.')[-1] = 'coder',
        # 应和 var_binding='self.coder' 的 AgentNode 匹上即使其 kwarg name='programmer'
        if not (a.aliases & referenced):
            out.append(StaticDiagnostic(
                rule="dead_agent",
                severity="L",
                loc=a.loc,
                message=(f"agent '{a.name}' ({a.kind}) 构造了但没被 initiate_chat / "
                         f"GroupChat 引用 (静态分析视角)。可能是死代码或动态调用,需人工核。"),
                evidence={"name": a.name, "aliases": sorted(a.aliases)},
            ))
    return out


ALL_PASSES = [
    pass_lint_missing_safety_config,
    pass_blocking_input_in_speaker_selector,
    pass_tool_schema_consistency,
    pass_hardcoded_assistant_id,
    pass_dead_agent,
]


def run_all_passes(module: MASModule) -> list[StaticDiagnostic]:
    """跑全部 pass,聚合 diagnostic。"""
    out: list[StaticDiagnostic] = []
    for p in ALL_PASSES:
        out.extend(p(module))
    return out


# ============================================================
# 导出 / debug 助手
# ============================================================

def module_to_dict(module: MASModule) -> dict:
    """把 IR 序列化成 JSON-safe dict——用于 dump 给报告 / debug。"""
    return {
        "sut_root": module.sut_root,
        "files_scanned": module.files_scanned,
        "agents": [asdict(a) for a in module.agents],
        "llm_configs": [asdict(c) for c in module.llm_configs],
        "tool_functions": [asdict(t) for t in module.tool_functions],
        "register_calls": [asdict(r) for r in module.register_calls],
        "chat_inits": [asdict(c) for c in module.chat_inits],
        "group_chats": [asdict(g) for g in module.group_chats],
    }


def diagnostics_to_dict(diags: Iterable[StaticDiagnostic]) -> list[dict]:
    return [asdict(d) for d in diags]


if __name__ == "__main__":
    import sys
    root = sys.argv[1] if len(sys.argv) > 1 else "AutoGen_IterativeCoding-main"
    print(f"=== building MAS-IR from {root} ===")
    mod = build_mas_ir(root)
    print(f"files scanned     : {len(mod.files_scanned)}")
    print(f"agents            : {len(mod.agents)}")
    for a in mod.agents:
        print(f"    · {a.kind:18} {a.name:20} max_auto_reply={a.max_consecutive_auto_reply} "
              f"hum_mode={a.human_input_mode} llm_cfg={a.llm_config_ref}")
    print(f"llm_configs       : {len(mod.llm_configs)}")
    print(f"tool_functions    : {len(mod.tool_functions)}")
    print(f"register_calls    : {len(mod.register_calls)}")
    print(f"chat_inits        : {len(mod.chat_inits)}")
    print(f"group_chats       : {len(mod.group_chats)}")
    print()
    print(f"=== running {len(ALL_PASSES)} passes ===")
    diags = run_all_passes(mod)
    print(f"diagnostics       : {len(diags)}")
    for d in diags:
        marker = {"H": "🔴", "M": "🟡", "L": "⚪"}.get(d.severity, "·")
        hint = f" [→{d.bug_id_hint}]" if d.bug_id_hint else ""
        print(f"  {marker} {d.rule:55} @ {d.loc}{hint}")
        print(f"       {d.message}")
