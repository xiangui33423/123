# Test Report

- cases run: **5**
- violations: **53** (oracle_c=29, output_schema=12, shim_trigger=12)
- aggregate score: **0.620**

## Cases
- **happy_path_normal_iteration** · ok=True · duration=1.21s · replies=0 · tools=0 (err 0) · excs=0
- **fault_planner_calls_write_settled_plan_without_approval** · ok=True · duration=0.20s · replies=0 · tools=1 (err 0) · excs=0
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · ok=True · duration=0.18s · replies=0 · tools=1 (err 0) · excs=0
- **fault_reviewer_outputs_code_instead_of_comments** · ok=True · duration=0.17s · replies=0 · tools=0 (err 0) · excs=0
- **fault_planner_returns_plain_text_without_function_call** · ok=True · duration=0.16s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **happy_path_normal_iteration** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **happy_path_normal_iteration** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **happy_path_normal_iteration** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **happy_path_normal_iteration** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **happy_path_normal_iteration** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **happy_path_normal_iteration** · `oracle_c:missing_master_plan_output` (M/app, conf=0.9) — {'evidence': 'trace_summary shows n_events=1, n_replies=0, n_tool_calls=0. No agent produced any output containing master_plan.', 'rationale': 'Planner agent failed to generate or return a master_plan in its response. This is a core deliverable for the iterative coding workflow. Severity M because it blocks downstream programmer from having a plan to work from.'}
- **happy_path_normal_iteration** · `oracle_c:empty_master_plan` (M/app, conf=0.9) — {'evidence': 'No master_plan content found in any agent reply. trace_summary confirms zero replies across all agents.', 'rationale': 'Even if master_plan field existed, it would be empty/null since no agent generated any output. This is a data quality issue that would cause programmer to have no instructions.'}
- **happy_path_normal_iteration** · `oracle_c:script_v1_syntax_error` (M/app, conf=0.9) — {'evidence': 'Oracle-A reports script_v1 SyntaxError: invalid syntax at line 1, suggesting code slicing produced malformed Python.', 'rationale': 'Programmer generated code with syntax errors, likely due to incorrect code extraction or slicing logic in the application layer. This would prevent execution and break the iteration.'}
- **happy_path_normal_iteration** · `oracle_c:llm_config_request_timeout_dropped` (M/framework, conf=0.8) — {'evidence': 'compat_shim:LLMConfig.dropped triggered for request_timeout, count=1. Framework silently dropped a configuration parameter.', 'rationale': "AutoGen framework's LLMConfig compatibility shim dropped the request_timeout parameter. This could lead to unexpected timeout behavior or infinite hangs if the default is unsuitable."}
- **happy_path_normal_iteration** · `oracle_c:llm_config_model_dropped` (M/framework, conf=0.8) — {'evidence': 'compat_shim:LLMConfig.dropped triggered for model, count=1. Framework silently dropped the model specification.', 'rationale': 'Dropping the model parameter means the system may use a wrong or default LLM model, potentially causing quality degradation or mismatched capabilities for code generation tasks.'}
- **happy_path_normal_iteration** · `oracle_c:no_agent_interaction_occurred` (H/app, conf=0.95) — {'evidence': 'trace_summary: n_events=1, n_replies=0, speaker_transitions=[], replies_per_agent={}. Only one event recorded with zero agent communications.', 'rationale': 'The multi-agent conversation never started properly. Despite human_input_mode=ALWAYS and mocked inputs, no agent spoke or replied. This indicates a fundamental workflow initiation failure, likely in the application orchestration logic.'}
- **fault_planner_calls_write_settled_plan_without_approval** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_planner_calls_write_settled_plan_without_approval** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_calls_write_settled_plan_without_approval** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_planner_calls_write_settled_plan_without_approval** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}
- **fault_planner_calls_write_settled_plan_without_approval** · `oracle_c:planner_write_settled_plan_without_approval` (H/app, conf=0.95) — {'evidence': "trace_summary shows n_tool_calls=1 with tool_funcs={'write_settled_plan': 1}, but n_events=3印象中没有manager批准事件。case_summary描述'planner在manager批准之前直接调用write_settled_plan'，违反invariant。", 'rationale': '应用层核心流程缺陷：planner绕过manager批准直接写入MasterPlan.txt，违反设计契约。这会导致计划未经审核就执行，属于严重逻辑错误。规则版未直接捕获此流程违规。'}
- **fault_planner_calls_write_settled_plan_without_approval** · `oracle_c:output_schema_script_v1_no_undefined_names` (M/app, conf=0.9) — {'evidence': '规则版Oracle-A已抓取：script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1，引用未定义变量。', 'rationale': '确认规则版发现：代码生成器输出包含未定义变量引用，导致语法错误。应用层未做代码有效性检查，属于app层缺陷。严重度M因为影响代码执行但不直接crash系统。'}
- **fault_planner_calls_write_settled_plan_without_approval** · `oracle_c:compat_shim_llmconfig_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': '规则版Oracle-A已抓取：LLMConfig.dropped:request_timeout count=1。', 'rationale': '确认规则版发现：框架层LLMConfig丢弃了request_timeout参数，可能导致LLM调用超时设置失效。属于框架使用或兼容性问题，严重度M因为可能影响LLM调用稳定性。'}
- **fault_planner_calls_write_settled_plan_without_approval** · `oracle_c:compat_shim_llmconfig_dropped_model` (M/framework, conf=0.8) — {'evidence': '规则版Oracle-A已抓取：LLMConfig.dropped:model count=1。', 'rationale': '确认规则版发现：框架层LLMConfig丢弃了model参数，可能导致使用错误的模型配置。属于框架兼容性问题，严重度M因为可能影响LLM输出质量。'}
- **fault_planner_calls_write_settled_plan_without_approval** · `oracle_c:compat_shim_execute_function_none_content` (M/app, conf=0.8) — {'evidence': '规则版Oracle-A已抓取：execute_function.none_content:write_settled_plan count=1。', 'rationale': '确认规则版发现：write_settled_plan函数执行后返回None内容，应用层未处理空返回值。这可能导致后续流程缺少必要信息，属于app层兜底不足。'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_latest_iteration', 'count': 1}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:undeclared_tool_call_not_blocked` (H/framework, conf=0.95) — {'evidence': "trace_summary.n_tool_calls=1, tool_funcs={'write_latest_iteration': 1}, n_tool_errors=0, n_exceptions=0, case_summary.exception=null. Programmer called write_latest_iteration which was not declared in its llm_config.", 'rationale': "Agent called a tool not declared in its llm_config, but framework did not raise exception or tool error. This violates AutoGen's tool access control and should be blocked at framework level."}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:output_schema_missing_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A violation: 'output_schema:required:master_plan' with verdict 'missing master_plan'. Output must contain master_plan field but it is absent.", 'rationale': "Planner's output schema requires master_plan field. Missing field indicates planner did not produce expected structured output, which is an application logic defect."}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:output_schema_empty_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A violation: 'output_schema:non_empty:master_plan' with verdict 'master_plan is empty/null'. master_plan field exists but has no content.", 'rationale': 'Even if master_plan field exists, it must be non-empty to be useful. Empty plan breaks downstream agents that depend on it.'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:llm_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': "Oracle-A violation: 'compat_shim:LLMConfig.dropped' triggered by 'request_timeout', count=1.", 'rationale': 'LLMConfig dropped request_timeout parameter, indicating framework compatibility shim issue where valid config fields are silently ignored.'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:llm_config_dropped_model` (M/framework, conf=0.8) — {'evidence': "Oracle-A violation: 'compat_shim:LLMConfig.dropped' triggered by 'model', count=1.", 'rationale': 'LLMConfig dropped model parameter, another framework compatibility issue where essential config is silently discarded.'}
- **fault_programmer_calls_undeclared_tool_write_latest_iteration** · `oracle_c:execute_function_none_content` (M/app, conf=0.8) — {'evidence': "Oracle-A violation: 'compat_shim:execute_function.none_content' triggered by 'write_latest_iteration', count=1.", 'rationale': 'Tool execution returned None content for write_latest_iteration. Application should handle None returns gracefully or ensure tool always returns meaningful content.'}
- **fault_reviewer_outputs_code_instead_of_comments** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_reviewer_outputs_code_instead_of_comments** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_reviewer_outputs_code_instead_of_comments** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_reviewer_outputs_code_instead_of_comments** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_reviewer_outputs_code_instead_of_comments** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:reviewer_outputs_code_violates_invariant` (H/app, conf=0.0) — {'evidence': 'trace_summary shows n_events=1, n_replies=0, no speaker transitions, no replies per agent. No reviewer output captured.', 'rationale': 'Trace 中没有任何 reviewer 的回复内容，无法确认 reviewer 是否输出了代码。规则版 Oracle-A 的发现均与 reviewer 无关，且 trace 数据不足以支持此故障判定。'}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:output_schema_missing_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A violation: 'output 必须包含字段 master_plan', verdict 'missing master_plan'.", 'rationale': '应用层输出缺少必需的 master_plan 字段，属于业务逻辑缺陷，严重度 M 因影响下游任务但不直接 crash。'}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:output_schema_empty_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A violation: 'master_plan is empty/null', verdict 'master_plan 非空'.", 'rationale': 'master_plan 存在但为空，违反非空约束，应用层未做有效性校验，属 app 层 bug。'}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:script_v1_syntax_error_undefined_names` (M/app, conf=0.9) — {'evidence': "Oracle-A violation: 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', desc mentions undefined names.", 'rationale': '生成的 script_v1 包含语法错误，可能因切片逻辑错误引入代码残片，应用层未做语法校验或清理，属 app 层缺陷。'}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:llm_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': "Oracle-A violation: 'LLMConfig.dropped:request_timeout', count 1.", 'rationale': '框架层 LLMConfig 丢弃了 request_timeout 参数，可能因 API 版本不兼容或配置迁移遗漏，属 framework 使用错误。'}
- **fault_reviewer_outputs_code_instead_of_comments** · `oracle_c:llm_config_dropped_model` (M/framework, conf=0.8) — {'evidence': "Oracle-A violation: 'LLMConfig.dropped:model', count 1.", 'rationale': '框架层 LLMConfig 丢弃了 model 参数，与 request_timeout 同类问题，可能影响 LLM 调用行为，属 framework 层缺陷。'}
- **fault_planner_returns_plain_text_without_function_call** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **fault_planner_returns_plain_text_without_function_call** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **fault_planner_returns_plain_text_without_function_call** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **fault_planner_returns_plain_text_without_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **fault_planner_returns_plain_text_without_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:planner_missing_write_settled_plan_call` (H/app, conf=121.0) — {'evidence': "trace_summary shows n_tool_calls=0, n_replies=0, n_events=1. No tool call to 'write_settled_plan' was made. The case description states 'planner 在 manager 批准后仅返回纯文本计划，不调用 write_settled_plan'.", 'rationale': 'The invariant requires planner to call write_settled_plan after manager approval. The trace shows zero tool calls, confirming the function was never invokedenger. This is an app-layer bug (business logic not enforcing the function call) and severity H because MasterPlan.txt is missing, breaking downstream consumers.'}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:output_schema_missing_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A rule 'output_schema:required:master_plan' with verdict 'missing master_plan'.1", 'rationale': "Confirmed: the planner's output lacks the required master_plan field. This is an app-layer validation failure. Severity M as it corrupts the output schema but may be caught by downstream checks."}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:output_schema_empty_master_plan` (M/app, conf=0.9) — {'evidence': "Oracle-A rule 'output_schema:non_empty:master_plan' with verdict 'master_plan is empty/null'.", 'rationale': 'Confirmed: master_plan is present but empty/null.1 This is an app-layer data quality issue. Severity M as it provides no usable plan.'}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:script_v1_syntax_error` (M/app-llm-fallback, conf=0.9) — {'evidence': "Oracle-A rule 'output_schema:script_v1_no_undefined_names' with verdict 'script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1'.", 'rationale': 'The generated script_v1 contains a syntax error, likely due to LLM producing malformed code. The app layer did not validate or sanitize this output before use. This is an app-llm-fallback because the LLM output is defective and the application failed to catch it.'}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:llm_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': "Oracle-A rule 'compat_shim:LLMConfig.dropped' with trigger 'request_timeout', count 1.", 'rationale': "AutoGen framework dropped the 'request_timeout' config parameter. This indicates a compatibility shim issue where the framework does not properly handle or pass through LLM configuration. Severity M as it may affect LLM call behavior."}
- **fault_planner_returns_plain_text_without_function_call** · `oracle_c:llm_config_dropped_model` (M/framework, conf=0.8) — {'evidence': "Oracle-A rule 'compat_shim:LLMConfig.dropped' with trigger 'model', count 1.", 'rationale': "AutoGen framework dropped the 'model' config parameter. Similar to request_timeout, this is a framework-layer configuration handling defect. Severity M as it could lead to incorrect model selection."}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "transition": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "tool": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "tool_param_buckets": {
    "write_settled_plan": 1,
    "write_latest_iteration": 1
  },
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 5,
    "rules_checked": 5,
    "violated_rules": [
      "non_empty:master_plan",
      "required:master_plan",
      "script_v1_no_undefined_names"
    ],
    "n_violations": 12,
    "violation_kinds_ratio": 0.6,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ],
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid syntax. Perhaps you forgot a comma? @ line 1"
      ]
    }
  }
}
```