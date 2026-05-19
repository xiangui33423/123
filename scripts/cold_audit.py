"""独立 LLM cold audit (v0.5 objective check).

不让 LLM 看 bugs_suspected.md / GROUND_TRUTH。直接读 SUT 源码,问"列出 bug"。
跟 bugs_suspected.md 做交叉验证看我清单是否过窄或编造。

用法:
    source scripts/activate_sii.sh
    .venv/bin/python scripts/cold_audit.py sut1   # 或 sut3
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# 让脚本能 import auto_tester (项目根)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


COLD_AUDIT_PROMPT = """你是一位资深 AutoGen 框架专家 + 软件测试审计员。

任务：审计以下 AutoGen 应用源码,**独立**列出你认为存在的 bug / 隐患 / 不健壮的地方。

**重要约束**:
1. **不要**问"原作者是不是有意的",直接列你眼里有疑虑的代码
2. 故障范围限定：应用层逻辑 bug + AutoGen 框架使用 bug。**不**包括 LLM 自身幻觉
3. 严重度只用 H/M/L 三档:
   - H: 必崩 (NameError/ValueError/IndexError 等可触发的 exception)
   - M: 静默错误 / 框架配置 bug / 边界 case
   - L: 仅 cosmetic (未用 import / 注释 TODO)
4. **不**列死代码 (unused import / unreferenced var) 除非它对系统行为有影响
5. **每个 bug 必须**给出: 文件名 + 行号 + 一句话原因 + 触发条件

**只输出 JSON**, schema:
{
  "audit_summary": "一段话,你对整体代码质量的判断",
  "bugs": [
    {
      "id": "B-01",
      "file": "<file>",
      "line": <number>,
      "severity": "H|M|L",
      "category": "app|framework|app-llm-fallback",
      "root_cause": "<一句话>",
      "trigger": "<触发条件,如 '空字符串输入'>",
      "code_excerpt": "<问题行附近 1-3 行的代码>"
    }
  ]
}

bugs 数尽量多 (10+ 条以上), 但每条必须有具体行号 + 触发条件。
"""


def run_cold_audit(sut_key: str) -> dict:
    SUTS = {
        "sut1": {
            "root": "AutoGen_IterativeCoding-main",
            "files": ["IterativeTools.py", "AndyTools.py", "main.py"],
        },
        "sut3": {
            "root": "autogen-financial-analysis-main/simple_autogen",
            "files": ["simple_autogen_system.py", "main.py"],
        },
    }
    if sut_key not in SUTS:
        raise SystemExit(f"unknown SUT {sut_key!r}; choose from {list(SUTS)}")

    reg = SUTS[sut_key]
    root = Path(reg["root"])
    parts = [f"## 待审计 SUT: {sut_key}\n"]
    for fname in reg["files"]:
        fp = root / fname
        if not fp.exists():
            continue
        src = fp.read_text(encoding="utf-8", errors="replace")
        parts.append(f"\n### `{fname}` ({len(src.splitlines())} lines)\n```python\n{src}\n```\n")
    user_prompt = "".join(parts) + (
        "\n## 任务\n按 schema 输出 JSON。审计标准: 列你独立看代码时怀疑的所有 bug, "
        "**不要**参考任何外部清单。"
    )

    from openai import OpenAI
    from auto_tester.config import for_tester
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    print(f"[cold_audit] querying V4-Pro for {sut_key} ({sum(len(p) for p in parts)} chars prompt) ...")
    resp = client.chat.completions.create(
        model=entry["model"],
        messages=[
            {"role": "system", "content": COLD_AUDIT_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,    # cold-audit 要 deterministic
        max_tokens=8000,
        response_format={"type": "json_object"},
        timeout=600,
    )
    content = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        s, e = content.find("{"), content.rfind("}")
        data = json.loads(content[s:e + 1])
    return data


if __name__ == "__main__":
    sut = sys.argv[1] if len(sys.argv) > 1 else "sut1"
    out_dir = Path("runs/v05_objective_audit")
    out_dir.mkdir(parents=True, exist_ok=True)

    audit = run_cold_audit(sut)
    out_path = out_dir / f"cold_audit_{sut}.json"
    out_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[cold_audit] wrote {out_path}")
    print()
    print(f"=== audit_summary ===")
    print(audit.get("audit_summary", "(none)")[:600])
    print()
    print(f"=== {len(audit.get('bugs', []))} bugs ===")
    for b in audit.get("bugs", []):
        print(f"  [{b.get('severity', '?')}] {b.get('file','?')}:{b.get('line', '?'):<3} "
              f"{b.get('root_cause','')[:90]}")
