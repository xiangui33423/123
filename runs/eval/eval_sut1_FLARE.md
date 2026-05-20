# Eval Report — sut1 · FLARE 自动产 (v0.4 step 2f)

- ground truth bugs (excl. L severity by default): **12**
- violations reported:                              **137**
- recall:                                           **0.833** (10/12 GT hit)
- precision (lower bound):                          **0.876** (120/137 matched)
- F1 (lower bound):                                 **0.854**

## Hit ground-truth (recall)
- **I-01** ← matched by rules: `output_schema:script_v1_no_undefined_names`
- **I-02** ← matched by rules: `output_schema:sut_internal_exception`
- **I-03** ← matched by rules: `output_schema:sut_internal_exception`
- **I-04** ← matched by rules: `C-RD/tool_executor_mismatch`, `C-TERM/premature_no_tool_output`, `compat_shim:execute_function.none_content` (+24 more)
- **I-10** ← matched by rules: `static_lint:blocking_input_in_speaker_selector`
- **I-13** ← matched by rules: `agent_emitted_empty_reply`, `compat_shim:execute_function.none_content`, `oracle_c:agent_empty_reply_not_handled` (+15 more)
- **I-16** ← matched by rules: `compat_shim:LLMConfig.dropped`, `oracle_c:compat_shim_llmconfig_fields_dropped`, `oracle_c:llm_config_fields_dropped_by_compat_shim` (+3 more)
- **I-17** ← matched by rules: `compat_shim:LLMConfig.dropped`, `oracle_c:compat_shim_llmconfig_fields_dropped`, `oracle_c:llm_config_fields_dropped_by_compat_shim` (+1 more)
- **I-18** ← matched by rules: `C-RD/tool_executor_mismatch`, `C-TERM/premature_no_tool_output`, `compat_shim:execute_function.none_content` (+13 more)
- **I-19** ← matched by rules: `C-DEAD/transition_never_taken`, `C-HS/missing_ack`, `C-ORD/inverted_order` (+25 more)

## Missed ground-truth
- ❌ **I-08**
- ❌ **I-15**

## Unmatched violations
_共 17 条；可能是潜在误报，也可能是新发现的真 bug（需人工 review）。lower-bound precision 假设全是误报，实际更高。_