# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 2/5
- total violations across iters: 81

## Final seed weights
- `fault_planner_no_function_call` → **1.50**
- `fault_missing_max_auto_reply_infinite_loop` → **1.50**
- `happy_new_project_clock` → **1.00**
- `fault_continue_empty_project_dir` → **1.00**
- `fault_type_confusion_plan_args` → **0.50**

## Final op weights
- `temp_scaling` → **2.00**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_missing_max_auto_reply_infinite_loop` op=`temp_scaling` Δ=+8 viol=21
- iter 01 ✅ seed=`fault_planner_no_function_call` op=`temp_scaling` Δ=+3 viol=10
- iter 02 ⬇ seed=`fault_missing_max_auto_reply_infinite_loop` op=`joint` Δ=+0 viol=16
- iter 03 ⬇ seed=`fault_type_confusion_plan_args` op=`temp_scaling` Δ=+0 viol=10
- iter 04 ⬇ seed=`fault_planner_no_function_call` op=`temp_scaling` Δ=+0 viol=10