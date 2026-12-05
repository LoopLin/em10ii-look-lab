# A4 定论：consumer `0x604790A2` 在 mask≠0 时**会**写 `dst+0x3F8`

只读/离线：本文全部证据来自 libsim（`tools/em10_run.py`，PFMN002）对 **stock payload** 里 consumer 的直接复跑。
不构建固件、不写卡、不刷机、不改门禁。证据等级：**【铁证·模拟】**＝模拟器实测字节 + PC 命中；**【铁证·静态】**＝反汇编。

## 0. 结论（一句话）

**选「mask 写入」。** `mask != 0` 时 `dst+0x3F8` 被写进 **mask 本身**（0x7DF → `df 07 00 00`），写它的是
记录拷贝循环的第 **73** 次迭代（PC `0x6047913A`）；`mask == 0` 时循环被跳过，由 PC `0x6047914A` 显式写 0。

因此三种说法里：
- ✅ `docs/map/hsl-desc-path.md:16-19`「mask=0x7DF → `dst+0x3F8=0x000007DF`，mask=0 → 显式写 0」——**实测成立**；
- ❌ `docs/color/HSL-H0H1-AUDIT.md:123-124`、`docs/color/HSL-GATE-INJECT.md:23/168/295`「mask≠0 时只拷记录、
  不写 `dst+0x3F8`，页 enable 仍为 0」——**不成立**（见 §2 的机制与 §3 的 store 证据）；
- 也不是「只在 d0==0 时写 0」那种二选一：两条路径都会让 `0x3F8` 有定义值，只是**写者不同**。

## 1. 反汇编：分支与循环

`0x604790A2` 是叶子函数（反汇编 0x200 B 内 **0 条 call**），入口 `a0=dst`、`a1=out`：

```
6047911E  25 C4 03        mov 0x3c4,a1        # a1 = out + 0x3C4（mask 的位置）
60479121  F1 65           add d1,a1
60479123  71              mov (a1),d0         # d0 = mask
60479124  A0 00           cmp 0x0,d0
60479126  C8 1B           beq 0x60479141      # mask==0 → 显式写 0 分支
60479128  26 D8 02        mov 0x2d8,a2        # a2 = dst + 0x2D8
6047912B  F1 6E           add d3,a2
6047912D  25 A4 02        mov 0x2a4,a1        # a1 = out + 0x2A4（12 区记录）
60479130  F1 65           add d1,a1
60479132  24 F8 03        mov 0x3f8,a0        # a0 = dst + 0x3F8  ← 循环的“结束指针”
60479135  F1 6C           add d3,a0
60479137  DB              setlb
60479138  79              mov (a1),d2
60479139  9B              mov a2,a3
6047913A  6B              mov d2,(a3)         # ★ 写 dst+0x2D8.. ，第 73 次就是 dst+0x3F8
6047913B  51              inc4 a1
6047913C  52              inc4 a2
6047913D  B2              cmp a0,a2
6047913E  D7              lls                 # ★ loop while lower-or-same（无符号 ≤），含“相等”
6047913F  CA 0C           bra 0x6047914B
60479141  79              mov (a1),d2         # mask==0：d2 = *(out+0x3C4) = 0
60479142  58 00           mov (0,SP),d0
60479144  FA C0 F8 03     add 0x3f8,d0        # d0 = dst + 0x3F8
60479148  F1 E0           mov d0,a0
6047914A  68              mov d2,(a0)         # ★ 显式写 0
```

**机制**：`lls` 是「loop while lower-or-same」，即 **≤**，不是「不相等就继续」。所以 `a2` 追平 `a0 = dst+0x3F8`
之后**还会再迭代一次**：第 73 次迭代把源指针第 73 个 dword 写进 `dst+0x3F8`，然后 `a2 = dst+0x3FC > a0` 才退出。
源指针 `out+0x2A4 + 72×4 = out+0x3C4`，正是 **mask 自己**——这就是 `dst+0x3F8` 恰好等于 mask 的原因。

按「`!=` 退出」读这段循环会得到 72 次迭代、`dst+0x3F8` 不写，这正是 A4 冲突的来源；实测迭代次数是 **73**。

## 2. 实测：七个用例

合成上下文：`dst = 0x61E0C000`（预填 `0xA5`，`dst+0x3F8` 先放哨兵 `0xDEADBEEF` 以检测“是否被写”）、
`out = 0x61E0A000`（预填 `0x5A`；`out+0x00=0x11223344`、`out+0x04=PH`、`out+0x3C4=mask`、`out+0x408=0x7F`）。
从 `0x604790A2` 跑到 `0x60479277`（`retf`，所有 store 已完成）。

| 用例 | mask | out+0x04（PH） | `dst+0x3F8` | PC `0x6047914A` 命中 | PC `0x6047913A` 命中 | `dst+0x2D8` | `dst+0x3F4` | `dst+0x3FC` | `dst+0x34` | `dst+0x38` |
|---|---|---|---|---|---|---|---|---|---|---|
| mask0_ph0 | 0 | 0x0 | **0x00000000** | 1 | 0 | 0xA5A5A5A5 | 0xA5A5A5A5 | 0xA5A5A5A5 | 0x11223344 | 0x0 |
| mask0_ph1 | 0 | 0x11000 | **0x00000000** | 1 | 0 | 0xA5A5A5A5 | 0xA5A5A5A5 | 0xA5A5A5A5 | 0x11223344 | 0x11000 |
| mask01_ph0 | 0x1 | 0x0 | **0x00000001** | 0 | 73 | 0x5A5A5A5A | 0x5A5A5A5A | 0xA5A5A5A5 | 0x11223344 | 0x0 |
| mask7df_ph0 | 0x7DF | 0x0 | **0x000007DF** | 0 | 73 | 0x5A5A5A5A | 0x5A5A5A5A | 0xA5A5A5A5 | 0x11223344 | 0x0 |
| mask7df_ph1 | 0x7DF | 0x11000 | **0x000007DF** | 0 | 73 | 0x5A5A5A5A | 0x5A5A5A5A | 0xA5A5A5A5 | 0x11223344 | 0x11000 |
| maskffff_ph0 | 0xFFFFFFFF | 0x0 | **0xFFFFFFFF** | 0 | 73 | 0x5A5A5A5A | 0x5A5A5A5A | 0xA5A5A5A5 | 0x11223344 | 0x0 |
| mask7df_longpath | 0x7DF | 0x11000 | **0x000007DF** | 0 | 73 | 0x5A5A5A5A | 0x5A5A5A5A | 0x5A5A5A5A | 0x11223344 | 0x11000 |

逐条读法：

- **`dst+0x3F8` 的写者随 mask 分支切换**：mask=0 → `0x6047914A` 写 1 次；mask≠0 → `0x6047913A`（循环）
  写 73 次，最后一次落在 `0x3F8`。两种情况下 `0x6047914A` 与循环**互斥**（表中 1/0 列互换）。
- **哨兵被覆盖**：`0x3F8` 预填 `0xDEADBEEF`，mask≠0 的用例里变成 mask 值本身 ⇒ 确实有 store，且值源自
  `out+0x3C4`（mask=1 → 1，mask=0x7DF → 0x7DF，mask=0xFFFFFFFF → 0xFFFFFFFF，三点独立佐证）。
- **邻居边界**：`dst+0x2D8`、`dst+0x3F4` 都被拷成 `0x5A5A5A5A`（来自 `out` 的预填），`dst+0x3FC` 在短路径
  （`out+0x408==0x7F`）保持预填 `0xA5A5A5A5`、长路径被写——说明循环确实在 `0x3F8` 处“多走一步”，
  而 `0x3FC` 之后由别的代码写。
- **页头**：`dst+0x34 = out+0x00`、`dst+0x38 = out+0x04`，由函数开头**无条件**的第一段拷贝（`dst+0x34..0xB8`
  ← `out+0x00..0x84`）落下；PH 位只影响第二/第三段是否拷贝，不影响页头本身。所以「页 enable 仍为 0」
  只在 `out+0x04 == 0` 时成立，consumer 自己不产生这个 0。

## 3. store 明细（PC + 值）

| PC | 指令 | 条件 | 目标 | 值 |
|---|---|---|---|---|
| `0x6047913A` | `mov d2,(a3)` | mask≠0，循环第 1..73 次 | `dst+0x2D8..0x3F8`（步长 4） | 第 i 次 = `*(out+0x2A4+4(i-1))`；第 73 次 = `*(out+0x3C4)` = **mask** |
| `0x6047914A` | `mov d2,(a0)` | mask==0 | `dst+0x3F8` | `*(out+0x3C4)` = **0** |
| `0x604790AD` | `mov d0,(a2)` | 总是 | `dst+0x24` | 0 |
| `0x604790B2` | `mov d0,(a2)` | 总是 | `dst+0x28` | 0 |
| `0x604790BE` | `mov d0,(a2)` | 总是 | `dst+0x34..0xB8`（33 个字） | `out+0x00..0x84` |

## 4. 哪些是合成的、哪些是真的

- **真的**：consumer 的机器码来自 stock payload（`analysis/00_0100_40300020.decoded.bin`，基址 `0x60021020`），
  执行的是真实指令；`dst`/`out` 的**地址**是合成的，但函数只通过 `a0`/`a1` 访问它们，不依赖任何全局。
- **合成的**：`dst` 预填 `0xA5`；`out` 预填 `0x5A`；`out+0x00=0x11223344`、`out+0x04=PH`、
  `out+0x3C4=mask`、`out+0x408=0x7F`（短路径）或 `0x00`（长路径）。这些值只用来判定“写没写、写成什么”，
  不代表真机取值。
- **未覆盖**：真实调用路径上的 dirty bit 门控（`0x604789CF` 的 bit3/0x10000）没有跑；本测试是**从 consumer
  入口**起跑，回答的正是“consumer 自己写不写”这个问题，不回答“它会不会被调用”。

## 5. 边界与残留

- 只有模拟值，没有真机数据。
- 只测了 mask ∈ {0, 1, 0x7DF, 0xFFFFFFFF}；机制上任何非零 mask 都应该落进 `0x3F8`（已用 3 个非零值验证）。
- `dst+0x38` 的语义（页 enable）取决于调用方在 `out+0x04` 放什么；本文只证明 consumer **原样搬运**。
- 没有验证 `0x3F8` 之后 ISP 侧是否真的把它当 enable（那是另一条链，本任务不问）。

## 6. 复现

```bash
python .tmp/t154/mask_test.py        # 七个用例，结果写 .tmp/t154/results.json
```

单跑（mask=0x7DF、PH=0）：

```bash
python tools/em10_run.py --image analysis/00_0100_40300020.decoded.bin \
  --pc 0x604790A2 --breakpoint 0x60479277 \
  --reg A0=0x61E0C000 --reg A1=0x61E0A000 --reg SP=0x61E08000 \
  --code 0x60478000:0x2000 --rw-any 0x61E00000:0x10000 --limit 200000 --trace 60000 \
  --poke 0x61E0C000=$(python -c "print('a5'*0x460)") \
  --poke 0x61E0C3F8=efbeadde \
  --poke 0x61E0A000=$(python -c "print('5a'*0x420)") \
  --poke 0x61E0A000=44332211 --poke 0x61E0A004=00000000 \
  --poke 0x61E0A3C4=df070000 --poke 0x61E0A408=7f000000 \
  --out .tmp/t154/run_single.json
```

## 7. A4 审计状态

**CLOSED（已定论）**：`dst+0x3F8` 在 mask≠0 时被写入（值 = mask），mask==0 时写 0；不存在“永不写非零”。
连带修正 `docs/color/HSL-GATE-INJECT.md` 的风险表与 U4 条目（原文“页 enable 可能仍为 0 ⇒ 发布无效”
的**前提不成立**，该风险应降级/撤销），以及 `docs/color/HSL-H0H1-AUDIT.md` §3.2 的结论段。
