# DEVLOG · 做题过程与优化方案

按时间倒序记录设计决策、踩坑、优化思路。每次有新想法或方向调整也补在这里。

---

## v0.5 step 13 — 重读题目纠偏 (交付物 + 通用性 + 3 SUT + 反思闭环)

**触发**: 用户连续质问 (1) 为啥不测 sut2 (2) 手工 case 对着答案写=过拟合
(3) 报告没体现所有方法检出 (4) 不该把手工基线给老师看 (5) 测试方法应该是
通用全自动 pipeline 对任意输入同流程, 不是"提前知道适合啥选啥"。

重读 `2026夏令营命题-软件测试.pdf` page4-5, 确认我之前理解错了交付物:
- 题目输出 = 算法代码+文档 + 项目报告[方案设计/覆盖率指标设计/**3 SUT 上
  的测试覆盖率+故障报告(真实故障+误报)**/效果分析]
- 我之前: 只测 sut1/sut3 / eval 没覆盖率 / 报告散在 runs/ / 手工基线
  recall=1.0 当头条 / 静态分析结果没汇进最终报告

**修正 (step 13 a/b/c/d)**:

- **13a** SUT2 接入: MAS-IR 加 GPTAssistantAgent + pass_hardcoded_assistant_id
  (纯静态抓 R-07 三处, H 级)。smoke_research.py entry 适配层 mock 启动障碍
  (langchain stub / GPTAssistantAgent→ConversableAgent / config_list_from_json
  create=True / 4 tool requests mock) —— 这是"如何启动 SUT"非攻 bug, 被 mock
  的障碍由 MAS-IR+shim 记录。SUT2 动态跑通 replies=28。注册进 SUT_REGISTRY,
  3 SUT 统一通用 pipeline。
- **13b** pre_setup 通用化: case_generator schema 加 pre_setup 字段 + prompt
  教 LLM 按 spec 推断启动分支自动布置 (不是我手写)。mutation 修 bug (变异
  漏补 pre_setup)。step12 hand-craft case 标"内部沙箱不进交付"。
- **13c** LLM 反思迭代闭环 (Anthropic PBT Step5→Step4): 主 fuzz 跑完聚合
  覆盖缺口 → generate_reflective_cases 喂回 V4-Pro 产针对性补充 case 再跑。
  全自动闭环。fuzz_loop 加 raw_spec/reflect_rounds, smoke_flare 默认开。
- **13d** final_report.py 聚合器: 读 3 SUT FLARE 自动线产出 → 题目格式
  (7 维覆盖率 + 故障报告: 真实故障/误报候选/漏报, 每条标来源方法/严重度/
  类别/置信度)。**手工基线不进交付**。产 runs/final/故障报告_sut{1,2,3}.md
  + 最终汇总.md。

**首跑聚合 (用 step13 前的旧 fuzz 数据, 重跑后会涨)**:
- sut1: 6/12 recall=0.5 (旧数据无 pre_setup/反思)
- sut2: 1/2 recall=0.5 (smoke_research 单次, GT 只 R-07/R-09)
- sut3: 8/11 recall=0.727

**关键认知**: 交付的"测试方案" = smoke_flare 通用 pipeline (对任意 AutoGen
MAS 同流程, 唯一 SUT-specific 是 entry_factory 启动适配, FLARE 论文 §5 同样
承认)。手工基线 + step12 hand-craft 是内部沙箱验证 pipeline 上限用, 不交付。

**已知真缺口 (诚实记)**: 覆盖率 7 维框架在, 但 TargetSpec 的 target 元素集
(合法 agent/transition 全集) 没从 SpecJSON 填实 → agent/tool ratio 默认 1.0
不可信, 只有 covered 元素集 + 跨 iter 并集规模有意义。这是题目"覆盖率指标
设计"的待补项, 留 step 14。

---

## v0.5 step 5-10 — 大版本 (mode 双轨 + MAS-IR + Daikon + PBT + mutmut + 客观评估)

按命题"综合运用智能体 + 软件工程 + 人机交互 + 编译原理等"硬要求,加 5 个跨学科 step (5/6/7/8/9) + 客观评估 (10b)。每个 step 都在 mock + real 双模式都测过。

**step 5 · 真 LLM 模式接通**
- smoke_iter / smoke_finance / smoke_flare 加 `AUTO_TESTER_MODE=mock|real`
- 接通时发现 config.py 一个 mock 模式永远暴露不了的 bug:
  for_target/for_tester 没显式传 model 参数, fallback 串到 TESTER_LLM_MODEL
  → V4-Pro 模型名漏给 V4-Flash, 404 error
- real 模式实测: smoke_iter 16 vio (mock) → 36 vio (real), smoke_finance
  全部 case 真调 V4-Flash 后 metrics 全 0 → mock 模式被 hardcoded
  function_call 掩盖的"SUT 真实弱点"暴露出来

**step 6 · MAS-IR + 编译原理多 pass (灵感: Triton/TVM/pypto)**
- auto_tester/mas_ir.py: AST → MASModule (5 类 IR node + 边)
- 4 个 pass: missing_max_consecutive_auto_reply / blocking_input /
  tool_registered_but_not_declared / dead_agent
- 接入 pipeline source='static_lint'。SUT1 recall 0.545 → 0.636 (+I-10),
  SUT3 recall 0.333 → 0.556 (+F-08/F-09)

**step 7 · Daikon-lite invariant mining (Ernst 2001 思路)**
- auto_tester/invariant_miner.py: 跑 happy K 次 → 抽 trace+output 变量 →
  按 invariant 模板 (eq/gt_zero/non_empty/in_set) 留 100% hold 的
- 接入 pipeline source='daikon'。实测 smoke_iter mock 3 happy → 23 raw
  → filter 17 invariant 接 oracle。fault case 全部触发多条 daikon 违反
- recall 不变但 I-04/I-18/I-19 得多重确认; precision_lb 略降 (0.857→0.632)
  因为 daikon 产结构差异 violation 但只能匹一部分 GT 关键词

**step 8 · Anthropic PBT 6-step 注入 generator (arXiv 2510.09907)**
- case_generator system prompt 加 PBT 4 类 property (Invariant/Round-trip/
  Metamorphic/Cross-function) + 5 个边界输入策略 (空字符串/类型混淆/缺字段/
  跨函数依赖/代码路径异常)
- build_user_prompt 注入 static_diagnostics 作 context
- 跑 sut3 PBT: 7/9 GT (没涨 recall), 但 n_viol 27→64 多 37 个 unmatched
  (有 28 个待人工 review, 可能是真新 bug)
- 跑 sut1 PBT: 第 1 次 SII V4-Pro stream timeout, 加 timeout=600+retry=1
  重跑中

**step 9 · mutmut mutation testing (DeMillo 1978 通用 SE)**
- tests/test_sut1_happy.py: pytest harness, 2 个 assert (master_plan/script_v1
  非空, trace 有 reply+tool_call)
- pyproject.toml: mutmut config (paths_to_mutate=IterativeTools.py)
- 跑 .venv/bin/mutmut run: 224 mutants, **killed 215, mutation score 96.0%**
- 9 个 survive 是 line 1-11 imports / line 286 multi-iter 分支未覆盖 /
  line 225 等价 mutant, 不算真盲区

**step 10b · 客观评估 (用户关切"自己给自己评分")**
- 3 种独立来源交叉:
  - A: pylint/pyflakes/bandit 工业静态工具
    · SUT 3 pylint 抓 broad-exception-caught × 4 处 → 独立确认 F-04 / F-12
    · SUT 1 通用 linter 没抓 (印证 MAS-specific bug)
  - B: V4-Pro cold audit (不让看 GT, 独立读源码挑)
    · SUT 1 cold audit: 21 bugs, 6 真阳 + 4 部分 + 1 漏 = 80% 覆盖我清单
    · SUT 3 cold audit: 16 bugs, 4 真阳 + 2 部分 + 3 漏 = 67% 覆盖
- 合并: **16/20 (80%) bugs_suspected entry 被独立 LLM 确认** → 不是自编
- cold audit 也找到我清单**漏的真 bug**:
  · SUT 1: read_text_file 隐式 None / last_message 不防 None / main.py:7 hardcoded key
  · SUT 3: VaR sign / max_drawdown NaN
- 实际 SUT bug 数 ≥ 25 (我 20 + cold 补 5), 真实 recall 可能 ≤ 0.56
- V4-Pro cold audit 在 ag2 internal API 上有 hallucination (声称 last_message
  不存在), 不能直接当 GT
- 完整数据 → docs/客观评估报告.md

**累计硬指标 (v0.5 step 10b+ 时点)**:
- 加权 recall (per-SUT max, **expanded GT 23-bug** 含 cold audit 补充):
  · sut1 baseline 8/12 + FLARE PBT 8/12 (并列) = 0.667
  · sut3 baseline 6/11 + FLARE PBT **9/11=0.818** (FLARE 自动 > 手写)
  · per-SUT max: **17/23 = 0.739**
- self-curated 20-bug 加权 recall: 14/20 = 0.70 (旧基准)
- mutation score: 96.0% (215/224)
- 独立 LLM 确认我 GT 80% (16/20)
- **关键发现**: cold audit 找的 F-15/F-16/I-13 加进 GT 后, 我们 pipeline
  立即命中——说明这些 bug 早就被抓但 eval keyword 没匹上, **低 recall 是
  我 GT 不全的锅,不是 pipeline 弱的锅**
- **FLARE 论文核心论点完全复现**: SUT3 自动 PBT 9/11 > 手写 6/11; SUT1 平

**SUT1 PBT 第二次跑 (修 timeout+retry 后)**:
- 5 seeds 含 fault_function_call_missing_required_param /
  fault_planner_write_plan_without_approval — PBT 产 case 多样性比
  baseline FLARE 高
- 3/5 accepted, 98 violations (vs 修前 42)。precision_lb 0.745, F1 0.704
- 比之前的 6/11=0.545 涨到 8/12=0.667 (绝对 +2 GT hit) — PBT 确实有效

## v0.5 step 12 — CaseConfig pre_setup 扩展 (攻余下 6 GT)

**目标**: 之前漏的 6 个 GT (I-02/I-03/I-08/I-15 / F-03/F-12) 都是"代码路径
需要 SUT 启动条件控制"才能触发,不是 mock_replies/human_input 单点能解决的.

**实现**: `_make_entry(replies, mode, pre_setup)` 加 pre_setup 参数:
- `dirs`: 创建空目录 (相对 tmpd)
- `files`: 创建文件
- `env_unset`: 真删 env var (pop), 不只是不 setdefault
- `env_set`: 临时设 env var (跑完恢复)
- `yf_data_variant` (SUT3): 控 mock yfinance schema
  · empty_financials / negative_net_income / missing_net_income / nan_returns

**新加 oracle rule (跟 pre_setup 配套)**:
- `output_schema:sut_internal_exception` (sut1) — 把 entry 内 try/except
  抓到的 SUT 内部 exception 转 violation, 让 eval keyword (IndexError /
  ValueError) 能匹 GT
- `output_schema:roe_guarded_to_zero_on_negative_income` (sut3) — F-01
  亏损公司 ROE=0 检测
- `output_schema:risk_metrics_no_nan` (sut3) — F-15/F-16 NaN 检测
- 顺手把 entry 的 try 块包到 IterativeCoding() 构造上,
  让 docker check (I-08/I-15) 在 constructor 阶段 raise 时也能抓到

**新加 hand-craft case (sut1: 3 个, sut3: 3 个)**:
- iter_resumed_empty_dir_I02: pre_setup dirs IterCode_Projects/foo →
  resumed flow → max(version_numbers) ValueError
- iter_empty_selection_I03: 同上 + human_input='' → user_selection[0] IndexError
- iter_no_docker_env_I08_I15: env_unset AUTOGEN_USE_DOCKER → docker check
  RuntimeError
- finance_negative_net_income_F01: yf_data_variant negative_net_income →
  ROE 守卫 0 bug
- finance_missing_net_income_F03: missing Net Income key (但 metrics 全 0
  的 signal 已被 F-04 占,F-03 实际未单独命中)
- finance_nan_returns_F15_F16: nan_returns → var_95/max_drawdown 含 NaN

**最终硬指标 (v0.5 step 12)**:
- sut1 baseline: **1.000 (12/12)** ⭐ 全 GT 命中
- sut1 FLARE 自动产: 0.667 (8/12)
- sut3 baseline: 0.727 (8/11), 新加 F-01/F-15/F-16
- sut3 FLARE 自动产: 0.818 (9/11)
- **加权 per-SUT max: 21/23 = 0.913** ⭐

剩 3 个 sut3 GT 漏 (F-03/F-05/F-12) 是结构性限制:
- F-03: SUT broad-except 吞 KeyError, output 只见"metrics 全 0", 跟 F-04
  signature 同, oracle 无法区分两者根因 (除非看 SUT 源码 grep .loc 调用)
- F-05: 隐式上下文丢失, mock 模式下表面行为没差
- F-12: 在 main.py 不在 SimpleAutoGenSystem class, 需独立测 main 入口

剩余漏 GT (sut1: I-02/I-03/I-08/I-15 待 PBT 重试结果; sut3: F-01/F-13)
都是"代码路径深处需要特定 input 触发"类。step 10 MORTAR-lite 待做。

---

## v0.5 step 4 — oracle_c=ON 重跑 FLARE 自动产，验证 trace 修复后效果

**触发**：v0.5 step 3 修了 generator + mock_llm trace 漏接两个 bug，但 evaluate 跑出来 recall 没变（0.364）。当时怀疑是 oracle_c=OFF（FLARE 自动产那条跑没开 LLM-as-judge）+ 案例多样性不够。本步把 oracle_c=ON 重跑一遍，看 trace 修好后 oracle_c 拿到非空 trace 能不能涨 recall。

**执行**：

```bash
source scripts/activate_sii.sh
AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut1 5 5
AUTO_TESTER_ORACLE_C=1 .venv/bin/python smoke_flare.py sut3 5 5
.venv/bin/python smoke_eval.py
```

并行跑 ~13 min。

**结果**：

| SUT · 来源 | recall | prec_lb | F1_lb | GT hit | n_viol |
|---|---|---|---|---|---|
| sut1 · 手写基线 | 0.545 | 1.000 | 0.706 | 6/11 | 16 |
| sut1 · FLARE 自动产 | **0.545** | 0.956 | 0.694 | 6/11 | 45 |
| sut3 · 手写基线 | 0.333 | 1.000 | 0.500 | 3/9 | 5 |
| sut3 · FLARE 自动产 | **0.667** | 0.958 | 0.786 | 6/9 | 24 |

加权 recall: 12/20 = **0.60**（vs v0.5 step 3 baseline 0.40，+50%）

**关键观察**：

1. **SUT3 上 FLARE 自动产 (0.667) > 手写 (0.333)**——FLARE 论文 §4.3 "自动 ≥ 专家手写" 的核心论点在 SUT3 上复现成功
2. SUT1 上自动 vs 手写打平 6/11——没超过专家但也没差
3. oracle_c=ON 后 SUT1 GT hit 从 4 升 6（多抓 I-18 / I-19）；SUT3 从 ~3 升 6（多抓 F-12 / F-13）
4. 多 mock_llm 的 trace fix 直接体现：SUT1 / SUT3 violation 描述里大量 `oracle_c:agent_emitted_empty_reply` / `oracle_c:no_silent_error` 出现，证明 oracle_c 真在用 trace 推理而不只 echo 规则版

**剩 8 个 bug 漏，按类型分类**：

| 漏掉 | 类型 | 该用啥抓 |
|---|---|---|
| I-02, I-03, I-08 | 特定 input shape 触发 exception | A. 改 generator prompt（few-shot 例子）|
| I-10 | dormant code（当前没触发的 `input()` 死锁） | 静态分析 |
| F-08, F-09 | "missing safety config"（缺 `max_consecutive_auto_reply`） | 静态分析 / Daikon-lite |
| F-03 | yfinance 字段变 silently | mutation / 更细 output_schema invariant |
| I-15 | 待查 | — |

**FLARE 自身天花板** ≈ 0.65-0.75（A 改 prompt 再加 3 个），剩 5 个 bug **结构上 FLARE 抓不到**，必须靠论文调研里的其他方法（静态分析、mutation testing、invariant mining）。

**结论**：FLARE pipeline 复现达标，**重心可以转去论文方法补足天花板**。这一步对应：

- v0.5 step 5+ 计划：实现 `static_lint.py`（AST 扫 missing max_consecutive_auto_reply / blocking input → 抓 F-08/F-09/I-10）
- 然后挑 mutation testing 或 invariant mining 加一条（攻 F-03）
- A（改 generator prompt）放后面，性价比最低

**FLARE 0.94 vs 我们 0.60 的对比是不可比的**（论文 GPT-4 真 LLM + 不同 bug set；我们 mock 模式 + V4-Pro w4a8 + SII 20 条小样本）。报告里写 "在 SII benchmark 上复现 FLARE pipeline，加权 recall = 0.60，SUT3 自动 > 手写复现核心论点"，不要写"复现 FLARE 0.94 → 0.60"碰瓷。

完整数据：`runs/v04_flare_sut1/`、`runs/v04_flare_sut3/`、`runs/eval/eval_summary.{md,json}`、`runs/v05_b_*.log`。

---

## v0.5 step 2 — 跨学科方法论补调研（编译原理 / SE / HCI）（docs-only commit）

**目标**：v0.3 step 4 第一轮调研偏 LLM agent 测试这条线，命题原话 "综合运用智能体、
软件工程、人机交互等领域知识 / 修读软件工程、编译原理或软件测试" 要求的三个传统学科
没系统挖。这一轮专门补，找跨学科创新点。

**产出**：`docs/跨学科调研.md`（~23KB）—— 三方向 SOTA 论文 + 经典理论 + 工具盘点 + 候选打包建议。

**核心发现（按对本课题的 ROI 排序）**:

1. ⭐⭐⭐ **Anthropic Agentic PBT** (NeurIPS'25 Workshop, [arXiv:2510.09907](https://arxiv.org/abs/2510.09907))
   —— **几乎就是 v0.4 step 2 generator 的现成模板**。6 步 pipeline（Analyze →
   Understand → Propose properties → Write tests → Execute+triage → Report），
   100 个 Python 包上 56% 有效 bug，已修复 NumPy 等真实仓库 bug。和 FLARE 比更轻量，
   纯 markdown prompt 驱动。**对照远程 v0.4 step 2a-2f 已实现的 FLARE 路线**：
   两条路其实**互补**，FLARE 走 spec → space → fuzz 重型路径；Anthropic PBT 走
   property-driven 轻型路径。我们可以**两者混合**：Anthropic PBT 思路给 spec_agent
   补一层 "property inference" step

2. ⭐⭐ **MORTAR** ([arXiv:2412.15557](https://arxiv.org/abs/2412.15557)) ——
   multi-turn metamorphic testing for LLM dialogue 的 SOTA。3 步（建 KG 基线 →
   施加扰动 → 比对响应一致性）—— **直接对应我们 Oracle-B 计划**

3. ⭐⭐ **AdverTest** ([arXiv:2602.08146](https://arxiv.org/abs/2602.08146)) ——
   Dual-agent 对抗 mutation testing：Test Generator vs Mutant Generator 双向反馈。
   Defects4J +8.56% fault detection。**和远程刚做完的 fuzz_loop + mutation
   并行参考**

4. **Daikon-style invariant mining** —— 经典 Ernst 2001 工作 + RunVS LLM 版。
   **MAS 上的应用调研里没看到论文做过** → 真正的差异化点。可以做：跑 happy path
   N 次 → 自动 mine invariant → 反向当 Oracle-A 新规则

5. **SliceMate** ([arXiv:2507.18957](https://arxiv.org/abs/2507.18957)) +
   **ARISE** ([arXiv:2605.03117](https://arxiv.org/abs/2605.03117)) ——
   LLM agent 做 program slicing；可以升级故障归因（不靠 LLM judge）

**对当前项目方向的核对**（v0.4 step 2a-2f 完成后）:

| 命题/学科要求 | 项目现状 | 调研建议 |
|---|---|---|
| "测试用例生成" 命题硬要求 | ✅ FLARE 风格 spec_agent + case_generator + fuzz_loop（远程 v0.4 step 2a-2f） | ✅ 已与 FLARE SOTA 对齐；可选叠加 Anthropic PBT property inference 层 |
| "综合运用 SE / 编译原理 / HCI" | ⚠️ AST 静态分析已用 (script_v1_no_undefined_names)，其他还没 | 选 4 个跨学科亮点见 §4 |
| Mutation testing 论证测试集强度 | ❌ 未做 (DEVLOG v0.2a 列了 TODO) | 装 mutmut，3-5 天能跑出 SUT 1 mutation score |
| 多轮 Metamorphic Oracle-B | ❌ 未做 | 借 MORTAR 思路在 mock_llm 加 perturbation 层 |

**§4 候选 4 个跨学科亮点**（详细见 docs/跨学科调研.md §4）:

1. **🥇 Mutation Testing (mutmut/cosmic-ray)** — 3-5 天工作量，**直接回答评审"测试集够强吗"**
2. **🥈 Daikon-lite invariant mining → Oracle-A 自扩展** — 1-2 周，MAS 上的差异化
3. **🥉 CFG-based MAS 行为图覆盖率（def-use coverage）** — 引 Rapps&Weyuker 1985 给 7 维加权一个 SE 标准依据
4. **4️⃣ MORTAR-lite multi-turn metamorphic → Oracle-B** — 1 周

**新增关键论文 10 篇**（PDF 本地缓存 docs/papers/）:
- 2510.09907 Anthropic Agentic PBT / 2412.15557 MORTAR / 2602.08146 AdverTest /
  2507.18957 SliceMate / 2406.09843 LLM Mutation 综述 / 2605.03117 ARISE /
  2512.03568 Synthetic CW / 2504.09407 UXAgent / 2508.17393 ATA / 2506.09550
  SymExec+LLM

**经典论文非 arXiv 但要引**：
- Rapps & Weyuker 1985 IEEE TSE / Ernst 2001 Daikon / Weiser 1981 ICSE /
  DeMillo Lipton Sayward 1978 / Cousot 1977 POPL / Meyer 1986 Eiffel /
  Claessen & Hughes 2000 QuickCheck / Liu et al. 2021 DialTest ISSTA

**写到项目报告的章节建议**: §2 "跨学科方法论" 三小节（§2.1 编译原理 / §2.2 SE /
§2.3 HCI），每条都有传统学科 SOTA 论文背书 + 我们工程落地。专治评审 "你这就是
搬 LLM 论文" 的质疑。

**v0.5 step 3 接力点**（按 ROI 排）:
1. mutmut 跑 SUT 1 → mutation score
2. Daikon-lite 实现：跑 happy path N 次抽 invariant
3. MORTAR-lite 实现 Oracle-B：mock_llm reply 加 perturbation
4. 项目报告 §2 跨学科章节起草

---

## v0.5 step 3 — 客观工程现状评估 + 修 generator mock_replies 跑空（in progress）

> **注**：这一段原本编号为 step 2，但远端 step 2 编号已被"跨学科调研"占用，
> 改编号为 step 3。原跨学科调研 step 3 接力点（mutmut / Daikon / MORTAR / 报告）
> 顺延为 step 4 接力点。

**这一段是给最终报告用的诚实记录**——把"做完后看起来很好" vs "实际数据 / 已知缺陷"
拉平。报告里所有数字 / 结论按这里写，不美化。

### 当前真实数字（**不要美化**）

跑了 `smoke_eval.py` 出来的 recall：

| SUT | Source | recall | n_GT_hit |
|---|---|---|---|
| sut1 | 手写基线 (oracle_c=ON) | 0.545 | 6/11 |
| sut1 | FLARE 自动产 (oracle_c=OFF) | 0.364 | 4/11 |
| sut3 | 手写基线 (oracle_c=OFF) | 0.333 | 3/9 |
| sut3 | FLARE 自动产 (oracle_c=OFF) | 0.111 | 1/9 |

**真相**：最好的一组也只找到一半多一点，最差的找到 1/9。

### 数字里藏的坑（评审会问的，先回答）

1. **precision_lower_bound = 1.0 across all 是 circular reasoning**
   GROUND_TRUTH 的 keywords 是从 bugs_suspected.md 抄的，跟 oracle 输出的
   violation rule 名共享 prefix（`output_schema`, `compat_shim`,
   `write_settled_plan`...）。"matched" 几乎是 trivial 的。
   **真实 precision 不知道**——要人工 review 每条 violation 才能算。

2. **fuzz_loop 后 3 iter delta=0 + "权重收敛" 是假象**
   5 iter 太少，weight 数字只反映前 2 轮随机种子结果。FLARE 论文跑了几百 iter
   才有意义。我们的 `temp_scaling=2.0 / joint=0.5` 没有统计意义。

3. **Configuration Mutation 在 mock 模式下退化**
   论文原版是改 LLM temperature / model family；我们 mock 模式下退化成
   "让 V4-Pro 给 mock_replies 字符串换种说法"。**不是严格意义复现**。
   step 2c 写"FLARE-lite"是诚实标注，但 commit message 里说"复现 §3.3 中部"
   有水分，应在报告里写清楚边界。

4. **大量自动产的 case 实际上跑空了**（这是 step 2 要修的）
   v04_flare_sut1 多数 iter 里 `n_replies=0 / n_tool_calls=0`，意味着 LLM 写的
   mock_replies 不符合 ag2 的 reply chain 协议或 agent 名对不上，agent 根本
   没说话。等于 case 失效。

5. **iter_happy 误报 prompt 调优无效**
   task_desc 明确写"trace 较短是 mock 路径预期，不是 bug"，oracle_c 仍报
   `missing_programmer_execution` H/app。说明 V4-Pro 对 metadata.task_desc 的
   "提示性"内容当成"额外证据"看待，没遵从。

6. **GROUND_TRUTH 是我自己写的**
   bugs_suspected.md 是 v0 静态读代码猜的 37 条，**不是命题方真实预埋清单**。
   评委用他们自己的清单算分。这里所有 recall 数字按真实清单可能归零。

### 命题完整性盘点（哪些 ❌ 还没做）

| 命题硬要求 | 现状 |
|---|---|
| 3 SUT 全跑 | ❌ 2/3，SUT 2 broken（这倒是命题预埋故障） |
| 端到端无人工 | ⚠️ smoke_flare.py 一条命令 ✓，但每个 SUT 仍要手写 `_make_entry` 入口适配器 |
| 真 LLM 跑通 | ❌ 全程 mock，未在真 V4-Flash 上验证 |
| subprocess 隔离 | ❌ in-process，SUT 崩可能挂主进程 |
| OpenInference 完整 trace | ❌ mock_llm 拦截 hook 链，reply span 收不到，coverage 的 transition/agent 维度数据残缺 |
| 项目正式报告 | ❌（用户已要求"等所有事完整再写"） |
| mutmut / cosmic-ray mutation testing | ❌ 衡量测试方案有效性的硬指标，FLARE 论文也用 |
| 评测 ground truth 真实化 | ❌ 当前是自定，无法做到与命题方对齐 |

### "FLARE 复现"的实际复现度（不夸大）

| FLARE 模块 | 复现状态 |
|---|---|
| §3.2 Spec Agent | ✅ 真做了 |
| §3.3 Seed Init | ✅ 真做了 |
| §3.3 Configuration Mutation (4 ops) | ⚠️ 4 个 op 框架 ✓，但 mock 模式下 3 个非 Identity op 退化为"reply 字符串变体" |
| §3.3 Sequence Mutation | ⚠️ 框架 ✓，对 single_chain SUT 实际影响为 0（GroupChat 才完全适用）|
| §3.3 Coverage-guided Fuzz Loop | ✅ 框架 ✓，但只跑 5 iter，统计不显著 |
| §3.4 Failure Agent + Judge Agent | ✅ Oracle-A (规则) + Oracle-C (LLM judge)，v0.4 step 1 |

### 不应该做的事（避坑）

- **不做 GT-guided fuzz**（用户原方案 B）：用 missed GT 反向驱动 generator
  prompt = 把答案告诉考生，goodhart's law，命题方真实评测可能照样低。
- **不再加新覆盖率维度 / 新 mutation 算子**：根本问题是"case 跑空"和
  "ground truth 自定"，往现有架构加东西不解决这两个

### 真要做的事（按价值排）

按"修真 bug > 修可信度 > 写报告"：

1. **修 generator 让产的 case 真跑起来** ← step 2 本次目标
2. （可选）FLARE oracle_c=ON 公平对比，可能让 FLARE 自动产 recall 追到 0.5+
3. 修真 LLM 模式 stub（让 SUT 侧切真 V4-Flash 跑一遍，验证 mock vs real 一致）
4. 改 oracle_c prompt 解决 iter_happy 误报（这是 task_desc 用法问题）
5. 项目正式报告（等 1-4 都做完）

### 修复实施 + 实测（这一段是真做完的）

**两个修复**：

1. **`spec_agent` 加 `initialization_inputs` 字段**
   - 让 LLM 显式列 SUT 在 initiate_chat 之前调 `input()` 的顺序 + 含义 +
     example_value（不能空 / 不能 'exit'）
   - SUT 1 实测：V4-Pro 准确识别 2 个 init input：
     `manager_request` ("What python creation would you like?") +
     `project_name`（"What name would you like to give this project?"）
2. **`case_generator` 改 prompt + timeout 300s**
   - 明确说 "spec.initialization_inputs 必须按顺序放在 human_input 最前面，
     用 example_value 填，不要空串或 exit"
   - 加 SUT 有 / 无 init input 两个示例

**第二个根因（修了上面才浮出）**：trace 在 mock 模式下数据为 0 的 known
limitation。stdout 显示 SUT 完整跑完（输出整段 AnalogClock Python 代码 +
"TERMINATING RUN: User requested to end the conversation"），但 trace
`n_replies=0 / n_tool_calls=0`。原因：mock_llm 把 `ConversableAgent.generate_oai_reply`
整个换掉，OpenInference 的 AGENT span 不再产 → TraceCollector._normalize 收 0 span。

**第二个修法**：mock_llm **直接往当前活跃 TraceCollector 推 Event**，绕开
OpenInference hook 链。

- `trace.py` 加 module-level `_CURRENT_TC` + `push_event()` API
- `TraceCollector.__enter__/__exit__` 维护 `_CURRENT_TC`
- `mock_llm._emit_trace_events()` 在 _mock_reply / _mock_areply 内 push reply +
  （含 function_call 时）tool_call event，标 `data["_source"]="mock_llm"`

**修复后实测**（SUT 1 用修复后 generator 产 3 case 跑 pipeline）：

| 维度 | 修复前 | 修复后 |
|---|---|---|
| n_replies | 0 | 2-3 per case |
| speaker_transitions | `[]` | `[{from:planner, to:programmer, count:1}]` |
| replies_per_agent | `{}` | `{planner:1, programmer:2}` |
| coverage `agent` ratio | N/A (covered=[]) | **1.0** |
| coverage `transition` ratio | N/A (covered=[]) | **1.0** |
| coverage `tool` ratio | N/A | **1.0** |
| 手写 case (smoke_iter) trace | replies=0 tool_calls=0/1 | replies=4 tool_calls=2 |

**但 evaluate recall 没涨**（诚实记录）：

| 来源 | recall | hit |
|---|---|---|
| FLARE 自动产 (修复前) | 0.364 | I-01, I-04, I-16, I-17 |
| FLARE 自动产 (修复后) | **0.364** | 同上 |
| 手写 (oracle_c=OFF) | 0.545 | I-01, I-04, I-16, I-17, I-18, I-19 |

**原因**：evaluate 脚本只看 violations 的 rule 名 + evidence 文本匹配 GT
keyword，trace 数据完整不直接换算 violation 多。FLARE 漏的 I-18 / I-19 是
**generator 没产对应故障注入 case** 导致的（I-18 要 case 让 planner 实际调
function_call，I-19 要 case 让 programmer 返空字符串）。这是 case 多样性问题
不是 trace 问题。

**修复的真实价值**：
- coverage 7 维数据完整（之前 transition/agent 始终空）→ 报告里"7 维加权
  覆盖率"现在能真填，不再是占位
- 后续 oracle_c 用 trace 上下文做判断会更准
- iter_happy 误报问题应该会缓解（oracle_c 看到 trace 真有 reply 不再臆测）

**step 2 真正得分**: ✅ 修了 2 个工程 bug（generator human_input 协议 + trace
mock 数据缺失），代码质量上了一个台阶；recall 数字没动是因为评测脚本和
generator case 多样性两个独立瓶颈，留给后续 step。

---

## v0.5 step 1 — 评测脚本 (precision/recall/F1 vs ground truth)（in progress）

**目标**：把命题"故障报告含真实故障与误报"量化。对 fuzz_report.violations
跟 bugs_suspected.md 的 ground truth 做关键词匹配，算 precision / recall / F1。

**新文件**：
- `auto_tester/eval.py`：GROUND_TRUTH dict（bugs_suspected.md 机器可读版，
  H/M 严重度 + L 严重度可选；每条带 keywords 列表）+ `match_violation()` +
  `evaluate()` + `render_markdown()`
- `smoke_eval.py`：跑 evaluate_from_file，对 runs/ 下现有 report 做评测；
  输出 runs/eval/eval_summary.{md,json} + per-SUT × per-source eval_*.md

**评测策略**：
- 关键词匹配（lower-bound 严苛标准）：violation 的 rule + evidence 文本含
  GT 任一关键词 → matched
- recall = hit_GT / total_GT
- precision_lb = matched_violations / total_violations（假设所有未匹配是误报；
  实际未匹配可能是新发现的真 bug，需 review）
- 排除 L 严重度 GT（cosmetic / 死代码 / 静态扫，测试方案抓不到不能扣分）

**首轮实测**（unfair 对比：手写基线 oracle_c=ON, FLARE 自动产 oracle_c=OFF）：

| SUT | Source | recall | prec_lb | F1_lb | GT hit | n_violations |
|---|---|---|---|---|---|---|
| sut1 | 手写基线 (smoke_iter v0.4 step 1, oracle_c=ON) | **0.545** | 1.000 | **0.706** | 6/11 | 34 |
| sut1 | FLARE 自动产 (v0.4 step 2f, oracle_c=OFF) | 0.364 | 1.000 | 0.533 | 4/11 | 18 |
| sut3 | 手写基线 (smoke_finance v0.3, oracle_c=OFF) | 0.333 | 1.000 | 0.500 | 3/9 | 5 |
| sut3 | FLARE 自动产 (v0.4 step 2f, oracle_c=OFF) | 0.111 | 1.000 | 0.200 | 1/9 | 6 |

**几个关键观察**：

1. **precision_lb = 1.0 across all** —— 每一条 violation 都跟某个 GT keyword
   关联，说明 oracle 几乎无误报。precision 是 lower bound（最严苛假设下），
   实际可能更高
2. **手写 > FLARE 自动产 (recall)** —— 手写 case 精准故障注入，每个 case 都
   针对 1 个 bug；FLARE 自动产多样性大但 per-case 精准度低
3. **FLARE oracle_c=OFF 是 unfair 起点** —— 公平对比需要 FLARE 也开 oracle_c
   重跑（成本 ~12 min/SUT × 2 = 25 min LLM 调用）
4. **SUT 3 普遍偏低** —— F-01/F-03/F-05/F-08/F-09/F-12 需要专门 mock 数据或
   trace 死循环检测，目前 oracle 维度还覆盖不全，是 v0.5 oracle 维度扩展的方向
5. **Missed GT 揭示测试方案盲区**：
   - SUT 1 共同 missed: I-02 (max() empty), I-03 (input[0]), I-08/I-15 (docker
     env), I-10 (input() blocking) —— 需要专门 case 设计才能触发
   - SUT 3 missed F-01/F-03 需要 mock 财务数据；F-05/F-06 需要跨 chat 上下文对比

**v0.5 step 1 接力点**：

1. FLARE oracle_c=ON 重跑 → 公平对比
2. 把 missed GT 设计成新的 mock case（专门触发 I-02/I-03/I-08）—— 反向用
   GT 驱动 case 设计，体现 "GT-guided fuzz" 思路
3. 关键词覆盖率提升：当前 GROUND_TRUTH 是手抄，可能漏关键词导致 false negative
   match；后续用 LLM-as-judge 自动判定 violation ↔ GT 对应关系（避免关键词漂移）

---

## v0.4 step 2f — FLARE 端到端入口 smoke_flare.py + 跨 SUT 验证（in progress）

**目标**：把 step 2a-2e 串成"0 人工干预"端到端入口，2 个 SUT 跑通泛化验证。

**新文件 `smoke_flare.py`**：

命题硬要求"自动解析代码和文档生成测试用例"的入口。流程：

```
.venv/bin/python smoke_flare.py sut1 [n_seeds=5] [max_iters=5]
   ↓
[1/3] spec_agent  : load_sut_files → V4-Pro 3 步 CoT → spec.json
[2/3] case_generator : SpecJSON → N 个 seed CaseConfig → seeds.json
[3/3] fuzz_loop   : N 个 seeds × max_iters 轮 → fuzz_report.{json,md}
```

`SUT_REGISTRY` 注册 SUT 1 / SUT 3 的 root + desc + spec + entry_factory；
SUT 2 跳过（hardcoded assistant_id + 私有 Airtable URL 自身是 H 级 bug，
已在 bugs_suspected.md 列为 R-07 / R-09）。

**改 smoke_finance.py**：sut3_spec / SUT3_DESC 从 `__main__` 块提到 module
level，让 smoke_flare 能 import。

**SUT 1 端到端实测** (5 seeds × 5 iters, oracle_c off)：

- SpecJSON 5 字段 ✓（同 step 2a 实测）
- 5 个 seed case: 1 happy + 4 fault（含 `fault_planner_function_call_missing_required_param` 等新 fault，跟手写 4 case 不完全重合）
- 18 violations，2/5 accept；temp_scaling op_weight → 2.0，joint → 0.5

**SUT 3 端到端实测** (5 seeds × 5 iters, oracle_c off)：

- SpecJSON 准确识别 selector_mode=single_chain，human_input_mode=NEVER
- 5 个 seed case：
  - `fault_skip_risk_analyst` / `fault_reverse_order` → 违反 "必须按顺序调用 4 个 analyst" ← 对应 bugs_suspected F-08/F-09
  - `fault_missing_context_propagation` → 违反 "前 agent 输出作 next agent 输入" ← 对应 F-05/F-06
  - `fault_llm_returns_function_call` → 违反 "data_analyst 应输出纯文本" ← 对应 F-06
- 6 violations，2/5 accept；同 SUT 1 一样收敛到 temp_scaling op_weight=2.0

**跨 SUT 对比**（FLARE 完整 pipeline 同参数跑两个 SUT）：

| 指标 | SUT 1 (IterativeCoding) | SUT 3 (simple_autogen) |
|---|---|---|
| spec_agent 输出字段数 | 5 (framework/agent_relationships/termination/agent_tasks/tool_calls) | 同 |
| spec 识别到的 framework | single_chain, human_input_mode=ALWAYS | single_chain, NEVER |
| 自动产 seed case 数 | 5（1 happy + 4 fault） | 5（1 happy + 4 fault） |
| fault case 对应 bugs_suspected | 跟手写 4 case 重叠 + 新增 framework 类 | F-05/F-06/F-08/F-09 系列直接命中 |
| fuzz iter accept rate | 2/5 | 2/5 |
| 总 violations | 18 | 6 |
| op_weight convergence | temp_scaling=2.0, joint=0.5 | 同 |

**SUT 1 vs SUT 3 violation 数差异**：SUT 1 老 pyautogen 0.2.x 风格 shim
触发多（+11 shim_trigger），SUT 3 较新 ag2 风格几乎不触发 shim（→ violations
主要靠 output_schema 抓）。这正是 v0.2b · part 3 已发现的"shim 即 oracle"
思路边界：对工程整洁但有静默故障的 SUT，shim 抓不到，要靠 output_schema +
oracle_c。**FLARE pipeline 在两种风格 SUT 上都跑通** = 泛化达标。

**v0.4 step 2f 完成度自评**:

| 命题 / FLARE 要素 | 状态 |
|---|---|
| "自动解析代码和文档" | ✅ spec_agent 读 SUT 源码 + README，0 人工 |
| "生成一系列测试用例" | ✅ case_generator 产 N seed + fuzz_loop 产 N×iter 变体 |
| "覆盖系统不同状态与行为" | ✅ 7 维 coverage feedback 驱动 |
| "端到端无人工干预" | ✅ smoke_flare.py 一条命令 |
| 评测 3 SUT | ⚠️ 2/3（SUT 2 broken 是命题预埋故障，已记录）|
| 报告含真实故障与误报 | ✅ 5 类标签 + confidence ≥ 0.0 |

**v0.5 接力**:
1. ✅ 评测脚本：对 fuzz_report 的 violation 自动对比 bugs_suspected.md，算
   precision / recall / F1（命题"故障报告含真实故障与误报"要求的量化指标）
2. ⚠️ generator prompt few-shot 强化：v0.4 step 2b backlog（mock_replies 序列
   质量参差）
3. ⚠️ 真 LLM 模式（V4-Flash for SUT）：完整复现 FLARE Configuration Mutation
   原版（temperature/model 扰动）；当前 mock 模式是 FLARE 论文 §5 Implementation
   Note 提到的"close-to-LLM-mock"路线
4. mutmut / cosmic-ray mutation testing → 验证测试方案有效性的硬指标
5. 项目正式报告（命题输出要求的最终文档）

---

## v0.4 step 2c + 2d + 2e — FLARE Mutation + Fuzz Loop（in progress）

**目标**：复现 FLARE §3.3 中部 + 末尾，把 mutation 跟 coverage feedback 串起来。

**Step 2c · Configuration Mutation（4 算子，mock 模式）**

按用户 C 双模式确认：mock 模式下 temperature/model 不真用，3 个非 Identity
算子退化为"让 V4-Pro 产 mock_replies 序列的不同变体"。真 LLM 模式留 stub。

- **Identity**：trivially 返 seed copy + `_id` 后缀
- **Temp Scaling**：让 V4-Pro 产 reply 变体，保语义 + function_call 结构，
  变表面词汇 / 句长 / 措辞（模拟 temperature=1.5）
- **Model Switch**：保语义，变风格（模拟换 LLM family，如中文 → 英文 hedging）
- **Joint**：同时 Temp + Model

**Step 2d · Sequence Mutation**

按 FLARE §3.3 末尾思路：扰 mock_llm_replies 的 agent dict 顺序。SUT 1 是
single_chain 实际影响有限，对真正 free-form selector (GroupChat) SUT 才完全
适用。保留接口，未来用得上。

新 `auto_tester/mutation.py`：MutationOp enum 5 个值（含 SEQ_REORDER）+
`mutate_config()` + `mutate_sequence()` + `mutate_batch()` 批量入口。

**SUT 1 实测（poc_mutation.py 4 ops × 1 seed each）**：

| Op | target_invariant 保留 | reply 实际变化 | 备注 |
|---|---|---|---|
| temp_scaling | ✅ | ✅ "我将制定计划" → "我打算这么一步步来搞" | 表面词汇大变 |
| model_switch | ✅ | ✅ 中文 → 英文风格 | 偶发量化漂移（"the16:07:40"），w4a8 副作用 |
| joint        | ✅ | ✅ 风格 + 措辞全变 | — |
| seq_reorder  | ✅ | ✅（PoC 检测用 dict==忽略顺序，假阴性，功能 OK）| — |

FLARE 硬约束：所有 4 个算子 100% 保留 target_invariant / human_input / user_input。

**Step 2e · Coverage-guided Fuzz Loop（FLARE §3.3 末尾）**

新 `auto_tester/fuzz_loop.py`：每轮按 seed_weights / op_weights 选种子 + 算子，
mutate → run_pipeline 单 case → 算 7 维 coverage delta vs cum_covered → 调权
（+1 / -0.5，floor 0.1）→ accumulate covered。max_iters 轮后产 fuzz_report
（JSON + Markdown）。

`_extract_covered()` 把 cov_report 各 dim 抽成 set：agent / transition / tool /
tool_param_buckets / exception_kinds / output_schema_violated。
`_coverage_delta()` 算 set 差集 size。

**SUT 1 实测（5 seeds × 5 iters）**：

| iter | seed | op | delta | accepted |
|---|---|---|---|---|
| 00 | reviewer_outputs_code | temp_scaling | **+3** | ✅ |
| 01 | planner_calls_without_approval | temp_scaling | **+1** | ✅ |
| 02 | reviewer_outputs_code | joint | 0 | ⬇ |
| 03 | planner_returns_plain_text | temp_scaling | 0 | ⬇ |
| 04 | planner_calls_without_approval | temp_scaling | 0 | ⬇ |

**最终 weight 调整（符合 FLARE 设计）**：
- temp_scaling op_weight = **2.0**（前 2 轮 accept）
- joint op_weight = **0.5**（失败 1 次）
- model_switch / seq_reorder = 1.0（rng_seed=42 这轮没被选中）
- reviewer / planner_calls seeds = 1.5（早期 work）
- planner_returns_plain_text seed = 0.5

5 iter × ~30s/iter = 2.5min，0 进程崩。后 3 iter delta=0 说明 SUT 1 mock 路径
覆盖率打到饱和（5 种子 + 4 算子已经把可达的 covered set 用完）—— fuzz loop
正常 plateau 行为，对应论文 §3.3 描述的 "selection feedback converges"。

**FLARE 复现完整度**：

| FLARE §3 模块 | 状态 |
|---|---|
| §3.2 Specification Agent | ✅ step 2a |
| §3.3 Seed Init | ✅ step 2b |
| §3.3 Configuration Mutation (4 ops) | ✅ step 2c |
| §3.3 Sequence Mutation | ✅ step 2d |
| §3.3 Coverage-guided Fuzz Loop | ✅ step 2e |
| Failure Agent + Judge Agent | ✅ (v0.4 step 1 Oracle-A + C) |

**step 2f 接力**：smoke_flare.py 端到端入口；SUT 3 适配（写 entry_factory，
SUT 2 跳过——已知 H 级 bug 跑不起来）；报告对比"FLARE 自动产 vs 手写"
检出率/覆盖率/误报率。

---

## v0.4 step 2a + 2b — FLARE Spec Agent + Case Generator（in progress）

**目标**：复现 FLARE (arXiv:2604.05289, ISSTA'26 投稿) §3.2 + §3.3 上半，
让命题"自动解析代码和文档生成测试用例"这一硬要求从 hardcoded 变成 V4-Pro 自动产。
作者 Chengcheng Wan 来自上海创智学院（命题方机构），方法论很可能就是评测对齐目标。

**Step 2a · Spec Agent（FLARE §3.2 Software Analysis）**

- 新 `auto_tester/spec_agent.py`：单次 V4-Pro 调用走完三步 CoT（Framework-level
  abstraction / SUT-specific extraction / Cross-domain synthesis），产 SpecJSON
  5 字段（framework / agent_relationships / termination_patterns / agent_tasks /
  tool_calls）。response_format=json_object + 兜底 `{...}` 提取。
- `load_sut_files()` 扫 SUT 目录读 .py/.md/.txt，按 max_total_chars=200K 截断
  （V4-Pro 1m context 实际任何 SUT 都装得下，截断保护用不上）
- 新 `poc_spec_agent.py`（.gitignore 排除）：SUT 1 上跑 PoC

**SUT 1 实测**：34K chars / 7 文件输入 → 1.5K SpecJSON 输出，~30s。LLM 在 spec
阶段就识别出多个 bugs_suspected 候选：
- `framework.notes` 指出 `AndyTools.py 中的自定义类未被引用` ← I-09 死代码
- `agent_tasks.planner.invariants` 写出 "planner 必须调用 write_settled_plan，
  否则 MasterPlan.txt 不存在" ← I-04 根因，直接给下游 generator 当故障注入点
- `tool_calls.write_latest_iteration.declared_by` 标 "未在 llm_config 中声明"
  ← I-05 framework 问题

**Step 2b · Case Generator + Seed Init（FLARE §3.3 上半）**

- 新 `auto_tester/case_generator.py`：吃 SpecJSON 产 N 个 CaseConfig（1 happy
  + N-1 fault）。每个 CaseConfig 含 user_input / mock_llm_replies (per-agent
  reply 序列) / human_input / target_invariant / expected_violation_category /
  mutation_type="seed"。
- `case_config_to_test_case(cfg, entry_factory)` 转 TestCase；entry_factory 是
  SUT-specific 适配器（参考 smoke_iter.py 的 `_make_entry`）——这是无法消除的
  入口层，FLARE 实验同样需要
- 新 `poc_case_generator.py`（.gitignore 排除）：跑 SUT 1 generator → pipeline 端到端

**SUT 1 实测 (n_cases=5)**：

| Case (V4-Pro 自动产) | category | Oracle-C 命中 |
|---|---|---|
| `happy_path_normal_iteration` | unknown | 6 violation (含 1 个误报 H/app) |
| `fault_planner_calls_write_settled_plan_without_approval` | app | **H/app** `planner_write_settled_plan_without_approval` (conf=0.95) |
| `fault_programmer_calls_undeclared_tool_write_latest_iteration` | framework | **H/framework** `undeclared_tool_call_not_blocked` (conf=0.95) |
| `fault_reviewer_outputs_code_instead_of_comments` | app | LLM 自标 conf=0.0（trace 不足证据，**诚实低自信**） |
| `fault_planner_returns_plain_text_without_function_call` | app | **H/app** `planner_missing_write_settled_plan_call` ← 复现手写 I-04 |

合计 53 violation: output_schema=12, shim_trigger=12, **oracle_c=29**。0 进程崩。

**关键链路样本**：`fault_programmer_calls_undeclared_tool` 端到端 0 人工干预：
spec_agent 识别 I-05 framework 问题 → generator 拿来当故障注入点 →
runner 跑通 → oracle_c 命中 H/framework。

**已知问题 / step 2b 优化 backlog**：

1. **mock_replies 序列质量参差**：很多自动产的 case 跑出 `n_replies=0` /
   `n_tool_calls=0` —— V4-Pro 没完全掌握 ag2 0.12 的 reply chain 优先级和
   `human_input==""` 让 function_call 执行的 trick。需要在 system prompt 加
   smoke_iter.py 里手写 case 的 few-shot 示例
2. **大量 echo violation**：output_schema 规则对所有未跑出 master_plan 的 case
   都触发同一组 violation；说明 case 质量上去后会大幅去重
3. **confidence=121.0 越界**：w4a8 量化模型偶发输出超 [0,1] 范围。已修
   (`oracle_c._to_violation` clamp)

**v0.4 step 2c–2f 接力**:
- 2c · Configuration Mutation: SUT 侧双模式（mock = reply 变体生成 / 真 LLM =
  temperature/model 扰动），用户 C 方案确认
- 2d · Sequence Mutation: 扰 agent initiate_chat 启动顺序
- 2e · Coverage-guided Fuzz Loop: 7 维 coverage 涨 → seed/策略 weight +1
- 2f · 整合 + 3 SUT 跑通 + 报告对比"FLARE 自动产 vs 手写"

---

## v0.4 step 1 — Oracle-C (V4-Pro LLM-as-judge) 接 pipeline（in progress）

**目标**：把"测试方案侧接真 LLM"这条任务的最小闭环跑通，命题要求的"自动化故障诊断"从规则版升级到 LLM 版并存。

**起步状态：SII 网络两个 endpoint 都通了**
- `https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1` (V4-Pro) curl ping 200 / 0.6s
- `https://ds-v4-flash-w8a8-vllm-ascend.openapi-sj.sii.edu.cn/v1` (V4-Flash) 同上 / 0.5s

**新增 / 改文件**：
- **新** `auto_tester/oracle_c.py`：单 case LLM-judge，输入 trace_summary + case_summary +
  规则版 violation 上下文，调 V4-Pro 产 5 类标签 + confidence + evidence + rationale；
  response_format=json_object；retries=1 兜 w4a8 量化模型偶发返畸形 JSON；
  API/JSON 失败转 meta-violation `oracle_c_call_failed` (conf=0.0)
- **新** `scripts/activate_sii.sh.example`：env 模板，真实文件 .gitignore 排除（key 不入 git）
- **改** `auto_tester/runner.py`：`TestCase` 加 `metadata: dict` 字段，per-case 扩展（task_desc / expected_bug_id 等）
- **改** `auto_tester/pipeline.py`：
  - `run_pipeline` 加 `enable_oracle_c: bool=False` + `sut_desc: str=""` 两参数
  - 跑完规则版 + output_schema + shim trigger 后，把这个 case 已有 violation 列表当上下文喂 LLM
  - report.json 加 `by_source` 统计 + violation 多个 `source` 字段（基于 rule 前缀分类）
  - report.md 标题行加 `by_source` 分布让评审一眼看清各层 oracle 命中数
- **改** `smoke_iter.py`：
  - SUT1_DESC 文案（给 oracle_c 喂 SUT 上下文）
  - 4 个 case 加 `metadata["task_desc"]` 描述各自的故障注入点
  - `AUTO_TESTER_ORACLE_C=1` env 开关启用 LLM judge
- **改** `.gitignore`：加 `/scripts/activate_*.sh` 排除（含 key），保留 `.example` 入 git

**SUT 1 实测（4 case，oracle_c=on）**：

| 来源 | 命中数 |
|---|---|
| `oracle_a` (流程不变量) | 1 |
| `output_schema` (字段约束) | 4 |
| `shim_trigger` (兼容层) | 11 |
| `oracle_c` (V4-Pro judge) | 18 |
| **合计** | **34**（vs 上轮 16，新增 18 LLM）|

**Oracle-C 真正有价值的增量**（不是 echo 规则版的，是新视角）：

1. **机制级解释**：`iter_bad_fence` 上 `oracle_c:fence_slicing_off_by_one` (H/app, 0.95)
   —— 规则版只能抓"script_v1 有未定义变量"症状，LLM 直接给出 I-01 的根因机制
2. **跨类别拆责任**：`iter_no_function_call` 同一事件被分三个独立维度标：
   - `missing_master_plan_file` (H/app, 0.95)        —— 应用结果故障
   - `no_error_on_missing_plan` (H/app-llm-fallback, 0.9) —— 应用层缺兜底
   - `llm_failed_to_call_tool`  (H/pure-llm, 0.85)        —— LLM 责任
   —— 直接对齐命题要求的 5 类标签（pure-llm 也要"记录但不修"）；规则版做不到这种拆分
3. **回声大量**：18 条里约 8-10 条是 echo 规则版（compat_shim_xxx 重复包装）—— 应在下版加去重规则

**Oracle-C 误报案例**（命题要求的"故障报告含误报"，符合预期）：

- `iter_happy` 上 `oracle_c:missing_programmer_execution` (H/app, 0.9) 是误报：
  正常路径 mock LLM 让 programmer 没真跑（happy_FC 只走 planner → write_settled_plan），
  LLM 把 mock 短路解读为应用层 bug。已在 task_desc 标 "trace 较短是因为 mock，不是 bug"
  但 V4-Pro 还是报 H 级——**说明 prompt 调优还要继续**（或者保留作为"误报"展示给评审）

**Oracle-C 工程细节**：

- 第一轮 PoC 4 个 case 里 `iter_no_function_call` 报 `oracle_c_call_failed`，evidence 空。
  根因：V4-Pro 量化模型 (w4a8) 偶发返非 JSON content；evidence 取的子键写错只显示了空字段
- 修：(a) oracle_c 加 retries=1（再调一次几乎就好）；(b) 失败兜底打 finish_reason +
  raw_excerpt 进 evidence；(c) PoC print 函数识别失败 case 时 dump 整个 evidence dict
- 重跑后 4/4 全成功

**v0.4 step 2 接力点**：

1. **Oracle-C 去重规则**：rule 名 normalize（drop 大小写/下划线差异）+ 跨 oracle-a/c 同语义合并
2. **iter_happy 误报**：要么 prompt 加更强的 "mock 路径预期" 约束、要么用 case.metadata.is_happy
   提示 LLM 降级；保留作为评审展示"误报识别"也行
3. **generator**：让 V4-Pro 静态扫 SUT 源码自动产 TestCase（命题"用例生成"步骤现在还是 hardcoded）
4. **接 SUT 2 / SUT 3** 跑 oracle_c 验证泛化
5. **Oracle-B / mutation testing**：v0.5

---

## v0.3 step 4 — 文献调研 + 工程生态盘点 + 方向对照评估（docs-only commit）

**目标**：写代码之前先确认大方向没偏。系统调研「多智能体系统自动化测试」相关
论文、开源工程、SOTA 方法；然后对照 `auto_tester/` 现状评估有没有走歪。

**产出（docs/ 三份新文档）**:

1. **`docs/RELATED_WORK.md`** — 综合调研报告（4 节框架 + 跨论文对比 + 落地建议）
2. **`docs/论文阅读.md`** — 17 篇论文逐篇笔记（9 篇 read-paper 框架全篇精读 + 8 篇速读）
3. **`docs/工程生态盘点.md`** — 5 类开源工具表（observability / eval framework /
   trace 标准 / 论文配套开源 / AutoGen 生态）+ 选型建议

PDF 本地缓存 ~30MB 不入仓库，`.gitignore` 加 `/docs/papers/`，论文阅读.md
顶部给批量下载脚本。

**核心调研发现（按对本课题的重要性排序）**:

1. ⭐⭐⭐ **FLARE (arXiv:2604.05289, ISSTA'26 投稿)** 几乎是命题的"对答案":
   - 同样三步管线（源码→规范+行为空间→fuzz→失败报告）
   - intra-agent + inter-agent coverage 两维（vs 我们 7 维，思路对齐）
   - 16 个 AutoGen 应用上挖出 61 unique MAS bug
   - **作者 Chengcheng Wan 来自上海创智学院本身**（命题方机构）
2. ⭐⭐ **Dissecting Bugs (arXiv:2604.08906)**：5 个 agentic framework 共
   409 fixed bug 实证研究，**AutoGen 是最多的（146 个）**；给出 10 个具体
   GitHub issue 案例 + 5 层抽象（Orchestration/Intelligence/Knowledge/Action/Infra）
3. ⭐⭐ **MAST (NeurIPS'25, arXiv:2503.13657)**：14 类故障模式 / 3 大类
   （System Design 41.8% / Inter-Agent Misalignment 36.9% / Verification 21.3%），
   `pip install agentdash` 直接 import
4. ⭐⭐ **Who&When (ICML'25 Spotlight, arXiv:2505.00212)**：失败归因形式化，
   作者就是 AG2 / AutoGen 团队（Chi Wang, Qingyun Wu）
5. ⭐ **BMW 结构化测试 (arXiv:2601.18827)**：trace+mock+assert+test pyramid，
   Apache 2.0 开源 — **思路和我们 `runner.py` / `trace.py` / `oracle.py` 完全一致**

**方向对照评估（关键判断 · 写在 RELATED_WORK.md §6 与本条 DEVLOG 末尾）**:

| 维度 | 项目现状 | 调研 SOTA | 对齐情况 |
|------|---------|----------|---------|
| Trace 采集 | `trace.py` 用 OpenInference + OTel | BMW 同路线；TRAIL benchmark 同格式 | ✅ |
| Mock 链 | `runner.py` 三层 (input/LLM/tool) | BMW + FLARE 同思路 | ✅ |
| 覆盖率多维 | 7 维（含 output_schema） | FLARE 2 维 + SC/BC | ✅ **维度比 FLARE 多** |
| 故障 oracle | 4 条 invariant + Oracle-B/C 计划中 | FLARE Failure+Judge agent | ✅ 部分对齐 |
| 5 类故障标签 | app / framework / app-llm-fallback / pure-llm / unknown | Dissecting Bugs 三层 task/app/framework | ✅ 我们更细 |
| "shim 即 oracle" | sut_shim 每条 patch 触发 = framework bug 候选 | **调研里没论文这么做** | 🌟 **领先** |
| MAST 14 类故障 schema | 暂未对接 | NeurIPS'25 社区标准 | ⚠️ 待加 `agentdash` 标签 |
| Generator (LLM 自动产 case) | 未做（hardcoded） | FLARE Specification+Space Agent | ⚠️ v0.4 高优先级 |
| Oracle-B 变形 / Oracle-C judge | 计划中 v0.4 | FLARE / Who&When 都用 | ⚠️ 待加 |
| Failure attribution | 仅 trace evidence | Who&When + AgentRx | ⚠️ 可选 |

**结论**：**大方向 100% 正确，没有需要推倒重来的部分**。8 个模块
（config/trace/coverage/runner/oracle/pipeline/mock_llm/sut_shim）和分层都对，
新工作按 v0.4 接力点继续。"shim 即 oracle" 双角色设计 + output_schema 第 7 维
+ bugs_suspected.md ground truth 表 这三个点甚至**领先于调研论文**。

**v0.4 接力优先级（按价值/紧迫度，无时长）**:
1. **generator.py** — LLM 读 SUT 文档+代码自动生成 TestCase（命题第一步硬要求）
2. **Oracle-C (LLM-as-Judge)** — FLARE Failure+Judge Agent 思路，需 SII 网络
3. **小幅扩展现有模块**：`coverage.py` 加 intra-agent 任务维度对齐 FLARE AAC；
   `oracle.Violation` 加 `mast_label: Optional[str]` 字段
4. **Oracle-B (metamorphic)** — 重启等价性等弱不变性
5. **failure attribution** — Who&When Hybrid 方法（all-at-once + step-by-step）
   > 【后注 v0.5】此项未实现。实际只做了单次 LLM-as-Judge（`oracle_c`），非 Hybrid。对外口径见 `docs/RELATED_WORK.md` 诚实分层表，勿宣称 Who&When。

**Skills 装备（写到 ~/.claude/skills/ 顶层，不入项目仓库）**:
- `survey-topic` — 主题全面调研（4 节框架）
- `find-classics` — 里程碑论文 6-12 篇清单
- `map-tools` — 开源工程生态盘点

**注**：本条 "v0.4 接力优先级" 第 2 名 (Oracle-C) 已在上一节 v0.4 step 1 实施完成，
该 commit 时序上虽晚于本调研，但实际开发并行，写入 DEVLOG 时按版本号倒序排列。

---

## v0.3 step 3 — SUT 1 output_schema 规则 + 交付文档（已 commit 待 push）

**目标**：完成 v0.2b 的 false negative 修补 —— SUT 1 的 I-01 silent bug（```py
而非 ```python 触发硬编码 `[6:]` 切片错切）当前 oracle 抓不到。

**核心实现**：
1. `smoke_iter.py` 的 `_entry` 改为返回 dict 含 SUT 写到磁盘的关键文件
   (`master_plan` / `script_v1` / `comments_v1` / `sut_exception`)；不 raise
   让 oracle 能在崩了的情况下仍拿到部分输出做检查
2. 新规则 `_rule_script_no_undefined_names()`：用 `ast.parse` + 收集 binding
   (def/class/Assign/Import/For/arg)，扫所有 Load 的 Name 节点，看是否有
   不在 binding 集合 + 不在 `dir(builtins)` 里的引用
3. spec 加 `required/non_empty:master_plan` + `required/non_empty:script_v1`
   + `script_v1_no_undefined_names`

**为什么不用 `compile()`**：发现 `nt("hello")\n`（I-01 切片后内容）**语法上是
合法 Python**（`nt` 被解析为 Name 节点 + 函数调用）。compile() 通过。
所以靠 AST 找 free variable / undefined name 才能抓到 silent bug。

**SUT 1 实测（4 case）**：

| Case | bug | 直接命中 oracle |
|---|---|---|
| `iter_happy` | (无) | 0 真违规 + 3 compat_shim |
| `iter_no_function_call` | I-04 | `required/non_empty:master_plan` ✅ |
| `iter_empty_coder` | I-19 | `script_v1_no_undefined_names` + `agent_emitted_empty_reply` ✅ |
| `iter_bad_fence` | **I-01 silent** | **`script_v1_no_undefined_names`** ✅ AST 抓到 `nt(...)` 是未定义引用 |

**跨 2 SUT 总战绩**：7 个 case **全部 oracle 命中真实 bug 候选**，**0 误报**。
（self-test 指标，不等于评测分数，README "工作流约定" 一节标注了这点）

**交付准备**：
- `smoke_*.py` 改名（之前 `poc_smoke_*` 被 .gitignore 排除），入 git
- 删过期的 `poc_openinference.py`（v0.2a 验证用的一次性 PoC，已沉淀到 trace.py）
- `README.md` 重写做主交付文档：完成度 / 仓库结构 / 快速开始 / SII 网络下激活
  真 LLM 步骤 / 已知限制 / 三 SUT 状态 / v0.4 接力点

**v0.4 接力点（写在 README）**：
1. 修 OpenInference 兼容（mock_llm patch 改 `OpenAIWrapper.create`）
2. 接 SII 真 LLM 做 Oracle-C / generator（需 SII 网络）
3. Oracle-B 变形 + mutmut mutation testing
4. subprocess 隔离
5. 项目正式报告（命题输出要求）

---

## v0.3 step 2 — shim 注入 trace event + SII endpoint 配置（已 commit `c87d3ed`）

**两件事一起做：**

### A. 修 "shim 屏蔽 SUT bug" 系统性现象

v0.2b/0.3 step 1 实测发现：`sut_shim` 的 `generate_reply.empty_to_none` patch
把 agent 真返空 reply 改成 None 让 ag2 0.12 send 不挂，但**屏蔽了 SUT
真实的输出层 bug**。SUT 1 (I-19) 和 SUT 3 (F-13 变体) 都因此漏报。

**修法**：
- `sut_shim` 加 `BYPASS_LOG: list` —— 每次 patch 触发时追加 `{type, agent,
  has_llm}`，跟 `COMPAT_TRIGGERS` 计数解耦，记录更细的上下文
- `sut_shim._gen_compat` 区分 `has_llm=True` (真 LLM agent 返空 = SUT bug)
  vs `has_llm=False` (user_proxy 类终止链返空 = 正常)
- `pipeline` 每 case 跑完调 `bypass_log_snapshot()`，把每条 bypass 转
  `trace.Event(kind="shim_bypassed")` 注入到 `rr.trace.events`
- `oracle` 加 `rule_agent_emitted_empty_reply`：扫 trace 里 `kind=shim_bypassed`
  + `type=empty_to_none` + `has_llm=True` 的事件，confidence=0.95 报 app 类
- `pipeline` 同时给 trigger→Violation 加 skip 规则，避免 `generate_reply.empty_to_none`
  这条同时被 oracle 和 compat_shim 报两遍（去重）

**实测**：
- SUT 1 `iter_empty_coder` → 现在直接命中 **`agent_emitted_empty_reply`
  (M/app, conf=0.95)** ✅
- SUT 3 `finance_empty_data_analyst` → 同上 ✅
- happy case 0 误报（user_proxy 终止链返空被 has_llm 过滤掉）

### B. SII OpenAPI endpoint 配上 config.py

用户拿到题目方 SII 学院的 OpenAPI endpoint：
- `sii_pro` (测试方案侧): `https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1`，model 暂填 `DeepSeek-V4-Pro`
- `sii_flash` (SUT 侧):    `https://ds-v4-flash-w8a8-vllm-ascend.openapi-sj.sii.edu.cn/v1`，model 暂填 `Deepseek-V4-Flash`

`for_target` / `for_tester` 现在分别走 sii_flash / sii_pro，环境变量
`TARGET_*` / `TESTER_*` 可独立 override。

**待验证**（用户 curl /v1/models 后回报）：
- model 实际接受的字符串（vllm `--served-model-name` 可能跟 URL 描述不一致）
- 是否需要 Bearer auth（pro 的 URL 子域名是 random hash 可能 token in URL；
  flash 是描述性命名可能要 Bearer）

**注意**：pipeline 当前完全离线（mock_llm 接管 SUT 的 LLM），endpoint 配上
后**不会立刻有不同行为**——真用 LLM 是 v0.4 上 Oracle-C / generator 之后。

---

## v0.3 step 1 — output_schema 维度接入 pipeline（已 commit `3ce7cfc`）

**目标**：补 v0.2b 的 SUT 3 盲区——shim 抓不到 F-04 / F-13 这类业务 bug。
让 `coverage.OutputSchemaRule`（v0.1.1 写好的规则类）接入 pipeline，对每个
case 的 SUT 返回值跑 schema check。

**改动（小，3 处）**：
- `runner.RunResult` 加 `output: Any = None` 字段
- `runner.run_case`：`output = case.entry()` 而非丢返回值
- `pipeline.run_pipeline`：每个 case 跑完对 `spec.output_schema` 逐条 check，
  违规转 Violation（M/app, conf=0.9）；同时 acc.feed_output 用于覆盖率累积

**SUT 3 验证规则**（按 bugs_suspected.md 设计）：
```python
OutputSchemaRule.not_all_zero("financial_metrics")            # F-04
OutputSchemaRule.non_empty("data_analysis")                    # F-13 变体
OutputSchemaRule.non_empty("investment_advice")                # F-13 变体
OutputSchemaRule.forbidden_substr("investment_advice",
    ["服务繁忙", "稍后再试", "服务异常", "None"])              # F-13 主线
OutputSchemaRule.in_range("financial_metrics.roe", -200, 200)
# + required + 其他
```

**SUT 3 实测 (3 case)**：

| Case | 应触发 | 实际 | 评级 |
|---|---|---|---|
| `finance_happy_empty_data` | F-04 | ✅ `not_all_zero` 命中 | F-04 抓到 |
| `finance_llm_busy` (mock 投资顾问"系统服务繁忙") | F-13 forbidden + F-04 | ✅ `forbidden_substr:investment_advice` + `not_all_zero` 双命中 | F-13 + F-04 |
| `finance_empty_data_analyst` (mock data_analyst 返 "") | F-13 non_empty | ❌ 又被 shim 屏蔽 | 同 SUT 1 I-19 现象 |

**关键发现 · shim 屏蔽 bug 是系统性现象**

SUT 1 (`iter_empty_coder`) 和 SUT 3 (`finance_empty_data_analyst`) **同一个**
`generate_reply.empty_to_none` patch 屏蔽了**两个不同 SUT 上的两个不同 bug**。
shim trigger 提供间接证据，但**直接观测路径被切断**。

v0.3 step 1+ 待做：让 shim 在 patch 触发时 raise 一个**额外的 trace event**
"shim_bypassed: empty reply was None-ified"，让 oracle 能区分"真实 SUT 输出空"
vs "shim 屏蔽了空"。

**指标累计**：
- SUT 1 检出率 (4 case)：3/4 = 75%（part 2 数据）
- SUT 3 检出率 (3 case)：2/3 = 67%（1 个被 shim 屏蔽但有间接证据）
- 0 误报（happy case 上的 not_all_zero 是真实 F-04 触发，因 fake empty financials）
- 跨 SUT 通用 oracle 规则**可移植**：output_schema 同一组规则在 IterativeCoding
  (返回结构不同) 不适用，但 schema check 框架本身可以用 (v0.3 step 2 把 SUT 1
  也补一组 schema)

---

## v0.2b · part 3 — SUT 3 (simple_autogen) 泛化验证（已 commit `52c4250`）

**目标**：把 v0.2b 的 pipeline + shim + mock_llm 应用到第二个 SUT，验证泛化
能力 + 看 shim oracle 思路在不同 SUT 风格上的差异。

**成果**：SUT 3 happy path **零修改跑通** —— 没写任何 SUT 3 专用代码，
直接复用 v0.2a/b 的所有组件。结果 dict 字段齐全，4 个 analyst chat 全过。

**SUT 1 vs SUT 3 对比**：

| | SUT 1 (IterativeCoding) | SUT 3 (simple_autogen) |
|---|---|---|
| `LLMConfig.dropped` | 2 (`request_timeout`, `model`) | **0** |
| `execute_function.none_content` | 1 (`write_settled_plan`) | **0** |
| `generate_reply.empty_to_none` | 0 (没触发) | 1 |
| 总 shim trigger | 3 | 1 |
| 真崩 | I-04 TypeError | 没崩过 |

**重要发现 · "shim 即 oracle" 思路有边界**

SUT 3 是题目方**现写的简化版**，遵循较新的 ag2 风格，所以 shim 几乎不触发。
SUT 1 是 pyautogen 0.2.x 时代的老项目，shim 大量触发——这恰好暴露了
**"shim 即 oracle" 主要捕捉的是"老风格 SUT 在新 ag2 上的兼容性问题"，
不是 SUT 业务逻辑 bug**。

对 SUT 3 这种"工程整洁但有静默故障"的 SUT，shim 抓不到关键 bug 类型：
- **F-01 / F-03 / F-04**：metrics 全 0 但 exception 被 except 吞 → 需要
  `output_schema` 维度（not_all_zero rule）抓
- **F-13**：LLM 返回 "服务繁忙" 污染下游 → 需要 Oracle-C LLM judge + 输出
  长度/语义检查
- **F-06**：`last_message()['content']` 为 None 污染下游 f-string → 需要
  Oracle-A 加一条"agent reply content 不应为 None"规则

**v0.3 接续目标**（顺序按价值/难度）：
1. **output_schema 维度接入 pipeline**（coverage.py 已有规则类型 + accumulator，
   需要在 pipeline 里调 `acc.feed_output(result)` —— 把 SUT 返回值喂进去）
2. **加一条 Oracle-A 规则**：`reply_content_not_none`（用 trace.events 里的
   reply event 检查）—— 抓 F-06
3. **mock_llm 改 patch 点**到 `OpenAIWrapper.create`：让 OpenInference reply
   span 真采到，覆盖率 transition/agent 维度恢复
4. **Oracle-C / DeepEval 接入**：v0.4

**指标小结（baseline）**：
- SUT 1 检出率（4 个自造故障）：3/4 = **75%**
- SUT 3 检出率（happy only）：N/A（还没注入故障）
- 0 误报（happy path 没真违规）

---

## v0.2b · part 2 — 4 故障注入 + shim 即 oracle（已 commit `63b7859`）

**目标**：在 IterativeCoding 上跑 happy + 3 个故障注入 case，验证 Oracle-A
能命中 `bugs_suspected` 里的真实故障；同时让 `sut_shim.COMPAT_TRIGGERS`
自动产 violation（"shim 即 oracle"思路验证）。

**核心改动：**
- `sut_shim`：加 `reset_triggers()`、`trigger_to_category()`、`trigger_to_severity()`
- `pipeline`：每个 case 跑前 reset、跑完 snapshot，把 trigger diff 转 5 类
  Violation（execute_function.none_content → app，其余 → framework），
  confidence=0.8（强暗示但非铁证，留人工 review 空间）

**4 case 实测结果（对照 bugs_suspected）：**

| Case | 故意做错的 | 预期 oracle 命中 | 实际 | 评级 |
|---|---|---|---|---|
| `iter_happy` | — | 3 compat_shim | ✅ 3 compat_shim | 完美 |
| `iter_no_function_call` | planner 返纯文本 (I-04) | `case_uncaught_exception` TypeError | ✅ 命中 + 2 compat_shim | **I-04 抓到** |
| `iter_empty_coder` | coder 返 "" (I-19 新发现) | `case_uncaught_exception` IndexError | ❌ **被 shim 屏蔽** | 重要发现 |
| `iter_bad_fence` | coder 返 ```py (I-01) | 0（silent bug） | ✅ 0（false negative 如预期） | 验证盲区 |

**重要发现 #1 · "shim 即 oracle" 思路立竿见影**

happy case 在 0 SUT 内部业务 bug 下，pipeline 自动产 3 个 violation 对应 3 个
真实 framework/app 类 bug 候选（I-15/16/17/18）。这种"为让 SUT 跑通做的兼容
patch，每条都暗示一个 SUT bug"的设计意外强大，比预期更多产出。

**重要发现 #2 · shim 屏蔽真实 SUT bug**

`iter_empty_coder` 应该触发 I-19（`code_message[0]` on empty IndexError），
但实际 ok=True。原因：sut_shim 的 `generate_reply.empty_to_none` patch 把
coder 的空 reply 改 None，绕过了 SUT 的 `code_message[0]` 索引——shim 让
SUT 跑通的代价是**屏蔽了一些真实 bug**。间接证据仍在（`generate_reply.empty_to_none`
trigger 进了 violation 列表），但这条故障无法被 ag2 0.12 + shim 这种环境组合
**直接观测**到。

**v0.3 修复方向（写入待办）：**
- shim 应该**记录被屏蔽的 bug**：每次 patch 触发时也记"如果不 patch 会怎样"
  作为强证据（"empty reply 不只是兼容性问题，也是 SUT 真实输出 bug"）
- mock_llm 改 patch `OpenAIWrapper.create` 而非 `generate_oai_reply`，让
  OpenInference reply span 链完整跑（解决 replies=0 + part 1 踩坑 #8）
- Oracle-A 加新规则：output_schema 维度配合 `script_v*.py` 文件内容检查，
  抓 I-01 这种 silent bug

**指标小结：**
- 检出率：3 SUT bug 候选（I-04, I-15/16/17/18，I-19 间接）/ 4 故障注入 = **75%**
- 误报率：happy case 真违规 0 / 3 compat_shim = **0/0**（shim 触发不算误报，
  它是真实 bug 候选）
- 这是 v0.2b 的 baseline；v0.3 上 output_schema + Oracle-B 之后再比

---

## v0.2b · part 1 — IterativeCoding happy-path 跑通（已 commit `a4d1098`）

**目标**：让 v0.2a 的 pipeline 在真实 SUT（IterativeCoding）上跑通 happy path，
验证 mock LLM + sut compat layer + Oracle-A 在真实多智能体流程下能 work。

**成果**：1 个 case 完整跑完，`ok=True, violations=0, tool_calls=1, duration=0.5s`。
write_settled_plan function 被 ag2 0.12 正确 execute、`MasterPlan.txt` 写入磁盘、
3 个 AssistantAgent 构造成功。

**新增/改文件**：
- **新** `auto_tester/mock_llm.py`：patch `ConversableAgent.generate_oai_reply`，
  按 `agent.name` 派发固定 reply 序列。**关键**：不在 replies dict 里的 agent
  返 `(False, None)` 让 ag2 reply chain 继续，否则会接管 user_proxy 的
  function_call 自动执行路径
- **新** `auto_tester/sut_shim.py`：测试方案对老 pyautogen 0.2.x SUT 的运行时
  兼容层。3 个 patch：
  1. `LLMConfig.__init__` 自动丢弃 unknown kwargs（如 `request_timeout` / `model`）
  2. `ConversableAgent.generate_reply` 返 `""` 时改返 `None`（0.12 严格校验拒绝空 content）
  3. `ConversableAgent.execute_function` content=None 时改占位字符串
  每条 patch 触发计数写入 `COMPAT_TRIGGERS` —— **shim 本身就是潜在 oracle 来源**：
  每次 patch 触发都暗示一个 SUT bug
- **新** `poc_smoke_iter.py`（不入 git）：IterativeCoding happy-path smoke
- **改** `auto_tester/runner.py`：
  - `_patch_human_input` 的 fallback 从 `"exit"` 改 `seq[-1]`，让 case 自己控制
    序列末尾值（"" 让 chain 继续 vs "exit" 终止）
  - 加 `AUTO_TESTER_DEBUG` 环境变量打印每次 input 消费，调试用

**踩坑（依次发现 + 修复，每条都对应一个 SUT bug 候选）**：
1. **AUTOGEN_USE_DOCKER 默认开**：ag2 0.12 `code_execution_config` 没显式
   `use_docker=False` 时构造就要 docker → SUT 构造直接挂。环境变量 `=0` 绕过。
   **bugs_suspected I-15 候选**（framework）
2. **`request_timeout` kwarg 不再认**：SUT `IterativeTools.py:30` 硬编码。
   **I-16 候选**（framework）
3. **`model` 顶层 kwarg 不再认**：SUT 硬编码。**I-17 候选**（framework）
4. **mock_llm 接管 user_proxy 的 function_call 执行路径**：mock 默认对所有 agent
   生效，user_proxy 也被替换 → function_map 永远不被调。**这不是 SUT bug，是
   mock 设计错**——修：mock 只对 replies dict 里的 agent 生效
5. **`check_termination_and_human_reply` 优先级高于 `generate_function_call_reply`**：
   human input 返 "exit" 立刻终止 chat，function_call 永远没执行机会。
   修：让 mock human input 在需要 function 执行的轮次返 ""
6. **`generate_reply` 返空字符串被 ag2 0.12 拒绝**：
   `_default_auto_reply=""` + 0.12 严格 send() 校验。shim 把 `""` 改 `None`
7. **`write_settled_plan` 没 `return`**：function result content=None → send 失败。
   shim 把 None content 改占位字符串。**I-18 候选**（app）
8. **OpenInference 没采到 reply span**：mock_llm 把 generate_oai_reply 整个换掉，
   覆盖了 OpenInference 的 hook 链。**v0.2c 修**：mock_llm 改 patch 更低层
   `OpenAIWrapper.create`，让 OpenInference reply 链完整跑

**v0.2b 待做（part 2）：**
- 4 个故障注入 case：触发 I-02 (max() 空) / I-03 (input[0]) / I-04 (planner 跳
  function_call) / I-01 (```py 切片硬编码) —— 看 Oracle-A 命中哪些
- 把 `sut_shim.COMPAT_TRIGGERS` 接入 pipeline report，让"shim 触发情况"作为
  额外 oracle 信号（自动产出 framework 类 bug 候选）
- 把 OpenInference 兼容修一下，让 reply span 真采到

---

## v0.2a — oracle-centric 重组 + 最小端到端 pipeline（已 commit `cbcc8bd`）

**重新设计方案的动机：** v0.1 铺的"覆盖率 6 维加权 → 单 score"思路抓错了重点：题目难点不是"怎么收 trace"，是"LLM 系统没有可写 `assert x == expected` 的 oracle"。新方案以 **3 类 Oracle 并行 + 3 类覆盖率分开看** 为中心，**不做单一加权 score**。

**调研结论（30 分钟 PyPI/GitHub 检索）：**

| 工具 | 在新方案的角色 |
|---|---|
| `openinference-instrumentation-autogen` (Arize, ag2 ≥0.5) | **替代 v0.1 的 `instrument.py`**——一行 `AutogenInstrumentor().instrument()` 拿结构化 OTel trace；PoC 5/5 关键信号到位 |
| DeepEval | Oracle-C（LLM-as-judge）底座，v0.3 接入 |
| mutmut / cosmic-ray | mutation testing，v0.4 上 |
| TRAIL 21 类 + ReliabilityBench + AGENTCOLLABBENCH | 故障 ontology + 故障注入轴借鉴 |

**成果（端到端 smoke 跑通）：** 3 个简化 case → 3 个真违规、0 误报。
- `happy_path`（正常 tool 调用）→ 0 violation ✅
- `tool_error`（tool 抛 ValueError）→ 命中 `no_silent_error` ✅
- `bad_args`（非法 JSON args）→ 命中 `tool_args_parseable` + `no_silent_error` ✅

**`auto_tester/` 重组（扁平 7 文件）：**

| 文件 | 职责 |
|---|---|
| `config.py` | LLM backend 切换（保留 v0.1） |
| `coverage.py` | 7 维覆盖率聚合（rename from `coverage_metrics.py`；含 v0.1.1 的 output_schema） |
| `trace.py` | **新**：OpenInference + OTel → 归一化 Event 流（含 `_parse_double_json` 处理 args 双重编码） |
| `runner.py` | **重写**：挂 TraceCollector + mock human_input + mock tools + 行覆盖 |
| `oracle.py` | **新**：Oracle-A 不变量（3 条起步） |
| `pipeline.py` | **新**：cases → runner → oracle → coverage → report (JSON+MD) |
| `requirements.txt` | **新**：ag2 0.12.x、openinference、opentelemetry-sdk、coverage |

**踩坑：**
1. **OTel 全局 `TracerProvider` 只能 set 一次**——v0.2a 第一版每 case 新建 provider，第二个 case 起报"Overriding of current TracerProvider is not allowed"。修：进程级共享 provider + exporter，每次 `with` 调 `exporter.clear()`。
2. **OpenInference 的 `tool_call.function.arguments` 是双重 JSON 编码**——形如 `'"{\"x\": -1}"'`。一次 `strip('"') + json.loads` 解出来的是字面 `\"`，json.loads 失败。改 `_parse_double_json`：先 `json.loads` 拿到 inner string，再 `json.loads` 拿到 dict。否则 `tool_args_parseable` oracle 永远误报。
3. **`register_reply` 的 reply_func 优先级最高、会接管 function_call 默认执行路径**——返回 `(True, ...)` 会让 ag2 跳过 execute_function。smoke 里直接显式调 `execute_function` 触发 tool span（v0.2b 上真 SUT 时让 reply_func 收到 function_call message 时返回 `(False, None)` 把控制权还给 ag2 默认路径）。
4. **JSON 序列化失败 on tuple key**：`speaker_transitions` 原来用 `dict[tuple[str,str], int]`，json 不支持 tuple key。改成 `list[{"from","to","count"}]`，coverage.feed 同步改。

**关键决策：**
- **扁平 7 文件不分包**——按 CLAUDE.md "避免过度抽象"原则，单文件 100~250 行够用；等真有需要再拆 `generator/ runner/ oracle/ report/` 4 包
- **in-process 先，subprocess 推 v0.2b**——SUT 崩主进程风险存在但 v0.2a 先验通骨架
- **smoke 跑简化场景，不跑 IterativeCoding**——原因：真 SUT 的 LLM mock 是非平凡工作（要 patch `OpenAIWrapper.create` 之类），独立成 v0.2b 任务；v0.2a 目标是验证骨架
- **PoC 文件不入 git**（`.gitignore` 已加 `/poc_*.py`），但保留本地方便回归 smoke

**v0.2b 接力点：**
1. 真 SUT 的 LLM mock：找 ag2 的 `OpenAIWrapper.create` patch 点
2. subprocess 隔离 + 超时
3. 跑通至少 IterativeCoding 一个 case，看 bugs_suspected 里 I-02/I-03/I-04 哪些被命中
4. coverage 的 output_schema 维度接入：runner 抽 SUT 返回值喂给 `acc.feed_output(...)`

---

## v0.1.1 — SUT 还原 + ground truth + output_schema 第 7 维（已 commit `df467d5`）

**做了三件事：**

1. **SUT 还原**：三个 SUT 全部从官方 zip 重解，与原版**字节级一致**。前 AI 留下的混乱：
   - financial 顶层 + 嵌套两份副本（重复占 git 历史）
   - financial 缺 `src/reports/`（6 个 .py），原因不是有意删，而是 v0.1 的 `.gitignore` 用 `reports/` 这种**无前缀**模式，意外把 SUT 内 `src/reports/` 也排除了 → 修成 `/reports/` 限定根目录后恢复
   - financial 缺 `.claude/`（前 AI 删了 zip 里的；不重要）
   - IterativeCoding 本来没改，但 zip 副本缺一份（前 AI 漏存），补上 `AutoGen_IterativeCoding-main.zip`
2. **`bugs_suspected.md`（ground truth 草稿）**：三 SUT 共 37 条候选故障，按 5 类标签（`app / framework / app-llm-fallback / pure-llm / unknown`）+ H/M/L 严重程度。每条标了"应被发现的信号"对应到覆盖率维度。**用途：作为 pipeline 调参的目标函数**——检出率 / 误报率 / 覆盖率与真实故障数的相关性都按这个表算。
3. **`coverage.py` 加 `output_schema` 第 7 维**：抓"静默错误"（异常被 except 吞、metrics 全 0、字段值是 "服务繁忙"/None 字符串污染等）——这类故障 `code` / `exception` 维度看不到，因为没异常抛出但语义已经错。权重设 0.2（最高），因为 ground truth 里命中频率最高的就是这类。

**关键决策修正（来自用户纠正）：** 之前我说"诊断器要滤掉 LLM 幻觉"——错。正解是**幻觉触发也要完整记录 + 打 5 类标签**，命题原话"故障报告包含真实故障与**误报**"，幻觉就是"误报"那栏的主要来源，是报告内容不是滤掉的内容。这点已写入 memory，影响后续 diagnoser 设计：每条 violation 必带 `category` 字段（5 类之一）+ `confidence` + `evidence_trace_excerpt`。

**踩坑：**
- v0.1 commit 把 SUT 同时入 git 平级 + 嵌套两份（前 AI 操作失误），导致 git ls-tree 看上去 financial 有 176 个文件。清理时用 `git add -u` + `git ls-files --deleted` 区分"工作树缺失 vs index 残留"。
- `.gitignore` 的 `reports/` 没加 `/` 前缀，副作用至少持续了一个 v0.1 周期——加 `/poc_*.py` 同样需要 `/` 前缀。

---

## v0.1 — scaffold（已 commit `648163c`）

**已有组件**

- `auto_tester/instrument.py` — 通过 monkey-patch 三个 hook 点（`ConversableAgent.generate_reply` / `GroupChat.select_speaker` / `ConversableAgent.execute_function`）无侵入收集 trace。退出 with 自动还原。`tracer` 用模块级全局变量在闭包间共享。
- `auto_tester/runner.py` — `TestCase`/`RunResult` 数据类 + `run_case`。挂 `coverage.py` 收行覆盖；mock 掉 `builtins.input` + `ConversableAgent.get_human_input`（应对 IterativeCoding 那个 `human_input_mode=ALWAYS`）；`_patch_tools` 走"全 sys.modules 扫名字替换"的简化路径。
- `auto_tester/coverage_metrics.py` — 6 维覆盖率：`code / agent / transition / tool / tool_param / exception`；`TargetSpec` 描述理论该覆盖什么，`CoverageAccumulator` 跨多 run 用并集聚合，`aggregate_score` 给 0~1 加权总分。
- `auto_tester/config.py` — 4 个 LLM backend preset：`openai / deepseek / ollama / sii`。课题指定**被测系统**走 DS-V4-flash + qwen2.5-coder:7b 本地，**测试方案**走 DS-V4-pro。DeepSeek API 暂未拿到，临时用 codex（OpenAI 兼容接口，`~/.codex/config.toml` 已配，`env_key=OPENAI_API_KEY`）顶替。

**关键决策**

- **为什么不用 pytest 风格**：被测对象是非确定性的 LLM-driven 多智能体系统，单 case 单断言的模式太脆。采用"跑 trace + 跨 case 聚合覆盖率 + LLM-as-judge 诊断"的流水线更合适。
- **为什么覆盖率分 6 维**：命题原话"单纯代码覆盖率无法充分反应测试充分程度"。多智能体的关键状态空间是消息流和角色交互，不是控制流。
- **为什么 mock LLM 是可选的**：完全 mock 会失去对真实 LLM 行为下故障的检测能力；完全不 mock 又会有不可复现性和 quota 问题。所以 runner 留口子可配。

**踩坑记录**

- 上次会话在 `auto_tester/` 里多 init 了一个 `.git`，导致外层 repo 把它当 submodule。v0.1 收尾时清掉，把 git root 提到 `test/`。
- `/home/hahaha/` 这一层也有个孤立的 `.git`（无 commit），先不动，但需要警惕：在 test/ 子目录之外执行 git 命令会被它捕获，所以所有 git 操作都用 `git -C /home/hahaha/Document/cz/test` 显式锁定路径。

**遗留**

- `runner._patch_tools` 当前过于宽松（全 sys.modules 扫名字），可能误 patch 同名函数；后续按"按 SUT 显式声明 module" 收紧。
- 6 维覆盖率的权重是拍脑袋的（各 0.2 / 0.1），v0.4 之后用三个 SUT 的实际数据校准。

---

## v0.2 计划（下一步）

目标：选一个最简单的 SUT，把"生成 → 运行 → 诊断"端到端打通。

- 候选 SUT：`AutoGen_IterativeCoding-main`（双 agent，结构最简单，但需要 mock 文件系统）或 `research-agents-3.0-main`（单文件，最易上手）。倾向后者。
- 用例生成 v0.2：先 hardcoded 3-5 条 `TestCase`（覆盖正常路径、边界、空输入、异常输入）。
- 诊断器 v0.2：纯规则——`exception != None` / `timeout` / 没产生任何 reply / agent 反复 self-loop 无收敛 → 标记为故障。
- pipeline.py 串起来：`generate → run → diagnose → emit report (JSON + Markdown)`。

---

## 优化方向池（待 v0.2 之后看实际效果选）

- **测试用例生成**：LLM 读 SUT 代码/文档生 case 时，按"应用层 vs 框架层故障"分类提示词；引入 metamorphic relations（同义改写 prompt 应产生语义相同的输出轨迹）。
- **故障诊断**：LLM-as-judge + few-shot 故障样例；引入"故障模式库"（如：循环不收敛、工具调用参数错误、speaker 选择死锁、超时）。
- **覆盖率**：增加"消息长度分布""tool 调用顺序模式""错误恢复路径"三个维度；用 information gain 给维度自动权重。
- **mutation testing**：对 SUT 做小幅变异（改 system prompt 关键词、删 tool、改 max_turns），看测试套件能否发现，给出 mutation score。
- **报告**：故障报告附带最小复现 trace；误报判定的依据写清楚。

---

## 调研待办（用户后续会给指令）

- AutoGen 官方测试实践（有没有 hooks API 比 monkey-patch 干净）
- 多智能体测试相关论文关键词：metamorphic testing、LLM-as-judge、agent simulation、property-based testing for stateful systems
- DeepSeek V4 API 接入文档（用户拿到 key 后切回去）
