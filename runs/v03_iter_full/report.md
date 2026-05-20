# Test Report

- cases run: **7**
- violations: **121** (daikon=80, oracle_a=1, output_schema=20, shim_trigger=15, static_lint=5)
- aggregate score: **0.700**

## Cases
- **iter_happy** · ok=True · duration=0.18s · replies=4 · tools=2 (err 0) · excs=0
- **iter_no_function_call** · ok=True · duration=0.16s · replies=2 · tools=0 (err 0) · excs=0
- **iter_empty_coder** · ok=True · duration=0.18s · replies=4 · tools=2 (err 0) · excs=0
- **iter_bad_fence** · ok=True · duration=0.27s · replies=4 · tools=2 (err 0) · excs=0
- **iter_resumed_empty_dir_I02** · ok=True · duration=0.15s · replies=0 · tools=0 (err 0) · excs=0
- **iter_empty_selection_I03** · ok=True · duration=0.15s · replies=0 · tools=0 (err 0) · excs=0
- **iter_no_docker_env_I08_I15** · ok=True · duration=0.00s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **iter_happy** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_happy** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_happy** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}
- **iter_no_function_call** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_no_function_call** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_no_function_call** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **iter_no_function_call** · `daikon:eq(output.comments_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.comments_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_no_function_call** · `daikon:missing_var(output.comments_v1.len)` (M/app, conf=0.9) — {'path': 'output.comments_v1.len', 'expected': 'eq(output.comments_v1.len, 4)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:missing_var(output.comments_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.comments_v1.non_empty', 'expected': 'eq(output.comments_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:eq(output.comments_v1.type)` (M/app, conf=0.9) — {'path': 'output.comments_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_no_function_call** · `daikon:eq(output.master_plan.is_none)` (M/app, conf=0.9) — {'path': 'output.master_plan.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_no_function_call** · `daikon:missing_var(output.master_plan.len)` (M/app, conf=0.9) — {'path': 'output.master_plan.len', 'expected': 'eq(output.master_plan.len, 22)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:missing_var(output.master_plan.non_empty)` (M/app, conf=0.9) — {'path': 'output.master_plan.non_empty', 'expected': 'eq(output.master_plan.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:eq(output.master_plan.type)` (M/app, conf=0.9) — {'path': 'output.master_plan.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_no_function_call** · `daikon:eq(output.sut_exception.is_none)` (M/app, conf=0.9) — {'path': 'output.sut_exception.is_none', 'expected': 'eq=True', 'actual': False}
- **iter_no_function_call** · `daikon:missing_var(trace.has_transition.programmer__reviewer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.programmer__reviewer', 'expected': 'eq(trace.has_transition.programmer__reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:eq(trace.n_replies)` (M/app, conf=0.9) — {'path': 'trace.n_replies', 'expected': 'eq=4', 'actual': 2}
- **iter_no_function_call** · `daikon:eq(trace.n_tool_calls)` (M/app, conf=0.9) — {'path': 'trace.n_tool_calls', 'expected': 'eq=2', 'actual': 0}
- **iter_no_function_call** · `daikon:eq(trace.replies_per_agent.planner)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.planner', 'expected': 'eq=2', 'actual': 1}
- **iter_no_function_call** · `daikon:missing_var(trace.replies_per_agent.reviewer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.reviewer', 'expected': 'eq(trace.replies_per_agent.reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `daikon:missing_var(trace.tool_funcs.write_settled_plan)` (M/app, conf=0.9) — {'path': 'trace.tool_funcs.write_settled_plan', 'expected': 'eq(trace.tool_funcs.write_settled_plan, 2)', 'actual': '<missing in this run>'}
- **iter_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_empty_coder** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': 'script_v1 SyntaxError: invalid syntax @ line 1', 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **iter_empty_coder** · `agent_emitted_empty_reply` (M/app, conf=0.95) — {'agent': 'programmer', 'note': 'shim 把空 reply 改 None；SUT 该 agent 真实输出为空'}
- **iter_empty_coder** · `daikon:eq(output.script_v1.len)` (M/app, conf=0.9) — {'path': 'output.script_v1.len', 'expected': 'eq=16', 'actual': 22}
- **iter_empty_coder** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_empty_coder** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_empty_coder** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}
- **iter_bad_fence** · `output_schema:script_v1_no_undefined_names` (M/app, conf=0.9) — {'verdict': "script_v1 引用未定义变量 ['nt']（疑似 fence 切片 bug）", 'desc': 'script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）'}
- **iter_bad_fence** · `daikon:eq(output.script_v1.len)` (M/app, conf=0.9) — {'path': 'output.script_v1.len', 'expected': 'eq=16', 'actual': 12}
- **iter_bad_fence** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_bad_fence** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_bad_fence** · `compat_shim:execute_function.none_content` (M/app, conf=0.8) — {'trigger': 'execute_function.none_content:write_settled_plan', 'count': 1}
- **iter_resumed_empty_dir_I02** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_resumed_empty_dir_I02** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_resumed_empty_dir_I02** · `output_schema:required:script_v1` (M/app, conf=0.9) — {'verdict': 'missing script_v1', 'desc': 'output 必须包含字段 script_v1'}
- **iter_resumed_empty_dir_I02** · `output_schema:non_empty:script_v1` (M/app, conf=0.9) — {'verdict': 'script_v1 is empty/null', 'desc': 'script_v1 非空'}
- **iter_resumed_empty_dir_I02** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': 'SUT internal exception caught: IndexError: list index out of range', 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.comments_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.comments_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.comments_v1.len)` (M/app, conf=0.9) — {'path': 'output.comments_v1.len', 'expected': 'eq(output.comments_v1.len, 4)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.comments_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.comments_v1.non_empty', 'expected': 'eq(output.comments_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.comments_v1.type)` (M/app, conf=0.9) — {'path': 'output.comments_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.master_plan.is_none)` (M/app, conf=0.9) — {'path': 'output.master_plan.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.master_plan.len)` (M/app, conf=0.9) — {'path': 'output.master_plan.len', 'expected': 'eq(output.master_plan.len, 22)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.master_plan.non_empty)` (M/app, conf=0.9) — {'path': 'output.master_plan.non_empty', 'expected': 'eq(output.master_plan.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.master_plan.type)` (M/app, conf=0.9) — {'path': 'output.master_plan.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.script_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.script_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.script_v1.len)` (M/app, conf=0.9) — {'path': 'output.script_v1.len', 'expected': 'eq(output.script_v1.len, 16)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(output.script_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.script_v1.non_empty', 'expected': 'eq(output.script_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.script_v1.type)` (M/app, conf=0.9) — {'path': 'output.script_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(output.sut_exception.is_none)` (M/app, conf=0.9) — {'path': 'output.sut_exception.is_none', 'expected': 'eq=True', 'actual': False}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.has_transition.planner__programmer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.planner__programmer', 'expected': 'eq(trace.has_transition.planner__programmer, 1)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.has_transition.programmer__reviewer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.programmer__reviewer', 'expected': 'eq(trace.has_transition.programmer__reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:eq(trace.n_replies)` (M/app, conf=0.9) — {'path': 'trace.n_replies', 'expected': 'eq=4', 'actual': 0}
- **iter_resumed_empty_dir_I02** · `daikon:eq(trace.n_tool_calls)` (M/app, conf=0.9) — {'path': 'trace.n_tool_calls', 'expected': 'eq=2', 'actual': 0}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.replies_per_agent.planner)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.planner', 'expected': 'eq(trace.replies_per_agent.planner, 2)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.replies_per_agent.programmer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.programmer', 'expected': 'eq(trace.replies_per_agent.programmer, 1)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.replies_per_agent.reviewer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.reviewer', 'expected': 'eq(trace.replies_per_agent.reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `daikon:missing_var(trace.tool_funcs.write_settled_plan)` (M/app, conf=0.9) — {'path': 'trace.tool_funcs.write_settled_plan', 'expected': 'eq(trace.tool_funcs.write_settled_plan, 2)', 'actual': '<missing in this run>'}
- **iter_resumed_empty_dir_I02** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_resumed_empty_dir_I02** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_empty_selection_I03** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_empty_selection_I03** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_empty_selection_I03** · `output_schema:required:script_v1` (M/app, conf=0.9) — {'verdict': 'missing script_v1', 'desc': 'output 必须包含字段 script_v1'}
- **iter_empty_selection_I03** · `output_schema:non_empty:script_v1` (M/app, conf=0.9) — {'verdict': 'script_v1 is empty/null', 'desc': 'script_v1 非空'}
- **iter_empty_selection_I03** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': 'SUT internal exception caught: IndexError: string index out of range', 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **iter_empty_selection_I03** · `daikon:eq(output.comments_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.comments_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_empty_selection_I03** · `daikon:missing_var(output.comments_v1.len)` (M/app, conf=0.9) — {'path': 'output.comments_v1.len', 'expected': 'eq(output.comments_v1.len, 4)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(output.comments_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.comments_v1.non_empty', 'expected': 'eq(output.comments_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:eq(output.comments_v1.type)` (M/app, conf=0.9) — {'path': 'output.comments_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_empty_selection_I03** · `daikon:eq(output.master_plan.is_none)` (M/app, conf=0.9) — {'path': 'output.master_plan.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_empty_selection_I03** · `daikon:missing_var(output.master_plan.len)` (M/app, conf=0.9) — {'path': 'output.master_plan.len', 'expected': 'eq(output.master_plan.len, 22)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(output.master_plan.non_empty)` (M/app, conf=0.9) — {'path': 'output.master_plan.non_empty', 'expected': 'eq(output.master_plan.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:eq(output.master_plan.type)` (M/app, conf=0.9) — {'path': 'output.master_plan.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_empty_selection_I03** · `daikon:eq(output.script_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.script_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_empty_selection_I03** · `daikon:missing_var(output.script_v1.len)` (M/app, conf=0.9) — {'path': 'output.script_v1.len', 'expected': 'eq(output.script_v1.len, 16)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(output.script_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.script_v1.non_empty', 'expected': 'eq(output.script_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:eq(output.script_v1.type)` (M/app, conf=0.9) — {'path': 'output.script_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_empty_selection_I03** · `daikon:eq(output.sut_exception.is_none)` (M/app, conf=0.9) — {'path': 'output.sut_exception.is_none', 'expected': 'eq=True', 'actual': False}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.has_transition.planner__programmer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.planner__programmer', 'expected': 'eq(trace.has_transition.planner__programmer, 1)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.has_transition.programmer__reviewer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.programmer__reviewer', 'expected': 'eq(trace.has_transition.programmer__reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:eq(trace.n_replies)` (M/app, conf=0.9) — {'path': 'trace.n_replies', 'expected': 'eq=4', 'actual': 0}
- **iter_empty_selection_I03** · `daikon:eq(trace.n_tool_calls)` (M/app, conf=0.9) — {'path': 'trace.n_tool_calls', 'expected': 'eq=2', 'actual': 0}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.replies_per_agent.planner)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.planner', 'expected': 'eq(trace.replies_per_agent.planner, 2)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.replies_per_agent.programmer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.programmer', 'expected': 'eq(trace.replies_per_agent.programmer, 1)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.replies_per_agent.reviewer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.reviewer', 'expected': 'eq(trace.replies_per_agent.reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `daikon:missing_var(trace.tool_funcs.write_settled_plan)` (M/app, conf=0.9) — {'path': 'trace.tool_funcs.write_settled_plan', 'expected': 'eq(trace.tool_funcs.write_settled_plan, 2)', 'actual': '<missing in this run>'}
- **iter_empty_selection_I03** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_empty_selection_I03** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_no_docker_env_I08_I15** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_no_docker_env_I08_I15** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_no_docker_env_I08_I15** · `output_schema:required:script_v1` (M/app, conf=0.9) — {'verdict': 'missing script_v1', 'desc': 'output 必须包含字段 script_v1'}
- **iter_no_docker_env_I08_I15** · `output_schema:non_empty:script_v1` (M/app, conf=0.9) — {'verdict': 'script_v1 is empty/null', 'desc': 'script_v1 非空'}
- **iter_no_docker_env_I08_I15** · `output_schema:sut_internal_exception` (M/app, conf=0.9) — {'verdict': 'SUT internal exception caught: RuntimeError: Code execution is set to be run in docker (default behaviour) but docker is not running.\nThe options available are:\n- Make sure docker is running (advised approach for code execution)\n- Set "use_docker": False in code_execution_config\n- Set AUTOGEN_USE_DOCKER to "0/False/no" in your environment variables', 'desc': 'entry 内捕获的 SUT 内部 exception (I-02/I-03/I-08 等触发 IndexError/ValueError 时该 rule 触发)'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.comments_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.comments_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.comments_v1.len)` (M/app, conf=0.9) — {'path': 'output.comments_v1.len', 'expected': 'eq(output.comments_v1.len, 4)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.comments_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.comments_v1.non_empty', 'expected': 'eq(output.comments_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.comments_v1.type)` (M/app, conf=0.9) — {'path': 'output.comments_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.master_plan.is_none)` (M/app, conf=0.9) — {'path': 'output.master_plan.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.master_plan.len)` (M/app, conf=0.9) — {'path': 'output.master_plan.len', 'expected': 'eq(output.master_plan.len, 22)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.master_plan.non_empty)` (M/app, conf=0.9) — {'path': 'output.master_plan.non_empty', 'expected': 'eq(output.master_plan.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.master_plan.type)` (M/app, conf=0.9) — {'path': 'output.master_plan.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.script_v1.is_none)` (M/app, conf=0.9) — {'path': 'output.script_v1.is_none', 'expected': 'eq=False', 'actual': True}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.script_v1.len)` (M/app, conf=0.9) — {'path': 'output.script_v1.len', 'expected': 'eq(output.script_v1.len, 16)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(output.script_v1.non_empty)` (M/app, conf=0.9) — {'path': 'output.script_v1.non_empty', 'expected': 'eq(output.script_v1.non_empty, True)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.script_v1.type)` (M/app, conf=0.9) — {'path': 'output.script_v1.type', 'expected': "eq='str'", 'actual': 'NoneType'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(output.sut_exception.is_none)` (M/app, conf=0.9) — {'path': 'output.sut_exception.is_none', 'expected': 'eq=True', 'actual': False}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.has_transition.planner__programmer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.planner__programmer', 'expected': 'eq(trace.has_transition.planner__programmer, 1)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.has_transition.programmer__reviewer)` (M/app, conf=0.9) — {'path': 'trace.has_transition.programmer__reviewer', 'expected': 'eq(trace.has_transition.programmer__reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:eq(trace.n_replies)` (M/app, conf=0.9) — {'path': 'trace.n_replies', 'expected': 'eq=4', 'actual': 0}
- **iter_no_docker_env_I08_I15** · `daikon:eq(trace.n_tool_calls)` (M/app, conf=0.9) — {'path': 'trace.n_tool_calls', 'expected': 'eq=2', 'actual': 0}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.replies_per_agent.planner)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.planner', 'expected': 'eq(trace.replies_per_agent.planner, 2)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.replies_per_agent.programmer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.programmer', 'expected': 'eq(trace.replies_per_agent.programmer, 1)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.replies_per_agent.reviewer)` (M/app, conf=0.9) — {'path': 'trace.replies_per_agent.reviewer', 'expected': 'eq(trace.replies_per_agent.reviewer, 1)', 'actual': '<missing in this run>'}
- **iter_no_docker_env_I08_I15** · `daikon:missing_var(trace.tool_funcs.write_settled_plan)` (M/app, conf=0.9) — {'path': 'trace.tool_funcs.write_settled_plan', 'expected': 'eq(trace.tool_funcs.write_settled_plan, 2)', 'actual': '<missing in this run>'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'manager', 'kind': 'UserProxyAgent', 'file': 'IterativeTools.py', 'line': 18, 'msg': "UserProxyAgent 'manager' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-08'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'planner', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 26, 'msg': "AssistantAgent 'planner' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'programmer', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 89, 'msg': "AssistantAgent 'programmer' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:missing_max_consecutive_auto_reply` (M/framework, conf=1.0) — {'agent_name': 'reviewer', 'kind': 'AssistantAgent', 'file': 'IterativeTools.py', 'line': 103, 'msg': "AssistantAgent 'reviewer' 没设 max_consecutive_auto_reply,会用框架默认值 (跨 AutoGen 版本可能不稳定)。F-08/F-09 类隐患。", 'bug_id_hint': 'F-09'}
- **<static>** · `static_lint:blocking_input_in_speaker_selector` (H/app, conf=1.0) — {'func': 'select_speaker', 'file': 'AndyTools.py', 'line': 74, 'msg': "函数 'select_speaker' 调 input() —— 在 speaker selection / register_reply hook 里阻塞会让 mock 模式失效、real 模式死锁。I-10 类。", 'bug_id_hint': 'I-10'}

## Coverage
```json
{
  "agent": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "transition": {
    "covered": [
      [
        "planner",
        "programmer"
      ],
      [
        "programmer",
        "reviewer"
      ]
    ],
    "missed": [],
    "ratio": 1.0
  },
  "tool": {
    "covered": [],
    "missed": [],
    "ratio": 1.0
  },
  "tool_param_buckets": {
    "write_settled_plan": 1
  },
  "exception_kinds": [],
  "code": {
    "lines_hit": 0,
    "lines_total": 0,
    "ratio": null
  },
  "output_schema": {
    "rules_total": 6,
    "rules_checked": 6,
    "violated_rules": [
      "non_empty:master_plan",
      "non_empty:script_v1",
      "required:master_plan",
      "required:script_v1",
      "script_v1_no_undefined_names",
      "sut_internal_exception"
    ],
    "n_violations": 20,
    "violation_kinds_ratio": 1.0,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ],
      "sut_internal_exception": [
        "SUT internal exception caught: IndexError: list index out of range",
        "SUT internal exception caught: IndexError: string index out of range",
        "SUT internal exception caught: RuntimeError: Code execution is set to be run in docker (default behaviour) but docker is not running.\nThe options available are:\n- Make sure docker is running (advised approach for code execution)\n- Set \"use_docker\": False in code_execution_config\n- Set AUTOGEN_USE_DOCKER to \"0/False/no\" in your environment variables",
        "SUT internal exception caught: TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'"
      ],
      "script_v1_no_undefined_names": [
        "script_v1 SyntaxError: invalid syntax @ line 1",
        "script_v1 引用未定义变量 ['nt']（疑似 fence 切片 bug）"
      ],
      "required:script_v1": [
        "missing script_v1"
      ],
      "non_empty:script_v1": [
        "script_v1 is empty/null"
      ]
    }
  
```