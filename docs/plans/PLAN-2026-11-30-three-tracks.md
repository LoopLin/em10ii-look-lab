# 三轨计划（2026-11-30）：描述符 / CPU2 YC / 官方 LUT

> ⛔ **已冻结（2026-12-05）** — 三轨是 HSL 冻结期的产物；其中「12 区 HSL 走 hook」现由 `PLAN-MAP.md` 的 B7 承接，其余两轨已被插件路线取代。
> 现行：`docs/PLAN-MAP.md`。本文只作历史。

> 状态：计划，未构建、未写卡、未刷机。
> 背景：HSL 标准档路线已由用户冻结。新的目标不是“再找一个 HSL 注入点”，而是从三条更接近原厂机制的路径里，找一条能继续推进四款 film look 的路。
> 原则：先静态/离线，后模拟，最后才真机；任何包仍走五道门 + CAPS。

## 0. 总结论

| 轨道 | 要回答的问题 | 价值 | 成本 | 先做 |
|---|---|---|---|---|
| A. 52B 描述符 | 标准 V/N/M/P 是否各有一个合法参数块？六轴色控/矩阵/tone 是否在里面？ | 最高：可能一次解决 M/P tone 和 V/N 颜色 | 中 | 是 |
| B. CPU2 YC + 六轴色控 | 能否在预览/直出汇合后的 YC 层做同源 look？六轴色控在标准档到底怎么开？ | 高：WYSIWYG 的正路 | 高 | 并行静态 |
| C. 官方 LUT 重做 M/P | 不碰固件，能否把 P 拉回正常亮度、M 找回对比？ | 中高：立刻改善 V4 | 低 | 并行离线 |

**决策顺序：A 成功 → 走数据补丁；A 失败、B 成功 → 走 YC hook；A/B 都失败 → 只做 C 的 V5 tone 收口；三条都失败 → V4 冻结，不再投固件。**

**A1 结果（2026-11-30）：结构 PASS，“52B 原生四套独立参数”FAIL。** 52B 是 13 个 u32 指针；516/516 个 slot1..12 全为 `0x605EC96C` 恒等；标准 V/N/iE/P 共用 n0/n1，仅 Muted n2/n3。A1 实际等价于“V/N/iE/P 共用 + Muted 单独”，不能当四款独立 look 的原生参数块落点；**不否定 V4 已用 k=1..4 输出四套不同 JPEG look**。A 轨道不再做“一档一 descriptor”。

**B1 结果（2026-11-30）：NEEDS_REVISION，不是 PASS，也不是已证 FAIL。** `0x604716C1` 不是 17 字曲线构建点，但 qa 证它在 `+0xA4..+0x130` 窗口写 base+0xBC，且 `0x6047F723` 清 `+0xBE..+0xC8`；`+0xA4/+0xE8` 是 E-M10 I 偏移移植，E-M10 II 同义未证；34 段 clr 清单不可复现，不能判“主 CPU 不写曲线”；六轴门仅静态旁证。先不做只读 dump，窗口未证不可解释。

## 0.1 术语（2026-11-30 强制，不再混用）

| 名称 | 指什么 | 在哪 |
|---|---|---|
| **六轴色控** | 总称：6 个色相家族 ×（hue 偏移 + sat 增益）= 12 个 i16 | 概念 |
| **六轴预设表** | ROM 里的静态预设值，12×24B，A/B 两套 | `0x605ECF5A` |
| **六轴运行时块** | request/out 里 ISP 真正读的 12 个 i16 | 运行时 |
| **六轴门** | 标准档是否走六轴色控的开关 | `ctx+0x3C0` |

以后禁止把前三个都简称为“六轴”。

## 1. 轨道 A：拆 `0x604B8F1A` 的 52 字节描述符

### A0. 已知

- 我们文档里 `0x604B8F1A` 是“选择器/工厂”：按 4 字节 key 在 64 项表里查，返回一个 **0x34 = 52 字节参数块**；真正的应用/上传在别处（静态，待复核）。
- fishcu 在 PEN-F 上：45 条 descriptor，步长 0x34，每条 = table 指针 + 12 个 gain 指针；模式 hash 表 → descriptor。
- caduceus 在 E-P7 上：模式 key → hash 表 → 52B descriptor（表指针 + 12 子指针），表 3028B，尾部 4B enable mask。
- **假设**：E-M10 II 的 `0x604B8F1A` 返回块与这个形状同构；若成立，标准 V/N/M/P 就有合法参数入口。

### A1. 静态拆解（先做，不构建）

1. 找 64 项 key 表：4 字节 key + 目标地址/索引；确认 V/N/M/P 的 key 是否落在不同项。
2. 对每个 key 取 52B 块，按“1 个 table 指针 + 12 个指针 + 剩余字段”解析；记录每个指针指向的地址、长度、内容类型（tone/矩阵/色度/六轴色控/未知）。
3. 找 52B 块的消费者：谁读这些指针？是否走标准 V/N/P 的 H1/close 路径，还是只走 ART/CC。
4. 确认六轴色控是否在 52B 块内：12 个 gain 是否就是六轴预设表的 A/B 套；`ctx+0x427` 选 A/B 的字段是否在这里。
5. 追 `0x604B8F1A` 的调用点：标准档是否调用它；若标准档不调用，谁调用、什么条件。

**产物**：`docs/map/DESCRIPTOR-604B8F1A.md`、`docs/map/DESCRIPTOR-BLOCKS.json`。

### A2. 动态验证（om-emu / libsim，不上卡）

- 选一个不影响开机的字段（先只读探针），在模拟器里改 52B 块的 table 指针，观察 tone/矩阵/色度输出是否变。
- 必须带 `--patch`；libsim 只证明字段搬运，不证明 ISP。
- 通过标准：至少一个字段的改动能在模拟器里产生可归因的输出变化；否则 A 判负。

### A3. 若 A 成立：V5 数据补丁

- 只改 52B descriptor 的指针/字段，不写代码钩子（除非消费者需要）。
- 先做 M/P tone；再做 V/N 颜色；每次只改一档。
- 五道门 + CAPS；真机 V/N/M/P 各 1 张；P 的 Ymed 回到 80–90，M 有对比。

### A 的 kill criteria

- 52B 块不是 table + 12 指针；
- 标准 V/N/M/P 的 key 指向同一块，或标准档根本不调用 `0x604B8F1A`；
- 改指针在模拟器里没有任何可归因变化。

## 2. 轨道 B：CPU2 YC 层 + 六轴色控

### B0. 已知

- cmdada 的 E-M10 I 插件：`on_hw(yc, fw_chroma, shots)` 在 CPU2 上、固件构建完 YC 寄存器镜像后回调；静态和 LV 同一条路；YC 曲线在 `yc[0x29..0x39]`、`yc[0x3a..0x4a]`。
- 六轴色控分两层：**六轴预设表**在 ROM `0x605ECF5A`（12×24B，A/B 两套，`ctx+0x427` 选）；**六轴运行时块**是 request/out 里 ISP 实读的 12 个 i16；**六轴门**在 `ctx+0x3C0`，标准档 0、ART `0x6B` 才开。S85 改的是预设表，门没开，所以无反应。
- 六轴色控只管 hue/sat，不解决 P 的 tone；它只能作为“颜色层”的一部分。

### B1. 静态签名匹配（先做）

1. 在 E-M10 II 镜像里找“YC 寄存器镜像构建完之后”的 writer：对照 cmdada 的 `sub_7DE10D0B`（chroma writer）/`sub_7DE0DC8B`（big）的指令形状，不搬地址。
2. 找 17 字 YC 曲线：`yc[0x29..0x39]`、`yc[0x3a..0x4a]` 的同构偏移；确认静态/LV 是否共用。
3. 找六轴色控在标准档的合法入口：52B 块内是否有六轴运行时块字段；`ctx+0x3C0`（六轴门）之外是否有标准档开关。
4. 若找不到 CPU2 YC writer，B 只保留“六轴色控在 52B 块内”的子问题，不单独做 hook。

**产物**：`docs/map/CPU2-YC-CANDIDATES.md`、`docs/color/SIXAXIS-IN-DESCRIPTOR.md`。

### B2. 可行性判定

- 若找到 YC writer + 17 字曲线，且能静态证明静态/LV 同源：做只读计数探针（不上卡）验证路径。
- 若只找到六轴门，不写 hook；把六轴色控交给 A 的 descriptor 路线。

### B3. 若 B 成立：YC hook 设计

- 在 CPU2 YC writer 之后改 17 字曲线；预览/直出同源。
- 先做只读探针，再做单曲线写入；不碰 H1/out/APP1。
- 工作量比 A 大，只有在 A 失败后才升级为构建任务。

### B 的 kill criteria

- 找不到 CPU2 YC writer 或 17 字曲线；
- 静态/LV 不同源；
- 六轴色控只在 ART 门内，标准档没有合法开关。

## 3. 轨道 C：官方 LUT 重做 M/P（离线）

### C0. 目标

不碰固件，先把 V4 的 M/P 目标曲线做对：

- P：Ymed 41.7 → 80–90；
- M：sat 0.201 的低饱和保留，但找回对比，不偏粉；
- V/N：不回归。

### C1. 数据源

- Fujifilm 官方 33³ LUT（Classic Chrome / Pro Neg Hi）；
- abpy DCP 的 `<ToneCurve>` + `<LookTable>`；
- 现有 `build/looks_final/classic_chrome.json`、`pro_neg_hi.json` 的 `tone256`；
- V4 实际用的 B95 tone/矩阵/色度。

### C2. 分解与拟合

1. 把官方 LUT 拆成 tone（L* vs EV）+ 色相/饱和分带；
2. 用 24 色卡 + 灰阶 ramp 拟合 256×u16 tone；
3. 先只改 P 的 tone，再改 M 的 tone/矩阵；
4. 输出 2–3 个候选，记录 24 块 ΔE、P Ymed、M 对比/饱和。

**产物**：`docs/color/MP-TONE-FIT.md`、`analysis/mp-fit-2026-11-30/`、`build/looks_final/*.json` 候选。

### C3. 与 V5 的关系

- C 的候选只有在 A 或 B 给出“合法参数入口”后才进 V5；
- 若 A/B 都失败，C 仍可单独做 **tone-only V5**，只改 P/M 的 tone 表，不碰 HSL/门；
- 任何 V5 仍走五道门 + CAPS。

### C 的 kill criteria

- P 的 tone 拟合无法在不让 V/N 回归的前提下到 80–90；
- M 的对比来自矩阵/色度而不是 tone，单改 tone 无效。

## 4. 任务与角色（现有 `em10fw-phase1`，不新建 subagent）

| 任务 | 角色 | 依赖 | 产物 |
|---|---|---|---|
| A1 52B 静态拆解 | resolver + structs | 无 | ✅ `DESCRIPTOR-604B8F1A.md` / `.json`（结构 PASS，四档独立 FAIL） |
| B1 CPU2 YC 签名 | resolver + qa | 无 | ⚠️ `CPU2-YC-CANDIDATES.md` / `CPU2-YC-AUDIT.md`（NEEDS_REVISION） |
| C1 官方 LUT 数据准备 | qa/分析 | 无 | 目标曲线表 |
| C2 M/P tone 拟合 | builder2/分析 | C1 | `MP-TONE-FIT.md` |
| A2 模拟验证 | builder2 | A1 | 模拟记录 |
| B2 可行性判定 | qa | B1 | 判定 |
| 交叉审计 | qa | A1/B1/C2 | 审计报告 |

## 5. 里程碑与停止条件

- **M1（离线）**：A1 + B1 + C1 完成；能回答“52B 是不是合法入口”“有没有 CPU2 YC”“M/P 目标曲线是什么”。
- **M2（模拟）**：A2 或 B2 至少一条产生可归因变化；否则停止该轨道。
- **M3（真机）**：只有 A 或 B 成立，且 C 有候选，才构建 V5；五道门 + CAPS；真机四档各 1 张。
- **M4（决策）**：
  - A 成立 → 数据补丁路线；
  - A 失败、B 成立 → YC hook 路线；
  - A/B 失败、C 成立 → tone-only V5；
  - 都失败 → V4 冻结，不再投固件。

## 6. 不做

- 不做标准档 HSL 12 区；
- 不盲改 `0x605ECF5A` 静态 cell；
- 不搬 PEN-F/E-P7 地址；
- 不做第五个 look；
- 不在没有模拟证据时写卡；
- 不把“能开机”当“look 成功”。

## 7. 当前第一步

A1 已完成：结构 PASS，“52B 原生四套”FAIL。B1 已做但 **NEEDS_REVISION**，不再加团队任务，也不做未证窗口的只读 dump。下一步转 **C1/C2 离线 M/P tone/矩阵/色度**，不依赖 B；B1 保留为待证。C 出候选前不构建、不写卡。
