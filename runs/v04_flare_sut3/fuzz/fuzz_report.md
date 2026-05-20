# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 2/5
- total violations across iters: 76

## Final seed weights
- `fault_never_mode_input_blocking` → **2.00**
- `happy_smooth_chain_all_analysts_reply` → **1.00**
- `fault_missing_specialist_in_chain_dependency` → **1.00**
- `fault_bad_schema_long_reply_loop` → **1.00**
- `fault_invariant_first_analyst_empty_reply` → **0.50**

## Final op weights
- `temp_scaling` → **2.00**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_bad_schema_long_reply_loop` op=`temp_scaling` Δ=+9 viol=14
- iter 01 ⬇ seed=`fault_invariant_first_analyst_empty_reply` op=`temp_scaling` Δ=+0 viol=10
- iter 02 ⬇ seed=`fault_bad_schema_long_reply_loop` op=`joint` Δ=+0 viol=9
- iter 03 ✅ seed=`fault_never_mode_input_blocking` op=`temp_scaling` Δ=+1 viol=11
- iter 04 ⬇ seed=`fault_bad_schema_long_reply_loop` op=`temp_scaling` Δ=+0 viol=9