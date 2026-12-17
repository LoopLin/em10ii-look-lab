# 十一个外观 + 原厂（filmkit A15，current）

> **2026-12-18 更新**：当前正式包为 **filmkit A16 v0.4.0**（见 [`docs/releases/2026-12-18.md`](docs/releases/2026-12-18.md)、[`docs/plugins/filmkit.md`](docs/plugins/filmkit.md)）。**A16 沿用本文 11 卷全部外观/规格参数，未改效果**，只更新自绘罐体与显示槽色；所以下表的离线误差、推荐 ISO、K 提示边界仍适用。A16 罐体归档见 [`docs/color/A16-CLOSURE-2026-12-18.md`](docs/color/A16-CLOSURE-2026-12-18.md)。

> 当前适用：**卡上插件 A15 v0.3.1**（FOS 页面选卷）。旧版 12-09 的 EM102 十一卷拟合记录保留在 [`docs/color/EM102-LOOKS.md`](docs/color/EM102-LOOKS.md)、[`docs/color/em102-compare/`](docs/color/em102-compare/) 和 [`docs/archive/LOOKS-2026-12-09.md`](docs/archive/LOOKS-2026-12-09.md)，是上一代方法/数据，**不再代表当前上机参数**。
>
> 所有误差都是**离线模拟**的 CIEDE2000：把原厂 Muted JPEG 经拟合模型（tone + 3×3 矩阵 + B9 部分 HSL）重渲染，再与目标 LUT 在同一原图上的渲染比较。它不是真机测量，也不代表“相机照着模拟出片”。真机目前只有 Classic Neg 一张色卡实拍的色相方向观察；逐卷/全场景真机验收（A8）尚未做。想看每卷的实际拟合对比效果，见公开图集 [`docs/color/MUTED-FIT-GALLERY-2026-12-17.md`](docs/color/MUTED-FIT-GALLERY-2026-12-17.md)（11 张四行三联对比板，点击表末「对比板」可开全尺寸图）。

## 当前上机表（页面上机顺序）

| 顺序 | 卷 | 系 | 应用时写 ISO | 页面 K 提示 | 目标 LUT 的观感方向（描述性） | 验证 7 场景离线 ΔE00 | 留出 3 色卡离线 ΔE00 | 对比板（全尺寸，离线模拟） |
|---:|---|---|---:|---:|---|---:|---:|---|
| 0 | **Original** | 原厂 | 不写 | — | 原厂外观，原厂 HSL 表 | — | — | — |
| 1 | Reala Ace | 富士 | LOW（≈100） | 5500 K | 均衡、克制的彩色负片，肤色/蓝绿自然 | 1.96 | 2.11 | [图](docs/color/muted-fit-2026-12-17/fuji_reala_ace.jpg) |
| 2 | Provia | 富士 | LOW | 5500 K | 标准反转片，均衡、中等反差 | 1.89 | 2.00 | [图](docs/color/muted-fit-2026-12-17/fuji_provia.jpg) |
| 3 | Eterna | 富士 | 500 | 3200 K | 电影负片，低反差、柔和、安静 | 1.72 | 2.08 | [图](docs/color/muted-fit-2026-12-17/fuji_eterna.jpg) |
| 4 | Classic Neg | 富士 | LOW | 5500 K | 强风格负片：红橙偏暖、蓝紫压暗、高对比与褪色并存 | 3.25 | 3.70 | [图](docs/color/muted-fit-2026-12-17/fuji_classic_neg.jpg) |
| 5 | Classic Chrome | 富士 | **不写** | — | 复古纪实：蓝绿偏青、红转橙、克制饱和与中等反差 | 1.54 | 1.72 | [图](docs/color/muted-fit-2026-12-17/fuji_classic_chrome.jpg) |
| 6 | Pro Neg Hi | 富士 | **不写** | — | 人像负片方向，较结实、肤色柔和 | 2.20 | 2.37 | [图](docs/color/muted-fit-2026-12-17/fuji_pro_neg_hi.jpg) |
| 7 | Ektar 100 | 柯达 | LOW | 5500 K | 高饱和细颗粒彩色负片，红橙干净、对比鲜明 | 1.28 | 0.89 | [图](docs/color/muted-fit-2026-12-17/kodak_Kodak_Ektar_100.jpg) |
| 8 | Elite Color 200 | 柯达 | 200 | 5500 K | 温和日常负片，略暖、柔和、轻微粉调 | 1.27 | 0.99 | [图](docs/color/muted-fit-2026-12-17/kodak_Kodak_Elite_Color_200.jpg) |
| 9 | Ektachrome 100 VS | 柯达 | LOW | 5500 K | 高饱和反转片，冷/青蓝通透、反差清晰 | 3.16 | 2.83 | [图](docs/color/muted-fit-2026-12-17/kodak_Kodak_Ektachrome_100_VS.jpg) |
| 10 | Kodachrome 64 | 柯达 | **200**（用户指定） | 5500 K | 暖红、浓重、暗部扎实、经典彩色反转片 | 4.33 | 3.61 | [图](docs/color/muted-fit-2026-12-17/kodak_Kodak_Kodachrome_64.jpg) |
| 11 | Kodachrome 200 | 柯达 | 200 | 5500 K | 较 K64 宽容/柔和、偏暖的彩色反转片（未做颗粒） | 2.70 | 2.58 | [图](docs/color/muted-fit-2026-12-17/kodak_Kodak_Kodachrome_200.jpg) |

> 数字是选型阶段最终 L3c 模型在**固定验证 7 场景 / 完全留出 3 色卡**上的离线 ΔE00 均值（较公平的泛化读数）。选型后 A15 实际写入的是用全 23 场景重拟合的参数，其样本内误差更低，不与本表混比。训练/验证/色卡协议与 20 候选六层表见 [`docs/color/MUTED-FIT-20-2026-12-17.md`](docs/color/MUTED-FIT-20-2026-12-17.md)。均值小 ≠ 真机准；模型不含真实行门控/mask/尾 LUT，B9 幅度换算部分靠推理。
>
> “LOW（≈100）”是原型名义低 ISO 的映射，不同卷名义速度并不相同，但 A15 v0.3.1 目前统一映射到机内 LOW（真机实测约 ISO 100）；这是产品近似，不是声称 Kodachrome/Ektar/Eterna 真实底片速度相同。Classic Chrome、Pro Neg Hi 的原型无官方底片 ISO/WB 规格，按用户最终口径**不写设置**；Kodachrome 64 由用户指定按 ISO 200 上机。
>
> WB/K 只是页面提示，**插件不自动写任何色温数值**；需要匹配光型时请自己在机身设置 WB（或后续再做写入能力研究）。

## 原型与规格依据（公开信息摘要，非授权/非官方合作）

- Kodak Ektar 100、Elite Color 200、Ektachrome 100 VS、Kodachrome 64/200：日光型彩色片，厂商公开资料给 ISO 名义值；K64/K200 为 K-14 工艺反转片，Kodachrome 64 名义速度 64，**这里按用户决定上机写 ISO 200**，页面显示值见上表。
- Fujifilm Reala Ace 名称源自 Fujicolor Superia Reala Ace 100（历史日本限定彩色负片）；Provia 为日光型标准反转片；Eterna 为电影负片（同系列 500T 为钨丝灯 3200 K 平衡，这里页面提示 3200 K，日光拍摄名义需 85 滤镜）；Classic Chrome 官方称不是现实底片；Classic Neg 官方未给唯一的现实底片原型，色温 5500 K 是创作性设定；Pro Neg Hi 无官方底片 ISO/WB 表。
- 目标外观来自第三方 LUT 在我们样片上的离线渲染；**LUT 文件及其原始素材不随仓库分发**，拟合参数由本项目生成。名称仅作指代，与厂商无关。

## 读数提醒

- 目标 LUT 不是“胶片物理真值”。拟合误差大（Classic Neg、Kodachrome 64 等）说明模型对强色相扭转/高饱和的近似有限，不代表该卷在相机上一定这么偏；反之误差小也可能受 B9 幅度近似影响。
- 当前 A15 对全部 11 卷都写入最终 tone + 矩阵 + B9 HSL 三轴表；B9 实际只有 7 条记录（r0,1,2,6,7,8,9）有效，详见 [`docs/color/B9-ARCHIVE-2026-12-16.md`](docs/color/B9-ARCHIVE-2026-12-16.md)。
- 真机实拍 Classic Neg 观察（2026-12-17 单张）：ISO LOW、WB 原值 13，照片色相方向与离线 Classic Neg 目标的方向一致；无同场景原厂对照，仅作为方向性观察，不计逐卷验收通过。记录见 [`docs/color/A15-RELEASE-2026-12-17.md`](docs/color/A15-RELEASE-2026-12-17.md)。
- 旧固件路线 `patches/RELEASE_v1.patch` 的四档是独立历史实验，与当前 11 卷无关，见 [`docs/releases/2026-11-24.md`](docs/releases/2026-11-24.md) 与旧版存档。
