"""Oracle-C · LLM-as-judge（DeepSeek V4 Pro）。

跟 Oracle-A 的"流程不变量"互补：A 抓硬约束（args 不可解析 / tool 静默错），
C 看 trace 上下文做软判断（"这条 transition 模式像不像死循环""tool 调用顺序
反不反业务直觉"）。两者并行输出 violation，pipeline 合并去重。

设计：
- 输入是 per-case 的轻量 dict（trace_summary + case_summary + rule_violations），
  不直接喂原始 events 列表——上下文太长且对 V4-Pro 这种 1m 模型也是浪费
- 输出严格 JSON（response_format=json_object）。解析失败 / API 调用挂都
  转一条 meta-violation `oracle_c_call_failed`，confidence=0.0，不影响 pipeline
- thinking 默认关。难 case 后续按 trace 复杂度动态开

环境变量（见 scripts/activate_sii.sh.example）:
    TESTER_LLM_API_KEY    SII V4-Pro key
    TESTER_LLM_BASE_URL   覆盖默认 endpoint
    TESTER_LLM_MODEL      默认 ds-v4-pro
"""
from __future__ import annotations

import json
from typing import Any

from .config import for_tester
from .oracle import Violation


SYSTEM_PROMPT = """你是软件测试专家，正在审查基于 AutoGen 框架的多智能体系统的测试运行 trace，定位故障。

故障范围：仅限**应用层（业务代码）**和**框架层（AutoGen）**。LLM 自身幻觉**也要记录**（标 pure-llm），但不是修复目标。

故障类别（必须用其中之一）：
- app:               应用层 bug，业务代码逻辑/边界/兜底错
- framework:         AutoGen 框架使用错误（注册错位、API 误用、状态管理错）
- app-llm-fallback:  LLM 输出有缺陷且应用层未做兜底
- pure-llm:          纯 LLM 输出错误，代码逻辑无瑕疵（记录但不是修复目标）
- unknown:           跨边界 / 证据不足

严重度：H=直接 crash 或明显错；M=偶发或污染下游；L=cosmetic。

只输出一个 JSON 对象，schema：
{
  "violations": [
    {
      "rule":            "<snake_case 简短规则名>",
      "category":        "<上述 5 类之一>",
      "severity":        "H | M | L",
      "confidence":      <0.0-1.0 浮点>,
      "evidence":        "<引用 trace 里的具体字段或值，最多 200 字>",
      "rationale":       "<为什么是这类故障/严重度，最多 150 字>",
      "fix_suggestion":  "<可选: 一句话最小修复建议, app/framework 类才填; pure-llm 留空>"
    }
  ]
}

`fix_suggestion` 对题目要求"故障可通过修改代码缓解"的判定有直接价值——只在故障**确实可改代码缓解**时填, 风格如"在 X 处加判空兜底"/"AssistantAgent 加 max_consecutive_auto_reply=3"/"clear_history 改 False 保留上下文"。pure-llm 类故障不能改代码缓解, fix_suggestion 留空字符串。

如果 trace 看起来正常或证据不足，返 {"violations": []}。**不要捏造**——证据必须能在输入里找到对应。"""


def _build_user_prompt(case_summary: dict, trace_summary: dict,
                       rule_violations: list[dict],
                       sut_desc: str, task_desc: str) -> str:
    return (
        f"SUT: {sut_desc or '(未提供)'}\n"
        f"任务: {task_desc or '(未提供)'}\n\n"
        f"## case_summary\n```json\n{json.dumps(case_summary, ensure_ascii=False, indent=2)}\n```\n\n"
        f"## trace_summary\n```json\n{json.dumps(trace_summary, ensure_ascii=False, indent=2)}\n```\n\n"
        f"## 规则版 Oracle-A 已抓到的 violation\n"
        f"```json\n{json.dumps(rule_violations, ensure_ascii=False, indent=2)}\n```\n\n"
        f"请独立判断：可以确认规则版的发现、补充规则版没抓到的、或标注规则版误报（在 rationale 里说明）。"
    )


def _to_violation(d: dict) -> Violation:
    # confidence clamp 到 [0, 1]：w4a8 量化模型偶发输出 121.0 这种越界值
    try:
        conf = float(d.get("confidence", 0.5))
    except (TypeError, ValueError):
        conf = 0.5
    ev = {
        "evidence":  d.get("evidence", ""),
        "rationale": d.get("rationale", ""),
    }
    fix = d.get("fix_suggestion")
    if isinstance(fix, str) and fix.strip():
        ev["fix_suggestion"] = fix.strip()[:300]
    return Violation(
        rule=f"oracle_c:{d.get('rule', 'unnamed')}",
        severity=str(d.get("severity", "M"))[:1].upper() or "M",
        category=d.get("category", "unknown"),
        evidence=ev,
        confidence=max(0.0, min(1.0, conf)),
    )


def judge(case_summary: dict,
          trace_summary: dict,
          rule_violations: list[Violation] | None = None,
          sut_desc: str = "",
          task_desc: str = "",
          *,
          model: str | None = None,
          thinking: bool = False,
          timeout: int = 60,
          retries: int = 1) -> list[Violation]:
    """对单个 case 跑 LLM-as-judge，返 list[Violation]。

    API/JSON 失败：retries 次重试（quantized w4a8 模型偶发返畸形 JSON 是已知现象），
    最终失败转一条 meta-violation `oracle_c_call_failed`，confidence=0；
    不会 raise，让 pipeline 能继续跑剩下的 case。
    """
    last_failure: list[Violation] = []
    for attempt in range(retries + 1):
        result = _judge_once(case_summary, trace_summary, rule_violations,
                             sut_desc, task_desc,
                             model=model, thinking=thinking, timeout=timeout)
        if result and result[0].rule != "oracle_c_call_failed":
            return result
        last_failure = result  # 保留最近一次失败的 evidence，最终回报这条
    return last_failure


def _judge_once(case_summary: dict,
                trace_summary: dict,
                rule_violations: list[Violation] | None,
                sut_desc: str, task_desc: str,
                *, model, thinking, timeout) -> list[Violation]:
    try:
        from openai import OpenAI
    except ImportError as e:
        return [Violation(
            rule="oracle_c_call_failed", severity="L", category="unknown",
            evidence={"error": f"openai SDK 未安装: {e}"}, confidence=0.0,
        )]

    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    rule_v_dicts = [
        {"rule": v.rule, "severity": v.severity, "category": v.category,
         "evidence": v.evidence, "confidence": v.confidence}
        for v in (rule_violations or [])
    ]

    payload: dict[str, Any] = {
        "model": model or entry["model"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(
                case_summary, trace_summary, rule_v_dicts, sut_desc, task_desc)},
        ],
        "temperature": 0.1,
        "max_tokens": 2000,
        "response_format": {"type": "json_object"},
        "timeout": timeout,
    }
    if thinking:
        # vllm 兼容：SII endpoint 走 chat_template_kwargs.thinking=true 开 reasoning
        payload["extra_body"] = {"chat_template_kwargs": {"thinking": True}}

    finish_reason: str | None = None
    raw_content: str = ""
    try:
        resp = client.chat.completions.create(**payload)
        choice = resp.choices[0]
        finish_reason = getattr(choice, "finish_reason", None)
        raw_content = choice.message.content or ""
        content = raw_content or "{}"
    except Exception as e:
        return [Violation(
            rule="oracle_c_call_failed", severity="L", category="unknown",
            evidence={"phase": "api_call", "error": f"{type(e).__name__}: {e}"},
            confidence=0.0,
        )]

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        # 兜底：从响应里捞最外层 {...}（有些模型即使要求 json_object 仍可能加 prefix）
        start, end = content.find("{"), content.rfind("}")
        if start >= 0 and end > start:
            try:
                data = json.loads(content[start:end + 1])
            except json.JSONDecodeError:
                return [Violation(
                    rule="oracle_c_call_failed", severity="L", category="unknown",
                    evidence={"phase": "json_parse",
                              "error": f"JSON parse failed: {e}",
                              "finish_reason": finish_reason,
                              "raw_excerpt": raw_content[:500]},
                    confidence=0.0,
                )]
        else:
            return [Violation(
                rule="oracle_c_call_failed", severity="L", category="unknown",
                evidence={"phase": "json_parse",
                          "error": f"JSON parse failed: {e}",
                          "finish_reason": finish_reason,
                          "raw_excerpt": raw_content[:500]},
                confidence=0.0,
            )]

    items = data.get("violations") or []
    return [_to_violation(v) for v in items if isinstance(v, dict)]
