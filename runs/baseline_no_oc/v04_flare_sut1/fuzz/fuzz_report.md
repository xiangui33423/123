# Fuzz Loop Report (5 iters, 5 seeds)

- ops: temp_scaling, model_switch, joint, seq_reorder
- accepted (delta > 0): 3/5
- total violations across iters: 66

## Final seed weights
- `fault_planner_missing_required_the_plan_field` → **2.00**
- `fault_programmer_not_code_fence_breaks_runnable_iteration` → **2.00**
- `fault_continue_old_project_empty_dir_breaks_latest_version_parsing` → **1.50**
- `happy_new_project_plan_code_review_iterate` → **1.00**
- `fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan` → **0.50**

## Final op weights
- `temp_scaling` → **3.50**
- `model_switch` → **1.00**
- `seq_reorder` → **1.00**
- `joint` → **0.50**

## History
- iter 00 ✅ seed=`fault_continue_old_project_empty_dir_breaks_latest_version_parsing` op=`temp_scaling` Δ=+9 viol=14
- iter 01 ✅ seed=`fault_planner_missing_required_the_plan_field` op=`temp_scaling` Δ=+2 viol=11
- iter 02 ⬇ seed=`fault_continue_old_project_empty_dir_breaks_latest_version_parsing` op=`joint` Δ=+0 viol=9
- iter 03 ✅ seed=`fault_programmer_not_code_fence_breaks_runnable_iteration` op=`temp_scaling` Δ=+5 viol=10
- iter 04 ⬇ seed=`fault_planner_no_write_settled_plan_then_iteration_reads_missing_masterplan` op=`temp_scaling` Δ=+0 viol=9