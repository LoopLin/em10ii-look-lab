# HSL-M0 tap / APP1 桩 boot 安全审计

> 对象：`build/HSL_M0.BIN`（69,599,232 B，sha256 `ebd5bded3b554f8ab84fcabf488f231037fb1fafe17c639ceb895930ae51b4fc`）
> 症状：真机刷入后**开机循环**（无法进入可用状态）。
> 方法：静态反汇编 `analysis/00_0100_40300020.decoded.bin`（BASE `0x60021020`）+ 只读 libsim（`tools/em10_run.py`，PFMN002）。
> 纪律：不构建固件、不写卡、不刷机；本文所有"修好后能跑"的结论都只在模拟器里验证过，**不等于真机通过**。

## 0. 结论

1. **tap 桩的 `jmp` 编码是绝对值，而 MN10300 的 `jmp disp32` 是 PC 相对（基址 = 指令地址）**。M0 桩尾 `dc 2a 81 4b 60` 把 `0x604B812A` 当位移，实际目标 = `0x605F2532 + 0x604B812A = 0xC0AAA65C`（影像外）⇒ `memory_fault`。libsim 复现：`status=memory_fault, fault.pc=0xC0AAA65C, attempted 12/completed 11`。**这是开机循环的直接候选根因**：tap 钩所在的函数只被 LV/发布路径调用，而相机开机后立刻进入 LV。
2. **tap 的恢复点也不对**：钩窗口 6 B（`0x604B811D..0x604B8122`）切断了 `0x604B811E FC CA 66 00 01 01`（`cmp 0x1010066,d2`，6 B，末字节在 `0x604B8123`）；桩重放 `mov d1,d2`+`cmp` 后必须回 **`0x604B8124`**（`c6 05 bcc`）。构建器写的是 `0x604B812A`，会跳过 `bcc 0x604B8129` 与 `jmp 0x604B8320`，改变 key 范围分支语义。
3. **APP1 桩有同型的两处错**：尾部 `dc 5d 8f 4f 60` 也是绝对值（目标 `0xC0AEB592`）；恢复点 `0x604F8F5D` 应为 **`0x604F8F56`**（跳过 7 B：`mov d0,(32,SP)` / `mov d0,a0` / `mov (a0),d0` / `clr d1` / `mov d0,(12,SP)`）。把位移改成相对且恢复 `0x604F8F56` 后，libsim 可正常 `returned`（20/20 条）。
4. `mov a0,(28,SP)` 与 `add -0x10,SP` **本身不是 boot 期错误**：前者重放的就是被覆盖的 stock 指令、写的是调用方同一栈槽；后者只借 16 B，libsim 正常。boot 期风险只在于**栈余量**（见 §6）。
5. `0x61894CF4` **不是"boot 期未映射"**：它不在镜像跨度内（镜像到 `0x61480FE0`），属于运行时 EXIF 工作对象 `X = 0x618943FC` 的 UserComment 文本区（`UC=0x61894C88`，`UC+0x6C`，文本偏移 `0x64`，在 117 B 文本区 `0x61894C90..0x61894D04` 内，16 B 不越界）。boot 早期该对象可能尚未初始化，但 APP1 钩只挂在照片路径（5 个调用点均非 boot 链），boot 期不执行。
6. **岛重叠**：M0 三岛与 **H1PROBE3 同址**（stub `0x605F2500`、app1 `0x605F2600`；H1PROBE3 的 data 在 `0x605F25E0`，M0 在 `0x605F25C0`），并与 **T0bL CRC 前置段（`0x605F2500..0x605F2555`）、T0bA2 code1（`0x605F2470..0x605F25EF`）、P40b（`0x605F2600..0x605F2673`）、P4T0/M1c 与 HSL_P1B/P1C/ARTP01/P02/FOUR（sentinel `0x605F2600`、code `0x605F2610..`）** 互斥。M0 不覆盖 H1PROBE3 的 data `0x605F25E0`，但其 app1 前 58 B 覆盖 H1PROBE3 的 app1。
7. **最小 tap-only 方案（去 APP1）**：保留钩 `0x604B811D`、桩 `0x605F2500`（≤`0xBF`）、数据 `0x605F25C0`，修正 jmp 为相对 + 恢复 `0x604B8124`，并加 `d1==0` 守卫；UserComment marker 可由 tap 直接写 `X+0x8F8`（`0x61894CF4`），由 **stock** APP1 带进照片（**静态推断**，见 §5.4 的 falsifier）。这样不再需要 `0x605F2600` 岛，避开 P40b / P4T0 / P1x 的重叠。
8. **构建器自身缺陷**：`STUB_MAX=0xE0` 而 DATA 在 `0x605F25C0`（距 stub 起点 `0xC0`=192 B）⇒ 桩长 ≥192 B 会静默踩 DATA。应改成 `≤0xC0`。

## 1. 审计对象与方法

| 项 | 值 | 证据 |
| :-- | :-- | :-- |
| 包 | `build/HSL_M0.BIN` 69,599,232 B，sha256 `ebd5bded…e51b4fc` | 文件 + `sha256sum` |
| tap 钩 | `0x604B811D` 6 B `86 fc ca 66 00 01` → `dc 3e c3 13 00`（相对 `+0x13C3E3` → `0x605F2500`） | 构建器 `hook_bytes()`；`mn10300_dis` |
| tap 桩 | `0x605F2500` 55 B | `.tmp/hsl_h1probe/h1probe_stub.bin` |
| APP1 钩 | `0x604F8F4E` 8 B `43 1c f1 d0 fa c0 bc 00` → `dc 8b c3 13 00`（→ `0x605F2600`） | 同上 |
| APP1 桩 | `0x605F2600` 58 B | `.tmp/hsl_h1probe/h1probe_app1.bin` |
| 数据岛 | `0x605F25C0` 32 B（KEY/备份） | allow.json |
| 钩点原字节 | tap `86 fc ca 66 00 01`；APP1 `43 1c f1 d0 fa c0 bc 00` | stock 镜像逐字节一致 |
| 岛在 stock 中 | 三段全 0（224/32/128 B，非零字节 0） | `analysis/…decoded.bin` |
| MN10300 `jmp` 语义 | `target = 指令地址 + disp32` | libsim 实测（§2.3） |

反汇编工具：`tools/mn10300_dis.py`（`Decoder.disasm(data, addr-BASE, nbytes, BASE)`）。
libsim：`tools/em10_run.py`（`--pc/--stop/--code/--rw/--rw-any/--reg/--poke/--dump`），引擎 `.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe`。

## 2. tap 桩（`0x605F2500`，55 B）

### 2.1 现场与桩体

进入钩点时的寄存器（stock 上下文，`0x604B8098` 函数内）：

- `a2` = ctx（函数入口 `92 mov a0,a2` 固定；`0x604B8107..0x604B811B` 用 `a2` 做 key 组装基址）；
- `d1` = 组好的 32 位 key；`d2` 是刚被 OR 出来的中间量（随后 `cmp` 用）；
- `d0`/`a0`/`a1` 已被 stock 当作临时量改写；`a3` 未使用但返回值仍可能依赖（本函数内 a3 不参与，stub 也不碰）。

桩体（逐字节）：

```
605F2500  fc 85 c8 25 5f 60   mov d1,(0x605F25C8)
605F2506  fc 89 cc 25 5f 60   mov d2,(0x605F25CC)
605F250C  fc 88 d0 25 5f 60   mov a2,(0x605F25D0)
605F2512  fc de c0 25 5f 60   mov 0x605F25C0,a2
605F2518  66                  mov d1,(a2)          ; KEY
605F2519  fc a5 c8 25 5f 60   mov (0x605F25C8),d1
605F251F  fc a6 cc 25 5f 60   mov (0x605F25CC),d2
605F2525  fc a2 d0 25 5f 60   mov (0x605F25D0),a2
605F252B  86                  mov d1,d2
605F252C  fc ca 66 00 01 01   cmp 0x1010066,d2
605F2532  dc 2a 81 4b 60      jmp 0x604B812A      ; ← 绝对值，错
```

### 2.2 两条硬错误

**E1：`jmp` 位移口径错。** `dc` 后 4 B 是**位移**，不是目标地址。当前值 `0x604B812A` ⇒ 实际目标 `0x605F2532 + 0x604B812A = 0xC0AAA65C`（影像与 DRAM 之外）⇒ 取指 fault → 复位循环。

**E2：恢复点错。** 钩窗 6 B 只覆盖到 `0x604B8122`；stock 的 `cmp` 是 `0x604B811E..0x604B8123` 共 6 B，其末字节 `0x01` 留在 `0x604B8123`。桩已完整重放 `mov d1,d2`+`cmp`，所以下一条应执行 **`0x604B8124` 的 `c6 05 bcc 0x604B8129`**。写成 `0x604B812A` 会跳过：

```
604B8124  c6 05   bcc 0x604B8129     ; key < 0x1010066 快路
604B8126  cc fa 01 jmp 0x604B8320    ; key > 0x1010067
```

### 2.3 libsim 复现与修复验证

装置（只读，不写包）：

```
python tools/em10_run.py --image .tmp/hsl_h1probe/decoded.bin \
  --pc 0x605F2500 --stop 0x604B8124 --code 0x605F2500:0x40 --rw 0x605F25C0:0x40 \
  --reg D1=0x01010001 --reg D2=0x0 --reg A2=0x0 \
  --poke 0x605F2500=<55 B> --dump 0x605F25C0:0x10
```

| 桩 | 结果 |
| :-- | :-- |
| 现状（abs `0x604B812A`） | `status=memory_fault`，`fault.pc=0xC0AAA65C`，`attempted 12/completed 11`；`0x605F25C0 = 01 00 01 01`（KEY 已写入，说明只在最后一条跳转上死） |
| 只把位移改成相对 `0x604B8124`（`dc f2 5b ec ff`） | `status=returned`，`PC=0x604B8124`，11/11 |
| 位移相对但恢复 `0x604B812A`（`dc f8 5b ec ff`） | `returned`，`PC=0x604B812A`（**能跳回去，但语义错了**——两者都"不崩"，只有前者正确） |

`0xC0AAA65C` 与算式完全吻合：`0x605F2532 + 0x604B812A`。

### 2.4 boot 可达性

tap 钩所在函数 = `0x604B8098`（size 648，钩在 +0x85）。直接调用者只有两个：

| 调用点 | 所在路径 | 是否 boot 链 |
| :-- | :-- | :-- |
| `0x604AA237` | LV/发布族 `0x604AA228`（`0x6048379B` 每帧调用） | 否（进入 LV 后每帧） |
| `0x604B85C9` | tone 链 `0x604B843D` 族（模式/曲线装配） | 否 |

⇒ 静态上没有人从 boot init 调它；但相机开机即进 LV，**第一帧就会踩到 E1**，表现为"开机循环"。

### 2.5 绝对写是否 boot 安全

| 检查 | 结论 | 证据 |
| :-- | :-- | :-- |
| 岛在 seg3 | 是 | `0x605F2470..0x605F2B10` 为 seg3 零区；seg3 由 `0x6018CB63` 装载（`docs/map/exec-map.md`） |
| 装载早于调用者 | 是 | seg3 装载在 boot init 早期；tap 的两个调用者都在 LV/tone 路径 |
| 破坏寄存器 | 否 | 保存/恢复 d1/d2/a2；不碰 d0/d3/a0/a1/a3 |
| 破坏 flags | 否 | 尾部重放 `cmp`，恢复被 `bcc` 依赖的标志 |
| 其它写者 | 静态未见 | 岛为 seg3 零区、`docs/map/exec-map.md` 记"imm32 引用 0、间接写者 0" |

## 3. APP1 桩（`0x605F2600`，58 B）

### 3.1 现场与桩体

`0x604F8F4E` 是 APP1（EXIF）装配器入口，`a0` = R（EXIF 记录对象）。桩：

```
605F2600  43 1c               mov a0,(28,SP)      ; 重放被覆盖的第 1 条
605F2602  f8 fe f0            add -0x10,SP
605F2605  43 00               mov a0,(0,SP)
605F2607  47 04               mov a1,(4,SP)
605F2609  42 08               mov d0,(8,SP)
605F260B  46 0c               mov d1,(12,SP)
605F260D  fc dc f4 4c 89 61   mov 0x61894CF4,a0    ; X+0x8F8 = UC+0x6C
605F2613  fc cc 50 30 32 4d   mov 0x4D323050,d0    ; 'P02M'
605F2619  60                  mov d0,(a0)
605F261A  fc dd c0 25 5f 60   mov 0x605F25C0,a1
605F2620  71                  mov (a1),d0
605F2621  f8 10 04            mov d0,(4,a0)        ; key
605F2624  5c 00               mov (SP),a0
605F2626  5d 04               mov (4,SP),a1
605F2628  58 08               mov (8,SP),d0
605F262A  59 0c               mov (12,SP),d1
605F262C  f8 fe 10            add 16,SP
605F262F  f1 d0               mov a0,d0
605F2631  fa c0 bc 00         add 0xbc,d0         ; 重放第 3 条
605F2635  dc 5d 8f 4f 60      jmp 0x604F8F5D      ; ← 绝对值 + 错恢复点
```

### 3.2 两处错与修复

- **E3（同 E1）**：`0x604F8F5D` 被当位移 ⇒ 目标 `0x605F2635 + 0x604F8F5D = 0xC0AEB592`。
- **E4（同 E2）**：桩已重放 `mov a0,(28,SP)` / `mov a0,d0` / `add 0xbc,d0`，stock 下一条是 `0x604F8F56 42 20 mov d0,(32,SP)`，所以恢复点必须是 **`0x604F8F56`**；`0x604F8F5D` 跳过 7 B（含 `mov d0,(32,SP)` 与 `mov (a0),d0`），会让后续 `0x604F8F60` 读到错的 dest。

修复字节（相对位移）：

| 位置 | 现值 | 应改 |
| :-- | :-- | :-- |
| `0x605F2532` | `dc 2a 81 4b 60` | `dc f2 5b ec ff`（→ `0x604B8124`） |
| `0x605F2635` | `dc 5d 8f 4f 60` | `dc 21 69 f0 ff`（→ `0x604F8F56`） |

libsim 验证（`--pc 0x605F2600 --stop 0x604F8F56 --code 0x605F2600:0x50 --rw 0x605F25C0:0x10 --rw-any 0x61E2FE00:0x400 --rw-any 0x61894CF0:0x20 --reg SP=0x61E30000 --reg A0=0x61E20000`）：修好后 `status=returned, 20/20`，`D0=0x61E200BC`（重放结果），恢复点正确。

### 3.3 `0x61894CF4` 的地址归属

| 项 | 值 | 来源 |
| :-- | :-- | :-- |
| EXIF 工作对象 | `X = 0x618943FC` | `docs/map/exif-write.md:34/172`（`0x6050E74B FC DC FC 43 89 61` 硬编码） |
| UserComment | `0x61894C88` 起 125 B：8 B charset + 117 B 文本（`0x61894C90..0x61894D04`） | `docs/EXIF-PROBE.md:14`、`CHAIN-ATLAS…:87` |
| 写入点 | `0x61894CF4 = UC+0x6C = 文本偏移 0x64` | 算术；16 B 覆盖 `0x64..0x73`，不越 117 B |
| 镜像跨度 | `0x60021020..0x61480FE0` ⇒ `0x6189xxxx` **不在镜像内** | `docs/map/segments.json` |
| boot 期 | X 为静态 RAM/BSS；stock 初始化时 `0x6050F907..0x6050F915` 把 `X+0x894` 起 117 B 写成空格 | t41 / `P4T0-WRITERS.md` |

⇒ 不是"未映射 fault"，而是"运行时对象"。boot 期若 APP1 不跑则完全不写；即使跑到，写的是已存在的 RAM（可能尚未初始化，随后被 stock 覆盖），不会 fault。**真正的写坏风险是被后续 stock 覆盖**（marker 消失），不是崩溃。

### 3.4 boot 期是否执行 APP1 钩

`0x604F8F4E` 的 5 个调用点：`0x604ED7C0`、`0x604ED847`、`0x604F0D96`、`0x604F8DF8`、`0x604FD5C4`，全在照片/JPEG 装配路径；没有 boot init 调用者。所以 APP1 桩不是开机循环的原因（但它是"照片里看不到 marker"的另一条独立错误链：E3/E4）。

## 4. 三岛与其它包的岛重叠

地址一律为绝对值；长度取自各包 `*.allow.json` 与构建报告。

| 包/区 | 范围（hex） | 与 M0 的关系 |
| :-- | :-- | :-- |
| **M0 stub** | `605F2500..605F2536`（55） | — |
| **M0 DATA** | `605F25C0..605F25DF`（32） | — |
| **M0 app1** | `605F2600..605F2639`（58） | — |
| H1PROBE3 stub | `605F2500..605F2551`（82） | **同址覆盖**（M0 前 55 B） |
| H1PROBE3 DATA | `605F25E0..605F25EF`（16） | 不覆盖（M0 止于 `25DF`） |
| H1PROBE3 app1 | `605F2600..605F264D`（78） | **同址覆盖**（M0 前 58 B，尾部 0x263A..0x264D 残留） |
| T0bL CRC 前置段 | `605F2500..605F2555`（86） | **同址覆盖** |
| T0bL stage2 | `605F2470..605F24D4`（101） | 不覆盖（M0 从 2500 起） |
| T0bL 主桩/data | `605F2610..605F29FB` / `605F2A00..605F2B0F` | **M0 app1 覆盖其主桩前 0x2A B（到 263A）** |
| T0bA2 code1 | `605F2470..605F25EF`（384） | **覆盖 M0 stub + DATA** |
| P40b | `605F2600..605F2673`（115） | **覆盖 M0 app1** |
| P4T0 / M1c | sentinel `605F2600`、code `605F2610..`、data `605F2A00..` | **M0 app1 覆盖 sentinel 与 code 前 0x2A B** |
| HSL_P1B / P1C / ARTP01 / P02 / FOUR | 同上（sentinel+code+data） | 同上 |
| HSL_LOOK/LIFE | `605F2250..605F244F`（512） | 不重叠 |

**判定**：

- M0 与 **H1PROBE3 三岛同址**：两者互斥（不能"在 H1PROBE3 上叠 M0"）。M0 是从 stock 构建的，H1PROBE3 的钩（`0x604B9786`）在 M0 里是 stock 字节，所以单独刷 M0 不会被 H1PROBE3 的钩拉进 M0 的桩。
- M0 与 **T0bL / T0bA2 / P40b / P4T0 / M1c / HSL_P1B·P1C·ARTP01·P02·FOUR 全部互斥**（同一块 seg3 零区）。
- M0 **不覆盖** H1PROBE3 的 data `0x605F25E0`，但这段在 M0 里没人读；H1PROBE3 app1 尾部 `0x263A..0x264D` 也是死字节（M0 的钩指向 `0x2600`）。
- 额外缺陷（构建器）：`STUB_MAX=0xE0`（224）而 DATA 起点距 stub 起点只有 `0xC0`（192）⇒ 桩长 ≥192 B 会覆盖 DATA，且构建器只检查"起点为零"，不会发现越界。

## 5. 最小 tap-only 方案（去 APP1）

### 5.1 布局

| 段 | 地址 | 长度 | 说明 |
| :-- | :-- | :-- | :-- |
| 钩 | `0x604B811D` | 6 B | 与 M0 相同；`hook_bytes()` 已是相对位移，正确 |
| 桩 | `0x605F2500` | ≤`0xBF`（189） | 与 DATA 起点 `0x605F25C0` 保持 1 B 间隔；建议构建器断言 `len(stub) <= 0xBF` |
| 数据 | `0x605F25C0` | 16 B | KEY(4) / CNT(2) / LAST(2) / magic(4) / pad(4) |
| ~~app1 岛~~ | — | 0 | **删除**；不再占用 `0x605F2600`，从而与 P40b / P4T0 / P1x 不冲突 |

### 5.2 桩体要求

- 保存/恢复：`d0,d1,d2,d3,a0,a1,a2`（`a3` 不碰；`d3` 在 stock 后续是输出指针，必须保存）。
- 栈：`add -0x20,SP`（8 个寄存器 ×4 B = 32 B），入口/出口配对；保存从 `(4,SP)` 起（`call` 的返回地址占 `(0,SP)`，见 `WORK-LAW` 的 `SAVE_BASE=4`）。
- 守卫：`cmp 0x0,d1` / `beq skip`——key 为 0 时只计数不写（过滤 boot 早期空 key）。
- 尾部：重放 `mov d1,d2` + `cmp 0x1010066,d2`（6 B），然后 **`jmp 0x604B8124`，位移必须 `0x604B8124 - <jmp 地址>`**（构建时必须 `fix_jmp`，见 §2.2）。

### 5.3 两种 marker

**A. 只写 RAM（最保守，静态可证）**

tap 把 KEY/CNT 写进 `0x605F25C0..`，不碰 EXIF。可在 libsim 里读回；**真机没有任何读回通道**（除非再刷一个读 RAM 的包），所以它只适合模拟验证。

**B. tap 直接写 UserComment（推荐，去掉 APP1 钩）**

在 tap 桩里加 8 B：`'P02M'` + KEY 写到 `0x61894CF4`（`X+0x8F8`）。下一张照片的 APP1 由 **stock** `0x604F8F4E` 装配，UserComment 的文本来自 `X`（`docs/map/exif-write.md`：TIFF/IFD 字段值全部来自 `X`），因此 marker 会出现在 JPEG 里。

- 证据等级：**静态推断**（X 是 EXIF 工作对象 = 已证；"APP1 每次都读 X 的 UC 文本" = 由该文档的写点与字段来源推出，未在本轮逐条反汇编验证）。
- falsifier：真机拍摄后 `exiftool -UserComment` 里没有 `P02M`，而 libsim 的 `0x61894CF4` 有——则 B 案不成立，退回 A 案 + 另找读取通道。
- 风险：tap 在 LV 每帧跑，会每帧写 8 B 到 X；X 是 EXIF 模板，写 UC 文本区不改变任何长度（APP1 段长是常量 `0xA3FE`），但会覆盖 stock 在该区的空格——这正是目的。

### 5.4 安全钩点候选

| 候选 | 评价 |
| :-- | :-- |
| `0x604B811D`（tap，保留） | 调用者只有 `0x604AA237`（LV/发布）与 `0x604B85C9`（tone 链），**无 boot init 调用者**；修正 jmp 后是安全的 |
| `0x604B8124` 之后 | 不推荐：5 B 窗口会切断 `bcc`，且此处已无 key 上下文 |
| `0x60479A2B`（SU 逐帧） | 禁用（历史每帧 ≤2 次，是 M1 停机根因） |
| `0x60479A77`（P40b 汇聚） | 禁用（逐帧，已真机验证是重启诱因） |
| `0x604F8F4E`（APP1） | 本方案删除；如保留必须同时修 E3/E4，且仍会与 P40b/P4T0 争 `0x605F2600` |

结论：**没有比 `0x604B811D` 更早且更安全的"按键扫描"点**；该函数本身就是 key 组装点（`a2+8..a2+0xB` 四字节拼 key），且在 LV 帧内每帧只跑一次。

### 5.5 失败模式与恢复

| 失败 | 现象 | 处置 |
| :-- | :-- | :-- |
| jmp 未修（绝对值） | 第一帧 fault → 开机循环 | 必须 `fix_jmp`；构建后用 `mn10300_dis` 复核 `dc` 后 4 B == `target - site` |
| 恢复点 `0x604B812A` | 不崩但 key 范围分支被跳过，行为漂移 | 用 `0x604B8124` |
| 桩 ≥192 B | 静默踩 DATA | 构建器断言 `len(stub) <= 0xBF` |
| marker 不出现 | JPEG 无 `P02M` | 退回 A 案；或证明 APP1 读的不是 X 的 UC 文本 |
| 真机仍循环 | 说明还有其它 boot 期写/跳 | 用 P0S0B（sha `9d47f519…f6b65e7`）恢复；再按 §6 逐项定位 |

恢复路径：M0/tap 包 → **P0S0B**（sha `9d47f519…f6b65e7`）→ S0 原厂（`stock/OLY_E_120_1400_0000_0000.BIN`）。

## 6. 只能真机验证的项

1. **栈余量**：`add -0x10,SP`（APP1）与 `add -0x20,SP`（tap）是否会踩到栈底线；静态只能看到"借 16/32 B"。
2. **boot 期 X 是否已初始化**：`0x61894CF4` 在 boot 早期写是否会落在 stock 尚未初始化的缓冲区（不会 fault，但可能被后续覆盖；对 A/B 案都不致命）。
3. **marker 是否真的进照片**（§5.3 B 案）。
4. **`0x605F25C0` 在运行期是否被其它代码写**：静态零区结论来自 `exec-map`/`zero-run-candidates`；真机需读回确认。
5. **LV 第一帧的时序**：tap 钩是否可能在 seg3 装载完成之前被调用（静态判断"否"，但需真机断点确认）。

## 7. 复现命令

```bash
# 1) 钩/岛原字节
python - <<'PY'
BASE=0x60021020
d=open('analysis/00_0100_40300020.decoded.bin','rb').read()
for a,n in ((0x604B811D,6),(0x604F8F4E,8),(0x605F2500,0xE0),(0x605F25C0,0x20),(0x605F2600,0x80)):
    print(hex(a), d[a-BASE:a-BASE+n].hex())
PY

# 2) tap 桩复现（现状 → memory_fault）
python tools/em10_run.py --image .tmp/hsl_h1probe/decoded.bin \
  --pc 0x605F2500 --stop 0x604B8124 --code 0x605F2500:0x40 --rw 0x605F25C0:0x40 \
  --reg D1=0x01010001 --reg D2=0x0 --reg A2=0x0 \
  --poke 0x605F2500=$(xxd -p .tmp/hsl_h1probe/h1probe_stub.bin | tr -d '\n') \
  --dump 0x605F25C0:0x10

# 3) 修复后应 returned（把最后 5 B 换成 dc f2 5b ec ff）
#    (0x604B8124 - 0x605F2532) & 0xFFFFFFFF = 0xFFEC5BF2 -> f2 5b ec ff

# 4) 复位/恢复
python tools/flash.py --image build/S0B.BIN      # 具体文件名见 PACKAGES.md
```

## 8. 边界

- 本文只做静态 + 只读模拟；**没有构建任何固件包、没有写卡、没有刷机**。
- "修好后能跑"只在 libsim 里验证（`memory_fault` → `returned`），**不代表真机通过**。
- 岛重叠表按各包 `allow.json`/构建报告整理；若某包后续改岛，需重新核对。
- 未证明：LV 第一帧与 seg3 装载的精确时序、tap 每帧写 X 是否被其它路径读到、marker 在 JPEG 的实际出现。
