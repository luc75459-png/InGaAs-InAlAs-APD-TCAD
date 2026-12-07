"""
extract_teammate_plots.py
Extracts embedded image and exact XML chart series from docs/InAlAs APD 仿真.pptx
and renders publication-grade 300 DPI figures in slides/assets/ for Google Slides.
"""

from __future__ import annotations

import os
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX_PATH = os.path.join(ROOT_DIR, "docs", "InAlAs APD 仿真.pptx")
ASSET_DIR = os.path.join(ROOT_DIR, "slides", "assets")
os.makedirs(ASSET_DIR, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

NS = {
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}

NAVY = "#0F2942"
BLUE = "#1E6B9B"
CORAL = "#D94F3D"
TEAL = "#0D9488"
SLATE = "#64748B"


def read_chart_series(z: zipfile.ZipFile, chart_path: str) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    root = ET.fromstring(z.read(chart_path))
    out: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    for ser in root.findall(".//c:ser", NS):
        name = "".join(v.text or "" for v in ser.findall(".//c:tx//c:v", NS)).strip()
        xs = [float(v.text) for v in ser.findall(".//c:xVal//c:v", NS) if v.text]
        ys = [float(v.text) for v in ser.findall(".//c:yVal//c:v", NS) if v.text]
        if not xs:
            xs = [float(v.text) for v in ser.findall(".//c:cat//c:v", NS) if v.text]
            ys = [float(v.text) for v in ser.findall(".//c:val//c:v", NS) if v.text]
        out[name] = (np.asarray(xs, dtype=float), np.asarray(ys, dtype=float))
    return out


def main() -> None:
    with zipfile.ZipFile(PPTX_PATH, "r") as z:
        # 1. Extract Slide 3 mesa + 2D E-field image
        img_out = os.path.join(ASSET_DIR, "slide3_mesa_2d.png")
        with open(img_out, "wb") as fh:
            fh.write(z.read("ppt/media/image.png"))
        print("Extracted:", img_out)

        c1 = read_chart_series(z, "ppt/slides/charts/chart1.xml")
        c2 = read_chart_series(z, "ppt/slides/charts/chart2.xml")
        c3 = read_chart_series(z, "ppt/slides/charts/chart3.xml")
        c4 = read_chart_series(z, "ppt/slides/charts/chart4.xml")
        c5 = read_chart_series(z, "ppt/slides/charts/chart5.xml")

    # ------------------------------------------------------------------
    # Fig 1: Lateral Electric Field at -21 V (chart1.xml)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7.0, 4.5), constrained_layout=True)
    styles = {"A": (BLUE, "-", 2.4), "B": (CORAL, "-", 2.4), "C": (TEAL, "--", 2.4)}
    for k in ("A", "B", "C"):
        x, y = c1[k]
        col, ls, lw = styles[k]
        ax.plot(x, y, color=col, linestyle=ls, linewidth=lw, label=f"ATLAS 结构 {k}")

    # Paper edge field diamond markers
    ax.scatter([22.5, 22.5, 32.5], [618, 825, 640], color=[BLUE, CORAL, TEAL],
               marker="D", s=70, edgecolor="black", zorder=6, label="论文标注边缘场 (Chen 2018)")
    ax.annotate("B 边缘场高\nATLAS: 827 / 论文: 825", xy=(22.5, 826), xytext=(10.2, 872),
                fontsize=8.8, color=CORAL, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.2))
    ax.annotate("A 边缘降场\nATLAS: 668 / 论文: 618", xy=(22.5, 658), xytext=(11.5, 595),
                fontsize=8.8, color=BLUE, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.2))
    ax.annotate("C 三台面降场\nATLAS: 668 / 论文: 640", xy=(32.5, 659), xytext=(24.5, 595),
                fontsize=8.8, color=TEAL, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2))

    ax.set_xlabel("径向半径 r (μm)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_ylabel("倍增层中点电场强度 (kV/cm)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_title("−21 V 下 88 nm 倍增层横向电场切线对比", fontsize=12, fontweight="bold", color=NAVY)
    ax.set_xlim(0, 35.5)
    ax.set_ylim(540, 1130)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", fontsize=9, frameon=True)
    p1 = os.path.join(ASSET_DIR, "tm_fig1_lateral_efield.png")
    fig.savefig(p1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", p1)

    # ------------------------------------------------------------------
    # Fig 2: 1310 nm Primary Responsivity & -21 V Comparison (chart2.xml)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 4.5), constrained_layout=True,
                                   gridspec_kw={"width_ratios": [1.15, 1.0]})
    vx, ry = c2["ATLAS 一次响应"]
    ax1.plot(vx, ry, color=BLUE, linewidth=2.4, marker="o", markersize=3.5, label="ATLAS 一次响应 (无雪崩)")
    ax1.axhline(0.587, color=TEAL, linestyle="--", linewidth=1.3, label="饱和值 0.587 A/W")
    ax1.annotate("饱和 0.587 A/W", xy=(13.5, 0.587), xytext=(11.9, 0.41),
                 fontsize=8.8, color=TEAL, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.1))
    ax1.set_xlabel("反偏幅值 |V| (V)", fontsize=10, fontweight="bold", color=NAVY)
    ax1.set_ylabel("一次响应度 (A/W)", fontsize=10, fontweight="bold", color=NAVY)
    ax1.set_title("(a) 1310 nm 一次响应扫压", fontsize=11, fontweight="bold", color=NAVY)
    ax1.set_xlim(7.8, 16.3)
    ax1.set_ylim(0, 0.68)
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=8.3)

    labels = ["无雪崩\nATLAS", "独立增益\n估算", "实测增益\n5.8 校准", "论文实测\n(Chen 18)"]
    vals = [0.587, 5.32, 3.40, 3.40]
    bcols = [SLATE, "#F59E0B", BLUE, CORAL]
    bars = ax2.bar(labels, vals, color=bcols, width=0.55, edgecolor="#1E293B", linewidth=0.6)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}",
                 ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
    ax2.set_ylabel("−21 V 响应度 (A/W)", fontsize=10, fontweight="bold", color=NAVY)
    ax2.set_title("(b) −21 V 响应度对照", fontsize=11, fontweight="bold", color=NAVY)
    ax2.set_ylim(0, 6.2)
    ax2.tick_params(axis="x", labelsize=8.5)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.35)
    p2 = os.path.join(ASSET_DIR, "tm_fig2_primary_resp.png")
    fig.savefig(p2, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", p2)

    # ------------------------------------------------------------------
    # Fig 3: Dark Current I-V (chart3.xml)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7.0, 4.5), constrained_layout=True)
    for k, lbl, col, ls in [
        ("ATLAS A", "ATLAS 结构 A (基线)", BLUE, "-"),
        ("ATLAS B", "ATLAS 结构 B (基线)", CORAL, "--"),
        ("ATLAS C", "ATLAS 结构 C (基线)", TEAL, "-."),
    ]:
        x, y = c3[k]
        ax.plot(x, y, color=col, linestyle=ls, linewidth=2.2, label=lbl)

    xp, yp = c3["论文 A"]
    ax.scatter(xp, yp, color=CORAL, marker="*", s=180, edgecolor="black", zorder=7,
               label="论文实测 A @ −21 V (~200 nA)")
    ax.annotate("实测 ~200 nA\n($\\log_{10} I \\approx -6.70$)", xy=(21.0, -6.70), xytext=(13.8, -7.1),
                fontsize=9, color=CORAL, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.2))
    ax.annotate("", xy=(21.0, -6.82), xytext=(21.0, -9.85),
                arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1.6))
    ax.text(17.1, -8.55, "差距 ~3 个数量级\n(0.125 nA vs 200 nA)\n需补齐隧穿与侧壁漏电",
            fontsize=8.6, color=NAVY, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="#FEF3C7", ec="#F59E0B", lw=0.9))

    ax.set_xlabel("反偏幅值 |V| (V)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_ylabel(r"$\log_{10}$(|暗电流| / A)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_title("暗态 I–V 基线（仅 SRH + Auger）与文献实测对比", fontsize=11.5, fontweight="bold", color=NAVY)
    ax.set_xlim(7.5, 22.0)
    ax.set_ylim(-16.2, -6.0)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", fontsize=8.8, frameon=True)
    p3 = os.path.join(ASSET_DIR, "tm_fig3_dark_iv.png")
    fig.savefig(p3, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", p3)

    # ------------------------------------------------------------------
    # Fig 4: Small-Signal AC Frequency Response (chart4.xml & chart5.xml)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 4.8), constrained_layout=True, sharey=True)
    for ax, cdata, title, bw_sim, bw_pap in [
        (ax1, c4, "(a) −16 V 小信号频响", 0.39, 22.5),
        (ax2, c5, "(b) −21 V 小信号频响", 0.47, 15.0),
    ]:
        x1, y1 = cdata["12.6 nW"]
        x2, y2 = cdata["20 µW"]
        ax.semilogx(10.0 ** x1, y1, color=BLUE, linewidth=2.2, label="ATLAS 12.6 nW")
        ax.semilogx(10.0 ** x2, y2, color=TEAL, linestyle="--", linewidth=2.2, label="ATLAS 20 µW")
        ax.axhline(-3.0, color=NAVY, linestyle=":", linewidth=1.3, label="−3 dB 线")
        ax.scatter([bw_sim], [-3.0], color=BLUE, marker="o", s=55, edgecolor="black", zorder=6)
        ax.scatter([bw_pap], [-3.0], color=CORAL, marker="D", s=65, edgecolor="black", zorder=6,
                   label=f"论文实测 ({bw_pap} GHz)")
        ax.annotate(f"当前 20 µW:\n{bw_sim} GHz", xy=(bw_sim, -3.0), xytext=(0.12, -11.5),
                    fontsize=8.5, color=BLUE, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.1))
        ax.annotate(f"论文目标:\n{bw_pap} GHz", xy=(bw_pap, -3.0), xytext=(bw_pap * 0.45, 0.3),
                    fontsize=8.5, color=CORAL, fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.1))
        ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY)
        ax.set_xlabel("调制频率 f (GHz)", fontsize=10, fontweight="bold", color=NAVY)
        ax.set_xlim(0.09, 260)
        ax.set_ylim(-24, 3.2)
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.legend(loc="lower left", fontsize=8.0, frameon=True)

    ax1.set_ylabel("归一化相对响应 (dB)", fontsize=10, fontweight="bold", color=NAVY)
    p4 = os.path.join(ASSET_DIR, "tm_fig4_ac_bw.png")
    fig.savefig(p4, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", p4)


if __name__ == "__main__":
    main()
