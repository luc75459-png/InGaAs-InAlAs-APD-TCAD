# 双电荷层 InGaAs/InAlAs SACM-APD 器件 TCAD 仿真、全量实测与原论文批判工程

本项目对应半导体器件课程实验第 4 小组课题，基于本机 **Silvaco ATLAS 5.26.1.R** 完成全套独立二维圆柱坐标仿真，定量复现并批判性审计 **Chen 等人（*IEEE JSTQE*, 2018, DOI: `10.1109/JSTQE.2017.2731938`）** 报道的 1310 nm 顶入射双电荷层（UCL + LCL）InGaAs/InAlAs 台面雪崩光电二极管（结构 A/B/C）。

> **最新进度**：本机 **Silvaco ATLAS 5.26.1.R** 已跑完全部结构 A/B/C 仿真、暗电流四大机理逐级拆解、1310 nm 光响应与死区校准原生雪崩增益、渐变层 vs 突变结 AC 带宽消融实验与 C–V 结电容提取；全部高清实测图（`fig00`–`fig07`）、详细物理解读与原论文 5 大批判性审计结论、以及 WPS 校准后的 16 页全数据版汇报 PPTX 均已更新入库。

---

## 核心文档导航

- **汇报成品 PPT**：[`双电荷层InGaAs_InAlAs_APD_优化汇报.pptx`](双电荷层InGaAs_InAlAs_APD_优化汇报.pptx)（16 页 16:9 宽屏，含全套本机实测图表、批判性结论与每页演讲备注）
- **深度物理解读与原论文批判**：[`仿真结果详细解读与原论文批判分析.md`](仿真结果详细解读与原论文批判分析.md)（强烈推荐：包含三方对标表、`fig01`–`fig07` 逐图讲解、5 大原文矛盾铁证及答辩问答话术）
- **使用指南**：[`现有成果使用指南.md`](现有成果使用指南.md)
- **定量指标 JSON**：[`apd_sim/verification_summary.json`](apd_sim/verification_summary.json)

---

## 本机 ATLAS 5.26.1.R 实测核对总表（vs. Chen et al. Fig. 1–12）

| 性能维度 | 考核指标 | Chen 等人原文 | 本机 ATLAS 实测 | 核对结论 | 对应图表 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| 倍增层横向场 (CC') | 结构 A 中心 / 台面肩部 (`-21 V`) | **1083** / **618 kV/cm** | **979.2** / **603.7 kV/cm** | ✅ 误差 `-2.3%` | [`fig01`](apd_sim/figures/fig01_mesa_2d_efield.png), [`fig02`](apd_sim/figures/fig02_lateral_efield.png) |
| 倍增层横向场 (CC') | 结构 B 台面肩部 (`-21 V`) | **825 kV/cm** | **819.6 kV/cm** | ✅ 误差 `-0.7%` | [`fig02`](apd_sim/figures/fig02_lateral_efield.png) |
| 倍增层横向场 (CC') | 结构 C 台面肩部 (`-21 V`) | **640 kV/cm** | **597.7 kV/cm** | ✅ 误差 `-6.6%`（最外缘 `416.9`） | [`fig02`](apd_sim/figures/fig02_lateral_efield.png) |
| 吸收层电场 (BB') | 结构 C (`y=1.265`, `-21 V`) | 中心 **155** / 边缘 **34.5 kV/cm** | 中心 **144.5** / 外缘 **149.8 kV/cm** | ⚠️ 中心吻合（`-6.8%`） | [`fig02`](apd_sim/figures/fig02_lateral_efield.png) |
| 纵向隔离场 (AA') | 结构 A Spacer (`-21 V`) | **~380–400 kV/cm** | **381.5 kV/cm** | ✅ 阶梯控场吻合 | [`fig03`](apd_sim/figures/fig03_band_and_vertical.png) |
| 一次响应度 $R_0$ | 1310 nm 单位增益 (`-21 V`) | **~0.584 A/W** | **0.604 A/W** (`Vpt = -9.25 V`) | ✅ 误差 `+3.4%` | [`fig05`](apd_sim/figures/fig05_photo_gain.png) |
| 雪崩击穿与增益 $M$ | $V_{\text{br}}$ / `-16 V` / `-21 V` | **-24.5 V** / **2.5** / **5.8** | 名义：**-14.97 / -14.60 V** 早穿<br>死区校准：**-24.60 V** / **2.77** / **8.21** | ❌ 揭露原文标称掺杂自矛盾 | [`fig05`](apd_sim/figures/fig05_photo_gain.png) |
| 暗电流 $I_{\text{dark}}$ | 结构 A `-14.5 V` / `-21 V` | `~3 nA` / `~200 nA` | `-14.5 V`：**1.46 nA** (B=`3.36 nA`)<br>`-21 V`：**0.162→0.611→1.124→2.281 nA** | ⚠️ 低偏压与 B 突增吻合；`-21 V` 偏低 | [`fig04`](apd_sim/figures/fig04_dark_iv.png) |
| 3 dB 带宽与 C–V | AC (`50 Ω`, 无雪崩) / RC 极限 | `-16V` **22.5** / `-21V` **15.0 GHz**<br>Fig.10 RC **~32 GHz** | `-16 V`：**0.57 GHz** / `-21 V`：**7.28 GHz**<br>突变结：`<0.1 GHz`；`Cj=119.1 fF → 26.7 GHz` | ❌ 揭示势垒瓶颈与 RC 偏乐观 | [`fig06`](apd_sim/figures/fig06_ac_bandwidth.png), [`fig07`](apd_sim/figures/fig07_cv_and_rc.png) |

---

## 目录结构

```text
proj4/
├── README.md                                     # 项目总览与全套实测对标表
├── 仿真结果详细解读与原论文批判分析.md              # 全套实测讲解、5 大原文问题审计与答辩话术
├── 现有成果使用指南.md                              # 成员分工与实操指南
├── .gitignore                                    # 排除 __pycache__、大体积 .str 网格转储与临时输出
├── 双电荷层InGaAs_InAlAs_APD_优化汇报.pptx        # 16 页全实测汇报 PPT（WPS 渲染校准完毕）
├── docs/                                         # 原始课程指导书 PDF 与队友早期基线 PPT（只读保留）
├── apd_sim/                                      # Silvaco ATLAS 5.26.1.R 仿真脚本、.log 结果与作图套件
│   ├── 01_struct_A.in / 01b_struct_A_es21V.in / 01c_A_dark_cal.in
│   ├── 02_struct_B.in / 02b_struct_B_es21V.in
│   ├── 03_struct_C.in / 03b_struct_C_es21V.in
│   ├── 04a_A_dark_srh.in / 04b_A_dark_tun.in / 04c_A_dark_noimp.in
│   ├── 05a_A_photo_noimp.in / 05b_A_photo_imp.in / 05b_A_photo_imp_nominal.in / 05c_A_photo_imp_cal.in
│   ├── 06_A_ac_bandwidth.in / 07_A_ac_abrupt_ablation.in / 07_A_ac_abrupt_noimp.in
│   ├── 08_A_cv.in / 09_deckbuild_extract.in / run_all.bat
│   ├── parse_silvaco.py                          # 已适配 ATLAS 5.26.1.R SSF 2.0 偏移与字段编码
│   ├── analyze_and_plot.py                       # 一键几何校验、输出 verification_summary.json 与 fig00–fig07
│   ├── verification_summary.json                 # 全部实测定量指标汇总
│   ├── *.log                                     # 本机 Silvaco ATLAS 实测曲线原始 .log 数据
│   └── figures/                                  # fig00–fig07 共 8 张 300 DPI 高清仿真图
└── slides/                                       # 16 页汇报 PPT 构建、作图与 WPS 渲染工具链
    ├── extract_teammate_plots.py
    ├── make_physics_diagrams.py
    ├── build_optimized_pptx.py
    ├── render_via_wps.ps1
    └── assets/                                   # 物理机理图与基线对照插图
```

---

## 本地快速复现绘图（无需重新跑 Silvaco）

仓库已包含本机 ATLAS 跑出的关键 `.log` 曲线与 [`verification_summary.json`](apd_sim/verification_summary.json)，直接运行 Python 即可复现图表和 PPT：

```bash
cd apd_sim
python analyze_and_plot.py --check-geometry
python analyze_and_plot.py
cd ..
python slides/build_optimized_pptx.py
```
