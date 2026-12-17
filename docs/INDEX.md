# 文档索引（docs/）· 2026-12-18

> 最后更新：**2026-12-18**。本页只做“入口 + 目录地图 + 按问题找法”。旧版 [`archive/docs-INDEX-2026-12-17.md`](archive/docs-INDEX-2026-12-17.md) 保留。旧日期文档为历史快照，冲突以根 [README](../README.md)、[HOW-TO-USE](../HOW-TO-USE.md)、[PLAN-MAP](PLAN-MAP.md)、[STATUS 顶部](STATUS.md)、[2026-12-18 快照](releases/2026-12-18.md) 为准。

## 0. 三十秒入口

1. **判断能不能用** → [`../HOW-TO-USE.md`](../HOW-TO-USE.md)（公开仓不能装插件；解释原因与未来路径）
2. 第一次了解 → [`START-HERE.md`](START-HERE.md)、根 [`../README.md`](../README.md)
3. 现在做到哪 → [STATUS 顶部 12-18 四态快照](STATUS.md)、[PLAN-MAP](PLAN-MAP.md)、[2026-12-18 快照](releases/2026-12-18.md)
4. A16 罐体完成归档 → [`color/A16-CLOSURE-2026-12-18.md`](color/A16-CLOSURE-2026-12-18.md)、[预览](plans/a16-v014-preview.png)、[plugins/filmkit.md](plugins/filmkit.md)
5. 已有环境操作 → [`../QUICKSTART.md`](../QUICKSTART.md)、[`../LOOKS.md`](../LOOKS.md)、[`../SAFETY.md`](../SAFETY.md)
6. 颜色/接口/固件证据 → [color/INDEX](color/INDEX.md)、[notes/README](notes/README.md)、[map/README](map/README.md)、[docs/README](README.md)

## 1. 现行文档（2026-12-18）

| 文档 | 用途 |
|---|---|
| [`../README.md`](../README.md) | 四态进度首屏、A16 v0.4.0 指纹、证据等级、限制 |
| [`../HOW-TO-USE.md`](../HOW-TO-USE.md) | **其他用户怎么用**：当前不能直装；研究读者可用；权利边界与未来桌面LUT/仅自写代码开源等路径 |
| [`../QUICKSTART.md`](../QUICKSTART.md) / [`../SAFETY.md`](../SAFETY.md) | 已有 loader/归档包的操作、恢复、风险；非公开安装教程 |
| [`../LOOKS.md`](../LOOKS.md) | 11 卷外观目标/误差、推荐 ISO/K、证据边界（A16 未改外观） |
| [`STATUS.md`](STATUS.md) | 顶部 2026-12-18 四态表：A16素材已成立、v0.4.0合并包未证；下方旧记录均历史 |
| [`PLAN-MAP.md`](PLAN-MAP.md) | 已完成/未证收尾/未做/暂停的公开计划 |
| [`releases/2026-12-18.md`](releases/2026-12-18.md) | 本轮完整快照：A16归档、正式包指纹、alpha更正、如何被使用 |
| [`releases/2026-12-17.md`](releases/2026-12-17.md) | 上一快照：B9归档、跳板、FOS v2、C11/A14/A15（历史，内容继续有效） |
| [`color/A16-CLOSURE-2026-12-18.md`](color/A16-CLOSURE-2026-12-18.md) | A16 公开归档：12罐表与经验、硬件槽/alpha、流式RLE、证据边界 |
| [`plans/a16-v014-preview.png`](plans/a16-v014-preview.png) | A16 最终大字罐体实机槽色离线预览（非真机照片） |
| [`plugins/filmkit.md`](plugins/filmkit.md) | 当前 filmkit A16 v0.4.0 机制/改动/指纹/限制（源码不在本仓） |
| [`notes/70-FILMKIT.md`](notes/70-FILMKIT.md) | 工程实战：自绘OSD、硬件调色板、字体/行距、加载/不可写内存边界经验 |
| [`notes/50-OSD-L1.md`](notes/50-OSD-L1.md) | OSD L1与调色板；末尾 alpha 更正 |
| [`notes/80-SETTINGS.md`](notes/80-SETTINGS.md) | ISO=id6/WB=id9 接口真机证据、写后读时序、未证清单 |

## 2. 2026-12-17 技术文档（历史快照/仍有效）

- 外观：[`A15-RELEASE`](color/A15-RELEASE-2026-12-17.md)｜[`MUTED-FIT-20`](color/MUTED-FIT-20-2026-12-17.md)｜[公开图集](color/MUTED-FIT-GALLERY-2026-12-17.md)
- 规格：[`A14-GEAR-ISO-WB-FINAL`](color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md)｜[`C11-A14-CLOSEOUT`](color/C11-A14-CLOSEOUT-2026-12-17.md)
- 逆向：[`B9-ARCHIVE`](color/B9-ARCHIVE-2026-12-16.md)｜[`win-native-probe`](color/win-native-probe.md)｜[`notes/README`](notes/README.md)｜[map/README](map/README.md)、[map/LEDGER](map/LEDGER.md)、[notes/40-COLOR](notes/40-COLOR.md)

## 3. 按问题找地方

| 问题 | 去哪 |
|---|---|
| 我是个普通相机用户，能用吗？ | [HOW-TO-USE](../HOW-TO-USE.md)：目前不能从本仓安装；不要用来源不明 BIN |
| 项目完成了吗？还差什么？ | 根 README、STATUS 顶部12-18、PLAN-MAP：主体/ A16 完成；v0.4.0整包整机一轮未证、A8未做、A10未开工 |
| A16颜色为什么和设计稿不同？ | [A16归档 §3](color/A16-CLOSURE-2026-12-18.md)：L1索引色、alpha、86不透明槽、离线量化槽号 |
| 现在版本是什么、指纹多少？ | 根 README、[plugins/filmkit](plugins/filmkit.md)、releases/2026-12-18：v0.4.0 sha `c1fe3ec7…702e`；文件不在本仓 |
| 11卷是什么、离线误差？ | [LOOKS](../LOOKS.md)、A15-RELEASE、MUTED-FIT-20、图集 |
| ISO/WB怎么设、什么没证？ | C11-A14-CLOSEOUT、notes/80-SETTINGS、LOOKS |
| B9表/mask/未解细节？ | B9-ARCHIVE、win-native-probe、notes/40-COLOR |
| 早期四档固件补丁/旧研究补丁？ | `patches/RELEASE_v1.patch`、旧 release/color look-spec：已冻结历史，不是当前产品，不建议外部使用 |
| 第三方 LUT/来源/许可？ | legal/LUT-PROVENANCE、refs/PROVENANCE-AUDIT、ACKNOWLEDGEMENTS*、HOW-TO-USE |
| 旧版入口在哪里？ | `docs/archive/*-2026-12-17*` 与更早 archive；旧文保留不删 |

## 4. 目录地图（公开整理版）

- `notes/` 子系统工程笔记（含 12-18 A16/palette 更新）；`color/` 色彩证据、归档与图集；`plugins/` 插件公开说明与旧页面截图；`releases/` 按日快照；`archive/` 被取代入口/原文；`plans/` 公开设计/预览图；`map/` 早期固件地图；`legal/`、`refs/`、`firmware/`、`analysis/` 等历史资料。
- 根 `tools/`、`patches/`、`research/`、`assets/` 为早期公开快照，不是当前现役完整工具链；**任何 BIN/固件/插件源码/参数表不在本仓**。
