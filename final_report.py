"""最终交付故障报告聚合器 —— v0.5 step 13d。

题目 page4 输出要求: "自动化测试方案分别在三个多智能体系统上的测试覆盖率、
生成的故障报告 (包含检测到的真实故障与误报)"。

本脚本**聚合**已有的 FLARE 自动线产出 (runs/v04_flare_sut{1,2,3}/), 整理成
题目要求格式, 不重跑 LLM:
  - 每个 SUT 一份故障报告: 每条 violation 标 来源方法 / 类别 / 严重度 /
    置信度 / 真实故障(匹 GT) or 误报候选(未匹 GT)
  - 每个 SUT 的 7 维测试覆盖率 (从最后 iter sub-report 取 + 跨 iter 并集规模)
  - **只用自动化方案** (FLARE 自动产 + MAS-IR + Daikon + PBT + MORTAR + 反思),
    手工基线 (smoke_iter/finance hand-craft) 不进交付——那是内部沙箱

用法 (先跑完 3 SUT 的 smoke_flare, 再聚合):
    source scripts/activate_sii.sh
    AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut1 5 5
    AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut2 5 5
    AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut3 5 5
    .venv/bin/python final_report.py
    # → runs/final/故障报告_sut{1,2,3}.md + 最终汇总.md
"""
from __future__ import annotations

import json
from pathlib import Path

from auto_tester.eval import GROUND_TRUTH, evaluate, match_violation


SUTS = {
    "sut1": {"name": "AutoGen_IterativeCoding (迭代式代码生成)",
             "flare_dir": "runs/v04_flare_sut1"},
    "sut2": {"name": "research-agents-3.0 (研究类多智能体, 脚本式)",
             "flare_dir": "runs/v04_flare_sut2",
             "fallback": "runs/v05_research/report.json"},
    "sut3": {"name": "autogen-financial-analysis simple_autogen (金融分析)",
             "flare_dir": "runs/v04_flare_sut3"},
}

_SRC_LABEL = {
    "oracle_a":      "流程不变量规则 (Oracle-A)",
    "oracle_c":      "LLM-as-Judge 5 类标签 (V4-Pro)",
    "output_schema": "输出 schema 校验",
    "static_lint":   "MAS-IR 多 pass 静态分析",
    "daikon":        "动态不变量挖掘 (Daikon-lite)",
    "metamorphic":   "蜕变测试 (Oracle-B)",
    "coordination":  "MAS 协作故障结构化检测 (C-*)",
    "shim_trigger":  "兼容 shim 触发 (框架版本问题)",
    "exception":     "未捕获异常",
}


def _load_flare(sut_key: str) -> dict | None:
    """读一个 SUT 的最终 fuzz_report.json (FLARE 自动线产出)。"""
    reg = SUTS[sut_key]
    fr = Path(reg["flare_dir"]) / "fuzz" / "fuzz_report.json"
    if fr.exists():
        return {"kind": "flare", "report": json.loads(fr.read_text(encoding="utf-8")),
                "dir": reg["flare_dir"]}
    fb = reg.get("fallback")
    if fb and Path(fb).exists():
        return {"kind": "pipeline", "report": json.loads(Path(fb).read_text(encoding="utf-8")),
                "dir": str(Path(fb).parent)}
    return None


def _last_iter_coverage(flare_dir: str) -> dict | None:
    """取该 SUT fuzz 目录里最后一个 iter sub-report 的 coverage + aggregate。"""
    fuzz = Path(flare_dir) / "fuzz"
    if not fuzz.exists():
        return None
    iters = sorted([d for d in fuzz.iterdir()
                    if d.is_dir() and (d.name.startswith("iter_")
                                       or d.name.startswith("reflect_"))])
    for d in reversed(iters):
        rp = d / "report.json"
        if rp.exists():
            r = json.loads(rp.read_text(encoding="utf-8"))
            if "coverage" in r:
                return {"coverage": r["coverage"],
                        "aggregate_score": r.get("aggregate_score"),
                        "from": d.name}
    return None


def _classify_violations(violations: list[dict], sut_key: str) -> dict:
    """每条 violation 标 真实故障(匹任一 GT) / 误报候选(未匹 GT)。

    复用 auto_tester.eval.evaluate() 的 hit/miss 计算 (按 GT 独立扫描所有 violation,
    一个 violation 可贡献给多个 GT)——这样跟 smoke_eval.py 永远一致, 不会出现
    `final_report 6/12 vs smoke_eval 8/12` 这种 GT 关键词重叠时的差异。
    """
    gts = [g for g in GROUND_TRUTH.get(sut_key, []) if g["severity"] != "L"]
    er = evaluate(violations, sut_key, include_low_severity=False)

    tp, fp_cand = [], []
    for v in violations:
        matched = [gt["id"] for gt in gts if match_violation(v, gt)]
        rec = {
            "rule": v.get("rule"),
            "source": v.get("source", "?"),
            "severity": v.get("severity"),
            "category": v.get("category"),
            "confidence": v.get("confidence"),
            "case": v.get("case") or v.get("fuzz_case"),
            "matched_gt": matched[0] if matched else None,
            "matched_gt_all": matched,
            "evidence_excerpt": json.dumps(v.get("evidence", {}),
                                           ensure_ascii=False)[:200],
        }
        (tp if matched else fp_cand).append(rec)

    return {
        "n_gt": er["n_ground_truth"],
        "n_gt_hit": len(er["hit_ground_truth_ids"]),
        "hit_gt_ids": er["hit_ground_truth_ids"],
        "missed_gt_ids": er["missed_ground_truth_ids"],
        "真实故障": tp,
        "误报候选": fp_cand,
        "recall": er["recall"],
        "precision_lb": er["precision_lower_bound"],
    }


def _render_sut_md(sut_key: str, data: dict) -> str:
    reg = SUTS[sut_key]
    rep = data["report"]
    violations = rep.get("violations", [])
    cls = _classify_violations(violations, sut_key)
    cov = _last_iter_coverage(data["dir"]) if data["kind"] == "flare" else None
    if cov is None and "coverage" in rep:
        cov = {"coverage": rep["coverage"],
               "aggregate_score": rep.get("aggregate_score"), "from": "pipeline"}

    md = [
        f"# 故障报告 — {sut_key.upper()}: {reg['name']}",
        "",
        f"> 来源: {'FLARE 自动产线 (通用 pipeline)' if data['kind']=='flare' else 'SUT2 适配 pipeline'}",
        f"> 测试方案完全自动化, 从生成用例到本报告无人工干预",
        "",
        "## 1. 测试覆盖率 (7 维自定义指标)",
        "",
    ]
    if cov:
        c = cov["coverage"]
        md.append(f"- **综合覆盖率 (aggregate_score)**: "
                  f"**{cov.get('aggregate_score')}** (取自 {cov['from']})")
        md.append("")
        md.append("| 维度 | 覆盖情况 |")
        md.append("|---|---|")
        for dim in ("agent", "transition", "tool", "tool_param_buckets",
                    "exception_kinds", "code", "output_schema",
                    "fault_class", "unexpected_transitions"):
            v = c.get(dim)
            if isinstance(v, dict) and "ratio" in v:
                cv = v.get("covered", [])
                md.append(f"| {dim} | ratio={v.get('ratio')}, "
                          f"covered={len(cv) if isinstance(cv,list) else cv} 项 |")
            elif isinstance(v, dict):
                md.append(f"| {dim} | {json.dumps(v, ensure_ascii=False)[:120]} |")
            else:
                md.append(f"| {dim} | {json.dumps(v, ensure_ascii=False)[:120]} |")
        # 跨 iter 并集规模
        cum = rep.get("cumulative_covered", {})
        if cum:
            md.append("")
            md.append("跨所有 fuzz iter 累计覆盖 (并集):")
            for k, vs in cum.items():
                md.append(f"- {k}: {len(vs) if isinstance(vs, list) else vs} 项")
    else:
        md.append("_(无覆盖率数据——该 SUT 未跑动态 pipeline)_")

    # 根因聚类: 把 violation 按 (rule, source) 去重, 得到不同根因数
    root_causes: dict[tuple, int] = {}
    for v in violations:
        key = (v.get("rule"), v.get("source", "?"))
        root_causes[key] = root_causes.get(key, 0) + 1
    n_root_causes = len(root_causes)

    md += [
        "",
        "## 2. 故障报告",
        "",
        f"- violation 总数: **{len(violations)}** (按 (rule, 来源) 去重后 = "
        f"**{n_root_causes} 个不同根因簇**)",
        f"- 命中 ground truth (真实故障): **{cls['n_gt_hit']}/{cls['n_gt']}** "
        f"(recall={cls['recall']})",
        f"- precision 下界: **{cls['precision_lb']}** "
        f"(假设所有未匹 GT 的 violation 都是误报, 实际更高)",
        "",
        "### 2.0 根因簇概览 (top 8)",
        "",
        "| 出现次数 | 规则 | 来源方法 |",
        "|---|---|---|",
    ]
    for (rule, src), n in sorted(root_causes.items(), key=lambda x: -x[1])[:8]:
        md.append(f"| {n} | `{rule}` | {_SRC_LABEL.get(src, src)} |")
    md += [
        "",
        "### 2.1 检测到的真实故障 (匹配 ground truth)",
        "",
        "| 命中 GT | 规则 | 来源方法 | 严重度 | 类别 | 置信度 | 证据摘录 |",
        "|---|---|---|---|---|---|---|",
    ]
    # GT-oriented dedup: 每个命中的 GT 显示一条代表 violation。
    # 注意一个 violation 可能匹多个 GT (关键词重叠), 这里按 GT 找代表。
    by_gt: dict[str, list[dict]] = {gid: [] for gid in cls["hit_gt_ids"]}
    for r in cls["真实故障"]:
        for gid in r.get("matched_gt_all", []):
            if gid in by_gt:
                by_gt[gid].append(r)
    for gid in cls["hit_gt_ids"]:
        rs = by_gt.get(gid, [])
        if not rs:
            continue
        r = rs[0]
        md.append(f"| **{gid}** | `{r['rule']}` "
                  f"| {_SRC_LABEL.get(r['source'], r['source'])} "
                  f"| {r['severity']} | {r['category']} | {r['confidence']} "
                  f"| {r['evidence_excerpt'][:80]} |")
    md += [
        "",
        f"### 2.2 误报候选 ({len(cls['误报候选'])} 条, 需人工 review)",
        "",
        "_这些 violation 没匹到 ground truth 关键词。可能是误报, 也可能是 GT 清单"
        "没列的真 bug (cold audit 已证 GT 不全)。precision 下界把它们全算误报。_",
        "",
        "| 规则 | 来源方法 | 严重度 | 类别 | 置信度 |",
        "|---|---|---|---|---|",
    ]
    # 误报候选按 source 去重展示 (同 rule 多次只列一次 + 计数)
    fp_count: dict[tuple, int] = {}
    for r in cls["误报候选"]:
        key = (r["rule"], r["source"], r["severity"])
        fp_count[key] = fp_count.get(key, 0) + 1
    for (rule, src, sev), n in sorted(fp_count.items(), key=lambda x: -x[1])[:25]:
        suffix = f" ×{n}" if n > 1 else ""
        md.append(f"| `{rule}`{suffix} | {_SRC_LABEL.get(src, src)} | {sev} | - | - |")

    md += [
        "",
        "### 2.3 漏报 (ground truth 未被任何方法检出)",
        "",
        (", ".join(f"`{x}`" for x in cls["missed_gt_ids"])
         if cls["missed_gt_ids"] else "_(无——全部 GT 命中)_"),
        "",
    ]
    # 反思迭代记录 (体现 LLM 闭环)
    refl = rep.get("reflect_history", [])
    if refl:
        md += ["## 3. LLM 反思迭代记录 (自动闭环)", "",
               "主 fuzz 循环跑完后, 测试方案自动聚合覆盖缺口喂回 V4-Pro 产针对性补充用例:",
               "",
               "| 轮 | 反思产的 case | 任务 | 新增覆盖Δ | violation |",
               "|---|---|---|---|---|"]
        for h in refl:
            md.append(f"| {h['round']} | {h['case'][:30]} | {h['task_desc'][:50]} "
                      f"| +{h['delta']} | {h['n_violations']} |")
        md.append("")
    return "\n".join(md)


def main() -> None:
    out = Path("runs/final")
    out.mkdir(parents=True, exist_ok=True)

    summary_rows = []
    for sut_key in ("sut1", "sut2", "sut3"):
        data = _load_flare(sut_key)
        if data is None:
            print(f"[{sut_key}] 无 FLARE 产出 (先跑 smoke_flare.py {sut_key}) — 跳过")
            summary_rows.append((sut_key, "未运行", "-", "-", "-", "-"))
            continue
        cls = _classify_violations(data["report"].get("violations", []), sut_key)
        md = _render_sut_md(sut_key, data)
        p = out / f"故障报告_{sut_key}.md"
        p.write_text(md, encoding="utf-8")
        print(f"[{sut_key}] → {p}  "
              f"(recall={cls['recall']} {cls['n_gt_hit']}/{cls['n_gt']}, "
              f"viol={len(data['report'].get('violations', []))})")
        summary_rows.append((
            sut_key, reg_name(sut_key),
            f"{cls['n_gt_hit']}/{cls['n_gt']}",
            cls["recall"], cls["precision_lb"],
            len(data["report"].get("violations", [])),
        ))

    # 汇总
    sm = [
        "# 最终汇总 — 自动化测试方案在 3 个多智能体系统上的结果",
        "",
        "> 测试方案: **规约引导的配置变异测试管线** (spec_agent → case_generator[属性测试] →",
        "> 覆盖率引导 fuzz → 7 源诊断 (流程不变量/蜕变/LLM-as-Judge/动态不变量/静态/output_schema/**MAS 协作故障 C-***) →",
        "> LLM 反思迭代闭环), 对任意 AutoGen MAS 走同一全自动流程, 无人工干预。",
        "> **手工基线不计入** (内部沙箱用, 见 DEVLOG)。",
        "",
        "| SUT | 系统 | GT 命中 | recall | precision_lb | violation 数 |",
        "|---|---|---|---|---|---|",
    ]
    for r in summary_rows:
        sm.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |")
    sm += [
        "",
        "## 说明",
        "- **recall**: 检出的预埋缺陷数 / 已知缺陷总数 (ground truth 见 bugs_suspected.md,",
        "  经独立 V4-Pro cold audit + pylint 交叉验证, 详见 docs/客观评估报告.md)",
        "- **precision_lb**: 下界——假设所有未匹 GT 的 violation 全是误报, 实际更高",
        "- ground truth 是自整理清单, 非 SII 官方预埋清单; SII 评测以官方清单为准",
        "- 每个 SUT 的详细故障报告 (真实故障 / 误报候选 / 漏报 / 覆盖率) 见",
        "  `runs/final/故障报告_sut{1,2,3}.md`",
    ]
    (out / "最终汇总.md").write_text("\n".join(sm), encoding="utf-8")
    print(f"\n汇总 → {out}/最终汇总.md")
    print("\n" + "\n".join(sm[7:7 + 1 + 1 + len(summary_rows)]))


def reg_name(sut_key: str) -> str:
    return SUTS[sut_key]["name"]


if __name__ == "__main__":
    main()
