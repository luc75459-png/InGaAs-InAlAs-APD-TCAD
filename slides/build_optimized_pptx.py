r"""
build_optimized_pptx.py
Builds a rich, publication-grade 16-slide 16:9 widescreen presentation at:
  E:\大三\半导体\proj4\双电荷层InGaAs_InAlAs_APD_优化汇报.pptx
Combines verified teammate Silvaco baseline results, custom physics mechanism diagrams,
clear dashed-border placeholders for pending upgraded simulations, and speaker notes on every slide.
"""

from __future__ import annotations

import os
from typing import List, Optional, Tuple
from PIL import Image

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(ROOT_DIR, "slides", "assets")
SIM_FIG_DIR = os.path.join(ROOT_DIR, "apd_sim", "figures")
OUT_PPTX = os.path.join(ROOT_DIR, "双电荷层InGaAs_InAlAs_APD_优化汇报.pptx")

# Cohesive Semiconductor-Academic Palette
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
NAVY_CARD = RGBColor(0x16, 0x35, 0x5B)
BLUE = RGBColor(0x1D, 0x6F, 0xA5)
TEAL = RGBColor(0x0D, 0x94, 0x88)
CORAL = RGBColor(0xD9, 0x4F, 0x3D)
AMBER = RGBColor(0xD9, 0x77, 0x06)

WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xEE, 0xF2, 0xF7)
PLACEHOLDER_BG = RGBColor(0xF1, 0xF5, 0xF9)
WARN_BG = RGBColor(0xFE, 0xF3, 0xC7)
MINT_BG = RGBColor(0xEC, 0xFD, 0xF5)
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)

CHARCOAL = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
SKY = RGBColor(0x93, 0xC5, 0xFD)

FONT_CN = "Microsoft YaHei"
TOTAL_SLIDES = 16


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def _header_footer(slide, section_tag: str, title: str, subtitle: str, page: int, bg_color: RGBColor = LIGHT_BG) -> None:
    _set_bg(slide, bg_color)

    # Top thin navy bar + accent rule
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()

    # Section pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(0.24), Inches(1.55), Inches(0.28))
    pill.adjustments[0] = 0.45
    pill.fill.solid()
    pill.fill.fore_color.rgb = BLUE
    pill.line.fill.background()
    ptf = pill.text_frame
    ptf.margin_left = ptf.margin_right = ptf.margin_top = ptf.margin_bottom = 0
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pp.text = section_tag
    pp.font.name = FONT_CN
    pp.font.size = Pt(9.5)
    pp.font.bold = True
    pp.font.color.rgb = WHITE

    # Title
    tb = slide.shapes.add_textbox(Inches(2.22), Inches(0.18), Inches(10.55), Inches(0.42))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_CN
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = NAVY

    # Subtitle
    stb = slide.shapes.add_textbox(Inches(0.55), Inches(0.62), Inches(12.2), Inches(0.28))
    stf = stb.text_frame
    stf.margin_left = stf.margin_top = stf.margin_bottom = 0
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.name = FONT_CN
    sp.font.size = Pt(11)
    sp.font.color.rgb = MUTED

    # Subtle divider
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.95), Inches(12.23), Inches(0.025))
    div.fill.solid()
    div.fill.fore_color.rgb = BORDER_GRAY
    div.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.8), Inches(0.26))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "双电荷层 InGaAs/InAlAs APD · Silvaco ATLAS 5.26.1.R 仿真复现（Chen et al., IEEE JSTQE 2018）"
    fp.font.name = FONT_CN
    fp.font.size = Pt(9)
    fp.font.color.rgb = MUTED

    pg = slide.shapes.add_textbox(Inches(11.9), Inches(7.12), Inches(0.88), Inches(0.26))
    pgp = pg.text_frame.paragraphs[0]
    pgp.alignment = PP_ALIGN.RIGHT
    pgp.text = f"{page} / {TOTAL_SLIDES}"
    pgp.font.name = FONT_CN
    pgp.font.size = Pt(9.5)
    pgp.font.bold = True
    pgp.font.color.rgb = NAVY


def _card(
    slide, left: float, top: float, width: float, height: float,
    title: str, bullets: List[str], accent: RGBColor = BLUE,
    bg: RGBColor = CARD_BG, title_color: RGBColor = NAVY, body_color: RGBColor = CHARCOAL,
    title_pt: float = 13.0, body_pt: float = 10.8
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = BORDER_GRAY
    box.line.width = Pt(0.8)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.06), Inches(0.07), Inches(height - 0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.10), Inches(width - 0.24), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_CN
    p0.font.size = Pt(title_pt)
    p0.font.bold = True
    p0.font.color.rgb = title_color
    p0.space_after = Pt(5)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = b if b.lstrip().startswith(("•", "①", "②", "③", "④", "1.", "2.", "3.", "4.", "→")) else f"• {b}"
        p.font.name = FONT_CN
        p.font.size = Pt(body_pt)
        p.font.color.rgb = body_color
        p.space_after = Pt(3.5)


def _placeholder_box(
    slide, left: float, top: float, width: float, height: float,
    badge: str, title: str, bullets: List[str], accent: RGBColor = BLUE
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = PLACEHOLDER_BG
    box.line.color.rgb = accent
    box.line.width = Pt(1.6)
    box.line.dash_style = MSO_LINE_DASH_STYLE.DASH

    # Badge pill inside placeholder
    bp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(0.30))
    bp.adjustments[0] = 0.35
    bp.fill.solid()
    bp.fill.fore_color.rgb = accent
    bp.line.fill.background()
    btf = bp.text_frame
    btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bpp = btf.paragraphs[0]
    bpp.alignment = PP_ALIGN.CENTER
    bpp.text = badge
    bpp.font.name = FONT_CN
    bpp.font.size = Pt(9.5)
    bpp.font.bold = True
    bpp.font.color.rgb = WHITE

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.52), Inches(width - 0.36), Inches(height - 0.62))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_CN
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = NAVY
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = b if b.lstrip().startswith(("•", "1.", "2.", "3.", "4.", "→")) else f"• {b}"
        p.font.name = FONT_CN
        p.font.size = Pt(10.5)
        p.font.color.rgb = CHARCOAL
        p.space_after = Pt(4)


def _kpi_pill(
    slide, left: float, top: float, width: float, height: float,
    label: str, big_val: str, sub_val: str, accent: RGBColor
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.08
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = accent
    box.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(left + 0.10), Inches(top + 0.08), Inches(width - 0.20), Inches(height - 0.14))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.CENTER
    p0.text = label
    p0.font.name = FONT_CN
    p0.font.size = Pt(9.5)
    p0.font.bold = True
    p0.font.color.rgb = MUTED

    p1 = tf.add_paragraph()
    p1.alignment = PP_ALIGN.CENTER
    p1.text = big_val
    p1.font.name = FONT_CN
    p1.font.size = Pt(20)
    p1.font.bold = True
    p1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = sub_val
    p2.font.name = FONT_CN
    p2.font.size = Pt(9)
    p2.font.color.rgb = CHARCOAL


def _table(
    slide, left: float, top: float, width: float, height: float,
    headers: List[str], rows: List[List[str]],
    col_widths: Optional[List[float]] = None, font_pt: float = 10.0
) -> None:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT_CN
        p.font.size = Pt(font_pt)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        bg = WHITE if r_idx % 2 == 0 else CARD_BG
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            p.font.name = FONT_CN
            p.font.size = Pt(font_pt - 0.3)
            p.font.bold = (c_idx == 0)
            p.font.color.rgb = CHARCOAL


def _add_img_fit(slide, img_path: str, left: float, top: float, max_w: float, max_h: float) -> Tuple[float, float]:
    """Insert image preserving exact native aspect ratio within (max_w, max_h) inches."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    w = max_w
    h = w / ratio
    if h > max_h:
        h = max_h
        w = h * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    slide.shapes.add_picture(img_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    return w, h


def build_all() -> str:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==========================================================================
    # SLIDE 1: Hero Cover (Dark Navy)
    # ==========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)

    # Geometric accent bars
    top_stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    top_stripe.fill.solid()
    top_stripe.fill.fore_color.rgb = BLUE
    top_stripe.line.fill.background()

    accent_v = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(1.45), Inches(0.11), Inches(3.85))
    accent_v.fill.solid()
    accent_v.fill.fore_color.rgb = CORAL
    accent_v.line.fill.background()

    tag = s1.shapes.add_textbox(Inches(1.18), Inches(1.45), Inches(11.0), Inches(0.38))
    tp = tag.text_frame.paragraphs[0]
    tp.text = "半导体器件课程实验  ·  第 4 小组汇报  |  Silvaco ATLAS 5.26.1.R"
    tp.font.name = FONT_CN
    tp.font.size = Pt(14)
    tp.font.bold = True
    tp.font.color.rgb = SKY

    t1 = s1.shapes.add_textbox(Inches(1.18), Inches(1.92), Inches(11.2), Inches(1.85))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "双电荷层 InGaAs / InAlAs 雪崩光电二极管\nTCAD 仿真复现与物理模型优化"
    p1.font.name = FONT_CN
    p1.font.size = Pt(34)
    p1.font.bold = True
    p1.font.color.rgb = WHITE

    sub = s1.shapes.add_textbox(Inches(1.18), Inches(3.85), Inches(11.0), Inches(0.55))
    sp = sub.text_frame.paragraphs[0]
    sp.text = "文献基准：Y.-H. Chen et al., IEEE Journal of Selected Topics in Quantum Electronics, Vol. 24, No. 2 (2018)"
    sp.font.name = FONT_CN
    sp.font.size = Pt(14.5)
    sp.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # Bottom KPI badges on cover
    badges = [
        ("工作波长", "1310 nm 顶入光", BLUE),
        ("倍增层厚度", "88 nm i-InAlAs", TEAL),
        ("结构对照", "A / B / C 三种台面", CORAL),
        ("工程状态", "基线复现 + 升级脚本就绪", AMBER),
    ]
    for i, (blbl, bval, bcol) in enumerate(badges):
        bx = 1.18 + i * 2.85
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(5.35), Inches(2.65), Inches(1.10))
        card.adjustments[0] = 0.08
        card.fill.solid()
        card.fill.fore_color.rgb = NAVY_CARD
        card.line.color.rgb = bcol
        card.line.width = Pt(1.4)
        btb = s1.shapes.add_textbox(Inches(bx + 0.14), Inches(5.48), Inches(2.37), Inches(0.85))
        btf = btb.text_frame
        btf.word_wrap = True
        bp0 = btf.paragraphs[0]
        bp0.text = blbl
        bp0.font.name = FONT_CN
        bp0.font.size = Pt(10)
        bp0.font.color.rgb = SKY
        bp1 = btf.add_paragraph()
        bp1.text = bval
        bp1.font.name = FONT_CN
        bp1.font.size = Pt(13.5)
        bp1.font.bold = True
        bp1.font.color.rgb = WHITE

    _notes(s1, "封面页：介绍本课题基于 Chen 等人 2018 年 IEEE JSTQE 论文，围绕双电荷层 InGaAs/InAlAs APD 开展 Silvaco ATLAS 仿真复现，并总结当前基线进展与新版物理模型升级方案。")

    # ==========================================================================
    # SLIDE 2: Report Roadmap & Course 4 Dimensions
    # ==========================================================================
    s2 = prs.slides.add_slide(blank)
    _header_footer(s2, "总览框架", "汇报脉络与课程四大核心考核维度",
                   "严格对照课程指导书“Recovery（复现）”定位：涵盖外延控场、台面边缘场、DC/AC 特性及优化闭环", 2)

    pillars = [
        ("① 物理与外延建模", "双电荷层 + 渐变层",
         ["1310 nm 顶部入光 SACM 架构", "InGaAs 吸收 + InAlAs 倍增", "Vurgaftman 能带偏移对齐", "30 nm InAlGaAs 消除势垒"], BLUE),
        ("② 台面与边缘电场", "A / B / C 对比复现",
         ["A：双台面刻穿 UCL（30/45 μm）", "B：浅刻蚀对照组（827 kV/cm）", "C：三台面阶梯刻蚀（30/45/65）", "A/C 边缘场有效降约 160 kV/cm"], TEAL),
        ("③ 光电与暗态基线", "实测对标与缺口定位",
         ["一次响应度 0.587 A/W 精准吻合", "−16 V 增益偏差约 34% 待标定", "暗电流 0.125 nA vs 实测 200 nA", "20 μW 频响 0.39/0.47 GHz 瓶颈"], CORAL),
        ("④ 占位与新版闭环", "apd_sim 全物理脚本",
         ["已写就 01–08 独立纯数字脚本", "补齐 TAT / BBT / 侧壁复合", "原生 Selberherr + 50 Ω 负载", "运行后一键自动替换全套占位图"], NAVY),
    ]
    for i, (pt, ps, pbuls, pcol) in enumerate(pillars):
        _card(s2, 0.55 + i * 3.10, 1.18, 2.93, 3.25, f"{pt}\n[{ps}]", pbuls, accent=pcol, title_pt=12.5, body_pt=10.2)

    _table(
        s2, 0.55, 4.65, 12.23, 2.25,
        ["课程考核维度", "对应论文图表", "当前基线状态", "新版升级脚本（apd_sim/）", "本汇报页码"],
        [
            ["能带与纵向物理", "机理校验", "⏳ 暂缺（已设置标准占位）", "01_struct_A.in + 05b_A_photo_imp.in", "P3, P8"],
            ["A/B/C 台面与边缘场", "Fig. 1–3", "✅ 倍增层趋势一致；C 吸收层待调", "01–03_struct_A/B/C.in（网格加密）", "P5–P7"],
            ["1310 nm 响应度与增益", "Fig. 5–6", "⚠️ 一次响应吻合；−16 V 偏高 34%", "05a/05b（原生 InAlAs Impact Selb）", "P9–P10"],
            ["暗电流与 3 dB 带宽", "Fig. 4–6, 9", "⚠️ 缺隧穿/侧壁/渐变层/50 Ω 负载", "04a–04c, 06, 07 消融, 08 C–V", "P11–P14"],
        ],
        col_widths=[2.3, 1.5, 3.1, 3.83, 1.5], font_pt=9.8
    )
    _notes(s2, "说明整份汇报的 4 个部分以及每项指标在当前基线中的完成度、差距位置和对应的新版可执行脚本。")

    # ==========================================================================
    # SLIDE 3: Dual-Charge-Layer Physics Mechanism
    # ==========================================================================
    s3 = prs.slides.add_slide(blank)
    _header_footer(s3, "器件物理", "双电荷层（UCL + LCL）高斯控场与边缘降场机理",
                   "利用上下两层 p 型电荷层阶梯抬升电场，并通过台面选择性刻蚀实现中心强场不变、边缘显著降场", 3, WHITE)

    _add_img_fit(s3, os.path.join(ASSET_DIR, "phy_fig1_dual_charge_mechanism.png"), 0.55, 1.15, 7.65, 5.55)

    _card(s3, 8.40, 1.18, 4.38, 1.72, "1. 高斯定律阶梯控场公式",
          ["穿过厚度 d、掺杂 Na 的 p 型电荷层，纵向电场抬升 ΔE = q·Na·d / ε。",
           "LCL（1.35×10¹⁸）与 UCL（5×10¹⁷）共同把 88 nm 倍增区锁定在 >830 kV/cm。"],
          accent=BLUE, title_pt=12.5, body_pt=10.2)
    _card(s3, 8.40, 3.05, 4.38, 1.78, "2. 吸收层安全漂移区保护",
          ["双电荷层将绝大部分压降限制在 InAlAs 倍增区，使 InGaAs 吸收层仅维持 ~50–70 kV/cm 漂移场。",
           "既保证光生载流子饱和速度漂移，又抑制窄带隙 InGaAs 的带间隧穿。"],
          accent=TEAL, title_pt=12.5, body_pt=10.2)
    _card(s3, 8.40, 4.98, 4.38, 1.85, "3. 台面刻蚀切断 UCL 抑制边缘击穿",
          ["结构 A 与 C 在外台面处刻蚀穿过 UCL，边缘区少了一级电场台阶，倍增层边缘场直降约 200 kV/cm。",
           "结构 B 浅刻蚀未切断 UCL，导致外边缘仍维持高场，易发生边缘提前击穿。"],
          accent=CORAL, bg=WARN_BG, title_pt=12.5, body_pt=10.2)
    _notes(s3, "结合一维泊松电场机制示意图，解释为什么需要上/下双电荷层以及 A/C 台面如何利用刻穿 UCL 在不牺牲中心增益的前提下压低边缘场。")

    # ==========================================================================
    # SLIDE 4: Epitaxial Stack, Vurgaftman Parameters & Models
    # ==========================================================================
    s4 = prs.slides.add_slide(blank)
    _header_footer(s4, "模型参数", "外延层结构、Vurgaftman 能带参数与物理模型对照",
                   "三种台面共用外延层（顶入光面由上向下），严格对齐 III-V 族材料异质结参数", 4)

    _table(
        s4, 0.55, 1.15, 7.65, 5.75,
        ["外延层（自顶向下）", "材料", "厚度 (nm)", "掺杂 (cm⁻³)", "物理作用"],
        [
            ["AR 减反/钝化层", "Si₃N₄", "170", "介质 (n=1.95)", "1310 nm 增透与侧壁钝化"],
            ["顶接触帽层（开窗）", "p⁺ InGaAs", "150", "p = 1×10¹⁹", "环形阳极接触（r=12–15 μm）"],
            ["顶窗口层", "p⁺ InP", "500", "p = 2×10¹⁸", "1310 nm 透明窗口"],
            ["渐变掺杂吸收层", "p-InGaAs", "430", "2×10¹⁸ → 1×10¹⁷", "准电场加速电子漂移"],
            ["轻掺杂吸收层", "i-InGaAs", "370", "p = 1×10¹⁵", "耗尽吸光（k=0.123）"],
            ["异质结渐变层（新版）", "InAlGaAs", "30", "p = 1×10¹⁵", "3 步平滑消除 0.52 eV 势垒"],
            ["上电荷层 (UCL)", "p-InAlAs", "30", "p = 5.0×10¹⁷", "A/C 刻蚀切断，降边缘场"],
            ["隔离缓冲层", "i-InAlAs", "60", "p = 1×10¹⁵", "空间隔离与刻蚀容差"],
            ["下电荷层 (LCL)", "p-InAlAs", "30", "p = 1.35×10¹⁸", "锁定中心雪崩高场"],
            ["雪崩倍增层", "i-InAlAs", "88", "n = 1×10¹⁵", "高场碰撞电离核心区"],
            ["n 侧接触与缓冲", "n⁺ InAlAs/InP", "200 / 1000", "n = 2×10¹⁸ / 5×10¹⁸", "低阻阴极与衬底截止"],
        ],
        col_widths=[1.95, 1.15, 0.95, 1.65, 1.95], font_pt=9.3
    )

    _card(s4, 8.40, 1.15, 4.38, 2.75, "Vurgaftman (2001) 关键材料参数",
          ["InGaAs (x=0.47): Eg=0.740 eV, χ=4.50 eV, εr=13.9, n=3.55, k=0.123",
           "InAlAs (x=0.48): Eg=1.450 eV, χ=3.98 eV, εr=12.5, n=3.24, k=0.0",
           "InP: Eg=1.344 eV, χ=4.237 eV, εr=12.6, n=3.20, k=0.0",
           "电子亲和能 χ 决定异质结 ΔEc 与 ΔEv 对齐，直接影响载流子输运与带宽。"],
          accent=BLUE, title_pt=12.5, body_pt=10.0)
    _card(s4, 8.40, 4.08, 4.38, 2.82, "物理模型对比（基线 vs 新版）",
          ["共同基础：ni.fermi, bgn, fldmob (evsatmod=0), srh, auger, 柱对称坐标",
           "基线缺口：未开启隧穿、侧壁复合、碰撞电离与 50 Ω 负载，无渐变过渡层",
           "新版升级：补齐 trap.tunnel (Schenk) + bbt.kane + 侧壁 s=2×10⁴ cm/s",
           "原生雪崩：InAlAs impact selb（88 nm 死区等效参数）+ 50 Ω ss.phot"],
          accent=TEAL, title_pt=12.5, body_pt=10.0)
    _notes(s4, "详细列出 11 层外延结构与关键材料参数；强调电子亲和能对齐及新版脚本补齐的关键物理模型。")

    # ==========================================================================
    # SLIDE 5: A/B/C Mesa Structures & 2D E-Field (slide3_mesa_2d.png)
    # ==========================================================================
    s5 = prs.slides.add_slide(blank)
    _header_footer(s5, "台面结构", "A / B / C 三种台面结构与 −21 V 二维电场分布",
                   "上排为重建外延与台面截面，下排为 ATLAS 求解二维电场分布（横轴为半径，对应论文 30 / 45 / 65 μm 直径）", 5, WHITE)

    _add_img_fit(s5, os.path.join(ASSET_DIR, "slide3_mesa_2d.png"), 0.55, 1.15, 8.35, 5.55)

    _card(s5, 9.10, 1.18, 3.68, 1.72, "结构 A（双台面 · 刻穿 UCL）",
          ["顶台面直径 30 μm，深刻蚀穿过上电荷层（UCL），保留下电荷层延伸至 45 μm。",
           "有效切断外台面高场支撑，压低倍增层边缘场。"],
          accent=BLUE, title_pt=12, body_pt=10.0)
    _card(s5, 9.10, 3.06, 3.68, 1.72, "结构 B（双台面 · 浅刻蚀）",
          ["顶台面刻蚀较浅，上下两层电荷层均延伸至 45 μm 外边缘。",
           "外台面边缘电场几乎无衰减，作为高压边缘击穿对照组。"],
          accent=CORAL, title_pt=12, body_pt=10.0)
    _card(s5, 9.10, 4.94, 3.68, 1.88, "结构 C（三台面 · 阶梯刻蚀）",
          ["30 μm 顶台面单独刻断 InGaAs 吸收层，45 μm 刻穿 UCL，65 μm 终止倍增层。",
           "同时保护吸收层侧壁与倍增层外缘，是综合性能最优构型。"],
          accent=TEAL, title_pt=12, body_pt=10.0)
    _notes(s5, "展示队友从 ATLAS 导出的 A/B/C 二维台面截面与 -21 V 二维电场图，直观对比三者刻蚀台阶差异。")

    # ==========================================================================
    # SLIDE 6: Lateral E-Field Comparison at -21 V (tm_fig1_lateral_efield.png)
    # ==========================================================================
    s6 = prs.slides.add_slide(blank)
    _header_footer(s6, "电场复现", "核心复现（一）：−21 V 下倍增层横向电场切线对比",
                   "沿 88 nm InAlAs 倍增层中点取径向切线（半导体侧原生电场复核，与 Chen 等人图 1–3 一致）", 6)

    _add_img_fit(s6, os.path.join(ASSET_DIR, "tm_fig1_lateral_efield.png"), 0.55, 1.16, 7.30, 5.55)

    # Three KPI pills on top right
    _kpi_pill(s6, 8.05, 1.18, 1.50, 1.25, "结构 A 边缘场", "668", "论文: 618 kV/cm", BLUE)
    _kpi_pill(s6, 9.65, 1.18, 1.50, 1.25, "结构 B 边缘场", "827", "论文: 825 kV/cm", CORAL)
    _kpi_pill(s6, 11.25, 1.18, 1.53, 1.25, "结构 C 边缘场", "668", "论文: 640 kV/cm", TEAL)

    _table(
        s6, 8.05, 2.58, 4.73, 1.92,
        ["结构", "中心场 (kV/cm)", "ATLAS 边缘场", "论文边缘场"],
        [
            ["A (深双台面)", "1083", "668 kV/cm", "618 kV/cm"],
            ["B (浅双台面)", "1083", "827 kV/cm", "825 kV/cm"],
            ["C (三台面)", "1083", "668 kV/cm", "640 kV/cm"],
        ],
        col_widths=[1.35, 1.15, 1.12, 1.11], font_pt=9.3
    )

    _card(s6, 8.05, 4.68, 4.73, 2.15, "复现结论与物理验证",
          ["三种结构中心峰值场均完全重合（1083 kV/cm），证明外延核心倍增条件一致。",
           "A 与 C 边缘场均较 B 降低约 159 kV/cm，验证了刻穿 UCL 抑制边缘雪崩击穿的机理。",
           "ATLAS 与论文结构 B 仅差 2 kV/cm（0.24%），A/C 相对误差在 4–8% 合理范围内。"],
          accent=NAVY, title_pt=12, body_pt=9.8)
    _notes(s6, "定量展示 -21 V 倍增层横向电场：中心场一致，B 边缘场高达 827 kV/cm，而 A 和 C 均成功降至 668 kV/cm。")

    # ==========================================================================
    # SLIDE 7: Structure C Absorber Edge Field Diagnosis + Placeholder
    # ==========================================================================
    s7 = prs.slides.add_slide(blank)
    _header_footer(s7, "电场诊断", "结构 C 吸收层边缘场诊断与校准占位",
                   "三台面第一台阶（r = 15 μm）同时负责释放窄带隙 InGaAs 吸收层边缘电场，避免吸收区隧穿漏电", 7, WHITE)

    _kpi_pill(s7, 0.55, 1.22, 2.75, 1.32, "当前 ATLAS 结构 C 吸收层边缘场", "13.4 kV/cm", "偏低（耗尽压降分配不足）", BLUE)
    _kpi_pill(s7, 3.48, 1.22, 2.75, 1.32, "Chen 等人论文参考值", "~70 kV/cm", "完全耗尽安全漂移场", CORAL)

    _card(s7, 0.55, 2.74, 5.68, 4.10, "偏差物理根因与调参方向",
          ["当前差距：结构 C 吸收层边缘场为 13.4 kV/cm，低于论文标注的约 70 kV/cm。",
           "物理根因：上电荷层（UCL）有效掺杂剂量 N_a1·d_1 偏高时，会吸收过多电力线，导致压降几乎全留在 InAlAs 倍增区，InGaAs 吸收层边缘尚未充分耗尽。",
           "新版校准方案（03_struct_C.in）：",
           "1. 调整 UCL 掺杂（初始设定 5.0×10¹⁷ cm⁻³，在 4.5–6.0×10¹⁷ 区间扫描）并匹配 200 nm n⁺ InAlAs 掺杂。",
           "2. 在第一台面侧壁（r = 15.0 μm）及 y = 1.265 μm 处将横向网格加密至 50 nm，消除边界插值误差。"],
          accent=CORAL, bg=WARN_BG, title_pt=13, body_pt=10.5)

    _placeholder_box(
        s7, 6.45, 1.22, 6.33, 5.62,
        "【待补全曲线占位 · 对应脚本 03_struct_C.in (C_21V.str) / 09_deckbuild_extract.in】",
        "结构 C 吸收层横向电场切线图（y = 1.265 μm, −21 V）",
        ["运行 apd_sim/03_struct_C.in 后，由 analyze_and_plot.py 自动提取半导体侧（排除 Si₃N₄ 钝化层）横向电场并生成 fig02_lateral_efield.png (b) 子图。",
         "目标展示内容：",
         "1. r = 0 → 15 μm 区间内吸收层电场分布曲线，验证吸收层全耗尽状态；",
         "2. r = 15.0 μm 顶台面侧壁处电场接近论文 ~70 kV/cm（目标区间 55–85 kV/cm）；",
         "3. 验证 r > 15 μm 刻蚀掉吸收层后，侧壁电场不向倍增层外缘集中。",
         "→ 若队友跑完 03_struct_C.in 后吸收层边缘场偏高或偏低，只需微调第 71 行 UCL accept 浓度重跑即可。"],
        accent=TEAL
    )
    _notes(s7, "专项说明结构 C 吸收层边缘场 13.4 vs 70 kV/cm 的诊断原因与新版 03_struct_C.in 中的校准占位。")

    # ==========================================================================
    # SLIDE 8: PLACEHOLDER - Band Diagram, Vertical E-Field & Carriers
    # ==========================================================================
    s8 = prs.slides.add_slide(blank)
    _header_footer(s8, "能带与载流子", "【待补全占位】能带结构、纵向电场与载流子分布",
                   "补齐课程指导书第 4 页明确要求的四大底层物理图像（由新版 01_struct_A.in 与 05b_A_photo_imp.in 输出）", 8)

    _placeholder_box(
        s8, 0.55, 1.20, 5.95, 4.82,
        "【数据占位 A · 待 01_struct_A.in 输出 A_0V.str / A_16V.str / A_21V.str】",
        "结构 A 轴向能带图 & 纵向电场分布（r = 0.5 μm）",
        ["（a）平衡态 (0 V) 与工作态 (−21 V) 能带图 Ec / Ev / EFn / EFp：",
         "   • 验证 InP / InGaAs / InAlGaAs / InAlAs 异质结 Vurgaftman 能带偏移；",
         "   • 直观对比 30 nm 3 步 InAlGaAs 渐变层消除导带 0.52 eV 电子势垒的效果。",
         "（b）−16 V 与 −21 V 纵向电场剖面 E(y)：",
         "   • 清晰展示 UCL + LCL 两级阶梯电场抬升；",
         "   • 确认 88 nm 倍增层均匀强场与吸收层安全漂移场。"],
        accent=BLUE
    )

    _placeholder_box(
        s8, 6.80, 1.20, 5.98, 4.82,
        "【数据占位 B · 待 05b_A_photo_imp.in 输出 A_photo_21V.str】",
        "载流子浓度 & 光生/雪崩/隧穿产生率纵向分布",
        ["（c）−21 V 暗态 vs 1310 nm 光照电子/空穴浓度 n(y), p(y)：",
         "   • 检验 800 nm InGaAs 吸收区完全耗尽情况；",
         "   • 检查异质结界面处是否存在电子滞留峰值。",
         "（d）产生与复合速率纵向分布（log 坐标）：",
         "   • 光生载流子率 Photogen 随深度按 α ≈ 1.18×10⁴ cm⁻¹ 衰减；",
         "   • 碰撞电离产生率 Impact Gen 精确局域于 88 nm 倍增层内；",
         "   • 带间隧穿率 U_BBT 与陷阱辅助隧穿 U_TRAP 分布定位。"],
        accent=TEAL
    )

    _card(s8, 0.55, 6.16, 12.23, 0.80, "自动化生成说明：待队友跑完 apd_sim/run_all.bat 后自动替换本页",
          ["上述两套四联物理图已预先写入 apd_sim/analyze_and_plot.py（生成 figures/fig03_band_and_vertical.png），运行完毕即可直接替换本页占位框。"],
          accent=NAVY, bg=CARD_BG, title_pt=11, body_pt=9.8)
    _notes(s8, "课程指导书特别强调能带结构、电场分布和载流子分布，当前基线未输出该组图，本页给出标准化的双栏占位及对应输出字段。")

    # ==========================================================================
    # SLIDE 9: 1310 nm Primary Responsivity & Punch-Through (tm_fig2_primary_resp.png)
    # ==========================================================================
    s9 = prs.slides.add_slide(blank)
    _header_footer(s9, "光电响应", "核心复现（二）：1310 nm 一次响应度与穿通特性",
                   "左图：无雪崩一次响应随偏压穿通曲线；右图：−21 V 响应度校准对照（Chen 等人图 5–6）", 9, WHITE)

    _add_img_fit(s9, os.path.join(ASSET_DIR, "tm_fig2_primary_resp.png"), 0.55, 1.18, 7.65, 5.55)

    _table(
        s9, 8.40, 1.22, 4.38, 2.45,
        ["条件（1310 nm, −21 V）", "响应度 (A/W)"],
        [
            ["无雪崩 ATLAS 一次响应 R₀", "0.587"],
            ["独立死区模型估算", "5.32"],
            ["实测增益 5.8 校准", "3.40"],
            ["Chen 等人论文实测", "约 3.4"],
        ],
        col_widths=[2.68, 1.70], font_pt=10.2
    )

    _card(s9, 8.40, 3.88, 4.38, 2.95, "一次响应度物理分析",
          ["穿通前（|V| < 10 V）：吸收层未全耗尽，异质结界面阻挡使光电流接近零。",
           "穿通后（|V| ≥ 11 V）：光生载流子高效收集，一次响应度稳定在 0.587 A/W（对应外量子效率约 55.6%），与文献单位增益基准 ~0.58 A/W 高度吻合。",
           "若直接乘以论文 −21 V 实测增益 5.8，得到 3.40 A/W，验证了 1310 nm 光吸收参数 k=0.123 的准确性。"],
          accent=TEAL, title_pt=12.5, body_pt=10.0)
    _notes(s9, "展示 1310 nm 一次光响应度 0.587 A/W 与穿通特性，说明光学吸收建模准确。")

    # ==========================================================================
    # SLIDE 10: Avalanche Gain Diagnosis + Native Impact Placeholder
    # ==========================================================================
    s10 = prs.slides.add_slide(blank)
    _header_footer(s10, "雪崩增益", "雪崩增益留出验证偏差分析与原生碰撞电离占位",
                   "对比独立死区估算模型在 −16 V 留出验证点的 34% 偏差，提出 ATLAS 原生 Selberherr 联合拟合方案", 10)

    _kpi_pill(s10, 0.55, 1.22, 2.75, 1.32, "−16 V 独立估算增益", "3.36", "较实测偏高约 +34%", CORAL)
    _kpi_pill(s10, 3.48, 1.22, 2.75, 1.32, "−16 V 论文实测增益", "2.50", "−21 V 实测基准为 5.80", TEAL)

    _card(s10, 0.55, 2.74, 5.68, 4.10, "为何独立死区估算会在 −16 V 偏高？",
          ["1. 物理耦合缺失：当前采用“无雪崩 ATLAS 电场 + 外置一维死区公式”做后处理，未能反映载流子注入与空间电荷对倍增区电场的反馈。",
           "2. 非均匀场近似误差：台面径向边缘电场与中心电场不同，一维中心点估算会系统性高估中偏压下的等效增益。",
           "3. 新版改进方案（05b_A_photo_imp.in）：",
           "   • 在 ATLAS 内原生开启 impact material=InAlAs selb，采用 88 nm 死区等效电离系数（an1=4.17e6, bn1=2.75e6, ap1=2.65e6, bp1=3.55e6）。",
           "   • 同步扣除暗电流，直接计算 M(V) = (I_photo − I_dark) / I_unity。"],
          accent=BLUE, title_pt=12.5, body_pt=10.3)

    _placeholder_box(
        s10, 6.45, 1.22, 6.33, 5.62,
        "【待补全曲线占位 · 对应脚本 05a_A_photo_noimp.in & 05b_A_photo_imp.in】",
        "ATLAS 原生雪崩增益曲线 M(V) 与响应度 R(V)（0 → −24 V）",
        ["运行 05a 与 05b 后，由 analyze_and_plot.py 自动生成 figures/fig05_photo_gain.png 替换本占位框。",
         "曲线预期特征与验收基准：",
         "• 穿通电压 Vpt ≈ 8–9.5 V，单位增益一次响应 R₀ ≈ 0.58 A/W；",
         "• −16 V 工作点：M ≈ 2.5（±10%，响应度约 1.45 A/W）；",
         "• −21 V 工作点：M ≈ 5.8（±10%，响应度约 3.40 A/W）；",
         "• 雪崩击穿电压 Vbr ≈ 23.0–24.5 V，与论文双电压点及击穿电压同时对齐。"],
        accent=CORAL
    )
    _notes(s10, "深入剖析 -16 V 留出验证偏高 34% 的物理原因，并给出新版原生 Selberherr 双电压点校准占位。")

    # ==========================================================================
    # SLIDE 11: Dark Current I-V Baseline & 3-Order Gap (tm_fig3_dark_iv.png)
    # ==========================================================================
    s11 = prs.slides.add_slide(blank)
    _header_footer(s11, "暗电流分析", "核心复现（三）：暗电流 I–V 基线与三数量级缺口诊断",
                   "当前基线仅启用 SRH 与 Auger 体复合（未标定隧穿与侧壁漏电），结构 A 在 −21 V 显著低于实测", 11, WHITE)

    _add_img_fit(s11, os.path.join(ASSET_DIR, "tm_fig3_dark_iv.png"), 0.55, 1.18, 7.50, 5.55)

    _kpi_pill(s11, 8.25, 1.22, 2.18, 1.28, "ATLAS 基线 @ −21 V", "0.125 nA", "×5.8 增益后约 0.73 nA", BLUE)
    _kpi_pill(s11, 10.60, 1.22, 2.18, 1.28, "论文实测 @ −21 V", "~200 nA", "差距约 3 个数量级", CORAL)

    _card(s11, 8.25, 2.68, 4.53, 4.15, "基线现象解读与缺失物理机制",
          ["B 早穿通特征：由于结构 B 浅刻蚀保留完整双电荷层，在 8–10 V 即出现明显的表面/暗态抬升，与结构 A/C 区分明显。",
           "为何在 −21 V 比实测低约 1600 倍？",
           "1. 缺少带间隧穿（BBT）：88 nm 倍增区电场高达 ~850–1080 kV/cm，且窄带隙 InGaAs 界面场强敏感，忽略 BBT 会丢失高场指数级漏电。",
           "2. 缺少陷阱辅助隧穿（TAT）：强场下深能级陷阱通过声子辅助隧穿显著放大 SRH 产生率。",
           "3. 缺少刻蚀侧壁复合：干法/湿法刻蚀台面侧壁引入大量界面态，是小直径台面暗电流主要来源之一。"],
          accent=CORAL, bg=WARN_BG, title_pt=12.5, body_pt=10.0)
    _notes(s11, "用大图清晰对比基线暗电流 0.125 nA 与论文 200 nA 的三数量级差距，并拆解缺失的三类高场/界面漏电物理机制。")

    # ==========================================================================
    # SLIDE 12: Dark Current 4-Mechanism Pipeline & Dual Placeholder
    # ==========================================================================
    s12 = prs.slides.add_slide(blank)
    _header_footer(s12, "漏电校准", "暗电流漏电机理拆解方案与击穿复核占位",
                   "新版脚本 04a–04c 与 01–03 采用逐级叠加物理开关方式，定量分离体复合、隧穿、侧壁与雪崩贡献", 12)

    # Top 4-stage horizontal cascade cards
    stages = [
        ("① 体复合基线", "04a_A_dark_srh.in", ["SRH + Auger 体复合", "基线仅 ~0.1 nA 量级"], MUTED),
        ("② + 强场隧穿", "04b_A_dark_tun.in", ["叠加 TRAP.TUNNEL 陷阱隧穿", "叠加 BBT.KANE 强场带间隧穿"], BLUE),
        ("③ + 侧壁漏电", "04c_A_dark_noimp.in", ["叠加 interface s=2e4 cm/s", "还原台面侧壁界面态漏电"], TEAL),
        ("④ + 雪崩倍增", "01–03_struct_A/B/C.in", ["开启 InAlAs IMPACT SELB", "目标 −21 V 暗电流约 200 nA"], CORAL),
    ]
    for i, (st, sf, sbullets, scol) in enumerate(stages):
        sx = 0.55 + i * 3.12
        _card(s12, sx, 1.18, 2.86, 1.48, f"{st}  ({sf})", sbullets, accent=scol, title_pt=11, body_pt=9.6)

    _placeholder_box(
        s12, 0.55, 2.84, 5.95, 4.05,
        "【待补全曲线 1 · 01_struct_A.in / 02_struct_B.in / 03_struct_C.in】",
        "A / B / C 三结构完整暗电流 I–V 与击穿对比",
        ["跑批后生成 figures/fig04_dark_iv.png (a) 子图，重点检验：",
         "• 结构 A 在 −21 V 附近达到 ~150–250 nA（对齐 Chen et al. ~200 nA）；",
         "• 结构 B 因 825 kV/cm 高边缘场率先发生边缘雪崩击穿，Vbr 明显低于 A/C；",
         "• 结构 A 与 C 击穿电压 Vbr ≈ 23.0–24.5 V。"],
        accent=CORAL
    )

    _placeholder_box(
        s12, 6.80, 2.84, 5.98, 4.05,
        "【待补全曲线 2 · 04a / 04b / 04c_A_dark_*.in】",
        "结构 A 暗电流四大物理机制逐级拆解曲线",
        ["跑批后生成 figures/fig04_dark_iv.png (b) 子图，同图叠加 4 条曲线：",
         "1. 仅 SRH + Auger 基线（解释原汇报 0.125 nA 由来）；",
         "2. 叠加 TAT + BBT 隧穿（定位高场隧穿起跳电压）；",
         "3. 叠加台面侧壁表面复合（定位中偏压漏电平台）；",
         "4. 完整物理模型含雪崩（直接对标论文实测暗电流）。"],
        accent=BLUE
    )
    _notes(s12, "展示新版脚本如何把暗电流拆成 4 个独立文件逐级验证，避免盲目调参。")

    # ==========================================================================
    # SLIDE 13: Small-Signal AC Frequency Response Baseline (tm_fig4_ac_bw.png)
    # ==========================================================================
    s13 = prs.slides.add_slide(blank)
    _header_footer(s13, "高频特性", "核心复现（四）：1310 nm 小信号频率响应与带宽现状",
                   "100 MHz 归一化小信号扫频（12.6 nW 与 20 μW）：当前基线未计入雪崩与外部电路，需进一步复核", 13, WHITE)

    _add_img_fit(s13, os.path.join(ASSET_DIR, "tm_fig4_ac_bw.png"), 0.55, 1.18, 8.05, 5.55)

    _table(
        s13, 8.78, 1.22, 4.00, 2.25,
        ["偏压 (20 μW)", "当前基线", "简化估算", "论文实测"],
        [
            ["−16 V", "0.39 GHz", "—", "约 22.5 GHz"],
            ["−21 V", "0.47 GHz", "11.1 GHz", "约 15.0 GHz"],
        ],
        col_widths=[1.00, 0.96, 0.96, 1.08], font_pt=9.5
    )

    _card(s13, 8.78, 3.66, 4.00, 3.16, "基线现象与关键异常诊断",
          ["低频早期滚降（<1 GHz）：12.6 nW 与 20 μW 均在 0.39–0.47 GHz 处即跌破 −3 dB，随后在 1–20 GHz 出现平台再二次滚降。",
           "典型异质结载流子堆积特征：低频滚降平台正对应电子被 InGaAs/InAlAs 导带尖峰阻挡的慢释放时间常数。",
           "光功率空间电荷效应：−16 V 下 20 μW 平台比 12.6 nW 低约 3 dB，反映高光功率下未完全耗尽区的空间电荷屏蔽；−21 V 时趋于重合。"],
          accent=CORAL, bg=WARN_BG, title_pt=12, body_pt=9.8)
    _notes(s13, "分析同学已有 20 uW 重跑频响在 0.39 / 0.47 GHz 跌破 -3 dB 后出现平台的物理原因：正是 InGaAs/InAlAs 突变势垒的典型特征。")

    # ==========================================================================
    # SLIDE 14: Heterojunction Grading Diagram + AC/CV Placeholders
    # ==========================================================================
    s14 = prs.slides.add_slide(blank)
    _header_footer(s14, "带宽优化", "0.4 GHz 带宽瓶颈机理与 InAlGaAs 渐变层优化占位",
                   "揭示突变结 0.52 eV 电子势垒如何压垮高频响应，并给出 50 Ω 负载 + 雪崩 + C–V 提取双占位", 14)

    _add_img_fit(s14, os.path.join(ASSET_DIR, "phy_fig2_heterojunction_grading.png"), 0.55, 1.18, 7.65, 5.55)

    _placeholder_box(
        s14, 8.38, 1.18, 4.40, 3.15,
        "【待补全曲线 1 · 06_A_ac_bandwidth.in & 07 消融】",
        "50 Ω 负载 + 渐变层频响与异质结消融对照",
        ["• 06：插入 30 nm 3 步 InAlGaAs 渐变层 + contact resistance=50 Ω + 原生雪崩，直接扫描 0.1–100 GHz，对标 −16 V (~22.5 GHz) 与 −21 V (~15 GHz)。",
         "• 07：仅去除 InAlGaAs 渐变层形成突变结对照，定量验证 0.52 eV 势垒导致的 <1 GHz 带宽坍塌。"],
        accent=TEAL
    )

    _placeholder_box(
        s14, 8.38, 4.48, 4.40, 2.35,
        "【待补全数据 2 · 08_A_cv.in】",
        "1 MHz 小信号 C–V 结电容提取与 RC 带宽极限",
        ["• 0 → −21 V 提取器件结电容 Cj(V)（fF 量级）；",
         "• 结合 50 Ω 负载核算 f_RC = 1 / (2π·R_L·Cj)，分离渡越时间、RC 常数与雪崩建立时间贡献。"],
        accent=BLUE
    )
    _notes(s14, "用左右对照示意图阐明 InAlGaAs 渐变层消除 0.52 eV 势垒的机理，并说明 06/07/08 三个高频与电容脚本的占位。")

    # ==========================================================================
    # SLIDE 15: Comprehensive Master Scorecard
    # ==========================================================================
    s15 = prs.slides.add_slide(blank)
    _header_footer(s15, "汇总矩阵", "全指标复现总览与新版工程闭环对照表",
                   "明确区分“已精准复现”“趋势一致待校准”与“新版已建脚本待跑批”三类状态", 15, WHITE)

    _table(
        s15, 0.55, 1.10, 12.23, 4.75,
        ["性能维度", "考核指标", "Chen 等人文献", "当前基线结果", "当前状态", "新版闭环脚本与校准策略"],
        [
            ["台面边缘场", "结构 A (−21 V)", "618 kV/cm", "668 kV/cm (+8.1%)", "✅ 趋势吻合", "01_struct_A.in（50 nm 侧壁加密网格）"],
            ["台面边缘场", "结构 B (−21 V)", "825 kV/cm", "827 kV/cm (+0.2%)", "✅ 精准复现", "02_struct_B.in（浅刻蚀对照验证）"],
            ["台面边缘场", "结构 C (−21 V)", "640 kV/cm", "668 kV/cm (+4.4%)", "✅ 趋势吻合", "03_struct_C.in（三台面 30/45/65 μm）"],
            ["吸收层边缘场", "结构 C (y=1.265)", "约 70 kV/cm", "13.4 kV/cm", "⚠️ 需校准", "03_struct_C.in 调节 UCL 掺杂剂量"],
            ["一次响应度", "1310 nm R₀", "约 0.58 A/W", "0.587 A/W (+1.2%)", "✅ 精准复现", "05a_A_photo_noimp.in（k=0.123）"],
            ["雪崩增益", "−16 V / −21 V", "2.5 / 5.8", "3.36 (+34%) / 5.8*", "⚠️ 需原生求解", "05b_A_photo_imp.in 原生 Selberherr 拟合"],
            ["暗电流 I–V", "结构 A @ −21 V", "约 200 nA", "0.125 nA (低 ~3 数量级)", "⏳ 缺漏电模型", "04a–04c 补齐 TAT + BBT + 侧壁复合"],
            ["3 dB 带宽", "−16 V / −21 V", "22.5 / 15.0 GHz", "0.39 / 0.47 GHz (基线)", "⏳ 缺渐变/负载", "06/07（InAlGaAs + 50 Ω + 雪崩）+ 08 C–V"],
        ],
        col_widths=[1.45, 1.70, 1.55, 2.05, 1.55, 3.93], font_pt=9.0
    )

    _card(s15, 0.55, 6.36, 12.23, 0.58, "说明：*基线中 −21 V 响应度 3.40 A/W 系乘以实测增益 5.8 得到；−21 V 简化带宽经增益校准估算为 11.1 GHz。",
          [], accent=NAVY, bg=CARD_BG, title_pt=10.2)
    _notes(s15, "全景总表梳理 8 项关键指标的实测值、基线值、完成状态以及对应的 apd_sim 脚本。")

    # ==========================================================================
    # SLIDE 16: Closing — Verified New Geometry & Teammate Execution Plan
    # ==========================================================================
    s16 = prs.slides.add_slide(blank)
    _set_bg(s16, NAVY)

    top_b = s16.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    top_b.fill.solid()
    top_b.fill.fore_color.rgb = TEAL
    top_b.line.fill.background()

    ht = s16.shapes.add_textbox(Inches(0.55), Inches(0.22), Inches(12.2), Inches(0.42))
    hp = ht.text_frame.paragraphs[0]
    hp.text = "新版全物理工程已就绪与后续闭环路线"
    hp.font.name = FONT_CN
    hp.font.size = Pt(23)
    hp.font.bold = True
    hp.font.color.rgb = WHITE

    hs = s16.shapes.add_textbox(Inches(0.55), Inches(0.64), Inches(12.2), Inches(0.28))
    hsp = hs.text_frame.paragraphs[0]
    hsp.text = "左侧为新版 apd_sim/01–03 台面剖面零重叠校验图（已通过几何校验）；右侧为交付队友执行与一键定稿流程"
    hsp.font.name = FONT_CN
    hsp.font.size = Pt(11)
    hsp.font.color.rgb = SKY

    # White backing card behind fig00_epitaxy_mesa_schematics.png for crisp contrast
    wcard = s16.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.05), Inches(8.15), Inches(3.15))
    wcard.adjustments[0] = 0.03
    wcard.fill.solid()
    wcard.fill.fore_color.rgb = WHITE
    wcard.line.fill.background()
    _add_img_fit(s16, os.path.join(SIM_FIG_DIR, "fig00_epitaxy_mesa_schematics.png"), 0.65, 1.12, 7.95, 3.00)

    _card(s16, 0.55, 4.35, 8.15, 2.50, "已通过校验的新版独立工程清单（apd_sim/）",
          ["01_struct_A.in / 02_struct_B.in / 03_struct_C.in：纯数字坐标 + 零重叠区域 + 暗态击穿 I–V",
           "04a_A_dark_srh.in / 04b_A_dark_tun.in / 04c_A_dark_noimp.in：暗电流 4 机制拆解",
           "05a_A_photo_noimp.in / 05b_A_photo_imp.in：1310 nm 光响应与原生 Selberherr 雪崩",
           "06_A_ac_bandwidth.in / 07_A_ac_abrupt_ablation.in / 08_A_cv.in：50 Ω 频响、消融与 C–V",
           "parse_silvaco.py + analyze_and_plot.py + run_all.bat：一键批跑、校验出图并生成定稿 PPT"],
          accent=BLUE, bg=NAVY_CARD, title_color=SKY, body_color=WHITE, title_pt=12.5, body_pt=10.0)

    _card(s16, 8.95, 1.05, 3.83, 5.80, "三步完成最终定稿",
          ["① 队友运行 ATLAS\n在有有效 Silvaco 授权的电脑双击 apd_sim/run_all.bat（或在 DeckBuild 中顺序跑 01–08），约 3–10 分钟生成全部 .str/.log。",
           "② 自动校核与微调\n运行 python analyze_and_plot.py 自动提取全部指标与 6 张高清对比图，对照 verification_summary.json 微调电荷层/隧穿参数。",
           "③ 替换占位最终汇报\n将真实 fig01–fig06 替换本汇报第 7、8、10、12、14 页占位框，完成最终全数据版汇报。"],
          accent=TEAL, bg=NAVY_CARD, title_color=WHITE, body_color=RGBColor(0xE2, 0xE8, 0xF0),
          title_pt=13.5, body_pt=10.5)

    ft16 = s16.shapes.add_textbox(Inches(0.55), Inches(7.08), Inches(11.0), Inches(0.28))
    fp16 = ft16.text_frame.paragraphs[0]
    fp16.text = "文献：Y.-H. Chen et al., IEEE JSTQE, Vol. 24, No. 2, Art. 3800208, 2018  |  DOI: 10.1109/JSTQE.2017.2731938"
    fp16.font.name = FONT_CN
    fp16.font.size = Pt(9)
    fp16.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    pg16 = s16.shapes.add_textbox(Inches(11.9), Inches(7.08), Inches(0.88), Inches(0.28))
    pgp16 = pg16.text_frame.paragraphs[0]
    pgp16.alignment = PP_ALIGN.RIGHT
    pgp16.text = f"16 / {TOTAL_SLIDES}"
    pgp16.font.name = FONT_CN
    pgp16.font.size = Pt(9.5)
    pgp16.font.bold = True
    pgp16.font.color.rgb = WHITE

    _notes(s16, "总结全套 apd_sim 独立工程与三步执行闭环，等待队友在有正版授权的 Silvaco 环境中跑批返回数据后替换占位定稿。")

    prs.save(OUT_PPTX)
    print(f"Successfully built {TOTAL_SLIDES}-slide presentation: {OUT_PPTX}")
    return OUT_PPTX


if __name__ == "__main__":
    build_all()
