# 推荐安装的 Skills

> 针对当前 Agent OS 调研 + 论文学习 + 周五PPT汇报的场景

---

## 当前最需要的 Skills (按优先级)

### 1. Summarize — 信息压缩（论文快速消化）
- **用途**: 快速压缩 arXiv 论文 PDF、长网页内容，抓出关键点
- **你的场景**: 论文太多、方向杂，用它先快速扫描每篇论文的核心贡献和数据
- **来源**: anthropics/skills 官方

### 2. Skywork Office Skills — PPT/文档生成
- **用途**: Search→Document→Excel→Design→PPT 完整链路
- **你的场景**: 周五要出 PPT 汇报
- **来源**: Skywork AI

### 3. research-skills (luwill) — 研究提案 + 论文转幻灯片
- **GitHub**: https://github.com/luwill/research-skills
- **重点技能**:
  - `paper-slide-deck`: 论文直接转幻灯片（17种视觉风格，自动提取图表）
  - `research-proposal`: 研究计划生成
- **你的场景**: 论文内容整理成汇报幻灯片

### 4. research-superpower (kthorn) — 文献搜索
- **GitHub**: https://github.com/kthorn/research-superpower
- **用途**: PubMed + Semantic Scholar 集成搜索，智能筛选，引文遍历
- **你的场景**: 需要快速找到 Agent OS 方向的相关论文

---

## 暂时不需要的 Skills

| Skill | 原因 |
|-------|------|
| academic-paper-skills | 你还在调研阶段，写论文还早 |
| claude-scientific-skills | 140+ skills 太庞大，当前不需要 |
| latex-document-skill | 除非用 LaTeX 做 PPT |
| Canvas Design | 偏设计，和学术调研无关 |
| Frontend Design | 偏前端，无关 |
| Humanizer | 偏文案润色，当前不需要 |
| Paper-to-Beamer | 如果不用 LaTeX Beamer 则不需要 |

---

## 安装命令

```bash
# 1. Summarize (如果官方 skills 未自带)
# 通常 Claude Code 内置 /summarize

# 2. research-skills
mkdir -p ~/.claude/skills
cd ~/.claude/skills
git clone https://github.com/luwill/research-skills.git temp-research
cp -r temp-research/research-proposal .
cp -r temp-research/paper-slide-deck .
rm -rf temp-research

# 3. research-superpower (文献搜索)
git clone https://github.com/kthorn/research-superpower.git
```
