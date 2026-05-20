# Eval Report — sut3 · 手写基线 (smoke_finance v0.3)

- ground truth bugs (excl. L severity by default): **11**
- violations reported:                              **39**
- recall:                                           **0.727** (8/11 GT hit)
- precision (lower bound):                          **0.872** (34/39 matched)
- F1 (lower bound):                                 **0.793**

## Hit ground-truth (recall)
- **F-01** ← matched by rules: `output_schema:roe_guarded_to_zero_on_negative_income`
- **F-04** ← matched by rules: `output_schema:not_all_zero:financial_metrics`
- **F-06** ← matched by rules: `agent_emitted_empty_reply`, `output_schema:forbidden:investment_advice`
- **F-08** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`
- **F-09** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`
- **F-13** ← matched by rules: `agent_emitted_empty_reply`, `daikon:eq(output.data_analysis.len)`, `daikon:eq(output.investment_advice.len)` (+1 more)
- **F-15** ← matched by rules: `output_schema:roe_guarded_to_zero_on_negative_income`
- **F-16** ← matched by rules: `daikon:eq(output.financial_analysis.len)`, `output_schema:not_all_zero:financial_metrics`, `static_lint:missing_max_consecutive_auto_reply`

## Missed ground-truth
- ❌ **F-03**
- ❌ **F-05**
- ❌ **F-12**

## Unmatched violations
_共 5 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_