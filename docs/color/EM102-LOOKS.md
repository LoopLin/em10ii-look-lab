# 胶片风格拟合记录（2026-12-02）

> 本文件只记录**方法、误差与中性编号映射**。仓库里没有 LUT、没有照片、没有任何可直接写机的参数文件。

## 1. 目标

用相机自己的 RAW/JPEG 样本，把“胶片外观”拆成补丁可写的三个旋钮——3×3 矩阵、256 点影调曲线、Cb/Cr 折线——给出可复现的拟合与验收数字，而不是搬运别人的 LUT。

## 2. 样本与分工

- 23 张真景 + 3 张色卡，每张都有 ORF 与机内 JPG。
- 训练 16 张 / 验证 7 张（按 `i % 3 != 2` 切分）；再从训练集内层留出 1/4，用于选“是否启用六轴”这类开关，避免拿验证集调参。
- 照片属于个人素材，**不随仓库发布**；复现需自备同规格样张。

## 3. 参考外观（本地，不随仓库分发）

- 11 个 32³ `.cube`：线性光进、线性光出（文件名里的 `_sRGB` 指输出色域）。
- 9 张 Hald CLUT PNG：sRGB 进、sRGB 出。
- 来源与许可状态见 [`../legal/LUT-PROVENANCE.md`](../legal/LUT-PROVENANCE.md)。它们只是本地拟合的参考，**不重分发**。

## 4. 管线

1. **参考图解码**：`.cube` 在显示域解码（先反 sRGB 到线性，查表后再编码回 sRGB）；Hald 按“R 变化最快”读取，即 `flat.reshape(l, l, l, 3).transpose(2, 1, 0, 3)`。
2. **模型**：3×3 矩阵（行和 1）→ 256 点影调曲线（作用于 Y）→ Cb/Cr 各 16 点折线 → 可选六轴（6 段三角权重，±60°）。
3. **拟合**：两套都跑——链式贪心（逐段最小二乘/中位估计）与联合交替优化（统一 CIEDE2000 目标、每轮内层打分早停），逐卷取内层更优者。
4. **度量**：显示域 sRGB 的 CIEDE2000，报全图均值与 p90。

## 5. 中性编号与误差

编号只表示拟合顺序，不表示档位含意；参考描述仅用于说明这一卷大致对应什么风格（商标见 `NOTICE`）。

| 编号 | 家族 | 参考描述 | 验证集 ΔE00 |
|---|---|---|---|
| `look-01` | 富士 | astia | 3.43 |
| `look-02` | 富士 | bleach bypass | 2.70 |
| `look-03` | 富士 | classic chrome | 3.27 |
| `look-04` | 富士 | classic neg | 4.47 |
| `look-05` | 富士 | eterna | 2.53 |
| `look-06` | 富士 | nostalgic neg | 4.27 |
| `look-07` | 富士 | pro neg hi | 2.96 |
| `look-08` | 富士 | pro neg std | 2.87 |
| `look-09` | 富士 | provia | 3.00 |
| `look-10` | 富士 | reala ace | 3.18 |
| `look-11` | 富士 | velvia | 3.50 |
| `look-12` | 柯达 | Kodak Ektachrome 100 VS | 2.93 |
| `look-13` | 柯达 | Kodak Ektar 100 | 1.67 |
| `look-14` | 柯达 | Kodak Elite Color 200 | 1.63 |
| `look-15` | 柯达 | Kodak Kodachrome 200 | 3.16 |
| `look-16` | 柯达 | Kodak Kodachrome 64 | 3.79 |
| `look-17` | 柯达 | Kodak Portra 160 | 2.84 |
| `look-18` | 柯达 | Kodak Portra 400 | 3.25 |
| `look-19` | 柯达 | Kodak Portra 400 UC | 3.61 |
| `look-20` | 柯达 | Kodak Portra 800 | 2.53 |

采用后混合均值 **3.08**，最好 1.63（`look-14`），最差 4.47（`look-04`）。

## 6. 已知局限

- 残差七成以上在色度（ΔC* 约为 Δh 的 3–10 倍）。同一色相在暗部与亮部需要相反的修正方向（例：暗 ×1.36 / 亮 ×0.87），一维折线表达不了这种二维耦合。
- 六轴在标准档（V/N/M/P）不进入 ISP 流水线，**六轴收益只存在于拟合侧**；写机只用矩阵 + 影调 + 色度三件。
- 色卡是非官方印刷、没有灰卡，所以只看相对误差，不做绝对 ΔE 验收。
- 六轴写机的符号与增益尚未标定（写 +30° 实测屏幕约 −30°、幅度约 1/7）。

## 7. 复现

```sh
export FUJI_LUT_DIR=/path/to/cube_dir KODAK_LUT_DIR=/path/to/hald_dir
python tools/em102_looks.py fit      # 链式贪心
python tools/look_joint.py --help    # 联合优化（单卷）
python tools/em102_joint.py          # 逐卷对比，按内层更优者取用
python tools/em102_looks.py render    # 出对比图（仅本地）
```

产物只写本地 `build/em102_looks/`，该目录已被 `.gitignore` 挡住。
