# 双电荷层 InGaAs/InAlAs APD（Chen et al., IEEE JSTQE 2018）Silvaco TCAD 仿真运行说明

本目录为从零独立编写的完整 Silvaco ATLAS 仿真工程，直接复现 **Chen et al., IEEE JSTQE 2018**（DOI: `10.1109/JSTQE.2017.2731938`）中的 A / B / C 三种台面结构及光电/暗电流/高速带宽特性。

---

## 一、目录文件清单

| 文件 | 用途 | 关键输出 |
| :--- | :--- | :--- |
| `01_struct_A.in` | 结构 A（双台面深刻蚀穿过上电荷层 UCL）建网与暗态 I–V | `A_0V.str`, `A_16V.str`, `A_21V.str`, `A_dark.log` |
| `02_struct_B.in` | 结构 B（双台面浅刻蚀停于 UCL 上方）建网与暗态 I–V | `B_0V.str`, `B_16V.str`, `B_21V.str`, `B_dark.log` |
| `03_struct_C.in` | 结构 C（三台面 30/45/65 µm）建网与暗态 I–V | `C_0V.str`, `C_16V.str`, `C_21V.str`, `C_dark.log` |
| `04a_A_dark_srh.in` / `04b` / `04c` | 结构 A 暗电流 4 机制逐级拆解（SRH → +TAT/BBT → +侧壁） | `A_dark_srh_only.log`, `A_dark_tun_only.log`, `A_dark_noimpact.log` |
| `05a_A_photo_noimp.in` / `05b_A_photo_imp.in` | 1310 nm 光照响应（无碰撞电离 vs 原生 Selberherr 雪崩） | `A_photo_noimpact.log`, `A_photo_impact.log`, `A_photo_16V/21V.str` |
| `06_A_ac_bandwidth.in` | 小信号交流频响（50 Ω 负载 + 原生雪崩，0.1–100 GHz） | `A_ac_16V_12p6nW/20uW.log`, `A_ac_21V_12p6nW/20uW.log` |
| `07_A_ac_abrupt_ablation.in` | 异质结消融实验（去除 30 nm InAlGaAs 渐变层） | `A_abrupt_21V.str`, `A_ac_abrupt_16V/21V_20uW.log` |
| `08_A_cv.in` | 1 MHz 小信号 C–V 提取（结电容检查） | `A_cv_1MHz.log` |
| `09_deckbuild_extract.in` | （可选）DeckBuild 一维切线导出脚本 | `cut_*.dat` |
| `run_all.bat` | 一键顺序运行 `01`–`08` 并调用 Python 出图与生成 PPT | `*.out`, `figures/*.png` |
| `parse_silvaco.py` | Silvaco SSF `.log` / `.str` / `.dat` 原生解析模块 | — |
| `analyze_and_plot.py` | 自动提取指标、对标文献并生成 6 张汇报用图 | `verification_summary.json`, `figures/fig01..fig06.png` |
| `build_ppt.py` | 自动生成全新 11 页 16:9 汇报 PPT | `..\双电荷层InGaAs_InAlAs_APD_TCAD仿真报告.pptx` |

---

## 二、在有 Silvaco 正版授权的电脑上怎么跑

### 方法 A：命令行一键全自动运行（最省事）
1. 将整个 `apd_sim` 文件夹拷贝到装有 **Silvaco TCAD（ATLAS）** 且许可证正常的电脑。
2. 双击运行 **`run_all.bat`**（若 Silvaco 安装在非默认路径，用记事本打开 `run_all.bat` 把顶部的 `SILVACO_ROOT` 改成实际安装目录，如 `C:\sedatools`）。
3. 预计总耗时约 **3–10 分钟**，窗口结束前会自动检查错误并尝试调用 Python 绘图。

### 方法 B：在 DeckBuild GUI 中手动逐个运行
1. 打开 **DeckBuild**，工作目录切换到 `apd_sim`。
2. 依次打开并运行 `01_struct_A.in` 到 `08_A_cv.in`（`01`–`08` 均为纯数字坐标，不依赖变量替换）。
3. （可选）再在 DeckBuild 中运行 `09_deckbuild_extract.in` 导出 `.dat` 切线文件。

---

## 三、跑完后如何校验与出图

1. 若队友电脑有 Python（需 `numpy`, `matplotlib`, `python-pptx`），在 `apd_sim` 目录下运行：
   ```bat
   python analyze_and_plot.py
   python build_ppt.py
   ```
2. **或者直接把 `apd_sim` 里新生成的 `.str`、`.log`、`.out`（以及可选 `.dat`）打包发回给我**，我这边直接帮你做数值校核、微调校准参数、画好 6 张高清图并生成/检查最终 PPT！

---

## 四、快速调参校准速查表（如某项指标与文献有小偏差）

- **边缘场 / 中心场微调**（在 `01`–`03` 及 `04`–`08` 中同步修改）：
  - 上电荷层 UCL `region=16`（结构 B 为 `region=18`，结构 C 为 `region=18`）掺杂：`accept=5.0e17`（调高会进一步压低吸收层场并改变 A/C 边缘场差）。
  - 下电荷层 LCL `region=20`（结构 C 为 `region=22`）掺杂：`accept=1.35e18`（直接控制中心峰值场与击穿电压 $V_{br}$）。
- **雪崩增益 $M(-16\text{ V}) \approx 2.5, M(-21\text{ V}) \approx 5.8$ 微调**（`01`–`03`, `05`–`07`）：
  - `impact material=InAlAs selb` 中的 `bn1/bn2`（当前 `2.75e6`）和 `bp1/bp2`（当前 `3.55e6`）：增大 `bn`/`bp` 降低增益、提高 $V_{br}$；减小则提高增益。
- **一次响应度 $R_0 \approx 0.58\text{ A/W}$ 微调**（`05`–`07`）：
  - 调整 `InGaAs` 的 `imag.index=0.123`（物理范围 `0.11–0.13`）。
- **−21 V 暗电流 $\approx 200\text{ nA}$ 微调**（`01`–`03`）：
  - 侧壁复合速度 `interface s.n=2.0e4 s.p=2.0e4` 控制中偏压暗电流平台；
  - `InAlAs` / `InGaAs` 上的 `bbt.a_kane`、`bbt.b_kane` 控制近击穿高场隧穿斜率。
