# 文档索引（docs/）

> 最后更新：**2026-12-17**。这份页面只做“入口 + 目录地图 + 按问题找法”，不再逐篇列旧清单。旧版索引见 [`archive/docs-INDEX-pre-2026-12-17.md`](archive/docs-INDEX-pre-2026-12-17.md)。**旧文档（2026-12-09 及更早）保留原文作沿革；凡与现行快照冲突，以根 [README](../README.md)、[PLAN-MAP](PLAN-MAP.md)、[STATUS 顶部快照](STATUS.md)、[2026-12-17 研究快照](releases/2026-12-17.md) 为准。**

## 0. 三十秒入口

1. 第一次来 → [`START-HERE.md`](START-HERE.md)（心智模型、通道、安全、怎么读）
2. 现在做到哪 → [根 README](../README.md)、[2026-12-17 研究快照](releases/2026-12-17.md)、[PLAN-MAP](PLAN-MAP.md)
3. 产品怎么用 → [`../QUICKSTART.md`](../QUICKSTART.md)、[`../LOOKS.md`](../LOOKS.md)、[`../SAFETY.md`](../SAFETY.md)
4. 插件/固件怎么运作 → [`plugins/filmkit.md`](plugins/filmkit.md)、[`notes/70-FILMKIT.md`](notes/70-FILMKIT.md)、[`notes/80-SETTINGS.md`](notes/80-SETTINGS.md)
5. 某个地址/子系统查证 → [`notes/README.md`](notes/README.md)、[`map/README.md`](map/README.md)、[`map/LEDGER.md`](map/LEDGER.md)

## 1. 现行文档（2026-12-17 这一轮更新）

### 总览与状态

| 文档 | 用途 |
|---|---|
| [`../README.md`](../README.md) | 项目首屏：四态进度、两份核心产物、证据口径、限制 |
| [`../QUICKSTART.md`](../QUICKSTART.md) / [`../SAFETY.md`](../SAFETY.md) | 安装/操作/停插件/恢复/已知风险 |
| [`../LOOKS.md`](../LOOKS.md) | A15 11 卷外观：富士6+柯达5、选型离线误差、每卷 ISO/K 提示；每行链到全尺寸对比板 |
| [`color/MUTED-FIT-GALLERY-2026-12-17.md`](color/MUTED-FIT-GALLERY-2026-12-17.md) | 公开图集：上机 11 卷各 1 张离线模拟对比板（4 行×3 列），含选图口径与限制 |
| [`PLAN-MAP.md`](PLAN-MAP.md) | 公开计划全景：完成项、A8 主线、依赖、暂停/判死 |
| [`STATUS.md`](STATUS.md) | 顶部“现行公开快照 2026-12-17”四态表；下方全是旧工作记录 |
| [`releases/2026-12-17.md`](releases/2026-12-17.md) | 本轮变更全记录：B9归档、固件跳板、FOS v2、C11/A14/A15 |
| [`releases/README.md`](releases/README.md) | 按日期发布/研究快照历史索引（2026-12-17 置顶） |

### 颜色与技术（2026-12-17 新增或重写）

| 文档 | 用途 |
|---|---|
| [`color/A15-RELEASE-2026-12-17.md`](color/A15-RELEASE-2026-12-17.md) | A15 v0.3.1：11 卷最终表、字体/布局修复、真机验收记录与限制 |
| [`color/MUTED-FIT-20-2026-12-17.md`](color/MUTED-FIT-20-2026-12-17.md) | Muted 源 L3c 离线拟合：20 卷/11 上机、数据、六层模型、结果与局限 |
| [`color/muted-fit-2026-12-17/`](color/muted-fit-2026-12-17/) | 公开对比板图片目录：11 张全尺寸 JPEG（1924×2782）+ `thumbs/` 缩略图；只选上机 11 卷 |
| [`color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md) | 卷规格定稿推理记录：每卷 ISO 与原型平衡光 K 的来源/取舍 |
| [`color/C11-A14-CLOSEOUT-2026-12-17.md`](color/C11-A14-CLOSEOUT-2026-12-17.md) | C11 ISO/WB 结论 + A14 定稿 + 两项重启清单 + 文件索引 |
| [`color/B9-ARCHIVE-2026-12-16.md`](color/B9-ARCHIVE-2026-12-16.md) | B9 归档：表结构、mask、逐 record 映射、rec0 校准、六项未解 |
| [`color/win-native-probe.md`](color/win-native-probe.md) | Windows 原生探针（桌面原生模拟）及其与参考工具对照 |
| [`plugins/filmkit.md`](plugins/filmkit.md) | filmkit A15 v0.3.1 机制、哈希、构建、安装、限制 |
| [`notes/70-FILMKIT.md`](notes/70-FILMKIT.md) | 工程路径与踩坑：loader/入口、帧回调、存储、字模、构建 |
| [`notes/80-SETTINGS.md`](notes/80-SETTINGS.md) | 设置 API id6/id9 真机结果、写后读时序、未证清单 |

> 上机外观参数仍是离线拟合（验证过=离线），**逐卷真机外观验收未证**；B9 字段幅度换算式是推理，真机逐卷可能需调名义系数。详见 A15/MUTED-FIT。

### 更早的现行/参考文档（旧口径，按需查阅）

| 文档 | 说明 |
|---|---|
| [`WORK-LAW.md`](WORK-LAW.md) | 工作纪律：反汇编→地图→模拟→五道门→一包一问；旧口径中仍有效的方法红线 |
| [`notes/README.md`](notes/README.md) | 子系统知识库目录：SYSTEM/MENU/GUI/UPDATER/COLOR/OSD/插件/设置 |
| [`map/README.md`](map/README.md) | 固件地图索引（老中青混合；新结论优先看 notes 与 color） |
| [`map/LEDGER.md`](map/LEDGER.md) | 对象级证据台账（早期互证口径；不等同于上市功能清单） |
| [`color/EM102-LOOKS.md`](color/EM102-LOOKS.md) | 早期 18 卷重拟合（已被 12-17 Muted 源 11 卷上机方案取代，留作方法史料） |
| [`color/em102-compare/`](color/em102-compare/) | 早期四联对比图目录（旧路线资料，已被 12-17 Muted 源图集取代，留作史料） |
| [`plugins/page-shots/`](plugins/page-shots/) | 2026-12-09 页面示意（截图说明见其 README；当前 FOS v2 布局见 A15 文档） |
| [`releases/2026-12-09.md`](releases/2026-12-09.md) | OSD 层自绘 GUI 阶段快照（顶部已标历史） |

## 2. 目录地图（真实存在；均为公开整理版，不含私有日志/图片全量）

| 目录 | 是什么 |
|---|---|
| `notes/` | 按子系统的六段式知识库；新增 70-FILMKIT、80-SETTINGS 为 12-17 工程经验 |
| `color/` | 色彩证据与拟合、B9 归档、A15/C11/A14 文档；另有大量早期路线笔记（冻结/历史） |
| `plugins/` | filmkit 插件公开说明、旧页面截图 |
| `releases/` | 按日期的研究快照/发布说明（当前 2026-12-17） |
| `archive/` | 被取代的旧入口与历史版本原文（加日期后缀，不删史） |
| `map/` | 固件地址地图、链路、对象台账（早期逆向为主） |
| `notes` 之外的 `analysis/`、`firmware/`、`refs/`、`legal/`、`dev/`、`release/`、`plans/` | 研究分析、固件包历史、第三方来源/合规、开发资料、发布清单与旧计划（部分过时，按顶部横幅判断） |
| `../patches/`、`../tools/`、`../research/`、`../assets/` | 早期公开补丁/工具/研究笔记/图片；**现役 flash.py/snapshot 等工具与全部 BIN 不在发行仓** |

## 3. 按问题找地方

| 问题 | 去哪 |
|---|---|
| 现在做到哪、下一步是什么 | 根 README 进度首屏 + PLAN-MAP §0/§2 + releases/2026-12-17 |
| 怎么装插件/选卷/停用/回原厂 | QUICKSTART、SAFETY、plugins/filmkit |
| 11 卷是什么、误差多少、推荐 ISO/WB 是什么 | LOOKS、A15-RELEASE、MUTED-FIT-20、A14-GEAR-ISO-WB-FINAL |
| C11 ISO/WB 哪个 id、怎么证明、还有什么没证 | C11-A14-CLOSEOUT、notes/80-SETTINGS |
| B9 表格式/mask/真机怎么测/未解 | color/B9-ARCHIVE、win-native-probe |
| FOS 怎么画、为什么需要固件跳板 | notes/70-FILMKIT、plugins/filmkit、releases/2026-12-09（历史） |
| 某个早期地址谁读、谁写、什么被推翻 | notes/40-COLOR、map/LEDGER、map/dead-zones；先看是否被新结论取代 |
| 早期四档固件补丁（V/N/M/P） | color/LOOK-SCALARS、look-spec-*、color/fuji-looks、旧 release 文档；**仅历史/暂停，不是现行产品** |
| 第三方 LUT/参考项目来源与合规 | refs/PROVENANCE-AUDIT、legal/LUT-PROVENANCE、ACKNOWLEDGEMENTS* |

## 4. 写文档的规矩

- 新旧分开：现行文档首屏先写“最后更新/证据等级/未证”；被取代的原文归档，**加横幅不删除**。
- 结论只用四态词 + 明确证据等级；别把桌面模拟写成真机，别把离线拟合写成真机外观验收。
- 不把固件、成品 BIN、相机照片、商业 LUT、私有日志/本地盘符链接放进发行仓。
- 改现行结论要同步：受影响的主文档 + 本索引（若入口变了）+ releases/日期记录。
