# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 1/5
- total violations across iters: 149

## Final seed weights
- `fault_researcher_function_call_arguments_not_json_string` → **1.50**
- `happy_groupchat_research_and_airtable_update_terminates` → **1.00**
- `fault_researcher_calls_unregistered_tool_name` → **0.50**
- `fault_director_update_airtable_missing_required_fields_param` → **0.50**
- `fault_no_terminate_and_force_max_round_stop` → **0.50**

## Final op weights
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `temp_scaling` → **0.50**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_researcher_function_call_arguments_not_json_string` op=`temp_scaling` Δ=+8 viol=29
- iter 01 ⬇ seed=`fault_researcher_calls_unregistered_tool_name` op=`temp_scaling` Δ=+0 viol=26
- iter 02 ⬇ seed=`fault_researcher_function_call_arguments_not_json_string` op=`joint` Δ=+0 viol=26
- iter 03 ⬇ seed=`fault_no_terminate_and_force_max_round_stop` op=`temp_scaling` Δ=+0 viol=26
- iter 04 ⬇ seed=`fault_director_update_airtable_missing_required_fields_param` op=`temp_scaling` Δ=+0 viol=26