r"""
export_teammate_comparison_pack.py
Generates 1-to-1 matching figures corresponding to the teammate's 8 TonyPlot figures
plus packages our 5 unique complementary figures into:
  E:\大三\半导体\proj4\发给队友的对照图包\
"""

from __future__ import annotations

import os
import shutil
import sys
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM_DIR = os.path.join(BASE_DIR, "apd_sim")
SIM_FIG_DIR = os.path.join(SIM_DIR, "figures")
OUT_DIR = os.path.join(BASE_DIR, "发给队友的对照图包")
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, SIM_DIR)
from parse_silvaco import extract_iv, parse_str
from analyze_and_plot import MAT_COLORS, draw_device_cross_section, parse_deck_regions

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

# Mirrored field cut helper
def _mirrored_cut(st, y_val: float, r_limit: float = None) -> Tuple[np.ndarray, np.ndarray]:
    rx, ef = st.cutline_horizontal(y_val, "efield", semiconductor_only=True, n_pts=450)
    if r_limit is not None:
        m = rx <= r_limit + 1e-6
        rx, ef = rx[m], ef[m]
    ekv = ef / 1e3
    # Skip rx[0] duplicate on mirror when rx[0] == 0
    if rx[0] < 1e-6:
        r_full = np.concatenate([-rx[:0:-1], rx])
        e_full = np.concatenate([ekv[:0:-1], ekv])
    else:
        r_full = np.concatenate([-rx[::-1], rx])
        e_full = np.concatenate([ekv[::-1], ekv])
    return r_full, e_full


def plot_01_fig1b_axial() -> None:
    st8 = parse_str(os.path.join(SIM_DIR, "A_8V.str"))
    st21 = parse_str(os.path.join(SIM_DIR, "A_21V.str"))

    y8, ef8 = st8.cutline_vertical(0.5, "efield", 0.0, 2.3, n_pts=550)
    y21, ef21 = st21.cutline_vertical(0.5, "efield", 0.0, 2.3, n_pts=550)
    e8, e21 = ef8 / 1e3, ef21 / 1e3

    pk8 = float(np.max(e8))
    pk21 = float(np.max(e21))
    sp21 = float(np.interp(1.540, y21, e21))
    abs21 = float(np.interp(1.265, y21, e21))

    fig, ax = plt.subplots(figsize=(8.6, 5.2), constrained_layout=True)
    ax.plot(y8, e8, color="#DC2626", linewidth=2.0, label=f"我方 ATLAS −8 V (M峰值 {pk8:.0f} kV/cm)")
    ax.plot(y21, e21, color="#16A34A", linewidth=2.3, label=f"我方 ATLAS −21 V (M峰值 {pk21:.0f} kV/cm)")
    ax.axhline(1083.0, color="#1E6B9B", linestyle="--", linewidth=1.2, alpha=0.8, label="论文 Fig.1(b) 峰值 1083 / 798 kV/cm")
    ax.axhline(798.0, color="#1E6B9B", linestyle="--", linewidth=1.2, alpha=0.5)

    ax.annotate(f"吸收层 {abs21:.1f} kV/cm", xy=(1.265, abs21), xytext=(0.68, 230),
                arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.0), fontsize=9.2,
                bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec="#94A3B8"))
    ax.annotate(f"Spacer {sp21:.1f} kV/cm", xy=(1.540, sp21), xytext=(0.75, 450),
                arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.0), fontsize=9.2,
                bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec="#94A3B8"))
    ax.annotate(f"88 nm M层\n−21V: {pk21:.1f} kV/cm\n−8V: {pk8:.1f} kV/cm",
                xy=(1.644, pk21), xytext=(1.82, 860),
                arrowprops=dict(arrowstyle="->", color="#16A34A", lw=1.1), fontsize=9.2, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", fc="#ECFDF5", ec="#16A34A"))

    ax.set_xlim(0.0, 2.35)
    ax.set_ylim(-20, 1200)
    ax.set_xlabel("深度 y (μm)", fontsize=10.5)
    ax.set_ylabel("电场强度 |E| (kV/cm)", fontsize=10.5)
    ax.set_title("对标图 1(b)：结构 A 中心轴向电场对比（−8 V 穿通 vs −21 V 工作点）", fontsize=12, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", fontsize=9.2)
    fig.savefig(os.path.join(OUT_DIR, "01_对标图1b_结构A轴向电场_-8V与-21V.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_02_fig1c_structA_lateral() -> None:
    stA = parse_str(os.path.join(SIM_DIR, "A_21V.str"))
    rA, eA = _mirrored_cut(stA, 1.644)
    pk = float(np.max(eA))
    sh = float(np.interp(18.0, rA[rA >= 0], eA[rA >= 0]))

    fig, ax = plt.subplots(figsize=(8.6, 5.2), constrained_layout=True)
    ax.plot(rA, eA, color="#DC2626", linewidth=2.3, label=f"我方 ATLAS 结构 A (中心 {pk:.1f} / 肩部 {sh:.1f} kV/cm)")
    ax.axhline(618.0, color="#1D4ED8", linestyle="--", linewidth=1.4, label="论文 Fig.1(c) 边缘参考线 (618 kV/cm)")
    ax.axvline(-15.0, color="#64748B", linestyle=":", linewidth=1.2)
    ax.axvline(15.0, color="#64748B", linestyle=":", linewidth=1.2, label="上台面 30 μm (±15 μm)")
    ax.axvline(-22.5, color="#D94F3D", linestyle=":", linewidth=1.2)
    ax.axvline(22.5, color="#D94F3D", linestyle=":", linewidth=1.2, label="下台面 45 μm (±22.5 μm)")

    ax.set_xlim(-30.0, 30.0)
    ax.set_ylim(0, 1180)
    ax.set_xlabel("径向对称位置 r (μm)", fontsize=10.5)
    ax.set_ylabel("倍增层中点电场强度 |E| (kV/cm)", fontsize=10.5)
    ax.set_title("对标图 1(c)：结构 A −21 V 倍增层横向电场分布（镜像对照版）", fontsize=12, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower center", fontsize=8.8, ncol=2)
    fig.savefig(os.path.join(OUT_DIR, "02_对标图1c_结构A倍增层横向电场_镜像.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_03_fig2_structB() -> None:
    inB = os.path.join(SIM_DIR, "02c_struct_B_exact_mesa.in")
    stB = parse_str(os.path.join(SIM_DIR, "B_21V_exact.str"))
    regsB = parse_deck_regions(inB)
    rB, eB = _mirrored_cut(stB, 1.644)
    pkB = float(np.max(eB))
    shB = float(np.interp(18.0, rB[rB >= 0], eB[rB >= 0]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2), constrained_layout=True)
    # Left panel: right-half device schematic (same view as teammate Fig 2a)
    for r in regsB:
        fc = MAT_COLORS.get(r["material"], "#E2E8F0")
        rect = patches.Rectangle((r["x.min"], r["y.min"]), r["x.max"] - r["x.min"], r["y.max"] - r["y.min"],
                                 facecolor=fc, edgecolor="#475569", linewidth=0.3, alpha=0.92)
        ax1.add_patch(rect)
    ax1.set_xlim(0.0, 30.0)
    ax1.set_ylim(2.4, -0.20)
    ax1.set_xlabel("径向半径 r (μm)", fontsize=10)
    ax1.set_ylabel("深度 y (μm)", fontsize=10)
    ax1.set_title("(a) 我方结构 B 严格对齐 Fig.2(a) 右半剖面（u-InGaAs 留于 22.5 μm）", fontsize=10.5, fontweight="bold")
    handles = [
        patches.Patch(facecolor=MAT_COLORS["InGaAs"], edgecolor="#475569", label="InGaAs"),
        patches.Patch(facecolor=MAT_COLORS["InP"], edgecolor="#475569", label="InP"),
        patches.Patch(facecolor=MAT_COLORS["InAlGaAs"], edgecolor="#475569", label="InAlGaAs"),
        patches.Patch(facecolor=MAT_COLORS["InAlAs"], edgecolor="#475569", label="InAlAs"),
        patches.Patch(facecolor=MAT_COLORS["Si3N4"], edgecolor="#475569", label="Si3N4"),
    ]
    ax1.legend(handles=handles, loc="lower right", fontsize=8.5, ncol=2)

    # Right panel: mirrored CC' E-field
    ax2.plot(rB, eB, color="#DC2626", linewidth=2.3, label=f"我方结构 B (中心 {pkB:.1f} / 肩部 {shB:.1f} kV/cm)")
    ax2.axhline(825.0, color="#1D4ED8", linestyle="--", linewidth=1.4, label="论文 Fig.2(c) 边缘场 (825 kV/cm)")
    ax2.axvline(-15.0, color="#64748B", linestyle=":", linewidth=1.1)
    ax2.axvline(15.0, color="#64748B", linestyle=":", linewidth=1.1, label="上台面 30 μm (±15 μm)")
    ax2.axvline(-22.5, color="#D94F3D", linestyle=":", linewidth=1.1)
    ax2.axvline(22.5, color="#D94F3D", linestyle=":", linewidth=1.1, label="下台面 45 μm (±22.5 μm)")
    ax2.set_xlim(-30.0, 30.0)
    ax2.set_ylim(0, 1180)
    ax2.set_xlabel("径向对称位置 r (μm)", fontsize=10)
    ax2.set_ylabel("倍增层中点电场强度 |E| (kV/cm)", fontsize=10)
    ax2.set_title("(b) 结构 B −21 V 倍增层横向电场（浅刻蚀未切穿 UCL，肩部高压）", fontsize=10.5, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="lower center", fontsize=8.3, ncol=2)

    fig.savefig(os.path.join(OUT_DIR, "03_对标图2a2c_结构B剖面与倍增层横向电场.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_04_fig3_structC() -> None:
    inC = os.path.join(SIM_DIR, "03c_struct_C_exact_mesa.in")
    stC = parse_str(os.path.join(SIM_DIR, "C_21V_exact.str"))
    regsC = parse_deck_regions(inC)
    rCb, eCb = _mirrored_cut(stC, 1.265)
    rCc, eCc = _mirrored_cut(stC, 1.644)

    pkCb = float(np.max(eCb))
    edgeCb = float(eCb[-1])
    pkCc = float(np.max(eCc))
    shCc1 = float(np.interp(18.5, rCc[rCc >= 0], eCc[rCc >= 0]))
    shCc2 = float(np.interp(27.5, rCc[rCc >= 0], eCc[rCc >= 0]))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.5, 5.0), constrained_layout=True)

    # (a) Right-half cross section
    for r in regsC:
        fc = MAT_COLORS.get(r["material"], "#E2E8F0")
        rect = patches.Rectangle((r["x.min"], r["y.min"]), r["x.max"] - r["x.min"], r["y.max"] - r["y.min"],
                                 facecolor=fc, edgecolor="#475569", linewidth=0.3, alpha=0.92)
        ax1.add_patch(rect)
    ax1.set_xlim(0.0, 40.0)
    ax1.set_ylim(2.4, -0.20)
    ax1.set_xlabel("径向半径 r (μm)", fontsize=10)
    ax1.set_ylabel("深度 y (μm)", fontsize=10)
    ax1.set_title("(a) 结构 C 严格三台面剖面 (15 / 22.5 / 32.5 μm)", fontsize=10.5, fontweight="bold")

    # (b) BB' absorber lateral field
    ax2.plot(rCb, eCb, color="#DC2626", linewidth=2.2, label=f"我方 BB' 吸收层 (中心 {pkCb:.1f} / 边 {edgeCb:.1f})")
    ax2.axhline(155.0, color="#1D4ED8", linestyle="--", linewidth=1.2, label="论文 Fig.3(b) 中心 155 kV/cm")
    ax2.axhline(34.5, color="#0D9488", linestyle=":", linewidth=1.4, label="论文 Fig.3(b) 边缘 34.5 kV/cm")
    ax2.axvline(-15.0, color="#64748B", linestyle=":", linewidth=1.0)
    ax2.axvline(15.0, color="#64748B", linestyle=":", linewidth=1.0)
    ax2.axvline(-22.5, color="#D94F3D", linestyle=":", linewidth=1.0)
    ax2.axvline(22.5, color="#D94F3D", linestyle=":", linewidth=1.0)
    ax2.set_xlim(-30.0, 30.0)
    ax2.set_ylim(-5, 190)
    ax2.set_xlabel("径向对称位置 r (μm)", fontsize=10)
    ax2.set_ylabel("吸收层电场 |E| (kV/cm)", fontsize=10)
    ax2.set_title("(b) −21 V 吸收层 BB' 钟形横向电场", fontsize=10.5, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="upper right", fontsize=8.0)

    # (c) CC' M-layer 3-step lateral field
    ax3.plot(rCc, eCc, color="#DC2626", linewidth=2.2, label=f"我方 CC' (中心 {pkCc:.0f} / 二阶 {shCc1:.0f} / 三阶 {shCc2:.0f})")
    ax3.axhline(640.0, color="#1D4ED8", linestyle="--", linewidth=1.3, label="论文 Fig.3(c) 边缘场 (640 kV/cm)")
    for xr in (15.0, 22.5, 32.5):
        ax3.axvline(-xr, color="#64748B", linestyle=":", linewidth=0.9)
        ax3.axvline(xr, color="#64748B", linestyle=":", linewidth=0.9)
    ax3.set_xlim(-40.0, 40.0)
    ax3.set_ylim(0, 1180)
    ax3.set_xlabel("径向对称位置 r (μm)", fontsize=10)
    ax3.set_ylabel("倍增层电场 |E| (kV/cm)", fontsize=10)
    ax3.set_title("(c) −21 V 倍增层 CC' 三级阶梯横向电场", fontsize=10.5, fontweight="bold")
    ax3.grid(True, linestyle="--", alpha=0.35)
    ax3.legend(loc="lower center", fontsize=8.0)

    fig.savefig(os.path.join(OUT_DIR, "04_对标图3a3b3c_结构C剖面_吸收层与倍增层横向电场.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_05_fig5_4powers() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.8), constrained_layout=True)
    vd, idark = extract_iv(os.path.join(SIM_DIR, "A_dark_cal.log"))
    ax.semilogy(vd, np.maximum(idark, 1e-15), color="#0F172A", linewidth=2.3,
                label=f"暗电流 Dark (−21V: {np.interp(21.0, vd, idark)*1e9:.2f} nA, Vbr≈−{vd.max():.1f}V)")

    specs = [
        ("20uW",  "20 μW",  "#EF4444"),
        ("50uW",  "50 μW",  "#2563EB"),
        ("100uW", "100 μW", "#D946EF"),
        ("200uW", "200 μW", "#16A34A"),
    ]
    for tag, lbl, col in specs:
        p = os.path.join(SIM_DIR, f"A_photo_{tag}.log")
        if not os.path.exists(p):
            continue
        vp, ip = extract_iv(p)
        ax.semilogy(vp, np.maximum(ip, 1e-15), color=col, linewidth=2.1,
                    label=f"1310 nm {lbl} (−21V R={np.interp(21.0, vp, ip)/float(tag.replace('uW','e-6')):.2f} A/W)")

    # Paper Fig 5 markers at -21 V: 20 uW -> ~68 uA (3.4 A/W), Dark -> 200 nA
    ax.scatter([21.0, 21.0], [200e-9, 20e-6 * 3.4], color=["#0F172A", "#EF4444"],
               marker="*", s=140, edgecolor="black", zorder=6,
               label="论文 Fig.5 −21V 基准 (Dark=200 nA, 20μW=68 μA)")
    ax.axvline(7.9, color="#64748B", linestyle=":", linewidth=1.2, label="论文穿通点 Vpt = −7.9 V (本机 ~−9.2 V)")
    ax.axvline(21.0, color="#DC2626", linestyle="--", linewidth=1.1, alpha=0.6)

    ax.set_xlim(0.0, 26.0)
    ax.set_ylim(1e-13, 1e-2)
    ax.set_xlabel("反向偏压 |V| (V)", fontsize=10.5)
    ax.set_ylabel("电流 |I| (A)", fontsize=10.5)
    ax.set_title("对标图 5：结构 A 暗电流与四档光功率 (20 / 50 / 100 / 200 μW) I–V 击穿特性", fontsize=12, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", fontsize=8.4)
    fig.savefig(os.path.join(OUT_DIR, "05_对标图5_结构A暗态与四档光照IV_20_50_100_200uW.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def copy_unique_figures() -> None:
    copies = [
        ("fig03_band_and_vertical.png", "06_我方独有_能带_载流子_光生率_fig03.png"),
        ("fig04_dark_iv.png", "07_我方独有_暗电流四机理拆解与早穿对比_fig04.png"),
        ("fig05_photo_gain.png", "08_我方独有_原生雪崩增益名义vs死区校准_fig05.png"),
        ("fig06_ac_bandwidth.png", "09_我方独有_AC带宽异质结势垒消融_fig06.png"),
        ("fig07_cv_and_rc.png", "10_我方独有_1MHz_CV结电容与RC极限_fig07.png"),
    ]
    for src_fn, dst_fn in copies:
        sp = os.path.join(SIM_FIG_DIR, src_fn)
        if os.path.exists(sp):
            shutil.copy2(sp, os.path.join(OUT_DIR, dst_fn))


def main() -> None:
    plot_01_fig1b_axial()
    plot_02_fig1c_structA_lateral()
    plot_03_fig2_structB()
    plot_04_fig3_structC()
    plot_05_fig5_4powers()
    copy_unique_figures()
    print(f"Successfully exported comparison bundle to: {OUT_DIR}")


if __name__ == "__main__":
    main()
