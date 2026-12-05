# ART 样本 14 张：内容判序与 EXIF 反查（2026-11-19）

只读分析。相机：E-M10 II，**stock 固件**（卡上仅 E1200001），模式 P，同一色卡/光源，按相机菜单顺序逐档拍摄。

## 样本

| 文件 | 判读（按画面内容） | 与菜单顺序 |
|---|---|---|
| PB190037 | 高饱和、色相偏移 | 1 Pop Art |
| PB190038 | 柔焦（整体轻微模糊） | 2 Soft Focus |
| PB190039 | 淡彩、低饱和 | 3 Pale & Light Color |
| PB190040 | 提亮、低对比 | 4 Light Tone |
| PB190041 | 黑白 + 颗粒 | 5 Grainy Film |
| PB190042 | 暗角（Pin Hole） | 6 Pin Hole |
| PB190043 | 移轴模糊（上下虚化带） | 7 Diorama |
| PB190044 | 交叉冲洗（色相/反差异变） | 8 Cross Process |
| PB190045 | 棕褐（Sepia） | 9 Gentle Sepia |
| PB190046 | 高反差、近黑白、暗角 | 10 Dramatic Tone |
| PB190047 | 粗黑描边 + 色块噪点（Key Line） | 11 Key Line |
| PB190048 | 极淡、水彩化边缘 | 12 Watercolor |
| PB190049 | 紫调、褪色、暗角 | 13 Vintage |
| PB190050 | 只保留中央黄/绿色块，其余转灰 | 14 Partial Color |
| PB190051 | 参考：标准 Vivid | — |

证据等级：【实测】画面内容；【推理】菜单顺序（与 Olympus 官方 14 项 ART 列表一致）。

## EXIF 反查（阴性）

- 标准 EXIF 与 Olympus MakerNote 里**没有**记录 ART 序号的显式 tag。
- MakerNote 结构：`OLYMPUS\0II\x03\0`，主 IFD @12；子 IFD：Equipment @0x66、CameraSettings @0x198、RawDevelopment @0x516、ImageProcessing @0x5C4、FocusInfo @0xB5E。
- 15 张全扫，变化的只有：`cs 0x101/0x102`（图像坐标）、`cs 0x520/0x521`、`ip 0x1107/0x110A/0x110D`（坐标/裁剪）、`ip 0x1306`（=8 常量）、FocusInfo 的焦点区；EXIF 层面只有 `0xA401`（CustomRendered）、`0xA408/0xA409/0xA40A`（对比度/饱和/锐度）随档变化，不足以分辨 14 档。
- 结论：ART 序号**不可从 EXIF 读**（**原厂本来就不写，属预期行为**）；要建立“档位 → 固件槽位”的映射，只能按画面内容（本表）+ 固件侧 ART 分派表（`0x605D10FC`、`0x60601EC4`、`0x606025F8` 等）。

## 用途

- 这 14 张是“ART 槽位可编程”的基线：每档一张参考图 + 对应固件表（`docs/map/art-hsl.md`）。
- 注意：Lemon/B95 占用了 ART 的 `0xB03/0xB04/B05` 表区（tone 槽 52/53），ART 在 Lemon 上可能半残；这组基线是**原厂**数据，可作回退对照。
