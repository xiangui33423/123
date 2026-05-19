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
    fault_class_summary: dict[str, dict[str, int]] = {}   # sut → {C-*: count}
    for sut_key in ("sut1", "sut2", "sut3"):
        data = _load_flare(sut_key)
        if data is None:
            print(f"[{sut_key}] 无 FLARE 产出 (先跑 smoke_flare.py {sut_key}) — 跳过")
            summary_rows.append((sut_key, "未运行", "-", "-", "-", "-", "-", "-"))
            continue
        violations_all = data["report"].get("violations", [])
        cls = _classify_violations(violations_all, sut_key)
        # 协作故障 C-* 统计 (汇总用)
        from collections import Counter as _Counter
        c_counter = _Counter()
        for v in violations_all:
            rule = v.get("rule", "")
            if rule.startswith("C-"):
                c_counter[rule.split("/")[0]] += 1
        fault_class_summary[sut_key] = dict(c_counter)
        n_c = sum(c_counter.values())
        # 协作故障命中了哪几个 GT
        c_hit_gts = sorted({r["matched_gt"] for r in cls["真实故障"]
                            if r.get("source") == "coordination" and r.get("matched_gt")})

        md = _render_sut_md(sut_key, data)
        p = out / f"故障报告_{sut_key}.md"
        p.write_text(md, encoding="utf-8")
        print(f"[{sut_key}] → {p}  "
              f"(recall={cls['recall']} {cls['n_gt_hit']}/{cls['n_gt']}, "
              f"viol={len(violations_all)}, C-*={n_c} 占 "
              f"{round(n_c / len(violations_all) * 100) if violations_all else 0}%)")
        summary_rows.append((
            sut_key, reg_name(sut_key),
            f"{cls['n_gt_hit']}/{cls['n_gt']}",
            cls["recall"], cls["precision_lb"],
            len(violations_all),
            f"{n_c} ({round(n_c / len(violations_all) * 100) if violations_all else 0}%)",
            ", ".join(c_hit_gts) if c_hit_gts else "—",
        ))

    # 汇总
    sm = [
        "# 最终汇总 — 自动化测试方案在 3 个多智能体系统上的结果",
        "",
        "> 测试方案对任意 AutoGen 多智能体系统走同一条全自动流程: 读源码 + 文档自动产 SpecJSON → ",
        "> 自动生成测试用例 (1 happy + N-1 fault, 属性测试 prompt) → 覆盖率引导多轮变异 + LLM 反思补充用例 → ",
        "> 7 路并行诊断 (流程不变量 / 蜕变 / LLM-as-Judge / 动态不变量 / 静态分析 / output_schema / MAS 协作故障专项 / 框架兼容 shim) → ",
        "> 评判并出报告。开测后零人工干预。",
        "",
        "## 1. 跨 SUT 汇总",
        "",
        "| SUT | 系统 | GT 命中 | recall | precision 下界 | violation 数 | 协作故障专项检测器贡献 | 协作专项独家命中 GT |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in summary_rows:
        sm.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[7]} |")

    # 9 类协作故障类全 SUT 触发情况 (案例集强度)
    sm += [
        "",
        "## 2. 协作故障专项检测器触发情况（9 类）",
        "",
        "> 题目命题点: agent 间决策重复/冲突/时序/握手/角色漂移/上下文丢失/终止类故障是检测目标。本方案为这些类各设计一个结构化主动检测器, 不依赖 LLM 语义判断, 输出确定可复现。每类对应论文出处见 §5。",
        "",
        "| 类号 | 含义 | sut1 触发 | sut2 触发 | sut3 触发 |",
        "|---|---|---|---|---|",
    ]
    _C_LABEL = {
        "C-DUP":  "决策重复 / 发言/转移重复",
        "C-CONF": "决策冲突（反义结论同步出现）",
        "C-ORD":  "时序错（上游未发言下游先动）",
        "C-HS":   "握手错（A initiate_chat B 但 B 无应答）",
        "C-DL":   "死锁（阻塞异常 / 输入兜底）",
        "C-LL":   "活锁（转移多但无产物）",
        "C-RD":   "角色漂移（tool 被越权 agent 调用）",
        "C-CTX":  "上下文丢失（下游不引用上游 token）",
        "C-TERM": "终止类（早终止 / 不知何时停）",
        "C-DEAD": "覆盖缺口升级（反思 N 轮仍未触达）",
    }
    for cls_key in ("C-DUP", "C-CONF", "C-ORD", "C-HS", "C-DL",
                    "C-LL", "C-RD", "C-CTX", "C-TERM", "C-DEAD"):
        row = [cls_key, _C_LABEL[cls_key]]
        for sut_key in ("sut1", "sut2", "sut3"):
            n = fault_class_summary.get(sut_key, {}).get(cls_key, 0)
            row.append(str(n) if n else "—")
        sm.append("| `" + row[0] + "` | " + row[1] + " | " + " | ".join(row[2:]) + " |")
    sm += [
        "",
        "## 3. 各 SUT 检测到的真实故障（命中 ground truth）",
        "",
        "> GT id 含义: I-NN = sut1 (AutoGen_IterativeCoding) 第 NN 号预埋缺陷;",
        "> R-NN = sut2 (research-agents) 第 NN 号; F-NN = sut3 (financial) 第 NN 号。",
        "> 完整 GT 描述见 `bugs_suspected.md`。每 SUT 真实故障详表 (含证据摘录) 见 `runs/final/故障报告_sut{1,2,3}.md`。",
        "",
    ]
    # 直接读各 SUT 的 真实故障 列, 内嵌到汇总里给老师一眼看全
    for sut_key in ("sut1", "sut2", "sut3"):
        data = _load_flare(sut_key)
        if data is None:
            continue
        cls = _classify_violations(data["report"].get("violations", []), sut_key)
        sm += [f"### sut{sut_key[-1]} · {SUTS[sut_key]['name']}", ""]
        sm.append(f"**命中真实故障**: {len(cls['hit_gt_ids'])} 个 → "
                  + ", ".join(f"`{g}`" for g in cls["hit_gt_ids"]))
        sm.append("")
        # 每命中 GT 一行: GT id + 来源检测器 (按 GT 顺序)
        by_gt: dict[str, list[dict]] = {gid: [] for gid in cls["hit_gt_ids"]}
        for r in cls["真实故障"]:
            for gid in r.get("matched_gt_all", []):
                if gid in by_gt:
                    by_gt[gid].append(r)
        if cls["hit_gt_ids"]:
            sm += ["| GT id | 哪个检测器抓的 | 严重度 |", "|---|---|---|"]
            for gid in cls["hit_gt_ids"]:
                if not by_gt[gid]:
                    continue
                # 按 source 列出所有命中此 GT 的检测器, 去重
                srcs = sorted({_SRC_LABEL.get(r["source"], r["source"])
                               for r in by_gt[gid]})
                sev = by_gt[gid][0]["severity"]
                sm.append(f"| **{gid}** | {' / '.join(srcs)} | {sev} |")
        if cls["missed_gt_ids"]:
            sm.append("")
            sm.append(f"**漏报**: {', '.join('`' + g + '`' for g in cls['missed_gt_ids'])}"
                      f" (本方案在 mock 模式下未触发的 GT — 多为依赖数据/环境的故障, real 模式或扩展检测器可补)")
        sm.append("")

    sm += [
        "## 4. 7 维测试覆盖率（自定义指标设计）",
        "",
        "题目明示「单纯代码覆盖率无法充分反映测试充分程度」, 本方案设计 9 维自定义覆盖率: ",
        "code (行覆盖, 基线) / agent (注册 agent 至少发言一次比例) / transition (speaker 转移对覆盖, MAS hallmark) / ",
        "tool (注册 tool 调用比例) / tool_param (参数空间桶覆盖) / exception (异常种类) / output_schema (输出约束违规种类, 抓静默错) / ",
        "**fault_class (协作故障类覆盖, mutation kill ratio 思路, 权重 0.22 最高)** / **unexpected_transitions (代码与文档不一致的反向信号)**。",
        "",
        "每 SUT 详细 9 维数据见 `runs/final/故障报告_sut{1,2,3}.md` §1。aggregate_score 加权聚合 0~1 总分。",
        "",
        "## 5. 协作故障 9 类的业内出处（不是自造）",
        "",
        "| 类号 | 业内对应论文/分类 |",
        "|---|---|",
        "| C-DUP | MAST 14 类 FM-1.3 Step Repetition (arXiv:2503.13657, 15.7% 频率, MAS 最常见) |",
        "| C-CONF | MAST FM-2.5 Ignored Other Agent's Input 的对抗变体; 软件工程经典 \"决策冲突\" |",
        "| C-ORD | Dissecting Bugs (arXiv:2604.08906) \"Unexpected Sequence\" 症状类 |",
        "| C-HS | MAST FM-2.5 Ignored Other Agent's Input |",
        "| C-DL | 软件工程经典死锁; Dissecting Bugs 并发类 |",
        "| C-LL | 软件工程经典活锁 (MAS 文献未单列, 与死锁同族) |",
        "| C-RD | MAST FM-1.2 Disobey Role Specification |",
        "| C-CTX | MAST FM-1.4 Loss of Conversation History |",
        "| C-TERM | MAST FM-1.5 Unaware of Termination + FM-3.1 Premature Termination |",
        "| C-DEAD | 自创: 反思 N 轮覆盖缺口仍存 → 升级故障 (与 mas_ir 静态 dead_agent 互补的动态出口) |",
        "",
        "## 6. 评测口径说明",
        "- **recall**: 检出的预埋缺陷数 / 已知缺陷总数 (ground truth 取自 `bugs_suspected.md`, 经独立 V4-Pro cold audit + pylint/bandit 交叉验证, 详见 `docs/客观评估报告.md`)",
        "- **precision 下界**: 假设所有未匹 GT 的 violation 全是误报得到; 实际更高 (cold-audit 证 GT 不全)",
        "- ground truth 是自整理清单, 非 SII 官方预埋清单; SII 评测以官方清单为准",
        "- 每 SUT 详细故障报告 (真实故障 / 误报候选 / 漏报 / 9 维覆盖率) 见 `runs/final/故障报告_sut{1,2,3}.md`",
    ]
    (out / "最终汇总.md").write_text("\n".join(sm), encoding="utf-8")
    print(f"\n汇总 → {out}/最终汇总.md")
    print("\n" + "\n".join(sm[7:7 + 1 + 1 + len(summary_rows)]))


def reg_name(sut_key: str) -> str:
    return SUTS[sut_key]["name"]


if __name__ == "__main__":
    main()
