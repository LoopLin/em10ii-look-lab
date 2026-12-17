# E120 notes —— 按子系统的可复现知识库

> **2026-12-17 现行提示**：本页表格里的 00–50 为早期逆向阶段的整理，部分结论已被后续真机结果取代或冻结；现行进度看 [`../STATUS.md`](../STATUS.md) 顶部、[`../PLAN-MAP.md`](../PLAN-MAP.md)。本轮新增 [`70-FILMKIT.md`](70-FILMKIT.md)（FOS/filmkit 工程路径、固件跳板、字模与构建踩坑）与 [`80-SETTINGS.md`](80-SETTINGS.md)（ISO/WB 设置 API 真机结果）。下表的“起草/进行中”是当时状态，不代表现在。

仿 `cmdada/em10-fw` 的 `notes/`：一子系统一页，每页只回答四件事——**是什么 / 地址在哪 / 谁读它 / 改它会怎样**，外加证据等级与未解清单。

| 页 | 覆盖 | 状态 |
|---|---|---|
| [00-SYSTEM](00-SYSTEM.md) | 三块镜像、内存映射、启动链、恢复路径 | 起草 |
| [10-MENU](10-MENU.md) | 菜单值列表（625 条）、id、页结构、改极限规则 | 有硬结论 |
| [20-GUI](20-GUI.md) | GUI 数据块索引、图片格式、字体、调色板（含未找到的排除） | 部分 |
| [30-UPDATER](30-UPDATER.md) | 卡更新器文件表、item 类型、目标区、约束 | 进行中 |
| [40-COLOR](40-COLOR.md) | tone / 矩阵 / 12 色 / 六轴（本项目独有） | 有硬结论 |
| [50-OSD-L1](50-OSD-L1.md) | OSD 三层栈、L1 与机身共用、平面/可见区、调色板、INFO 档位与键码 | 有真机结论（12-09） |
| [70-FILMKIT](70-FILMKIT.md) | FOS/filmkit 工程路径：每帧跳板、插件入口、FOS 页面、字模/布局修复、构建与卡上验收 | 2026-12-17 新增 |
| [80-SETTINGS](80-SETTINGS.md) | 设置 API：ISO(id6)/WB(id9) 真机值、写→等落盘→读回→恢复方法、未证项 | 2026-12-17 新增 |
| [FUNCTION-MAP](FUNCTION-MAP.md) | 自建函数/交叉引用索引（59,190 函数） | 可用 |
| [../archive/INDEX.md](../archive/INDEX.md) | 旧文档 78 篇的去留索引（不搬文件） | 可用 |
| [CAPABILITY](CAPABILITY.md) | 能力边界：能改 / 要真机 / 加不了 | 可用（12-05 重写） |

> 每页状态对应到哪个计划项、还差什么，见 [`docs/PLAN-MAP.md`](../PLAN-MAP.md) **§3.6**（改状态时两边同改）。

## 共同规约

- **证据等级**：A 真机复现 · B 静态+交叉验证（两处独立证据） · C 单点静态 · D 推测 · X 已否证。
- **地址三件套**：文件偏移、`RAM = 0x60021020 + 偏移`（block00）、`flash = 0x40300020 + 偏移`。
- **基线**：`stock/OLY_E_120_1400_0000_0000.BIN`，sha256 `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`。
- 每条结论都要能被脚本重跑复查；不能重跑的写"未验"。

## 例行工具（12-05）

| 工具 | 用途 | 例 |
|---|---|---|
| `tools/emu_read.py` | 启动 om-emu（无浏览器）、可选按键、按地址读内存 | `python tools/emu_read.py 0x6039174c 16 --keys MENU` |
| `tools/func_index.py` | block00 线性反汇编；`--q <addr>` 查调用点 | `--q 0x60eb8e8b` |
| `tools/doc_inventory.py` | 文档盘点 → `_INVENTORY.md` | — |
| `tools/mn10300_dis.py` | 单点反汇编（含跳转表识别） | `--off 0xe97e6b --len 0x2a0` |

约定：emu 工具一律 `no_browser: true`、`BOOT_MS` 默认 9000、输出 `READ <addr> n=<n> <hex>`；退出码 0 只代表启动成功，不代表读到的值符合预期。
