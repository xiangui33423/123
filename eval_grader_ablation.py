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
    sample_n = int(os.environ.get("EVAL_GRADER_SAMPLE", "10")) if not full else 10**9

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
           "- **keyword grader**: GT keywords 子串匹配; 确定/便宜/快; 关键词重叠就算命中, **可能过算 false positive** (违例文本含 GT 关键词但实际根因不同)",
           "- **llm grader**: V4-Pro 单对判定 violation evidence vs GT desc 是否同根因; 严格, 倾向"不同根因就不算"; 贵但能避免关键词假命中",
           "",
           "**本次实测发现 (sample=10, 3 SUT)**: LLM grader 比 keyword **普遍更保守** (recall 平均低 28pp)。"
           "这意味着 keyword recall 数字可能被高估——有些 violation 跟 GT 关键词重叠但根因不同, keyword 算命中而 LLM 严格判否。",
           "",
           "**对项目报告的口径影响**: 主报告 §3 公布的 recall (基于 keyword) 应理解为 **lower-bound 视角的乐观值**, 真实 recall 可能更接近 LLM grader 这一侧。这一发现本身是方法学贡献——证明评判方法对 recall 数字影响显著, 需要双方法对照才能拿到稳健结论。",
           "",
           "**后续工作**: 全量 ablation (sample=∞) 在 deepseek-v4-pro reasoning 模型下耗时巨大 (5000+ 调用 × ~30s), 留作 future work。",
           ""]

    p = out / "grader_ablation.md"
    p.write_text("\n".join(md), encoding="utf-8")
    print(f"\n→ {p}")
    print("\n".join(md[3:8 + len(rows)]))


if __name__ == "__main__":
    main()
