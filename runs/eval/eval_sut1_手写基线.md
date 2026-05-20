# Eval Report — sut1 · 手写基线 (smoke_iter v0.4 step 1)

- ground truth bugs (excl. L severity by default): **13**
- violations reported:                              **121**
- recall:                                           **1.000** (13/13 GT hit)
- precision (lower bound):                          **0.802** (97/121 matched)
- F1 (lower bound):                                 **0.890**

## Hit ground-truth (recall)
- **I-01** ← matched by rules: `daikon:eq(output.script_v1.is_none)`, `daikon:eq(output.script_v1.len)`, `daikon:eq(output.script_v1.type)` (+5 more)
- **I-02** ← matched by rules: `output_schema:sut_internal_exception`
- **I-03** ← matched by rules: `output_schema:sut_internal_exception`
- **I-04** ← matched by rules: `compat_shim:execute_function.none_content`, `daikon:eq(output.master_plan.is_none)`, `daikon:eq(output.master_plan.type)` (+5 more)
- **I-08** ← matched by rules: `output_schema:sut_internal_exception`
- **I-10** ← matched by rules: `static_lint:blocking_input_in_speaker_selector`
- **I-13** ← matched by rules: `agent_emitted_empty_reply`, `compat_shim:execute_function.none_content`, `daikon:eq(output.comments_v1.is_none)` (+7 more)
- **I-15** ← matched by rules: `output_schema:sut_internal_exception`
- **I-16** ← matched by rules: `compat_shim:LLMConfig.dropped`
- **I-17** ← matched by rules: `compat_shim:LLMConfig.dropped`
- **I-18** ← matched by rules: `compat_shim:execute_function.none_content`, `daikon:missing_var(trace.tool_funcs.write_settled_plan)`
- **I-19** ← matched by rules: `agent_emitted_empty_reply`, `daikon:missing_var(trace.has_transition.planner__programmer)`, `daikon:missing_var(trace.has_transition.programmer__reviewer)` (+2 more)
- **I-20** ← matched by rules: `static_lint:missing_max_consecutive_auto_reply`

## Missed ground-truth
_(none)_

## Unmatched violations
_共 24 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_