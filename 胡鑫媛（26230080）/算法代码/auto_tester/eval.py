"""评测脚本：把 fuzz_report.violations 跟 bugs_suspected.md ground truth 对照，
算 precision / recall / F1。命题"故障报告含真实故障与误报"的量化指标。

输入：
  - fuzz_report.json (或 pipeline 产的 report.json) 的 violations[]
  - GROUND_TRUTH 内嵌的机器可读 bug 清单（bugs_suspected.md 摘录 + keywords）

输出：
  - per-SUT report：每条 ground truth 是否命中，每条 violation 是否匹配
  - metrics：precision / recall / F1（lower-bound precision，未命中 GT 的
    violation 可能是新 bug 也可能是误报，需要 review）

注意 ground truth 是 v0 静态分析，不是命题方真实预埋清单——评审会用他们自己的
预埋清单算最终分。这里指标用于自测调参 + 报告时展示方法学。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


# ============================================================
# Ground truth: bugs_suspected.md 机器可读版（H/M 主要 + L 死代码备查）
# ============================================================

GROUND_TRUTH: dict[str, list[dict]] = {
    # SUT 1 in 当前项目结构 = AutoGen_IterativeCoding（bugs_suspected.md SUT 2 部分 + DEVLOG I-19）
    "sut1": [
        {"id": "I-01", "severity": "M", "category": "app-llm-fallback",
         "keywords": ["fence", "```py", "[6:]", "slicing", "undefined", " nt",
                      "script_v1", "required:script_v1", "non_empty:script_v1"],
         "desc": "code_message[6:] 硬编码假设 ```python fence；遇 ```py 切错; 下游 script_v1 缺失/空"},
        {"id": "I-02", "severity": "H", "category": "app",
         "keywords": ["max(version", "ValueError", "empty list"],
         "desc": "max(version_numbers) 空列表 → ValueError"},
        {"id": "I-03", "severity": "H", "category": "app",
         "keywords": ["user_selection[0]", "IndexError", "empty input"],
         "desc": "int(user_selection[0]) 空输入索引"},
        {"id": "I-04", "severity": "H", "category": "app-llm-fallback",
         "keywords": ["write_settled_plan", "function_call", "master_plan",
                      "MasterPlan.txt", "function call", "no_function_call"],
         "desc": "planner 跳 function call → master_plan 不存在 → TypeError"},
        {"id": "I-05", "severity": "L", "category": "framework",
         "keywords": ["function_map", "llm_config.functions", "declaration",
                      "declared_by", "undeclared"],
         "desc": "function_map 注册 vs llm_config 声明的搭配习惯"},
        {"id": "I-08", "severity": "M", "category": "app",
         "keywords": ["AUTOGEN_USE_DOCKER", "docker", "code_execution_config"],
         "desc": "code_execution_config 不显式 use_docker=False"},
        {"id": "I-09", "severity": "L", "category": "app",
         "keywords": ["AndyTools", "ManualManager", "未被引用", "dead code", "unreferenced"],
         "desc": "AndyTools.py 死代码"},
        {"id": "I-10", "severity": "M", "category": "framework",
         "keywords": ["select_speaker", "input(", "blocking"],
         "desc": "AndyTools.select_speaker 用 input() 阻塞"},
        {"id": "I-15", "severity": "M", "category": "framework",
         "keywords": ["AUTOGEN_USE_DOCKER", "docker", "code_execution"],
         "desc": "ag2 0.12 默认 use_docker=True 不显式时挂"},
        {"id": "I-16", "severity": "M", "category": "framework",
         "keywords": ["request_timeout", "LLMConfig.dropped", "dropped"],
         "desc": "request_timeout kwarg 不再认"},
        {"id": "I-17", "severity": "M", "category": "framework",
         "keywords": ["LLMConfig.dropped:model", "model dropped"],
         "desc": "model 顶层 kwarg 不再认"},
        {"id": "I-18", "severity": "M", "category": "app",
         "keywords": ["write_settled_plan", "execute_function.none_content",
                      "no return", "None content"],
         "desc": "write_settled_plan 没 return → function result None"},
        {"id": "I-19", "severity": "M", "category": "app",
         "keywords": ["empty reply", "agent_emitted_empty_reply", "programmer",
                      "code_message[0]", "shim_bypassed"],
         "desc": "programmer 空 reply / code_message[0] IndexError"},
        # === v0.5 step 10b cold-audit 补充 ===
        {"id": "I-13", "severity": "M", "category": "app-llm-fallback",
         "keywords": ["last_message", "['content']", "None", "TypeError",
                      "self.coder.last_message", "self.reviewer.last_message"],
         "desc": "run() 里 last_message()['content'] 取值不防 None (cold audit 新发现)"},
        # === v0.5 step 23 review 补充: mas_ir 抓到的 4 处 framework 隐患, 跟 sut3 F-08/F-09 同类 ===
        {"id": "I-20", "severity": "M", "category": "framework",
         "keywords": ["max_consecutive_auto_reply", "missing_max_consecutive_auto_reply"],
         "desc": "manager/planner/coder/reviewer 4 agent 都没设 max_consecutive_auto_reply (IterativeTools.py:18/26/89/103); 跨 ag2 版本框架默认值不稳定 (F-08/F-09 同类隐患)"},
    ],

    # SUT 2 = research-agents (bugs_suspected.md "SUT 1" 段 R-01~R-09 全 9 条)
    # 早期为简化 GT 只填了 R-07/R-09; 现按 bugs_suspected.md 补全, recall 分母才真实
    "sut2": [
        {"id": "R-01", "severity": "M", "category": "app",
         "keywords": ["BROWSERLESS_API_KEY", "SERP_API_KEY", "AIRTABLE_API_KEY",
                      "OAI_CONFIG_LIST", "api_key", "missing key", "401"],
         "desc": "BROWSERLESS_API_KEY/SERP_API_KEY/AIRTABLE_API_KEY/OAI_CONFIG_LIST 缺一不报错, 调 tool 才挂"},
        {"id": "R-02", "severity": "M", "category": "app",
         "keywords": ["web_scraping", "non-200", "print", "return None", "result_preview",
                      "None pollution"],
         "desc": "web_scraping HTTP 非 200 只 print 不 return → None 污染下游"},
        {"id": "R-03", "severity": "L", "category": "app",
         "keywords": ["brwoserless", "browserless", "typo", "spelling"],
         "desc": "brwoserless_api_key 拼写错"},
        {"id": "R-04", "severity": "M", "category": "app",
         "keywords": ["config_list_from_json", "OAI_CONFIG_LIST", "FileNotFoundError",
                      "cwd", "hardcoded path"],
         "desc": "config_list_from_json 假设 cwd 有 OAI_CONFIG_LIST 文件, 路径硬编码"},
        {"id": "R-05", "severity": "H", "category": "app-llm-fallback",
         "keywords": ["is_termination_msg", "TERMINATE", "msg['content']", "content None",
                      "TypeError", "None content"],
         "desc": "is_termination_msg 检查 'TERMINATE' in msg['content'], content None 时 TypeError"},
        {"id": "R-06", "severity": "L", "category": "framework",
         "keywords": ["max_consecutive_auto_reply", "human_input_mode", "ALWAYS",
                      "1 round", "transition short"],
         "desc": "max_consecutive_auto_reply=1 + human_input_mode=ALWAYS, mock input 后 1 轮就退"},
        {"id": "R-07", "severity": "H", "category": "app",
         "keywords": ["assistant_id", "GPTAssistantAgent", "asst_"],
         "desc": "GPTAssistantAgent(assistant_id='asst_xxx') 三处硬编码, 别人账号下不存在"},
        {"id": "R-08", "severity": "M", "category": "app",
         "keywords": ["max_round=15", "quota", "duration超时", "max_round", "budget"],
         "desc": "max_round=15 × 4 agents × tool calls, 未 mock LLM 时极易 quota 超"},
        {"id": "R-09", "severity": "M", "category": "app",
         "keywords": ["airtable", "401", "Airtable URL", "hardcoded url",
                      "private base"],
         "desc": "hardcoded Airtable URL 指向私有 base, 外人无法访问"},
    ],

    # SUT 3 in 当前项目结构 = financial/simple_autogen（bugs_suspected.md SUT 3 部分）
    "sut3": [
        {"id": "F-01", "severity": "H", "category": "app",
         "keywords": ["roe", "net_income", "negative", "if.*!= 0 else 0"],
         "desc": "负利润公司 ROE 被守卫成 0"},
        {"id": "F-03", "severity": "H", "category": "app",
         "keywords": ["KeyError", "Net Income", "Stockholder", "financials.loc"],
         "desc": "硬编码 .loc 字段名遇 yfinance 变种字段挂"},
        {"id": "F-04", "severity": "H", "category": "app",
         "keywords": ["not_all_zero", "metrics", "全 0", "all zero",
                      "financial_metrics", "silent", "except"],
         "desc": "except 吞异常 → metrics 全 0 静默错误"},
        {"id": "F-05", "severity": "M", "category": "framework",
         "keywords": ["initiate_chat", "clear_history", "context",
                      "last_message", "cross-agent", "context propagation"],
         "desc": "4 个 initiate_chat clear_history=True → 上下文丢失"},
        {"id": "F-06", "severity": "M", "category": "app-llm-fallback",
         "keywords": ["last_message", "content", "None", "function_call"],
         "desc": "last_message()['content'] 为 None 污染下游"},
        {"id": "F-08", "severity": "M", "category": "framework",
         "keywords": ["max_consecutive_auto_reply", "is_termination_msg",
                      "termination"],
         "desc": "UserProxyAgent 没设终止条件"},
        {"id": "F-09", "severity": "M", "category": "framework",
         "keywords": ["max_consecutive_auto_reply", "infinite loop",
                      "reverse_order", "skip"],
         "desc": "AssistantAgent 没 max_consecutive_auto_reply 限制"},
        {"id": "F-12", "severity": "M", "category": "app",
         "keywords": ["except", "raise", "logger.error", "no raise"],
         "desc": "执行分析时出错没 raise → 错误吞了"},
        {"id": "F-13", "severity": "M", "category": "app-llm-fallback",
         "keywords": ["服务繁忙", "稍后再试", "investment_advice",
                      "forbidden_substr", "data_analysis", "empty"],
         "desc": "LLM 返服务繁忙 / 空字段污染下游"},
        # === v0.5 step 10b cold-audit 补充 ===
        {"id": "F-15", "severity": "M", "category": "app",
         "keywords": ["var_95", "VaR", "percentile", "value at risk",
                      "negative", "5% quantile"],
         "desc": "VaR 用 5% 分位数, 变量名 var_95 含义跟下游消费者预期可能不一致 (cold audit)"},
        {"id": "F-16", "severity": "M", "category": "app",
         "keywords": ["max_drawdown", "cumprod", "NaN", "nan"],
         "desc": "max_drawdown cumprod 不防 NaN (cold audit)"},
    ],
}


def _violation_text(v: dict) -> str:
    """提 violation 的所有可匹配文本（rule + evidence）小写。"""
    parts = [v.get("rule", "")]
    ev = v.get("evidence", {})
    if isinstance(ev, dict):
        for val in ev.values():
            parts.append(str(val))
    else:
        parts.append(str(ev))
    return " ".join(parts).lower()


def match_violation(v: dict, gt: dict) -> bool:
    """关键词匹配：violation 文本含 gt 任一关键词（小写不敏感）→ matched。"""
    text = _violation_text(v)
    return any(kw.lower() in text for kw in gt.get("keywords", []))


# ============================================================
# LLM-as-Grader (Stage 3 · S3 替关键词 match, 让 recall/precision 数可信)
# ============================================================

_GRADER_SYSTEM = """你是软件测试评判专家。给你一条 violation (我们的测试方案产的) 和一条 ground-truth bug 描述, 判断这条 violation 是否"命中"该 bug (即两者描述的是同一个真实故障)。

判定原则:
- 命中 = violation 的 rule + evidence 指向的现象与 GT 描述的 bug 是**同一个根因**
- 同一根因可不同表述 (如 GT 说"max(empty)→ValueError", violation 说"empty input crash" 也算命中)
- rule 名不一样不等于不命中——以"现象+根因"为准
- 关键词错位但根因吻合 → 命中
- 关键词重合但根因明显不同 → 不命中

只输出严格 JSON: {"hit": true|false, "reason": "<= 80 字"}"""


def _grade_one(violation: dict, gt: dict, *, model: str | None = None,
               timeout: int = 30) -> bool:
    """单次 LLM 判定 (V4-Pro), 用于替 keyword match。"""
    from openai import OpenAI
    from .config import for_tester
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    user = (
        f"## Violation\n"
        f"rule: {violation.get('rule')}\n"
        f"severity: {violation.get('severity')}\n"
        f"category: {violation.get('category')}\n"
        f"evidence: {json.dumps(violation.get('evidence', {}), ensure_ascii=False)[:600]}\n\n"
        f"## Ground Truth\n"
        f"id: {gt.get('id')}\n"
        f"severity: {gt.get('severity')}\n"
        f"category: {gt.get('category')}\n"
        f"description: {gt.get('desc')}\n"
        f"keywords (仅参考, 不是判定依据): {gt.get('keywords', [])}\n"
    )
    try:
        resp = client.chat.completions.create(
            model=model or entry["model"],
            messages=[{"role": "system", "content": _GRADER_SYSTEM},
                      {"role": "user", "content": user}],
            temperature=0.0, max_tokens=300,
            response_format={"type": "json_object"},
            timeout=timeout,
        )
        data = json.loads(resp.choices[0].message.content or "{}")
        return bool(data.get("hit"))
    except Exception:
        # LLM 挂时 fallback 到 keyword (诚实保底, 不假成命中)
        return match_violation(violation, gt)


def evaluate(violations: list[dict], sut_key: str,
             include_low_severity: bool = False,
             *, grader: str = "keyword") -> dict:
    """对一个 SUT 的 violations 算 precision / recall / F1。

    grader="keyword" (默认, 离线/便宜): 字符串关键词匹配
    grader="llm"     (Stage 3, 在线, 贵但准): V4-Pro 单对判定, 失败自动 fallback keyword

    include_low_severity=False 时只算 H/M 级 ground truth（L 多为死代码 /
    cosmetic，测试方案抓不到不能扣分）。
    """
    gts_all = GROUND_TRUTH.get(sut_key, [])
    gts = gts_all if include_low_severity else [g for g in gts_all if g["severity"] != "L"]

    def _match(v, gt) -> bool:
        return _grade_one(v, gt) if grader == "llm" else match_violation(v, gt)

    hit_gt_ids: list[str] = []
    gt_to_violations: dict[str, list[str]] = {g["id"]: [] for g in gts}
    for gt in gts:
        for v in violations:
            if _match(v, gt):
                gt_to_violations[gt["id"]].append(v.get("rule", "?"))
        if gt_to_violations[gt["id"]]:
            hit_gt_ids.append(gt["id"])

    matched_violations: list[dict] = []
    unmatched_violations: list[dict] = []
    for v in violations:
        if any(_match(v, gt) for gt in gts):
            matched_violations.append(v)
        else:
            unmatched_violations.append(v)

    recall = len(hit_gt_ids) / len(gts) if gts else 0.0
    # lower-bound precision：unmatched violation 可能是新 bug 也可能是误报
    precision_lb = len(matched_violations) / len(violations) if violations else 0.0
    f1_lb = (2 * precision_lb * recall / (precision_lb + recall)
             if (precision_lb + recall) > 0 else 0.0)

    return {
        "sut":                       sut_key,
        "include_low_severity":      include_low_severity,
        "n_ground_truth":            len(gts),
        "n_violations":              len(violations),
        "n_matched_violations":      len(matched_violations),
        "n_unmatched_violations":    len(unmatched_violations),
        "hit_ground_truth_ids":      sorted(hit_gt_ids),
        "missed_ground_truth_ids":   sorted([g["id"] for g in gts if g["id"] not in hit_gt_ids]),
        "gt_to_matched_rules":       {k: sorted(set(rs)) for k, rs in gt_to_violations.items() if rs},
        "recall":                    round(recall, 3),
        "precision_lower_bound":     round(precision_lb, 3),
        "f1_lower_bound":            round(f1_lb, 3),
    }


def render_markdown(result: dict, report_label: str = "") -> str:
    """把 evaluate() 结果转 Markdown 给评审看。"""
    md = [
        f"# Eval Report — {result['sut']}{' · ' + report_label if report_label else ''}",
        "",
        f"- ground truth bugs (excl. L severity by default): **{result['n_ground_truth']}**",
        f"- violations reported:                              **{result['n_violations']}**",
        f"- recall:                                           **{result['recall']:.3f}** "
        f"({len(result['hit_ground_truth_ids'])}/{result['n_ground_truth']} GT hit)",
        f"- precision (lower bound):                          **{result['precision_lower_bound']:.3f}** "
        f"({result['n_matched_violations']}/{result['n_violations']} matched)",
        f"- F1 (lower bound):                                 **{result['f1_lower_bound']:.3f}**",
        "",
        "## Hit ground-truth (recall)",
    ]
    if not result["hit_ground_truth_ids"]:
        md.append("_(none)_")
    else:
        for gt_id in result["hit_ground_truth_ids"]:
            rules = result["gt_to_matched_rules"].get(gt_id, [])
            md.append(f"- **{gt_id}** ← matched by rules: " +
                      ", ".join(f"`{r}`" for r in rules[:3]) +
                      (f" (+{len(rules)-3} more)" if len(rules) > 3 else ""))
    md += ["", "## Missed ground-truth"]
    if not result["missed_ground_truth_ids"]:
        md.append("_(none)_")
    else:
        for gt_id in result["missed_ground_truth_ids"]:
            md.append(f"- ❌ **{gt_id}**")
    md += [
        "",
        "## Unmatched violations",
        f"_共 {result['n_unmatched_violations']} 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。"
        "lower-bound precision 假设全是误报，实际更高。_",
    ]
    return "\n".join(md)


def evaluate_from_file(report_path: str | Path, sut_key: str,
                       *, include_low_severity: bool = False) -> dict:
    """从 fuzz_report.json 或 pipeline report.json 读 violations 跑 evaluate。"""
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    violations = report.get("violations", [])
    return evaluate(violations, sut_key, include_low_severity=include_low_severity)
