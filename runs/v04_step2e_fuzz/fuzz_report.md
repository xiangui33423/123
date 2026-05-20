# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 2/5
- total violations across iters: 23

## Final seed weights
- `fault_planner_calls_write_settled_plan_without_approval` → **1.50**
- `fault_reviewer_outputs_code_instead_of_comments` → **1.50**
- `happy_path_normal_iteration` → **1.00**
- `fault_programmer_calls_undeclared_tool_write_latest_iteration` → **1.00**
- `fault_planner_returns_plain_text_without_function_call` → **0.50**

## Final op weights
- `temp_scaling` → **2.00**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_reviewer_outputs_code_instead_of_comments` op=`temp_scaling` Δ=+3 viol=5
- iter 01 ✅ seed=`fault_planner_calls_write_settled_plan_without_approval` op=`temp_scaling` Δ=+1 viol=4
- iter 02 ⬇ seed=`fault_reviewer_outputs_code_instead_of_comments` op=`joint` Δ=+0 viol=5
- iter 03 ⬇ seed=`fault_planner_returns_plain_text_without_function_call` op=`temp_scaling` Δ=+0 viol=5
- iter 04 ⬇ seed=`fault_planner_calls_write_settled_plan_without_approval` op=`temp_scaling` Δ=+0 viol=4