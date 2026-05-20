# Eval Report — sut1 · 自动产线 (v0.4 step 2f)

- ground truth bugs (excl. L severity by default): **13**
- violations reported:                              **81**
- recall:                                           **0.846** (11/13 GT hit)
- precision (lower bound):                          **0.753** (61/81 matched)
- F1 (lower bound):                                 **0.797**

## Hit ground-truth (recall)
- **I-01** ← matched by rules: `output_schema:script_v1_no_undefined_names`
- **I-02** ← matched by rules: `output_schema:sut_internal_exception`
- **I-03** ← matched by rules: `output_schema:sut_internal_exception`
- **I-04** ← matched by rules: `C-CONC/tool_race`, `C-RD/tool_executor_mismatch`, `C-TERM/premature_no_tool_output` (+3 more)
- **I-10** ← matched by rules: `static_lint:blocking_input_in_speaker_selector`
- **I-13** ← matched by rules: `compat_shim:execute_function.none_content`, `output_schema:sut_internal_exception`
- **I-16** ← matched by rules: `compat_shim:LLMConfig.dropped`
- **I-17** ← matched by rules: `compat_shim:LLMConfig.dropped`
- **I-18** ← matched by rules: `C-CONC/tool_race`, `C-RD/tool_executor_mismatch`, `C-TERM/premature_no_tool_output` (+1 more)
- **I-19** ← matched by rules: `C-CONC/concurrent_reply`, `C-DEAD/transition_never_taken`, `C-ORD/upstream_missing` (+1 more)
- **I-20** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`

## Missed ground-truth
- ❌ **I-08**
- ❌ **I-15**

## Unmatched violations
_共 20 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_