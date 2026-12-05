# HSL-ART-P0.1 只读仪表设计（selector / bit16 / 真 dirty / U1）

> 只设计；**不构建 BIN、不写卡、不刷机**。目标：用 5 个只读钩 + 272 B 数据，一次上机同时回答
> **U1**（ART obj 的 out 与 consumer 帧 obj 的 out 是否同一）与 **U2**（bit16 置位后 consumer/uploader 是否运行期执行）。
> 不做任何功能写入：不写 tone/矩阵/色度/UI，不调 publisher/consumer，不改 mask/bit16。
> 证据等级：**静态已证**（字节实读）· **未证**（必须真机，本包要回答的）。

## 0 结论 / 判读一页

| 观测 | 含义 | U1/U2 判据 |
| :-- | :-- | :-- |
| `S=1` + `O=obj` | selector 命中，ART HSL 分支进入 | 未命中则本图不参与 |
| `D=1` + `B=10018` 中的 bit16 | builder 在 selector 之后置了页位 | `bit16=0` ⇒ U2 第一步就断（builder 分支没跑到） |
| `C=xxxx` 的 bit16/bit3 | **真 dirty 字** `*(*(obj+8))` 在 refresh host 入口的值 | `bit16=1` ⇒ refresh 被调度到页 B |
| `F=frame_out` vs `O` 侧的 `out` | U1 的直接答案 | `X=1` 同一；`X=0` 不同；`X=2` 不可比 |
| `CC` | consumer `0x604790A2` 入口计数 | `B bit16=1 且 CC>0 且 M≠0` ⇒ U2 成立 |
| `M=u16[out+0x3C4]` | publisher A 写出的 mask | `M=0` ⇒ 记录没写进去（分支/表错） |

**明确不做**：不沿用 P0 的 `D=W` 作为页位结论——P0 的 D 是 selector 入口的**寄存器 d3**，不是 dirty 字；本包把“真 dirty”单列在 `C` 字段。

## 1 钩点（5 个，全部写死字节 + 恢复点）

| 钩 | 地址 | 窗口 | stock 字节 | 补丁 | 恢复点 |
| :-- | --: | --: | :-- | :-- | --: |
| **H-S** | `0x604B97F8` | **8 B** | `92 F8 26 04 FA 41 4A 02`（`mov a0,a2`；`mov (4,a2),a1`；`movbu (586,a1),d0`） | `DC <rel32>` + `00 00 00` | `0x604B9800` |
| **H-D** | `0x604BA87B` | **5 B** | `CD 8E FD 00 00`（`call 0x604BA609`） | `DC <rel32>` | `0x604BA880` |
| **H-C** | `0x604789CF` | **8 B** | `93 F8 2B 08 7E F8 02 04`（`mov a0,a3`；`mov (8,a3),a2`；`mov (a2),d3`；`mov (4,a2),d0`） | `DC <rel32>` + `00 00 00` | `0x604789D7` |
| **H-CC** | `0x604790A2` | **6 B** | `F1 D5 F1 D3 43 00`（`mov a1,d1`；`mov a0,d3`；`mov a0,(0,SP)`） | `DC <rel32>` + `00` | `0x604790A8` |
| **HW** | `0x604F8F4E` | **8 B** | `43 1C F1 D0 FA C0 BC 00` | `DC <rel32>` + `00 00 00` | `0x604F8F56` |

- jmp 口径：`target = 指令地址 + disp32`（HSL_P1B 已按此构建，勿用 pc+5）。
- **H-S 必须 8 B**：5 B 会切断 `movbu (586,a1),d0`（`FA 41 4A 02` 是 4 B），留下半个操作数。
- H-D 选 `0x604BA87B`（`call` 本身 5 B，正好整条），不选 `0x604BA87A`（1 B 的 `mov a2,a0` 需要 6 B + 1 B 填充，等价但多 1 B）；`0x604BA87A` 已确认是**指令边界**（`call` 的 5 B 结束于 `0x604BA87A`）。
- H-C 取 8 B 是为了**先拿到 `d3`**（`mov (a2),d3` 在 `0x604789D3`）；只取 5 B 会丢掉 `mov (4,a2),d0` 的语义边界。
- H-CC 取 6 B（`43 00` 是 `mov a0,(0,SP)`），恢复 `0x604790A8`。
- 选 `0x604790A2` 入口而不是内部：此处 `a0`=dst、`a1`=out，能同时记 dst/out 与计数。

## 2 每个钩做什么（stub 规格）

所有 stub 的通用约定：
- 栈：每个入口 `add -0x20,SP`（本地 32 B，4 字对齐）；保存 `d0/d1/d2/d3/a0/a1/a2` 到 `(4..28,SP)`（**保存槽从 (4,SP) 起**：`call ...,[...],N` 把返回地址写在调用方 `(0,SP)`）；
- 不用 a3 作临时（H-C 的 a3 是 obj，H-D 的 a2 是 obj，均需保留原值）；
- 结尾恢复寄存器、`add 0x20,SP`、跳恢复点；**不重放被覆盖指令以外的任何调用**（H-S/H-C/H-CC 需重放；H-D 需重放 `call 0x604BA609`）。

### 2.1 H-S（`0x604B97F8` → `0x605F2610`）

1. 保存寄存器；
2. 重放 `mov a0,a2` / `mov (4,a2),a1` / `movbu (586,a1),d0`；
3. 记录到 S 记录：`obj=a0`、`ctx=a1`、`filter=u32[obj+0x30]`、`flag=u8[ctx+0x24A]`、`mode=u16[ctx+0x0C]`、`out=u32[obj+0x0C]`；
4. 若 `filter ∈ {0x01020068, 0x0101006C, 0x01010077}` → 在对象表里找/建槽，记 `obj/+0x04/+0x0C/+0x30/+0x34/+0x38`（+0x64 也记，24 B/槽，最多 6 槽）；
5. `S_VALID=1`、`S_CNT++`；
6. 恢复寄存器 → `bra 0x604B9800`（此时 d0 已由重放的 `movbu` 写好）。

### 2.2 H-D（`0x604BA87B` → `0x605F26C0`）

1. 保存寄存器；此时 `a2`=obj（builder 的 a2），`a0`=a2（`0x604BA87A` 已设）；
2. `out=u32[a2+0x0C]`；`B=u32[out+8] & 0x10018`（bit16=0x10000、bit3=0x8）；`M=u16[out+0x3C4]`；
3. 写 D 记录（obj/out/B/M）、`D_VALID=1`、`D_CNT++`；
4. 恢复寄存器；重放 `call 0x604BA609`（a0=a2 已还原）；`bra 0x604BA880`。

### 2.3 H-C（`0x604789CF` → `0x605F2700`）

1. 保存寄存器；
2. 重放 `mov a0,a3` / `mov (8,a3),a2` / `mov (a2),d3` / `mov (4,a2),d0`；
3. `C_OBJ=a3`、`C_DIRTY=d3`、`C_LIST=a2`、`C_FRAMEOUT=u32[a3+0x0C]`、`C_CNT++`、`C_VALID=1`；
4. 恢复寄存器 → `bra 0x604789D7`。

### 2.4 H-CC（`0x604790A2` → `0x605F2760`）

1. 保存寄存器；
2. `CC_DST=a0`、`CC_OUT=a1`、`CC_CNT++`（**只计数，不读 MMIO**）；
3. 重放 `mov a1,d1` / `mov a0,d3` / `mov a0,(0,SP)`；
4. 恢复寄存器 → `bra 0x604790A8`。

### 2.5 HW（`0x604F8F4E` → `0x605F27A0`）

- 结构复用 P1C/P1B：只读数据区，拼一行 EXIF（§4），写 `0x61894CA4`，**不 memset、不动 APP1 段长 0xA3FE**；
- 节流 `(CNT&1)==1`（每 2 张一行，避免占满 96 B）；`CNT` 饱和 `0xFFFF`。

## 3 数据区（`0x605F2A00`，272 B）

| 偏移 | 大小 | 内容 |
| --: | --: | :-- |
| `+0x00` | 4 | magic `"AP1\0"` |
| `+0x04` | 2 | `CNT`（HW 节流计数） |
| `+0x06` | 2 | `FLAGS`：bit0 S_VALID、bit1 D_VALID、bit2 C_VALID、bit3 HW 已写、bit4..7 保留 |
| `+0x08` | 24 | **S 记录**：`obj, ctx, filter, (flag<<8|mode), out, +0x38` |
| `+0x20` | 20 | **D 记录**：`obj, out, B, M, D_CNT` |
| `+0x34` | 20 | **C 记录**：`C_OBJ, C_DIRTY, C_FRAMEOUT, C_LIST, C_CNT` |
| `+0x48` | 8 | `CC_CNT`(4) + `S_CNT`(2) + 保留(2) |
| `+0x50` | 144 | **对象表** 6 槽 × 24 B：`obj,+0x04,+0x0C,+0x30,+0x34,+0x38` |
| `+0xE0` | 48 | 保留（给 U1 比较缓存/调试） |

- 对象表只按 filter 命中写入；同一 obj 重复命中只更新（`seen` 计数放保留区）。
- **总占用 272 B**，不越 `0x605F2B10`（其后 `0x605F2B14` 是活 u16 表）。

## 4 EXIF（一行，≤96 B）

```
AP1 n=01 S=1 D=1 O=6175D198 F=6175D198 B=10018 M=0000 C=00003061 X=1
```

| 字段 | 来源 | 说明 |
| :-- | :-- | :-- |
| `n` | `CNT` | 第几次写出 |
| `S` / `D` | FLAGS bit0/bit1 | selector / bit16 钩是否命中过 |
| `O` | S.out（ART obj 的 out） | 低 16 位以外也完整打印（8 hex） |
| `F` | C_FRAMEOUT（帧 obj 的 out） | 与 O 比较 |
| `B` | D.B（`*(out+8)&0x10018`） | bit16/bit3 直接答案 |
| `M` | D.M（`u16[out+0x3C4]`） | mask |
| `C` | C.C_DIRTY（真 dirty 字） | 低 32 位；bit16/bit3 看这里 |
| `X` | 计算：`O==F` → 1；`O!=F` 且两者非 0 → 0；否则 2 | **U1 判定** |

`CC` 次数若需要，用第二行（`AP1 n=01 CC=0004`）或把 `X` 后加 `U=0004`（字符预算见校验）。

## 5 判读（U1 / U2 各有独立 falsifier）

### 5.1 U1（ART out vs 帧 out）

| X | 含义 | 后续 |
| :-- | :-- | :-- |
| `1` | 同一 out ⇒ consumer 会读到 ART 写的 records | 进入 U2 |
| `0` | 不同 out ⇒ records 写进 ART 自己的缓冲，consumer 永远读不到 | ART 的 selector 与 ISP 之间缺“把 out 挂到帧对象”的一步 |
| `2` | 至少一侧为 0/未命中 ⇒ 本图不可判 | 重拍/换挡位 |

**Falsifier U1**：若 `S=1` 且 `D=1`（说明 selector 与 bit16 都发生）但 `X=0`，则“ART 的 HSL 记录会被 consumer 读到”这个假设被推翻。

### 5.2 U2（bit16 → consumer → uploader）

| 观测 | 结论 |
| :-- | :-- |
| `B` bit16=1，`C` bit16=1，`CC>0`，`M≠0` | **U2 成立**：consumer 运行期确实为 ART 的 out 跑过 |
| `B` bit16=1 但 `C` bit16=0 | refresh host 读到的 dirty 字里没有 bit16 ⇒ 置位与读取不是同一对象/同一时刻 |
| `B` bit16=1，`C` bit16=1，`CC=0` | 页位有但 consumer 未跑 ⇒ refresh host 未被调度/分支未进 |
| `B` bit16=0 | builder 的 `0x604B9F6F` 没跑到（分支/对象不符） |

**Falsifier U2**：`B` bit16=1 且 `C` bit16=1 且 `M≠0`，但 `CC=0`，则“bit16 会触发 consumer”被推翻。

## 6 预算与栈平衡

| 项 | 值 |
| :-- | :-- |
| 代码 | H-S ≈120 B、H-D ≈70 B、H-C ≈100 B、H-CC ≈50 B、HW ≈120 B、trampoline ≈40 B ⇒ **≈500 B**（≤ `0x3F0`=1008） |
| 数据 | **272 B** |
| 栈 | 每入口 `0x20`；被调 stub 内部不再 call（HW 除外：只调自身无嵌套） |
| 栈平衡 | 入口 `add -0x20,SP` + 出口 `add 0x20,SP`；保存区 `(4..28,SP)`，`(0,SP)` 留给返回地址 |
| 最大字节数 | EXIF 一行 ≤96 B（模板 78 字符 + NUL = 79） |

## 7 失败 / 未命中状态位

- `S=0`：本图 selector 未命中（正常，例如非 ART 或其它 ART）⇒ 不参与 U1/U2。
- `D=0` 但 `S=1`：selector 命中但 bit16 钩未命中 ⇒ builder 分支在 selector 之后没走到（U2 直接否定）。
- `C=0`：refresh host 未跑（整帧没刷新）⇒ 看帧序。
- `X=2`：U1 不可判（一侧为 0）。
- `M=0` 且 `B` bit16=1：records 可能没写进去（ds/表错）。

## 8 与既有包的关系

- 与 `HSL_P1C`（只读仪表）、`HSL_P1B`、`HSL_FOUR`（设计）**互斥**：都占 `0x605F2600..0x605F2B10`。
- 与 T0（`0x605F2600..0x605F2B10`）、P40b、LOOKS 也互斥 ⇒ 单独成包。
- 不读 MMIO（唯一“MMIO 相关”的 `+0x3F8` 只由 CPU 写 0，t143 已裁决，故本包不读）。

## 9 复现（只读）

```bash
python - <<'PY'
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
for a,n in ((0x604B97F8,8),(0x604BA87B,5),(0x604789CF,8),(0x604790A2,6),(0x604F8F4E,8)):
    print(hex(a), d[a-B:a-B+n].hex(' '))
PY
```

## 10 边界

只设计；未构建、未跑模拟器、未写卡、未刷机；不写 tone/矩阵/色度/UI；不声称 ART 的 HSL 已生效（U1/U2 由本包的 X/B/C/CC 判定）；不把 P0 的 `D=W` 当页位证据。
