"""
批量下载 Agent OS 调研涉及的所有 arXiv 论文，按主题分类
用法: python3 download_papers.py
"""

import os
import time
import urllib.request
import urllib.error

BASE = "/home/hahaha/Documents/Agent/论文集"

# (arxiv_id, 中文短名, 英文标题, 子文件夹)
PAPERS = [
    # ═══════════════ 01 Agent OS 与调度 ═══════════════
    ("2403.16971", "AIOS_LLM Agent Operating System",
     "AIOS - LLM Agent Operating System",
     "01_Agent_OS与调度"),
    ("2402.07939", "UFO_UI-Focused Agent for Windows",
     "UFO - A UI-Focused Agent for Windows OS Interaction",
     "01_Agent_OS与调度"),
    ("2504.14603", "UFO2_Desktop AgentOS",
     "UFO2 - The Desktop AgentOS",
     "01_Agent_OS与调度"),
    ("2402.07456", "OS-Copilot",
     "OS-Copilot - Towards Generalist Computer Agents with Self-Improvement",
     "01_Agent_OS与调度"),
    ("2507.03724", "MemOS_Memory OS for AI",
     "MemOS - A Memory OS for AI System",
     "01_Agent_OS与调度"),
    ("2505.22101", "MemOS_short version",
     "MemOS - An Operating System for Memory-Augmented Generation (short)",
     "01_Agent_OS与调度"),
    ("2503.03459", "UMM_MindOS",
     "Unified Mind Model - Reimagining Autonomous Agents in the LLM Era",
     "01_Agent_OS与调度"),

    # ═══════════════ 02 GUI 交互（桌面/移动） ═══════════════
    ("2404.07972", "OSWorld",
     "OSWorld - Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments",
     "02_GUI交互"),
    ("2506.16042", "OSWorld-Human",
     "OSWorld-Human - Benchmarking the Efficiency of Computer-Use Agents",
     "02_GUI交互"),
    ("2508.15144", "Mobile-Agent-v3",
     "Mobile-Agent-v3 - Fundamental Agents for GUI Automation",
     "02_GUI交互"),
    ("2501.12326", "UI-TARS",
     "UI-TARS - Pioneering Automated GUI Interaction with Native Agents",
     "02_GUI交互"),
    ("2507.16853", "MobileUse",
     "MobileUse - A GUI Agent with Hierarchical Reflection",
     "02_GUI交互"),
    ("2501.04575", "InfiGUIAgent",
     "InfiGUIAgent - A Multimodal Generalist GUI Agent",
     "02_GUI交互"),
    ("2412.13501", "GUI_Agents_Survey",
     "GUI Agents - A Survey",
     "02_GUI交互"),
    ("2504.19838", "Phone_Automation_Survey",
     "LLM-Powered GUI Agents in Phone Automation - Survey",
     "02_GUI交互"),
    ("2501.16150", "AI_Agents_for_Computer_Use",
     "AI Agents for Computer Use - A Review",
     "02_GUI交互"),
    ("2411.18279", "LLM-Brained_GUI_Agents_Survey",
     "Large Language Model-Brained GUI Agents - A Survey",
     "02_GUI交互"),

    # ═══════════════ 03 CLI 与 Agent 框架 ═══════════════
    ("2405.15793", "SWE-agent",
     "SWE-agent - Agent-Computer Interfaces Enable Automated Software Engineering",
     "03_CLI与Agent框架"),
    ("2402.01030", "CodeAct",
     "CodeAct - Executable Code Actions Elicit Better LLM Agents",
     "03_CLI与Agent框架"),
    ("2210.03629", "ReAct",
     "ReAct - Synergizing Reasoning and Acting in Language Models",
     "03_CLI与Agent框架"),
    ("2308.00352", "MetaGPT",
     "MetaGPT - Meta Programming for A Multi-Agent Collaborative Framework",
     "03_CLI与Agent框架"),
    ("2308.08155", "AutoGen",
     "AutoGen - Enabling Next-Gen LLM Applications via Multi-Agent Conversation",
     "03_CLI与Agent框架"),

    # ═══════════════ 04 Agent 记忆 ═══════════════
    ("2309.02427", "CoALA_认知架构",
     "Cognitive Architectures for Language Agents (CoALA)",
     "04_记忆机制"),
    ("2502.12110", "A-Mem",
     "A-Mem - Agentic Memory for LLM Agents",
     "04_记忆机制"),
    ("2304.03442", "Generative_Agents",
     "Generative Agents - Interactive Simulacra of Human Behavior",
     "04_记忆机制"),

    # ═══════════════ 05 Agent 安全 ═══════════════
    ("2402.08567", "Agent_Smith_传染性越狱",
     "Agent Smith - A Single Image Can Jailbreak One Million Multimodal LLM Agents",
     "05_安全"),
    ("2504.21034", "SAGA_安全架构",
     "SAGA - A Security Architecture for Faithful Execution of Trustworthy Agents",
     "05_安全"),
    ("2502.08966", "RTBAS_提示注入防火墙",
     "RTBAS - Defending LLM Agents Against Prompt Injection",
     "05_安全"),

    # ═══════════════ 06 综述 Survey ═══════════════
    ("2503.21460", "LLM_Agent_Survey_主综述",
     "Large Language Model Agent - A Survey on Methodology, Applications and Challenges",
     "06_综述Survey"),
    ("2308.11432", "Autonomous_Agents_Survey",
     "A Survey on Large Language Model based Autonomous Agents",
     "06_综述Survey"),
    ("2412.17481", "Multi-Agent_System_Survey",
     "A Survey on LLM-based Multi-Agent System",
     "06_综述Survey"),
    ("2504.16736", "Agent_Protocols_Survey",
     "A Survey of AI Agent Protocols",
     "06_综述Survey"),
    ("2507.21504", "Evaluation_Benchmarking_Survey",
     "Evaluation and Benchmarking of LLM Agents - A Survey",
     "06_综述Survey"),

    # ═══════════════ 07 Benchmark 基准 ═══════════════
    ("2310.06770", "SWE-bench",
     "SWE-bench - Can Language Models Resolve Real-World GitHub Issues",
     "07_Benchmark基准"),
    ("2307.13854", "WebArena",
     "WebArena - A Realistic Web Environment for Building Autonomous Agents",
     "07_Benchmark基准"),
    ("2308.03688", "AgentBench",
     "AgentBench - Evaluating LLMs as Agents",
     "07_Benchmark基准"),
    ("2311.12983", "GAIA",
     "GAIA - A Benchmark for General AI Assistants",
     "07_Benchmark基准"),
    ("2307.16789", "ToolLLM_ToolBench",
     "ToolLLM - Facilitating Large Language Models to Master 16000+ Real-world APIs",
     "07_Benchmark基准"),

    # ═══════════════ 08 推理优化（计算特征） ═══════════════
    ("2205.14135", "Flash_Attention",
     "FlashAttention - Fast and Memory-Efficient Exact Attention with IO-Awareness",
     "08_推理优化"),
    ("2309.06180", "vLLM_PagedAttention",
     "Efficient Memory Management for Large Language Model Serving with PagedAttention",
     "08_推理优化"),
    ("2307.03172", "Lost_in_the_Middle",
     "Lost in the Middle - How Language Models Use Long Contexts",
     "08_推理优化"),

    # ═══════════════ 09 规划方式（Agent 推理范式） ═══════════════
    ("2201.11903", "Chain-of-Thought_CoT",
     "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models",
     "09_规划方式"),
    ("2305.10601", "Tree-of-Thoughts_ToT",
     "Tree of Thoughts - Deliberate Problem Solving with Large Language Models",
     "09_规划方式"),
    ("2303.11366", "Reflexion",
     "Reflexion - Language Agents with Verbal Reinforcement Learning",
     "09_规划方式"),
]


def download_paper(arxiv_id, short_name, full_title, category):
    """下载单篇论文"""
    folder = os.path.join(BASE, category)
    os.makedirs(folder, exist_ok=True)

    safe_name = short_name.replace("/", "_").replace(":", "_")
    filename = f"[{arxiv_id}] {safe_name}.pdf"
    filepath = os.path.join(folder, filename)

    if os.path.exists(filepath) and os.path.getsize(filepath) > 1000:
        return "skip", filepath

    url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (research)"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()

        if len(data) < 5000:
            return "fail", f"文件太小，可能不存在 ({len(data)} bytes)"

        with open(filepath, "wb") as f:
            f.write(data)
        return "ok", filepath
    except urllib.error.HTTPError as e:
        return "fail", f"HTTP {e.code}"
    except Exception as e:
        return "fail", str(e)


def main():
    os.makedirs(BASE, exist_ok=True)
    print(f"📁 论文集目录: {BASE}\n")

    # 按分类分组
    by_cat = {}
    for paper in PAPERS:
        cat = paper[3]
        by_cat.setdefault(cat, []).append(paper)

    total_ok = 0
    total_skip = 0
    total_fail = []

    for cat in sorted(by_cat.keys()):
        print(f"\n📂 {cat}")
        print("─" * 60)
        for arxiv_id, short_name, full_title, _ in by_cat[cat]:
            status, info = download_paper(arxiv_id, short_name, full_title, cat)
            if status == "ok":
                size = os.path.getsize(info) / 1024 / 1024
                print(f"  ✅ [{arxiv_id}] {short_name} ({size:.1f} MB)")
                total_ok += 1
                time.sleep(1.5)  # 避免请求过快
            elif status == "skip":
                print(f"  ⏭  [{arxiv_id}] {short_name} (已存在)")
                total_skip += 1
            else:
                print(f"  ❌ [{arxiv_id}] {short_name} — {info}")
                total_fail.append((arxiv_id, short_name, info))

    print(f"\n{'═' * 60}")
    print(f"✅ 成功: {total_ok}")
    print(f"⏭  跳过: {total_skip}")
    print(f"❌ 失败: {len(total_fail)}")

    if total_fail:
        print("\n失败列表:")
        for aid, name, reason in total_fail:
            print(f"  - [{aid}] {name}: {reason}")

    # 生成 README
    readme_path = os.path.join(BASE, "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("# Agent OS 调研论文集\n\n")
        f.write(f"共 {total_ok + total_skip} 篇论文，按主题分类。\n\n")
        f.write("## 阅读优先级\n\n")
        f.write("**第一遍（建立全局观，2-3天）**:\n")
        f.write("1. 06_综述Survey/[2503.21460] LLM_Agent_Survey_主综述 — 只看图和表\n")
        f.write("2. 01_Agent_OS与调度/[2403.16971] AIOS — Agent OS 核心\n")
        f.write("3. 02_GUI交互/[2404.07972] OSWorld — GUI Agent 性能数据\n\n")
        f.write("**第二遍（深入特定方向）**: 按汇报需要选读\n\n")
        f.write("## 分类目录\n\n")
        for cat in sorted(by_cat.keys()):
            f.write(f"### {cat}\n\n")
            for arxiv_id, short_name, full_title, _ in by_cat[cat]:
                f.write(f"- **[{arxiv_id}]** {short_name}\n")
                f.write(f"  - {full_title}\n")
                f.write(f"  - https://arxiv.org/abs/{arxiv_id}\n\n")
        f.write("\n---\n\n")
        f.write("## 阅读方法（来自 temp.md）\n\n")
        f.write("> 问题是什么 → 作者的 insight → 怎么做的 → 达到什么效果\n\n")
        f.write("**不要逐字读，按这个顺序：**\n")
        f.write("1. Abstract + Intro 末段（贡献列表）— 5分钟\n")
        f.write("2. 所有 Figure 和 Table — 10分钟\n")
        f.write("3. Section 标题 — 2分钟\n")
        f.write("4. 挑相关 Section 精读 — 30-60分钟\n")

    print(f"\n📄 已生成 {readme_path}")


if __name__ == "__main__":
    main()
