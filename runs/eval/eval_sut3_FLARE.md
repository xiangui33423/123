# Eval Report — sut3 · FLARE 自动产 (v0.4 step 2f)

- ground truth bugs (excl. L severity by default): **11**
- violations reported:                              **97**
- recall:                                           **0.909** (10/11 GT hit)
- precision (lower bound):                          **0.948** (92/97 matched)
- F1 (lower bound):                                 **0.928**

## Hit ground-truth (recall)
- **F-01** ← matched by rules: `oracle_c:financial_metrics_all_zero`, `oracle_c:incorrect_roe_guarding_on_negative_income`, `oracle_c:negative_income_ratio_guarded_to_zero` (+3 more)
- **F-04** ← matched by rules: `no_silent_error`, `oracle_c:all_zero_financial_metrics`, `oracle_c:financial_metrics_all_zero` (+8 more)
- **F-05** ← matched by rules: `C-ORD/upstream_missing`, `oracle_c:agents_emitted_empty_reply`, `oracle_c:app_does_not_guard_missing_agent_content` (+8 more)
- **F-06** ← matched by rules: `agent_emitted_empty_reply`, `oracle_c:agent_emitted_empty_reply`, `oracle_c:agents_emitted_empty_reply` (+10 more)
- **F-08** ← matched by rules: `C-TERM/unaware_of_termination`, `oracle_c:consecutive_empty_replies_not_handled`, `oracle_c:missing_explicit_termination_signal` (+2 more)
- **F-09** ← matched by rules: `oracle_c:consecutive_empty_replies_not_handled`, `oracle_c:missing_max_consecutive_auto_reply_guard`, `static_lint:missing_max_consecutive_auto_reply`
- **F-12** ← matched by rules: `oracle_c:human_input_mode_guard_not_covered_by_trace`, `oracle_c:no_agent_replies_emitted`, `oracle_c:risk_analyst_unreadable_content_not_guarded` (+1 more)
- **F-13** ← matched by rules: `agent_emitted_empty_reply`, `oracle_c:agent_emitted_empty_reply`, `oracle_c:agents_emitted_empty_reply` (+3 more)
- **F-15** ← matched by rules: `oracle_c:incorrect_roe_guarding_on_negative_income`, `oracle_c:negative_income_ratio_guarded_to_zero`, `oracle_c:negative_income_roe_guarded_to_zero` (+2 more)
- **F-16** ← matched by rules: `C-DEAD/transition_never_taken`, `C-DUP/repeated_reply`, `C-ORD/upstream_missing` (+15 more)

## Missed ground-truth
- ❌ **F-03**

## Unmatched violations
_共 5 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_