# HSL B3-P0 真机结果（2026-11-26）

## 0. 结论

P0 仪表工作正常：18 张里 17 张写出 `B3P0` 行，只有开机第一张 `PB260030` 是空白。

但这批数据**不支持**“Color Creator 走 `0x604B97F8` 选择器”这个假设：

- 标准 Natural：`H=N`（H1 命中，但 `O=ctx+0x3C0=0`）、`S=-`（selector 未命中）、`D=W`（d3 无 HSL 页位）。
- Color Creator：同样 `H=N / S=- / D=W`；**CC 没有进 selector**。
- ART1–ART14：9 个 `S=-`，只有 5 个 `S=0` 命中 selector（039、043、044、045、046），且 `O` 仍为 0、`D` 仍为 `W`。
- 所有 17 张的 d3 都是 `80003061`，bit3/bit16 都没有置位。

这推翻了两个此前假设：

1. **CC 的 HSL 不走这个 selector**；V/N/M/P 影像风格与 CC 的差异不在 `0x604B97F8` 这一层。
2. **ART 的 selector 确实存在**，但对这 5 个结构型滤镜才会被调用，而且它拿到的对象不是 `ctx+0x3C0`（H1 读到 0）。

因此 B3 的“给标准 `ctx+0x3C0` 造一个对象、再走 selector”方案，至少对 CC 不成立；ART 侧需要先看 selector 的 `a0` 对象到底是什么。

## 1. 逐张数据

`R=HSD`：H=H1、S=selector、D=d3；`N`=命中但对象为空，`-`=未命中，`W`=d3 读到但无页位。

| 文件 | 模式 | R | K | M | S | F |
|---|---|---|---|---|---|---|
| PB260030 | Natural（开机第一张） | 空白 | - | - | - | - |
| PB260031 | Natural | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260032 | Color Creator | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260033 | Color Creator | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260034 | ART1 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260035 | ART2 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260036 | ART3 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260037 | ART4 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260038 | ART5 | N-W | 0101 | 0000 | DEADBEEF | DEADBEEF |
| PB260039 | ART6 | N0W | 0302 | 0101 | 6175D198 | 01020068 |
| PB260040 | ART7 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260041 | ART8 | N-W | 0107 | 0300 | DEADBEEF | DEADBEEF |
| PB260042 | ART9 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |
| PB260043 | ART10 | N0W | 0302 | 0201 | 6175D190 | 0101006C |
| PB260044 | ART11 | N0W | 0107 | 0401 | 617F8DBC | 0101006C |
| PB260045 | ART12 | N0W | 0302 | 0504 | 6175D198 | 01010077 |
| PB260046 | ART13 | N0W | 0107 | 0601 | 617F8DC4 | 01010077 |
| PB260047 | ART14 | N-W | 0107 | 0000 | DEADBEEF | DEADBEEF |

## 2. 三个关键事实

### 2.1 H1 在每条路径都命中，但 O 恒 0

`H=N` 不是“H1 没跑”，是“H1 跑了，但 `ctx+0x3C0` 为 0”。  
这说明 H1 看到的 ctx 不是 ART selector 拿到的那个对象上下文；ART 的对象来自别处。

### 2.2 selector 只在 5 个 ART 上命中

命中者：

- 039：`F=01020068`，`obj=6175D198`
- 043：`F=0101006C`，`obj=6175D190`
- 044：`F=0101006C`，`obj=617F8DBC`
- 045：`F=01010077`，`obj=6175D198`
- 046：`F=01010077`，`obj=617F8DC4`

这些对象指针不是 `ctx+0x3C0`，但它们是**真实 ART 对象**。042/047 等没有命中，说明 selector 不是所有 ART 共用。

### 2.3 d3 全是 W

所有记录 `D=80003061`，bit3 和 bit16 都为 0。即使 selector 命中（039/043/044/045/046），也没有页位。  
所以“selector 命中 → 页选择发生”不成立；页选择还在更后面或另一个上下文。

## 3. 对 B3 的影响

- **CC 不是 B3 的复制源**：它根本没进 selector；CC 的 HSL 走别的 consumer。
- **ART 不是 B3 的现成模板**：selector 只对 5 个结构型滤镜调用，且对象不在 `ctx+0x3C0`。
- **`ctx+0x3C0` 造对象** 这条路无法解释 CC，也无法解释 ART 的 selector 对象。
- 下一步不是继续加对象，而是：
  1. 用 P0.1 只读 dump 这 5 个 `S` 对象（0x84 B）和它们的 `+0x30` filter 字；
  2. 追 CC 的 HSL 到底走哪个 consumer（不是 `0x604B97F8`）；
  3. 重新确认 d3 的页位写者/时机。

## 4. 原始记录

`analysis/hsl-b3p0-2026-11-26/records.txt`
