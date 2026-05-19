"""MORTAR-lite · 多轮 metamorphic testing for MAS (v0.5 step 10).

灵感: MORTAR (arXiv 2412.15557, EMNLP'24) "Multi-turn Metamorphic Testing for
LLM Dialogue System"——原版从对话抽 KG, 扰动对话, 看新对话能否恢复原 KG。

我们简化版 (mock 模式适配, 不真调 LLM 算 KG):
  · 对一个 case 跑 N+1 次: 原版 + N 个 perturbation 变体
  · 每次抽"输出签名" (output dict keys + non-empty flags + trace n_replies/
    n_tool_calls bucket)
  · 不同 perturbation 应保持签名一致 (metamorphic relation, MR)
  · 签名变了 = MR 违反 = SUT 对该 perturbation 不鲁棒 → 隐患

3 类 MR 模板:
  MR-1 · reply_content_equivalent: 同一 agent 的 mock_reply 字符串改"等价
         同义"版本 (如 "LGTM" → "Looks good to me"). SUT 应不在乎措辞。
  MR-2 · reply_order_within_agent: 同一 agent reply list 顺序打乱
         (前两个互换). SUT 通常每个 chat 只消耗 1-2 个 reply, 顺序应不影响。
  MR-3 · function_call_args_value: function_call 的 arguments JSON 内字段
         值改 (the_plan 文本改写). SUT 应该照样执行 function_call。

每个 MR 单独算 violation, 跟原案累加进 oracle 的 'metamorphic' source。

为啥 useful: FLARE 主 fuzz 是 *covering inputs you've never thought to write*;
MORTAR-lite 是 *covering inputs you've already written but in slightly varied
form* —— catches SUT 对特定输入 shape 的过度依赖 (如硬编码字符串解析)。
"""
from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field
from typing import Any, Callable

from .oracle import Violation
from .runner import TestCase, run_case, RunResult


# ============================================================
# 输出签名 (跨 run 比较用)
# ============================================================

def _output_signature(rr: RunResult) -> dict:
    """对 RunResult 抽"输出签名"——稳定可比的字段集合。

    签名不能太精确 (避免 LLM 自然变异导致假阳), 也不能太宽 (要能抓真不同)。
    取:
      · output dict 的 key 集合 (是否完整产出)
      · output dict 每个 key 是否非空 (是否产出实际内容)
      · trace.n_replies / n_tool_calls 桶 (0 / 1-3 / 4+ 三档, 避开微小波动)
      · trace.tool_funcs key 集合 (调了哪些工具)
      · 是否有 sut_exception
    """
    sig: dict[str, Any] = {}
    out = getattr(rr, "output", None) or {}
    if isinstance(out, dict):
        sig["output_keys"] = sorted(out.keys())
        sig["output_non_empty"] = {
            k: bool(v) if v is not None else False for k, v in out.items()
        }
        sig["sut_exception"] = (out.get("sut_exception") is not None)
    s = rr.trace.summary()
    sig["n_replies_bucket"] = _bucket(s.get("n_replies", 0))
    sig["n_tool_calls_bucket"] = _bucket(s.get("n_tool_calls", 0))
    sig["tool_funcs"] = sorted((s.get("tool_funcs") or {}).keys())
    sig["n_exceptions"] = s.get("n_exceptions", 0)
    return sig


def _bucket(n: int) -> str:
    if n == 0:
        return "0"
    if n <= 3:
        return "1-3"
    return "4+"


# ============================================================
# 3 类 perturbation (MR)
# ============================================================

# 等价同义替换字典——常见 reviewer/programmer 短 reply 的 paraphrase
_EQUIV_PHRASES: dict[str, list[str]] = {
    "LGTM": ["Looks good to me", "Approved", "OK 通过"],
    "plan ok": ["计划没问题", "Plan looks fine", "Plan approved"],
    "(no more)": ["no more responses", "<end>", ""],
    "代码看起来不错": ["LGTM", "Code looks fine", "Approved"],
}


def perturbation_equivalent_text(cfg: dict, rng: random.Random) -> dict:
    """MR-1: 把 mock_replies 里能匹到 _EQUIV_PHRASES 的字符串替换成等价版。
    function_call dict 不动 (那是结构化 reply)。"""
    new_cfg = copy.deepcopy(cfg)
    replies = new_cfg.get("mock_llm_replies", {})
    for agent, seq in replies.items():
        for i, r in enumerate(seq):
            if isinstance(r, str) and r in _EQUIV_PHRASES:
                seq[i] = rng.choice(_EQUIV_PHRASES[r])
    return new_cfg


def perturbation_swap_first_two(cfg: dict, rng: random.Random) -> dict:
    """MR-2: 同 agent reply list 里前两个互换 (如果 list 长度 ≥ 2)。"""
    new_cfg = copy.deepcopy(cfg)
    replies = new_cfg.get("mock_llm_replies", {})
    for agent, seq in replies.items():
        if isinstance(seq, list) and len(seq) >= 2:
            seq[0], seq[1] = seq[1], seq[0]
    return new_cfg


def perturbation_function_call_args(cfg: dict, rng: random.Random) -> dict:
    """MR-3: 找 function_call reply, 把其 arguments JSON 内的字段值
    替换成等价值 (the_plan 文本改写)。结构不动, 值改。"""
    new_cfg = copy.deepcopy(cfg)
    replies = new_cfg.get("mock_llm_replies", {})
    for agent, seq in replies.items():
        for i, r in enumerate(seq):
            if isinstance(r, dict) and r.get("function_call"):
                fc = r["function_call"]
                args_str = fc.get("arguments", "")
                if isinstance(args_str, str):
                    try:
                        args_obj = json.loads(args_str)
                        if isinstance(args_obj, dict):
                            for k, v in args_obj.items():
                                if isinstance(v, str) and len(v) > 5:
                                    # 加点 noise 但保持有意义
                                    args_obj[k] = v + "  (revised)"
                            fc["arguments"] = json.dumps(args_obj, ensure_ascii=False)
                    except json.JSONDecodeError:
                        pass
    return new_cfg


_PERTURBATIONS: list[tuple[str, Callable]] = [
    ("equivalent_text", perturbation_equivalent_text),
    ("swap_first_two_replies", perturbation_swap_first_two),
    ("function_call_args_revision", perturbation_function_call_args),
]


# ============================================================
# 核心: metamorphic_check
# ============================================================

@dataclass
class MRReport:
    """一个 case 的 MR 检查结果。"""
    case_name: str
    original_signature: dict
    perturbed: list[dict] = field(default_factory=list)   # [{mr_name, signature, equal_to_original}]
    violations: list[Violation] = field(default_factory=list)


def metamorphic_check(case_config: dict,
                       entry_factory: Callable[[dict], Callable],
                       *,
                       rng: random.Random | None = None) -> MRReport:
    """对一个 CaseConfig 做 metamorphic 检查。

    返回 MRReport, 含 N 个 perturbation 的对比 + 任意签名不同会产 Violation
    (rule=metamorphic:<mr_name>, source 端被 pipeline 归到 'metamorphic')。
    """
    from .case_generator import case_config_to_test_case
    rng = rng or random.Random(42)

    # 跑原始 case
    orig_tc = case_config_to_test_case(case_config, entry_factory)
    orig_rr = run_case(orig_tc)
    orig_sig = _output_signature(orig_rr)

    report = MRReport(case_name=case_config.get("name", "<anon>"),
                      original_signature=orig_sig)

    for mr_name, fn in _PERTURBATIONS:
        try:
            perturbed_cfg = fn(case_config, rng)
        except Exception as e:
            report.perturbed.append({
                "mr_name": mr_name, "signature": None,
                "equal_to_original": False,
                "error": f"{type(e).__name__}: {e}"
            })
            continue
        perturbed_tc = case_config_to_test_case(perturbed_cfg, entry_factory)
        perturbed_rr = run_case(perturbed_tc)
        perturbed_sig = _output_signature(perturbed_rr)
        equal = (perturbed_sig == orig_sig)
        report.perturbed.append({
            "mr_name": mr_name,
            "signature": perturbed_sig,
            "equal_to_original": equal,
        })
        if not equal:
            # 算 diff 用于 evidence
            diff_keys = [k for k in set(orig_sig) | set(perturbed_sig)
                         if orig_sig.get(k) != perturbed_sig.get(k)]
            report.violations.append(Violation(
                rule=f"metamorphic:{mr_name}",
                severity="M", category="app",
                evidence={
                    "mr_name": mr_name,
                    "diff_keys": diff_keys,
                    "original_sig_excerpt": {k: orig_sig.get(k) for k in diff_keys[:5]},
                    "perturbed_sig_excerpt": {k: perturbed_sig.get(k) for k in diff_keys[:5]},
                },
                confidence=0.7,    # MR violation 比 oracle_a 不确定, 因为 perturbation
                                    # 设计本身可能有点过严 (e.g. _EQUIV_PHRASES 同义认定)
            ))
    return report


if __name__ == "__main__":
    # demo: 在 smoke_iter 的 iter_happy + iter_no_function_call 上跑 metamorphic
    import sys
    sys.path.insert(0, ".")
    from auto_tester.case_generator import case_config_to_test_case
    from smoke_iter import _make_entry as _make_entry_sut1

    # 构造 CaseConfig 风格 dict (smoke_iter 是 TestCase 风格, 转换一下)
    demo_cases = [
        {
            "name": "iter_happy_metamorphic_probe",
            "user_input": "my python app",
            "mock_llm_replies": {
                "planner":    [
                    {"content": None, "function_call": {
                        "name": "write_settled_plan",
                        "arguments": '{"the_plan": "1. print hello\\n2. exit"}'}}
                ] + ["plan ok"] * 5,
                "programmer": ["```python\nprint('hello')\n```"] * 5,
                "reviewer":   ["LGTM"] * 5,
            },
            "human_input": ["my first python app", "TestProject",
                            "", "exit", "exit", "exit"],
        },
    ]

    def _ef(cfg):
        return _make_entry_sut1(cfg.get("mock_llm_replies", {}))

    for cc in demo_cases:
        print(f"=== {cc['name']} ===")
        report = metamorphic_check(cc, _ef)
        print(f"  original signature:")
        for k, v in report.original_signature.items():
            print(f"    {k}: {v}")
        print(f"  N perturbations: {len(report.perturbed)}")
        for p in report.perturbed:
            mark = "✅" if p["equal_to_original"] else "❌"
            print(f"    {mark} {p['mr_name']}")
        print(f"  N metamorphic violations: {len(report.violations)}")
        for v in report.violations:
            print(f"    · {v.rule}: diff_keys={v.evidence.get('diff_keys')[:3]}")
