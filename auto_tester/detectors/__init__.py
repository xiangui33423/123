"""检测器包 (pypto 风格: 一文件一故障)。

入口: `run_all(ctx) -> list[Violation]`。在 `pipeline.run_pipeline` 里每个 case
末尾调一次, 把 violation 汇入主链。

当前只有 `coordination/` 子包 (9 个协作故障检测器, MAS 差异化主线)。后续 Stage3
把 mas_ir 5 pass / oracle 4 rule 渐进迁来 (static/ + invariant/ 子包)。
"""
from .base import DetectorCtx, Detector
from .coordination import COORDINATION_DETECTORS, RULE_PREFIXES


# 全局检测器注册表 —— 加新故障类只要在对应子包加文件并 append 这里
DETECTOR_REGISTRY: list = list(COORDINATION_DETECTORS)


def run_all(ctx: DetectorCtx) -> list:
    """跑所有注册检测器, 收集 Violation。检测器互不依赖, 不短路。"""
    out: list = []
    for det in DETECTOR_REGISTRY:
        try:
            out.extend(det(ctx) or [])
        except Exception as e:
            # 单个检测器挂不应阻止其他—— pipeline 已有 meta-violation 策略
            from ..oracle import Violation
            out.append(Violation(
                rule=f"detector_call_failed/{getattr(det, '__module__', '?')}",
                severity="L", category="unknown",
                confidence=0.0,
                evidence={"exc_type": type(e).__name__, "msg": str(e)[:200]},
            ))
    return out


__all__ = ["DetectorCtx", "Detector", "DETECTOR_REGISTRY", "RULE_PREFIXES",
           "run_all"]
