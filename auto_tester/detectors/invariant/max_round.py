"""I-INV/max_round_respected —— 总 speaker 转移数不应超阈值 (粗粒度死循环)。

业内对应: MAST FM-1.3 Step Repetition (15.7% 最高频)。
"""
from ...oracle import rule_max_round_respected

__all__ = ["rule_max_round_respected"]
