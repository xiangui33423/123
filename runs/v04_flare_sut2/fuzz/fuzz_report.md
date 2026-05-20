# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 2/5
- total violations across iters: 55

## Final seed weights
- `fault_researcher_empty_function_call_arguments` → **1.50**
- `fault_missing_terminate_trigger_max_round` → **1.50**
- `happy_full_groupchat_flow` → **1.00**
- `fault_director_tool_call_with_missing_required_param` → **1.00**
- `fault_researcher_types_confusion_no_function_call` → **0.50**

## Final op weights
- `temp_scaling` → **2.00**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_missing_terminate_trigger_max_round` op=`temp_scaling` Δ=+6 viol=8
- iter 01 ✅ seed=`fault_researcher_empty_function_call_arguments` op=`temp_scaling` Δ=+2 viol=9
- iter 02 ⬇ seed=`fault_missing_terminate_trigger_max_round` op=`joint` Δ=+0 viol=5
- iter 03 ⬇ seed=`fault_researcher_types_confusion_no_function_call` op=`temp_scaling` Δ=+0 viol=5
- iter 04 ⬇ seed=`fault_researcher_empty_function_call_arguments` op=`temp_scaling` Δ=+0 viol=9