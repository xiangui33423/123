"""FLARE Specification Agent —— 复现 FLARE (arXiv:2604.05289) §3.2 Software Analysis。

输入：SUT 源码 + 简短描述
输出：SpecJSON，含 4 部分（agent_relationships / termination_patterns /
      agent_tasks / tool_calls）+ 一个 framework 元信息子段

LLM 走 FLARE 论文规定的三步 Chain-of-Thought：
  1. Framework-level abstraction  ← "这是 AutoGen, free-form selector 模式..."
  2. SUT-specific extraction      ← 抽 agent prompts / tool schemas / 通信模式
  3. Cross-domain synthesis       ← 综合输出 SpecJSON

下游 case_generator (v0.4 step 2b) 吃 SpecJSON 产 TestCase。

实现细节：
- 单次 API call 走完三步（CoT 写在 system prompt 里），简化交互；FLARE 原版
  也允许单次 call。如果后续发现 spec 质量不够再拆三次 call
- 走 V4-Pro (config.for_tester())；V4-Pro 1m context 单 SUT < 30KB 完全装得下
- JSON 解析容错：response_format=json_object 兜不住时再 fallback 找最外层 {...}
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import for_tester


SYSTEM_PROMPT = """你是软件测试规范分析专家，正在审视一个基于 AutoGen 框架的多智能体系统（MAS）源码，准备产出**测试规范**用于后续自动化测试用例生成。

请按 FLARE 论文 §3.2 的**三步 Chain-of-Thought** 完成分析：

## Step 1 · Framework-level abstraction
识别这个 MAS 用了哪些 AutoGen 模式与机制：
- speaker selector 模式：round_robin / free-form / manual / 单链 initiate_chat
- 关键 API：ConversableAgent / GroupChat / GroupChatManager / register_function /
  human_input_mode (NEVER/TERMINATE/ALWAYS) / function_map
- 通信语义：谁能 initiate_chat；谁是 LLM-backed agent；谁是 user proxy / tool executor

## Step 2 · SUT-specific extraction
从源码抽：
- 每个 agent 的 name / 是否有 system_message / role 责任
- 每个 tool 的 name / 参数 / 注册在谁的 function_map / 谁的 llm_config 声明
- 通信模式：谁触发谁、是 initiate_chat 还是 register_reply
- 应当为真的 invariant（如 "planner 必须调 write_settled_plan，否则 master_plan 不存在"）

## Step 3 · Cross-domain synthesis
合 4 部分 SpecJSON 输出。

**只输出一个 JSON 对象**，schema 如下：

{
  "framework": {
    "name": "AutoGen",
    "selector_mode": "<free-form | round_robin | manual | single_chain>",
    "key_apis": ["ConversableAgent", "..."],
    "notes": "<可选：human_input_mode 设置、其他框架使用要点>"
  },
  "agent_relationships": [
    {
      "from": "<agent_name>",
      "to":   "<agent_name>",
      "dep_type": "<initiate_chat | function_call | reply | register_reply>",
      "note": "<one-line, why this edge exists>"
    }
  ],
  "termination_patterns": [
    {
      "trigger":  "<触发条件，如 'human_input == \\\"exit\\\"' 或 'max_round 到上限'>",
      "expected": "<期望行为，如 'chat 立即终止'>"
    }
  ],
  "agent_tasks": [
    {
      "agent": "<name>",
      "input":  "<input 来源 / 类型>",
      "output": "<期望 output 类型，如 'function_call write_settled_plan' 或 '纯文本 reply'>",
      "responsibility": "<one-line 业务职责>",
      "invariants": ["<可选：应当为真的硬约束>"]
    }
  ],
  "tool_calls": [
    {
      "name": "<func name>",
      "params": ["<param name>", "..."],
      "declared_by": "<agent whose llm_config.functions 声明此 tool>",
      "executed_by": "<agent whose function_map 注册此 tool>"
    }
  ],
  "initialization_inputs": [
    {
      "prompt_hint":       "<input() 调用提示词里的关键 token，如 'project name' / 'what python creation'>",
      "purpose":           "<这个 input 给什么字段用，如 'manager_request' / 'project_name'>",
      "example_value":     "<能让 SUT 正常运行的示例值（不要 'exit' 不要空串）>",
      "called_before_chat": true
    }
  ]
}

**关键提醒 · initialization_inputs**:
SUT 在 initiate_chat 之前可能用 `input()` 询问几个初始化值（如 project name /
user 任务描述）。这些 input **必须按出现顺序列出**——下游 case_generator 会
把这些放到 human_input 列表**最前面**。如果 SUT 没有此类 input（如
human_input_mode=NEVER 的 SUT），返回 `[]`。
扫源码 `grep -n 'input('` 即可定位；务必把所有跨函数的初始 input 都列出。

**重要约束**：
- 所有字段必须能从给定源码里找到证据，**不要捏造**
- 如某项信息缺失（如 SUT 不用 GroupChat），返回空列表 `[]` 而非编造
- agent_relationships 的 from/to 必须是真实出现的 agent 实例名
"""


def build_user_prompt(sut_desc: str, source_files: dict[str, str]) -> str:
    """组装 user prompt：SUT 描述 + 源文件内容。

    source_files 按 path → content 提供，path 用于让 LLM 知道文件位置（便于引证）。
    """
    parts = [f"## SUT 描述\n{sut_desc}\n\n## 源代码\n"]
    for path, content in source_files.items():
        parts.append(f"\n### `{path}`\n```\n{content}\n```\n")
    return "".join(parts)


def load_sut_files(sut_root: str | Path,
                   include_patterns: tuple[str, ...] = ("*.py", "*.md", "*.txt"),
                   exclude_dirs: tuple[str, ...] = ("__pycache__", ".git", "node_modules",
                                                     "tests", "test", ".venv", "venv"),
                   max_total_chars: int = 200_000) -> dict[str, str]:
    """从 SUT 目录读源文件，返回 {relpath: content}。

    SUT 通常 < 30KB，V4-Pro 1m 上下文窗口装得下；max_total_chars 防极端 SUT 过大。
    """
    sut_root = Path(sut_root)
    out: dict[str, str] = {}
    total = 0
    seen: set[Path] = set()
    for pat in include_patterns:
        for p in sorted(sut_root.rglob(pat)):
            if p in seen or any(d in p.parts for d in exclude_dirs):
                continue
            if any(part.startswith(".") and len(part) > 1 for part in p.parts):
                continue
            if p.suffix in (".pyc",) or p.name.endswith("Zone.Identifier"):
                continue
            seen.add(p)
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if total + len(content) > max_total_chars:
                content = content[:max(0, max_total_chars - total)] + "\n... [truncated]"
            out[str(p.relative_to(sut_root))] = content
            total += len(content)
            if total >= max_total_chars:
                return out
    return out


def analyze_spec(sut_desc: str,
                 source_files: dict[str, str],
                 *,
                 model: str | None = None,
                 timeout: int = 180,
                 max_tokens: int = 6000) -> dict[str, Any]:
    """运行 Spec Agent，返回 SpecJSON dict。

    失败时（API 异常 / JSON 解析失败）raise RuntimeError 让调用方决定怎么兜底。
    Spec 是后续 generator 的根，失败兜默认值是更糟的选择。
    """
    from openai import OpenAI
    cfg = for_tester()
    entry = cfg["config_list"][0]
    client = OpenAI(api_key=entry["api_key"], base_url=entry.get("base_url"))

    resp = client.chat.completions.create(
        model=model or entry["model"],
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(sut_desc, source_files)},
        ],
        temperature=0.1,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        timeout=timeout,
    )
    content = resp.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # fallback：找最外层 {...}
        s, e = content.find("{"), content.rfind("}")
        if s >= 0 and e > s:
            try:
                return json.loads(content[s:e + 1])
            except json.JSONDecodeError as e2:
                raise RuntimeError(
                    f"spec_agent: JSON parse failed: {e2}\nraw_excerpt: {content[:500]}"
                )
        raise RuntimeError(
            f"spec_agent: response is not JSON\nraw_excerpt: {content[:500]}"
        )
