# 胶片风格拟合记录（v2 · 2026-12-04）

> 本文件记录**方法、误差与验证结果**。仓库里没有 LUT、没有原始照片、没有任何可直接写机的参数文件。
> 唯一的图像素材是 `em102-compare/` 下 11 张**自生成的对比演示图**（四联：原图 / LUT 参考 / 模拟 / 真机），由用户授权发布；原始 ORF/JPEG 不在仓库里。

## 1. 目标

用相机自己的照片样本，把"胶片外观"拆成补丁可写的两类旋钮——**线性域 3×3 矩阵 + 单条 256 点曲线**——给出可复现的拟合与验收数字，而不是搬运别人的 LUT。

## 2. 样本

- 23 张真景（每张 ORF + 机内 JPG）。
- 训练 16 / 验证 7（`i % 3 != 2`）。
- 照片为个人素材，不随仓库发布；复现需自备同规格样张。

## 3. 参考外观（本地，不随仓库分发）

- 11 个 32³ `.cube`：线性光进、线性光出（文件名 `_sRGB` 指输出色域）。
- 9 张 Hald CLUT PNG：sRGB 进、sRGB 出。
- 许可状态见 [`../legal/LUT-PROVENANCE.md`](../legal/LUT-PROVENANCE.md)。

## 4. 模型（v2）

```
线性域  r = clamp(M · eotf(srgb), 0, 1)
曲线    o_c = T_c( oetf(r_c) )        # 同一条 256 点曲线作用于 R/G/B
输出    o (显示域 sRGB)
```

两点与 v1 不同，且都被相机行为证伪/证实过：

1. **曲线是单通道的**。奥林巴斯每一级"影调"是 3 张同构曲线（R/G/B 各一条），标准档写同一张表即三通道同曲线。v1 的"Y 曲线 + Cb/Cr 折线"是对管线的误读，已废弃。
2. **矩阵在相机里是与白平衡基串乘**（`N = R · B`）。因此离线拟合出的 `R` 可以直接写成"相对原厂的比值"，不需要知道当前光源。

## 5. 误差（全部为 760px 全图 CIEDE2000 均值）

> **报数纪律**：ΔE 与分辨率绑定。同一模型在 240px 缩略图上是 1.2–2.9，在 760px 上是 1.7–5.7。跨表比较必须同尺度。

| 系列 | 参考外观 | ΔE00（760px） |
|---|---|---|
| 柯达 | Ektar 100 | **1.74** |
| 富士 | Classic Chrome | 2.42 |
| 柯达 | Portra 800 | 2.63 |
| 富士 | Eterna | 2.69 |
| 富士 | Bleach Bypass | 2.76 |
| 柯达 | Kodachrome 200 | 3.08 |
| 柯达 | Portra 400 | 3.15 |
| 柯达 | Portra 160 | 3.29 |
| 富士 | Velvia | 3.38 |
| 柯达 | Portra 400 UC | 3.96 |
| 富士 | Provia | 4.05 |
| 柯达 | Ektachrome 100 VS | 4.06 |
| 柯达 | Elite Color 200 | 4.18 |
| 柯达 | Kodachrome 64 | 4.63 |
| 富士 | Reala Ace | 4.73 |
| 富士 | Astia | 4.77 |
| 富士 | Pro Neg Hi | 4.84 |
| 富士 | Classic Neg | 4.89 |

（Nostalgic Neg 5.05、Pro Neg Std 5.72 因形态做不出来，已不收录。）

## 6. 真机验证（2026-12-04）

方法：

1. 相机装插件，按菜单顺序逐卷拍同一张色卡，最后一张拍 `Original`；
2. 用原厂那张当输入，跑同一份模型生成"模拟图"；
3. 逐块比 **真机 vs 模拟**；
4. 再做交叉矩阵：每张真机照与**全部** 11 个模拟比，看对角是否全胜。

结果（11 卷全部对角全胜，映射与渲染都成立）：

| 卷 | 真机 vs 模拟 ΔE00 |
|---|---|
| Ektachrome 100 VS | **2.3** |
| Kodachrome 200 | 2.3 |
| Eterna | 2.4 |
| Kodachrome 64 | 2.7 |
| Elite Color 200 | 2.8 |
| Portra 800 | 3.0 |
| Ektar 100 | 3.8 |
| Portra 160 | 3.9 |
| Classic Chrome | 4.6 |
| Classic Neg | 5.0 |
| Velvia | 5.7 |


色卡上的同口径分解（ΔE00，24 块均值）：

| 卷 | 模拟 vs LUT | 真机 vs 模拟 | 真机 vs LUT |
|---|---|---|---|
| Ektar 100 | 2.8 | 3.8 | 4.9 |
| Portra 160 | 3.2 | 3.9 | 4.1 |
| Portra 800 | 3.4 | 3.0 | 4.9 |
| Kodachrome 200 | 4.7 | 2.3 | 5.0 |
| Classic Chrome | 5.0 | 4.6 | 6.2 |
| Eterna | 5.0 | 2.4 | 5.7 |
| Ektachrome 100 VS | 5.1 | 2.3 | 5.7 |
| Velvia | 6.5 | 5.7 | 8.6 |
| Kodachrome 64 | 6.6 | 2.7 | 7.2 |
| Elite Color 200 | 7.7 | 2.8 | 7.7 |
| Classic Neg | 8.5 | 5.0 | 8.9 |

读法：**相机把模型实现得很忠实**（2.3–5.7 是"相机 vs 模型"的差），剩下的是"模型 vs LUT"的拟合误差（1.7–4.9）。色相扭转大的富士卷两头都最差。

对比演示图（每张四联：**原图 → LUT 参考 → 模拟 → 真机**，标题带 ΔE；色卡上的误差比自然场景高，因为 24 个饱和块是更难的一档）：

- [`em102-compare/kodak_Kodak_Ektachrome_100_VS.jpg`](em102-compare/kodak_Kodak_Ektachrome_100_VS.jpg) —— 2.3
- [`em102-compare/kodak_Kodak_Kodachrome_200.jpg`](em102-compare/kodak_Kodak_Kodachrome_200.jpg) —— 2.3
- [`em102-compare/fuji_eterna.jpg`](em102-compare/fuji_eterna.jpg) —— 2.4
- [`em102-compare/kodak_Kodak_Kodachrome_64.jpg`](em102-compare/kodak_Kodak_Kodachrome_64.jpg) —— 2.7
- [`em102-compare/kodak_Kodak_Elite_Color_200.jpg`](em102-compare/kodak_Kodak_Elite_Color_200.jpg) —— 2.8
- [`em102-compare/kodak_Kodak_Portra_800_2.jpg`](em102-compare/kodak_Kodak_Portra_800_2.jpg) —— 3.0
- [`em102-compare/kodak_Kodak_Ektar_100.jpg`](em102-compare/kodak_Kodak_Ektar_100.jpg) —— 3.8
- [`em102-compare/kodak_Kodak_Portra_160_2.jpg`](em102-compare/kodak_Kodak_Portra_160_2.jpg) —— 3.9
- [`em102-compare/fuji_classic_chrome.jpg`](em102-compare/fuji_classic_chrome.jpg) —— 4.6
- [`em102-compare/fuji_classic_neg.jpg`](em102-compare/fuji_classic_neg.jpg) —— 5.0
- [`em102-compare/fuji_velvia.jpg`](em102-compare/fuji_velvia.jpg) —— 5.7

## 7. 已知局限

1. **饱和上限**：单曲线 + 3×3 组合能到的色度有上限，Velvia / Classic Neg 这类"高饱和 + 强色相扭转"会偏淡。
2. **富士色相扭转**要靠 12 段色表补；而 12 段色表在标准档必须"复制 → 改 → 重指 → 换一次图片模式"才生效（原地写在 12 张里只有 2 张有效）。
3. **Muted 的一级曲线**（每档私有 k 曲线）插件改不到，选 Muted 档拍时暗部会比模型更暗。
4. 参考色卡是普通印刷卡，只能做相对比较，不能当绝对中性基准。

## 8. 复现（本地）

```bash
# 拟合（需要本地 LUT 与样张，均不在仓库里）
export FUJI_LUT_DIR=/path/to/cube KODAK_LUT_DIR=/path/to/hald
python tools/em102_looks.py fit      # 或 tools/refit20.py 的新模型
# 生成对比图
python tools/em102_looks.py render
```

## 9. 变更记录

- 2026-12-02 v1：Y 曲线 + Cb/Cr 折线 + 可选六轴；20 卷；240px 报数 1.2–2.9。
- 2026-12-04 v2：改为线性矩阵 + 单曲线；18 卷；760px 报数 1.7–5.7；补真机 vs 模拟双向验证与 11 张演示图。
