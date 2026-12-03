# 引用量核查（provenance audit）

> 目的：确认本仓库对第三方项目的使用**只有方法、没有长段原文、没有二进制、没有商业素材**。
> 适用对象：`docs/refs/*`、`ACKNOWLEDGEMENTS.md`、`docs/analysis/prior-art-mapping.md`、`docs/analysis/license-provenance.md`。
> 核查日期：2026-12-04。执行方式：逐文件统计**引文行**（`>` 开头）与**代码块行**，并人工抽查是否有整段照抄。

## 规则（自查口径）

| 编号 | 规则 | 判定 |
|---|---|---|
| R1 | 单个来源的**直接引文 ≤30 行**；连续引文 ≤10 行 | 不达标即拆成转述 |
| R2 | 不复制、不分发第三方**源码/二进制/固件** | 本仓库无 `*.BIN`/`*.bin` |
| R3 | 不分发**商业 LUT / 照片 / Hald** | `.gitignore` 已列 |
| R4 | 拟合出的**参数文件**视为派生数据，不随仓库分发 | 只发工具 + 复现步骤 |
| R5 | **不跨机型搬地址**；地址必须标机型与固件版本 | 每个 refs 文件顶部标注 |

## 统计结果（2026-12-04 实测）

| 来源 | 文件 | 许可 | 我们取的 | 引文行 | 最长连续引文 | 代码块行 | 判定 |
|---|---|---|---|---|---|---|---|
| `atx/fenykl` | `refs/atx-fenykl.md` | MIT | loader 行为、plugin.toml 结构、无 hook 矩阵思路 | 0 | 0 | 0 | 通过 |
| `Jakob-zett/olympus-film-recipes-lab` | `refs/jakob-e120-lab.md` | 混合/未明 | record 字段拆解、宿主与 recipe 形态、"哈希≠许可"原则 | 0 | 0 | 0 | 通过（只转述） |
| `Meghnus/om10mi-mods`、`oly-truepic-harness` | `refs/meghnus-om10mi.md` | 仓库声明 | "14 look 是 Picture Mode"结论、离线重放思路 | 0 | 0 | 0 | 通过（只转述） |
| `cmdada/em10-fw`、`meukmachine/em10_mk1` | `refs/em10-fw-family.md` | 仓库声明 | 容器解析通用做法、同代字符串线索 | 0 | 0 | 0 | 通过（不搬地址） |
| `flatpanda/om-emu` | `refs/om-emu.md` | 仓库声明 | 模拟器产品形态、先模拟后真机的纪律 | 0 | 0 | 0 | 通过 |
| `fishcu/oly_fw_analysis` | `refs/penf-oly-fw-analysis.md` | 仓库声明 | 取证链方法（解码→模拟→插桩→哈希锁死） | 10 | 8 | 7 | 通过（引文 <30） |
| `cakelesscoder/caduceus-ep7` | `refs/caduceus-e-p7.md` | 仓库声明 | 官方包校验、刷机与恢复纪律、"Never distribute OM firmware" | 9 | 6 | 12 | 通过（引文 <30） |
| `LibRaw` | `refs/libraw.md` | LGPL-2.1/CDDL | 仅作本地 ORF 读取工具 | 0 | 0 | 0 | 通过 |
| `abpy/FujifilmCameraProfiles` | `refs/lut-sources.md` | 未明确 | 11 个 32³ cube 作**本地拟合目标** | 0 | 0 | 0 | 通过（LUT 不进库） |
| Kodak Hald 组 | `refs/lut-sources.md` | **来源不明** | 9 张 Hald PNG 作本地对照 | 0 | 0 | 0 | **留档风险**（见下） |

> 复现命令：`for f in docs/refs/*.md; do grep -c "^>" $f; done`；代码块统计用同一脚本的 fenced-block 计数。
> 结论：**没有任何来源超过 30 行直接引文**；两份长文件（27.6 KB / 24.1 KB）主要是我们自己的通读分析，
> 引文占比 2% 与 1.7%。

## 残余风险与处置

| 风险 | 说明 | 处置 |
|---|---|---|
| Kodak Hald 组来源不明 | 素材在本地，无法确证出处与许可 | 文档只写"参考目标"，不写下载源；**不分发文件**；在 `ACK` 与本文标"来源不明" |
| abpy 仓库无明确再分发许可 | cube 文件本身不可再分发 | 只取"拟合目标"用途；输出是参数而非 LUT；参数文件也不随仓库发 |
| 派生参数（tone 曲线数值） | 由商业 LUT 拟合而来，可能被视为衍生作品 | 发行版**不发参数文件**，只发"生成器 + 复现步骤"（与 Jakob 的 `generated/` gitignore 一致） |
| 第三方代码片段 | 有些 refs 文件里的伪代码/函数名来自对方文档 | 已限 ≤12 行且标注 `文件:行号`；如后续扩写，走转述而非照抄 |

## 对外表述口径

- 允许：描述"参考了某项目的方法"、给仓库 URL、给 commit 号、给 `文件:行号` 定位；
- 不允许：整段翻译照搬对方 README、复制其源码、分发其二进制/LUT/照片、把对方商标当本项目名称。

## 维护

- 新增第三方来源时，在 `docs/refs/` 加一份**≤60 行**摘要（仓库/许可/取什么/不取什么/证据等级），
  并在本文表格加一行；
- 每次大版本发布前重跑一次统计；任一来源引文超过 30 行即视为**阻断发布**。
