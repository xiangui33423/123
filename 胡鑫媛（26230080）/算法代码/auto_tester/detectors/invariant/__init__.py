"""流程不变量检测器集合 (oracle.py 4 条规则的 re-export, 一文件一检测器)。

实现物在 auto_tester/oracle.py, 这里只做命名空间映射。每个文件导出一个
InvariantRule 工厂函数, 走 pipeline.run_pipeline 现有 check_all 链路。
"""
from .max_round import rule_max_round_respected
from .tool_args import rule_tool_args_parseable
from .no_silent_error import rule_no_silent_error
from .empty_reply import rule_agent_emitted_empty_reply


def default_invariant_rules() -> list:
    """4 条流程不变量, 供 pipeline 使用 (等价于 oracle.default_invariants)。"""
    return [
        rule_max_round_respected(),
        rule_tool_args_parseable(),
        rule_no_silent_error(),
        rule_agent_emitted_empty_reply(),
    ]


INVARIANT_RULES = [
    rule_max_round_respected,
    rule_tool_args_parseable,
    rule_no_silent_error,
    rule_agent_emitted_empty_reply,
]
