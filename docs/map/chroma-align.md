# 色度块池奇基址 `0x605D4829` 对齐审计

日期：2026-11-15 · 结论级别：**不 fault（就实际固件链路而言）**
证据等级用 `[静态反汇编]` `[模拟器]` `[推理]` 标注。

---

## 0. 结论（先看这里）

1. **实际链路不 fault。** 全固件对 `0x605D4829` 的读取只有一处：`0x604AA30E` 起的 100 次
   `movbu (a0),d0` + `movbu d0,(a1)`（8 位读、8 位写）。字节访问没有对齐要求，
   所以奇数基址在本链路上**不是风险**。`[静态反汇编]` + `[模拟器]`
2. **池基址只被当成"立即数地址"装载过**（`mov 0x605d4829,a0`，共 2 条），
   取指针的函数 `0x604B4B24` 在全固件**只有一个调用点** `0x604AA297`，
   那个调用点的唯一用途就是上面那次 100 字节拷贝。没有任何指令读块内字段时用 `movhu`/`mov`。
   `[静态反汇编]`
3. **奇基址是数据布局的必然结果，不是笔误**：`0x605D4818` 起有一张 **17 字节**的
   阈值/分桶表（`00 03 07 0B 0D 11 16 1A 1D 00 01 02 03 04 05 06 07`），
   最后一个字节正好落在 `0x605D4828`，色度块池从**紧接着的** `0x605D4829` 开始。
   挪 1 字节就会踩到这张表的末字节。`[静态反汇编]`
4. **重要副作用发现（会影响全项目的对齐判据）**：本机这套 engine
   （`.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe`）是
   **NONSTRICT_ALIGNMENT**，对奇地址 u16/u32 读**不报 fault**，还会按字节拼出正确值。
   因此"模拟器里跑通 ⇒ 地址对齐"**不成立**；
   `docs/archive/one-offs/PENF-CHECKLIST.md:63`「对齐审计 —— 已验证：模拟器是严格的」这一条对当前 engine
   **已被实测推翻**（见 §3.4）。以后凡是用模拟器证明对齐安全的结论都要重做。
   `[模拟器]`

**总判定：不 fault。** 三种档位分开说：

| 问题 | 判定 | 证据 |
|---|---|---|
| 固件现有链路读 `0x605D4829` 是否 fault | **不 fault** | `[静态反汇编]` 100×`movbu`；`[模拟器]` 链路探针 0 fault、100 字节逐字节相等 |
| 若真按 u16/u32 读该奇地址，**真机**是否 fault | **会** | `[推理]`（MN10300 自然对齐要求 + PEN-F 真机重启事故记载；本机无真机，无法直测） |
| 若真按 u16/u32 读该奇地址，**本机模拟器**是否 fault | **不 fault** | `[模拟器]` 实测，见 §3.3 |
| `0x605D4829` 是否 4 字节对齐 | **否**（`0x…829 mod 4 = 1`） | `[静态反汇编]` 立即数与表项值均为 `0x605d4829` |

---

## 1. 数据布局与"为什么是奇数"

`[静态反汇编]` 镜像 `analysis/00_0100_40300020.decoded.bin`，`file_offset = ram - 0x60021020`：

```
0x605D4800  00 05 00 06 00 07 00 08 ... 00 10   ; 16 位阈值表（0x605D4800）
0x605D4818  00 03 07 0B 0D 11 16 1A 1D 00 01 02 03 04 05 06 07   ; 17 字节表，到 0x605D4828
0x605D4829  x[16]Cb ...                          ; 色度块池 k=0 起点（奇数）
```

- 池范围（k=0..64）：`0x605D4829 .. 0x605D618C`，块 `k` 在 `0x605D4829 + 0x64*k`，每块 100 B。
- k=0 实抓（100 B，结构与文档一致：`x[16]/y[16]/z[17]/pad` × Cb、Cr）：

```
k=0 @0x605d4829
  cb x[16]  00 00 00 00 40 80 c0 ff ff ff ff ff ff ff ff ff
  cb y[16]  00 00 00 00 40 80 c0 ff ff ff ff ff ff ff ff ff
  cb z[17]  00 00 00 00 80 80 80 80 80 80 80 80 80 80 80 80 80
  pad       00
  cr x[16]  00 00 00 00 40 80 c0 ff ff ff ff ff ff ff ff ff
  cr y[16]  00 00 00 00 40 80 c0 ff ff ff ff ff ff ff ff ff
  cr z[17]  00 00 00 00 80 80 80 80 80 80 80 80 80 80 80 80 80
  pad2      00
```

`0x605D4828` 这一字节 = `0x07`，是 `0x605D4818` 表的第 17 个字节，**不属于**色度块。

---

## 2. 指令证据（静态反汇编）

### 2.1 消费函数 `0x604AA228` 的取指针与拷贝

```
604AA296  9C                        mov a3,a0
604AA297  DD 8D A8 00 00 F0 18      call 0x604b4b24,[d2,d3,a2,a3],0x18   ; 全固件唯一调用点
604AA29E  B0 00                     cmp 0x0,a0
604AA2A0  C9 6E                     bne (0x604aa30e,PC)                  ; a0!=0 → 拷贝
604AA30E  95 1D                     mov 0x1d,a1
604AA310  F1 79                     add a2,a1                             ; a1 = ctx+0x1D（目标）
604AA312  85 9C                     mov 0x9c,d1                           ; 计数 100
604AA314  DB                        setlb
604AA315  F0 40                     movbu (a0),d0                         ; ← 8 位读
604AA317  41                        inc a0
604AA318  F0 51                     movbu d0,(a1)                         ; ← 8 位写
604AA31A  45                        inc a1
604AA31B  44                        inc d1
604AA31C  D9                        lne                                   ; 100 次
604AA31D  F8 63 1C                  movhu (28,a3),d0                      ; 这是 ctx+0x1C，与块无关
```

`[静态反汇编]` 拷贝体里**没有任何 `movhu`/`mov` 形式的块内读取**；`d1=0x9C` 配合
`inc d1; lne` 恰好 100 次。

### 2.2 取指针函数 `0x604B4B24`（含 selector / 过滤表分支）

```
604B4B24  93                        mov a0,a3
604B4B25  25 C0 03                  mov 0x3c0,a1
604B4B28  F1 7D                     add a3,a1
604B4B2A  71                        mov (a1),d0          ; u32 读 ctx+0x3C0（4 对齐，安全）
604B4B2D  A0 00                     cmp 0x0,d0
604B4B2F  C8 09                     beq 0x604b4b38
604B4B31  F0 01                     mov (a1),a0
604B4B33  20 1D                     add 0x1d,a0          ; 返回 *ctx+0x3C0 + 0x1D
604B4B35  DF F0 18                  ret [d2,d3,a2,a3],0x18
604B4B38  FA 43 2F 04               movbu (1071,a3),d0   ; ctx+0x42F
604B4B3C  A0 02                     cmp 0x2,d0
604B4B3E  C9 28                     bne 0x604b4b66
604B4B40  F8 63 0C                  movhu (12,a3),d0     ; u16 读 ctx+0x0C（4 对齐，安全）
604B4B43  FC C8 00 A4 00 00         cmp 0xa400,d0
604B4B49  C8 14                     beq 0x604b4b5d
604B4B4B  FC C8 00 A8 00 00         cmp 0xa800,d0
604B4B51  C8 0C                     beq 0x604b4b5d
604B4B53  FC C8 00 A9 00 00         cmp 0xa900,d0
604B4B59  C8 04                     beq 0x604b4b5d
604B4B5B  CA 0B                     bra 0x604b4b66
604B4B5D  FC DC 29 48 5D 60         mov 0x605d4829,a0    ; ← 立即数"地址"，不是内存读
604B4B63  DF F0 18                  ret [d2,d3,a2,a3],0x18
```

过滤表分支的 5 个固定块（同一函数的另一条路径，返回后同样只进 100×`movbu`）：

```
604B4BC1  FC DC F1 48 5D 60         mov 0x605d48f1,a0
604B4BCA  FC DC 55 49 5D 60         mov 0x605d4955,a0
604B4BDD  FC DC B9 49 5D 60         mov 0x605d49b9,a0
604B4BE8  FC DC 8D 48 5D 60         mov 0x605d488d,a0
604B4BF7  FC DC 8D 48 5D 60         mov 0x605d488d,a0
604B4C00  FC DC 29 48 5D 60         mov 0x605d4829,a0
604B4BC7/BD0/BE3/BEE/BFD/C06  CC xx 01   jmp 0x604b4cfa
604B4CFA  DF F0 18                  ret [d2,d3,a2,a3],0x18
```

`FC DC` = `mov imm32,An`（`[静态反汇编]`，另有 `604B4B90 FC DE 44 01 60 60 mov 0x60600144,a2` 随后被当基址用，可证）。

### 2.3 全镜像引用普查（谁指向这个池）

`[静态反汇编]` 扫描全镜像里所有等于"池内块起始地址"的 4 字节 LE 值：

- **代码立即数 7 处**（全部在上面两个片段里，且全部是 `mov imm32,a0` 装载地址）：
  `0x604B4B5F`(→`0x605D4829`)、`0x604B4C02`(→`0x605D4829`)、`0x604B4BC3`、`0x604B4BCC`、
  `0x604B4BDF`、`0x604B4BEA`、`0x604B4BF9`。
- **指针表 96 项**：`0x605FFDC8..0x605FFF44`（96 个 dword，8×12 选择器表）。
  96 项共指向 **61 个唯一块**：前 24 项（`0x605FFDC8..0x605FFE24`）全部是 `0x605D4829`（k=0），
  `0x605FFE28` 起是 k=5,6,…,64 的其它块（序列里有少量重复，如 `0x605D5571` 出现两次）。
  这些表项由 `0x604B4B18 FC D0 C8 FD 5F 60 add 0x605ffdc8,a0` +
  `0x604B4B1E F8 20 2C mov (44,a0),a0` 读取——**4 字节对齐读**，安全。
- **没有第三类引用者**：把池内任意地址（不只块首）作为 dword 扫一遍，命中 128 处 =
  上表 96 + 代码 7 + 25 处落在数据/指令流中间的**巧合字节**（值都是块中间的地址，
  如 `0x605D5C5C`、`0x605D6014`，不是任何块首，也不是表项）。

结论 `[静态反汇编]`：**没有任何代码把池地址当作 u16/u32 的读基址**；它只被
"装载地址 → 交给 100 次 `movbu` 拷贝"这一条链路消费。

---

## 3. 模拟器证据

engine：`.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe`（`tools/em10_run.py:21`），
协议 `PFMN002`，`--code`/`--rw` 区域从镜像播种（地址须在 `0x60021020..0x61480FE0`）。
所有探针只读，未改固件；JSON 落在 `.tmp/align/*.json`。

### 3.1 (a) 直接跑拷贝循环：0 fault，100 字节全对

```
python tools/em10_run.py --pc 0x604AA30E --stop 0x604AA31D \
  --code 0x604AA280:0x100 --rw 0x605D4000:0x2000 \
  --reg A0=0x605D4829 --reg A2=0x605D4000 --out .tmp/align/probe_loop.json
```

```json
{"status":"returned","attempted":604,"completed":604,"signal":5,"fault":null}
PC=604aa31d D0=00000000 D1=00000000 A0=605d488d A1=605d4081
```

`A0` 恰好前进 0x64、`A1 = 0x605D4000+0x1D+0x64` ⇒ 100 次 8 位读确实发生在奇地址上，且无 fault。

> 对照：同一命令若**不给 `--code`**，第一条指令取指就 `memory_fault`
> （`fault.address == pc == 0x604AA30E`, `size:1`）——说明 fault 是真在报的，
> 不是引擎哑火；要给 `--code` 映射取指区才有意义。

### 3.2 (b) 链式探针：ctx → getter → 奇基址 → 100×movbu

假 ctx 放在 `0x605D4C00`（`+0x3C0=0`、`+0x42F=2`、`+0x0C=0xA400`），目标缓冲 `0x605D5400`：

```
python tools/em10_run.py --pc 0x604AA296 --stop 0x604AA31D \
  --code 0x604AA280:0x100 --code 0x604B4B00:0x200 --rw 0x605D4000:0x2000 \
  --reg A3=0x605D4C00 --reg A2=0x605D5400 --reg SP=0x605D5280 \
  --poke 0x605D4FC0=00000000 --poke 0x605D502F=02 --poke 0x605D4C0C=00a4 \
  --out .tmp/align/probe_chain.json
```

```json
{"status":"returned","attempted":623,"completed":623,"signal":5,"fault":null}
PC=604aa31d D0=00000000 D1=00000000 A0=605d488d A1=605d5481
```

内存 capture 比对：`dst(0x605D5400+0x1D, 100 B) == src(0x605D4829, 100 B) == 镜像原文` → `True`。

单独验证 getter 的返回值（`--pc 0x604B4B24 --stop 0x604B4B63`）：
`{"status":"returned","attempted":14,...,"fault":null}`，`PC=604b4b63 D0=0000a400 A0=605d4829`
⇒ 函数确实返回**奇数** `0x605D4829`。

### 3.3 宽度/对齐控制实验：**模拟器不 fault**

手工字节：`FC DC 29 48 5D 60`（`mov 0x605d4829,a0`）+ `F8 60 00`（`movhu (0,a0),d0`）
或 `70`（`mov (a0),d0`），代码区 `0x604B4E00`，数据区 `0x605D4800:0x200`，
先把 `0x605D4828` 起写成 `11 22 33 44 55 66`：

```
python tools/em10_run.py --pc 0x604B4E00 --stop 0x604B4E09 \
  --code 0x604B4E00:0x40 --rw 0x605D4800:0x200 \
  --poke 0x604B4E00=<上面字节> --poke 0x605D4828=112233445566
```

| 访问 | 地址 | status | D0 | 判定 |
|---|---|---|---|---|
| `movhu (0,a0),d0` | `0x605D4829`（奇） | returned | `0x00003322` | **不 fault**，按字节拼对 |
| `movhu (0,a0),d0` | `0x605D482A`（偶） | returned | `0x00004433` | 不 fault |
| `mov (a0),d0` | `0x605D4829`（奇） | returned | `0x55443322` | **不 fault**，按字节拼对 |
| `mov (a0),d0` | `0x605D4828`（偶） | returned | `0x44332211` | 不 fault |

**所以题面要求的"故意非对齐访问证明模拟器会 fault"这一条，前提不成立**：
这套 engine 默认 `NONSTRICT_ALIGNMENT`。

源码依据 `[静态]`（`/g/em10fw/.tmp/olya/toolchains/mn103-gnu-src/sim/`）：

- `sim/mn10300/mn10300-sim.h:139-144`：`load_half` → `sim_core_read_unaligned_2`，
  `load_word` → `sim_core_read_unaligned_4`（`movhu`/`mov` 都走这里）。
- `sim/common/sim-n-core.h:206-213`：地址不齐时按 `CURRENT_ALIGNMENT` 分派；
  `NONSTRICT_ALIGNMENT` 分支做逐字节 buffer 读（**不报信号**），`STRICT_ALIGNMENT` 才
  `sim_core_unaligned_signal`。
- `sim/common/sim-config.h:218`：`CURRENT_ALIGNMENT = WITH_ALIGNMENT ? ... : current_alignment`；
  `WITH_ALIGNMENT` 未定义 → 0。
- `sim/common/sim-config.c:252-257`：`current_alignment` 为 0 时默认 **`NONSTRICT_ALIGNMENT`**；
  `sim/mn10300/` 下没有任何 `WITH_ALIGNMENT`/`CURRENT_ALIGNMENT` 覆盖。

### 3.4 复现 `docs/archive/one-offs/PENF-CHECKLIST.md:63` 的旧实验 → 结论相反

旧文档写：`0x60DA5000` 放 `movhu (1,a0),d0`（`f8 60 01`）、`A0=0x60DA5101`（奇）→
`memory_fault, size:2`。用当前 engine 重做（补上 `--reg A0`）：

```
python tools/em10_run.py --pc 0x60DA5000 --stop 0x60DA5003 \
  --code 0x60DA5000:0x20 --rw 0x60DA5100:0x200 --reg A0=0x60DA5101 \
  --poke 0x60DA5000=f86001 --out .tmp/align/repro_checklist.json
```

```json
{"status":"returned","attempted":1,"completed":1,"signal":5,"fault":null}
PC=60da5003 D0=0000ffff D1=00000000 A0=60da5101
```

⇒ 同一条指令、同一个奇数地址，现在**不 fault**，读回 `0xFFFF`。
（若忘了给 `--reg A0`，`A0=0`，会得到 `fault.address:1` 的**未映射** fault——这是
"没传寄存器"的假阳性，不是对齐 fault。旧结论很可能是这一类假阳性或旧引擎版本。）
建议：`docs/archive/one-offs/PENF-CHECKLIST.md` §3 的"模拟器是严格的"应改注为
"此 engine 为 NONSTRICT，需静态审计访问宽度"。

---

## 4. 三档判定汇总

| 档位 | 判定 | 依据 |
|---|---|---|
| **不 fault** | 固件现有链路（唯一消费者 100×`movbu`）读奇数基址 | `[静态反汇编]` §2.1–2.3；`[模拟器]` §3.1–3.2（0 fault、内容逐字节相等） |
| **会 fault（真机）** | 若把该地址当 u16/u32 读 | `[推理]`：MN10300/AM33 要求自然对齐；`docs/archive/one-offs/PEN-F-REFERENCE.md:384` 记载"错对齐结构在模拟器里跑通、真机重启"的真实事故。本机无真机，未能直测 |
| **不 fault（本机模拟器）** | 同上，但在 `penf-mn103.exe` 里 | `[模拟器]` §3.3–3.4 实测，且源码默认 NONSTRICT |

---

## 5. 风险与补救

### 5.1 现在要不要改？
**不用。** 池基址奇数不构成任何风险：唯一的读路径是 8 位读写。
对 **S77 出包**的影响：**零**（不涉及数据布局改动；出包流程无需新增对齐校验）。

### 5.2 真正的风险：以后有人在池上加 u16/u32 访问
- 模拟器**不会**拦住（§3.3），只有真机会崩（§4）。
- 所以任何动色度块的补丁/hook 都必须**静态**确认：对 `0x605D4829 + 0x64k` 系地址
  （及其 `+0x1D` 式奇数偏移）只用 `movbu`，或用两条 `movbu` 手工拼 u16。

### 5.3 若要改（方案比较）
- **方案 C（推荐）**：保持数据布局，改读取端——用两次 `movbu` 拼 16 位。
  这是固件自己的做法（§2.1），零布局风险。S77 出包只需把补丁的读指令换成字节对。
- **方案 B（挪 1 字节到 `0x605D4828`，即 4 对齐）**：**不安全**，除非同时处理
  `0x605D4818` 表的末字节 `0x07`（就在 `0x605D4828`）。该表目前只有一处代码引用
  `0x604B4C2B FC DD 18 48 5D 60 mov 0x605d4818,a1`，随后的扫描循环索引上界是 8
  （`0x604B4C3E AA 09 cmp 0x9,d2` / `llt`），**观测到的读范围是 `0x4818..0x4820`**，
  不碰 `0x4828`；但这是一条循环路径的局部证据，没有做完整的"该表全部读点"普查，
  所以挪动仍应视为需要额外验证。
  若真要挪，需要同步改：7 处代码立即数（§2.3）+ 96 个表 dword
  （`0x605FFDC8..0x605FFF44` 每个减 1），并且 `0x605D4828` 归池后该表末字节灭失。
- **方案 A（挪到 `0x605D482A`）**：不可取——块内容整体错 1 字节，等于重排数据，
  还要重算全部 65 块内容，收益为零。

### 5.4 对 S77 出包的结论
现有出包链路**不受影响**，不需要为对齐做任何改动；
唯一要加的是"补丁里对色度池只用字节访问"这条静态检查项（并写进 checklist，
因为模拟器已经不能替我们兜这一层）。

---

## 6. 复现命令（原文）

```bash
# 静态：取指针函数 0x604B4B24（0x604B4B24-0x60021020 = 0x493B04）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x493B04 --len 0x60

# 静态：100 字节拷贝 + 调用点（0x604AA296-0x60021020 = 0x489276）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x489276 --len 0x80

# 模拟器：链路探针（§3.2）
python tools/em10_run.py --pc 0x604AA296 --stop 0x604AA31D \
  --code 0x604AA280:0x100 --code 0x604B4B00:0x200 --rw 0x605D4000:0x2000 \
  --reg A3=0x605D4C00 --reg A2=0x605D5400 --reg SP=0x605D5280 \
  --poke 0x605D4FC0=00000000 --poke 0x605D502F=02 --poke 0x605D4C0C=00a4
```

产物：`.tmp/align/probe_loop.json`、`probe_getter.json`、`probe_chain.json`、
`width_u16_odd.json`、`width_u16_even.json`、`width_u32_odd.json`、`width_u32_even.json`、
`repro_checklist.json`。

---

## 7. 对既有文档的影响

- `docs/archive/handoffs/HANDOFF-S4.md:89`、`docs/archive/one-offs/PENF-CHECKLIST.md:77-79,113`：本条风险**可关闭**
  （结论：实际链路 8 位访问，不 fault）。建议在这些位置改成"已审计，见 chroma-align.md"。
- `docs/archive/one-offs/PENF-CHECKLIST.md:63`「模拟器是严格的」：**需改**（§3.4 实测为 NONSTRICT）。
- `docs/archive/one-offs/PENF-CHECKLIST.md:71-73` 的推论 1 "不能再用'错对齐在模拟器里也能过'当解释"：
  反过来才对——**现在必须**假设模拟器放过错对齐，所以静态审计不可省。
