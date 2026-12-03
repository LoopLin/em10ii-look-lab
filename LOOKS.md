# 十一卷速览（filmkit）

> 适用范围：**卡上插件路线**（`filmkit`，菜单 `L. Film` 里一行 `Film`，选中即换卷，不刷机）。
> 旧固件路线（`patches/RELEASE_v1.patch` 改写影像风格第 2~5 项）那是另一件事，见本文最后一节。
>
> 误差口径：色卡 24 块的平均 ΔE00。**"模拟 vs LUT"= 拟合本身有多准；"真机 vs 模拟"= 相机有没有照着我们的模拟出片**。
> 两者要分开看：前者是模型精度，后者是通道可信度。全量数据与四联原图见 [`docs/color/EM102-LOOKS.md`](docs/color/EM102-LOOKS.md)
> 和 [`docs/color/em102-compare/`](docs/color/em102-compare/)。

| 卷 | 品牌 | 模拟 vs LUT | 真机 vs 模拟 | 风格 | 适合 |
|---|---|---|---|---|---|
| 经典正片 | 富士 | 5.0 | 4.6 | 蓝绿压暗、红转橙、中等对比 | 街拍、建筑、克制的彩色 |
| 经典负片 | 富士 | 8.5 | 5.0 | 阴影偏 teal、高光偏黄绿、强对比 | 阴天、室内、情绪片 |
| 永恒（电影负片） | 富士 | 5.0 | 2.4 | 低对比、灰、柔和高光 | 视频感、人像、雨天 |
| 维尔维亚 | 富士 | 6.5 | 5.7 | 高饱和、深绿、硬对比 | 风光、日落、需要冲击力 |
| Ektachrome 100 VS | 柯达 | 5.1 | 2.3 | 偏青、冷调、通透 | 城市、水面、冷色题材 |
| Ektar 100 | 柯达 | 2.8 | 3.8 | 高饱和中性、红偏橙、干净 | 通用、风光、产品 |
| Elite Color 200 | 柯达 | 7.7 | 2.8 | 偏暖、低对比、轻微粉色 | 人像、日常、室内 |
| Kodachrome 64 | 柯达 | 6.6 | 2.7 | 暖红、浓、暗部扎实 | 建筑、岩石、怀旧 |
| Kodachrome 200 | 柯达 | 4.7 | 2.3 | 偏黄、宽容度高、颗粒感（未做颗粒） | 扫街、纪实 |
| Portra 800 | 柯达 | 3.4 | 3.0 | 偏暖、柔、低对比、暗部亮 | 夜景、室内、人像 |
| Portra 160 | 柯达 | 3.2 | 3.9 | 中性柔、肤色好、低饱和 | 人像、婚礼、阴天 |

> 图源说明：四联图用的是我们自己拍的 23 张样片，只发布渲染结果，不发布原始 `ORF/JPG`；
> 每张图里"LUT 参考"一栏是用公开 LUT 在我们样片上的离线渲染，LUT 文件本身不随仓库分发。

> 读数提醒：**"真机 vs 模拟"普遍比"模拟 vs LUT"小**（2.3–5.7 vs 2.8–8.5），说明相机通道是忠实的，
> 剩下的差距是模型表达力不够——高饱和、色相扭转强的卷（Velvia / Classic Neg）最明显。

## 逐卷

### 经典正片 · Classic Chrome（富士）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![经典正片](docs/color/em102-compare/thumbs/fuji_classic_chrome.jpg)

*Classic Chrome (Fujifilm) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：蓝绿压暗、红转橙、中等对比
- 适合：街拍、建筑、需要一点克制的彩色
- 误差：模拟 vs LUT **5.0** ｜ 真机 vs 模拟 **4.6**（色卡 24 块平均 ΔE00）

### 经典负片 · Classic Neg（富士）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![经典负片](docs/color/em102-compare/thumbs/fuji_classic_neg.jpg)

*Classic Neg (Fujifilm) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：阴影偏 teal、高光偏黄绿、强对比
- 适合：阴天、室内、情绪片
- 误差：模拟 vs LUT **8.5** ｜ 真机 vs 模拟 **5.0**（色卡 24 块平均 ΔE00）

### 永恒（电影负片） · Eterna（富士）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![永恒（电影负片）](docs/color/em102-compare/thumbs/fuji_eterna.jpg)

*Eterna (Fujifilm) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：低对比、灰、柔和高光
- 适合：视频感、人像、雨天
- 误差：模拟 vs LUT **5.0** ｜ 真机 vs 模拟 **2.4**（色卡 24 块平均 ΔE00）

### 维尔维亚 · Velvia（富士）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![维尔维亚](docs/color/em102-compare/thumbs/fuji_velvia.jpg)

*Velvia (Fujifilm) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：高饱和、深绿、硬对比
- 适合：风光、日落、需要冲击力
- 误差：模拟 vs LUT **6.5** ｜ 真机 vs 模拟 **5.7**（色卡 24 块平均 ΔE00）

### Ektachrome 100 VS（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Ektachrome 100 VS](docs/color/em102-compare/thumbs/kodak_Kodak_Ektachrome_100_VS.jpg)

*Ektachrome 100 VS (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：偏青、冷调、通透
- 适合：城市、水面、冷色题材
- 误差：模拟 vs LUT **5.1** ｜ 真机 vs 模拟 **2.3**（色卡 24 块平均 ΔE00）

### Ektar 100（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Ektar 100](docs/color/em102-compare/thumbs/kodak_Kodak_Ektar_100.jpg)

*Ektar 100 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：高饱和中性、红偏橙、干净
- 适合：通用、风光、产品
- 误差：模拟 vs LUT **2.8** ｜ 真机 vs 模拟 **3.8**（色卡 24 块平均 ΔE00）

### Elite Color 200（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Elite Color 200](docs/color/em102-compare/thumbs/kodak_Kodak_Elite_Color_200.jpg)

*Elite Color 200 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：偏暖、低对比、轻微粉色
- 适合：人像、日常、室内
- 误差：模拟 vs LUT **7.7** ｜ 真机 vs 模拟 **2.8**（色卡 24 块平均 ΔE00）

### Kodachrome 64（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Kodachrome 64](docs/color/em102-compare/thumbs/kodak_Kodak_Kodachrome_64.jpg)

*Kodachrome 64 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：暖红、浓、暗部扎实
- 适合：建筑、岩石、怀旧
- 误差：模拟 vs LUT **6.6** ｜ 真机 vs 模拟 **2.7**（色卡 24 块平均 ΔE00）

### Kodachrome 200（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Kodachrome 200](docs/color/em102-compare/thumbs/kodak_Kodak_Kodachrome_200.jpg)

*Kodachrome 200 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：偏黄、宽容度高、颗粒感（未做颗粒）
- 适合：扫街、纪实
- 误差：模拟 vs LUT **4.7** ｜ 真机 vs 模拟 **2.3**（色卡 24 块平均 ΔE00）

### Portra 800（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Portra 800](docs/color/em102-compare/thumbs/kodak_Kodak_Portra_800_2.jpg)

*Portra 800 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：偏暖、柔、低对比、暗部亮
- 适合：夜景、室内、人像
- 误差：模拟 vs LUT **3.4** ｜ 真机 vs 模拟 **3.0**（色卡 24 块平均 ΔE00）

### Portra 160（柯达）

四联图从左到右：**原图 / LUT 参考 / 我们的模拟 / 相机直出**。图下英文是该图的自带说明。

![Portra 160](docs/color/em102-compare/thumbs/kodak_Kodak_Portra_160_2.jpg)

*Portra 160 (Kodak) — left to right: camera original, reference LUT, our simulation, and the real camera output with this stock loaded. Third panel label = simulation-vs-LUT ΔE00; fourth = camera-vs-simulation ΔE00.*

- 风格：中性柔、肤色好、低饱和
- 适合：人像、婚礼、阴天
- 误差：模拟 vs LUT **3.2** ｜ 真机 vs 模拟 **3.9**（色卡 24 块平均 ΔE00）

## 旧固件路线的四款

`patches/RELEASE_v1.patch` 会改写影像风格菜单的第 2~5 项，那四款只在**刷固件**的路线下存在，
与上面的 11 卷不是同一套参数：

| 菜单第几项 | 视觉表现 | 适合 |
|---|---|---|
| 2 | 参考自彩色反转片的高饱和风格：红绿浓、阴影偏冷、对比中等偏高 | 风光、建筑 |
| 3 | 参考自人像负片的柔和风格：低对比、肤色柔、暗部抬升、轻微偏洋红 | 人像、室内 |
| 4 | 参考自复古纪实负片的风格：褪色、黄绿偏暖、暗部发闷、整体降饱和 | 街头、怀旧 |
| 5 | 参考自清淡冷调正片的风格：低饱和、低反差、青绿偏冷、高光柔和 | 静物、阴雨 |

> 旧路线的已知偏差：第 4、5 项高光比目标亮约 +20 码；第 2 项色度误差 ΔE00 ≈ 5.8。
> 逐项真机数值见 `docs/STATUS.md` §3 与 `docs/analysis/acceptance-22.md`。

## 自定义

- 卡上路线：改 `tools/` 里的拟合参数（`build/em102_looks/params_r2/*.npz`）后重新生成 `FENYKL.BIN`，
  生成/安装见 [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md)；
- 固件路线：改 `patches/RELEASE_v1.patch` 对应字节，再跑 `tools/verify_release.py`，
  然后按 `SAFETY.md` 上机验证。
