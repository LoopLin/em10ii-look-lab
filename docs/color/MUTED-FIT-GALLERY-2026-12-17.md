# 2026-12-17 拟合对比板图集：上机 11 卷（离线模拟）

> 证据等级：**离线模拟**。这些图是本机 Python 对原厂 Muted JPEG 像素做拟合/渲染后生成的对比板，**不是真机成片，也不是相机 RAW 渲染**。真机目前只有 Classic Neg 单张色卡的色相方向观察；逐卷真机验收（A8）尚未做。
>
> 目录：[`docs/color/muted-fit-2026-12-17/`](muted-fit-2026-12-17/)。每卷一张全尺寸对比板（1924×2782 JPEG）；[`thumbs/`](muted-fit-2026-12-17/thumbs/) 是同一张图的 480 px 宽缩略图，仅供图集快速浏览。

## 选图口径

- 从 20 卷候选的最新产物（每卷 1 张总对比板、23 张场景三联、3 张色卡三联）中，**只收录用户选定的上机 11 卷，每卷 1 张总对比板**，共 11 张。
- **未收录**：撤出的 9 卷（富士 Astia、Bleach Bypass、Velvia、Nostalgic Neg、Pro Neg Std；柯达 Portra 160/400/400 UC/800）、上机卷的其余场景三联与色卡三联、原始相机照片、拟合脚本与参数表。工作区里的完整 20 卷产物保持不变。
- 每张对比板有 4 行：`P1012558`（天空与云）、`P3205595`（花）、`P3275818`（花）、`PB240039`（色卡）。每行 3 列：**左**＝原厂 Muted 基准；**中**＝目标 LUT 在同一原图上的离线渲染；**右**＝本模型模拟输出。
- 板中标题的 ΔE00 是该场景的离线均值。这些板来自**全 23 场景重拟合**的最终 L3c 模型（再生成 A15 的 tone/矩阵/HSL 表），属**样本内**效果；[`../../LOOKS.md`](../../LOOKS.md) 表中是选型阶段的验证 7 场景 / 完全留出 3 色卡读数，较公平但不可与板中样本内数字混比。协议见 [`MUTED-FIT-20-2026-12-17.md`](MUTED-FIT-20-2026-12-17.md)。

## 图集（顺序与 LOOKS.md 上机表一致）

### 富士（6 卷）

#### 1. Reala Ace
[![Reala Ace 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_reala_ace.jpg)](muted-fit-2026-12-17/fuji_reala_ace.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_reala_ace.jpg)

#### 2. Provia
[![Provia 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_provia.jpg)](muted-fit-2026-12-17/fuji_provia.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_provia.jpg)

#### 3. Eterna
[![Eterna 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_eterna.jpg)](muted-fit-2026-12-17/fuji_eterna.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_eterna.jpg)

#### 4. Classic Neg
[![Classic Neg 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_classic_neg.jpg)](muted-fit-2026-12-17/fuji_classic_neg.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_classic_neg.jpg)

#### 5. Classic Chrome
[![Classic Chrome 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_classic_chrome.jpg)](muted-fit-2026-12-17/fuji_classic_chrome.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_classic_chrome.jpg)

#### 6. Pro Neg Hi
[![Pro Neg Hi 拟合对比板](muted-fit-2026-12-17/thumbs/fuji_pro_neg_hi.jpg)](muted-fit-2026-12-17/fuji_pro_neg_hi.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/fuji_pro_neg_hi.jpg)

### 柯达（5 卷）

#### 7. Ektar 100
[![Ektar 100 拟合对比板](muted-fit-2026-12-17/thumbs/kodak_Kodak_Ektar_100.jpg)](muted-fit-2026-12-17/kodak_Kodak_Ektar_100.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/kodak_Kodak_Ektar_100.jpg)

#### 8. Elite Color 200
[![Elite Color 200 拟合对比板](muted-fit-2026-12-17/thumbs/kodak_Kodak_Elite_Color_200.jpg)](muted-fit-2026-12-17/kodak_Kodak_Elite_Color_200.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/kodak_Kodak_Elite_Color_200.jpg)

#### 9. Ektachrome 100 VS
[![Ektachrome 100 VS 拟合对比板](muted-fit-2026-12-17/thumbs/kodak_Kodak_Ektachrome_100_VS.jpg)](muted-fit-2026-12-17/kodak_Kodak_Ektachrome_100_VS.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/kodak_Kodak_Ektachrome_100_VS.jpg)

#### 10. Kodachrome 64
[![Kodachrome 64 拟合对比板](muted-fit-2026-12-17/thumbs/kodak_Kodak_Kodachrome_64.jpg)](muted-fit-2026-12-17/kodak_Kodak_Kodachrome_64.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/kodak_Kodak_Kodachrome_64.jpg)

#### 11. Kodachrome 200
[![Kodachrome 200 拟合对比板](muted-fit-2026-12-17/thumbs/kodak_Kodak_Kodachrome_200.jpg)](muted-fit-2026-12-17/kodak_Kodak_Kodachrome_200.jpg)
[打开全尺寸对比板（1924×2782）](muted-fit-2026-12-17/kodak_Kodak_Kodachrome_200.jpg)

## 怎么读这些图

- 肉眼对比“中列 vs 右列”看模拟像不像；“左列 vs 中列”是目标 LUT 相对原厂 Muted 的改动幅度。
- 三列各自都可能有自己的高光裁剪/风格取向；ΔE00 小是“到目标 LUT 的距离小”，不是“到真实胶片化学的距离小”。
- 这些是风格展示与离线证据，不构成逐卷、逐场景的真机验收；尤其 Classic Neg、Kodachrome 64 等强风格卷误差较大，B9 幅度名义换算仍属推理，详见 LOOKS 与 MUTED-FIT 的限制说明。

## 分发范围与商标说明

- 本图集只包含用户样片的**派生对比合成图**；原始相机照片/RAW、目标性质 LUT 文件与其原始素材、拟合参数/脚本不在本仓库。图集不改变任何第三方素材的权利归属，也不授予其使用许可。
- 名称与外观描述仅作指代和记录；本项目与 OM Digital Solutions、FUJIFILM、Eastman Kodak 无关联、未获授权或认可。
