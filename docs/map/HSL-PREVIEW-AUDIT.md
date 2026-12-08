# HSL / 预览历史结论交叉审计（t67）

日期：2026-11-23
范围：`docs/map/HSL-HISTORY-AUDIT.md`、`docs/map/PREVIEW-HISTORY-AUDIT.md`、`docs/map/HSL-STANDARD-PATCH.md`，并对当前 `analysis/00_0100_40300020.decoded.bin` 做独立反汇编/表读取抽查。
边界：只读；未构建、未刷机、未写卡。本文的“真机”只指三份文档记录的历史真机实验，本次没有新增真机证据。

## 0. 结论摘要

| 问题 | 本次裁决 | 证据等级 |
|---|---|---|
| 标准档是否真的不调用 HSL builder | **成立，但必须区分“selector/builder”与“HSL 主体”**：标准链不经过 selector `0x604B97F8` / builder `0x604BA83F`；但标准链每次都调用主体 `0x604B974D`，并在 `ctx+0x3C0==0` 时走关闭支 | 静态已证（调用点）+ 静态推断（模式值） |
| `0x605F5A64` 是否 stock 全 0 | **不成立**：3028 B 中 102/108 条 28 B 记录非 0，只有 mask `+0xBD0` 为 0，前 32 B（记录 0/1）为 0 | 静态已证 |
| `0x605F0798` 的 3028 B 是否可用 | **表本身可用**（106/108 条非 0，mask=`0x07DF`），但只在 flat 分支且 `filter==0x0101006C`、`ctx+0x0C==0x201` 时被选中；标准档是否满足这两个条件未证 | 静态已证（表/分支）+ 待证（可达性） |
| 预览 `0x9C vs 0x64` 冲突 | **不是同一块的长度矛盾**：getter 非零 → 从 record+0x1D 复制 **100 B**（`mov 0x9c,d1` 是 -100 的循环初值，`inc d1` 到 0 共 100 次）；getter 为零 → 分 6 段填 98 B（`0x62`，不是精确 100），两分支地址相同、语义不同 | 静态已证 + libsim |
| `0x604B9F11..F50` 弯曲门是否仍在预览路径 | **在标准/预览链上**：它在函数 `0x604B9EBF` 内，`0x604BA774` 于 `0x604BA81B` 无条件调用该函数；是否真正执行弯曲分支取决于 `*(ctx+0x3C0)` 与 `*(obj+56)` 位域，运行值未证 | 静态已证（调用）+ 静态推断（条件执行） |

一句话：**t63 的“标准档不进 selector”与“主体每次执行”可以同时成立；t64 的“0x9C/0x64”是两分支而非矛盾；弯曲门没有从预览链上消失，只是条件执行。真正该判死的是“真表全 0”“nop 两门能开 HSL”“写 ctx+0x24A 能开”这三类历史归因。**

## 1. 证据等级

- **真机**：三份文档记录的历史相机实验（S75/S76/S82/S84、t64 的照片/EXIF 观察）。本次未复跑。
- **模拟**：om-emu/libsim 结论。本文只引用，不把它升级为真机。
- **静态已证**：对当前镜像逐字节反汇编或表读取可重复；本文给出 PC/字节/表偏移。
- **静态推断**：由多条静态事实推出、但依赖未观测的运行值（模式号、ctx 字段、位域）。
- **推理**：补丁行为、像素效果等尚无执行证据的判断。

## 2. 独立抽查（当前镜像，base `0x60021020`）

### 2.1 分发器与两套链

`0x604B500E`（大小 `0x6B`）：

```
604b500e 92           mov a0,a2
604b500f 52           inc4 a2
604b5010 f006         mov (a2),a1          ; a1 = *(ctx+4)
604b5012 f84110       movbu (16,a1),d0     ; 模式字段 +0x10
604b5015 a000         cmp 0x0,d0
604b5017 c80d         beq 0x604b5024       ; 0 / 0x0E 走标准分支判定
604b5019 a00e         cmp 0xe,d0
604b501b c809         beq 0x604b5024
604b501d a003         cmp 0x3,d0
604b501f c825         beq 0x604b5044       ; 3 → ART/HSL 链
604b5021 df2008       ret [a2],0x8
604b5024 f006         mov (a2),a1
604b5026 f8611c       movhu (28,a1),d0     ; +0x1C 高字节
604b5029 f8c808       asr 0x8,d0
604b502c a001         cmp 0x1,d0
604b502e c808         beq 0x604b5036
604b5030 a002         cmp 0x2,d0
604b5032 c80b         beq 0x604b503d
604b5034 ca42         bra 0x604b5076
604b5036 cdde5a2008   call 0x604bab14,[a2],0x8   ; 标准 A
604b503d cd055b2008   call 0x604bab42,[a2],0x8   ; 标准 B
604b5054 cd875b2008   call 0x604babdb,[a2],0x8   ; HSL 链 D
604b506a cd1c5b2008   call 0x604bab86,[a2],0x8   ; 特殊 0x304/0x3A4
604b5071 cdf65a2008   call 0x604bab67,[a2],0x8   ; HSL 链 C
```

结论：`+0x1C` 高字节为 1/2 时走 `0x604BAB14` / `0x604BAB42`；为 3/4 时才走 `0x604BAB67` / `0x604BABDB`。**标准档是否真的取 1/2 是运行值问题，不是调用图问题**。

### 2.2 调用点（直接扫描 `call` 指令，不依赖 callgraph）

| 目标 | 调用点（PC → 所属入口） | 数量 |
|---|---|---|
| `0x604BAB14` | `0x604B5036 → 0x604B500E` | 1 |
| `0x604BAB67` | `0x604B5071 → 0x604B500E` | 1 |
| `0x604BABDB` | `0x604B5054 → 0x604B500E` | 1 |
| `0x604BA774` | `0x604BAB27 → 0x604BAB14`；`0x604BAB43 → 0x604BAB42` | 2 |
| `0x604BA83F`（builder 入口） | `0x604BAB68 → 0x604BAB67`；`0x604BABDC → 0x604BABDB` | **2** |
| `0x604B974D`（HSL 主体） | `0x604BA814 → 0x604BA774` | **1** |
| `0x604B97F8`（selector） | `0x604BA869 / 0x604BA8AC`（都在 builder 代码体内） | **2** |
| `0x604B9EAF` | `0x604B9F67`、`0x604BA7E8`、`0x604BA86F` | 3 |
| `0x604B9EBF`（含弯曲门） | `0x604BA81B → 0x604BA774` | **1** |
| `0x604B922D`（publish） | `0x604B9777`（主体）、`0x604B985B`（selector） | 2 |

要点：
- builder `0x604BA83F` 确实只有 2 个调用点，selector 只有 2 个调用点且都落在 builder 体内 → **标准链不经过 selector/builder**。
- 但标准主体 `0x604BA774` 在 `0x604BA814` 调 `0x604B974D`，并在 `0x604BA81B` 调 `0x604B9EBF`（弯曲门所在函数）→ **“标准档不执行任何 HSL 代码”是错的**。
- `functions-index.json` 把 builder 附近切成 `0x604BA83F`（size `0x16`）、`0x604BA855`（`0x4F`）、`0x604BA8A4`（`0x2E`）三个入口，所以用 callgraph 查 `0x604BA83F` 的 callers 会得到 0；这是索引粒度问题（与 P40b F6 同类），**不能拿 callgraph 0 调用者当“不可达”证据**。

### 2.3 主体 `0x604B974D`

```
604b974d 92           mov a0,a2
604b974e f82e04       mov (4,a2),a3        ; obj
604b9751 25c003       mov 0x3c0,a1
604b9754 f17d         add a3,a1
604b9756 71           mov (a1),d0          ; *(obj+0x3C0)
604b9757 a000         cmp 0x0,d0
604b9759 c82d         beq 0x604b9786       ; 为 0 → 关闭支
604b975b f80238       mov (56,a2),d0       ; *(obj+56)
604b975e fcec00000010 btst 0x10000000,d0
604b9764 c818         beq 0x604b977c
604b9766 f001         mov (a1),a0
604b9768 f005         mov (a1),a1
604b976a f82010       mov (16,a0),a0
604b976d f82510       mov (16,a1),a1
604b9770 fa61d00b     movhu (3024,a1),d0   ; +0xBD0 mask
604b9774 f8260c       mov (12,a2),a1
604b9777 cdb6faf050   call 0x604b922d,[d2,d3,a2,a3],0x50
604b977c 2234         add 0x34,a2
604b977e 72           mov (a2),d0
604b977f a000         cmp 0x0,d0
604b9781 c922         bne 0x604b97a3
604b9783 dfb010       ret [d2,a2,a3],0x10
604b9786 8a0c         mov 0xc,d2
604b9788 f15e         add a3,d2
604b978a f1e8         mov d2,a0
604b978c f060         movhu (a0),d0
604b978e fcc80df00000 cmp 0xf00d,d0
604b9794 c918         bne 0x604b97ac
604b9796 98           mov a2,a0
604b9797 cda1ff0000   call 0x604b9738,[],0x0
```

即：`*(obj+0x3C0)==0` 时走“关闭支”，只有 `ctx+0x0C==0xF00D` 才调 `0x604B9738`；`*(obj+0x3C0)!=0` 且 `bit28` 置位时才发布。**“标准档每次执行”指主体进入并做这两次判定，不等于发布。**

### 2.4 selector `0x604B97F8`

```
604b97f8 92           mov a0,a2
604b97f9 f82604       mov (4,a2),a1
604b97fc fa414a02     movbu (586,a1),d0   ; *(ctx+0x24A)
604b9800 a000         cmp 0x0,d0
604b9802 c832         beq 0x604b9834      ; 0 → flat 分支
604b9804 fa414802     movbu (584,a1),d0
604b9808 fcdc645a5f60 mov 0x605f5a64,a0   ; 真集
604b980e a000         cmp 0x0,d0
604b9810 c902         bne 0x604b9812
604b9812 fa694c02     movhu (588,a1),d2
604b9816 04           clr d1
604b9817 fcdd54d25e60 mov 0x605ed254,a1
604b981d db           setlb
604b981e 84           mov d1,d0
604b981f e0           add d0,d0
604b9820 f481         movhu (d0,a1),d0
604b9822 a2           cmp d0,d2
604b9823 c307         ble 0x604b982a
604b9825 44           inc d1
604b9826 19           exth d1
604b9827 a505         cmp 0x5,d1
604b9829 d0           llt
604b982a f8260c       mov (12,a2),a1
604b982d 8041         mov 0x41,d0
604b982f f294         asl d1,d0
604b9831 1c           exthu d0
604b9832 ca29         bra 0x604b985b      ; publish，mask 由 0x41<<i 算出
```

flat 分支：

```
604b9834 f80230       mov (48,a2),d0
604b9837 9000         mov 0x0,a0
604b9839 fcc86c000101 cmp 0x101006c,d0
604b983f c911         bne 0x604b9850
604b9841 f8610c       movhu (12,a1),d0
604b9844 fac80102     cmp 0x201,d0
604b9848 c908         bne 0x604b9850
604b984a fcdc98075f60 mov 0x605f0798,a0
604b9850 b000         cmp 0x0,a0
604b9852 c810         beq 0x604b9862
604b9854 fa60d00b     movhu (3024,a0),d0  ; +0xBD0 mask
604b9858 f8260c       mov (12,a2),a1
604b985b cdd2f9f050   call 0x604b922d,[d2,d3,a2,a3],0x50
604b9862 98           mov a2,a0
604b9863 cdd5fe0000   call 0x604b9738,[],0x0 ; 关闭
```

### 2.5 两张表（独立读取）

| 表 | 地址 | 长度 | 非 0 的 28 B 记录 | mask @+0xBD0 | 前 32 B |
|---|---|---|---|---|---|
| 真集 n11 | `0x605F5A64` | 3028 B | **102/108**（记录 3..107） | `0x0000` | 全 0 |
| 平表 n4 | `0x605F0798` | 3028 B | **106/108**（记录 0..107 除 2 条） | `0x07DF` | `0000ff7f0000ff03...` |

结论：历史“真表 stock 全 0”只在“前 32 B / 记录 0、1”范围内成立；完整 3028 B 不是全 0。selector 的 n11 mask 由 `0x41<<i` 计算（`0x604B982D..0x604B9831`），**不读 n11 的 `+0xBD0`**，所以 S76 改 n11 mask 不生效与静态一致。n4 的 mask 确实在 `+0xBD0`，D1 改 4 B 的设计在“表数据”层面成立，但只在 flat 分支被读。

### 2.6 预览 getter 的 `0x9C vs 0x64`

getter `0x604B4B24`：

```
604b4b24 93           mov a0,a3
604b4b25 25c003       mov 0x3c0,a1
604b4b28 f17d         add a3,a1
604b4b2a 71           mov (a1),d0
604b4b2d a000         cmp 0x0,d0
604b4b2f c809         beq 0x604b4b38
604b4b31 f001         mov (a1),a0
604b4b33 201d         add 0x1d,a0          ; 返回 record+0x1D
604b4b35 dff018       ret [d2,d3,a2,a3],0x18
604b4b38 fa432f04     movbu (1071,a3),d0   ; ctx+0x42F
604b4b3c a002         cmp 0x2,d0
604b4b3e c928         bne 0x604b4b66
604b4b40 f8630c       movhu (12,a3),d0     ; ctx+0x0C
604b4b43 fcc800a40000 cmp 0xa400,d0
604b4b49 c814         beq 0x604b4b5d
604b4b4b fcc800a80000 cmp 0xa800,d0
604b4b51 c80c         beq 0x604b4b5d
604b4b53 fcc800a90000 cmp 0xa900,d0
604b4b59 c804         beq 0x604b4b5d
604b4b5b ca0b         bra 0x604b4b66
604b4b5d fcdc29485d60 mov 0x605d4829,a0   ; stock fallback
604b4b63 dff018       ret [d2,d3,a2,a3],0x18
```

调用者 `0x604AA297` 把结果放进 `a0`，随后在 `0x604AA30E`：

```
604aa30e 951d         mov 0x1d,a1
604aa310 f179         add a2,a1
604aa312 859c         mov 0x9c,d1          ; -100，inc 到 0 共 100 次
604aa314 db           setlb
604aa315 f040         movbu (a0),d0
604aa317 41           inc AN1=0x0
604aa318 f051         movbu d0,(a1)
604aa31a 45           inc AN1=0x1
604aa31b 44           inc d1
604aa31c d9           lne
```

零分支（`a0==0`，`0x604AA2A4` 起）分 6 段填：

- `+0x1D` 16 B 填 0
- `+0x2D` 16 B 填 0
- `+0x3D` 17 B 填 0x80
- `+0x4F` 16 B 填 0
- `+0x5F` 16 B 填 0
- `+0x6F` 17 B 填 0x80

段长合计 `16+16+17+16+16+17 = 98 = 0x62`，覆盖 `+0x1D..+0x7E`；`+0x4E` 留空。所以：
- `0x9C` 不是长度 156，而是 **-100 的循环计数**：`inc d1` 到 0 共复制 **100 B**；
- `0x64=100` 是“中性 100 B”的近似叫法，零分支实际填 98 B；
- 两者不是同一分支的长度矛盾，也不是 156 vs 100。

### 2.7 弯曲门 `0x604B9F11..F50` 的真实归属

`0x604B9F11` 不是独立函数入口；它在 `0x604B9EBF`（functions-index：start `0x604B9EBF`，size `0x94`，覆盖 `0x604B9EBF..0x604B9F52`）内部。`0x604B9EBF` 的调用者只有 `0x604BA81B`，即标准主体 `0x604BA774`。

```
604b9ebf f82804       mov (4,a0),a2
604b9ec2 f1d3         mov a0,d3
604b9ec4 f82c0c       mov (12,a0),a3
604b9ec7 24c003       mov 0x3c0,a0
604b9eca f178         add a2,a0
604b9ecc 74           mov (a0),d1
604b9ecd 00           clr d0
604b9ece a1           cmp d0,d1
604b9ecf c80d         beq 0x604b9edc
604b9ed1 f000         mov (a0),a0
604b9ed3 f82008       mov (8,a0),a0
604b9ed6 fa333012     mov a0,(4656,a3)
604b9eda ca30         bra 0x604b9f0a
604b9edc f1ec         mov d3,a0
604b9ede f80438       mov (56,a0),d1
604b9ee1 fced3e06e802 btst 0x2e8063e,d1
604b9ee7 c825         beq 0x604b9f0c
604b9ee9 98           mov a2,a0
...
604b9f00 333012       mov (0x1230),d3
604b9f03 f8b804       movbu (4,SP),d0
604b9f06 a000         cmp 0x0,d0
604b9f08 c948         bne 0x604b9f50
604b9f0a 8001         mov 0x1,d0
604b9f0c 14           extbu d0
604b9f0d a000         cmp 0x0,d0
604b9f0f c841         beq 0x604b9f50
604b9f11 fa22b403     mov (948,a2),a0
604b9f15 dd187ffcff0000 call 0x60481e2d,[],0x0
604b9f1c 14           extbu d0
604b9f1d a000         cmp 0x0,d0
604b9f1f c831         beq 0x604b9f50
604b9f21 263412       mov 0x1234,a2
604b9f24 f17e         add a3,a2
604b9f26 fad33012     add 0x1230,a3
604b9f2a 73           mov (a3),d0
604b9f2b f198         cmp a2,d0
604b9f2d c815         beq 0x604b9f42
604b9f2f 00           clr d0
604b9f30 08           clr d2
604b9f31 db           setlb
604b9f32 f003         mov (a3),a0
604b9f34 1c           exthu d0
604b9f35 e0           add d0,d0
604b9f36 f490         movhu (d0,a0),d1
604b9f38 48           inc d2
604b9f39 f4d2         movhu d1,(d0,a2)
604b9f3b 88           mov d2,d0
604b9f3c 1e           exthu d2
604b9f3d faca0001     cmp 0x100,d2
604b9f41 d0           llt
604b9f42 98           mov a2,a0
604b9f43 953c         mov 0x3c,a1
604b9f45 f16d         add d3,a1
604b9f47 dd5282fcfff010 call 0x60482199,[d2,d3,a2,a3],0x10
604b9f4e f01b         mov a2,(a3)
604b9f50 dff01c       ret [d2,d3,a2,a3],0x1c
```

结论：
- 只要 `*(ctx+0x3C0)!=0`，`d1!=0` → 走 `0x604B9F0A`，`d0=1` → 进入 `0x604B9F11` 弯曲门；
- 若 `*(ctx+0x3C0)==0`，则看 `*(obj+56)` 的 `0x2E8063E` 位域；位域非 0 时经 `0x604B9E61` 后落到 `0x604B9F00`，低字节非 0 也会进入弯曲门；
- 因此弯曲门在**标准链**上，且不是“只有 HSL 选择器路径才经过”。它是否真的产生作用还要看 `*(948,a2)` 指向是否有效、`0x60481E2D` 返回值、以及 256 个 u16 的拷贝是否被后续消费——这些是运行值，未证。

### 2.8 补丁字节复核

| 站点 | 原字节 | 新字节 | 解码 |
|---|---|---|---|
| `0x604BAB27` | `cd 4d fc f0 28` | `cd 40 00 20 08` | 原：`call 0x604BA774,[d2,d3,a2,a3],0x28`；新：`call 0x604BAB67,[a2],0x8` |
| `0x604B983F` | `c9 11` | `cb cb` | 原：`bne 0x604B9850`；新：两条 `nop` |
| `0x604B9848` | `c9 08` | `cb cb` | 原：`bne 0x604B9850`；新：两条 `nop` |

补充：
- `c9 00` 不是 nop，而是 `bne` 到自身（自跳死循环）；`ca 00` 是 `bra` 到自身。历史 `00 00` 是两条 `clr d0`，在这两处恰好无害，但不能当通用 nop。
- `0x604BAB27` 改指 `0x604BAB67` 时，目标 `0x604BAB67` 以 `ret [a2],0x8` 返回，所以帧必须从 `0x28` 改为 `0x8`；`cd 40 00 20 08` 正是这个组合。HANDOFF-S4 的 `cd 40 00 f0 28` 会留下 0x28 帧，栈不平衡。
- `0x604BAB67` 的调用点 `0x604BAB68` 在 builder 前没有保存/恢复 `d2,d3,a2,a3` 的额外动作，但 `0x604BAB67` 本身只使用 `a2` 并把 `a2` 传给 builder；若直接跳入，需要按原调用约定保留 `a2`（原 `mov a0,a2` 仍在）。

## 3. 三份文档的矛盾/不一致清单

| # | 位置 | 说法 | 本次核对 | 裁决 |
|---|---|---|---|---|
| C1 | HSL-HISTORY-AUDIT §2/§3 | “标准档根本不进 HSL 选择器” + “HSL 主体每次标准链执行都被调用” | 两句都对，但对象不同：selector/builder 不进；主体 `0x604B974D` 每次进（`0x604BA814`）。若读者理解成“标准档不执行任何 HSL 代码”则错 | 表述需拆开；不是事实矛盾 |
| C2 | HSL-STANDARD-PATCH §3/R5 | “弯曲门 `0x604B9F1F` 是 tone 路径，HSL bank 不过它” | 弯曲门在 `0x604B9EBF` 内，标准主体 `0x604BA774` 在 `0x604BA81B` 无条件调用该函数；所以它在标准/预览链上。若原意是“HSL selector 的发布路径不经过它”，成立；若原意是“预览不执行它”，不成立 | **部分判死/需改写** |
| C3 | PREVIEW-HISTORY-AUDIT §A5 | “弯曲门是否仍在预览路径” | 在；调用点 `0x604BA81B`，执行条件 `*(ctx+0x3C0)` / `*(obj+56)` 位域 | 确认在路径上，条件未证 |
| C4 | PREVIEW-HISTORY-AUDIT §A4 | 每帧清零 29 u32，旧文档说 28 | 本次只抽查了 `0x6046E9DC` 的起始清零序列，未逐条数完 29/28 | **必须补证**（不改结论） |
| C5 | PREVIEW-HISTORY-AUDIT §A6 | 319 个 MMIO 站点 vs 旧文档 309 | 未独立重扫全量；只确认 tone uploader `0x60479960` 的 2 个调用点 | **必须补证** |
| C6 | PREVIEW-HISTORY-AUDIT §A3 | 预览帧 `0x6046AAB6 → 0x6046EAAF`，调用者 `0x6046EC56/0x6046EDC0/0x6046EDCB`，不是 `0x6046AA7D` | 直接扫描确认 3 个 `call 0x6046EAAF`；`0x6046AA7D` 0 命中 | 静态已证 |
| C7 | PREVIEW-HISTORY-AUDIT §A2 | `0x9C` 复制 156 B；零分支约 `0x64` | `0x9C` 是 -100 循环计数，实际复制 **100 B**；零分支 98 B（`0x62`） | 结论成立，**156 判死**；数值改为 100 / 98 |
| C8 | HSL-STANDARD-PATCH §2 | builder `0x604BA83F` 全镜像仅 2 个调用点 | 直接扫描确认 2；但 functions-index 把 builder 切成 3 个入口，callgraph 对 `0x604BA83F` 显示 0 callers | 静态已证（直接扫描）；callgraph 不可用 |
| C9 | HSL-HISTORY-AUDIT §3 | “S75 nop 两门 0x604B983F/48 能开 HSL”被否定 | 两门在 flat 分支；标准链不进 selector，故无效 | 判死历史归因 |
| C10 | HSL-HISTORY-AUDIT §3 | “写 ctx+0x24A 能开 HSL”被否定 | selector 不可达标准链 | 判死历史归因 |
| C11 | HSL-HISTORY-AUDIT §3 | “真表 0x605F5A64 stock 全 0”被否定 | 102/108 记录非 0，仅 mask 0 | 判死历史说法 |
| C12 | HSL-HISTORY-AUDIT §3 | “n11 mask 由 0x41<<i 算，不读 +0xBD0” | `0x604B982D..9831` 确认 | 静态已证 |
| C13 | HSL-STANDARD-PATCH §3 | `0x604BAB27` 原 `cd 4d fc f0 28`；改指 `0x604BAB67` 必须 `cd 40 00 20 08` | 两条都按字节解码验证 | 静态已证 |
| C14 | HSL-STANDARD-PATCH §3 | `0x604B983F/48` 应写 `cb cb`，`c9 00` 是自跳，`00 00` 是 clr d0×2 | `cb cb`=nop；`c9 00`=bne 自身；`00`=clr d0 | 静态已证 |
| C15 | HSL-STANDARD-PATCH §3 | 传播链 `0x604789CF→0x60477F4C→0x6046AAB6/AC41` 标准档静态不可达（G7） | 本次未重跑全量可达性；R5/G7 与 t64 的“两链分开”争议仍在 | **必须补证**（硬门） |
| C16 | HSL-HISTORY-AUDIT §3 | `0x604B974D` 唯一调用者 `0x604BA814` | 直接扫描确认 | 静态已证 |
| C17 | HSL-HISTORY-AUDIT §1 | `0x604BAB14` 调 `0x604BA774` 后清标志 | `0x604BAB27` 调用，`0x604BAB2C..3E` 清 bit0/bit4 | 静态已证 |
| C18 | 三份文档 | “标准档不执行 HSL”/“预览不执行 HSL” 混用 | 需要区分 body/selector/builder 三层 | 表述冲突，需统一术语 |

## 4. 三类清单

### 4.1 可进入设计（有静态证据、设计不需要再等运行值）

1. **拓扑**：dispatcher 三分支、标准 A/B（`0x604BAB14/AB42`）、HSL C/D（`0x604BAB67/ABDB`）、builder 只有 2 个调用点、selector 只在 builder 内。
2. **主体/选择器分层**：主体 `0x604B974D` 每次标准链进入并判定 `*(obj+0x3C0)`、`bit28`、`ctx+0x0C==0xF00D`；selector 只在 builder 内。
3. **平表数据**：`0x605F0798` 3028 B 可用，mask 在 `+0xBD0`（stock `0x07DF`），D1 三档（`0x07DF/0x0000/0x04DF`）只在 flat 分支生效。
4. **补丁字节**：`0x604BAB27` 帧修正 `cd 40 00 20 08`；`0x604B983F/48` 用 `cb cb`；`c9 00` 禁用。
5. **桩形态**：`0x604BAB27` 改 `DC disp32`，桩内先 `call 0x604BA774,[d2,d3,a2,a3],0x28`，再 `call 0x604BA83F,[a2],0x8`，末尾 `jmp 0x604BAB2C`；保存/恢复 `d2,d3,a2,a3`。
6. **回退与门**：四点逐字节回退；G1/G2/G3/G5/G6/G8/G10/G12 可先按静态结论写进设计；G4/G7/G9/G11 留作运行门。

### 4.2 必须补证（设计前/上机前必须回答）

1. 标准/预览实际运行时 `*(obj+0x10)`、`*(obj+0x1C)` 高字节是什么，是否真的走 1/2 分支（决定“标准档不经过 builder”是否对具体场景成立）。
2. 标准/预览下 `*(obj+0x3C0)`、`*(obj+0x38) bit28`、`ctx+0x0C` 的值（决定主体是否发布、是否走关闭支）。
3. flat 分支的 `filter==0x0101006C`、`ctx+0x0C==0x201` 是否在任何用户可达模式下成立（决定 n4/mask 设计是否有现实入口）。
4. 弯曲门：`*(948,a2)` 指向什么、`0x60481E2D` 返回什么、`0x604B9F11..F50` 的 256×u16 拷贝在预览/拍照里是否被消费；`*(ctx+0x3C0)`/位域的实际取值。
5. G7 传播：`0x604789CF→0x60477F4C→0x6046AAB6/AC41` 在标准档是否执行；不执行则 C1/C2/C3 全改也只改到影子数据。
6. 每帧清零 29 vs 28 个 u32；MMIO 319 vs 309 个站点；`0xC2` 清零范围 `+0x11C..+0x12B` 的归属。
7. 12 区记录（每条 12×u16）的语义；自造表（D3）之前必须做单变量扫描。
8. 桩的帧/栈平衡（libsim）与 `verify_caps`；真机像素 A/B。

### 4.3 应判死（历史说法或文档表述，不应再作为设计前提）

1. **“真表 `0x605F5A64` stock 全 0”**：102/108 条记录非 0；只有 mask `+0xBD0=0`。不能用“填表”解释 S75/S76 的阴性。
2. **“nop `0x604B983F/48` 能开标准档 HSL”**：两门在 flat 分支，标准链不进 selector；阴性是“根本没到”，不是“门没清”。
3. **“写 `ctx+0x24A` 能开 HSL”**：selector 在标准链不可达；写它不会让 builder 被调用。
4. **“`0x9C` 与 `0x64` 是同一块的长度矛盾”**：两分支，**100 B 复制**（`0x9C=-100` 循环计数）vs 98 B 填充；`0x64` 只是近似叫法，156 是误读。
5. **“弯曲门不在预览路径/只属于 tone”**：`0x604B9EBF` 被标准主体 `0x604BA774` 在 `0x604BA81B` 调用；它在路径上，只是条件执行。
6. **“`0x604B9F11..F50` 是独立函数”**：它在 `0x604B9EBF`（size `0x94`）内，`0x604B9F00` 只是内部标签。
7. **“标准档不执行任何 HSL 代码”**：主体 `0x604B974D` 每次都进；不执行的是 selector/builder。
8. **“callgraph 显示 builder 0 callers，所以 builder 不可达”**：functions-index 把 builder 切成 3 个入口，callgraph 记录 0 是索引粒度问题；直接扫描有 2 个调用点。

## 5. 对设计文档的最小修正建议

1. 全文统一三层术语：**HSL 主体**（`0x604B974D`）、**selector**（`0x604B97F8`）、**builder**（`0x604BA83F`）；“标准档不执行 HSL”改成“标准档不执行 selector/builder，但执行主体并走关闭支”。
2. `HSL-STANDARD-PATCH` R5 的“弯曲门只属 tone”改为：“弯曲门在标准主体调用的 `0x604B9EBF` 内；HSL selector 发布路径不经过它，但预览/标准链会执行它，是否生效取决于 `*(ctx+0x3C0)`/位域与 `*(948,a2)`。”
3. `PREVIEW-HISTORY-AUDIT` 的 `0x64≈100` 改为“零分支实际 98 B（`0x62`）”；`0x9C=156` 判死，改为“-100 循环计数，实际 100 B”；29 vs 28、319 vs 309 标为“待复核”，不要写成已结清。
4. `HSL-STANDARD-PATCH` §2 的“2 个调用点”补一句“functions-index 把 builder 切成 3 段，callgraph 0 callers 不可用；2 个调用点来自直接扫描”。
5. 设计 P0 的观测点加上 `0x604B9EBF` 入口（弯曲门是否执行），不要只测 `0x604B974D`。

## 6. 复现

```bash
# 反汇编抽查（本机镜像）
python - <<'PY'
import sys; sys.path.insert(0,'tools'); import mn10300_dis as mn
BASE=0x60021020; img=open('analysis/00_0100_40300020.decoded.bin','rb').read(); dec=mn.Decoder()
for a,e in ((0x604B500E,0x604B50A0),(0x604BAB14,0x604BAB60),(0x604BA774,0x604BA7F8),
            (0x604BA83F,0x604BA8D0),(0x604B974D,0x604B97A0),(0x604B97F8,0x604B9870),
            (0x604B9EBF,0x604B9F53),(0x604B4B24,0x604B4BB0),(0x604AA2A0,0x604AA320)):
    off=a-BASE; print('---',hex(a))
    while off<e-BASE:
        r=dec.match(img,off,BASE+off)
        if not r: print(hex(BASE+off),'??'); off+=1; continue
        nb,m,ops,rule=r; print(f'{BASE+off:08x}',img[off:off+nb].hex(),m,ops); off+=nb
PY

# 表统计
python - <<'PY'
BASE=0x60021020; img=open('analysis/00_0100_40300020.decoded.bin','rb').read()
for name,addr in (('n11',0x605F5A64),('n4',0x605F0798)):
    d=img[addr-BASE:addr-BASE+3028]
    print(name, sum(1 for i in range(108) if any(d[i*28:(i+1)*28])), '/108 nonzero, mask', d[0xBD0:0xBD4].hex())
PY
```

命令只读镜像；未构建/刷机/写卡。

## 7. 边界与遗留

- 本文没有新增真机/模拟证据；S75/S76/S82/S84 与 t64 的照片结论仍按其原文档的证据等级引用。
- `0x604BA83F` builder 的入口边界在 functions-index 中被切成 `0x604BA83F/0x604BA855/0x604BA8A4` 三段；本文的调用点统计来自逐条 `call` 解码，不依赖 callgraph。
- `0x604B9F11..F50` 的“弯曲”语义（256×u16 表、`0x60482199`、shadow `obj+0x1230`）只做了指令级阅读；其像素/几何效果未证。
- 29 vs 28、319 vs 309、12 区记录语义仍开放，按 §4.2 补证。
- 未修改任何 t63/t64/t66 产物；只新增本文件。
