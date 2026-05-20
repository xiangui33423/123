"""C-STATIC/blocking_input_in_speaker_selector —— speaker_selector 函数体内 input() 阻塞。

业内对应: 软件工程经典死锁 + MAS-specific (speaker selection 阻塞 = 全 chat 死锁)。
关联 GT: I-10。
"""
from ...mas_ir import pass_blocking_input_in_speaker_selector as detect

__all__ = ["detect"]
