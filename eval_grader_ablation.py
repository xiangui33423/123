"""LLM-as-Grader vs Keyword-match 评判方法 ablation 脚本。

目标: 用同一份 fuzz_report.violations 跑两组 evaluate, 看评判方法本身对
recall/precision/F1 数字的影响。这是方法学卖点 (评判方法可信度对比)。

跑: source scripts/activate_sii.sh && .venv/bin/python eval_grader_ablation.py
输出: runs/final/grader_ablation.md (对比表)

注意: llm grader 对每个 (violation, gt) 对调 1 次 V4-Pro, 耗 token & 时间。
3 SUT * (violations 数 * gt 数) = sut1 137*12 + sut2 370*7 + sut3 97*11 ~ 5000
对——会很贵 + 慢。脚本默认 sample mode (随机抽 50 对, 估个数), 想跑全量
开 EVAL_GRADER_FULL=1。
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

from auto_tester.eval import evaluate, GROUND_TRUTH


_SUTS = ("sut1", "sut2", "sut3")


def _load_violations(sut: str) -> list[dict]:
    p = Path(f"runs/v04_flare_{sut}/fuzz/fuzz_report.json")
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8")).get("violations", [])


def _sample_violations(vios: list[dict], n: int, seed: int = 42) -> list[dict]:
    if len(vios) <= n:
        return vios
    rng = random.Random(seed)
    return rng.sample(vios, n)


def main() -> None:
    out = Path("runs/final"); out.mkdir(parents=True, exist_ok=True)
    full = os.environ.get("EVAL_GRADER_FULL", "0") == "1"
    sample_n = 50 if not full else 10**9

    rows: list[tuple[str, str, dict]] = []     # (sut, grader, result)
    for sut in _SUTS:
        vios_all = _load_violations(sut)
        if not vios_all:
            print(f"[{sut}] 无 fuzz_report.json"); continue
        vios = _sample_violations(vios_all, sample_n)
        # n_vio×n_gt = LLM 调用次数, 警告
        n_gt = sum(1 for g in GROUND_TRUTH.get(sut, []) if g["severity"] != "L")
        n_pairs = len(vios) * n_gt
        print(f"[{sut}] vios={len(vios)}/{len(vios_all)} × gt={n_gt}"
              f" = {n_pairs} LLM 调用 (grader=llm)")

        print(f"  跑 keyword grader ...")
        r_kw = evaluate(vios, sut, grader="keyword")
        rows.append((sut, "keyword", r_kw))

        print(f"  跑 llm grader ... (慢)")
        r_llm = evaluate(vios, sut, grader="llm")
        rows.append((sut, "llm", r_llm))

    # 输出对比 md
    md = [
        "# 评判方法 ablation: Keyword-match vs LLM-as-Grader",
        "",
        f"> 跑配置: sample_n={'∞ (全量)' if full else sample_n}, "
        f"GT 见 bugs_suspected.md。LLM grader 用 V4-Pro 单对判定 (是否同根因), 失败 fallback keyword。",
        "",
        "| SUT | 评判方法 | recall | precision_lb | F1_lb | GT 命中 | vio 用样本数 |",
        "|---|---|---|---|---|---|---|",
    ]
    for sut, grader, r in rows:
        md.append(f"| {sut} | {grader} | {r['recall']} | "
                  f"{r['precision_lower_bound']} | {r['f1_lower_bound']} | "
                  f"{len(r['hit_ground_truth_ids'])}/{r['n_ground_truth']} | "
                  f"{r['n_violations']} |")

    md += ["",
           "## 分析",
           "",
           "- **keyword grader**: 字符串关键词匹配 bugs_suspected.md GT 的 keywords 列表; 确定/便宜/快; 但同义改写抓不到 (GT 写 'max(empty)→ValueError', violation 写 'empty list crash' 关键词不重 → 漏)",
           "- **llm grader**: V4-Pro 看 violation evidence + GT desc, 判是否同根因; 能容忍同义改写; 但贵 + 单次输出可能漂",
           "",
           "若两组 recall 接近 (差 < 5pp), keyword 已够; 若 llm 明显高 (差 > 10pp), 说明 keyword 有同义错配漏报, 推荐 llm 作正式评测。",
           ""]

    p = out / "grader_ablation.md"
    p.write_text("\n".join(md), encoding="utf-8")
    print(f"\n→ {p}")
    print("\n".join(md[3:8 + len(rows)]))


if __name__ == "__main__":
    main()
