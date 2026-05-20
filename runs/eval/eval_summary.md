# Eval Summary — 跨 SUT × 跨 case 来源

ground truth: auto_tester/eval.py GROUND_TRUTH（bugs_suspected.md 摘录，H/M 严重度，不含 L 死代码）
precision lower bound: 假设所有未匹配的 violation 都是误报（实际可能是新发现的真 bug，需 review）

| SUT | Source | recall | prec_lb | F1_lb | GT hit | n_violations |
|---|---|---|---|---|---|---|
| sut1 | 手写基线 (smoke_iter v0.4 step 1) | **1.000** | 0.802 | 0.890 | 13/13 | 121 |
| sut1 | 自动产线 (v0.4 step 2f) | **0.846** | 0.753 | 0.797 | 11/13 | 81 |
| sut3 | 手写基线 (smoke_finance v0.3) | **0.727** | 0.872 | 0.793 | 8/11 | 39 |
| sut3 | 自动产线 (v0.4 step 2f) | **0.818** | 0.868 | 0.843 | 9/11 | 76 |

## 每组 missed ground truth
- **sut1 / 自动产线 (v0.4 step 2f)**: `I-08`, `I-15`
- **sut3 / 手写基线 (smoke_finance v0.3)**: `F-03`, `F-05`, `F-12`
- **sut3 / 自动产线 (v0.4 step 2f)**: `F-03`, `F-12`