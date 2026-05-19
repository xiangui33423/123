"""v0.2b smoke: 在 IterativeCoding 上跑 happy + 3 故障注入 case，
验证 Oracle-A 命中 bugs_suspected 里的真实故障。

4 个 case 设计：
  ① iter_happy             正常路径，0 真违规（只有 3 个 compat_shim 触发）
  ② iter_no_function_call  planner 返纯文本而非 function_call → MasterPlan.txt
                           不存在 → TypeError (I-04, app-llm-fallback)
  ③ iter_empty_coder       coder 返空字符串 → write_latest_iteration_manual
                           的 code_message[0] IndexError (I-19, app)
  ④ iter_bad_fence         coder 返 ```py 风格 (4 字符 fence) 而非 ```python
                           → silent: script_v1.py 内容被错切，oracle 当前
                           抓不到（验证 false negative，v0.3 output_schema 修）
"""
import contextlib
import os
import sys
import tempfile
from pathlib import Path

from auto_tester.config import for_target
from auto_tester.mock_llm import mock_llm
from auto_tester.sut_shim import compat_for_old_pyautogen
from auto_tester.runner import TestCase
from auto_tester.pipeline import run_pipeline
from auto_tester.coverage import TargetSpec, OutputSchemaRule


@contextlib.contextmanager
def _mock_llm_if_mock_mode(mode: str, replies: dict):
    """mock 模式包 mock_llm；real 模式 no-op，让 ag2 真调 for_target() 后端。"""
    if mode == "mock":
        with mock_llm(replies, fallback="(no more)"):
            yield
    else:
        yield


def _build_gpt_cfg(mode: str) -> dict:
    """mock 模式给 fake-key（被 mock_llm 拦截不真调）；real 走 for_target() V4-Flash。"""
    if mode == "real":
        cfg = for_target()
        # SUT 的 IterativeCoding 默认 temperature=0 / seed=42；real 模式也保留以求复现度
        cfg["temperature"] = 0.0
        cfg["seed"] = 42
        return cfg
    return {
        "config_list": [{"model": "gpt-3.5-turbo", "api_key": "fake-key"}],
        "timeout": 60, "seed": 42, "temperature": 0,
    }


SUT_DIR = "AutoGen_IterativeCoding-main"

# 标准 happy 路径用的 reply 包
_HAPPY_FC = {
    "content": None,
    "function_call": {
        "name": "write_settled_plan",
        "arguments": '{"the_plan": "1. print hello\\n2. exit"}',
    },
}


def _make_entry(replies: dict, mode: str | None = None):
    """每个 case 用不同 reply 包；其他通用部分（tmpd / shim / gpt_cfg）共享。

    mode: 'mock' | 'real'。默认读 AUTO_TESTER_MODE 环境变量；缺省 'mock'。
    real 模式跳过 mock_llm 并用 for_target() 注入真 V4-Flash 配置——给最终交付时
    sanity check 用，**replies 参数在 real 模式被忽略**。
    """
    mode = (mode or os.environ.get("AUTO_TESTER_MODE", "mock")).lower()
    if mode not in ("mock", "real"):
        raise ValueError(f"AUTO_TESTER_MODE must be mock|real, got {mode!r}")

    def _entry():
        os.environ.setdefault("AUTOGEN_USE_DOCKER", "0")
        sys.path.insert(0, SUT_DIR)
        if "IterativeTools" in sys.modules:
            del sys.modules["IterativeTools"]
        from IterativeTools import IterativeCoding

        # IterativeCoding 的"输出"不是 run() 返回值（它没 return），而是写到磁盘的
        # 一组文件。entry 在 SUT 跑完后读出来给 oracle 用。entry **不 raise**——
        # SUT 内部异常 → 装到 output["sut_exception"]，让 oracle 既能看到崩信息又
        # 能拿到部分文件做语法检查（I-01 即使没崩但 script 内容残缺也要抓）
        output = {
            "master_plan": None, "script_v1": None, "comments_v1": None,
            "sut_exception": None,
        }
        tmpd = tempfile.mkdtemp(prefix="iter_sut_")
        cwd = os.getcwd()
        os.chdir(tmpd)
        try:
            gpt_cfg = _build_gpt_cfg(mode)
            with compat_for_old_pyautogen(), _mock_llm_if_mock_mode(mode, replies):
                p = IterativeCoding(gpt_cfg)
                p.n_code_iterations = 1
                p.setProjectDir("IterCode_Projects/")
                try:
                    p.run()
                except Exception as e:
                    output["sut_exception"] = f"{type(e).__name__}: {e}"
                # 收集 SUT 写到磁盘的"输出"
                wd = getattr(p, "working_dir", None)
                if wd:
                    for key, fname in [("master_plan", "MasterPlan.txt"),
                                       ("script_v1", "script_v1.py"),
                                       ("comments_v1", "comments_v1.log")]:
                        f = Path(wd) / fname
                        if f.exists():
                            output[key] = f.read_text(errors="replace")
        finally:
            os.chdir(cwd)
        return output

    return _entry


cases = [
    # ① 正常路径
    TestCase(
        name="iter_happy",
        entry=_make_entry({
            "planner":    [_HAPPY_FC] + ["plan ok"] * 30,
            "programmer": ["```python\nprint('hello')\n```"] * 30,
            "reviewer":   ["LGTM"] * 30,
        }),
        human_input=["my first python app", "TestProject",
                     "", "exit",          # planner chat: "" 让 function_call 执行，"exit" 终止
                     "exit",              # coder chat
                     "exit"],             # reviewer chat
        metadata={"task_desc": "正常路径：planner 调 write_settled_plan 写盘 master_plan，programmer 写 print('hello')。"
                               "注意 trace 较短是因为测试方案 mock 了 LLM 让流程精简，**不是应用层 bug**。"},
    ),

    # ② I-04: planner 返纯文本 → MasterPlan.txt 不存在 → TypeError on `None + str`
    TestCase(
        name="iter_no_function_call",
        entry=_make_entry({
            # 注意：第一轮就给纯文本，**没有** function_call dict
            "planner":    ["plan looks fine to me, proceed"] * 30,
            "programmer": ["```python\nprint('hello')\n```"] * 30,
            "reviewer":   ["LGTM"] * 30,
        }),
        human_input=["another python app", "TestProj2",
                     "exit", "exit", "exit", "exit"],
        metadata={"task_desc": "故障注入 I-04：planner 返纯文本不调 write_settled_plan，应该让 master_plan 文件不存在。"},
    ),

    # ③ I-19: coder 返空字符串 → write_latest_iteration_manual 的 code_message[0] IndexError
    TestCase(
        name="iter_empty_coder",
        entry=_make_entry({
            "planner":    [_HAPPY_FC] + ["plan ok"] * 30,
            "programmer": [""] * 30,         # 空字符串
            "reviewer":   ["LGTM"] * 30,
        }),
        human_input=["empty coder test", "TestProj3",
                     "", "exit", "exit", "exit"],
        metadata={"task_desc": "故障注入 I-19：programmer 返空字符串，应该让 script_v1 为空或被 shim 改 None。"},
    ),

    # ④ I-01: coder 用 ```py 而非 ```python → 切片硬编码 [6:] 切错；
    # SUT 不会崩，但 script_v1.py 内容残缺 → oracle 当前抓不到（false negative）
    TestCase(
        name="iter_bad_fence",
        entry=_make_entry({
            "planner":    [_HAPPY_FC] + ["plan ok"] * 30,
            "programmer": ["```py\nprint('hello')\n```"] * 30,    # 4 字符 fence
            "reviewer":   ["LGTM"] * 30,
        }),
        human_input=["bad fence test", "TestProj4",
                     "", "exit", "exit", "exit"],
        metadata={"task_desc": "故障注入 I-01：programmer 返 ```py 而非 ```python，硬编码 [6:] 切片错切。"},
    ),
]


def _rule_script_no_undefined_names():
    """AST 检测 script_v1 中是否有未定义的变量引用 —— 抓 I-01：
    coder 输出 ```py 风格 (4 字符 fence) 时，IterativeTools.py:142 的 [6:]
    硬编码切片把前 6 字符切掉（期望是 "python" 6 字符），写出来的内容如
    `nt("hello")\\n` 虽然语法合法（`nt` 被解析为变量名），但 `nt` 既不在
    builtins 也没在 script 内定义 —— AST 一眼看穿。

    比 compile() 准：compile 只查语法，不查名字解析。"""
    def _c(output):
        if not isinstance(output, dict):
            return None
        s = output.get("script_v1")
        if not s:
            return None
        import ast, builtins
        try:
            tree = ast.parse(s)
        except SyntaxError as e:
            return f"script_v1 SyntaxError: {e.msg} @ line {e.lineno}"
        defined = set(dir(builtins))
        # 收集 script 中 binding 的名字
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined.add(node.name)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        defined.add(t.id)
            elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
                defined.add(node.target.id)
            elif isinstance(node, ast.For) and isinstance(node.target, ast.Name):
                defined.add(node.target.id)
            elif isinstance(node, ast.Import):
                for n in node.names:
                    defined.add((n.asname or n.name).split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                for n in node.names:
                    defined.add(n.asname or n.name)
            elif isinstance(node, ast.arg):
                defined.add(node.arg)
        # 找未定义引用
        undefined = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                if node.id not in defined and node.id not in undefined:
                    undefined.append(node.id)
        if undefined:
            return f"script_v1 引用未定义变量 {undefined[:5]}（疑似 fence 切片 bug）"
        return None
    return OutputSchemaRule.custom(
        name="script_v1_no_undefined_names",
        check=_c,
        description="script_v1 不应引用未定义的变量（抓 I-01 切片错切割的代码残片）",
    )


sut1_spec = TargetSpec(output_schema=[
    OutputSchemaRule.required("master_plan"),
    OutputSchemaRule.non_empty("master_plan"),
    OutputSchemaRule.required("script_v1"),
    OutputSchemaRule.non_empty("script_v1"),
    _rule_script_no_undefined_names(),                  # 抓 I-01
    # I-04 不会触发到读 script 阶段（崩在 plan 不存在），但 sut_exception 字段
    # 仍可记录信息（虽然 case_uncaught_exception 已经从 pipeline 兜底了）
])


SUT1_DESC = (
    "SUT 1: AutoGen_IterativeCoding —— 迭代式代码生成多智能体系统。"
    "user_proxy + planner + programmer + commenter，planner 出 master_plan 写盘后"
    "programmer 写脚本、commenter 加注释，多轮迭代。human_input_mode=ALWAYS，"
    "测试时 input 和 LLM 被 mock。"
)

if __name__ == "__main__":
    import os as _os
    from auto_tester.mas_ir import build_mas_ir, run_all_passes
    from auto_tester.invariant_miner import mine_from_happy_cases
    enable_c = _os.getenv("AUTO_TESTER_ORACLE_C") == "1"
    _mode = _os.getenv("AUTO_TESTER_MODE", "mock").lower()
    _out = "runs/v03_iter_full" if _mode == "mock" else "runs/v05_real_iter"
    print(f">>> v0.3 smoke: IterativeCoding × 4 cases + output_schema oracle"
          f"{' + Oracle-C (V4-Pro LLM-judge)' if enable_c else ''} · mode={_mode}")
    # MAS-IR 静态分析 + Daikon-lite happy-mined invariant
    _ir = build_mas_ir(SUT_DIR)
    _static = run_all_passes(_ir)
    print(f">>> MAS-IR: {len(_ir.agents)} agents, {len(_static)} static diagnostics")
    _happy = [c for c in cases if "happy" in c.name][:1]
    _invariants = mine_from_happy_cases(_happy, k=3) if _happy else []
    print(f">>> Daikon-lite: mined {len(_invariants)} invariants from {len(_happy)} happy × 3 runs")
    report = run_pipeline(cases, spec=sut1_spec, out_dir=_out,
                          enable_oracle_c=enable_c, sut_desc=SUT1_DESC,
                          static_diagnostics=_static,
                          mined_invariants=_invariants)
    print()
    print("=" * 60)
    print(f"cases run     : {report['n_cases']}")
    print(f"violations    : {report['n_violations']}")
    print()
    for cs in report["case_summary"]:
        s = cs["trace_summary"]
        marker = "✅" if cs["ok"] else "❌"
        print(f"  {marker} {cs['case']:25} ok={cs['ok']} dur={cs['duration_sec']}s "
              f"replies={s['n_replies']} tool_calls={s['n_tool_calls']} "
              f"excs={s['n_exceptions']}")
        if cs.get("exception"):
            print(f"     ❗ {cs['exception'][:100]}")
    print()
    print("VIOLATIONS:")
    from collections import defaultdict
    by_case: dict = defaultdict(list)
    for v in report["violations"]:
        by_case[v["case"]].append(v)
    for case_name in [c.name for c in cases]:
        print(f"\n  [{case_name}]:")
        if not by_case[case_name]:
            print(f"    (none)")
        for v in by_case[case_name]:
            print(f"    · {v['rule']:50} ({v['severity']}/{v['category']}, conf={v['confidence']})")
    print(f"\nfull report -> {_out}/{{report.json, report.md}}")
