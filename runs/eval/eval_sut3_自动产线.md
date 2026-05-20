# Eval Report — sut3 · 自动产线 (v0.4 step 2f)

- ground truth bugs (excl. L severity by default): **11**
- violations reported:                              **76**
- recall:                                           **0.818** (9/11 GT hit)
- precision (lower bound):                          **0.868** (66/76 matched)
- F1 (lower bound):                                 **0.843**

## Hit ground-truth (recall)
- **F-01** ← matched by rules: `output_schema:roe_guarded_to_zero_on_negative_income`
- **F-04** ← matched by rules: `no_silent_error`, `output_schema:not_all_zero:financial_metrics`
- **F-05** ← matched by rules: `C-ORD/upstream_missing`
- **F-06** ← matched by rules: `agent_emitted_empty_reply`
- **F-08** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`
- **F-09** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`
- **F-13** ← matched by rules: `agent_emitted_empty_reply`
- **F-15** ← matched by rules: `output_schema:roe_guarded_to_zero_on_negative_income`
- **F-16** ← matched by rules: `C-CONC/concurrent_reply`, `C-DEAD/transition_never_taken`, `C-ORD/upstream_missing` (+3 more)

## Missed ground-truth
- ❌ **F-03**
- ❌ **F-12**

## Unmatched violations
_共 10 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_