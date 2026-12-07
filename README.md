# 双电荷层 InGaAs/InAlAs SACM-APD 器件 TCAD 仿真与汇报工程

本项目对应半导体器件课程实验第 4 小组课题，基于 **Silvaco ATLAS 5.26.1.R** 从零构建独立可运行仿真套件，目标复现并分析 **Chen 等人（*IEEE JSTQE*, 2018, DOI: `10.1109/JSTQE.2017.2731938`）** 报道的 1310 nm 顶入射双电荷层（UCL + LCL）InGaAs/InAlAs 台面雪崩光电二极管（APD，含结构 A/B/C）。

> **运行环境说明**：本机 Silvaco SFLM 许可证已于 `2025-11-14` 过期，因此仿真运行与后处理脚本已解耦打包于 [`apd_sim/`](apd_sim/)，可直接在具备有效 Silvaco 授权的队友机器上执行；同时，结合队友已完成的阶段性基线数据与机理分析图，已使用本地 WPS 排版并渲染完成 16 页完整汇报 PPTX（未跑批高阶物理量以虚线占位框标注并精确对应待运行脚本）。

---

## 目录结构

```text
proj4/
├── README.md                                     # 项目总览与运行说明
├── .gitignore                                    # 排除 __pycache__、预览图与临时输出
├── 双电荷层InGaAs_InAlAs_APD_优化汇报.pptx        # 16 页汇报 PPT（WPS 渲染校准完毕）
├── docs/                                         # 原始参考文档与基线素材（只读保留）
│   ├── Silvaco TCAD instruction(1).pdf           # 课程 TCAD 指导书
│   └── InAlAs APD 仿真.pptx                      # 队友早期阶段性仿真汇总（9 页基线数据）
├── apd_sim/                                      # 独立 Silvaco ATLAS 仿真与自动化后处理套件
│   ├── 01_struct_A.in                            # 结构 A：双电荷层 + 深台面刻蚀（含 50 nm 侧壁加密网格）
│   ├── 02_struct_B.in                            # 结构 B：浅刻蚀对照结构
│   ├── 03_struct_C.in                            # 结构 C：三台面（30/45/65 μm）对照结构
│   ├── 04a_A_dark_srh.in                         # 暗电流拆解 ①：仅 SRH + Auger 体复合基线
│   ├── 04b_A_dark_tun.in                         # 暗电流拆解 ②：叠加 TRAP.TUNNEL + BBT.KANE
│   ├── 04c_A_dark_noimp.in                       # 暗电流拆解 ③：叠加台面侧壁表面复合 s=2e4 cm/s
│   ├── 05a_A_photo_noimp.in                      # 1310 nm 光响应（无碰撞电离，测一次响应度 R0）
│   ├── 05b_A_photo_imp.in                        # 1310 nm 光响应（开启 InAlAs Selberherr 原生倍增）
│   ├── 06_A_ac_bandwidth.in                      # AC 小信号频率响应（30 nm InAlGaAs 渐变层 + 50 Ω 负载 + 雪崩）
│   ├── 07_A_ac_abrupt_ablation.in                # AC 消融对照（突变异质结对比带宽退化）
│   ├── 08_A_cv.in                                # 结电容 C-V 扫描（验证耗尽与穿通特征）
│   ├── 09_deckbuild_extract.in                   # DeckBuild 参数自动提取脚本
│   ├── run_all.bat                               # Windows 一键顺序批处理运行脚本
│   ├── README_给队友的运行说明.md                 # 队友端运行步骤、依赖与文件回传指南
│   ├── parse_silvaco.py                          # Silvaco .log / .str 解析器
│   ├── analyze_and_plot.py                       # 批量生成标准科研对比图与汇总指标
│   ├── build_ppt.py                              # 全量跑批数据回填后自动更新汇报 PPT 的脚本
│   └── figures/
│       └── fig00_epitaxy_mesa_schematics.png     # 结构 A/B/C 外延层与台面截面示意图
└── slides/                                       # 16 页汇报 PPT 构建、作图与 WPS 渲染工具链
    ├── extract_teammate_plots.py                 # 从队友基线 PPTX 提取数据重绘高清 300 DPI 图表
    ├── make_physics_diagrams.py                  # 绘制双电荷层电场调控与异质结能带渐变物理示意图
    ├── build_optimized_pptx.py                   # 生成 16 页汇报 PPT（含讲稿备注与待跑批占位框）
    ├── render_via_wps.ps1                        # 调用本地 WPS (KWPP.Application) 导出 1080p 预览并安全退出
    └── assets/                                   # 汇报插入的 7 张高清配图（300 DPI / 高分辨率原图）
```

---

## 核心指标对标进度（vs. Chen et al., *IEEE JSTQE* 2018）

| 性能维度 | 考核指标 | Chen 等人文献 | 当前队友基线 | 当前状态 | 对应 `apd_sim/` 闭环脚本 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| 台面边缘电场 | 结构 A (-21 V) | 618 kV/cm | 668 kV/cm (+8.1%) | ✅ 趋势吻合 | `01_struct_A.in` |
| 台面边缘电场 | 结构 B (-21 V) | 825 kV/cm | 827 kV/cm (+0.2%) | ✅ 精准复现 | `02_struct_B.in` |
| 台面边缘电场 | 结构 C (-21 V) | 640 kV/cm | 668 kV/cm (+4.4%) | ✅ 趋势吻合 | `03_struct_C.in` |
| 吸收层边缘场 | 结构 C (y=1.265) | ~70 kV/cm | 13.4 kV/cm | ⚠️ 需校准 | `03_struct_C.in` (UCL 剂量微调) |
| 一次响应度 | 1310 nm $R_0$ | ~0.58 A/W | 0.587 A/W (+1.2%) | ✅ 精准复现 | `05a_A_photo_noimp.in` |
| 雪崩增益 $M$ | -16 V / -21 V | 2.5 / 5.8 | 3.36 (+34%) / 5.8\* | ⚠️ 需原生求解 | `05b_A_photo_imp.in` (Selberherr) |
| 暗电流 $I\text{-}V$ | 结构 A @ -21 V | ~200 nA | 0.125 nA (低 ~3 数量级) | ⏳ 缺漏电模型 | `04a`–`04c` (TAT + BBT + 侧壁复合) |
| 3 dB 带宽 | -16 V / -21 V | 22.5 / 15.0 GHz | 0.39 / 0.47 GHz (基线) | ⏳ 缺渐变/负载 | `06_A_ac_bandwidth.in`, `07`, `08_A_cv.in` |

\* 注：基线汇报中 -21 V 响应度 3.40 A/W 系由无雪崩基准乘以实测增益 5.8 计算得到；增益校准后 -21 V 简化带宽估算为 11.1 GHz。

---

## 队友机器运行步骤（有 Silvaco 授权环境）

详细说明见 [`apd_sim/README_给队友的运行说明.md`](apd_sim/README_给队友的运行说明.md)，简要流程如下：

1. 进入 `apd_sim/` 目录，确认系统环境变量已包含 Silvaco `deckbuild`（ATLAS 5.26.1.R）。
2. 双击或在终端运行批量仿真脚本：
   ```bat
   cd apd_sim
   run_all.bat
   ```
3. 仿真完成后生成各类 `.log` 与 `.str` 输出文件，接着运行 Python 数据解析与绘图脚本：
   ```bash
   python analyze_and_plot.py
   ```
4. 将生成的图表与数据回填并更新最终版 PPT（可选，亦可直接对应替换 `双电荷层InGaAs_InAlAs_APD_优化汇报.pptx` 中的虚线占位页）：
   ```bash
   python build_ppt.py
   ```
