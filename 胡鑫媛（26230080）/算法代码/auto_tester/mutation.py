"""本管线 Configuration Mutation + Sequence Mutation —— 复现 §3.3 中部。

本管线 原版（真 LLM 模式）4 个 Configuration Mutation 算子：
  - Identity:         不变（对照）
  - Temperature Scaling: 调 LLM temperature
  - Model Family Switching: 换 LLM model family
  - Joint Mutation:   同时改 temp + model

我们 C 双模式实现：
  - **mock 模式**（pipeline 默认）：temp/model 不真用，3 个非 Identity 算子退化为
    "让 V4-Pro 产 mock_replies 序列的不同变体"，保持 target_invariant 与
    human_input 不变。Identity 直接返 seed。
  - **真 LLM 模式**（SUT 侧切真 V4-Flash 跑）：改 seed.llm_config 的 temperature
    / model 字段；当前 CaseConfig schema 还没带 llm_config，留 stub 等 step 2f
    切真 LLM 时再补

Sequence Mutation（§3.3 末尾）：free-form selector 模式下扰 agent 启动顺序。
SUT 1 是 single_chain（user_proxy 依次 initiate_chat），SUT 3 类似；真正
free-form 的 GroupChat-based SUT 才完全适用。当前实现：扰 mock_llm_replies
里 agent 的 dict 顺序 + 提供 reorder hook，留给真 GroupChat SUT 用。
"""
from __future__ import annotations

import json
import random
from enum import Enum
from typing import Any

from .config import for_tester


class MutationOp(str, Enum):
    IDENTITY     = "identity"
    TEMP_SCALING = "temp_scaling"
    MODEL_SWITCH = "model_switch"
    JOINT        = "joint"
    SEQ_REORDER  = "seq_reorder"   # Sequence Mutation


_OP_INSTRUCTIONS = {
    MutationOp.TEMP_SCALING: (
        '对种子 case 的 mock_llm_replies 做"高温度扰动"：保持每条 reply 的'
        '**语义**和**结构**不变（function_call 还是 function_call，文本还是文本，'
        'target_invariant 想触发的 bug 不变），但**表面词汇 / 句长 / 措辞风格**'
        '大幅变化，模拟 LLM 在 temperature=1.5 时的输出风格。'
    ),
    MutationOp.MODEL_SWITCH: (
        '对种子 case 的 mock_llm_replies 做"模型风格切换"：保持每条 reply 的'
        '**语义**不变，但模拟换到另一个 LLM family 后的典型风格变化——例如更冗长 / '
        '更结构化 / 用更多 markdown / 含更多 hedging 词（probably, might, I think...）。'
    ),
    MutationOp.JOINT: (
        '同时做"高温度扰动 + 模型风格切换"：表面词汇 + 句长 + 风格全变，但语义和 '
        'function_call 结构保留，target_invariant 不变。'
    ),
}


SYSTEM_PROMPT = """你是软件测试变异专家，正在为 本管线 风格的 fuzzing 产生测试用例变体（mock 模式）。

## 变异硬约束（绝不可违反）

1. **不**改 target_invariant — 该 case 期望违反的 invariant 必须不变
2. **不**改 user_input / human_input 序列
3. **只**变 mock_llm_replies 序列的内容（每条 reply 的语义级或表面级变化）
4. function_call 类型的 reply 必须保留 `{"content": null, "function_call": {"name": "<同名>", "arguments": "<JSON-string>"}}` 结构；arguments 内部具体值可适度调整但 key 不变

## 输出 schema

**只输出一个 JSON 对象**：

{
  "mutated_case": {
    "name": "<原 name + 后缀，如 _temp / _model / _joint>",
    "task_desc": "<原 task_desc + 在末尾加注 '(<op> mutation of <orig_name>)'>",
    "user_input": "<原值，不变>",
    "mock_llm_replies": {<变体在这里>},
    "human_input": [<原值，不变>],
    "target_invariant": "<原值，不变>",
    "expected_violation_category": "<原值，不变>",
    "mutation_type": "<识别字符串，如 temp_scaling / model_switch / joint>"
  }
}
"""


def _call_llm_mutate(seed: dict, instruction: str,
                     model: str | None, timeout: int) -> dict:
    """实际 LLM 调用：seed + instruction → mutated_case dict。
    失败 raise RuntimeError。

    用 ThreadPoolExecutor 包 future.result(timeout) 强制 wall-clock 超时——
    OpenAI client 自带的 timeout 是 read timeout, 对 reasoning 模型 (持续 stream
    reasoning_content) 不严格生效会 hang。这里 future timeout 是 hard cap。
    """
    import concurrent.futures
    from openai import OpenAI
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    def _do_call():
        return client.chat.completions.create(
            model=model or entry["model"],
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content":
                    f"## 变异指令\n{instruction}\n\n"
                    f"## 种子 case\n```json\n{json.dumps(seed, ensure_ascii=False, indent=2)}\n```"},
            ],
            temperature=0.7,                # mutation 应有随机性
            max_tokens=4000,                # reasoning 模型保守值, 避免吃爆 quota
            response_format={"type": "json_object"},
            timeout=timeout,
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(_do_call)
        try:
            resp = future.result(timeout=timeout + 5)    # 比 client timeout 多 5s 兜底
        except concurrent.futures.TimeoutError:
            raise RuntimeError(f"mutation: hard timeout exceeded {timeout}s (LLM 卡了, 走 fallback)")
    content = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        s, e = content.find("{"), content.rfind("}")
        if s >= 0 and e > s:
            try:
                data = json.loads(content[s:e + 1])
            except json.JSONDecodeError as ex:
                raise RuntimeError(f"mutation: JSON parse failed: {ex}\nraw_excerpt: {content[:400]}")
        else:
            raise RuntimeError(f"mutation: response not JSON\nraw_excerpt: {content[:400]}")
    return data.get("mutated_case") or {}


def mutate_config(seed: dict, op: MutationOp,
                  *, model: str | None = None,
                  timeout: int = 90,
                  retries: int = 1) -> dict:
    """对单个 seed case 跑 Configuration Mutation。

    Identity → trivially 返 seed 的副本（加 _id 后缀避免 name 冲突）。
    其他算子走 LLM 产 mock_replies 变体；LLM 失败 retries 次后返 seed copy
    + name 加 _mut_failed 后缀（让 pipeline 能继续）。
    """
    if op is MutationOp.IDENTITY:
        return {**seed,
                "name": f"{seed.get('name', 'case')}_id",
                "mutation_type": "identity"}

    if op is MutationOp.SEQ_REORDER:
        return mutate_sequence(seed)

    instruction = _OP_INSTRUCTIONS[op]
    last_err: Exception | None = None
    for _ in range(retries + 1):
        try:
            mut = _call_llm_mutate(seed, instruction, model=model, timeout=timeout)
            if mut.get("mock_llm_replies"):
                # 保险：强行不变的字段补回去（防 LLM 偶发改了）
                mut["target_invariant"] = seed.get("target_invariant")
                mut["expected_violation_category"] = seed.get("expected_violation_category")
                mut["human_input"] = seed.get("human_input", ["exit"])
                mut["user_input"] = seed.get("user_input", "")
                # pre_setup 是 SUT 启动条件 (空目录/env/数据形态), 变 reply 内容
                # 不该改它——否则探索到的启动分支丢失
                mut["pre_setup"] = seed.get("pre_setup") or {}
                mut.setdefault("mutation_type", op.value)
                mut.setdefault("name", f"{seed.get('name','case')}_{op.value}")
                return mut
        except Exception as e:
            last_err = e
    # 兜底
    return {**seed,
            "name": f"{seed.get('name','case')}_{op.value}_failed",
            "mutation_type": f"{op.value}_failed",
            "task_desc": (seed.get("task_desc","") +
                          f" [{op.value} mutation failed: {last_err}]")}


def mutate_sequence(seed: dict) -> dict:
    """Sequence Mutation: 扰 mock_llm_replies 里 agent dict 的迭代顺序。

    对真正 free-form selector (GroupChat) 的 SUT 才有完整意义；对 single_chain
    SUT (SUT 1) 影响有限，但保留接口。**不改 agent 名 / reply 内容**，只重排。
    """
    replies = seed.get("mock_llm_replies") or {}
    keys = list(replies.keys())
    random.shuffle(keys)
    new_replies = {k: replies[k] for k in keys}
    return {**seed,
            "name": f"{seed.get('name','case')}_seq",
            "mutation_type": MutationOp.SEQ_REORDER.value,
            "mock_llm_replies": new_replies,
            "task_desc": (seed.get("task_desc","") + " (sequence-mutated)")}


def mutate_batch(seeds: list[dict],
                 n_variants_per_seed: int = 2,
                 ops: list[MutationOp] | None = None,
                 *, model: str | None = None,
                 seed_rng: int | None = None) -> list[dict]:
    """对一批 seeds 各产 n_variants 个变体。

    ops 默认 [TEMP_SCALING, MODEL_SWITCH, JOINT, SEQ_REORDER]，跳过 Identity
    （Identity 不增加测试空间）。每个 seed 的每个变体从 ops 随机选一个算子。
    """
    if seed_rng is not None:
        random.seed(seed_rng)
    ops = ops or [MutationOp.TEMP_SCALING, MutationOp.MODEL_SWITCH,
                  MutationOp.JOINT, MutationOp.SEQ_REORDER]
    out: list[dict] = []
    for s in seeds:
        for _ in range(n_variants_per_seed):
            op = random.choice(ops)
            out.append(mutate_config(s, op, model=model))
    return out
