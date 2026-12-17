# 文档索引（docs/）

> **2026-12-05 重组后重写。** 以前这份索引是"全部文档的清单"，结果越写越像台账、反而没人看；
> 现在改成**两层**：先给 9 个入口，再给"目录地图"。找具体内容用 grep，不要从头读。

---

## 0. 三十秒入口

1. 第一次来 → [`START-HERE.md`](START-HERE.md)（15 分钟：成像链长什么样、我们改过哪三处、文档按什么顺序读）
2. 现在在做什么 → [`PLAN-MAP.md`](PLAN-MAP.md)（总目标 + 计划全景 + 计划纪律）
3. 本周做哪几件 → [`STATUS.md`](STATUS.md) §10
4. 某个子系统怎么工作 → [`notes/README.md`](notes/README.md)（10 页六段式知识库）
5. 哪些地址能动手 → [`map/LEDGER.md`](map/LEDGER.md)（22 条台账，`--run` 可复算）

---

## 1. 顶层"现行"文档（15 份，要看的就这些）

| 文档 | 用途 | 什么时候看 |
|---|---|---|
| [`START-HERE.md`](START-HERE.md) | 总入口、心智模型、术语入门 | 新人 / 换会话 |
| [`PLAN-MAP.md`](PLAN-MAP.md) | 总目标 + 四条线 + 计划纪律（§7） | 想知道"做到哪了" |
| [`STATUS.md`](STATUS.md) | 唯一真相源；§10 = 本周下一步 | 每次开工 |
| [`HANDOFF-S7.md`](HANDOFF-S7.md) | 当前交接（本代执行者写给下一代） | 接活第一份 |
| [`AGENT-MEMORY.md`](AGENT-MEMORY.md) | 长期记忆：红线 / 已证 / 判死 / 地址 | 换会话先读 |
| [`WORK-LAW.md`](WORK-LAW.md) | 工作纪律（含 §12 计划文档纪律） | 动高风险操作前 |
| [`EVIDENCE-RULES.md`](EVIDENCE-RULES.md) | 证据等级 A/B/C/D、怎么算"证过" | 写结论前 |
| [`CONCEPTS.md`](CONCEPTS.md) | 胶片模拟术语（中文口径） | 讨论"像不像"时 |
| [`GLOSSARY.md`](GLOSSARY.md) | 相机/固件缩写表 | 查缩写 |
| [`EXIF-PROBE.md`](EXIF-PROBE.md) | EXIF UserComment 通道（产品件 A3 的依据） | 做 EXIF 写卷名 |
| [`FILMSIM-EVIDENCE.md`](FILMSIM-EVIDENCE.md) | 11 卷误差口径与判定 | 报数字前 |
| [`AGENT-BRIEF-PITFALLS.md`](AGENT-BRIEF-PITFALLS.md) | 给代理的踩坑清单 | 派活前 |
| [`DEV-SCRIPTS.md`](DEV-SCRIPTS.md) | 常用脚本 | 找工具 |
| [`METHOD-efficiency.md`](METHOD-efficiency.md) | 高效调查方法 | 查流程 |
| [`INDEX.md`](INDEX.md) | 本文件 | — |

## 1.5 顶层"已标记过时"的（还留在顶层是因为常被引用）

| 文档 | 状态 |
|---|---|
| [`plans/ROADMAP-longterm.md`](plans/ROADMAP-longterm.md) | ⏸ backlog（活条目已折进 PLAN-MAP §3.5） |
| [`plans/SIDE-PLAN.md`](plans/SIDE-PLAN.md) | ⏸ 支线冻结（顶部有复核表） |
| [`release/RELEASE-CHECKLIST.md`](release/RELEASE-CHECKLIST.md)、[`release/UPLOAD-CHECKLIST.md`](release/UPLOAD-CHECKLIST.md) | 只对固件包有效 |

---

## 2. 目录地图

| 目录 | 是什么 | 层级 |
|---|---|---|
| `notes/` | 九页六段式知识库（SYSTEM/MENU/GUI/UPDATER/COLOR/CAPABILITY…） | ✅ 现行，**要改行为先看这里** |
| `plans/` | 计划：在用 + backlog；`plans/frozen/` 已冻结 | ✅ 在用 / ⏸ backlog |
| `daily/` | 日结 `DAILY-YYYY-MM-DD.md` | ✅ 现行（按日期翻） |
| `firmware/` | 固件结构、包、能力边界（102 篇） | ✅ 参考 |
| `release/` | 发布流程与清单（固件包时代） | ◐ 部分失效 |
| `color/` | **证据层**：色卡测量、对比图、拟合记录（207 篇） | 📊 证据，不要从这里入门 |
| `map/` | **证据层**：地址地图、函数覆盖、台账（168 篇，含 `LEDGER.md`） | 📊 证据 |
| `analysis/` | **证据层**：单项分析（35 篇） | 📊 证据 |
| `experiments/` | **证据层**：实验记录（35 篇） | 📊 证据 |
| `archive/` | 历史：`handoffs/`（交接）、`snapshots/`（旧状态）、`one-offs/`（一次性实验 ~30）、`INDEX.md` | 🗄 历史 |
| `refs/` | 第三方项目摘录（fenykl / em10-fw / PEN-F 等） | 📚 外部资料 |
| `articles/` | 三章长文（给外部读者） | 📖 对外 |
| `chat/`、`fun/`、`audit/`、`reports/`、`reviews/`、`observations/` | 归档杂项 | 🗄 历史 |
| `baselines/`、`diagrams/`、`images/` | 空目录（保留占位） | — |

---

## 3. 按问题找地方（比翻目录快）

| 问题 | 去哪 |
|---|---|
| 某个地址谁在读、改了会怎样 | `map/LEDGER.md` → 细节在 `notes/` 或 `firmware/` |
| 某卷误差多少、怎么测的 | `notes/40-COLOR.md` + `color/em102-compare/` |
| 菜单/GUI/更新器的结构 | `notes/10-MENU.md` / `notes/20-GUI.md` / `notes/30-UPDATER.md` |
| 相机整体怎么起、内存怎么排 | `notes/00-SYSTEM.md` |
| 能改什么、不能改什么 | `notes/CAPABILITY.md` |
| 工具怎么跑（emu/解包/函数索引/台账） | `DEV-SCRIPTS.md` + `tools/` 里的 `--help` |
| 以前的某个决定为什么这么定 | `daily/` 对应日期 + `archive/one-offs/` |

---

## 4. 写文档的规矩（与 PLAN-MAP §7 同一套）

- **新知识**进 `notes/<子系统>`；**新计划**进 `plans/` 并在 PLAN-MAP §4 登记；**一次实验**单独成文（带判定线）；**一次性分析**进 `analysis/` 或 `archive/one-offs/`。
- 过期不删：顶部加 `⛔ 已过时（日期 · 原因 · 取代者）`。
- 顶层只放"要看的"文档，**不新增**顶层文件（除入口类）。
- 本文只维护"入口 + 目录 + 找法"三张表，不再逐篇列清单。
