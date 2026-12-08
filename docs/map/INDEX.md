# map/ 索引（结构图与地址图）

> 57 份（2026-11-22 计数，含 Phase 0/1 新增），都是「这台机器的某个结构长什么样」。
> 第三列是文件里抓到的「推翻·未定」原文片段；有字样的按横幅重读，空的不代表已验证。


## 〇.5 地址台账（先看这个）

| 文件 | 是什么 | 怎么用 |
| :-- | :-- | :-- |
| `ledger.json` | **单一数据源**：22 条"我们会动手改"的对象（表/曲线/矩阵/槽/门/函数/规则） | 只增不删；每次实验后改一行 `status`/`evidence`/`last_verified`/`pkg` |
| `LEDGER.md` | 由 JSON 生成的可读表 | `python tools/ledger_check.py --md` |
| `ledger.candidates.json` | 文档里出现、但还没进台账的地址队列（截断 500，按被几份文档提及排序） | `python tools/ledger_build.py` |
| `tools/ledger_check.py` | 校验（字段/枚举/地址对齐/doc 存在）+ `--run` 逐条复算 + `--md` 生成 | 提交前跑一次 |
| `tools/ledger_build.py` | 扫 `docs/map/*.md` 产候选，**不碰** `ledger.json` | 想补条目时跑 |

> 纪律（`docs/WORK-LAW.md`）：文档里的每个地址，用之前必须能被一条命令复算；算不出来 = 未证 = 不许用。
> 台账不求"覆盖 docs 里全部地址"（`field-access.md` 一份就有 1.3 万个），只求**用过的对象一个不漏**。

## 〇、Phase 0 新增（先看）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `MAP-PROGRAM.md` | 地图总计划 v0.1：L2/L3 定义、10 用例、四项判据、Phase 0–4 | 地图参考；P4 已收窄 |
| `../P4-PRODUCT-LINE.md` | P4 产品线：P4.0 N EXIF、P4.1 卡上 LOOKS、P4.2 加维度 | **当前主线**（2026-11-23 起） |
| `T0bL-STAGE-L-RESULT.md` | T0b-L 真机 Stage L / 家族 1-2 记录 | 已通过；第一张空、`F=1/2`、`S=1..5` |
| `T0bA2-P0-RESULT.md` | T0bA2-P0 真机 5 张结果 | 未通过：APP1 钩 G=1，firmup 挂载钩未执行；待 P0b |
| `T0bA-BUILD-REPORT.md` | T0bA 构建：tone-only、apply 段、9 例 libsim | 已构建；F1 提交短读 fail-stop |
| `T0bA-AUDIT.md` | T0bA 独立复核与上卡裁决 | PASS_WITH_FINDINGS；待第 5 张卡 |
| `P4.2-PLAN.md` | HSL→预览一致性→颗粒/光晕路线 | HSL 需固件；预览一致性零刷机 |
| `BASELINE-2026-11-22.md` | Phase 0 基线：输入 sha256、工具输出、已知缺口 | 可复算 |
| `PHASE1-REPORT.md` | Phase 1 验收报告：门 A/B/C、四项门槛、未达标项 | **FAIL**；0/10、7/14、四项未达 |
| `P2-REPORT.md` | P2 首轮集成验收：7 条逐条、最新数字、证据分栏、已知缺口 | **7/7 PASS**；门 A/B 仍 FAIL |
| `use-cases/README.md` | 10 个 L3 用例卡与根入口索引 | 10/10 已定位；`half_press` 明确 root 未定 |
| `map-cards/README.md` | 地图卡规范与命令 | 单一事实源是 JSON |
| `map-cards/_INVENTORY.md` | 57 份文档入库清单与候选卡 | 由脚本生成 |
| `coverage-report.md` | 10 用例 / 决策面 / 间接 / 结构体仪表盘 | Phase 2 首轮：0/10、2/2,398、109/9,079、64/147 |
| `indirect-calls.md` | 35,932 个间接调用站点与未解析清单 | 437 确定（1.22%），+over 3.25%；78% 二级间接 |
| `data-classification.md` | 1,005 个非代码段分类与已知表 | 21 表 / 55,100 B / 边界 25-25 PASS（另 2 段补丁覆盖区 88 B） |
| `P3-TABLES.md` | 表与数据边界最终收口（t29） | 21 张 stock 表 + 4+1 张派发表/跳转表，逐条给 size 取证 PC/字节 |

## 一、主线链路（最常看）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `CHAIN-ATLAS-2026-11-17.md` | 链路大地图（2026-11-17） | — |
| `ATLAS.md` | E-M10 II 固件地图（atlas 骨架） | — |
| `tone-dirs.md` | tone 目录结构证伪与重建（2026-11-15，静态，证据等级：反汇编铁证） | — |
| `mode-to-table.md` | 相机模式 → (处理族, 变体) → tone 表：写入链定位 | — |
| `chroma-consumers.md` | 色度块消费者：`out+0x1D` 的第二级覆盖（B60 复盘） | — |
| `chroma-mode-diff.md` | 为什么 B62 里 i-Enhance 进了成片、四个标准档没进 | — |
| `exif-write.md` | EXIF 写入点分析 — 能不能把 k 写进照片 | — |

## 二、通道细节

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `chroma-align.md` | 色度块池奇基址 `0x605D4829` 对齐审计 | — |
| `chroma-capture-chain.md` | 成片色度捕获链（0x605FFDC8 / 0x604B4B24） | — |
| `chroma-permode.md` | 色度块能不能每档一套 | — |
| `gate-open-verify.md` | 色彩闸门「常开」补丁的模拟器验证（HSL 十槽 → ISP 上传链） | — |
| `gateflip-analysis.md` | `0x604803C9..0x60480B1A` 判定：把 `0x604803AF` 的 `bne` | — |
| `grain-hunt.md` | 颗粒（grain）排查：E-M10 II 到底有没有 PEN-F 那条链 | — |
| `k-exif-boot-chain.md` | k / EXIF 自写 / 开机落点地图（0x604B8098 → 0x605DED70 → 0x6 | — |
| `matrix-chain.md` | 3×3 色彩矩阵链（门 `0x604B6AD4` / 选择器 `0x604B6A95`） | — |
| `open-channels.md` | 未接通通道：矩阵 / 六轴 / HSL 的根因与打通方案 | 本文不推翻任何既有"生效"结论，也不新增"判死"：未验证的一律写 未证实，结构上没接上的写  |
| `semantics-holes.md` | 四个语义洞：结论与证据 | — |
| `slot1-write-timing.md` | slot1 写时机判定 —— 在 `0x60479A2B`（上传器内）写 `*(ctx+0x37D8 | — |
| `tone-chain.md` | tone 链地图（0x60600920 / 0x604B8049 / 0x60479960） | — |
| `zonal-build.md` | 12 区 LUT 合成：格式、公式与自证（`tools/zonal_build.py`） | — |
| `zonal-feed.md` | 12 区 HSL 表直喂 ISP：布局、编码、掩码与可行性判定 | — |
| `zonal-lut-format.md` | 12 区 HSL（Color Creator）十张 LUT 的格式 | docs/map/zonal-feed.md 推翻：表实际是 96 项（4 张 0x180  |

## 三、区域与安全（上机前必看）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `dead-zones.md` | 落点黑名单：那些"看起来是空的"地方 | — |
| `mem-regions.md` | E-M10 II 内存分区（静态分析） | — |
| `exec-map.md` | E-M10 II：RAM 可执行地图（哪些区域能放我们自己的代码） | — |
| `pitch-boot.md` | 姿态相关开机失败：静态分析报告 | — |
| `hook-sites.md` | 三个运行时替换点（tone / 色度 / 矩阵） | — |
| `P4-SD-READ-PROBE.md` | P4.1-T0 SD 读卡探针设计（钩 `0x604F8F4E` / 桩 `0x605F2600` / fileif 读通路） | 已真机验证（带一拍延迟） |
| `P4.1-ACCEPTANCE.md` | P4.1 验收矩阵与真机测试计划（T0 / LOOKS / 四路径 / 回退 / model gate） | 计划稿：T0 已过，LOOKS 未构建 |
| `P4-LOOKS-FORMAT.md` / `P4-LOOKS-HOOK.md` | LOOKS.BIN 4–8 槽格式；单拍读卡钩点审计（F1 APP1 / H4 半按） | 设计/审计；LOADER 定 APP1 |
| `P4.1-MEMORY-MAP.md` / `P4.1-T0-BUILD-PLAN.md` | T0/LOOKS/P40b 内存分区；T0 构建计划与 C1–C6 裁定 | 设计/计划 |
| `P4T0-BUILD-REPORT.md` / `P4T0-AUDIT.md` / `P4.1-ROUND1-REPORT.md` | T0 候选包、独立复核、P4.1 首轮集成报告 | T0 已上机；t39 PASS_WITH_FINDINGS |
| `P4T0-VERDICT.md` / `P4-HOOK-PHASE-VERDICT.md` | T0 真机判决（H3 晚一拍、读卡成立）；LOADER 相位（C=APP1、下一张生效） | 真机+静态 |

## 四、读法建议

1. 改某条通道 → 先在 `CHAIN-ATLAS-2026-11-17.md`（综合层）定位它属于哪一环，再进各链小地图；`ATLAS.md` 只是骨架。
2. 选落点 → 只看 `dead-zones.md` 与 `mem-regions.md`；不要相信「全 FF 就是空的」。
3. 这些图都是**静态**结论；真机验证记录在 `docs/archive/snapshots/STATUS-2026-11-16.md`。
