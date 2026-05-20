"""检测器包 (一文件一故障)。

入口: `run_all(ctx) -> list[Violation]`。在 `pipeline.run_pipeline` 里每个 case
末尾调一次, 把 violation 汇入主链。

子包:
- `coordination/`  9 个 MAS 协作故障检测器 (C-DUP/CONF/ORD/HS/DL/LL/RD/CTX/TERM)
- `static/`        5 个 MAS-IR 静态分析检测器 re-export
- `invariant/`     4 个流程不变量规则 re-export
"""
from .base import DetectorCtx, Detector
from .coordination import COORDINATION_DETECTORS, RULE_PREFIXES
from . import static as static_detectors    # noqa: F401  (子包暴露)
from . import invariant as invariant_detectors    # noqa: F401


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
