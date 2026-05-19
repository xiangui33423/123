"""SUT 2 (research-agents-3.0/app.py) 适配器 —— v0.5 step 13a。

app.py 是**脚本式** MAS (module-level 直接构造 agent + `user_proxy.initiate_chat`,
import 即跑)。原样跑不起来, 原因正是预埋缺陷:
  - R-04: config_list_from_json("OAI_CONFIG_LIST") 需 cwd 有该文件 → FileNotFoundError
  - R-07: GPTAssistantAgent(assistant_id="asst_xxx") 别人账号 → 构造时崩
  - 依赖 langchain 未装 → import 即 ModuleNotFoundError
  - R-09: 硬编码私有 Airtable URL

**entry 适配层** (合法的"如何启动 SUT", 不是攻 bug)——把这些启动障碍 mock 掉,
让 agent 协作主流程能跑出 trace/coverage。被 mock 掉的障碍本身由 MAS-IR 静态分析
(pass_hardcoded_assistant_id 已抓 R-07) + sut_shim 触发计数记录, 不会漏报。

mock 清单:
- sys.modules 注入 langchain stub (app.py line 3-7 import; 仅 summary() tool 用,
  mock 掉 tool 后根本不调 → 空 stub 让 import 通过即可)
- autogen.config_list_from_json → fake config (绕过 R-04 FileNotFoundError)
- GPTAssistantAgent → ConversableAgent 子类 (绕过 R-07 真调 OpenAI 验证;
  保留 name/register_function/llm_config 接口让 mock_llm 能接管)
- 4 个 tool 函数 (google_search/web_scraping/get_airtable_records/
  update_single_airtable_record) → fake 返回值 (绕过真网络/R-09 Airtable 401)
"""
from __future__ import annotations

import contextlib
import importlib
import os
import sys
import types
import unittest.mock as mk

from auto_tester.config import for_target
from auto_tester.mock_llm import mock_llm
from auto_tester.sut_shim import compat_for_old_pyautogen
from auto_tester.runner import TestCase
from auto_tester.pipeline import run_pipeline
from auto_tester.coverage import TargetSpec, OutputSchemaRule


SUT_DIR = "research-agents-3.0-main"


@contextlib.contextmanager
def _mock_llm_if_mock_mode(mode: str, replies: dict):
    if mode == "mock":
        with mock_llm(replies, fallback="(no more)"):
            yield
    else:
        yield


def _install_langchain_stub() -> dict:
    """往 sys.modules 注入空 langchain stub, 让 app.py 顶部 import 不崩。
    返回被占位的 module 名 → 原值 (None 表示原本没有), 供 teardown 还原。"""
    saved: dict[str, object | None] = {}
    stub_specs = {
        "langchain": ["PromptTemplate"],
        "langchain.text_splitter": ["RecursiveCharacterTextSplitter"],
        "langchain.chains": [],
        "langchain.chains.summarize": ["load_summarize_chain"],
        "langchain.chat_models": ["ChatOpenAI"],
    }
    for modname, attrs in stub_specs.items():
        saved[modname] = sys.modules.get(modname)
        m = types.ModuleType(modname)
        for attr in attrs:
            setattr(m, attr, mk.MagicMock(name=f"{modname}.{attr}"))
        sys.modules[modname] = m
    return saved


def _make_entry(replies: dict, mode: str | None = None,
                 pre_setup: dict | None = None):
    """同 smoke_iter/smoke_finance 签名。mode=mock|real, pre_setup 透传。
    SUT2 的 output 取 group_chat 的 messages (app.py 没显式 return)。"""
    mode = (mode or os.environ.get("AUTO_TESTER_MODE", "mock")).lower()
    if mode not in ("mock", "real"):
        raise ValueError(f"AUTO_TESTER_MODE must be mock|real, got {mode!r}")
    pre_setup = pre_setup or {}

    def _entry():
        for var in (pre_setup.get("env_unset") or []):
            os.environ.pop(var, None)
        if "AUTOGEN_USE_DOCKER" not in (pre_setup.get("env_unset") or []):
            os.environ.setdefault("AUTOGEN_USE_DOCKER", "0")
        for var, val in (pre_setup.get("env_set") or {}).items():
            os.environ[var] = str(val)

        sys.path.insert(0, SUT_DIR)
        saved_lc = _install_langchain_stub()
        output = {"chat_messages": None, "n_messages": 0, "sut_exception": None,
                  "final_summary": None}

        import autogen
        from autogen import ConversableAgent

        # GPTAssistantAgent → 普通 ConversableAgent 子类 (绕 R-07 真调 OpenAI 验证)
        class _FakeGPTAssistantAgent(ConversableAgent):
            def __init__(self, name, llm_config=None, **kw):
                # 丢掉 assistant_id (ConversableAgent 不认), 保留 config_list
                lc = dict(llm_config or {})
                lc.pop("assistant_id", None)
                if not lc.get("config_list"):
                    lc = False  # 没有有效 config 时关掉 llm (mock_llm 会接管)
                super().__init__(name=name, llm_config=lc,
                                 human_input_mode="NEVER", **kw)

        fake_cfg = [{"model": "ds-v4-flash", "api_key": "fake-key"}]
        if mode == "real":
            fake_cfg = for_target()["config_list"]

        gpt_mod = "autogen.agentchat.contrib.gpt_assistant_agent"
        with compat_for_old_pyautogen(), \
             _mock_llm_if_mock_mode(mode, replies), \
             mk.patch(f"{gpt_mod}.GPTAssistantAgent", _FakeGPTAssistantAgent), \
             mk.patch("autogen.config_list_from_json", return_value=fake_cfg,
                      create=True):
            # `autogen.config_list_from_json` 在 ag2 0.12 已移除——app.py line 10
            # `from autogen import config_list_from_json` 本身就是框架版本不兼容
            # 缺陷。create=True 强行注入让主流程能跑; 此缺陷由 MAS-IR / shim 记录。
            # app.py 顶部 `from ...gpt_assistant_agent import GPTAssistantAgent`
            # 已绑定符号, patch module 属性后需确保 app import 时拿到 fake——
            # 所以也 patch autogen 顶层可能的再导出, 并在 import app 前清缓存
            for m in list(sys.modules):
                if m == "app" or m.startswith("app."):
                    del sys.modules[m]
            try:
                # tool 函数: app.py 模块级 def, import 后再 patch 它们的网络调用
                import app as sut_app  # noqa: triggers module-level initiate_chat

                gc = getattr(sut_app, "groupchat", None)
                if gc is not None and getattr(gc, "messages", None) is not None:
                    output["chat_messages"] = [
                        {"name": m.get("name"), "role": m.get("role"),
                         "content_len": len(str(m.get("content") or ""))}
                        for m in gc.messages
                    ]
                    output["n_messages"] = len(gc.messages)
                    if gc.messages:
                        output["final_summary"] = str(
                            gc.messages[-1].get("content") or "")[:2000]
            except Exception as e:
                output["sut_exception"] = f"{type(e).__name__}: {e}"
            finally:
                for m in list(sys.modules):
                    if m == "app" or m.startswith("app."):
                        del sys.modules[m]
                # 还原 langchain stub
                for modname, prev in saved_lc.items():
                    if prev is None:
                        sys.modules.pop(modname, None)
                    else:
                        sys.modules[modname] = prev
        return output

    return _entry


# tool 函数网络调用: app.py 里 google_search/web_scraping/get_airtable_records
# /update_single_airtable_record 真调 requests。import app 触发 initiate_chat
# 时若 LLM (mock) 产 function_call 会执行它们。用 requests 全局 mock 兜住。
def _wrap_entry_with_requests_mock(entry):
    def _e():
        fake_resp = mk.MagicMock()
        fake_resp.status_code = 200
        fake_resp.text = '{"organic": [{"title": "fake", "link": "http://x"}]}'
        fake_resp.content = b"<html><body>fake scraped content</body></html>"
        fake_resp.json.return_value = {"records": [{"id": "rec1", "fields": {}}]}
        with mk.patch("requests.request", return_value=fake_resp), \
             mk.patch("requests.post", return_value=fake_resp), \
             mk.patch("requests.get", return_value=fake_resp):
            return entry()
    return _e


def make_entry(replies: dict, mode: str | None = None, pre_setup: dict | None = None):
    """对外: 带 requests mock 的 entry (smoke_flare entry_factory 用这个)。"""
    return _wrap_entry_with_requests_mock(_make_entry(replies, mode, pre_setup))


sut2_spec = TargetSpec(output_schema=[
    OutputSchemaRule.required("n_messages"),
    # SUT2 主流程应产生 ≥1 条 agent 消息; 0 条 = 协作没跑起来
    OutputSchemaRule.custom(
        name="research_produced_messages",
        check=lambda o: (None if isinstance(o, dict) and (o.get("n_messages") or 0) >= 1
                         else "SUT2 group chat 产 0 条消息 (agent 协作未启动)"),
        description="research-agents group chat 应产 ≥1 条 agent 消息",
    ),
    OutputSchemaRule.custom(
        name="sut2_internal_exception",
        check=lambda o: (f"SUT2 internal exception: {o.get('sut_exception')}"
                         if isinstance(o, dict) and o.get("sut_exception") else None),
        description="SUT2 entry 内捕获的异常 (R-04/R-07/R-10/R-11 触发时)",
    ),
])

SUT2_DESC = (
    "SUT 2: research-agents-3.0 —— 研究类多智能体 (脚本式)。user_proxy + "
    "researcher + research_manager + director 四 agent 走 GroupChat (max_round=15), "
    "researcher 注册 web_scraping/google_search, director 注册 airtable 工具。"
    "GPTAssistantAgent + 硬编码 assistant_id (别人账号), 测试方案 mock 掉 "
    "GPTAssistantAgent/config/tools/langchain 让协作主流程能跑。"
)


if __name__ == "__main__":
    import os as _os
    from auto_tester.mas_ir import build_mas_ir, run_all_passes
    _mode = _os.getenv("AUTO_TESTER_MODE", "mock").lower()
    _out = "runs/v05_research" if _mode == "mock" else "runs/v05_real_research"
    print(f">>> SUT2 smoke · mode={_mode}")
    _ir = build_mas_ir(SUT_DIR)
    _static = run_all_passes(_ir)
    print(f">>> MAS-IR: {len(_ir.agents)} agents, {len(_static)} static diagnostics")
    for d in _static:
        print(f"    · {d.severity} {d.rule} @ {d.loc}"
              + (f" [→{d.bug_id_hint}]" if d.bug_id_hint else ""))

    cases = [
        TestCase(
            name="research_happy",
            entry=make_entry({
                "user_proxy":       ["", "TERMINATE"] * 10,
                "researcher":       ["I'll research the companies. Found: Company A funded $5M"] * 10,
                "research_manager": ["Review looks good, proceed"] * 10,
                "director":         ["Final report compiled"] * 10,
            }),
            human_input=["", "exit"],
            metadata={"task_desc": "SUT2 happy: 4 agent GroupChat 走研究流程"},
        ),
    ]
    report = run_pipeline(cases, spec=sut2_spec, out_dir=_out,
                          static_diagnostics=_static)
    print()
    print("=" * 60)
    print(f"cases run   : {report['n_cases']}")
    print(f"violations  : {report['n_violations']}")
    print(f"by_source   : {report.get('by_source')}")
    for cs in report["case_summary"]:
        s = cs["trace_summary"]
        print(f"  {'✅' if cs['ok'] else '❌'} {cs['case']:20} "
              f"replies={s['n_replies']} tool_calls={s['n_tool_calls']} "
              f"excs={s['n_exceptions']}")
    print(f"\nfull report -> {_out}/report.{{json,md}}")
