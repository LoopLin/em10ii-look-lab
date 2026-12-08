# V/N/M/P 影像风格 vs Color Creator：HSL 差异矩阵与判定方案

- 状态：**2026-11-26 方案分析；不构建、不写卡、不刷机。**
- 目标：不猜“V/N/M/P 影像风格缺什么”，拿已知能跑 HSL 的 Color Creator 当参考实现，逐项对照。
- 证据等级：**静态已证** / **静态推断** / **模拟** / **真机** / **未证**。
- 关联：`HSL-FOUR-SLOT-STATIC.md`（t168）、`HSL-FOUR-SLOT-DESIGN.md`（t169）、`HSL-TABLE-COPY.md`（t170）、`HSL-FOUR-SLOT-AUDIT.md`（t171）、`HSL-GATE-CONTRACT.md`、`HSL-DIRTY-TRIGGER.md`、`HSL-ISP-CONSUME.md`。

## 0. 结论先行

1. V/N/M/P 影像风格不是“少一个开关”，而是同时缺三样：**look 对象（`ctx+0x3C0`）**、**HSL 页选择位（d3 bit3/bit16）**、**publisher A 能拿到的 REAL 表 + mask**。
2. Color Creator 是目前已知能显示 HSL 效果的参考，但**不能假设它和V/N/M/P 影像风格走同一条消费者路径**。它可能：
   - 走同一个 selector `0x604B97F8` + publisher A；
   - 走另一条 Color Creator 专用 consumer；
   - 只用 12 区记录，不经过标准页选择。
3. 因此第一步不是造对象，而是**把 Color Creator 的运行时字段和V/N/M/P 影像风格并排测出来**。没有这张表，B3 的 P1/P2 仍是猜。

## 1. 差异矩阵（待填）

| 维度 | V/N/M/P 的 N（Natural）（已知/待测） | Color Creator（待测） | 判读 |
|---|---|---|---|
| 模式家族 | `ctx+0x10` / `rec+0x10` 非 3 | ? | 是否独立家族/子码 |
| 模式码 | `ctx+0x0C=0xF00D`（静态推断） | ? | 是否 `0x201`/`0xA200`/其它 |
| look 对象 | `ctx+0x3C0=0`（t168 推断） | ? | 是否有 0x84/0x1058 对象 |
| 对象类型 | 无 | ? | HSL 子对象/完整 look |
| HSL selector | 不经过 `0x604B97F8` | ? | 是否同一入口 |
| 页选择 d3 | bit3/bit16 都不置位 | ? | 靠页选择还是别的 consumer |
| bit16 写者 | `0x604B9F6F`，标准条件不满足 | ? | 是否由 CC builder 置 |
| bit3 写者 | 全镜像未找到 | ? | CC 是否有写者 |
| 数据源 | `ctx+0x0C=F00D`，拿不到 REAL | ? | REAL/FLAT/自有记录 |
| `ctx+0x24A` | 待测 | ? | selector 的 flag/分组 |
| `ctx+0x1C` | 待测 | ? | 子码/mode |
| publisher A | 标准 builder 走关闭支 | ? | 是否命中 `0x604B922D` |
| mask | 无 | ? | `out+0x3C4` 是否 0x7DF |
| consumer | `0x604790A2` 不调 | ? | 是否调、页 A/B |
| uploader | `0x60479960` 不调 | ? | `out+0x41C`/`ctx+0x64` 门 |
| 页头 PH/PL | 不写 | ? | `dst+0x34/0x38` 是否非 0 |
| 画面 | 无 HSL | 有色轮效果 | 最小差异在哪一步 |

> 表中“?”必须由 P0 只读真机读数填，不允许用“应该”补。

## 2. 把三样东西拆成九个子问题

### A. look 对象

1. Color Creator 是否让 `ctx+0x3C0 != 0`？值指向哪个对象？
2. 对象是 0x84 B 的 HSL 子对象，还是 0x1058 B 的完整 look？
3. `+0x10` 是否指向 REAL `0x605F5A64`？`+0x1D..+0x80` 的 100 B 真实内容是什么？
4. `+0x18/+0x1A` 是否必须非 0？`+0x38` 的 bit28 是否置位？
5. 对象生命周期：谁创建/释放，refcount 在哪，切模式会不会 free？

### B. 页选择 / dirty

6. Color Creator 的 `d3=*(ctx+8)` 哪些位置位？bit3/bit16 谁写？
7. V/N/M/P 影像风格 bit3 真的无写者，还是写者藏在函数指针/中断/块拷贝里？
8. bit16 是 publisher 自置，还是模式 builder 置？V/N/M/P 影像风格能否只补这一位？

### C. 发布 / 消费

9. Color Creator 是否走 `0x604B97F8 → publisher A 0x604B922D`？flag/`ctx+0x24A`、`ctx+0x0C` 是什么？
10. consumer `0x604790A2` 和 uploader `0x60479960` 是否真的执行？`out+0x41C`/`ctx+0x64` 门是什么状态？
11. 如果 CC 不走 selector，它的 HSL 记录从哪条路进 ISP？找到那条 consumer。

## 3. P0 只读测量（建议）

### 3.1 样本

同一场景、同一曝光/WB，拍四组，每组至少 2 张（第一张可能空白）：

- V/N/M/P 的 N（Natural）；
- Color Creator；
- ART1 Pop Art；
- ART14 Partial Color（`0x0103007A`）。

### 3.2 读取字段

在每帧的以下点取快照，只写 EXIF，不改任何状态：

| 点 | 读什么 |
|---|---|
| `0x604B9754`（H1 入口） | `ctx+0x0C`、`ctx+0x10`、`ctx+0x3C0`、`ctx+0x24A`、`ctx+0x1C` |
| `0x60477F50`（d3 读出后） | `d3`、`*(ctx+8)` 地址、`out+8` 地址 |
| `0x604B97F8`（selector 入口） | `a0/obj`、`obj+0x30`、`ctx+0x24A`、`ctx+0x0C` |
| publisher A 返回后 | `out+0x3C4` mask、`out+0x2A4` 记录、`out+8` bit16 |
| consumer 后 | `dst+0x34/0x38` 页头、`dst+0x3F8` |

### 3.3 对象采样

- 若 `ctx+0x3C0 != 0`：先存对象地址、`+0x10`、`+0x18/+0x1A`、`+0x38`、前 0x20 B；  
- 若需要 0x84 B：分 3 张，每张带 32 B，按序号拼；不要在同一帧里读整块后写卡（避免 APP1 重入）。
- 采样只写 EXIF/内存模板，不写 SD 文件、不碰 fileif。

## 4. 判定树

### 情况 A：CC 有 O!=0，走 selector，d3 有 bit3/bit16

→ V/N/M/P 影像风格缺的就是这三样；B3 的 P1/P2 有明确复制源。  
→ 仍需确认 CC 的 `+0x38` bit28 和 100 B 块；否则 publisher 不保证。

### 情况 B：CC 有 O!=0，但不走 `0x604B97F8`

→ CC 用另一条 consumer；复制对象不够，必须找到 CC 的 HSL 记录入口。  
→ 先别构建 P1。

### 情况 C：CC 的 `O=0`，但 HSL 有效

→ HSL 不走 look 对象；B3 的“造对象”方向错，转查 CC 的记录/consumer。

### 情况 D：CC 的 d3 没有 bit3/bit16，但 consumer 仍执行

→ 页选择不是唯一入口；t168 的“族 0 帧永不选 HSL 页”需要限定为“标准 builder 路径”，不能推广到 CC。

## 5. Falsifier

- F1：CC 与V/N/M/P 影像风格的 `ctx+0x0C` 相同（`F00D`）但 CC HSL 有效 ⇒ 模式码不是关键，别在门上纠结。
- F2：CC 的 `O=0` 且 selector 命中 ⇒ 对象不是必要载体。
- F3：CC 的 selector 不命中但 `out+0x3C4=0x7DF` ⇒ 有另一条发布路径。
- F4：CC 的 d3 无 bit3/bit16 但 consumer 执行 ⇒ 页选择不是唯一路径。
- F5：V/N/M/P 影像风格与 CC 的 `+0x38` bit28 都不同 ⇒ 100 B 块必须先采样，不能填 0。

## 6. 边界

- 本文件只做方案分析，不构建、不写卡、不刷机。
- 不把 Color Creator 的地址/对象直接搬进V/N/M/P 影像风格；只把它当参考实现。
- UI/菜单索引表可按需修改（m11859），但必须证明“UI→设置字段/模式状态→consumer”；只改索引/标签不算改状态。
- 所有“?”必须真机/静态证据填写；未证不写成已证。
