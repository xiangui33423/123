"""测试用例生成 + 种子初始化 —— 规约引导的配置变异管线 §case-gen 模块。

输入：spec_agent 产的 SpecJSON + 目标 case 数 N
输出：list[CaseConfig]，每个 dict 含 mock LLM reply 序列 + human input 序列 +
      task_desc + 故障注入设定，可经 case_config_to_test_case 转 TestCase
      喂 runner.run_pipeline。

种子初始化策略：N-1 个含具体 mock_replies 的故障注入 case + 1 个 happy case。
mock 模式核心是给 runner 完整可重放的 reply 序列；mutation_type 字段为后续
Configuration Mutation / Sequence Mutation 阶段留口子（种子标 "seed"）。

system prompt 内容独立成 skill 文件 (auto_tester/skills/test_case_generation.md +
test_case_reflection.md), 方法论可独立迭代 / 跨 SUT 复用。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .config import for_tester
from .runner import TestCase


def _load_skill(name: str) -> str:
    """加载 auto_tester/skills/<name>.md 当 system prompt。"""
    return (Path(__file__).parent / "skills" / f"{name}.md").read_text(encoding="utf-8")


SYSTEM_PROMPT = _load_skill("test_case_generation")


def build_user_prompt(sut_desc: str, spec: dict, n_cases: int,
                       static_diagnostics: list | None = None,
                       mined_invariants: list | None = None) -> str:
    """v0.5 step 8: 加 PBT 模式 context (静态诊断 + Daikon invariant) 让 V4-Pro
    propose properties 时有更细粒度的 SUT 结构信息可参考。两个 list 来自
    pipeline 之前跑过的 mas_ir.run_all_passes / invariant_miner.mine_invariants。"""
    parts = [
        f"## SUT 描述\n{sut_desc}\n",
        f"\n## SpecJSON\n```json\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n```\n",
    ]
    if static_diagnostics:
        # 只塞简化版,避免占太多 token
        diag_lite = [
            {"rule": d.get("rule"), "severity": d.get("severity"),
             "loc": f"{d['loc']['file']}:{d['loc']['line']}" if isinstance(d.get("loc"), dict) else str(d.get("loc")),
             "msg": d.get("message", "")[:120]}
            for d in static_diagnostics[:20]
        ]
        parts.append(
            f"\n## 静态诊断 (mas_ir, 编译原理多 pass 静态扫到的潜在 bug 点)\n"
            f"```json\n{json.dumps(diag_lite, ensure_ascii=False, indent=2)}\n```\n"
        )
    if mined_invariants:
        inv_lite = [
            f"{i.get('predicate')}({i.get('path')})={i.get('value')!r}"
            for i in mined_invariants[:30]
        ]
        parts.append(
            f"\n## happy-mined invariant (Daikon-lite, 这些是 happy 跑时 100% hold 的不变量,fault case 故意违反它们最有效)\n"
            + "\n".join(f"- {x}" for x in inv_lite) + "\n"
        )
    parts.append(
        f"\n## 任务\n请按 PBT 6 步思路产 N={n_cases} 个 CaseConfig：\n"
        f"- **1 个 happy path** (mock_replies 都合规,human_input 都让 SUT 顺跑完)\n"
        f"- **{n_cases - 1} 个 fault** (按 PBT step 3 propose 的 property + step 4 边界/类型/缺字段/依赖破坏策略产)\n"
        f"\n优先针对静态诊断报的 missing_max_consecutive_auto_reply / blocking_input "
        f"/ tool_registered_but_not_declared 这些 bug 点产 case;同时 fault case "
        f"应破坏 daikon invariant 里描述的 happy 行为。每条 case 必须填 `property` 字段。"
    )
    return "".join(parts)


def generate_cases(sut_desc: str,
                   spec: dict,
                   n_cases: int = 5,
                   *,
                   model: str | None = None,
                   timeout: int = 600,
                   max_tokens: int = 16000,
                   max_retries: int = 3,
                   static_diagnostics: list | None = None,
                   mined_invariants: list | None = None) -> list[dict]:
    """跑 Case Generator Agent，返 list[CaseConfig dict]。

    失败时 raise RuntimeError 让调用方决定（不像 oracle_c 失败转 meta-violation，
    generator 失败下游 pipeline 没东西跑）。

    v0.5 step 8: 选传 static_diagnostics + mined_invariants 走 Anthropic PBT 模式
    (system prompt 已内置 6-step pipeline)。两 list 都不传时走 baseline 本管线 行为。
    PBT prompt 50% 更长,SII V4-Pro w4a8 量化算得慢易 stream timeout,默认 timeout 600s
    + max_retries=1 (撞 InternalServerError/timeout 重试一次)。
    """
    from openai import OpenAI, APITimeoutError, APIConnectionError, InternalServerError
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_prompt(
            sut_desc, spec, n_cases,
            static_diagnostics=static_diagnostics,
            mined_invariants=mined_invariants)},
    ]

    resp = None
    last_err = None
    for attempt in range(max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=model or entry["model"],
                messages=messages,
                temperature=0.3,            # 比 spec 高些，让 case 更多样
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                timeout=timeout,
            )
            break
        except (APITimeoutError, APIConnectionError, InternalServerError) as e:
            last_err = e
            if attempt < max_retries:
                import time as _t
                _t.sleep(2 + attempt * 3)   # 简短退避
                continue
            raise RuntimeError(f"case_generator: API failed after {attempt+1} attempts: {type(e).__name__}: {e}")
    content = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        s, e = content.find("{"), content.rfind("}")
        if s >= 0 and e > s:
            try:
                data = json.loads(content[s:e + 1])
            except json.JSONDecodeError as e2:
                raise RuntimeError(
                    f"case_generator: JSON parse failed: {e2}\nraw_excerpt: {content[:500]}"
                )
        else:
            raise RuntimeError(
                f"case_generator: response is not JSON\nraw_excerpt: {content[:500]}"
            )

    cases = data.get("cases") or []
    if not isinstance(cases, list) or not cases:
        raise RuntimeError(f"case_generator: no cases in response: {data}")
    # 防御性: LLM 偶发返 None 字段, 给默认值避免下游 format/索引崩
    for i, c in enumerate(cases):
        if not isinstance(c, dict):
            continue
        if not c.get("name"):
            c["name"] = f"case_{i}_unnamed"
        if not c.get("expected_violation_category"):
            c["expected_violation_category"] = "unknown"
        if not c.get("mock_llm_replies"):
            c["mock_llm_replies"] = {}
        if not c.get("human_input"):
            c["human_input"] = []
        if c.get("pre_setup") is None:
            c["pre_setup"] = {}
    return cases


REFLECT_SYSTEM_PROMPT = _load_skill("test_case_reflection")



def generate_reflective_cases(sut_desc: str,
                              spec: dict,
                              triggered_summary: list[str],
                              coverage_gap: list[str],
                              n_cases: int = 3,
                              *,
                              model: str | None = None,
                              timeout: int = 600,
                              max_tokens: int = 12000) -> list[dict]:
    """反思迭代: 看"已测了啥 + 还缺啥" → 产针对缺口的补充 seed。

    triggered_summary: 已触发的 invariant/rule 摘要 (每条一行字符串)
    coverage_gap: 还没被任何 case 触发的 spec invariant / 未覆盖行为 (每条一行)

    失败时返 [] (反思是增强, 失败不该让主 pipeline 崩)。
    """
    if not coverage_gap:
        return []   # 没缺口, 不用反思
    from openai import OpenAI, APITimeoutError, APIConnectionError, InternalServerError
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    user_prompt = (
        f"## SUT 描述\n{sut_desc}\n\n"
        f"## SpecJSON\n```json\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n```\n\n"
        f"## 已触发的故障摘要 (这些不要重复测)\n"
        + "\n".join(f"- {s}" for s in triggered_summary[:40]) + "\n\n"
        f"## 覆盖缺口 (只针对这些产新 case)\n"
        + "\n".join(f"- {g}" for g in coverage_gap[:30]) + "\n\n"
        f"## 任务\n产 N={n_cases} 个**只针对覆盖缺口**的 fault case。"
    )
    try:
        resp = client.chat.completions.create(
            model=model or entry["model"],
            messages=[
                {"role": "system", "content": REFLECT_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.4,    # 比首轮高, 鼓励探索缺口
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
            timeout=timeout,
        )
    except (APITimeoutError, APIConnectionError, InternalServerError):
        return []
    content = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        s, e = content.find("{"), content.rfind("}")
        if s < 0 or e <= s:
            return []
        try:
            data = json.loads(content[s:e + 1])
        except json.JSONDecodeError:
            return []
    cases = data.get("cases") or []
    if not isinstance(cases, list):
        return []
    # 防御性: 同 generate_cases
    for i, c in enumerate(cases):
        if not isinstance(c, dict):
            continue
        if not c.get("name"):
            c["name"] = f"reflect_case_{i}_unnamed"
        if not c.get("expected_violation_category"):
            c["expected_violation_category"] = "unknown"
        if not c.get("mock_llm_replies"):
            c["mock_llm_replies"] = {}
        if not c.get("human_input"):
            c["human_input"] = []
        if c.get("pre_setup") is None:
            c["pre_setup"] = {}
    return cases


# ============================================================
# CaseConfig → TestCase 转换器
# ============================================================

def case_config_to_test_case(cfg: dict,
                             entry_factory: Callable[[dict], Callable]) -> TestCase:
    """把 generator 产的 CaseConfig dict 转成 runner.TestCase。

    entry_factory 是 SUT-specific 适配器：接收整个 CaseConfig dict（含
    user_input / mock_llm_replies / 其他字段），返回零参数 callable（即
    TestCase.entry）。每个 SUT 一份适配器（参考 smoke_iter.py 里的 _make_entry）
    —— 这是无法消除的 SUT 入口层，上述论文实验同样需要。
    """
    return TestCase(
        name=cfg["name"],
        entry=entry_factory(cfg),
        human_input=cfg.get("human_input", ["exit"]),
        metadata={
            "task_desc": cfg.get("task_desc", ""),
            "target_invariant": cfg.get("target_invariant"),
            "expected_violation_category": cfg.get("expected_violation_category"),
            "mutation_type": cfg.get("mutation_type", "seed"),
            "pre_setup": cfg.get("pre_setup") or {},
            "generated_by": "flare_case_generator_v1",
        },
    )


def generate_test_cases(sut_desc: str,
                        spec: dict,
                        entry_factory: Callable[[dict], Callable],
                        n_cases: int = 5,
                        *,
                        model: str | None = None) -> list[TestCase]:
    """一键串通 generator → TestCase。调用方传 SUT 适配器 entry_factory。"""
    configs = generate_cases(sut_desc, spec, n_cases, model=model)
    return [case_config_to_test_case(c, entry_factory) for c in configs]
