"""
analyze_and_plot.py
Post-processes Silvaco ATLAS outputs (.str, .log, optional .dat) for Structures A, B, C,
verifies quantitative agreement against Chen et al. (IEEE JSTQE 2018), saves
verification_summary.json, and generates publication-grade figures in figures/.

Usage:
  python analyze_and_plot.py --check-geometry   # Verify .in meshes/regions & draw schematics
  python analyze_and_plot.py                    # Parse ATLAS outputs & render all figures
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.tri import Triangulation
import numpy as np

from parse_silvaco import (
    SilvacoStructure,
    extract_ac_phot,
    extract_cv,
    extract_iv,
    find_3db_bw,
    parse_dat,
    parse_log,
    parse_str,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

# Optical window area for beam radius r = 12.0 um
OPT_RADIUS_CM = 12.0e-4
OPT_AREA_CM2 = math.pi * (OPT_RADIUS_CM ** 2)
P_OPT_1UW = 1.0e-6  # W in 05_A_photo_gain.in (b1 = 0.221049 W/cm^2)

# Literature benchmark values from Chen et al., IEEE JSTQE 24(2), Art. 3800208 (2018)
PAPER_BENCHMARKS = {
    "edge_field_A_kV_cm": 618.0,
    "edge_field_B_kV_cm": 825.0,
    "edge_field_C_kV_cm": 640.0,
    "center_field_A_kV_cm": 1083.0,
    "center_field_C_abs_kV_cm": 155.0,
    "edge_field_C_abs_kV_cm": 34.5,   # Fig. 3(b) exact edge marker
    "R0_unity_A_W": 0.584,
    "gain_16V": 2.5,
    "gain_21V": 5.8,
    "resp_21V_A_W": 3.4,
    "Idark_21V_nA": 200.0,
    "bw_16V_GHz": 22.5,
    "bw_21V_GHz": 15.0,
    "f_RC_paper_GHz": 32.0,
    "Vbr_V": 24.0,
    "Vpt_V": 7.9,
}

# Material color map for cross-sectional geometry schematics
MAT_COLORS = {
    "Si3N4": "#CBD5E1",
    "Aluminum": "#475569",
    "InP": "#93C5FD",
    "InGaAs": "#FCA5A5",
    "InAlGaAs": "#FDBA74",
    "InAlAs": "#86EFAC",
}


def parse_deck_regions(in_path: str) -> List[Dict[str, Any]]:
    """Parse REGION statements from an ATLAS .in deck for geometry verification."""
    regs: List[Dict[str, Any]] = []
    with open(in_path, "r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.lower().startswith("region "):
                mat_m = re.search(r"material=(\S+)", s, re.I)
                num_m = re.search(r"num=(\d+)", s, re.I)
                xmin_m = re.search(r"x\.min=([-\d.eE+]+)", s, re.I)
                xmax_m = re.search(r"x\.max=([-\d.eE+]+)", s, re.I)
                ymin_m = re.search(r"y\.min=([-\d.eE+]+)", s, re.I)
                ymax_m = re.search(r"y\.max=([-\d.eE+]+)", s, re.I)
                if all([mat_m, num_m, xmin_m, xmax_m, ymin_m, ymax_m]):
                    regs.append(
                        {
                            "num": int(num_m.group(1)),
                            "material": mat_m.group(1),
                            "x.min": float(xmin_m.group(1)),
                            "x.max": float(xmax_m.group(1)),
                            "y.min": float(ymin_m.group(1)),
                            "y.max": float(ymax_m.group(1)),
                        }
                    )
    return regs


def verify_deck_geometry(in_path: str, expected_rmax: float) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """Verify exact partition of [0, expected_rmax] x [-0.170, 2.888] with zero gaps/overlaps."""
    regs = parse_deck_regions(in_path)
    if not regs:
        return False, "No regions parsed", regs
    expected_area = expected_rmax * (2.888 - (-0.170))
    total_area = sum((r["x.max"] - r["x.min"]) * (r["y.max"] - r["y.min"]) for r in regs)

    # Pairwise overlap check
    overlaps = []
    for i in range(len(regs)):
        for j in range(i + 1, len(regs)):
            a, b = regs[i], regs[j]
            dx = min(a["x.max"], b["x.max"]) - max(a["x.min"], b["x.min"])
            dy = min(a["y.max"], b["y.max"]) - max(a["y.min"], b["y.min"])
            if dx > 1e-9 and dy > 1e-9:
                overlaps.append((a["num"], b["num"], dx * dy))

    area_err = abs(total_area - expected_area)
    ok = (area_err < 1e-6) and (len(overlaps) == 0)
    msg = (
        f"{os.path.basename(in_path)}: regions={len(regs)}, "
        f"area={total_area:.4f}/{expected_area:.4f} (err={area_err:.2e}), overlaps={len(overlaps)}"
    )
    return ok, msg, regs


def draw_device_cross_section(ax: plt.Axes, regs: List[Dict[str, Any]], title: str, rmax: float) -> None:
    """Draw mirrored (-rmax to +rmax) cross-sectional mesa schematic from .in region boxes."""
    for r in regs:
        mat = r["material"]
        fc = MAT_COLORS.get(mat, "#E2E8F0")
        w = r["x.max"] - r["x.min"]
        h = r["y.max"] - r["y.min"]
        # Right half (+r) and mirrored left half (-r)
        for x0 in (r["x.min"], -r["x.max"]):
            rect = patches.Rectangle(
                (x0, r["y.min"]), w, h,
                facecolor=fc, edgecolor="#64748B", linewidth=0.25, alpha=0.92
            )
            ax.add_patch(rect)
    ax.set_xlim(-rmax, rmax)
    ax.set_ylim(2.25, -0.22)  # Inverted y: top illumination at top
    ax.set_xlabel("横向位置 r (μm)", fontsize=9)
    ax.set_ylabel("深度 y (μm)", fontsize=9)
    ax.set_title(title, fontsize=10.5, fontweight="bold")
    ax.axvline(0.0, color="#0F172A", linestyle=":", linewidth=0.8, alpha=0.5)


def check_all_geometries() -> bool:
    """Validate 01-03 geometries and generate fig00_epitaxy_mesa_schematics.png."""
    configs = [
        ("01_struct_A.in", 30.0, "结构 A（双台面：上台面刻穿 UCL，D=30/45 μm）"),
        ("02_struct_B.in", 30.0, "结构 B（双台面：浅刻蚀停于 UCL 上方，D=30/45 μm）"),
        ("03_struct_C.in", 40.0, "结构 C（三台面：30 / 45 / 65 μm 阶梯刻蚀）"),
    ]
    all_ok = True
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for ax, (fname, rmax, title) in zip(axes, configs):
        fpath = os.path.join(BASE_DIR, fname)
        ok, msg, regs = verify_deck_geometry(fpath, rmax)
        print(("[PASS] " if ok else "[FAIL] ") + msg)
        all_ok = all_ok and ok
        if regs:
            draw_device_cross_section(ax, regs, title, rmax)

    legend_handles = [
        patches.Patch(facecolor=MAT_COLORS["InGaAs"], edgecolor="#64748B", label="InGaAs (帽层/吸收层)"),
        patches.Patch(facecolor=MAT_COLORS["InP"], edgecolor="#64748B", label="InP (窗口/n+衬底)"),
        patches.Patch(facecolor=MAT_COLORS["InAlGaAs"], edgecolor="#64748B", label="InAlGaAs (30nm渐变层)"),
        patches.Patch(facecolor=MAT_COLORS["InAlAs"], edgecolor="#64748B", label="InAlAs (双电荷/倍增层)"),
        patches.Patch(facecolor=MAT_COLORS["Si3N4"], edgecolor="#64748B", label="Si3N4 (减反/钝化)"),
        patches.Patch(facecolor=MAT_COLORS["Aluminum"], edgecolor="#64748B", label="Al (环形阳极)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=6, fontsize=8.5, frameon=True)
    fig.suptitle("双电荷层 InGaAs/InAlAs APD 三种台面几何剖面校验（由 .in 区域坐标直接绘制）", fontsize=12, fontweight="bold")
    out_png = os.path.join(FIG_DIR, "fig00_epitaxy_mesa_schematics.png")
    fig.savefig(out_png, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved geometry verification figure: {out_png}")
    return all_ok


def _try_path(fname: str) -> Optional[str]:
    p = os.path.join(BASE_DIR, fname)
    return p if os.path.exists(p) else None


def _plot_2d_efield_heatmap(ax: plt.Axes, st: SilvacoStructure, title: str, rmax: float) -> None:
    """Plot mirrored 2D electric field magnitude heatmap (kV/cm) from Silvaco .str."""
    ef = st.get_field("efield")
    if ef is None:
        ax.text(0.5, 0.5, "缺少 E-field 字段", ha="center", va="center", transform=ax.transAxes)
        return
    ef_kv = np.clip(ef / 1e3, 0.0, 1300.0)
    # Mirror right half to [-rmax, +rmax]
    tri_r = Triangulation(st.x, st.y, st.triangles)
    tri_l = Triangulation(-st.x, st.y, st.triangles[:, ::-1])
    levels = np.linspace(0, 1100, 45)
    ax.tricontourf(tri_r, ef_kv, levels=levels, cmap="inferno", extend="max")
    im = ax.tricontourf(tri_l, ef_kv, levels=levels, cmap="inferno", extend="max")
    ax.set_xlim(-rmax, rmax)
    ax.set_ylim(2.15, -0.15)
    ax.set_xlabel("横向位置 r (μm)", fontsize=9)
    ax.set_ylabel("深度 y (μm)", fontsize=9)
    ax.set_title(title, fontsize=10, fontweight="bold")
    return im


def run_full_analysis() -> Dict[str, Any]:
    summary: Dict[str, Any] = {"benchmarks": PAPER_BENCHMARKS, "simulated": {}, "available_files": []}

    # 1. Structure A, B, C 2D E-fields & lateral cutlines
    str_files = {k: _try_path(f"{k}_21V.str") for k in ("A", "B", "C")}
    regs_map = {
        "A": parse_deck_regions(os.path.join(BASE_DIR, "01_struct_A.in")),
        "B": parse_deck_regions(os.path.join(BASE_DIR, "02_struct_B.in")),
        "C": parse_deck_regions(os.path.join(BASE_DIR, "03_struct_C.in")),
    }
    rmax_map = {"A": 30.0, "B": 30.0, "C": 40.0}

    parsed_21v: Dict[str, SilvacoStructure] = {}
    for k, p in str_files.items():
        if p:
            summary["available_files"].append(os.path.basename(p))
            parsed_21v[k] = parse_str(p)

    if parsed_21v:
        # fig01_mesa_2d_efield.png
        fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.2), constrained_layout=True)
        titles_top = {
            "A": "结构 A：双台面（深刻蚀穿过 UCL）",
            "B": "结构 B：双台面（浅刻蚀停于 UCL 上方）",
            "C": "结构 C：三台面（30 / 45 / 65 μm）",
        }
        im_last = None
        for idx, k in enumerate(("A", "B", "C")):
            draw_device_cross_section(axes[0, idx], regs_map[k], titles_top[k], rmax_map[k])
            if k in parsed_21v:
                im_last = _plot_2d_efield_heatmap(
                    axes[1, idx], parsed_21v[k], f"结构 {k}：−21 V 二维电场分布", rmax_map[k]
                )
            else:
                axes[1, idx].text(0.5, 0.5, f"未找到 {k}_21V.str", ha="center", va="center", transform=axes[1, idx].transAxes)
        if im_last is not None:
            cbar = fig.colorbar(im_last, ax=axes[1, :], shrink=0.85, pad=0.02)
            cbar.set_label("电场强度 |E| (kV/cm)", fontsize=10)
        fig.suptitle("双电荷层 InGaAs/InAlAs APD 台面结构与 −21 V 二维电场分布对比", fontsize=13, fontweight="bold")
        fig.savefig(os.path.join(FIG_DIR, "fig01_mesa_2d_efield.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

        # fig02_lateral_efield.png
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), constrained_layout=True)
        colors = {"A": "#1E6B9B", "B": "#D94F3D", "C": "#0D9488"}
        shoulder_r = {"A": 18.0, "B": 18.0, "C": 27.5}
        for k in ("A", "B", "C"):
            dat_p = _try_path(f"cut_{k}_efield_M.dat")
            if dat_p:
                rx, ey = parse_dat(dat_p)
                ekv = ey / 1e3
            elif k in parsed_21v:
                rx, ey = parsed_21v[k].cutline_horizontal(1.644, "efield", semiconductor_only=True, n_pts=400)
                ekv = ey / 1e3
            else:
                continue
            ax1.plot(rx, ekv, label=f"ATLAS 结构 {k}", color=colors[k], linewidth=2.2)
            summary["simulated"][f"center_field_{k}_kV_cm"] = round(float(ekv[0]), 2)
            summary["simulated"][f"edge_field_{k}_shoulder_kV_cm"] = round(float(np.interp(shoulder_r[k], rx, ekv)), 2)
            summary["simulated"][f"edge_field_{k}_outer_kV_cm"] = round(float(ekv[-1]), 2)

        # Paper shoulder markers along outer mesa ring
        ax1.scatter([18.0, 18.0, 27.5], [618, 825, 640], color=["#1E6B9B", "#D94F3D", "#0D9488"],
                    marker="D", s=65, edgecolor="black", zorder=5, label="文献肩部边缘场 (Chen 2018)")
        ax1.set_xlabel("径向半径 r (μm)", fontsize=10.5)
        ax1.set_ylabel("倍增层中点电场强度 |E| (kV/cm)", fontsize=10.5)
        ax1.set_title("(a) −21 V 下 88 nm InAlAs 倍增层横向电场切线", fontsize=11.5, fontweight="bold")
        ax1.grid(True, linestyle="--", alpha=0.35)
        ax1.legend(fontsize=9)

        # Right panel: Structure C absorber lateral field
        dat_abs = _try_path("cut_C_efield_abs.dat")
        if dat_abs or "C" in parsed_21v:
            if dat_abs:
                rx_c, ey_c = parse_dat(dat_abs)
                ekv_c = ey_c / 1e3
            else:
                rx_c, ey_c = parsed_21v["C"].cutline_horizontal(1.265, "efield", semiconductor_only=True, n_pts=300)
                ekv_c = ey_c / 1e3
            ax2.plot(rx_c, ekv_c, color="#0D9488", linewidth=2.3, label="ATLAS 结构 C 吸收层 (y=1.265 μm)")
            ax2.axhline(155.0, color="#1E6B9B", linestyle="--", linewidth=1.2, label="文献 Fig.3(b) 中心场 (155 kV/cm)")
            ax2.axhline(34.5, color="#D94F3D", linestyle=":", linewidth=1.5, label="文献 Fig.3(b) 边缘场 (34.5 kV/cm)")
            summary["simulated"]["center_field_C_abs_kV_cm"] = round(float(ekv_c[0]), 2)
            summary["simulated"]["edge_field_C_abs_kV_cm"] = round(float(ekv_c[-1]), 2)
        else:
            ax2.text(0.5, 0.5, "未找到结构 C 吸收层电场数据", ha="center", va="center", transform=ax2.transAxes)
        ax2.set_xlabel("径向半径 r (μm)", fontsize=10.5)
        ax2.set_ylabel("吸收层电场强度 |E| (kV/cm)", fontsize=10.5)
        ax2.set_title("(b) 结构 C 在 −21 V 下的 InGaAs 吸收层横向电场", fontsize=11.5, fontweight="bold")
        ax2.grid(True, linestyle="--", alpha=0.35)
        ax2.legend(fontsize=8.8)
        fig.savefig(os.path.join(FIG_DIR, "fig02_lateral_efield.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    # 2. Vertical 1D physics (Band, E-field, Carriers, Gen/Recomb) -> fig03_band_and_vertical.png
    p_a0 = _try_path("A_0V.str")
    p_a16 = _try_path("A_16V.str")
    p_a21 = _try_path("A_21V.str")
    p_ap21 = _try_path("A_photo_21V.str") or _try_path("A_photo_21V_noimp.str")
    if p_a0 and p_a21:
        st0 = parse_str(p_a0)
        st21 = parse_str(p_a21)
        st16 = parse_str(p_a16) if p_a16 else None
        stp21 = parse_str(p_ap21) if p_ap21 else None

        fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.0), constrained_layout=True)
        # (a) Band diagram at r=0.5 um
        y0, ec0 = st0.cutline_vertical(0.5, "conduction_band", 0.15, 2.2)
        _, ev0 = st0.cutline_vertical(0.5, "valence_band", 0.15, 2.2)
        y21, ec21 = st21.cutline_vertical(0.5, "conduction_band", 0.15, 2.2)
        _, ev21 = st21.cutline_vertical(0.5, "valence_band", 0.15, 2.2)
        axes[0, 0].plot(y0, ec0, "--", color="#64748B", label="Ec (0 V)")
        axes[0, 0].plot(y0, ev0, ":", color="#64748B", label="Ev (0 V)")
        axes[0, 0].plot(y21, ec21, "-", color="#1E6B9B", linewidth=2, label="Ec (−21 V)")
        axes[0, 0].plot(y21, ev21, "-", color="#D94F3D", linewidth=2, label="Ev (−21 V)")
        axes[0, 0].set_title("(a) 结构 A 中心轴向能带图（含 30 nm InAlGaAs 渐变层）", fontsize=11, fontweight="bold")
        axes[0, 0].set_xlabel("深度 y (μm)")
        axes[0, 0].set_ylabel("能量 (eV)")
        axes[0, 0].legend(fontsize=8.5)
        axes[0, 0].grid(True, alpha=0.3)

        # (b) Vertical E-field
        ye21, ef21 = st21.cutline_vertical(0.5, "efield", 0.15, 2.1, n_pts=500)
        axes[0, 1].plot(ye21, ef21 / 1e3, color="#D94F3D", linewidth=2, label=f"−21 V (M={np.interp(1.644, ye21, ef21)/1e3:.0f} kV/cm)")
        summary["simulated"]["vertical_M_21V_kV_cm"] = round(float(np.interp(1.644, ye21, ef21) / 1e3), 2)
        summary["simulated"]["vertical_abs_21V_kV_cm"] = round(float(np.interp(1.265, ye21, ef21) / 1e3), 2)
        summary["simulated"]["vertical_spacer_21V_kV_cm"] = round(float(np.interp(1.540, ye21, ef21) / 1e3), 2)
        if st16:
            ye16, ef16 = st16.cutline_vertical(0.5, "efield", 0.15, 2.1, n_pts=500)
            axes[0, 1].plot(ye16, ef16 / 1e3, color="#1E6B9B", linewidth=1.8, linestyle="--", label=f"−16 V (M={np.interp(1.644, ye16, ef16)/1e3:.0f} kV/cm)")
        axes[0, 1].axvspan(1.48, 1.60, color="#FDBA74", alpha=0.25, label="双电荷层区")
        axes[0, 1].axvspan(1.60, 1.688, color="#86EFAC", alpha=0.30, label="88 nm 倍增层")
        axes[0, 1].set_title("(b) 纵向电场剖面：双电荷层阶梯控场", fontsize=11, fontweight="bold")
        axes[0, 1].set_xlabel("深度 y (μm)")
        axes[0, 1].set_ylabel("|E| (kV/cm)")
        axes[0, 1].legend(fontsize=8.5)
        axes[0, 1].grid(True, alpha=0.3)

        # (c) Carrier densities at -21 V (dark vs illuminated)
        yn, n21 = st21.cutline_vertical(0.5, "electron_conc", 0.15, 2.1)
        _, p21 = st21.cutline_vertical(0.5, "hole_conc", 0.15, 2.1)
        axes[1, 0].semilogy(yn, np.maximum(n21, 1e4), color="#1E6B9B", linestyle="--", label="n 暗态 (−21 V)")
        axes[1, 0].semilogy(yn, np.maximum(p21, 1e4), color="#D94F3D", linestyle="--", label="p 暗态 (−21 V)")
        if stp21:
            ynp, np21 = stp21.cutline_vertical(0.5, "electron_conc", 0.15, 2.1)
            _, pp21 = stp21.cutline_vertical(0.5, "hole_conc", 0.15, 2.1)
            axes[1, 0].semilogy(ynp, np.maximum(np21, 1e4), color="#1E6B9B", linewidth=2, label="n 1310nm光照")
            axes[1, 0].semilogy(ynp, np.maximum(pp21, 1e4), color="#D94F3D", linewidth=2, label="p 1310nm光照")
        axes[1, 0].set_title("(c) −21 V 暗态与 1310 nm 光照载流子浓度分布", fontsize=11, fontweight="bold")
        axes[1, 0].set_xlabel("深度 y (μm)")
        axes[1, 0].set_ylabel(r"载流子浓度 ($\mathrm{cm}^{-3}$)")
        axes[1, 0].legend(fontsize=8.5)
        axes[1, 0].grid(True, which="both", alpha=0.3)

        # (d) Photogeneration, Impact, BBT rates
        rate_src = stp21 if stp21 is not None else st21
        for fname, lbl, col in [
            ("impact_gen", "碰撞电离产生率 (−21 V)", "#D94F3D"),
            ("u_bbt", "带间隧穿 BBT 产生率 (−21 V)", "#7C3AED"),
        ]:
            if rate_src.get_field(fname) is not None and np.max(np.abs(rate_src.get_field(fname))) > 0:
                yr, rr = rate_src.cutline_vertical(0.5, fname, 0.5, 2.0)
                axes[1, 1].semilogy(yr, np.maximum(np.abs(rr), 1e10), color=col, linewidth=1.8, label=lbl)
        if stp21 and stp21.get_field("photogen") is not None:
            yp, pg = stp21.cutline_vertical(0.5, "photogen", 0.5, 2.0)
            axes[1, 1].semilogy(yp, np.maximum(np.abs(pg), 1e10), color="#0D9488", linewidth=2.0, label="光生载流子率 (1310 nm)")
        axes[1, 1].set_title("(d) 产生/雪崩/隧穿速率纵向分布", fontsize=11, fontweight="bold")
        axes[1, 1].set_xlabel("深度 y (μm)")
        axes[1, 1].set_ylabel(r"产生率 ($\mathrm{cm}^{-3}\cdot\mathrm{s}^{-1}$)")
        axes[1, 1].legend(fontsize=8.5)
        axes[1, 1].grid(True, which="both", alpha=0.3)

        fig.savefig(os.path.join(FIG_DIR, "fig03_band_and_vertical.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    # 3. Dark I-V & Decomposition -> fig04_dark_iv.png
    dark_logs = {k: _try_path(f"{k}_dark.log") for k in ("A", "B", "C")}
    dark_cal = _try_path("A_dark_cal.log")
    decomp_logs = {
        "仅 SRH + Auger": _try_path("A_dark_srh_only.log"),
        "+ TAT + BBT 隧穿": _try_path("A_dark_tun_only.log"),
        "+ 侧壁复合 (无雪崩)": _try_path("A_dark_noimpact.log"),
        "校准 Selberherr (含雪崩)": dark_cal,
        "名义体 Selberherr (~15V 击穿)": dark_logs["A"],
    }
    if any(dark_logs.values()) or dark_cal:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), constrained_layout=True)
        for k, col, ls in [("A", "#1E6B9B", "-"), ("B", "#D94F3D", "--"), ("C", "#0D9488", "-.")]:
            if dark_logs[k]:
                v, i = extract_iv(dark_logs[k])
                ax1.semilogy(v, np.maximum(i, 1e-16), linewidth=2.0, color=col, linestyle=ls,
                             label=f"名义 Selberherr 结构 {k} (至 −{v.max():.2f}V)")
                summary["simulated"][f"Idark_{k}_nominal_maxV_V"] = round(float(v.max()), 2)
                summary["simulated"][f"Idark_{k}_14p5V_nA"] = round(float(np.interp(14.5, v, i) * 1e9), 3)
        if dark_cal:
            vc, ic = extract_iv(dark_cal)
            ax1.semilogy(vc, np.maximum(ic, 1e-16), linewidth=2.4, color="#7C3AED",
                         label=f"死区校准 Selberherr 结构 A (至 −{vc.max():.2f}V)")
            if vc.max() >= 21.0:
                summary["simulated"]["Idark_A_cal_21V_nA"] = round(float(np.interp(21.0, vc, ic) * 1e9), 3)
            summary["simulated"]["Vbr_A_cal_V"] = round(float(vc.max()), 2)
        ax1.scatter([21.0], [200e-9], color="black", marker="*", s=130, zorder=6, label="文献实测 A @ −21 V (~200 nA)")
        ax1.set_title("(a) 结构 A/B/C 暗电流对比：名义 −15 V 早击穿 vs 死区校准", fontsize=11.0, fontweight="bold")
        ax1.set_xlabel("反向偏压 |V| (V)")
        ax1.set_ylabel("暗电流 |I_dark| (A)")
        ax1.grid(True, which="both", alpha=0.35)
        ax1.legend(fontsize=8.5)

        dcols = ["#94A3B8", "#F59E0B", "#10B981", "#7C3AED", "#1E6B9B"]
        for (lbl, p), col in zip(decomp_logs.items(), dcols):
            if p:
                v, i = extract_iv(p)
                ax2.semilogy(v, np.maximum(i, 1e-16), linewidth=2.0, color=col, label=lbl)
                if "SRH + Auger" in lbl and v.max() >= 21.0:
                    summary["simulated"]["Idark_srh_21V_nA"] = round(float(np.interp(21.0, v, i) * 1e9), 4)
                elif "BBT" in lbl and v.max() >= 21.0:
                    summary["simulated"]["Idark_tun_21V_nA"] = round(float(np.interp(21.0, v, i) * 1e9), 4)
                elif "侧壁" in lbl and v.max() >= 21.0:
                    summary["simulated"]["Idark_noimp_21V_nA"] = round(float(np.interp(21.0, v, i) * 1e9), 4)
        ax2.scatter([21.0], [200e-9], color="black", marker="*", s=130, zorder=6, label="文献实测 (~200 nA)")
        ax2.set_title("(b) 结构 A 暗电流四大物理机制逐级拆解", fontsize=11.0, fontweight="bold")
        ax2.set_xlabel("反向偏压 |V| (V)")
        ax2.set_ylabel("暗电流 |I_dark| (A)")
        ax2.grid(True, which="both", alpha=0.35)
        ax2.legend(fontsize=8.3)
        fig.savefig(os.path.join(FIG_DIR, "fig04_dark_iv.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    # 4. 1310 nm Photoresponsivity & Native Avalanche Gain -> fig05_photo_gain.png
    p_noimp = _try_path("A_photo_noimpact.log")
    p_imp = _try_path("A_photo_impact.log")
    p_imp_nom = _try_path("A_photo_impact_nominal.log")
    if p_noimp and (p_imp or p_imp_nom):
        vn, ino = extract_iv(p_noimp)
        dark_ref_p = dark_cal or _try_path("A_dark_noimpact.log")
        if dark_ref_p:
            vd, idark = extract_iv(dark_ref_p)
            idark_n = np.interp(vn, vd, idark)
        else:
            idark_n = np.zeros_like(vn)
        iph_no = np.maximum(ino - idark_n, 1e-18)
        r_no_curve = iph_no / P_OPT_1UW
        r0_unity = float(np.interp(21.0, vn, r_no_curve)) if vn.max() >= 21.0 else float(np.max(r_no_curve))
        summary["simulated"]["R0_unity_A_W"] = round(r0_unity, 4)

        # Punch-through voltage Vpt (where R crosses 50% of R0)
        idx_pt = np.where(r_no_curve >= 0.5 * r0_unity)[0]
        if len(idx_pt) > 0:
            summary["simulated"]["Vpt_V"] = round(float(vn[idx_pt[0]]), 2)

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), constrained_layout=True)
        ax1.plot(vn, r_no_curve, "--", color="#64748B", linewidth=2.0, label=rf"无雪崩一次响应 ($R_0$={r0_unity:.3f} A/W)")

        if p_imp_nom:
            vnom, inom = extract_iv(p_imp_nom)
            if dark_logs["A"]:
                vdn, idn = extract_iv(dark_logs["A"])
                idark_nom = np.interp(vnom, vdn, idn)
            else:
                idark_nom = np.zeros_like(vnom)
            iph_nom = np.maximum(inom - idark_nom, 1e-18)
            r_nom = iph_nom / P_OPT_1UW
            g_nom = r_nom / max(r0_unity, 1e-12)
            summary["simulated"]["Vbr_photo_nominal_V"] = round(float(vnom.max()), 2)
            ax1.plot(vnom, r_nom, "-.", color="#F59E0B", linewidth=2.0,
                     label=f"名义体 Selberherr (至 −{vnom.max():.2f}V 早击穿)")
            ax2.semilogy(vnom, np.maximum(g_nom, 0.1), "-.", color="#F59E0B", linewidth=2.0,
                         label=f"名义体 Selberherr (至 −{vnom.max():.2f}V)")

        if p_imp:
            vi, iimp = extract_iv(p_imp)
            if dark_ref_p:
                vd, idark = extract_iv(dark_ref_p)
                idark_i = np.interp(vi, vd, idark)
            else:
                idark_i = np.zeros_like(vi)
            iph_im = np.maximum(iimp - idark_i, 1e-18)
            r_imp = iph_im / P_OPT_1UW
            gain = r_imp / max(r0_unity, 1e-12)
            if vi.max() >= 16.0:
                summary["simulated"]["gain_16V"] = round(float(np.interp(16.0, vi, gain)), 3)
                summary["simulated"]["resp_16V_A_W"] = round(float(np.interp(16.0, vi, r_imp)), 3)
            if vi.max() >= 21.0:
                summary["simulated"]["gain_21V"] = round(float(np.interp(21.0, vi, gain)), 3)
                summary["simulated"]["resp_21V_A_W"] = round(float(np.interp(21.0, vi, r_imp)), 3)
            summary["simulated"]["Vbr_photo_cal_V"] = round(float(vi.max()), 2)
            ax1.plot(vi, r_imp, "-", color="#1E6B9B", linewidth=2.3, label="死区校准 Selberherr 响应度 R(V)")
            ax2.semilogy(vi, np.maximum(gain, 0.1), color="#0D9488", linewidth=2.3, label="死区校准原生雪崩增益 M(V)")

        ax1.scatter([21.0], [3.4], color="#D94F3D", marker="*", s=130, zorder=6, label="文献实测 −21 V (~3.4 A/W)")
        ax1.set_title("(a) 1310 nm 光响应度与穿通特性（P_opt = 1 μW）", fontsize=11.5, fontweight="bold")
        ax1.set_xlabel("反向偏压 |V| (V)")
        ax1.set_ylabel("响应度 R (A/W)")
        ax1.set_ylim(0, 12)
        ax1.grid(True, alpha=0.35)
        ax1.legend(fontsize=8.5)

        ax2.scatter([16.0, 21.0], [2.5, 5.8], color="#D94F3D", marker="D", s=75, edgecolor="black", zorder=6,
                    label="文献实测增益 (2.5 @ −16V, 5.8 @ −21V)")
        ax2.set_title("(b) 雪崩倍增因子 M(V) 曲线与实验对标", fontsize=11.5, fontweight="bold")
        ax2.set_xlabel("反向偏压 |V| (V)")
        ax2.set_ylabel("雪崩增益 M")
        ax2.set_ylim(0.5, 50)
        ax2.grid(True, which="both", alpha=0.35)
        ax2.legend(fontsize=8.5)
        fig.savefig(os.path.join(FIG_DIR, "fig05_photo_gain.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    # 5. Small-signal AC bandwidth & Heterojunction Ablation -> fig06_ac_bandwidth.png
    ac_files = {
        "-16V, 12.6 nW": (_try_path("A_ac_16V_12p6nW.log"), "#1E6B9B", "-"),
        "-16V, 20 uW": (_try_path("A_ac_16V_20uW.log"), "#1E6B9B", "--"),
        "-21V, 12.6 nW": (_try_path("A_ac_21V_12p6nW.log"), "#D94F3D", "-"),
        "-21V, 20 uW": (_try_path("A_ac_21V_20uW.log"), "#D94F3D", "--"),
    }
    abrupt_21 = _try_path("A_ac_abrupt_21V_20uW.log") or _try_path("A_ac_abrupt_21V_12p6nW.log")
    dual12_21 = _try_path("A_dual12_ac_21V.log")
    if any(v[0] for v in ac_files.values()):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), constrained_layout=True)
        for lbl, (p, col, ls) in ac_files.items():
            if not p:
                continue
            f, mag, _ = extract_ac_phot(p)
            ref = float(np.interp(1e8, f, mag))
            db = 20.0 * np.log10(np.maximum(mag, 1e-30) / max(ref, 1e-30))
            bw = find_3db_bw(f, mag, ref_hz=1e8)
            summary["simulated"][f"bw_{lbl}_GHz"] = round(bw, 3)
            ax1.semilogx(f / 1e9, db, color=col, linestyle=ls, linewidth=2.1, label=f"{lbl} (f_-3dB={bw:.2f} GHz)")
        ax1.axhline(-3.0, color="#0F172A", linestyle=":", linewidth=1.3, label="−3 dB 线")
        ax1.scatter([22.5, 15.0], [-3.0, -3.0], color=["#1E6B9B", "#D94F3D"], marker="D", s=65, edgecolor="black",
                    zorder=6, label="文献实测 (22.5 / 15 GHz)")
        ax1.set_title("(a) 1310 nm 小信号频率响应（30 nm 渐变层 + 50 Ω 负载，无雪崩）", fontsize=10.8, fontweight="bold")
        ax1.set_xlabel("调制频率 f (GHz)")
        ax1.set_ylabel("归一化相对响应 (dB)")
        ax1.set_ylim(-22, 2)
        ax1.grid(True, which="both", alpha=0.35)
        ax1.legend(fontsize=8.3)

        # Right panel: Graded vs Abrupt Heterojunction Ablation (normalized to unblocked 30nm graded low-freq ref at matching power)
        p_grad21 = ac_files["-21V, 20 uW"][0]
        p_grad21_low = ac_files["-21V, 12.6 nW"][0]
        ref_20uW = None
        ref_12nW = None
        if p_grad21:
            f, mag, _ = extract_ac_phot(p_grad21)
            ref_20uW = float(np.interp(1e8, f, mag))
            db = 20.0 * np.log10(np.maximum(mag, 1e-30) / max(ref_20uW, 1e-30))
            bw_g = find_3db_bw(f, mag, ref_hz=1e8)
            ax2.semilogx(f / 1e9, db, color="#0D9488", linewidth=2.3, label=f"30 nm 渐变层 (−21V, 20 uW, {bw_g:.2f} GHz)")
        if p_grad21_low:
            fl, magl, _ = extract_ac_phot(p_grad21_low)
            ref_12nW = float(np.interp(1e8, fl, magl))
        if dual12_21:
            fd, magd, _ = extract_ac_phot(dual12_21)
            refd = ref_20uW if ref_20uW else float(np.interp(1e8, fd, magd))
            dbd = 20.0 * np.log10(np.maximum(magd, 1e-30) / max(refd, 1e-30))
            bw_d = find_3db_bw(fd, magd, ref_hz=1e8)
            summary["simulated"]["bw_dual12_21V_20uW_GHz"] = round(bw_d, 3)
            ax2.semilogx(fd / 1e9, dbd, color="#F59E0B", linestyle="-.", linewidth=2.0, label=f"双 12 nm 3 步离散渐变 ({bw_d:.2f} GHz)")
        if abrupt_21:
            fa, maga, _ = extract_ac_phot(abrupt_21)
            is_12nW = "12p6nW" in abrupt_21
            ref_match = (ref_12nW if (is_12nW and ref_12nW) else ref_20uW) or float(np.interp(1e8, fa, maga))
            dba = 20.0 * np.log10(np.maximum(maga, 1e-30) / max(ref_match, 1e-30))
            bw_a_self = find_3db_bw(fa, maga, ref_hz=1e8)
            summary["simulated"]["bw_abrupt_21V_dc_drop_dB"] = round(float(dba[0]), 2)
            summary["simulated"]["bw_abrupt_21V_self_tail_GHz"] = round(bw_a_self, 3)
            pwr_lbl = "12.6 nW" if is_12nW else "20 uW"
            ax2.semilogx(fa / 1e9, dba, color="#D94F3D", linestyle="--", linewidth=2.1,
                         label=f"无渐变层突变结 ({pwr_lbl}: @0.1GHz 已掉 {dba[0]:.1f} dB, <0.1 GHz)")
        ax2.axhline(-3.0, color="#0F172A", linestyle=":", linewidth=1.3)
        ax2.set_title("(b) 异质结消融对比（−21 V）：相对无势垒基准响应", fontsize=10.8, fontweight="bold")
        ax2.set_xlabel("调制频率 f (GHz)")
        ax2.set_ylabel("归一化相对响应 (dB)")
        ax2.set_ylim(-25, 2)
        ax2.grid(True, which="both", alpha=0.35)
        ax2.legend(fontsize=8.5)
        fig.savefig(os.path.join(FIG_DIR, "fig06_ac_bandwidth.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    # 6. C-V extraction & RC Bandwidth Limit -> fig07_cv_and_rc.png
    p_cv = _try_path("A_cv_1MHz.log")
    if p_cv:
        vcv, cap = extract_cv(p_cv)
        cap_ff = cap * 1e15
        f_rc_ghz = 1.0 / (2.0 * math.pi * 50.0 * np.maximum(cap, 1e-18)) / 1e9
        if vcv.max() >= 16.0:
            c16 = float(np.interp(16.0, vcv, cap_ff))
            summary["simulated"]["Cj_16V_fF"] = round(c16, 2)
            summary["simulated"]["f_RC_16V_GHz"] = round(1.0 / (2.0 * math.pi * 50.0 * c16 * 1e-15) / 1e9, 2)
        if vcv.max() >= 21.0:
            c21 = float(np.interp(21.0, vcv, cap_ff))
            summary["simulated"]["Cj_21V_fF"] = round(c21, 2)
            summary["simulated"]["f_RC_21V_GHz"] = round(1.0 / (2.0 * math.pi * 50.0 * c21 * 1e-15) / 1e9, 2)

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0), constrained_layout=True)
        ax1.plot(vcv, cap_ff, color="#1E6B9B", linewidth=2.3, label="ATLAS 1 MHz 结电容 C_j(V)")
        ax1.axvline(8.0, color="#F59E0B", linestyle="--", linewidth=1.3, label="穿通耗尽转折点 (~8 V)")
        ax1.scatter([16.0, 21.0], [summary["simulated"]["Cj_16V_fF"], summary["simulated"]["Cj_21V_fF"]],
                    color="#D94F3D", s=65, zorder=5,
                    label=f"−16V: {summary['simulated']['Cj_16V_fF']:.1f} fF | −21V: {summary['simulated']['Cj_21V_fF']:.1f} fF")
        ax1.set_title("(a) 结构 A 1 MHz 小信号 C–V 曲线", fontsize=11.5, fontweight="bold")
        ax1.set_xlabel("反向偏压 |V| (V)")
        ax1.set_ylabel("结电容 C_j (fF)")
        ax1.grid(True, alpha=0.35)
        ax1.legend(fontsize=9)

        ax2.plot(vcv, f_rc_ghz, color="#0D9488", linewidth=2.3, label="ATLAS f_RC = 1 / (2π · 50 Ω · C_j)")
        ax2.axhline(32.0, color="#D94F3D", linestyle="--", linewidth=1.5, label="Chen 等人 Fig.10 提取 RC 极限 (~32 GHz)")
        ax2.scatter([16.0, 21.0], [summary["simulated"]["f_RC_16V_GHz"], summary["simulated"]["f_RC_21V_GHz"]],
                    color="#1E6B9B", s=65, zorder=5,
                    label=f"−16V: {summary['simulated']['f_RC_16V_GHz']:.1f} GHz | −21V: {summary['simulated']['f_RC_21V_GHz']:.1f} GHz")
        ax2.set_title("(b) 50 Ω 负载下的纯 RC 带宽上限对比", fontsize=11.5, fontweight="bold")
        ax2.set_xlabel("反向偏压 |V| (V)")
        ax2.set_ylabel("RC 截止频率 f_RC (GHz)")
        ax2.grid(True, alpha=0.35)
        ax2.legend(fontsize=9)
        fig.savefig(os.path.join(FIG_DIR, "fig07_cv_and_rc.png"), dpi=300, bbox_inches="tight")
        plt.close(fig)

    out_json = os.path.join(BASE_DIR, "verification_summary.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print("Saved summary:", out_json)
    print(json.dumps(summary["simulated"], indent=2, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-geometry", action="store_true", help="Verify .in regions and plot mesa schematics")
    args = parser.parse_args()
    if args.check_geometry:
        ok = check_all_geometries()
        raise SystemExit(0 if ok else 1)
    run_full_analysis()
