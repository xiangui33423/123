"""静态分析检测器集合 (mas_ir 多 pass 的 re-export, 一文件一检测器)。

实现物在 auto_tester/mas_ir.py (AST → IR 后多 pass), 这里只做命名空间映射,
让 auto_tester/detectors/ 包结构对外一致。
"""
from .missing_safety_config import detect as missing_safety_config
from .blocking_input import detect as blocking_input
from .tool_schema_consistency import detect as tool_schema_consistency
from .hardcoded_assistant_id import detect as hardcoded_assistant_id
from .dead_agent import detect as dead_agent

STATIC_DETECTORS = [
    missing_safety_config,
    blocking_input,
    tool_schema_consistency,
    hardcoded_assistant_id,
    dead_agent,
]
