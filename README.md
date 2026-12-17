# em10ii-look-lab

Olympus E-M10 Mark II（固件 `E120 1400 0000 0000` / E120 1.4）的胶片模拟实验。当前主线是一块卡根插件 **filmkit（FOS 页面）**：把拟合出来的 11 套外观写进相机自己的 tone 表、3×3 色彩矩阵与 B9 HSL 表，并在屏幕上用一块自绘取景页选卷、应用、退出。

本项目与 OM Digital Solutions、FUJIFILM、Eastman Kodak 无任何关联，未获其授权或认可。文中提及的产品名称仅作指代性描述。本仓库**不包含**任何官方固件、固件镜像、loader、插件 BIN、商业 LUT 或原始相机照片；公开展示只用筛选后的**派生对比合成图**（见 [`LOOKS.md`](LOOKS.md) 与 [`docs/color/MUTED-FIT-GALLERY-2026-12-17.md`](docs/color/MUTED-FIT-GALLERY-2026-12-17.md)）。

> 新读者：先读本页与 [`QUICKSTART.md`](QUICKSTART.md) / [`SAFETY.md`](SAFETY.md)。
> 文档唯一入口：[`docs/README.md`](docs/README.md)。本次更新说明：[`docs/releases/2026-12-17.md`](docs/releases/2026-12-17.md)。

---

## 当前进度（截至 2026-12-17）

状态只有四个词：**已成立**（真机复现、有日志/照片或用户当场确认）· **验证过**（跑通但还缺一项确认）· **未证**（没验过，别当结论）· **暂停**（做过、按当前口径停了）。

| 线 | 状态 | 一句话 | 证据在哪 |
|---|---|---|---|
| 插件加载 / 卸除 | **已成立** | 卡根放 `FENYKL.BIN`，开机由已安装的 fenykl loader 加载；删掉 BIN 重启即只停插件 | [`SAFETY.md`](SAFETY.md) |
| FOS 自绘页面 v2 | **已成立** | Fn1 单击开/关；单罐 120×180；11 卷分类/换卷/档位点；OK 应用；修复缺字与三行重叠后用户确认正常 | [`docs/releases/2026-12-17.md`](docs/releases/2026-12-17.md) |
| 常驻页面不闪 / 关页恢复原厂 HUD | **已成立** | 配套固件在 `gpi_flush` 加 5 字节跳板，每帧回调插件绘制；开页切卷不闪、关页恢复 | [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md) |
| 11 卷最终外观（tone + 矩阵 + B9 HSL） | **验证过** | 逐卷参数已写入 A15 v0.3.1；Classic Neg 真机实拍色相方向与离线目标一致；其余卷与全部场景未逐一验收 | [`docs/color/A15-RELEASE-2026-12-17.md`](docs/color/A15-RELEASE-2026-12-17.md) |
| 以原厂 Muted 为源重拟合（20 候选→11 上机） | **验证过** | 23 场景 + 3 张完全留出色卡；离线模拟 ΔE00 均值 6.42→2.36、色卡 5.89→2.48；不是真机读数 | [`docs/color/MUTED-FIT-20-2026-12-17.md`](docs/color/MUTED-FIT-20-2026-12-17.md) |
| B9 每卷 HSL 表 | **已成立** | 3028 B 布局、12 条记录、mask 0x0FFF 效应、逐 record 色相窗口、H/S/L 标定均在真机多轮复现 | [`docs/color/B9-ARCHIVE-2026-12-16.md`](docs/color/B9-ARCHIVE-2026-12-16.md) |
| └ B9 剩余未解项 | **暂停** | 用户定了不再补测：rec5/rec9 弱信号、mask 差异、尾 LUT、非 Muted 槽、除 rec0 外幅度标定 | 同上 backlog |
| C11 设置读写：ISO / WB 预设 | **已成立** | ISO=设置 id 6，WB=id 9；真机逐档写→等落盘→读回→恢复；EXIF ISO 与 LightSource 随档位变化 | [`docs/color/C11-A14-CLOSEOUT-2026-12-17.md`](docs/color/C11-A14-CLOSEOUT-2026-12-17.md) |
| C11：数值 Kelvin 自动写 / WB 捕获写入 | **未证** | 只探测了模拟器菜单；产品不自动写色温 | 同上重启清单 |
| A14 卷规格锁定 | **验证过** | 选卷一次性写推荐 ISO；WB/K 只显示提示，绝不抢改用户手改；无原厂规格的卷不写设置 | [`docs/color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](docs/color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md) |
| 逐卷外观真机验收（A8 22 场景） | **未证** | 计划中的下一步硬门槛：每卷/每场景人工评，出失败清单 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| B9 字段幅度名义换算 | **未证** | `dH/0.0014`、`dS×226/0.026`、`dL×92.2/0.015` 是推理近似，仅 rec0 有真机标定；过强/过淡先调系数 | [`docs/color/A15-RELEASE-2026-12-17.md`](docs/color/A15-RELEASE-2026-12-17.md) |
| 固件 EXIF 卷名（A3）/ 触屏实验（A11） | **暂停** | 不在当前主线；A11 触屏实验冻结，未进插件 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| 罐体素材重做（A16） | **暂停** | 用户说不急，暂用旧素材 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| 任意 LUT → 补丁（A10） | **未证** | 未开工 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |

**最近一次更新**：2026-12-17 14:23（C11、A14 收尾；A15 v0.3.1 上卡并确认 FOS 正常；公开文档同步本轮成果；公开上机 11 卷精选拟合对比板图集，离线模拟图，新增 11 张全尺寸对比板 + 缩略图）。

**当前产物指纹（只用于核对，不在本仓库分发）**：

| 产物 | 大小 | SHA-256 |
|---|---:|---|
| filmkit A15 v0.3.1 插件 `FENYKL.BIN` | 307,228 B | `88df0704ff7e077cf96055f1aa03bc9b1c78c07ae26a0e933529e15388dd5832` |
| 配套固件 `E1209999.BIN`（官方 stock + loader + flush 跳板） | 69,599,232 B | `d44fa94c…`（完整值见内部归档；仓内不发布） |
| 官方原厂 `E1200001.BIN` | — | **不要动** |

---

## 路线怎么选

| | **插件路线（主线）** | 固件路线（高风险，当前不面向普通用户） |
|---|---|---|
| 改动位置 | 只在 RAM：卡根 `FENYKL.BIN` | flash 镜像 `DCOLYMP/E1209999.BIN` |
| 现在能做什么 | 11 卷最终外观、FOS 页面、档位点、选卷应用、一次性写推荐 ISO | 给常驻 FOS 页面加每帧绘制跳板，解决闪烁；历史实验见 `docs/releases/` |
| 前提 | 相机已装 fenykl loader；完整体验还要配套固件 | 必须整套配套固件在 FAT32 卡上走官方更新流程；本仓库不提供任何镜像 |
| 恢复 | 删卡根 `FENYKL.BIN` 重启（只停插件）；回纯原厂需重装官方固件 | 把官方原厂固件写回 `DCOLYMP/E1209999.BIN` 再按官方流程重装 |
| 风险 | 低（不动 flash） | 高：改动校验和与镜像字节，可能有变砖/失保风险 |

**只支持 E-M10 Mark II 的 E120 1.4。** 其它机型或固件版本地址不同，不要套用。

---

## 仓库里有什么

| 目录 / 文件 | 内容 |
|---|---|
| [`QUICKSTART.md`](QUICKSTART.md) | 当前 A15 操作、安装前提、恢复 |
| [`SAFETY.md`](SAFETY.md) | 支持范围、两条路线风险、回滚步骤 |
| [`LOOKS.md`](LOOKS.md) | 11 卷最终外观：表、ISO/K 提示、离线误差与真机证据边界 |
| [`docs/color/MUTED-FIT-GALLERY-2026-12-17.md`](docs/color/MUTED-FIT-GALLERY-2026-12-17.md) | 公开拟合对比板图集：上机 11 卷各 1 张四行×三列（原厂 Muted / 目标 LUT / 本模型模拟），图在 `docs/color/muted-fit-2026-12-17/` |
| [`docs/STATUS.md`](docs/STATUS.md) | 现行公开状态快照（顶部 12-17）；下方为保留的历史快照 |
| [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) | 12-17 公开计划图：已完成 / 下一步 / 未证清单 |
| [`docs/plugins/filmkit.md`](docs/plugins/filmkit.md) | 插件用户说明与写入范围、跳板、恢复、局限 |
| [`docs/color/`](docs/color/) | 色彩记录：新 A15/MUTED-FIT/C11-A14/B9 与旧 EM102 记录（旧记录标历史） |
| [`docs/notes/70-FILMKIT.md`](docs/notes/70-FILMKIT.md) · [`80-SETTINGS.md`](docs/notes/80-SETTINGS.md) | 工程笔记：FOS/固件跳板/CJK/绘制性能；设置接口真机经验 |
| [`docs/releases/`](docs/releases/) | 按日期的公开更新记录（最新 `2026-12-17.md`） |
| `tools/` · `research/` · `patches/` | 早期离线拟合、固件补丁与逆向研究快照；新工具脚本未随本轮入仓 |

**本仓库不含**：官方固件/镜像、fenykl loader、插件 BIN、`DCOLYMP` 内容、`FENYKL.CFG/LOG`、商业 LUT、拟合脚本/参数表、相机原始照片文件或未选样片。图片方面，历史旧路线四联图与页面截图保持不变，**本轮新增**经挑选的派生对比合成图：`docs/color/muted-fit-2026-12-17/` 内 11 张上机卷全尺寸对比板与 `thumbs/` 缩略图（离线模拟展示，非真机成片）。文中的 SHA-256 只是核对指纹，不是可下载文件。

---

## 当前已知限制（别当成全能成品）

1. **不是所有卷都自动锁 ISO/WB**：只有有现实原型的卷给推荐 ISO；Classic Chrome、Pro Neg Hi 不写设置。Eterna 名义 EI 500 @ 3200 K；Kodachrome 64 由用户指定按 ISO 200 上机。
2. **不自动写色温**：页面只显示建议 K（5500 K / 3200 K）作为手动参考；写数值 Kelvin 与 WB 捕获写入都未验证，因此 A15 不碰 WB。之前用户手动改过的 WB 会保留。
3. **ISO 只写一次**：同一卷再按一次 OK 才会重新写推荐 ISO；不做周期抢回或漂移保持，用户随时可手动改。
4. **外观是离线模型拟合**：11 卷参数来自原厂 Muted 源图与目标 LUT 的拟合，不是原厂 RAW 管线；模型不含真实行门控/mask/尾 LUT，B9 幅度换算是推理近似。
5. **真机验收只有局部**：FOS 界面、B9 通道、C11 ISO/WB 接口、A14 单卷规格写回有真机证据；11 卷逐卷观感、所有场景与 B9 过强/过淡仍需 A8 逐卷人工验收。
6. **首次开机一次错色未定位**：A15 早期曾出现橙标题/罐体变蓝绿，重启后消失；已记录观察项，不算已修复。
7. 不提供已编译 BIN；需按内部归档/自行构建取得，且只适用于 E120 1.4。
8. 与 OMDS / 富士 / 柯达无关联，未获授权；名称仅作指代。

---

## 往哪看细节

| 想了解 | 去哪 |
|---|---|
| 最短上手与操作 | [`QUICKSTART.md`](QUICKSTART.md) |
| 恢复与风险 | [`SAFETY.md`](SAFETY.md) |
| 11 卷与近似误差 | [`LOOKS.md`](LOOKS.md) |
| 直接看 11 卷的拟合对比图 | [`docs/color/MUTED-FIT-GALLERY-2026-12-17.md`](docs/color/MUTED-FIT-GALLERY-2026-12-17.md) |
| 本次更新了什么 | [`docs/releases/2026-12-17.md`](docs/releases/2026-12-17.md) |
| 计划全景与依赖 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| 文档总入口 | [`docs/README.md`](docs/README.md) |
| 证据规则 | [`docs/EVIDENCE-RULES.md`](docs/EVIDENCE-RULES.md) |
| 旧 12-09 入口（历史） | [`docs/archive/README-2026-12-09.md`](docs/archive/README-2026-12-09.md) |
