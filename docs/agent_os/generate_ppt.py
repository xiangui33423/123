"""
Agent OS 调研汇报 PPT 生成器
用法: python3 generate_ppt.py
输出: Agent_OS_汇报.pptx
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from copy import deepcopy

# ==================== 配色与字体 ====================
COLOR_PRIMARY = RGBColor(0x1E, 0x3A, 0x8A)      # 深蓝
COLOR_ACCENT = RGBColor(0xF9, 0x73, 0x16)       # 橙色（高亮数据）
COLOR_BG = RGBColor(0xF8, 0xFA, 0xFC)           # 浅灰背景
COLOR_TEXT = RGBColor(0x1F, 0x29, 0x37)         # 主文字
COLOR_SUBTLE = RGBColor(0x6B, 0x72, 0x80)       # 次要文字
COLOR_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_TABLE_HEADER = RGBColor(0x1E, 0x3A, 0x8A)
COLOR_TABLE_ROW1 = RGBColor(0xF1, 0xF5, 0xF9)
COLOR_TABLE_ROW2 = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_GREEN = RGBColor(0x10, 0xB9, 0x81)
COLOR_RED = RGBColor(0xEF, 0x44, 0x44)

FONT_CN = "Microsoft YaHei"  # 中文字体（兼容性最好）
FONT_EN = "Calibri"

# 16:9, 标准尺寸
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H

# ==================== 工具函数 ====================
def add_blank_slide():
    layout = prs.slide_layouts[6]  # 完全空白
    slide = prs.slides.add_slide(layout)
    # 背景色
    bg = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H
    )
    bg.fill.solid()
    bg.fill.fore_color.rgb = COLOR_BG
    bg.line.fill.background()
    bg.shadow.inherit = False
    return slide

def add_title_bar(slide, title, subtitle=None):
    """页面顶部标题栏"""
    # 顶部色块
    top_bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.15)
    )
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = COLOR_PRIMARY
    top_bar.line.fill.background()

    # 标题
    title_box = slide.shapes.add_textbox(
        Inches(0.5), Inches(0.3), Inches(12.3), Inches(0.7)
    )
    tf = title_box.text_frame
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    run.font.name = FONT_CN
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.color.rgb = COLOR_PRIMARY

    if subtitle:
        sub_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(1.05), Inches(12.3), Inches(0.4)
        )
        tf = sub_box.text_frame
        tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = subtitle
        run.font.name = FONT_CN
        run.font.size = Pt(15)
        run.font.color.rgb = COLOR_SUBTLE

def add_textbox(slide, left, top, width, height, text, font_size=14,
                bold=False, color=None, align=None, font_name=FONT_CN, vanchor=None):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    if vanchor:
        tf.vertical_anchor = vanchor
    p = tf.paragraphs[0]
    if align:
        p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color if color else COLOR_TEXT
    return box

def add_bullet_list(slide, left, top, width, height, items, font_size=14,
                    color=None, indent_size=14):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_top = Inches(0.05)
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = "• " + item
        run.font.name = FONT_CN
        run.font.size = Pt(font_size)
        run.font.color.rgb = color if color else COLOR_TEXT
    return box

def add_table(slide, left, top, width, height, data, header_color=COLOR_TABLE_HEADER,
              first_col_bold=False, font_size=12):
    """data: 二维列表，第一行为表头"""
    rows, cols = len(data), len(data[0])
    table_shape = slide.shapes.add_table(rows, cols, left, top, width, height)
    table = table_shape.table

    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            cell.text = ""
            tf = cell.text_frame
            tf.margin_left = Inches(0.08)
            tf.margin_right = Inches(0.08)
            tf.margin_top = Inches(0.04)
            tf.margin_bottom = Inches(0.04)
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = str(data[r][c])
            run.font.name = FONT_CN
            run.font.size = Pt(font_size)

            if r == 0:
                # 表头
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_color
                run.font.color.rgb = COLOR_WHITE
                run.font.bold = True
            else:
                # 斑马纹
                cell.fill.solid()
                cell.fill.fore_color.rgb = COLOR_TABLE_ROW1 if r % 2 == 1 else COLOR_TABLE_ROW2
                run.font.color.rgb = COLOR_TEXT
                if first_col_bold and c == 0:
                    run.font.bold = True
    return table

def add_callout_box(slide, left, top, width, height, text, color=COLOR_ACCENT,
                    font_size=18, bold=True):
    """带颜色边框的强调框"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_WHITE
    shape.line.color.rgb = color
    shape.line.width = Pt(2)
    shape.shadow.inherit = False

    tf = shape.text_frame
    tf.margin_left = Inches(0.15)
    tf.margin_right = Inches(0.15)
    tf.margin_top = Inches(0.1)
    tf.margin_bottom = Inches(0.1)
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = FONT_CN
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return shape

def add_source(slide, source_text, top=None):
    """页脚数据来源"""
    if top is None:
        top = Inches(7.05)
    add_textbox(
        slide, Inches(0.5), top, Inches(12.3), Inches(0.3),
        f"📚 来源: {source_text}", font_size=10,
        color=COLOR_SUBTLE
    )

def add_section_label(slide, text):
    """左上角小标签"""
    label = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(0.18), Inches(1.5), Inches(0.3)
    )
    label.fill.solid()
    label.fill.fore_color.rgb = COLOR_ACCENT
    label.line.fill.background()
    label.shadow.inherit = False
    tf = label.text_frame
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = FONT_CN
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

# ==================== 第1页：封面 ====================
def page_1_cover():
    slide = add_blank_slide()
    # 大色块
    bg = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(4.5)
    )
    bg.fill.solid()
    bg.fill.fore_color.rgb = COLOR_PRIMARY
    bg.line.fill.background()
    bg.shadow.inherit = False

    # 主标题
    add_textbox(slide, Inches(0.8), Inches(2.0), Inches(12), Inches(1.2),
                "Agent OS 调研汇报", font_size=54, bold=True,
                color=COLOR_WHITE)

    # 副标题
    add_textbox(slide, Inches(0.8), Inches(3.0), Inches(12), Inches(0.6),
                "概念 · 架构 · 调度 · 交互 · 性能特征",
                font_size=22, color=COLOR_WHITE)

    # 装饰横线
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.8),
        Inches(2), Inches(0.05)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_ACCENT
    line.line.fill.background()
    line.shadow.inherit = False

    # 底部信息
    add_textbox(slide, Inches(0.8), Inches(5.5), Inches(12), Inches(0.5),
                "汇报人：[请填写姓名]", font_size=18, color=COLOR_TEXT)
    add_textbox(slide, Inches(0.8), Inches(6.0), Inches(12), Inches(0.5),
                "日期：2026 年 5 月", font_size=18, color=COLOR_TEXT)
    add_textbox(slide, Inches(0.8), Inches(6.5), Inches(12), Inches(0.5),
                "覆盖：600+ 论文 · 真实数据 · 全景调研",
                font_size=14, color=COLOR_SUBTLE)

# ==================== 第2页：目录 ====================
def page_2_toc():
    slide = add_blank_slide()
    add_title_bar(slide, "汇报内容", "8 个板块，20 页")

    items = [
        ("一", "Agent 基础概念", "P3-4"),
        ("二", "Agent 分类体系", "P5-6"),
        ("三", "与系统交互（CLI/桌面/移动）", "P7-9"),
        ("四", "Agent 调度机制", "P10-12"),
        ("五", "工作流与工业扩展", "P13-14"),
        ("六", "性能特征 ★（延迟/计算/内存/成本）", "P15-18"),
        ("七", "隔离与安全", "P19"),
        ("八", "总结与展望", "P20"),
    ]

    top = Inches(1.7)
    for idx, (num, title, page) in enumerate(items):
        y = top + Inches(0.6) * idx

        # 编号圆圈
        circle = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(1.5), y, Inches(0.5), Inches(0.5)
        )
        circle.fill.solid()
        circle.fill.fore_color.rgb = COLOR_PRIMARY
        circle.line.fill.background()
        circle.shadow.inherit = False
        tf = circle.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = num
        run.font.name = FONT_CN
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

        # 标题
        is_highlight = "性能特征" in title
        add_textbox(slide, Inches(2.3), y + Inches(0.05), Inches(8.5),
                    Inches(0.4), title,
                    font_size=18,
                    bold=is_highlight,
                    color=COLOR_ACCENT if is_highlight else COLOR_TEXT)

        # 页码
        add_textbox(slide, Inches(11), y + Inches(0.05), Inches(1.5),
                    Inches(0.4), page, font_size=14,
                    color=COLOR_SUBTLE, align=PP_ALIGN.RIGHT)

# ==================== 第3页：什么是 Agent ====================
def page_3_what_is_agent():
    slide = add_blank_slide()
    add_section_label(slide, "01 / 基础概念")
    add_title_bar(slide, "Agent 不是聊天机器人，是能『做事』的智能体")

    # 核心公式
    add_callout_box(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.7),
                    "LLM Agent = LLM + 感知 + 记忆 + 规划 + 行动",
                    color=COLOR_PRIMARY, font_size=22)

    # 对比表
    data = [
        ["维度", "传统软件", "LLM Agent"],
        ["逻辑", "硬编码规则", "LLM 概率推理"],
        ["输入", "结构化数据", "自然语言 + 多模态"],
        ["错误处理", "预定义分支", "自我反思 + 重试"],
        ["扩展性", "需改代码", "换 prompt / 工具即可"],
        ["输出特性", "确定性输出", "概率性输出"],
    ]
    add_table(slide, Inches(0.8), Inches(2.5), Inches(7.5), Inches(3.5),
              data, first_col_bold=True, font_size=13)

    # 右侧：5 大能力
    add_textbox(slide, Inches(8.6), Inches(2.5), Inches(4), Inches(0.4),
                "Agent 的 5 大能力", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    capabilities = [
        "感知：读文件 / 看截屏 / 解析网页",
        "规划：分解 → 排序 → 执行",
        "记忆：上下文 / 经验 / 知识",
        "行动：执行代码 / 点击 / 调 API",
        "反思：反馈 → 重试 → 改进",
    ]
    add_bullet_list(slide, Inches(8.6), Inches(2.95), Inches(4.2),
                    Inches(3.2), capabilities, font_size=12)

    add_source(slide, "Wang et al., A Survey on LLM-based Autonomous Agents (arXiv:2308.11432)")

# ==================== 第4页：ReAct 核心循环 ====================
def page_4_react_loop():
    slide = add_blank_slide()
    add_section_label(slide, "01 / 基础概念")
    add_title_bar(slide, "Agent 核心循环：想一步、做一步、看结果",
                  "ReAct 范式 = Reasoning + Acting")

    # 左侧：流程图（用方块连接）
    steps = [
        ("感知环境", "截屏 / 文件 / API 返回"),
        ("LLM 推理", "Thought：思考下一步"),
        ("执行动作", "Action：bash / 点击 / 代码"),
        ("观察结果", "Observation：看执行后果"),
    ]

    box_w = Inches(3.5)
    box_h = Inches(0.9)
    box_left = Inches(0.8)
    start_top = Inches(1.7)
    gap = Inches(0.3)

    for i, (title, desc) in enumerate(steps):
        y = start_top + (box_h + gap) * i
        # 方框
        box = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, box_left, y, box_w, box_h
        )
        box.fill.solid()
        box.fill.fore_color.rgb = COLOR_PRIMARY if i % 2 == 0 else COLOR_ACCENT
        box.line.fill.background()
        box.shadow.inherit = False
        tf = box.text_frame
        tf.margin_left = Inches(0.15)
        tf.margin_top = Inches(0.1)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE

        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = title
        run.font.name = FONT_CN
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

        p2 = tf.add_paragraph()
        run2 = p2.add_run()
        run2.text = desc
        run2.font.name = FONT_CN
        run2.font.size = Pt(11)
        run2.font.color.rgb = COLOR_WHITE

        # 箭头
        if i < len(steps) - 1:
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.DOWN_ARROW,
                box_left + box_w / 2 - Inches(0.15),
                y + box_h + Inches(0.02),
                Inches(0.3), Inches(0.25)
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = COLOR_PRIMARY
            arrow.line.fill.background()
            arrow.shadow.inherit = False

    # 循环箭头说明
    add_textbox(slide, Inches(0.8), Inches(6.5), Inches(3.5), Inches(0.4),
                "↻ 循环直到任务完成", font_size=14, bold=True,
                color=COLOR_ACCENT, align=PP_ALIGN.CENTER)

    # 右侧：具体例子
    add_textbox(slide, Inches(5.0), Inches(1.5), Inches(7.5), Inches(0.4),
                "实例：查天气并发邮件", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    example_data = [
        ["步骤", "内容"],
        ["Thought 1", "我需要先查天气"],
        ["Action 1", "调用天气 API → 北京明天"],
        ["Observation", "明天晴, 25°C"],
        ["Thought 2", "现在写邮件"],
        ["Action 2", "撰写邮件内容"],
        ["Thought 3", "现在发送"],
        ["Action 3", "send_email(to=boss)"],
        ["Observation", "✓ 发送成功"],
    ]
    add_table(slide, Inches(5.0), Inches(2.0), Inches(7.5), Inches(4.2),
              example_data, font_size=11)

    add_source(slide, "Yao et al., ReAct (ICLR 2023, arXiv:2210.03629)")

# ==================== 第5页：分类（按交互目标）====================
def page_5_classification_target():
    slide = add_blank_slide()
    add_section_label(slide, "02 / 分类体系")
    add_title_bar(slide, "Agent 用什么方式『操控』系统？",
                  "按交互目标分类")

    data = [
        ["类型", "代表系统", "交互方式", "典型任务"],
        ["CLI Agent", "SWE-agent / Claude Code / OpenHands", "执行 bash / python", "写代码、修 bug"],
        ["Web Agent", "WebGPT / Mind2Web / WebArena", "浏览器自动化", "填表、搜索、购物"],
        ["桌面 GUI Agent", "UFO2 / Claude Computer Use", "截屏 + 鼠标键盘", "操作 Word / Excel"],
        ["移动 GUI Agent", "Mobile-Agent / AutoGLM / MobileUse", "截屏 + 触控模拟", "手机 App 操作"],
        ["具身 Agent", "RoCo / SMART-LLM", "传感器 + 执行器", "机器人操作"],
        ["科研 Agent", "Coscientist / AlphaEvolve", "代码 + 工具 + 实验", "科研发现"],
    ]
    add_table(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(4.5),
              data, first_col_bold=True, font_size=12)

    # 提示框
    add_callout_box(slide, Inches(0.8), Inches(6.2), Inches(11.7), Inches(0.55),
                    "💡 大多数 Agent 是混合型 — 如 Claude Code 主要 CLI，但也能调浏览器",
                    color=COLOR_ACCENT, font_size=14)

    add_source(slide, "GUI Agents: A Survey (arXiv:2412.13501); LLM Agent Survey (arXiv:2503.21460)")

# ==================== 第6页：分类（按架构）====================
def page_6_classification_arch():
    slide = add_blank_slide()
    add_section_label(slide, "02 / 分类体系")
    add_title_bar(slide, "一个 Agent 还是一群 Agent？",
                  "按系统架构分类")

    archs = [
        ("单 Agent", "一个 LLM\n完成所有步骤",
         "SWE-agent\nClaude Code", COLOR_PRIMARY),
        ("多 Agent 协作", "多 LLM\n角色分工",
         "MetaGPT\nAutoGen", COLOR_ACCENT),
        ("层级 Agent", "Host → App\n分层委派",
         "UFO2", COLOR_GREEN),
        ("竞争 Agent", "辩论 / 投票\n达成共识",
         "ReConcile\nECON", COLOR_RED),
    ]

    box_w = Inches(2.7)
    box_h = Inches(3.2)
    gap = Inches(0.25)
    total_w = box_w * 4 + gap * 3
    start_left = (SLIDE_W - total_w) / 2

    for i, (title, desc, examples, color) in enumerate(archs):
        x = start_left + (box_w + gap) * i

        # 卡片
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.7), box_w, box_h
        )
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_WHITE
        card.line.color.rgb = color
        card.line.width = Pt(2)
        card.shadow.inherit = False

        # 顶部色块
        top_bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x, Inches(1.7), box_w, Inches(0.7)
        )
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = color
        top_bar.line.fill.background()
        top_bar.shadow.inherit = False
        tf = top_bar.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = title
        run.font.name = FONT_CN
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

        # 描述
        add_textbox(slide, x, Inches(2.6), box_w, Inches(1.0),
                    desc, font_size=13, color=COLOR_TEXT,
                    align=PP_ALIGN.CENTER)

        # 代表
        add_textbox(slide, x, Inches(3.7), box_w, Inches(0.4),
                    "代表系统", font_size=10, bold=True,
                    color=COLOR_SUBTLE, align=PP_ALIGN.CENTER)
        add_textbox(slide, x, Inches(4.1), box_w, Inches(0.7),
                    examples, font_size=12, bold=True,
                    color=color, align=PP_ALIGN.CENTER)

    # 警示数据
    add_callout_box(slide, Inches(1.0), Inches(5.5), Inches(11.3), Inches(1.1),
                    "⚠️ 多 Agent 系统失败率高达 41%~86.7%（MAST 研究）\n主因：任务规范不清晰 + Agent 间对齐不足",
                    color=COLOR_RED, font_size=15)

    add_source(slide, "MetaGPT (arXiv:2308.00352, ICLR 2024); MAST (arXiv:2503.13657, NeurIPS 2025)")

# ==================== 第7页：CLI 交互 ====================
def page_7_cli():
    slide = add_blank_slide()
    add_section_label(slide, "03 / 系统交互")
    add_title_bar(slide, "通过命令行操纵电脑——最强大、最危险")

    # 顶部机制说明
    add_callout_box(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.6),
                    "Agent 生成 bash/python 命令 → 沙箱执行 → 读取 stdout → 决定下一步",
                    color=COLOR_PRIMARY, font_size=15)

    # 左侧：3 个代表
    systems = [
        ("SWE-agent", "Princeton, 2024",
         "核心: ACI (Agent-Computer Interface)\n定制 open/edit/search_dir 命令\n→ 比 bash 更适合 Agent",
         "arXiv:2405.15793"),
        ("CodeAct", "UIUC, ICML 2024",
         "用 Python 代码替代文本动作\n一段代码 = 多个动作\n支持变量/循环/异常",
         "arXiv:2402.01030"),
        ("OpenHands", "开源 50k+ stars",
         "基于 CodeAct + Docker 沙箱\n商业级开源 Agent 平台\nClaude / GPT 通用",
         "GitHub"),
    ]

    card_w = Inches(3.8)
    card_h = Inches(3.5)
    start_left = Inches(0.8)
    for i, (name, source, desc, ref) in enumerate(systems):
        x = start_left + (card_w + Inches(0.15)) * i

        # 卡片
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(2.4), card_w, card_h
        )
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_WHITE
        card.line.color.rgb = COLOR_PRIMARY
        card.line.width = Pt(1.5)
        card.shadow.inherit = False

        # 名称
        add_textbox(slide, x + Inches(0.2), Inches(2.55), card_w - Inches(0.4),
                    Inches(0.5), name, font_size=20, bold=True,
                    color=COLOR_PRIMARY)

        # 来源
        add_textbox(slide, x + Inches(0.2), Inches(3.0), card_w - Inches(0.4),
                    Inches(0.3), source, font_size=11, color=COLOR_SUBTLE)

        # 描述
        add_textbox(slide, x + Inches(0.2), Inches(3.4), card_w - Inches(0.4),
                    Inches(2.0), desc, font_size=12, color=COLOR_TEXT)

        # 引用
        add_textbox(slide, x + Inches(0.2), Inches(5.45), card_w - Inches(0.4),
                    Inches(0.3), "📄 " + ref, font_size=10,
                    color=COLOR_ACCENT, bold=True)

    # 底部：CodeAct 代码示例
    code_box = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(6.15),
        Inches(11.7), Inches(0.85)
    )
    code_box.fill.solid()
    code_box.fill.fore_color.rgb = RGBColor(0x1F, 0x29, 0x37)
    code_box.line.fill.background()
    code_box.shadow.inherit = False
    tf = code_box.text_frame
    tf.margin_left = Inches(0.15)
    tf.margin_top = Inches(0.08)
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = "# CodeAct 示例：一段代码完成完整任务"
    run.font.name = "Consolas"
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

    p2 = tf.add_paragraph()
    run = p2.add_run()
    run.text = "weather = requests.get(weather_api).json(); send_email(to='boss', body=f'{weather[\"temp\"]}°C')"
    run.font.name = "Consolas"
    run.font.size = Pt(11)
    run.font.color.rgb = COLOR_GREEN

# ==================== 第8页：桌面 GUI ====================
def page_8_desktop_gui():
    slide = add_blank_slide()
    add_section_label(slide, "03 / 系统交互")
    add_title_bar(slide, "让 Agent 像人一样用鼠标键盘",
                  "重点案例：UFO2 — Microsoft Desktop AgentOS")

    # 左侧：技术链路流程
    add_textbox(slide, Inches(0.6), Inches(1.6), Inches(5.5), Inches(0.4),
                "GUI Agent 技术链路", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    flow_steps = [
        "自然语言指令",
        "LLM 规划任务",
        "截屏",
        "多模态理解界面",
        "GUI Grounding (定位坐标)",
        "生成动作 click(x,y) / type",
        "执行 → 新截屏 → 循环",
    ]

    fbox_w = Inches(5.5)
    fbox_h = Inches(0.45)
    fstart = Inches(2.1)
    fgap = Inches(0.15)
    for i, step in enumerate(flow_steps):
        y = fstart + (fbox_h + fgap) * i
        is_key = "Grounding" in step or "动作" in step
        box = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), y, fbox_w, fbox_h
        )
        box.fill.solid()
        box.fill.fore_color.rgb = COLOR_ACCENT if is_key else COLOR_PRIMARY
        box.line.fill.background()
        box.shadow.inherit = False
        tf = box.text_frame
        tf.margin_left = Inches(0.2)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = f"{i+1}. {step}"
        run.font.name = FONT_CN
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

    # 右侧：UFO2 架构
    add_textbox(slide, Inches(6.5), Inches(1.6), Inches(6.0), Inches(0.4),
                "UFO2 架构 (arXiv:2504.14603)", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    # HostAgent
    host = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.8), Inches(2.1),
        Inches(3.5), Inches(0.7)
    )
    host.fill.solid()
    host.fill.fore_color.rgb = COLOR_PRIMARY
    host.line.fill.background()
    host.shadow.inherit = False
    tf = host.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "HostAgent (总协调)"
    run.font.name = FONT_CN
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    # 三个 AppAgent
    apps = ["AppAgent\n(Word)", "AppAgent\n(Excel)", "AppAgent\n(Edge)"]
    for i, app_name in enumerate(apps):
        x = Inches(6.7) + Inches(2.0) * i
        app = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(3.2),
            Inches(1.7), Inches(0.9)
        )
        app.fill.solid()
        app.fill.fore_color.rgb = COLOR_ACCENT
        app.line.fill.background()
        app.shadow.inherit = False
        tf = app.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = app_name
        run.font.name = FONT_CN
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

        # 连接线（用窄矩形代替）
        line = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, x + Inches(0.84), Inches(2.8),
            Inches(0.02), Inches(0.4)
        )
        line.fill.solid()
        line.fill.fore_color.rgb = COLOR_SUBTLE
        line.line.fill.background()
        line.shadow.inherit = False

    # 4 个创新点
    add_textbox(slide, Inches(6.5), Inches(4.4), Inches(6.0), Inches(0.4),
                "UFO2 四大创新", font_size=14, bold=True,
                color=COLOR_PRIMARY)
    innovations = [
        "混合控制检测：UIA API + 视觉解析",
        "统一动作层：GUI 点击 + 原生 API",
        "推测性多动作：减少 LLM 调用次数",
        "画中画隔离：Agent 与用户并行操作",
    ]
    add_bullet_list(slide, Inches(6.5), Inches(4.85), Inches(6.5),
                    Inches(2.0), innovations, font_size=12)

    add_source(slide, "UFO2: The Desktop AgentOS (arXiv:2504.14603, Microsoft, 2025)")

# ==================== 第9页：移动 GUI ====================
def page_9_mobile_gui():
    slide = add_blank_slide()
    add_section_label(slide, "03 / 系统交互")
    add_title_bar(slide, "Agent 操控手机：从点赞到点外卖",
                  "模拟人手点击 + 跨 App 操作")

    # 5 个系统对比表
    data = [
        ["系统", "平台", "关键特性", "论文"],
        ["Mobile-Agent-v3/v3.5", "Android/iOS", "模块化 grounding+planning+action", "arXiv:2508.15144"],
        ["MobileUse", "Android", "层级反思 + 物理设备操控", "arXiv:2507.16853"],
        ["UI-TARS", "跨平台", "端到端：截屏 → 直接生成动作", "arXiv:2501.12326"],
        ["AutoGLM (智谱)", "手机", "真实场景：点赞/购物/订票", "2024.10"],
        ["InfiGUIAgent", "跨平台", "多模态通用 GUI Agent", "arXiv:2501.04575"],
    ]
    add_table(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(2.7),
              data, first_col_bold=True, font_size=12)

    # 关键数据对比
    add_textbox(slide, Inches(0.8), Inches(4.5), Inches(11.7), Inches(0.4),
                "基准对比：AndroidWorld 已饱和，MobileWorld 仍有挑战",
                font_size=15, bold=True, color=COLOR_PRIMARY)

    bench_data = [
        ["基准", "平均步骤数", "最高成功率", "状态"],
        ["AndroidWorld", "~14.3 步", ">90%", "已饱和"],
        ["MobileWorld", "~27.8 步", "51.7%", "仍有挑战"],
    ]
    add_table(slide, Inches(0.8), Inches(4.95), Inches(11.7), Inches(1.4),
              bench_data, first_col_bold=True, font_size=13)

    # 洞察
    add_callout_box(slide, Inches(0.8), Inches(6.5), Inches(11.7), Inches(0.55),
                    "💡 跨 App 任务比例：MobileWorld 62.2% vs AndroidWorld 9.5%",
                    color=COLOR_ACCENT, font_size=14)

    add_source(slide, "MobileWorld (arXiv:2512.19432, 2025); GUI Agents Survey (arXiv:2412.13501)")

# ==================== 第10页：调度问题定义 ====================
def page_10_schedule_problem():
    slide = add_blank_slide()
    add_section_label(slide, "04 / Agent 调度")
    add_title_bar(slide, "多个 Agent 抢一块 GPU，怎么办？")

    # 核心问题
    add_callout_box(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.7),
                    "1 块 GPU + 多个 Agent (A,B,C,D,E) → 如何调度最优？",
                    color=COLOR_PRIMARY, font_size=18)

    # 类比表
    data = [
        ["传统 OS", "Agent OS", "功能"],
        ["CPU", "LLM (GPU)", "核心计算单元"],
        ["进程", "Agent", "应用实例"],
        ["进程调度器", "Agent Scheduler", "决定谁先用 LLM"],
        ["寄存器保存/恢复", "KV-Cache 保存/恢复", "切换时保存进度"],
        ["虚拟内存", "Context Manager", "上下文窗口管理"],
        ["时间片轮转", "Round-Robin 调度", "公平分配 LLM 时间"],
    ]
    add_table(slide, Inches(0.8), Inches(2.5), Inches(7.0), Inches(3.8),
              data, first_col_bold=True, font_size=12)

    # 右侧：FIFO vs RR 对比
    add_textbox(slide, Inches(8.2), Inches(2.5), Inches(4.5), Inches(0.4),
                "两种调度策略", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    # FIFO
    fifo_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.2), Inches(2.95),
        Inches(4.5), Inches(1.5)
    )
    fifo_box.fill.solid()
    fifo_box.fill.fore_color.rgb = COLOR_WHITE
    fifo_box.line.color.rgb = COLOR_RED
    fifo_box.line.width = Pt(1.5)
    fifo_box.shadow.inherit = False
    add_textbox(slide, Inches(8.4), Inches(3.05), Inches(4.1), Inches(0.4),
                "FIFO（先来先服务）", font_size=13, bold=True, color=COLOR_RED)
    add_textbox(slide, Inches(8.4), Inches(3.45), Inches(4.1), Inches(1.0),
                "A: ████████\nB:        ████████\nC:               ████████\n→ 不公平：C 等很久",
                font_size=11, color=COLOR_TEXT)

    # Round-Robin
    rr_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.2), Inches(4.6),
        Inches(4.5), Inches(1.7)
    )
    rr_box.fill.solid()
    rr_box.fill.fore_color.rgb = COLOR_WHITE
    rr_box.line.color.rgb = COLOR_GREEN
    rr_box.line.width = Pt(1.5)
    rr_box.shadow.inherit = False
    add_textbox(slide, Inches(8.4), Inches(4.7), Inches(4.1), Inches(0.4),
                "Round-Robin（轮转）", font_size=13, bold=True, color=COLOR_GREEN)
    add_textbox(slide, Inches(8.4), Inches(5.1), Inches(4.1), Inches(1.2),
                "A: █  █  █  █\nB:  █  █  █  █\nC:   █  █  █  █\n→ 公平：每人都快有响应\n但需保存/恢复 KV-Cache",
                font_size=11, color=COLOR_TEXT)

# ==================== 第11页：AIOS 方案 ====================
def page_11_aios():
    slide = add_blank_slide()
    add_section_label(slide, "04 / Agent 调度")
    add_title_bar(slide, "AIOS：第一个 Agent 操作系统",
                  "arXiv:2403.16971 · COLM 2025 · Rutgers University")

    # 左侧：架构图
    add_textbox(slide, Inches(0.6), Inches(1.55), Inches(6.5), Inches(0.4),
                "AIOS 三层架构", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    # Application Layer
    app_layer = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(2.0),
        Inches(6.5), Inches(0.7)
    )
    app_layer.fill.solid()
    app_layer.fill.fore_color.rgb = RGBColor(0xDB, 0xEA, 0xFE)
    app_layer.line.color.rgb = COLOR_PRIMARY
    app_layer.line.width = Pt(1)
    app_layer.shadow.inherit = False
    tf = app_layer.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "Application Layer (Agents): ReAct, Reflexion, AutoGen, MetaGPT..."
    run.font.name = FONT_CN
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = COLOR_PRIMARY

    # Kernel Layer (4 个模块)
    kernel_bg = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(2.85),
        Inches(6.5), Inches(2.4)
    )
    kernel_bg.fill.solid()
    kernel_bg.fill.fore_color.rgb = RGBColor(0xFE, 0xD7, 0xAA)
    kernel_bg.line.color.rgb = COLOR_ACCENT
    kernel_bg.line.width = Pt(1)
    kernel_bg.shadow.inherit = False
    add_textbox(slide, Inches(0.7), Inches(2.9), Inches(6.3), Inches(0.3),
                "AIOS Kernel (核心调度层)", font_size=11, bold=True,
                color=COLOR_ACCENT)

    modules = [
        ("Agent\nScheduler", Inches(0.85), Inches(3.3)),
        ("Context\nManager", Inches(2.45), Inches(3.3)),
        ("Memory\nManager", Inches(0.85), Inches(4.3)),
        ("Tool\nManager", Inches(2.45), Inches(4.3)),
    ]
    for name, x, y in modules:
        m = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, x, y,
            Inches(1.5), Inches(0.85)
        )
        m.fill.solid()
        m.fill.fore_color.rgb = COLOR_WHITE
        m.line.color.rgb = COLOR_PRIMARY
        m.line.width = Pt(1.5)
        m.shadow.inherit = False
        tf = m.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = name
        run.font.name = FONT_CN
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = COLOR_PRIMARY

    # Access + Storage
    add_textbox(slide, Inches(4.3), Inches(3.5), Inches(2.5), Inches(0.4),
                "Access Manager", font_size=11, bold=True, color=COLOR_PRIMARY)
    add_textbox(slide, Inches(4.3), Inches(3.85), Inches(2.5), Inches(0.4),
                "权限/隔离控制", font_size=10, color=COLOR_TEXT)
    add_textbox(slide, Inches(4.3), Inches(4.4), Inches(2.5), Inches(0.4),
                "Storage Manager", font_size=11, bold=True, color=COLOR_PRIMARY)
    add_textbox(slide, Inches(4.3), Inches(4.75), Inches(2.5), Inches(0.4),
                "持久化存储", font_size=10, color=COLOR_TEXT)

    # LLM Layer
    llm_layer = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(5.4),
        Inches(6.5), Inches(0.7)
    )
    llm_layer.fill.solid()
    llm_layer.fill.fore_color.rgb = RGBColor(0xD1, 0xFA, 0xE5)
    llm_layer.line.color.rgb = COLOR_GREEN
    llm_layer.line.width = Pt(1)
    llm_layer.shadow.inherit = False
    tf = llm_layer.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "LLM (GPU): Llama / GPT / Claude..."
    run.font.name = FONT_CN
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = COLOR_GREEN

    # 右侧：关键性能数据
    add_textbox(slide, Inches(7.5), Inches(1.55), Inches(5.3), Inches(0.4),
                "关键性能数据", font_size=15, bold=True, color=COLOR_PRIMARY)

    # 加速比卡片
    speed_card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.5), Inches(2.0),
        Inches(5.3), Inches(1.2)
    )
    speed_card.fill.solid()
    speed_card.fill.fore_color.rgb = COLOR_ACCENT
    speed_card.line.fill.background()
    speed_card.shadow.inherit = False
    tf = speed_card.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "2.1×"
    run.font.name = FONT_EN
    run.font.size = Pt(48)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    run = p2.add_run()
    run.text = "加速比 (vs FIFO 串行)"
    run.font.name = FONT_CN
    run.font.size = Pt(13)
    run.font.color.rgb = COLOR_WHITE

    # 并发数
    concur_card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.5), Inches(3.35),
        Inches(5.3), Inches(0.9)
    )
    concur_card.fill.solid()
    concur_card.fill.fore_color.rgb = COLOR_PRIMARY
    concur_card.line.fill.background()
    concur_card.shadow.inherit = False
    tf = concur_card.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "支持 250 个 Agent 并发"
    run.font.name = FONT_CN
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    # Context Manager 两种模式
    add_textbox(slide, Inches(7.5), Inches(4.45), Inches(5.3), Inches(0.4),
                "Context Manager 两种模式", font_size=13, bold=True,
                color=COLOR_PRIMARY)

    modes = [
        "Text-based (闭源 LLM)：保存文字，恢复时重新编码",
        "Logits-based (开源 LLM)：直接保存 KV-Cache，恢复极快",
    ]
    add_bullet_list(slide, Inches(7.5), Inches(4.85), Inches(5.5),
                    Inches(1.4), modes, font_size=11)

    # 为什么快
    add_callout_box(slide, Inches(0.6), Inches(6.3), Inches(12.2), Inches(0.7),
                    "💡 为什么快 2.1× — Agent 等 bash/API 时 LLM 闲着，AIOS 让 LLM 立刻去服务别的 Agent",
                    color=COLOR_ACCENT, font_size=14)

# ==================== 第12页：PagedAttention ====================
def page_12_paged_attention():
    slide = add_blank_slide()
    add_section_label(slide, "04 / Agent 调度")
    add_title_bar(slide, "GPU 层面的『虚拟内存』——PagedAttention",
                  "把 OS 思想搬进 GPU · vLLM · SOSP 2023")

    # 核心问题
    add_callout_box(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.7),
                    "Llama-70B @ 4K tokens KV-Cache ≈ 40 GB → 显存碎片化严重",
                    color=COLOR_RED, font_size=15)

    # 类比表
    add_textbox(slide, Inches(0.8), Inches(2.5), Inches(11.7), Inches(0.4),
                "OS 虚拟内存 → LLM KV-Cache 管理（思想迁移）",
                font_size=15, bold=True, color=COLOR_PRIMARY)

    data = [
        ["传统 OS 内存管理", "PagedAttention (vLLM)"],
        ["页表 (Page Table)", "KV Block Table"],
        ["物理页帧", "GPU 内存块"],
        ["虚拟地址空间", "逻辑 KV-Cache 空间"],
        ["页面置换 (Page Swap)", "KV-Cache 换入换出"],
        ["写时复制 (Copy-on-Write)", "共享 Prefix KV-Cache"],
    ]
    add_table(slide, Inches(0.8), Inches(2.95), Inches(11.7), Inches(2.5),
              data, first_col_bold=True, font_size=13)

    # 效益
    add_textbox(slide, Inches(0.8), Inches(5.6), Inches(11.7), Inches(0.4),
                "关键效益 + 主流推理框架", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    # 两个数据卡片
    e1 = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.05),
        Inches(5.7), Inches(0.95)
    )
    e1.fill.solid()
    e1.fill.fore_color.rgb = COLOR_GREEN
    e1.line.fill.background()
    e1.shadow.inherit = False
    tf = e1.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "vLLM 比 HF Transformers 快 24×"
    run.font.name = FONT_CN
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    e2 = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(6.05),
        Inches(5.7), Inches(0.95)
    )
    e2.fill.solid()
    e2.fill.fore_color.rgb = COLOR_PRIMARY
    e2.line.fill.background()
    e2.shadow.inherit = False
    tf = e2.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "显存利用率接近 100% (vs 20-40%)"
    run.font.name = FONT_CN
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    add_source(slide, "Kwon et al., vLLM/PagedAttention (SOSP 2023)")

# ==================== 第13页：工作流模式 ====================
def page_13_workflow():
    slide = add_blank_slide()
    add_section_label(slide, "05 / 工作流")
    add_title_bar(slide, "Agent 怎么『组队工作』？",
                  "6 种工作流模式 + 主流框架对比")

    # 工作流模式表
    data = [
        ["模式", "说明", "代表框架", "适用场景"],
        ["串行链", "A → B → C 顺序执行", "LangChain", "简单流程"],
        ["DAG (有向无环图)", "并行 + 依赖关系", "LangGraph", "复杂依赖"],
        ["循环图", "带反馈循环的状态机", "LangGraph", "需要重试"],
        ["角色分工", "每 Agent 一个角色", "MetaGPT / CrewAI", "软件开发"],
        ["辩论 / 投票", "多 Agent 讨论达成共识", "ReConcile", "决策问题"],
        ["层级委派", "Host → App", "UFO2", "跨应用操作"],
    ]
    add_table(slide, Inches(0.8), Inches(1.5), Inches(11.7), Inches(3.4),
              data, first_col_bold=True, font_size=12)

    # 主流框架对比
    add_textbox(slide, Inches(0.8), Inches(5.05), Inches(11.7), Inches(0.4),
                "主流多 Agent 框架对比", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    fw_data = [
        ["框架", "定位", "数据"],
        ["LangGraph", "图状态机，生产级", "400+ 公司 (LinkedIn, Uber)"],
        ["CrewAI", "角色团队，快速原型", "$18M 融资 / 100K Agent/天"],
        ["MetaGPT", "软件开发 SOP", "ICLR 2024"],
        ["AutoGen", "对话框架", "Microsoft / 数万 GitHub Stars"],
    ]
    add_table(slide, Inches(0.8), Inches(5.5), Inches(11.7), Inches(1.4),
              fw_data, first_col_bold=True, font_size=11)

# ==================== 第14页：工业扩展 ====================
def page_14_industry():
    slide = add_blank_slide()
    add_section_label(slide, "05 / 工作流")
    add_title_bar(slide, "从 Demo 到生产 — Agent 已经规模化部署")

    # 核心数据：E2B 增长
    big_data = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5),
        Inches(11.7), Inches(2.2)
    )
    big_data.fill.solid()
    big_data.fill.fore_color.rgb = COLOR_PRIMARY
    big_data.line.fill.background()
    big_data.shadow.inherit = False
    tf = big_data.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "🚀 E2B 沙箱使用量"
    run.font.name = FONT_CN
    run.font.size = Pt(18)
    run.font.color.rgb = COLOR_WHITE

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(8)
    run = p2.add_run()
    run.text = "2024.03  →  4 万会话/月          2025.03  →  1500 万会话/月"
    run.font.name = FONT_CN
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    p3.space_before = Pt(8)
    run = p3.add_run()
    run.text = "= 375× 增长 · ~50% Fortune 500 公司在用"
    run.font.name = FONT_CN
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = COLOR_ACCENT

    # 协议标准化
    add_textbox(slide, Inches(0.8), Inches(3.95), Inches(11.7), Inches(0.4),
                "协议标准化趋势", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    proto_data = [
        ["协议", "提出方", "时间", "作用"],
        ["MCP (Model Context Protocol)", "Anthropic", "2024.11", "Agent 调用工具的标准协议"],
        ["A2A (Agent-to-Agent)", "Google", "2025", "Agent 间通信协议"],
        ["Agent Protocol", "社区", "2024-25", "通用 Agent 接口"],
    ]
    add_table(slide, Inches(0.8), Inches(4.4), Inches(11.7), Inches(1.5),
              proto_data, first_col_bold=True, font_size=11)

    # 4 大变化
    add_textbox(slide, Inches(0.8), Inches(6.05), Inches(11.7), Inches(0.4),
                "2024 → 2026 关键变化", font_size=14, bold=True,
                color=COLOR_PRIMARY)
    changes = [
        "从 Demo 到生产：沙箱量 375× 增长",
        "协议标准化：MCP / A2A 让 Agent 互通",
        "从单到多 Agent：MetaGPT/CrewAI 企业级部署",
        "安全研究爆发：占论文 15.2%（最大子方向）",
    ]
    add_bullet_list(slide, Inches(0.8), Inches(6.5), Inches(11.7),
                    Inches(0.7), changes, font_size=11)

# ==================== 第15页：性能 - 时间延迟 ====================
def page_15_latency():
    slide = add_blank_slide()
    add_section_label(slide, "06 / 性能特征 ★")
    add_title_bar(slide, "Agent 比人慢 10 倍 — 准确率超人，效率远不及")

    # 核心冲击数据
    impact = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5),
        Inches(11.7), Inches(1.4)
    )
    impact.fill.solid()
    impact.fill.fore_color.rgb = RGBColor(0xFE, 0xF3, 0xC7)
    impact.line.color.rgb = COLOR_ACCENT
    impact.line.width = Pt(2)
    impact.shadow.inherit = False
    tf = impact.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "OSWorld 同一任务："
    run.font.name = FONT_CN
    run.font.size = Pt(16)
    run.font.color.rgb = COLOR_TEXT
    run = p.add_run()
    run.text = "👤 人类 ~2 分钟  vs  🤖 AI Agent >20 分钟"
    run.font.name = FONT_CN
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = COLOR_PRIMARY

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(8)
    run = p2.add_run()
    run.text = "= 10 倍慢"
    run.font.name = FONT_CN
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.color.rgb = COLOR_RED

    # 左侧：成功率演进
    add_textbox(slide, Inches(0.8), Inches(3.15), Inches(6.0), Inches(0.4),
                "OSWorld 成功率演进", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    sr_data = [
        ["时间", "系统", "成功率"],
        ["2024 初", "GPT-4V", "12.24%"],
        ["2024 底", "Agent S", "20.58%"],
        ["2025.10", "OSAgent", "76.26% ⭐"],
        ["人类基线", "—", "72.36%"],
    ]
    add_table(slide, Inches(0.8), Inches(3.6), Inches(6.0), Inches(2.0),
              sr_data, first_col_bold=True, font_size=12)

    add_callout_box(slide, Inches(0.8), Inches(5.7), Inches(6.0), Inches(0.55),
                    "18 个月：12% → 76%，已超越人类准确率",
                    color=COLOR_GREEN, font_size=12)

    # 右侧：延迟分解
    add_textbox(slide, Inches(7.0), Inches(3.15), Inches(5.5), Inches(0.4),
                "延迟来源分解", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    delay_data = [
        ["来源", "占比"],
        ["LLM 推理（规划+反思）", "75%~94%"],
        ["环境执行（bash/GUI）", "~10%"],
        ["网络延迟", "~5%"],
    ]
    add_table(slide, Inches(7.0), Inches(3.6), Inches(5.5), Inches(1.6),
              delay_data, first_col_bold=True, font_size=12)

    # 步骤膨胀
    step_card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(5.3),
        Inches(5.5), Inches(0.95)
    )
    step_card.fill.solid()
    step_card.fill.fore_color.rgb = COLOR_RED
    step_card.line.fill.background()
    step_card.shadow.inherit = False
    tf = step_card.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "Agent 实际步骤 = 1.4× 最优路径"
    run.font.name = FONT_CN
    run.font.size = Pt(15)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    run = p2.add_run()
    run.text = "随步骤增多，单步延迟可增加 3 倍"
    run.font.name = FONT_CN
    run.font.size = Pt(11)
    run.font.color.rgb = COLOR_WHITE

    add_source(slide, "OSWorld (arXiv:2404.07972, NeurIPS 2024); OSWorld-Human (arXiv:2506.16042, ICML 2025)")

# ==================== 第16页：性能 - 计算特征 ====================
def page_16_compute():
    slide = add_blank_slide()
    add_section_label(slide, "06 / 性能特征 ★")
    add_title_bar(slide, "Agent 计算的本质：矩阵乘法 + 注意力")

    # 左侧：Transformer 两阶段
    add_textbox(slide, Inches(0.8), Inches(1.55), Inches(6.0), Inches(0.4),
                "Transformer 推理两阶段", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    stage_data = [
        ["阶段", "特征", "瓶颈", "可并行"],
        ["Prefill\n(处理 prompt)", "计算密集\ncompute-bound", "GPU 算力", "✅ 高度并行"],
        ["Decode\n(逐 token 生成)", "访存密集\nmemory-bound", "GPU 显存带宽", "❌ 串行"],
    ]
    add_table(slide, Inches(0.8), Inches(2.0), Inches(6.0), Inches(2.0),
              stage_data, first_col_bold=True, font_size=11)

    # 关键公式
    formula_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(4.15),
        Inches(6.0), Inches(2.1)
    )
    formula_box.fill.solid()
    formula_box.fill.fore_color.rgb = RGBColor(0x1F, 0x29, 0x37)
    formula_box.line.fill.background()
    formula_box.shadow.inherit = False
    tf = formula_box.text_frame
    tf.margin_left = Inches(0.2)
    tf.margin_top = Inches(0.15)
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = "📐 LLM 推理 FLOPs 公式"
    run.font.name = FONT_CN
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = COLOR_ACCENT

    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    run = p2.add_run()
    run.text = "FLOPs ≈ 2 × 参数量 × 输入token数"
    run.font.name = "Consolas"
    run.font.size = Pt(15)
    run.font.color.rgb = COLOR_GREEN

    p3 = tf.add_paragraph()
    p3.space_before = Pt(10)
    run = p3.add_run()
    run.text = "示例：Llama-70B @ 1000 tokens"
    run.font.name = FONT_CN
    run.font.size = Pt(12)
    run.font.color.rgb = COLOR_WHITE

    p4 = tf.add_paragraph()
    run = p4.add_run()
    run.text = "  = 2 × 70G × 1000 = 140 TFLOPs"
    run.font.name = "Consolas"
    run.font.size = Pt(12)
    run.font.color.rgb = COLOR_WHITE

    p5 = tf.add_paragraph()
    run = p5.add_run()
    run.text = "  H100 (~990 TFLOPS) → ~0.14 秒"
    run.font.name = "Consolas"
    run.font.size = Pt(12)
    run.font.color.rgb = COLOR_WHITE

    # 右侧：Attention 复杂度
    add_textbox(slide, Inches(7.0), Inches(1.55), Inches(5.5), Inches(0.4),
                "Attention 复杂度对比", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    att_data = [
        ["指标", "标准 Attention", "Flash Attention"],
        ["计算量 FLOPs", "O(n²)", "O(n²) 相同"],
        ["显存占用", "O(n²)", "O(n) ⭐"],
        ["实际速度", "慢", "2-4× 快 ⭐"],
        ["计算结果", "—", "完全一样"],
    ]
    add_table(slide, Inches(7.0), Inches(2.0), Inches(5.5), Inches(2.4),
              att_data, first_col_bold=True, font_size=11)

    # 对 Agent 的影响
    add_textbox(slide, Inches(7.0), Inches(4.5), Inches(5.5), Inches(0.4),
                "对 Agent 的影响", font_size=14, bold=True,
                color=COLOR_PRIMARY)

    impacts = [
        "上下文线性增长 → 计算平方增长",
        "Prefill 可批处理（多 Agent 共享）",
        "Decode 无法批处理（延迟瓶颈）",
        "优化：PagedAttention / 推测解码",
    ]
    add_bullet_list(slide, Inches(7.0), Inches(4.95), Inches(5.7),
                    Inches(2.0), impacts, font_size=11)

    add_source(slide, "Vaswani et al. (2017); Flash Attention (Tri Dao, NeurIPS 2022)")

# ==================== 第17页：性能 - 内存特征 ====================
def page_17_memory():
    slide = add_blank_slide()
    add_section_label(slide, "06 / 性能特征 ★")
    add_title_bar(slide, "Agent 内存层次：从 GPU 显存到向量数据库")

    # 左侧：4 层架构图
    add_textbox(slide, Inches(0.8), Inches(1.55), Inches(6.0), Inches(0.4),
                "Agent 记忆层次（类比存储金字塔）",
                font_size=15, bold=True, color=COLOR_PRIMARY)

    layers = [
        ("KV-Cache (GPU 显存)", "推理引擎自动管理", "0 ms", COLOR_RED),
        ("LLM 上下文窗口（短期）", "128K - 1M tokens", "~Attention", COLOR_ACCENT),
        ("RAG 检索（工作记忆）", "向量数据库", "~100 ms", COLOR_PRIMARY),
        ("持久化存储（长期）", "数据库 / 文件系统", "~1-10 s", COLOR_GREEN),
    ]
    layer_top = Inches(2.0)
    layer_h = Inches(1.05)
    layer_gap = Inches(0.1)
    for i, (name, desc, latency, color) in enumerate(layers):
        y = layer_top + (layer_h + layer_gap) * i
        bar = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(6.0), layer_h
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = color
        bar.line.fill.background()
        bar.shadow.inherit = False
        tf = bar.text_frame
        tf.margin_left = Inches(0.2)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = name
        run.font.name = FONT_CN
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE
        p2 = tf.add_paragraph()
        run = p2.add_run()
        run.text = f"{desc}　|　延迟: {latency}"
        run.font.name = FONT_CN
        run.font.size = Pt(11)
        run.font.color.rgb = COLOR_WHITE

    # 右上：KV-Cache 公式
    kv_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(1.55),
        Inches(5.5), Inches(2.4)
    )
    kv_box.fill.solid()
    kv_box.fill.fore_color.rgb = RGBColor(0x1F, 0x29, 0x37)
    kv_box.line.fill.background()
    kv_box.shadow.inherit = False
    tf = kv_box.text_frame
    tf.margin_left = Inches(0.2)
    tf.margin_top = Inches(0.15)
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = "📐 KV-Cache 大小公式"
    run.font.name = FONT_CN
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = COLOR_ACCENT
    p2 = tf.add_paragraph()
    p2.space_before = Pt(6)
    run = p2.add_run()
    run.text = "KV = 2 × layers × d_model × seq_len × dtype"
    run.font.name = "Consolas"
    run.font.size = Pt(11)
    run.font.color.rgb = COLOR_GREEN

    examples = [
        ("Llama-70B @ 4K, fp16", "~40 GB"),
        ("Llama-70B @ 128K, fp16", "~1.28 TB ❌"),
        ("1M tokens (优化后)", "~15 GB/用户"),
    ]
    for name, val in examples:
        p = tf.add_paragraph()
        p.space_before = Pt(8)
        run = p.add_run()
        run.text = f"• {name}: "
        run.font.name = FONT_CN
        run.font.size = Pt(11)
        run.font.color.rgb = COLOR_WHITE
        run = p.add_run()
        run.text = val
        run.font.name = "Consolas"
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = COLOR_ACCENT

    # 右下：MemOS 数据
    mem_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(4.05),
        Inches(5.5), Inches(2.2)
    )
    mem_box.fill.solid()
    mem_box.fill.fore_color.rgb = COLOR_PRIMARY
    mem_box.line.fill.background()
    mem_box.shadow.inherit = False
    tf = mem_box.text_frame
    tf.margin_left = Inches(0.2)
    tf.margin_top = Inches(0.1)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "MemOS 性能数据 (arXiv:2507.03724)"
    run.font.name = FONT_CN
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

    metrics = [
        ("时间推理能力", "+159%"),
        ("整体准确率", "+38.97%"),
        ("Token 开销", "−60.95%"),
    ]
    for name, val in metrics:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.space_before = Pt(6)
        run = p.add_run()
        run.text = f"{name}: "
        run.font.name = FONT_CN
        run.font.size = Pt(13)
        run.font.color.rgb = COLOR_WHITE
        run = p.add_run()
        run.text = val
        run.font.name = "Consolas"
        run.font.size = Pt(18)
        run.font.bold = True
        run.font.color.rgb = COLOR_ACCENT

    # 底部洞察
    add_callout_box(slide, Inches(0.8), Inches(6.55), Inches(11.7), Inches(0.5),
                    "💡 Lost in the Middle：信息放在上下文中间，模型性能下降 ~40%（名义窗口 ≠ 有效窗口）",
                    color=COLOR_RED, font_size=12)

# ==================== 第18页：性能 - 成本特征 ====================
def page_18_cost():
    slide = add_blank_slide()
    add_section_label(slide, "06 / 性能特征 ★")
    add_title_bar(slide, "上下文越长，每一轮越贵 — 指数级膨胀")

    # 冲击对比
    impact_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5),
        Inches(11.7), Inches(2.0)
    )
    impact_box.fill.solid()
    impact_box.fill.fore_color.rgb = COLOR_PRIMARY
    impact_box.line.fill.background()
    impact_box.shadow.inherit = False
    tf = impact_box.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "同一 14-token 问题在不同对话轮次的成本"
    run.font.name = FONT_CN
    run.font.size = Pt(15)
    run.font.color.rgb = COLOR_WHITE

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(12)
    run = p2.add_run()
    run.text = "第 1 轮：$0.0018"
    run.font.name = FONT_CN
    run.font.size = Pt(22)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE
    run = p2.add_run()
    run.text = "    →    "
    run.font.name = FONT_CN
    run.font.size = Pt(22)
    run.font.color.rgb = COLOR_WHITE
    run = p2.add_run()
    run.text = "第 260 轮：$2.41"
    run.font.name = FONT_CN
    run.font.size = Pt(22)
    run.font.bold = True
    run.font.color.rgb = COLOR_ACCENT

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    p3.space_before = Pt(8)
    run = p3.add_run()
    run.text = "= 1339× 价格膨胀"
    run.font.name = FONT_CN
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = COLOR_RED

    # Token 定价表
    add_textbox(slide, Inches(0.8), Inches(3.7), Inches(5.7), Inches(0.4),
                "Token 定价 ($/1M tokens, 2026)",
                font_size=14, bold=True, color=COLOR_PRIMARY)

    price_data = [
        ["模型", "输入", "输出"],
        ["Claude Opus 4.6", "$5", "$25"],
        ["Claude Sonnet 4.6", "$3", "$15"],
        ["GPT-4o", "$2.5", "$10"],
        ["DeepSeek V3", "$0.27", "$1.10"],
    ]
    add_table(slide, Inches(0.8), Inches(4.15), Inches(5.7), Inches(2.0),
              price_data, first_col_bold=True, font_size=12)

    # 实际任务成本
    add_textbox(slide, Inches(6.8), Inches(3.7), Inches(5.7), Inches(0.4),
                "实际 Agent 任务成本",
                font_size=14, bold=True, color=COLOR_PRIMARY)

    cost_data = [
        ["场景", "成本"],
        ["SWE-bench 单任务 (DeepSeek)", "$1.30"],
        ["Claude Code 普通用户", "<$12 / 天"],
        ["Claude Code 重度使用", "$500-2000 / 月"],
        ["8 个月日常使用", "100亿 token / ~$15K"],
    ]
    add_table(slide, Inches(6.8), Inches(4.15), Inches(5.7), Inches(2.0),
              cost_data, first_col_bold=True, font_size=11)

    # 关键洞察
    add_callout_box(slide, Inches(0.8), Inches(6.4), Inches(11.7), Inches(0.65),
                    "💡 用户消息仅占 ~1.3% 总 token，~98.7% 是系统提示和上下文重放",
                    color=COLOR_ACCENT, font_size=13)

    add_source(slide, "Powar, The Hidden Cost of Hello (2025); vals.ai (2026)")

# ==================== 第19页：沙箱与安全 ====================
def page_19_security():
    slide = add_blank_slide()
    add_section_label(slide, "07 / 隔离与安全")
    add_title_bar(slide, "Agent 在执行代码前 — 必须先关进盒子")

    # 左侧：沙箱方案对比
    add_textbox(slide, Inches(0.6), Inches(1.55), Inches(6.0), Inches(0.4),
                "沙箱隔离方案对比", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    sandbox_data = [
        ["方案", "安全性", "启动速度", "代表"],
        ["Docker 容器", "中（共享内核）", "~1 s", "通用"],
        ["gVisor", "中高（用户态内核）", "较快", "Google"],
        ["MicroVM (Firecracker)", "高（独立内核）⭐", "~150 ms", "E2B"],
        ["完整 VM", "最高", "~10 s", "VMware"],
    ]
    add_table(slide, Inches(0.6), Inches(2.0), Inches(6.0), Inches(2.4),
              sandbox_data, first_col_bold=True, font_size=11)

    # 为什么选 MicroVM
    add_callout_box(slide, Inches(0.6), Inches(4.55), Inches(6.0), Inches(0.85),
                    "MicroVM 兼顾安全（独立内核）+ 速度（150 ms 启动）→ Agent 行业首选",
                    color=COLOR_GREEN, font_size=12)

    # 右侧：4 类威胁
    add_textbox(slide, Inches(6.8), Inches(1.55), Inches(6.0), Inches(0.4),
                "Agent 4 类安全威胁", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    threat_data = [
        ["威胁", "机制", "代表论文"],
        ["提示注入", "外部内容植入恶意指令", "INJECAGENT (2024)"],
        ["后门攻击", "污染 RAG 知识库", "AgentPoison (NeurIPS24)"],
        ["多 Agent 传播", "一张图感染百万 Agent", "Agent Smith (2024)"],
        ["隐私泄露", "从 Agent 记忆提取隐私", "MEXTRA (2025)"],
    ]
    add_table(slide, Inches(6.8), Inches(2.0), Inches(6.0), Inches(2.4),
              threat_data, first_col_bold=True, font_size=11)

    # 右下：行业警示
    add_callout_box(slide, Inches(6.8), Inches(4.55), Inches(6.0), Inches(0.85),
                    "🚨 Agent 安全是最大子方向：91/600+ 论文（15.2%）",
                    color=COLOR_RED, font_size=12)

    # 底部：E2B 增长
    add_callout_box(slide, Inches(0.6), Inches(5.6), Inches(12.2), Inches(1.1),
                    "实战印证：E2B (MicroVM) 沙箱 4 万/月 → 1500 万/月（375×增长）\n~50% Fortune 500 公司在用",
                    color=COLOR_PRIMARY, font_size=14)

    add_source(slide, "AgentPoison (NeurIPS 2024); Agent Smith (arXiv:2402.08567); E2B (2025)")

# ==================== 第20页：总结与展望 ====================
def page_20_summary():
    slide = add_blank_slide()
    add_section_label(slide, "08 / 总结")
    add_title_bar(slide, "6 大趋势 + 4 个开放问题")

    # 左侧：6 大趋势
    add_textbox(slide, Inches(0.6), Inches(1.55), Inches(6.0), Inches(0.4),
                "🚀 6 大趋势", font_size=15, bold=True,
                color=COLOR_PRIMARY)

    trends = [
        ("从 Demo 到生产", "沙箱使用量 375× 增长"),
        ("Agent OS 成型", "AIOS / UFO2 / MemOS"),
        ("GUI Agent 突破", "OSWorld 12% → 76%"),
        ("协议标准化", "MCP / A2A 让 Agent 互通"),
        ("安全研究爆发", "占论文 15.2%"),
        ("记忆主动管理", "A-Mem / MemOS"),
    ]

    for i, (title, desc) in enumerate(trends):
        y = Inches(2.05) + Inches(0.65) * i
        # 数字
        num = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(0.6), y, Inches(0.4), Inches(0.4)
        )
        num.fill.solid()
        num.fill.fore_color.rgb = COLOR_PRIMARY
        num.line.fill.background()
        num.shadow.inherit = False
        tf = num.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = str(i+1)
        run.font.name = FONT_EN
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = COLOR_WHITE

        # 标题 + 描述
        add_textbox(slide, Inches(1.15), y - Inches(0.05), Inches(5.4),
                    Inches(0.35), title, font_size=13, bold=True,
                    color=COLOR_TEXT)
        add_textbox(slide, Inches(1.15), y + Inches(0.25), Inches(5.4),
                    Inches(0.3), desc, font_size=11, color=COLOR_SUBTLE)

    # 右侧：4 个开放问题
    add_textbox(slide, Inches(7.0), Inches(1.55), Inches(6.0), Inches(0.4),
                "❓ 4 个开放问题", font_size=15, bold=True,
                color=COLOR_RED)

    problems = [
        ("效率瓶颈", "准确率超人，但延迟仍 10×"),
        ("多 Agent 失败率高", "41-86.7%（MAST）"),
        ("成本爆炸", "长对话指数级增长"),
        ("安全防御不足", "提示注入仍无根本解"),
    ]

    for i, (title, desc) in enumerate(problems):
        y = Inches(2.05) + Inches(1.0) * i
        # 卡片
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), y, Inches(5.7), Inches(0.85)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(0xFE, 0xE2, 0xE2)
        card.line.color.rgb = COLOR_RED
        card.line.width = Pt(1)
        card.shadow.inherit = False
        add_textbox(slide, Inches(7.2), y + Inches(0.1), Inches(5.4),
                    Inches(0.35), title, font_size=13, bold=True,
                    color=COLOR_RED)
        add_textbox(slide, Inches(7.2), y + Inches(0.45), Inches(5.4),
                    Inches(0.35), desc, font_size=11, color=COLOR_TEXT)

    # 底部金句
    quote_box = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.4),
        Inches(12.2), Inches(0.8)
    )
    quote_box.fill.solid()
    quote_box.fill.fore_color.rgb = COLOR_PRIMARY
    quote_box.line.fill.background()
    quote_box.shadow.inherit = False
    tf = quote_box.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = "Agent OS = 把操作系统的智慧搬到智能体时代"
    run.font.name = FONT_CN
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = COLOR_WHITE

# ==================== 生成所有页面 ====================
print("生成 PPT 中...")
page_1_cover()
print("✓ 第1页：封面")
page_2_toc()
print("✓ 第2页：目录")
page_3_what_is_agent()
print("✓ 第3页：什么是 Agent")
page_4_react_loop()
print("✓ 第4页：ReAct 核心循环")
page_5_classification_target()
print("✓ 第5页：分类（按交互目标）")
page_6_classification_arch()
print("✓ 第6页：分类（按架构）")
page_7_cli()
print("✓ 第7页：CLI 交互")
page_8_desktop_gui()
print("✓ 第8页：桌面 GUI")
page_9_mobile_gui()
print("✓ 第9页：移动 GUI")
page_10_schedule_problem()
print("✓ 第10页：调度问题定义")
page_11_aios()
print("✓ 第11页：AIOS 方案")
page_12_paged_attention()
print("✓ 第12页：PagedAttention")
page_13_workflow()
print("✓ 第13页：工作流模式")
page_14_industry()
print("✓ 第14页：工业扩展")
page_15_latency()
print("✓ 第15页：性能 - 时间延迟")
page_16_compute()
print("✓ 第16页：性能 - 计算特征")
page_17_memory()
print("✓ 第17页：性能 - 内存特征")
page_18_cost()
print("✓ 第18页：性能 - 成本特征")
page_19_security()
print("✓ 第19页：沙箱与安全")
page_20_summary()
print("✓ 第20页：总结与展望")

output_path = "Agent_OS_汇报.pptx"
prs.save(output_path)
print(f"\n✅ 已生成: {output_path}")
print(f"   共 {len(prs.slides)} 页")
