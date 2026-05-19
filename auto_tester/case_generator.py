"""FLARE Case Generator + Seed Initialization —— 复现 FLARE §3.3 上半部分。

输入：spec_agent 产的 SpecJSON + 目标 case 数 N
输出：list[CaseConfig]，每个 dict 含 mock LLM reply 序列 + human input 序列 +
      task_desc + 故障注入设定，可经 case_config_to_test_case 转 TestCase
      喂 runner.run_pipeline。

跟 FLARE 原版的关系：
- FLARE 种子初始化：N-1 task description + 1 空输入；mock 模式我们扩展成
  N-1 个含具体 mock_replies 的故障注入 case + 1 个 happy case，因为我们的
  runner 需要 reply 序列才能精准跑（FLARE 实验是真 LLM 模式）
- mutation_type 字段为后续 step 2c (Configuration Mutation) / 2d (Sequence
  Mutation) 留口子：种子是 mutation_type="seed"，被变异后的 case 会带其他值
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .config import for_tester
from .runner import TestCase


SYSTEM_PROMPT = """你是软件测试用例生成专家，正在为基于 AutoGen 的多智能体系统设计 **mock-mode** 测试用例。

下游 runner（auto_tester/runner.py）会：
- 按你给的 mock_llm_replies 接管 SUT 内每个 agent 的 LLM 回复（不真调 LLM）
- 按你给的 human_input 序列回答 input() / get_human_input
- 跑 SUT entry 后由 Oracle-A / output_schema / Oracle-C 判定故障

你要产 N 个 CaseConfig：**1 个 happy path + (N-1) 个故障注入 case**，每个故障注入
case 必须明确违反 spec.agent_tasks[*].invariants 或框架使用约束中的一条。

**只输出一个 JSON 对象**，schema:

{
  "cases": [
    {
      "name": "<snake_case_name，前缀 happy_ 或 fault_>",
      "task_desc": "<一句话：此 case 想干嘛 / 想触发什么 bug>",
      "user_input": "<给 user_proxy 的初始 query 字符串>",
      "mock_llm_replies": {
        "<agent_name>": ["<reply 1>", "<reply 2>", "..."]
      },
      "human_input": ["<input 1>", "<input 2>", "..."],
      "target_invariant": "<故障注入 case：要违反 spec 里的哪条 invariant；happy 用 null>",
      "expected_violation_category": "<app | framework | app-llm-fallback | pure-llm | unknown>",
      "mutation_type": "seed"
    }
  ]
}

## reply 格式约定（关键）

- **普通文本 reply**: 直接给字符串，如 `"代码看起来不错"`
- **function_call reply**: 给一个字典，其中 content 为 null：
    ```
    {"content": null, "function_call": {"name": "<func>", "arguments": "<JSON-string>"}}
    ```
    其中 arguments 是 **JSON 字符串**（不是 dict），如 `'{"the_plan": "step 1..."}'`

## human_input 序列约定（ag2 0.12 行为）

human_input 的值按 SUT 调 `input()` / `get_human_input()` 的顺序依次被消费：

- **`spec.initialization_inputs` 优先**：SUT 在 initiate_chat 之前可能通过
  `input()` 询问初始化值（如 project_name / 任务描述）。这些**必须按 spec
  里给的顺序放在 human_input 列表最前面**，用 `example_value` 填，**不要**用
  空串或 'exit'，否则 SUT 启动就崩
- **之后**才是 chat 控制流：
  - `""` (空串)  → 让 ag2 reply chain 继续到 generate_function_call_reply / generate_oai_reply
  - `"exit"`    → 立刻终止当前 chat
  - 其他文本    → 作为下一个 user reply 继续 chat

例子（SUT 有 2 个 init input + 3 段 chat 都需要 function_call 执行）：
```
["my python app", "TestProj1",      ← spec.initialization_inputs[0].example_value, [1]
 "", "exit",                         ← chat 1: 让 function_call 执行, 然后终止
 "", "exit",                         ← chat 2: 同上
 "", "exit"]                         ← chat 3: 同上
```

例子（SUT 无 init input，human_input_mode=NEVER）：直接 `[]` 即可。

## 设计原则

1. 不要捏造 agent 名 / tool 名 / 参数名，必须用 spec 里的
2. 每个 fault case 在 task_desc 里**明确**写出"故意做错的事 + 期望触发的 invariant
   违反或 oracle 命中"
3. mock_replies 序列要够长（每个 agent 给 5~10 个 reply 兜底连续多轮的 chat）
4. happy case 必须能跑通：所有 function_call 都正确调用，所有 reply 都符合
   下游 agent 期待的格式
"""


def build_user_prompt(sut_desc: str, spec: dict, n_cases: int) -> str:
    return (
        f"## SUT 描述\n{sut_desc}\n\n"
        f"## SpecJSON\n```json\n{json.dumps(spec, ensure_ascii=False, indent=2)}\n```\n\n"
        f"## 任务\n请产 N={n_cases} 个 CaseConfig：1 happy + {n_cases - 1} fault。\n"
        f"故障注入 case 应优先针对 spec.agent_tasks 里 invariants 列出的硬约束 + "
        f"tool_calls 里 'declared_by: 未在 llm_config 中声明' 这类 framework 异常。"
    )


def generate_cases(sut_desc: str,
                   spec: dict,
                   n_cases: int = 5,
                   *,
                   model: str | None = None,
                   timeout: int = 300,
                   max_tokens: int = 8000) -> list[dict]:
    """跑 Case Generator Agent，返 list[CaseConfig dict]。

    失败时 raise RuntimeError 让调用方决定（不像 oracle_c 失败转 meta-violation，
    generator 失败下游 pipeline 没东西跑）。
    """
    from openai import OpenAI
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    resp = client.chat.completions.create(
        model=model or entry["model"],
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(sut_desc, spec, n_cases)},
        ],
        temperature=0.3,            # 比 spec 高些，让 case 更多样
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        timeout=timeout,
    )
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
    —— 这是无法消除的 SUT 入口层，FLARE 论文实验同样需要。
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
