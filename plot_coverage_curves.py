"""Coverage vs Bug-Found 曲线绘图脚本 —— 题目要求"覆盖率指标设计"配图。

从 runs/v04_flare_sut{1,2,3}/fuzz/fuzz_report.json 的 history 字段读每 iter 的:
  - coverage delta (本 iter 新发现的覆盖项数)
  - n_violations 累计
  - by_source 分类 (协作故障 C-* 各 source 累计)

输出 PNG: runs/final/coverage_curves_sutN.png + 跨 SUT 综合图。

跑: source scripts/activate_sii.sh && .venv/bin/python plot_coverage_curves.py
依赖: matplotlib (已装)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")    # 无 GUI 后端, 写图到文件
import matplotlib.pyplot as plt


_SUTS = ("sut1", "sut2", "sut3")
_SUT_NAMES = {
    "sut1": "AutoGen_IterativeCoding",
    "sut2": "research-agents-3.0",
    "sut3": "autogen-financial-analysis",
}


def _load_history(sut_key: str) -> list[dict] | None:
    p = Path(f"runs/v04_flare_{sut_key}/fuzz/fuzz_report.json")
    if not p.exists():
        return None
    r = json.loads(p.read_text(encoding="utf-8"))
    return r.get("history") or []


def _plot_one_sut(sut_key: str, history: list[dict], out_path: Path) -> None:
    if not history:
        return
    iters = [h["iter"] for h in history]
    delta = [h.get("delta", 0) for h in history]
    cum_cov = []
    s = 0
    for d in delta:
        s += d
        cum_cov.append(s)
    n_viol = [h.get("n_violations", 0) for h in history]
    cum_viol = []
    sv = 0
    for n in n_viol:
        sv += n
        cum_viol.append(sv)

    fig, ax1 = plt.subplots(figsize=(7, 4))
    color1 = "tab:blue"
    ax1.set_xlabel("fuzz iter")
    ax1.set_ylabel("cumulative coverage items", color=color1)
    ax1.plot(iters, cum_cov, color=color1, marker="o", label="cum coverage")
    ax1.tick_params(axis="y", labelcolor=color1)
    ax1.grid(True, alpha=0.3)

    ax2 = ax1.twinx()
    color2 = "tab:red"
    ax2.set_ylabel("cumulative violations", color=color2)
    ax2.plot(iters, cum_viol, color=color2, marker="s", linestyle="--",
             label="cum violations")
    ax2.tick_params(axis="y", labelcolor=color2)

    plt.title(f"Coverage vs Bug-Found · {sut_key.upper()} "
              f"({_SUT_NAMES[sut_key]})")
    fig.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  → {out_path}")


def _plot_all_suts(histories: dict[str, list[dict]], out_path: Path) -> None:
    """跨 SUT 综合: 3 条线, 一图看完."""
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = {"sut1": "tab:blue", "sut2": "tab:orange", "sut3": "tab:green"}
    for k, hist in histories.items():
        if not hist:
            continue
        iters = [h["iter"] for h in hist]
        cum = []
        s = 0
        for h in hist:
            s += h.get("delta", 0)
            cum.append(s)
        ax.plot(iters, cum, color=colors[k], marker="o",
                label=f"{k} ({_SUT_NAMES[k]})")
    ax.set_xlabel("fuzz iter")
    ax.set_ylabel("cumulative coverage items")
    ax.set_title("Coverage growth across SUTs over fuzz iterations")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close()
    print(f"  → {out_path}")


def main() -> None:
    out = Path("runs/final")
    out.mkdir(parents=True, exist_ok=True)
    histories: dict[str, list[dict]] = {}
    for sut in _SUTS:
        hist = _load_history(sut)
        if hist is None:
            print(f"[{sut}] 无 fuzz_report.json (先跑 run_e2e.py {sut})")
            continue
        histories[sut] = hist
        _plot_one_sut(sut, hist, out / f"coverage_curve_{sut}.png")
    if histories:
        _plot_all_suts(histories, out / "coverage_curves_all.png")


if __name__ == "__main__":
    main()
