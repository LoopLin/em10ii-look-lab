# em10ii-look-lab

Olympus E-M10 Mark II（固件 `E120 1400 0000 0000`）的**胶片模拟插件**：不改画质参数、不碰 ISP 公式，而是把"卷的色调"写进相机自己的 12 色 / tone 表里，再配一块自绘的取景界面。

本项目与 OM Digital Solutions、FUJIFILM、Eastman Kodak 无任何关联，未获其授权或认可。文中提及的产品名称仅作指代性描述。本仓库**不包含任何官方固件、固件镜像、商业 LUT 或受版权保护的素材**。

> 第一次来？先读 [`docs/START-HERE.md`](docs/START-HERE.md)（15 分钟）。
> 想知道每个地址能不能动，看 [`docs/map/LEDGER.md`](docs/map/LEDGER.md)。
> 想知道每条计划的完整状态与依赖，看 [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md)。

---

## 当前进度（截至 2026-12-09）

状态只有四个词：**已成立**（真机复现、有日志/照片）· **验证过**（真机跑通，但还缺一项确认）· **未证**（没验过，别当结论）· **暂停**（做过、按口径停了）。

| 线 | 状态 | 一句话 | 证据在哪 |
|---|---|---|---|
| 插件安装 / 换卷 / 记忆 | **已成立** | 卡根放 `FENYKL.BIN` 即生效；拔卡即回原厂；选卷写进 `FENYKL.CFG`，重启恢复 | [`docs/STATUS.md`](docs/STATUS.md) |
| 卷名信息卡（HUD） | **已成立** | 取景器左下显示品牌图 + 卷短名，切卷即更新 | [`docs/notes/50-OSD-L1.md`](docs/notes/50-OSD-L1.md) |
| 12 色通道（B2 / B3） | **已成立** | 逐个色相扇区可改；饱和非线性饱和；噪声底 \|ΔC\|≈4 | [`docs/color/hsl-runtime.md`](docs/color/hsl-runtime.md) |
| 固件补丁：EXIF 卷名（A3） | **暂停** | 钩子落在"开机拼 EXIF 模板"那一刻，插件 3 s 后才写槽 ⇒ 名字开机就定死 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md)（A3 行） |
| 自绘货架页（A12） | **验证过** | INFO=0 纯画面能画（三色块真机可见）；长按 Fn1 开页、切卷按 OK 立即生效 | [`docs/releases/2026-12-09.md`](docs/releases/2026-12-09.md) |
| └ 关页后角标恢复 | **未证** | HUD 库在"内容未变"时拒发（`EGLYPH`），隐藏后再发同样的内容不会显示 | 同上（未解项） |
| 选卷真正切底层 | **已成立** | OK → 写 12 色 + tone → 半按一次刷新预览，画面当场变 | [`docs/releases/2026-12-09.md`](docs/releases/2026-12-09.md) |
| `L. Fenykl → L.Film` 菜单入口 | **未证** | 入口还没做，现在只能长按 Fn1 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) A12 |
| 常驻全屏界面（A13） | **未证** | 需要接管 info 面板的绘制入口；SDK 只给了 create/destroy | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) A13 |
| 卷规格锁定（A14，ISO/WB 随卷） | **未证** | 前置是定位 ISO/WB 的可写入口 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) C11 |
| 卷库 30–40 卷（A6） | **未证** | 现有 18 卷离线参数，需重拟合 + 实测 | [`LOOKS.md`](LOOKS.md) |
| 22 场景验收（A8）/ 稳定性（A9） | **未证** | 插件版一次都没做过，是"成熟产品"的硬门槛 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |

**最近一次更新**：2026-12-09（页面并入 filmkit、INFO=0 可画已证、选卷立即生效；关页角标恢复未解）。
**当前产物**：插件 `FENYKL.BIN` 142,720 B，`sha256 175d1a19…`（每次构建的具体指纹见 `docs/releases/`）。

---

## 这是什么 / 给谁用

给 **E-M10 Mark II** 用户：想让机内直出接近某款胶片，又不想后期套 LUT 的人。

- **适用**：固件 `E120 1400 0000 0000`（E120 1.4）的 E-M10 II
- **不适用**：E-M10 III/IV、E-M5/E-M1 等其他机型（地址不同，刷了大概率变砖）
- **它不是**：不是 RAW 处理器、不是"一键电影感"、不是万能滤镜商店

---

## 两条路线怎么选

| | **插件（推荐）** | 固件补丁 |
|---|---|---|
| 改动位置 | 只在 RAM（`FENYKL.BIN` 放卡根） | 动 flash 镜像（`DCOLYMP/E1209999.BIN`） |
| 能做什么 | 换卷、改 12 色/tone、自绘界面、HUD 角标 | 插件做不到的（如 EXIF 卷名，目前暂停） |
| 恢复 | 删掉 `FENYKL.BIN` 重启即可 | 写回官方固件包重刷 |
| 风险 | 低（不动 flash） | 高（有变砖可能，务必先读 `SAFETY.md`） |

绝大多数人只需要插件。固件这条路是为"必须改镜像"的功能准备的，当前处于暂停状态。

---

## 仓库里有什么

| 目录 / 文件 | 内容 |
|---|---|
| `docs/` | 全部文档：`START-HERE`、计划图、证据、发布记录、逆向笔记 |
| `patches/` | 固件补丁的构建脚本与说明（不含镜像） |
| `tools/` | 构建、量化、镜像工具（纯 Python / shell） |
| `research/` | 逆向过程记录（函数库、地址账本） |
| `LOOKS.md` | 各胶卷的近似程度与已知偏差 |
| `QUICKSTART.md` / `SAFETY.md` | 最短上手路径 / 出问题怎么救 |

**仓库里没有任何官方固件、固件镜像、商业 LUT 或受版权保护的照片素材。** 固件请自行从官方渠道获取。

---

## 怎么构建 / 怎么装

- **只用插件**：读 [`QUICKSTART.md`](QUICKSTART.md) 的「插件」一节（把 `FENYKL.BIN` 放到卡根，开机即生效）
- **自己构建插件**：见 `docs/DEV-SCRIPTS.md`
- **固件补丁**：读 `patches/` 与 [`SAFETY.md`](SAFETY.md)，并确认自己是固件 `E120 1400 0000 0000`

---

## 免责与边界

1. 与 OMDS / 富士 / 柯达无关，未获授权；名称仅作指代。
2. 刷写第三方内容可能导致设备损坏、失去保修、数据丢失，**风险自负**，不提供担保。
3. **改的是成像**：同一卷在不同 ISO / 白平衡下出片会不同（规格锁定尚未实现，见 A14）。
4. **不做的**：不改 RAW、不做机内堆栈、不接管 MENU 菜单、不保证"完全等于某款胶片"。

---

## 往哪看细节

| 想了解 | 去哪 |
|---|---|
| 15 分钟入门 | [`docs/START-HERE.md`](docs/START-HERE.md) |
| 每个地址能不能动 | [`docs/map/LEDGER.md`](docs/map/LEDGER.md) |
| 计划全景与依赖 | [`docs/PLAN-MAP.md`](docs/PLAN-MAP.md) |
| 每次改动的记录 | [`docs/releases/`](docs/releases/) |
| 胶卷近似程度 | [`LOOKS.md`](LOOKS.md) |
| 证据规则（什么算"成立"） | [`docs/EVIDENCE-RULES.md`](docs/EVIDENCE-RULES.md) |
