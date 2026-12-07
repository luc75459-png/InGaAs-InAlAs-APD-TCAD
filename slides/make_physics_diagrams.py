"""
make_physics_diagrams.py
Generates two clean analytical/conceptual physics mechanism diagrams (300 DPI)
for the 16-slide presentation (strictly labeled as theoretical mechanism schematics):
  1. slides/assets/phy_fig1_dual_charge_mechanism.png
  2. slides/assets/phy_fig2_heterojunction_grading.png
"""

from __future__ import annotations

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(ROOT_DIR, "slides", "assets")
os.makedirs(ASSET_DIR, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#0B1F3A"
BLUE = "#1D6FA5"
TEAL = "#0D9488"
CORAL = "#D94F3D"
SLATE = "#64748B"


def make_dual_charge_diagram() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.6), constrained_layout=True)

    # Depth coordinates (um) matching epitaxial stack:
    # Absorber i-InGaAs: 1.08 - 1.48, UCL: 1.48 - 1.51, Spacer: 1.51 - 1.57,
    # LCL: 1.57 - 1.60, M-layer: 1.60 - 1.688, n+ InAlAs: 1.688 - 1.85
    y = np.linspace(1.10, 1.82, 600)

    def poisson_field(y_arr: np.ndarray, include_ucl: bool, e_m: float, e_abs: float) -> np.ndarray:
        e = np.zeros_like(y_arr)
        for idx, yi in enumerate(y_arr):
            if yi < 1.48:
                e[idx] = e_abs
            elif yi < 1.51:
                frac = (yi - 1.48) / 0.03
                step1 = 210.0 if include_ucl else 0.0
                e[idx] = e_abs + frac * step1
            elif yi < 1.57:
                step1 = 210.0 if include_ucl else 0.0
                e[idx] = e_abs + step1
            elif yi < 1.60:
                frac = (yi - 1.57) / 0.03
                step1 = 210.0 if include_ucl else 0.0
                e_pre = e_abs + step1
                e[idx] = e_pre + frac * (e_m - e_pre)
            elif yi < 1.688:
                e[idx] = e_m
            else:
                frac = max(0.0, 1.0 - (yi - 1.688) / 0.09)
                e[idx] = e_m * frac
        return e

    e_center_B = poisson_field(y, include_ucl=True, e_m=830.0, e_abs=70.0)
    e_edge_AC = poisson_field(y, include_ucl=False, e_m=625.0, e_abs=55.0)

    # Shaded layer bands
    ax.axvspan(1.10, 1.48, color="#FEE2E2", alpha=0.45)
    ax.axvspan(1.48, 1.51, color="#FED7AA", alpha=0.60)
    ax.axvspan(1.51, 1.57, color="#E2E8F0", alpha=0.45)
    ax.axvspan(1.57, 1.60, color="#FED7AA", alpha=0.60)
    ax.axvspan(1.60, 1.688, color="#CCFBF1", alpha=0.65)
    ax.axvspan(1.688, 1.82, color="#DBEAFE", alpha=0.45)

    ax.plot(y, e_center_B, color=CORAL, linewidth=2.6, label="中心区 / 结构 B 外边缘（双电荷层完整）")
    ax.plot(y, e_edge_AC, color=TEAL, linewidth=2.6, linestyle="--", label="结构 A / C 台面边缘（刻蚀切断 UCL）")

    # Layer labels at top
    top_labels = [
        (1.29, "InGaAs\n吸收层"),
        (1.495, "UCL\n30nm"),
        (1.54, "缓冲\n60nm"),
        (1.585, "LCL\n30nm"),
        (1.644, "倍增层\n88nm"),
        (1.755, r"$n^+$ InAlAs"),
    ]
    for lx, ltxt in top_labels:
        ax.text(lx, 965, ltxt, ha="center", va="top", fontsize=8.3, fontweight="bold", color=NAVY)

    # Physics annotations
    ax.annotate("", xy=(1.644, 625), xytext=(1.644, 830),
                arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1.6))
    ax.annotate("ΔE ≈ q·N_a1·d_1 / ε\n约 −200 kV/cm 降场", xy=(1.648, 730), xytext=(1.712, 745),
                fontsize=8.4, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.1),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FFFFFF", ec=NAVY, lw=0.8, alpha=0.95))

    ax.annotate("安全漂移场\n(~50–70 kV/cm)\n抑制吸收层隧穿", xy=(1.28, 70), xytext=(1.13, 270),
                fontsize=8.6, color=BLUE, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.2))

    ax.set_xlim(1.10, 1.82)
    ax.set_ylim(0, 1020)
    ax.set_xlabel("器件纵向深度 y (μm)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_ylabel("电场强度 |E| (kV/cm)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_title("双电荷层高斯控场与台面刻穿 UCL 边缘降场机制（理论机制示意图）",
                 fontsize=11.3, fontweight="bold", color=NAVY)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="center left", bbox_to_anchor=(0.01, 0.57), fontsize=8.5, frameon=True)

    out_p = os.path.join(ASSET_DIR, "phy_fig1_dual_charge_mechanism.png")
    fig.savefig(out_p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out_p)


def make_heterojunction_diagram() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 4.5), constrained_layout=True, sharey=True)

    # Left: Abrupt InGaAs / InAlAs (Delta Ec = 0.52 eV)
    x_ab = np.array([0.0, 0.42, 0.421, 1.0])
    ec_ab = np.array([1.15, 0.90, 1.42, 0.25])  # 0.52 eV conduction band barrier at interface
    ax1.axvspan(0.0, 0.42, color="#FEE2E2", alpha=0.45)
    ax1.axvspan(0.42, 1.0, color="#CCFBF1", alpha=0.45)
    ax1.plot(x_ab, ec_ab, color=CORAL, linewidth=2.8, label="导带底 Ec")
    # Electron dots trapped
    ax1.scatter([0.37, 0.39, 0.405], [0.95, 0.93, 0.915], color=BLUE, s=55, zorder=6, label="界面堆积电子")
    ax1.annotate("", xy=(0.42, 1.42), xytext=(0.42, 0.90),
                 arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1.6))
    ax1.annotate("ΔEc ≈ 0.52 eV\n电子势垒阻挡", xy=(0.425, 1.18), xytext=(0.56, 1.28),
                 fontsize=8.8, fontweight="bold", color=NAVY,
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.1))
    ax1.text(0.18, 0.32, "载流子界面滞留\n导致带宽受限\n(~0.4 GHz 瓶颈)", fontsize=8.8, fontweight="bold", color=CORAL,
             bbox=dict(boxstyle="round,pad=0.3", fc="#FEF3C7", ec=CORAL, lw=0.9))
    ax1.text(0.20, 1.62, "InGaAs 吸收层", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax1.text(0.72, 1.62, "InAlAs 电荷/倍增层", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax1.set_title("(a) 突变异质结（存在 0.52 eV 导带尖峰）", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.set_xlabel("归一化界面位置", fontsize=9.8, fontweight="bold", color=NAVY)
    ax1.set_ylabel("相对电子势能 (eV)", fontsize=10, fontweight="bold", color=NAVY)
    ax1.set_xlim(0, 1.0)
    ax1.set_ylim(0.0, 1.75)
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="lower left", fontsize=8.2)

    # Right: 3-step InAlGaAs Grading Layer (30 nm)
    x_gr = np.array([0.0, 0.36, 0.361, 0.42, 0.421, 0.48, 0.481, 0.54, 0.541, 1.0])
    ec_gr = np.array([1.15, 0.92, 0.99, 0.94, 1.01, 0.96, 1.03, 0.98, 1.05, 0.25])
    ax2.axvspan(0.0, 0.36, color="#FEE2E2", alpha=0.45)
    ax2.axvspan(0.36, 0.54, color="#FED7AA", alpha=0.65)
    ax2.axvspan(0.54, 1.0, color="#CCFBF1", alpha=0.45)
    ax2.plot(x_gr, ec_gr, color=TEAL, linewidth=2.8, label="渐变导带底 Ec")
    ax2.annotate("", xy=(0.76, 0.56), xytext=(0.24, 1.02),
                 arrowprops=dict(arrowstyle="->", color=BLUE, lw=2.0, ls="--"))
    ax2.text(0.52, 1.24, "3 步 InAlGaAs\n(3 × 10 nm)\n单阶 ≤ 0.13 eV", ha="center",
             fontsize=8.6, fontweight="bold", color=NAVY,
             bbox=dict(boxstyle="round,pad=0.25", fc="#FFFFFF", ec=TEAL, lw=0.9))
    ax2.text(0.32, 0.28, "消除载流子堆积\n恢复高速漂移注入\n(目标 15–22.5 GHz)", fontsize=8.8, fontweight="bold", color=TEAL,
             bbox=dict(boxstyle="round,pad=0.3", fc="#ECFDF5", ec=TEAL, lw=0.9))
    ax2.text(0.18, 1.62, "InGaAs", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.text(0.45, 1.62, "渐变层", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.text(0.77, 1.62, "InAlAs", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.set_title("(b) 插入 30 nm InAlGaAs 渐变过渡层", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.set_xlabel("归一化界面位置", fontsize=9.8, fontweight="bold", color=NAVY)
    ax2.set_xlim(0, 1.0)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="lower left", fontsize=8.2)

    fig.suptitle("InGaAs / InAlAs 异质结势垒对高频带宽的影响机理（理论机制示意图）",
                 fontsize=11.3, fontweight="bold", color=NAVY)
    out_p = os.path.join(ASSET_DIR, "phy_fig2_heterojunction_grading.png")
    fig.savefig(out_p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out_p)


if __name__ == "__main__":
    make_dual_charge_diagram()
    make_heterojunction_diagram()
