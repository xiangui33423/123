"""协作故障检测器集合 —— 一文件一故障。

老师明示算缺陷的"agent 间决策重复/冲突/时序/握手"等, 在此结构化检测。
区别于 oracle_c LLM-judge: 规则版可重现、可解释、低成本; 不确定的降 confidence
让 oracle_c 复核 (沿用"不滤幻觉, 分类记录"策略)。
"""
from . import (
    duplication,
    conflict,
    ordering,
    handshake,
    deadlock,
    livelock,
    role_drift,
    context_loss,
    termination,
    resource,
    concurrency,
    tool_misuse,
    invention,
)

COORDINATION_DETECTORS = [
    duplication.detect,
    conflict.detect,
    ordering.detect,
    handshake.detect,
    deadlock.detect,
    livelock.detect,
    role_drift.detect,
    context_loss.detect,
    termination.detect,
    resource.detect,
    concurrency.detect,
    tool_misuse.detect,
    invention.detect,
]

# 故障号 → 检测器入口 (用于覆盖率"故障类覆盖"维度)
RULE_PREFIXES = ["C-DUP", "C-CONF", "C-ORD", "C-HS", "C-DL", "C-LL",
                 "C-RD", "C-CTX", "C-TERM",
                 "C-RES", "C-CONC", "C-TMU", "C-INV"]
