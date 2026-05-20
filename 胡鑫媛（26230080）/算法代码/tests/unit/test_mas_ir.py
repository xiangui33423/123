"""auto_tester.mas_ir 静态分析 pass 单测——用合成 SUT 源码验每个 pass."""
import tempfile, textwrap, os
from pathlib import Path

from auto_tester.mas_ir import build_mas_ir, run_all_passes


def _write_sut(src: str, fname: str = "sut.py") -> str:
    d = tempfile.mkdtemp(prefix="mas_ir_test_")
    Path(d, fname).write_text(textwrap.dedent(src), encoding="utf-8")
    return d


def test_blocking_input_in_speaker_selector_caught() -> None:
    src = """
        from autogen import ConversableAgent, GroupChat
        def select_speaker(last_speaker, groupchat):
            user_pick = input("who next? ")
            return groupchat.agents[int(user_pick)]
    """
    d = _write_sut(src)
    ir = build_mas_ir(d)
    diags = run_all_passes(ir)
    rules = [d.rule for d in diags]
    assert "blocking_input_in_speaker_selector" in rules


def test_missing_max_consecutive_auto_reply_caught() -> None:
    src = """
        from autogen import AssistantAgent
        a = AssistantAgent(name='p', llm_config={'model': 'x'})
    """
    d = _write_sut(src)
    diags = run_all_passes(build_mas_ir(d))
    assert any(d.rule == "missing_max_consecutive_auto_reply" for d in diags)


def test_hardcoded_assistant_id_caught() -> None:
    src = """
        from autogen.agentchat.contrib.gpt_assistant_agent import GPTAssistantAgent
        a = GPTAssistantAgent(name='r', llm_config={'assistant_id': 'asst_xx'})
    """
    d = _write_sut(src)
    diags = run_all_passes(build_mas_ir(d))
    assert any(d.rule == "hardcoded_assistant_id" for d in diags)


def test_clean_sut_no_false_positive() -> None:
    src = """
        from autogen import AssistantAgent
        a = AssistantAgent(name='good', llm_config={'model': 'x'},
                            max_consecutive_auto_reply=3)
        a.initiate_chat(a)    # 自引用让它不算 dead
    """
    d = _write_sut(src)
    diags = run_all_passes(build_mas_ir(d))
    # 至少不应报 missing_max_consecutive_auto_reply
    assert all(d.rule != "missing_max_consecutive_auto_reply" for d in diags)
