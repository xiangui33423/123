# tests/ 布局 (pypto 风格三层)

```
tests/
  unit/        # 单元测试: 按 auto_tester/ 模块组织, 一文件测一模块
  system/      # 系统测试: 端到端 per-SUT (test_sut{1,2,3}_*.py)
  detectors/   # 检测器 golden: 一文件测一检测器, 喂合成 ctx → 断言 violation 集
```

约定:
- `unit/test_<module>.py` 测 `auto_tester/<module>.py` (eg. `unit/test_coverage.py`)
- `system/test_sut<N>_<场景>.py` 跑端到端
- `detectors/test_<rule>.py` 用 `DetectorCtx` 合成输入测 `detectors/coordination/<file>.detect`
  - 正例: 触发该故障类的最小 trace → 断言含特定 violation rule
  - 负例: 干净 trace → 断言 violation 列表为空 (避免假阳)

跑: `.venv/bin/python -m pytest tests/` (三层全跑) 或 `pytest tests/detectors/` 只跑检测器。
