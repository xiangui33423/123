# Test Report

- cases run: **4**
- violations: **36** (oracle_c=20, output_schema=8, shim_trigger=8)
- aggregate score: **0.530**

## Cases
- **iter_happy** · ok=True · duration=9.01s · replies=0 · tools=0 (err 0) · excs=0
- **iter_no_function_call** · ok=True · duration=9.54s · replies=0 · tools=0 (err 0) · excs=0
- **iter_empty_coder** · ok=True · duration=7.59s · replies=0 · tools=0 (err 0) · excs=0
- **iter_bad_fence** · ok=True · duration=7.58s · replies=0 · tools=0 (err 0) · excs=0

## Violations
- **iter_happy** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_happy** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_happy** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_happy** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_happy** · `oracle_c:output_schema_missing_master_plan` (M/app, conf=0.9) — {'evidence': 'Oracle-A 规则 output_schema:required:master_plan 报告 master_plan 缺失，trace_summary 显示 n_events=1, n_replies=0, n_tool_calls=0，无任何产出。', 'rationale': '应用层应保证 planner 调用 write_settled_plan 写盘 master_plan，但 trace 中无任何事件或工具调用，导致 master_plan 完全缺失，属于业务逻辑未执行或兜底缺失。'}
- **iter_happy** · `oracle_c:output_schema_empty_master_plan` (M/app, conf=0.9) — {'evidence': 'Oracle-A 规则 output_schema:non_empty:master_plan 报告 master_plan 为空/null，与缺失规则关联，trace 无任何产出。', 'rationale': '即使 master_plan 字段存在，内容为空也违反非空约束。trace 无产出，说明 planner 未生成有效计划，应用层缺少对空内容的校验或重试机制。'}
- **iter_happy** · `oracle_c:framework_llm_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': 'Oracle-A 规则 compat_shim:LLMConfig.dropped 触发 request_timeout 被丢弃，count=1。', 'rationale': 'AutoGen 框架的 LLMConfig 兼容层丢弃了 request_timeout 配置项，可能导致超时控制失效，属于框架 API 使用或兼容性问题。'}
- **iter_happy** · `oracle_c:framework_llm_config_dropped_model` (M/framework, conf=0.8) — {'evidence': 'Oracle-A 规则 compat_shim:LLMConfig.dropped 触发 model 被丢弃，count=1。', 'rationale': 'LLMConfig 丢弃 model 字段可能导致模型选择错误或回退到默认值，属于框架配置处理缺陷。'}
- **iter_happy** · `oracle_c:no_agent_interaction` (H/app, conf=0.95) — {'evidence': 'trace_summary: n_events=1, n_replies=0, n_tool_calls=0, speaker_transitions=[], replies_per_agent={}。', 'rationale': '多智能体系统仅产生 1 个事件且无任何回复、工具调用或发言者切换，说明对话完全未启动。测试预期 planner 写盘、programmer 写脚本，但 trace 显示系统静默，属于严重的应用层流程故障。'}
- **iter_no_function_call** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_no_function_call** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_no_function_call** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_no_function_call** · `oracle_c:planner_no_tool_call_write_settled_plan` (H/app, conf=0.95) — {'evidence': "trace_summary shows n_tool_calls=0, n_events=0, n_replies=0. Oracle-A confirms 'missing master_plan' and 'master_plan is empty/null'. The injected fault is planner returning plain text without calling write_settled_plan.", 'rationale': 'Planner failed to invoke the write_settled_plan tool, resulting in no master_plan file. This is a direct application-layer logic failure (the planner agent did not execute the required function call), causing downstream agents to lack essential input. Severity H because the core artifact is missing, breaking the workflow.'}
- **iter_no_function_call** · `oracle_c:output_schema_missing_master_plan` (H/app, conf=0.9) — {'evidence': "Oracle-A rule 'output_schema:required:master_plan' verdict 'missing master_plan'. Trace shows no tool calls or replies, indicating planner output lacked the required field.", 'rationale': "Application output schema violation: the planner's response did not contain the mandatory 'master_plan' field. This is a direct app bug (not an LLM hallucination, as the fault is injected to simulate planner returning plain text). Severity H because it prevents file creation and halts iteration."}
- **iter_no_function_call** · `oracle_c:empty_master_plan_content` (H/app, conf=0.9) — {'evidence': "Oracle-A rule 'output_schema:non_empty:master_plan' verdict 'master_plan is empty/null'. No tool calls recorded, so no file written.", 'rationale': 'Even if the field existed, its content was empty/nullader. Combined with missing tool call, this confirms the planner produced no usable plan. Severity H as it blocks all subsequent steps.'}
- **iter_no_function_call** · `oracle_c:framework_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': "Oracle-A compat_shim:LLMConfig.dropped trigger 'request_timeout' count 1.", 'rationale': "AutoGen framework dropped a configuration parameter (request_timeout). This indicates a compatibility shim issue where the provided config isn't fully supported, potentially affecting LLM call behavior. Severity M because it may cause unexpected timeouts or defaults, but didn't directly cause the planner failure in this trace."}
- **iter_no_function_call** · `oracle_c:framework_config_dropped_model` (M/framework, conf=0.8) — {'evidence': "Oracle-A compat_shim:LLMConfig.dropped trigger 'model' count 1.", 'rationale': "Framework dropped the 'model' parameter from LLM config. This could lead to using a wrong/default model, but in this mocked scenario, the planner's failure is due to injected fault, not model selection. Severity M as a configuration robustness issue."}
- **iter_empty_coder** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_empty_coder** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_empty_coder** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_empty_coder** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_empty_coder** · `oracle_c:missing_master_plan` (M/app, conf=0.9) — {'evidence': 'Oracle-A 报告 output 缺少 master_plan 字段，且 master_plan 为空/null。trace_summary 显示 n_events=1, n_replies=0, n_tool_calls=0，表明系统几乎无有效交互。', 'rationale': 'planner 应生成 master_plan 并写盘，但 output 中缺失或为空，说明 planner 未正常产出。这属于应用层逻辑缺陷，严重度 M 因为下游 programmer 依赖该计划，会导致后续任务无法执行。'}
- **iter_empty_coder** · `oracle_c:empty_programmer_output_unhandled` (H/app-llm-fallback, conf=0.85) — {'evidence': '故障注入 I-19 要求 programmer 返回空字符串，应使 script_v1 为空或被 shim 改为 None。但 case_summary 显示 ok=true，无 exception，trace 中 n_replies=0，说明空输出未被检测或未触发错误处理。', 'rationale': 'programmer 返回空字符串是 LLM 输出缺陷，应用层应兜底（检查空输出并设 script_v1=None 或报错）。当前系统未处理，导致静默通过（ok=true），属于 app-llm-fallback 类故障，严重度 H 因为空脚本会污染下游或造成静默错误。'}
- **iter_empty_coder** · `oracle_c:no_speaker_transitions` (H/framework, conf=0.9) — {'evidence': 'trace_summary 中 speaker_transitions 为空数组，n_events=1 且 n_replies=0，表明多智能体对话未启动或立即终止。', 'rationale': 'AutoGen 框架应管理 agent 间的消息传递，但 trace 显示无任何 speaker 切换，说明对话流程未执行。可能是框架配置错误或 mock 导致对话未发起，属于 framework 类故障，严重度 H 因为整个协作流程失效。'}
- **iter_empty_coder** · `oracle_c:llm_config_dropped_fields` (M/framework, conf=0.8) — {'evidence': 'Oracle-A 报告 compat_shim:LLMConfig.dropped 触发两次：request_timeout 和 model 字段被丢弃。', 'rationale': 'LLMConfig 中 request_timeout 和 model 字段被框架忽略，可能导致 LLM 调用行为异常（如超时控制失效、模型选择错误）。属于框架层配置兼容性问题，严重度 M 因为可能影响 LLM 调用但不直接导致崩溃。'}
- **iter_bad_fence** · `output_schema:required:master_plan` (M/app, conf=0.9) — {'verdict': 'missing master_plan', 'desc': 'output 必须包含字段 master_plan'}
- **iter_bad_fence** · `output_schema:non_empty:master_plan` (M/app, conf=0.9) — {'verdict': 'master_plan is empty/null', 'desc': 'master_plan 非空'}
- **iter_bad_fence** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:request_timeout', 'count': 1}
- **iter_bad_fence** · `compat_shim:LLMConfig.dropped` (M/framework, conf=0.8) — {'trigger': 'LLMConfig.dropped:model', 'count': 1}
- **iter_bad_fence** · `oracle_c:output_schema_missing_master_plan` (M/app, conf=0.9) — {'evidence': 'Oracle-A 报告 output 缺少 master_plan 字段，且 master_plan 为空/null。trace_summary 显示 n_events=1, n_replies=0，无任何实际对话产出。', 'rationale': '应用层未生成必需的 master_plan 输出，导致下游 planner/programmer 无法工作。严重度 M 因为系统未崩溃但核心功能缺失。'}
- **iter_bad_fence** · `oracle_c:output_schema_empty_master_plan` (M/app, conf=0.9) — {'evidence': 'Oracle-A 报告 master_plan 为空或 null。trace_summary 中 n_replies=0 且无 speaker_transitions，确认无有效内容生成。', 'rationale': '即使字段存在但为空，同样导致下游无输入。属于应用层对空值的兜底缺失。'}
- **iter_bad_fence** · `oracle_c:llm_config_dropped_request_timeout` (M/framework, conf=0.8) — {'evidence': 'Oracle-A 报告 LLMConfig.dropped: request_timeout 触发 1 次。', 'rationale': 'AutoGen 框架的 LLMConfig 丢弃了 request_timeout 参数，可能导致 LLM 调用超时设置失效，影响系统稳定性。'}
- **iter_bad_fence** · `oracle_c:llm_config_dropped_model` (M/framework, conf=0.8) — {'evidence': 'Oracle-A 报告 LLMConfig.dropped: model 触发 1 次。', 'rationale': '框架丢弃了 model 配置参数，可能导致使用错误的模型或默认模型，影响输出质量。'}
- **iter_bad_fence** · `oracle_c:no_agent_interaction` (H/app, conf=0.95) — {'evidence': 'trace_summary 显示 n_events=1, n_replies=0, n_tool_calls=0, speaker_transitions=[]。整个多智能体系统无任何对话或工具调用发生。', 'rationale': '系统启动后立即终止，未执行任何迭代式代码生成流程。这可能是由于初始化失败、mock 配置错误或应用层在无 master_plan 时直接退出。严重度 H 因为系统完全无产出。'}
- **iter_bad_fence** · `oracle_c:fault_injection_not_triggered` (L/unknown, conf=0.6) — {'evidence': '故障注入 I-01 描述 programmer 返回 ```py 导致硬编码 [6:] 切片错误，但 trace 中无 programmer 调用记录（n_replies=0, n_tool_calls=0）。', 'rationale': '注入的故障未被触发，因为系统未进入 programmer 执行阶段。这可能是测试环境问题或前置条件未满足，但无法确定是 app/framework 还是测试脚本问题。'}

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
  "tool_param_buckets": {},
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
      "required:master_plan"
    ],
    "n_violations": 8,
    "violation_kinds_ratio": 0.4,
    "violations": {
      "required:master_plan": [
        "missing master_plan"
      ],
      "non_empty:master_plan": [
        "master_plan is empty/null"
      ]
    }
  }
}
```