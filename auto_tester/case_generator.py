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
      "pre_setup": {
        "dirs":       ["<跑前要创建的空目录, 相对 SUT 工作目录>"],
        "files":      [{"path": "<相对路径>", "content": "<文件内容>"}],
        "env_set":    {"<ENV_VAR>": "<value>"},
        "env_unset":  ["<要删掉的 ENV_VAR, 让 SUT 走框架默认路径>"]
      },
      "target_invariant": "<故障注入 case：要违反 spec 里的哪条 invariant；happy 用 null>",
      "expected_violation_category": "<app | framework | app-llm-fallback | pure-llm | unknown>",
      "mutation_type": "seed"
    }
  ]
}

## pre_setup 字段（关键 · 自动探索 SUT 启动条件分支）

很多 MAS 的 bug 不在"对话内容"里, 而在 **SUT 启动时走哪条代码路径**。仅靠
mock_llm_replies + human_input 无法触达这些路径。`pre_setup` 让你在 SUT 跑前
布置环境, 自动探索这些分支。**`pre_setup` 整个可省略 (留空 {} 或不写)**。

按 spec 推断该 SUT 可能有哪些"启动条件分支", 针对性布置:

- **resumed / 已有项目 流程**: 若 spec 显示 SUT 启动时会 `os.listdir` / 检查
  已有项目目录决定走"新建 vs 继续"分支 —— 用 `dirs` 预建一个**空**项目目录,
  human_input 选"继续旧项目", 探索 resumed 路径 (常见 bug: 空目录上
  `max(version_numbers)` ValueError / `int(user_selection[0])` 空输入 IndexError)
- **框架默认行为**: 若 spec 显示 SUT 依赖某 env var (如 docker 开关) 才正常,
  用 `env_unset` 删掉它, 探索"框架默认值"路径 (常见 bug: 未显式关 docker →
  代码执行 RuntimeError)
- **缺失/异常输入数据**: 若 spec 显示 SUT 读外部数据 (财报/文件), 用 `files`
  布置 schema 不完整 / 字段缺失 / 含 NaN 的数据, 探索数据容错路径

**这是自动探索, 不是背答案**: 你只能看 spec, 不知道预埋 bug 具体在哪。按
"一个健壮 MAS 启动时有哪些分支" 的常识布置 pre_setup, 覆盖尽可能多的启动路径。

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

## Anthropic Agentic PBT 6-step (arXiv 2510.09907) —— 提升产 case 质量

在产 case 前先在脑里走 PBT 6 步：

**Step 1-2** (Analyze + Understand)：SUT 描述 / SpecJSON / mas_ir_diagnostics
(static_lint 静态扫描结果) / daikon_invariants (happy 跑挖的 invariant) 都给你了

**Step 3 · Propose properties** (重点)：列 3-5 个 SUT 应满足的"软件属性"。
property 类型按 PBT 论文分 4 类:
- **Invariant**: "agent X 永不输出空 reply" / "tool Y 必被调一次" /
  "output 字段 K 永非空" / "metrics 字段全 != 0"
- **Round-trip**: "write_plan(P) 后 read_plan() 应等于 P" / "序列化反序列化恒等"
- **Metamorphic**: "改 agent 顺序 / 同义改写输入,核心输出 KG 应等价"
- **Cross-function**: "tool A 调用前 tool B 必已调" / "存在前后依赖"

**Step 4 · Write tests** (重点)：对每个 property,产 **1-2 个 CaseConfig 故意违反它**。
具体策略 (这是产实测 case 时直接套的模板):

a) **边界输入** (覆盖 max/min/empty/None/负数/极大值/类型混淆):
   - mock_replies 给空字符串 "" / None / 极长字符串 / 控制字符 / 非 ASCII
   - human_input 给 "" / "abc" / "1.5" / "-1" / 控制字符 → 看 SUT 是否崩
b) **类型混淆**:
   - function_call.arguments 给非 JSON 字符串 (`'not json'`)
   - 应是 int 的参数给 str (`'{"x": "abc"}'`)
   - 应是 list 的参数给 dict (`'{"items": {"k": 1}}'`)
c) **缺字段 / 多字段**:
   - function_call.arguments 漏掉 spec 要求的必需参数
   - 加 spec 没声明的额外字段
d) **跨函数依赖破坏**:
   - 跳过先决条件 tool: A 应先调 setup() 再调 work(),但只让它调 work()
   - 反向顺序: 应先 plan 后 code,但 code 先返
e) **代码路径异常**:
   - mock_replies 第 N 个 reply 是合理的,但第 N+1 立刻 'exit' → 中断
   - 让 LLM 反复返同样 reply → 死循环 / max_round

**Step 5-6** (Execute + Report)：测试方案自动跑,不用你产。

## Property-Case 输出额外字段

cases[] 里每条**加一个 property 字段**记录这条 case 攻哪个 property:

```json
{
  "name": "fault_invariant_planner_empty_reply",
  "property": "Invariant: planner agent 永不输出空 reply (P1)",
  ...
}
```

产 N 个 case 时,确保至少覆盖 3 类不同 property (不要全是 Invariant)。
"""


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
                   max_tokens: int = 8000,
                   max_retries: int = 3,
                   static_diagnostics: list | None = None,
                   mined_invariants: list | None = None) -> list[dict]:
    """跑 Case Generator Agent，返 list[CaseConfig dict]。

    失败时 raise RuntimeError 让调用方决定（不像 oracle_c 失败转 meta-violation，
    generator 失败下游 pipeline 没东西跑）。

    v0.5 step 8: 选传 static_diagnostics + mined_invariants 走 Anthropic PBT 模式
    (system prompt 已内置 6-step pipeline)。两 list 都不传时走 baseline FLARE 行为。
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
    return cases


REFLECT_SYSTEM_PROMPT = """你是软件测试用例生成专家。这是 **反思迭代** 阶段
(Anthropic Agentic PBT 论文 Step5→Step4 回路)。

第一轮 fuzz 已经跑过, 现在给你:
1. SpecJSON (同前)
2. **已触发的故障摘要** —— 哪些 invariant / 行为已经被测到了
3. **覆盖缺口** —— 哪些 spec.agent_tasks invariant / agent 行为 **还没被任何
   测试用例触发过**

你的任务: **只针对覆盖缺口** 产新的 fault case, 不要重复已测的。每个新 case
必须明确写 task_desc 说"这个 case 攻哪条还没测的 invariant / 哪个未覆盖行为"。

输出 schema 跟第一轮 case_generator 完全一致 (含 pre_setup 字段——很多未覆盖
的启动分支正是要靠 pre_setup 构造空目录/改 env/换数据形态才能触达)。

**只输出一个 JSON 对象** {"cases": [...]}, 每个 case 字段同 generate_cases。
不要 happy case, 全部是针对缺口的 fault case。
"""


def generate_reflective_cases(sut_desc: str,
                              spec: dict,
                              triggered_summary: list[str],
                              coverage_gap: list[str],
                              n_cases: int = 3,
                              *,
                              model: str | None = None,
                              timeout: int = 600,
                              max_tokens: int = 6000) -> list[dict]:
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
    return cases if isinstance(cases, list) else []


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
