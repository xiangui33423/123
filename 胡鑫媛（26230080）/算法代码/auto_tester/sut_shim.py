"""测试方案对旧 pyautogen 0.2.x SUT 的运行时兼容层。

**核心约束：SUT 源码不能改**（命题）。但 SUT 写于 pyautogen 0.2.x 时代，
现在我们用 ag2 0.12.x（因为 openinference-instrumentation-autogen 要求 ag2≥0.5）。
存在多处不兼容，这个文件用 monkey-patch 抹平差异。

每条 patch 都同时是 **bugs_suspected 中的一条 framework 类 bug**——这些 bug 在
"原 ag2 版本里能跑、新版本里跑不了"，确实是该被测试方案检测到的故障。
所以我们的策略是：
1. shim 启用时，让 SUT 能进 chat 流程，oracle 能抓到内部业务 bug
2. shim 关闭时跑一次"裸跑 baseline"，记录"完全跑不起来"作为另一条故障证据

已知差异:
- `LLMConfig` 不再接受 `request_timeout`（被 `timeout` 替代）
  → IterativeCoding `IterativeTools.py:30` 硬编码了；归 I-14
- 默认 `code_execution_config` 要 docker  →  环境变量 AUTOGEN_USE_DOCKER=0
  在 runner._patch_env 设；归 I-15
- 其余发现的差异加到此处即可
"""
from __future__ import annotations

import contextlib
import inspect

# 记录每条 patch 在测试期间被触发了多少次 + 关联的 bug ID，供 diagnose 反查
COMPAT_TRIGGERS: dict = {}

# 每条 patch 触发时的详细 bypass 记录（agent name、是否真 LLM agent 等），
# pipeline 会把它转成 trace.Event 注入 trace，让 oracle 能直接命中"shim 屏蔽了
# 真实 SUT bug"这种情况，而不仅靠 trigger 计数间接推
BYPASS_LOG: list = []


def _bump(key: str) -> None:
    COMPAT_TRIGGERS[key] = COMPAT_TRIGGERS.get(key, 0) + 1


@contextlib.contextmanager
def compat_for_old_pyautogen():
    """启用兼容 patch；退出时还原。

    策略：从 LLMConfig.__init__ 签名提取允许的参数集合，**所有不认识的 kwarg 静默丢弃**
    并记到 COMPAT_TRIGGERS，避免每发现一个差异就要改 shim。"""
    from autogen.llm_config.config import LLMConfig

    orig_init = LLMConfig.__init__
    sig = inspect.signature(orig_init)
    allowed = {name for name, p in sig.parameters.items()
               if p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY, p.VAR_KEYWORD)
               and name not in ("self",)}

    def _init_compat(self, *configs, **kw):
        if "kwargs" not in allowed:  # 签名里没 **kwargs 才需要过滤
            for k in list(kw):
                if k not in allowed:
                    kw.pop(k)
                    _bump(f"LLMConfig.dropped:{k}")
        return orig_init(self, *configs, **kw)

    # patch 2: generate_reply 返回 "" 时改成 None
    # ag2 0.12 的 _default_auto_reply 默认是 ""，但同版本的 send() 严格校验拒绝空 content；
    # 老 pyautogen 0.2.x 不严格。导致 SUT 在 chat 走到 reply chain 尾后 send("") 直接挂。
    # 改 None 让 ag2 0.12 receive() 里的 `if reply is not None: send(...)` 自然跳过。
    from autogen.agentchat.conversable_agent import ConversableAgent
    orig_gen = ConversableAgent.generate_reply

    def _gen_compat(self, *a, **kw):
        r = orig_gen(self, *a, **kw)
        if r == "":
            agent_name = getattr(self, "name", "?")
            # 区分：有 llm_config 的 agent 真返空 reply = SUT 输出层 bug；
            #       llm_config=False 的 user_proxy 类走 reply chain 末尾返 "" =
            #       ag2 0.12 + NEVER 模式的正常终止机制，不是 SUT bug
            has_llm = bool(getattr(self, "llm_config", None))
            _bump(f"generate_reply.empty_to_none:{'llm' if has_llm else 'no_llm'}")
            BYPASS_LOG.append({
                "type": "empty_to_none",
                "agent": agent_name,
                "has_llm": has_llm,
            })
            return None
        return r

    # patch 3: execute_function 返回 content=None 时强制替换为占位字符串
    # 原因：SUT 的 function（如 IterativeCoding.write_settled_plan）没显式 return，
    # ag2 把 None 作为 function result content，0.12 严格校验拒绝（拒发"None content"
    # message）。这是 SUT 应用层 bug（function 应 return 字符串），但卡住 chat 流程。
    # 替换 + 记录 → 让 chat 继续，COMPAT_TRIGGERS 留 trace 给后续 diagnose
    orig_exec = ConversableAgent.execute_function

    def _exec_compat(self, func_call, *a, **kw):
        success, msg = orig_exec(self, func_call, *a, **kw)
        if isinstance(msg, dict) and msg.get("content") is None:
            func_name = func_call.get("name", "?")
            msg["content"] = "(function returned None)"
            _bump(f"execute_function.none_content:{func_name}")
            BYPASS_LOG.append({
                "type": "none_content",
                "func": func_name,
            })
        return success, msg

    LLMConfig.__init__ = _init_compat
    ConversableAgent.generate_reply = _gen_compat
    ConversableAgent.execute_function = _exec_compat
    try:
        yield
    finally:
        LLMConfig.__init__ = orig_init
        ConversableAgent.generate_reply = orig_gen
        ConversableAgent.execute_function = orig_exec


def compat_triggers_snapshot() -> dict:
    """供 oracle / report 反查：测试期间用了哪些 compat patch、各多少次。"""
    return dict(COMPAT_TRIGGERS)


def bypass_log_snapshot() -> list:
    """供 pipeline 把 bypass 转 trace.Event 用，让 oracle 直接命中具体 agent/func。"""
    return list(BYPASS_LOG)


def reset_triggers() -> None:
    """清空计数 + bypass log —— pipeline 每个 case 跑前调。"""
    COMPAT_TRIGGERS.clear()
    BYPASS_LOG.clear()


# 把 trigger key 映射到 5 类故障标签
# 规则：execute_function.none_content 类是 SUT function 没 return（应用层）；
# 其余（LLMConfig kwarg / generate_reply 空 / 等）都是 ag2 0.12 跟旧风格 SUT 的差异
# → framework 类
def trigger_to_category(key: str) -> str:
    if key.startswith("execute_function.none_content"):
        return "app"
    return "framework"


def trigger_to_severity(key: str) -> str:
    # 这些都是"SUT 在新版 ag2 下根本跑不通"的潜在 bug，归 M（明确可修但不至于 H）
    return "M"
