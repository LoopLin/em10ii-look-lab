# em10ii-look-lab

Olympus E-M10 Mark II（固件 `E120 1400 0000 0000` / E120 1.4）的胶片模拟研究档案。作者在自己的相机上完成了一套卡根插件 **filmkit / FocusOS（FOS）**：11 套拟合外观写入相机自身的 tone 表、3×3 色彩矩阵与 B9 HSL 表，用自绘取景页选卷；2026-12-18 又完成了 12 款全自绘罐体大字版，并构建出正式版 **filmkit A16 v0.4.0**。

> **先读：[`HOW-TO-USE.md`](HOW-TO-USE.md)｜其他用户现在能怎么用这个项目？** 本仓是公开的研究档案、方法记录和精选派生图，**不是可下载安装的成品发布页**。仓库不含官方固件、改写固件、loader、插件 BIN、插件源码或拟合参数表；普通相机用户目前不能仅凭本仓装上 FocusOS。`QUICKSTART.md` 是已有安装环境下的操作/验收手册，不是零基础安装教程。
>
> 本项目与 OM Digital Solutions、FUJIFILM、Eastman Kodak 无任何关联，未获其授权或认可。品牌、产品名仅作指代与自绘致敬；本仓不分发任何第三方商业 LUT 或原始相机照片。历史研究文件 [`patches/RELEASE_v1.patch`](patches/RELEASE_v1.patch) 是早期固件差异研究件，不是当前产品，不分发官方固件镜像。

> 新读者：本页 → [`HOW-TO-USE.md`](HOW-TO-USE.md) → [`docs/START-HERE.md`](docs/START-HERE.md)。文档入口：[`docs/README.md`](docs/README.md)。最新变更：[`docs/releases/2026-12-18.md`](docs/releases/2026-12-18.md)。

---

## 当前进度（截至 2026-12-18）

状态只有四个词：**已成立**（真机复现、有日志/照片或用户当场确认）· **验证过**（跑通但还缺一项确认）· **未证**（没验过，别当结论）· **暂停**（做过、按当前口径停了）。

| 线 | 状态 | 一句话 | 证据在哪 |
|---|---|---|---|
| 插件加载 / 卸除 | **已成立** | 在已装 fenykl loader 的相机上，卡根放 `FENYKL.BIN` 开机加载；删掉 BIN 重启只停插件 | [`SAFETY.md`](SAFETY.md) |
| FOS 页面 v2 交互 | **已成立** | Fn1 单击开/关；全部/富士/柯达分类、上下换卷、OK 应用、半按只退出；中文推荐信息字模与行距经真机确认 | [`docs/releases/2026-12-18.md`](docs/releases/2026-12-18.md) |
| 配套固件每帧跳板 | **已成立** | 官方 stock + loader + `gpi_flush` 5 字节跳板；每帧回调插件绘制，开页/切卷不闪、关页恢复原厂 HUD。镜像不随仓发布 | [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md) |
| **A16 十二款自绘罐体（素材/版式/颜色）** | **已成立** | 全自绘 144×216 大字版，Original+11 卷各有自己的罐体；每罐 7–9 个实色（≤10），**只用实机 86 个不透明槽里的槽色**，运行时直接写槽号。测试包 v0.1.4 经作者真机逐轮验收：颜色「全部对上」、大字版「完美」 | [`docs/color/A16-CLOSURE-2026-12-18.md`](docs/color/A16-CLOSURE-2026-12-18.md)、[预览图](docs/plans/a16-v014-preview.png) |
| **filmkit A16 v0.4.0 正式合并包** | **未证** | A15 全部能力 + A16 最终罐体，已构建/归档/写作者卡；链接、槽位、RLE 流式解码逐像素回归通过（静态）。**合并包整机一轮尚未做**；其素材与继承的胶片逻辑分别有真机证据 | [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md) |
| 11 卷最终外观（tone+矩阵+B9 HSL） | **验证过** | 逐卷参数写入 A15 v0.3.1 并被 A16 继承；Classic Neg 真机实拍色相方向与离线目标一致；其余卷与全部场景未逐一真机验收 | [`docs/color/A15-RELEASE-2026-12-17.md`](docs/color/A15-RELEASE-2026-12-17.md) |
| 以原厂 Muted 为源重拟合（20 候选→11 上机） | **验证过** | 23 场景 + 3 张完全留出色卡；离线模拟 ΔE00 均值 6.42→2.36、色卡 5.89→2.48；不是真机读数 | [`docs/color/MUTED-FIT-20-2026-12-17.md`](docs/color/MUTED-FIT-20-2026-12-17.md) |
| B9 每卷 HSL 表 | **已成立** | 3028 B 布局、12 条记录、mask `0x0FFF` 效应、逐 record 色相窗口、H/S/L 标定在真机多轮复现 | [`docs/color/B9-ARCHIVE-2026-12-16.md`](docs/color/B9-ARCHIVE-2026-12-16.md) |
| └ B9 剩余未解项 | **暂停** | 用户定不再补测：rec5/rec9 弱信号、mask 差异、尾 LUT、非 Muted 槽、除 rec0 外幅度标定 | 同上重启清单 |
| C11 设置读写：ISO / WB 预设 | **已成立** | ISO=设置 id6，WB=id9；真机逐档写→等落盘→读回→恢复；EXIF ISO/LightSource 随档位变化 | [`docs/color/C11-A14-CLOSEOUT-2026-12-17.md`](docs/color/C11-A14-CLOSEOUT-2026-12-17.md) |
| C11：数值 Kelvin / WB 捕获自动写 | **未证** | 只探测了模拟器菜单；产品不自动写色温 | 同上重启清单 |
| A14 卷规格 | **验证过** | 选卷 OK 一次性写推荐 ISO；WB/K 只提示、不抢手改；无原厂规格的卷不写设置 | [`docs/color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](docs/color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md) |
| 逐卷外观真机验收（A8 22 场景） | **未证** | 剩余可选验收工作：每场景人工过一遍，出失败清单；不阻塞主体完成，不代表外观已逐卷证实 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| B9 字段幅度名义换算 | **未证** | 名义换算仅 rec0 有真机标定；过强/过淡先调系数 | [`docs/color/A15-RELEASE-2026-12-17.md`](docs/color/A15-RELEASE-2026-12-17.md) |
| 任意 LUT→补丁（A10） | **未证** | 未开工 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| 固件 EXIF 卷名 A3 / 触屏实验 A11 | **暂停** | 不在当前主线；均未进入插件产品 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |

**2026-12-18 状态解读**：作者认定主要研发与产品化已经完成；A16 完成归档是最后一项开发交付。留有证据缺口：正式合并包 v0.4.0 的整机一轮（未证）、A8 系统性外观验收（未证）及停做项。它们列在公开计划与重启清单，不改变已完成交付的指纹。

**当前产物指纹（只用于核对，不在本仓库分发）**：

| 产物 | 大小 | SHA-256 |
|---|---:|---|
| filmkit A16 v0.4.0 正式版插件 `FENYKL.BIN` | 307,228 B | `c1fe3ec79fa35dc18aaf8c9648391e81e924f59498ddc15bed4722dc41d7702e` |
| 回退档：filmkit A15 v0.3.1 插件 | 307,228 B | `88df0704ff7e077cf96055f1aa03bc9b1c78c07ae26a0e933529e15388dd5832` |
| 配套固件 `E1209999.BIN`（官方 stock + loader + flush 跳板） | 69,599,232 B | `d44fa94c…`（仅前缀；镜像不发布） |
| 官方原厂备份 `E1200001.BIN` | — | **不要动** |

---

## 仓库里有什么

| 目录 / 文件 | 内容 |
|---|---|
| [`HOW-TO-USE.md`](HOW-TO-USE.md) | **先读**：谁能用到什么、为什么现在不是一键安装、未来让其他人真正用上的可能路径与权利边界 |
| [`QUICKSTART.md`](QUICKSTART.md) | 作者/已有 loader+归档插件环境下的 A16 操作、恢复；普通用户不能据此自行安装 |
| [`SAFETY.md`](SAFETY.md) | 适用机型、风险、恢复、不能做什么 |
| [`LOOKS.md`](LOOKS.md) | 11 卷外观表、ISO/K 建议、离线误差与证据边界（外观本身 A16 未改） |
| [`docs/color/A16-CLOSURE-2026-12-18.md`](docs/color/A16-CLOSURE-2026-12-18.md) | A16 归档公开版：12 罐规格、L1 调色板 alpha 真相、86 个不透明槽、流式解码与正式包指纹 |
| [`docs/plans/a16-v014-preview.png`](docs/plans/a16-v014-preview.png) | 12 款最终大字罐体的实机槽色离线预览（自绘素材，不是真机照片） |
| [`docs/color/MUTED-FIT-GALLERY-2026-12-17.md`](docs/color/MUTED-FIT-GALLERY-2026-12-17.md) | 11 卷离线模拟对比板图集（4 行×3 列，派生合成图） |
| [`docs/STATUS.md`](docs/STATUS.md) · [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) | 公开四态快照、计划依赖与重启清单 |
| [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md) · [`docs/notes/70-FILMKIT.md`](docs/notes/70-FILMKIT.md) · [`80-SETTINGS.md`](docs/notes/80-SETTINGS.md) | 插件机制、硬件调色板/字体/跳板工程笔记、ISO/WB 设置接口 |
| [`docs/releases/`](docs/releases/) | 按日期公开更新记录（最新 [`2026-12-18.md`](docs/releases/2026-12-18.md)） |
| `tools/` · `research/` · `patches/` | 早期离线拟合与固件差异研究快照；不含当前插件源码、A16 生成器或上机 BIN |

**本仓库不含**：官方固件/镜像、改写固件、fenykl loader、插件 BIN、插件源码/当前完整构建树、`FENYKL.CFG/LOG`、商业 LUT 或 Hald 文件、拟合参数表、相机原始照片/RAW；图片为自绘罐体预览或经挑选的派生对比合成图。文中的 SHA-256 不是可下载文件。

---

## 当前已知限制

1. **不能给普通用户装机**：没有发布 BIN/源码/loader/镜像，没有安装器；只有作者已装好环境的相机和归档副本能运行。
2. **外观是离线拟合**：11 卷参数来自原厂 Muted 源图与目标 LUT 的拟合，不是原厂 RAW 管线；B9 幅度换算是推理近似。逐卷真机外观只有局部证据，A8 未证。
3. **A16 v0.4.0 合并包还未整机上机**：已静态验证继承自 A15 的逻辑未改、A16 素材真机验收；不要把测试包的验收等同于正式合并包已整机复现。
4. **不是所有卷都自动锁 ISO**：Classic Chrome / Pro Neg Hi 不写 ISO；Eterna 500、Kodak 等按 A14 定稿。ISO 只写一次，不 hold、不抢手改。
5. **不自动写色温**：只显示 5500K/3200K 提示；数值 Kelvin 与 WB 捕获自动写入未证。
6. **项目已完成主体但未做的清单仍在**：A8、A10、B9 深水细节等见 PLAN-MAP，不假装已做。
7. **权利与风险**：与 OMDS/富士/柯达无关联；官方固件、第三方 LUT 参考、商标与开源许可边界见 [`HOW-TO-USE.md`](HOW-TO-USE.md)、[`NOTICE`](NOTICE) 与 [`docs/legal/LUT-PROVENANCE.md`](docs/legal/LUT-PROVENANCE.md)。
