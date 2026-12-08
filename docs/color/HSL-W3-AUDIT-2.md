# W3 v2 设计复审（t226，按 t225 修订稿）

> **Status: superseded (2026-11-27)** — numeric-base audit. This W3 design was never built or flashed; the erroneous decimal-derived offsets were corrected.

- 任务：t226，复审 `docs/color/HSL-W3.md`（v2，134 行/10,468 B）与 `build/HSL_W3.model.json`。
- 只审设计；未构建 BIN、未写卡、未刷机。
- 复审对象是 t225 对 t221 FAIL 的 F1–F4 修订；不是 t219 旧稿。
- 结论：**FAIL**。t221 的 F1（HW patch 9 B）已修正，F2/F3 的语义和门基本成立；但代码岛冲突声明不完整，且 model 的预测 #3/#4 自相矛盾。设计不能按当前文字进入构建。

## 1. 通过项（独立核对）

### 1.1 HW patch 严格 8 B，重放 3 条 stock

stock `0x604F8F4E` 8 B：`43 1C F1 D0 FA C0 BC 00`（`mov a0,(28,SP)` / `mov a0,d0` / `add 0xbc,d0`）。窗口正好 8 B，返回点 `0x604F8F56`。

v2 的 patch 写作 `DC <rel32> CB CB CB`：5 B jmp + 3 B 填充 = 8 B。桩内必须重放上述 3 条 stock 后 `jmp 0x604F8F56`；doc §2 已写死，且不再使用 t219 的 9 B patch。此处通过。

### 1.2 HX patch 9 B，重放 5 条 stock

stock `0x60483209` 9 B：`47 04 82 92 27 4C 39 F1 7B`；v2 patch `DC <rel32> CB 00 00 00` = 9 B；桩重放 5 条后返回 `0x60483212`。HX 桩零 deref、只缓存寄存器和计数。此处通过。

### 1.3 deref 门：X / O 两级都有对齐、段内、段末

doc §3 的硬门：
- `X`：非 0、4 B 对齐、`0x60000000 ≤ X < 0x62000000`、`X+0x3938 ≤ 0x62000000-4`；
- `O`：非 0、4 B 对齐、`0x60000000 ≤ O < 0x62000000-0x34`；
- `F/D` 只在 O 过门后读；`R` 只在 X 过门后读；
- 任一门失败：该字段写 `FFFFFFFF`、清 B 位、**不读**、行照写。

按整数边界核对，`X+0x3938` 的 4 B 读、`O+0x30`/`O+0x10` 的 4 B 读、`R` 的 2 B 读都不会越过 `0x62000000`；上位界是任务允许的宽松口径，doc §3 也明确说段 3 实际末端更紧。此处通过。

### 1.4 数据岛：0x605F2250..0x605F2360

独立复核：
- stock 镜像 `0x605F2250..0x605F2450` 连续 512 B 全 0；
- 26 个 `build/*.allow.json` 共 146 条区间，按“长度/结束地址”两种记录格式归一后，与 272 B 数据岛 **0 重叠**；
- 全镜像 32 位小端扫描（4 种偏移）落入该区间 **0 处**。

数据岛通过。注意：allow 文件并非统一格式，复核时必须同时接受“长度”和“绝对结束地址”两种写法；只看第二种会误报重叠。

### 1.5 行语义与未证项

doc §6 已把语义改成“每次 APP1 调用一行、同张后写覆盖、n=调用序号”，并明确：
- 行数 = APP1 调用次数，不等于照片数；
- “每张恰好一次”“行数=照片数”均列为未证（§9 U5）；
- 一枪两次时第二次 a0 是否同一块（U6）也列为未证。

这一点通过；t221 F2 的“每张一行”冒充已消除。

### 1.6 仍是 2 钩、无 call、无 out/ISP 写

v2 只保留 HX `0x60483209` + HW `0x604F8F4E`，不再挂 H1/H4；HX 零 deref；HW 只写 EXIF 行，不写 out/ISP/tone/矩阵。桩内禁止 `dc/dd`、MMIO 立即数、写 out/X+0x3938/ctx/obj、bset/bclr。此处通过。

`python tools/model_gate.py --model build/HSL_W3.model.json --json` 返回 `ok: true`，11 条 predictions / 4 observables 齐全。

## 2. Findings

### F1（blocker）代码岛冲突声明不完整

doc §4.1 只声明代码岛 `0x605F2600..0x605F2710` 与 `HSL_P02B`/`HSL_P02B_W` 互斥。实际按 `build/*.allow.json` 归一区间扫描，该岛与 **20 个** allow 包重叠，不止两个：

`HSL_A`、`HSL_ARTP01`、`HSL_ARTP01B`、`HSL_B3P0`、`HSL_BP0`、`HSL_BP1`、`HSL_P02`、`HSL_P02B`、`HSL_P02B_W`、`HSL_P02B_W2`、`HSL_P1`、`HSL_P1B`、`HSL_P1C`、`P4T0`、`T0bA`、`T0bA2-P0`、`T0bA2-P0b`、`T0bA2-P0b2C`、`T0bA2-P0b2C2`、`T0bL`。

其中 `HSL_A` 从 `0x605F2600` 起就有 stub，`HSL_ARTP01/B` 覆盖到 `0x605F2A00`，`P4T0` 覆盖到 `0x605F2B10`；W3 的 HX/HW 桩会直接覆盖它们。只写“与 P02B/P02B_W 互斥”会让构建者误以为可与其他包共存，属于安装安全声明不完整。

要求：要么把代码岛移到与所有 allow 区间不重叠的位置；要么在 doc §4.1 明确列出全部 20 个冲突包，并在构建/allow 检查里机器拒绝共存。仅靠文字“互斥单用”不够。

### F2（medium）model 的 prediction #3/#4 自相矛盾

`build/HSL_W3.model.json`：
- #3 “`*(X+0x3938)` 非 0 的照片比例（ART/Natural 全部）” = `0.0`；
- #4 “`*(X+0x3938)` 非 0 的照片比例（仅 ART 家族）” = `1.0`。

如果 #3 的“ART/Natural 全部”包含 ART，则 #3=0 与 #4=1 不可能同时成立。模型必须把 #3 改成“仅 Natural/非 ART”，或把两组合并成一个可检验的分组预测；否则判读时无法知道该信哪条。

### F3（low）prediction #8 仍是 n/N 比值，且容差使其近乎不可证伪

`#8 APP1 对一张照片的调用次数（n 终值 / 照片数）` 给 `1.0 ± 1.0`：区间覆盖 0..2，几乎任何结果都能通过。doc §6 已明确“n 不等于照片数、U5 未证”，模型却仍以 n/N 比值作为预测。建议改成观测三元组（n 终值、照片数 N、n-N 差值），并删除“1.0 ± 1.0”的假预测。

### F4（low）prediction #9 假设首行一定是空白哨兵

`#9 首行 B=0 且 X/O 全 F 的行序号 = 1` 假设第一次 APP1 调用早于安装器；但 HX 计数和安装路径的相对顺序并未在本设计中证明。建议标为“预期/可被推翻的观测”，不要作为硬预测。

## 3. 结论与放行条件

- t221 F1（9 B patch）已修正；F2 行语义、F3 门、数据岛、2 钩约束均通过。
- 但 F1 的代码岛冲突声明不完整，是构建前的安装安全问题；F2 的 model 预测矛盾会让判读不可复现。故 **FAIL**。
- 放行条件：列全 20 个冲突包（或换岛）并在构建/allow 检查里机器拒绝共存；修正 model #3/#4（及 #8/#9 的措辞）。这两项完成前不建议构建 BIN。

未构建、未写卡、未改固件；本轮只写本审计文件。
