# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 2/5
- total violations across iters: 70

## Final seed weights
- `fault_financial_analyst_none_content_breaks_advisor_input` → **2.00**
- `fault_investment_advisor_nontext_function_call_reply` → **1.50**
- `happy_end_to_end_analysis_flow` → **1.00**
- `fault_data_analyst_empty_content_breaks_dependency` → **0.50**
- `fault_data_collection_empty_short_circuit_no_agent_chats` → **0.50**

## Final op weights
- `temp_scaling` → **2.00**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_investment_advisor_nontext_function_call_reply` op=`temp_scaling` Δ=+10 viol=15
- iter 01 ⬇ seed=`fault_data_analyst_empty_content_breaks_dependency` op=`temp_scaling` Δ=+0 viol=7
- iter 02 ⬇ seed=`fault_investment_advisor_nontext_function_call_reply` op=`joint` Δ=+0 viol=10
- iter 03 ⬇ seed=`fault_data_collection_empty_short_circuit_no_agent_chats` op=`temp_scaling` Δ=+0 viol=6
- iter 04 ✅ seed=`fault_financial_analyst_none_content_breaks_advisor_input` op=`temp_scaling` Δ=+1 viol=7