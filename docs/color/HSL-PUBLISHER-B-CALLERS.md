# Publisher B（0x604B93D8）上下游与可靠调用点

状态：只读静态（stock 镜像 + 线性反汇编）。不构建、不写卡、不刷机。
方法：29 个 code_range 全量线性解码（3,567,411 条指令）收集 `call/jmp` 立即目标；全镜像逐偏移扫 u32 字面量；H1/B 逐字节反汇编。`tools/callgraph.json` 不采用（t236：基址低 0x1000、伪命中）。
证据等级：静态已证 / 静态推断 / 未证。

## 0. 结论

1. **全镜像对 `0x604B93D8` 的引用只有 1 条**：`0x604B97E4 cd f4 fb f0 78`（`call 0x604B93D8,[d2,d3,a2,a3],0x78`）。`jmp` 0 条、u32 字面量 0 处 ⇒ 没有函数指针表项、没有其它宿主。
2. **`0x604B97EB` 是活路径、可达**（静态已证结构可达）：`0x604B97B5 c8 36 beq 0x604B97EB`，条件 = `*(P+0x38) & 0x64202E == 0`。它为 0 时 **不调用 B**，只清 `*(P+0x64)` bit2 后返回；不为 0 时才走到 `0x604B97E4` 调 B。
3. **B 单出口**：函数体内仅 1 条 `ret`，在 `0x604B9735 df f0 78`（`ret [d2,d3,a2,a3],0x78`）；内部 1 个 call（`0x604BDC9E`）、1 个跳表 `jmp (a0)`（表 `0x606020C4`）。
4. **可靠钩点排序**：① `0x604B97E4` 调用点（5 B，活路径，替换后桩内重放 `call ... ,0x78`）；② `0x604B93D8` B 入口（恰好 5 B：`43 38 46 4c 82`）；③ `0x604B9786` fallback 入口（6 B，但只在 O==0 时走）；④ `0x604B97E9` **不可用**（前面只有 2 B 属于它，5 B 会覆盖活分支目标 `0x604B97EB`）；⑤ `0x604B9735` ret 不可直接挂钩（3 B，前一条是 4 B store）。
5. 调用契约（静态已证 + 1 处推断）：`a0=ds`（由 `0x604B8F1A` 返回，**静态推断**）、`a1=ctx`、`a2=P`、`a3=ctx`、`d0=u16[ctx+0xC]`（模式字）、`d1=*(P+0xC)`（out）；帧 120 B（0x78）。

## 1. 引用普查

| 类型 | 结果 |
|---|---|
| 直接 `call` | 1 条：`0x604B97E4`（`cd f4 fb f0 78`，disp `0xFBF4` = −0x40C → 0x604B93D8） |
| 直接 `jmp` | 0 |
| u32 字面量（任意对齐） | 0（`struct.pack('<I',0x604B93D8)` 全镜像无命中） |
| 跳表 | 无（B 不是任何表的表项） |

- 伪命中排除：`cd f4 fb` 形态在其它位置未构成指向 B 的合法 call（线性解码只报 1 条）；`0x604B9402 jmp (a0)` 是 B **内部**跳表，不是外部入口。
- 因 B 只有 1 个调用点，“B 被谁调”只有答案：H1 `0x604B974D` 的 `mode != 0xF00D` 分支（经 `0x604B97AC`）。

## 2. 上游：H1 0x604B974D → 0x604B97E4

```
604B974D 92            mov a0,a2            ; P
604B974E f8 2e 04      mov (4,a2),a3        ; ctx = *(P+4)
604B9751 25 c0 03      mov 0x3c0,a1
604B9754 f1 7d         add a3,a1            ; &ctx->look_obj
604B9756 71            mov (a1),d0          ; O
604B9757 a0 00         cmp 0,d0
604B9759 c8 2d         beq 0x604B9786       ; O==0 → fallback
604B975B f8 02 38      mov (56,a2),d0       ; *(P+0x38) flags
604B975E fc ec 00 00 00 10  btst 0x10000000,d0
604B9764 c8 18         beq 0x604B977C       ; bit28==0 → skip A
604B9766 f0 01         mov (a1),a0          ; O
604B9768 f0 05         mov (a1),a1          ; O
604B976A f8 20 10      mov (16,a0),a0       ; ds
604B976D f8 25 10      mov (16,a1),a1       ; ds
604B9770 fa 61 d0 0b   movhu (3024,a1),d0   ; mask = ds+0xBD0
604B9774 f8 26 0c      mov (12,a2),a1       ; out
604B9777 cd b6 fa f0 50 call 0x604B922D,[d2,d3,a2,a3],0x50   ; publisher A
604B977C 22 34         add 0x34,a2          ; &P->slot34
604B977E 72            mov (a2),d0
604B977F a0 00         cmp 0,d0
604B9781 c9 22         bne 0x604B97A3
604B9783 df b0 10      ret [d2,a2,a3],0x10   ; 出口 1
604B9786 8a 0c         mov 0xc,d2           ; ctx+0xC
604B9788 f1 5e         add a3,d2
604B978A f1 e8         mov d2,a0
604B978C f0 60         movhu (a0),d0        ; mode
604B978E fc c8 0d f0 00 00  cmp 0xf00d,d0
604B9794 c9 18         bne 0x604B97AC       ; ★ 非 0xF00D → B 路径
604B9796 98            mov a2,a0
604B9797 cd a1 ff 00 00 call 0x604B9738,[],0x0    ; 关 HSL（mask=0、清 bit4）
604B979C 22 34         add 0x34,a2
604B979E 72            mov (a2),d0
604B979F a0 00         cmp 0,d0
604B97A1 c8 54         beq 0x604B97F5
604B97A3 f0 02         mov (a2),a0
604B97A5 00            clr d0
604B97A6 fa 10 f4 15   mov d0,(5620,a0)     ; *(slot+0x15F4)=0
604B97AA ca 4b         bra 0x604B97F5
604B97AC f8 02 38      mov (56,a2),d0       ; *(P+0x38)
604B97AF fc ec 2e 20 64 00  btst 0x64202e,d0
604B97B5 c8 36         beq 0x604B97EB       ; ★ 位全 0 → 不调 B
604B97B7 9c            mov a3,a0            ; ctx
604B97B8 cd 62 f7 b0 0c call 0x604B8F1A,[d2,a2,a3],0xc
604B97BD 95 34         mov 0x34,a1
604B97BF f1 79         add a2,a1
604B97C1 71            mov (a1),d0          ; *(P+0x34) slot
604B97C2 a0 00         cmp 0,d0
604B97C4 c8 18         beq 0x604B97DC
604B97C6 25 f4 15      mov 0x15f4,a1
604B97C9 f1 61         add d0,a1
604B97CB 75            mov (a1),d1
604B97CC 70            mov (a0),d0
604B97CD a1            cmp d0,d1
604B97CE c9 0d         bne 0x604B97DB
604B97D0 95 64         mov 0x64,a1
604B97D2 f1 79         add a2,a1
604B97D4 71            mov (a1),d0
604B97D5 fc e0 fb ff ff ff  and 0xfffffffb,d0
604B97DB 61            mov d0,(a1)
604B97DC f1 e9         mov d2,a1            ; &ctx->mode
604B97DE f0 61         movhu (a1),d0        ; d0 = mode
604B97E0 f8 06 0c      mov (12,a2),d1       ; d1 = out
604B97E3 9d            mov a3,a1            ; a1 = ctx
604B97E4 cd f4 fb f0 78 call 0x604B93D8,[d2,d3,a2,a3],0x78   ; ★ 调 B
604B97E9 ca 0c         bra 0x604B97F5
604B97EB 22 64         add 0x64,a2
604B97ED 72            mov (a2),d0
604B97EE fc e0 fb ff ff ff  and 0xfffffffb,d0
604B97F4 62            mov d0,(a2)          ; 清 *(P+0x64) bit2
604B97F5 df b0 10      ret [d2,a2,a3],0x10   ; 出口 2
```

### 2.1 0x604B97EB 可达性（钉死）

- `0x604B97B5 c8 36 beq 0x604B97EB`：条件为 `btst 0x64202E, *(P+0x38)` 结果 0。
- `0x64202E` = bits {1,2,3,5,13,18,21,22}。⇒ 只要 `*(P+0x38)` 这 8 位全 0，就**必走 0x604B97EB**，B 不执行。
- 结构上可达（静态已证）；运行期是否走到取决于 `P+0x38` 值（数据问题，未证）。它也是唯一“不调 B 清 bit2”的路径。
- 反向：`*(P+0x38)` 任一位置 1 ⇒ 进入 `0x604B97B7` 支，最终 `0x604B97E4` 调 B。

### 2.2 入口参数含义

| 寄存器 | 值 | 依据 |
|---|---|---|
| a0 | `P`（H1 入口由调用者 `0x604BA7F4/0x604BA812 mov d3,a0` 提供） | 静态已证 |
| a2 | `P` | `0x604B974D 92 mov a0,a2` |
| a3 | `ctx = *(P+4)` | `0x604B974E` |
| d0/d1 | 入口未定义（H1 内部重设） | 静态已证 |

调用 B 时：`d0 = u16[ctx+0xC]`、`d1 = *(P+0xC)`（out）、`a1 = ctx`、`a2 = P`、`a3 = ctx`、`a0 = 0x604B8F1A` 的返回值（未再重设；**静态推断 = ds**，因为 B 尾用 `a0` 作基址写 `+0xB10`）。

## 3. B 的契约（0x604B93D8）

```
604B93D8 43 38         mov a0,(56,SP)     ; 存 ds
604B93DA 46 4c         mov d1,(76,SP)     ; 存 out
604B93DC 82            mov d0,d2          ; d2 = mode
604B93DD 97            mov a1,a3          ; a3 = ctx
604B93DE f8 63 0e      movhu (14,a3),d0   ; u16[ctx+0xE]
604B93E1 26 15 04      mov 0x415,a2
604B93E4 f1 7e         add a3,a2          ; ctx+0x415
604B93E6 f0 46         movbu (a2),d1      ; 子模式字节
604B93E8 cd b6 48 80 04 call 0x604BDC9E,[d2],0x4
604B93ED 14            extbu d0
604B93EE a0 00         cmp 0,d0
604B93F0 c2 05         bge 0x604B93F5
604B93F2 cc 83 00      jmp 0x604B9475
604B93F5 a0 08         cmp 8,d0
604B93F7 c1 7e         bgt 0x604B9475
604B93F9 54            asl2 d0
604B93FA fc dc c4 20 60 60  mov 0x606020C4,a0
604B9400 f3 80         mov (d0,a0),a0
604B9402 f0 f4         jmp (a0)           ; 9 路子分派
...
604B9728 5c 38         mov (56,SP),a0
604B972A 70            mov (a0),d0
604B972B 5c 4c         mov (76,SP),a0
604B972D fa c0 10 0b   add 0xb10,d0
604B9731 fa 10 58 14   mov d0,(5208,a0)   ; out+0x1458
604B9735 df f0 78      ret [d2,d3,a2,a3],0x78
```

- 单出口 `0x604B9735`；栈帧 0x78（由 `call ...,0x78` 分配，`ret ...,0x78` 释放）。
- 保存/恢复：`d2,d3,a2,a3` 由帧保存；`d0/d1/a0/a1` 属易失。
- 内部 1 个调用 `0x604BDC9E`（子模式解析），1 个跳表（`0x606020C4`，9 路）。

## 4. 可靠调用点 / 落点表

| # | 地址 | 窗口字节 | 活路径 | 需保存 | 返回点 | 判定 | 风险 |
|---|---|---|---|---|---|---|---|
| C1 | `0x604B97E4` | `cd f4 fb f0 78`（5 B） | 是（mode≠0xF00D 且 `*(P+0x38)&0x64202E≠0`） | 无额外（桩内原样 `call ...,0x78`；`d2/a2/a3` 由帧保护） | `0x604B97E9` | **可行（首选）** | 桩必须精确重放 call 的三操作数；`DC` 只 5 B，正好覆盖 call |
| C2 | `0x604B93D8`（B 入口） | `43 38 46 4c 82`（5 B） | 是（唯一调用者） | 无（帧已由调用者分配；桩重放 3 条后 `jmp 0x604B93DD`） | `0x604B93DD` | **可行（次选）** | 必须保证 `a0=ds` 有效；桩在 B 帧内运行，栈已 -0x78 |
| C3 | `0x604B9786` | `8a 0c f1 5e f1 e8`（6 B） | 仅 `O==0` | d2/a0 | `0x604B978C` | 可行（条件窄） | O≠0 时完全不触发（A11D 已用，实测只在无 look 时跑） |
| C4 | `0x604B97E9` | `ca 0c 22 64 72`（5 B） | 是（bra） | — | `0x604B97F5` | **不可行** | 5 B 会覆盖 `0x604B97EB`——那是 `beq` 的活目标；只拥有前 2 B |
| C5 | `0x604B9735`（B ret） | `df f0 78`（3 B） | 是 | — | 调用者 | **不可行** | 只有 3 B；向前扩到 5 B 会切掉 `0x604B9731` 的 4 B store |
| C6 | `0x604B97AC` | `f8 02 38 fc ec`（5 B） | 是（mode≠0xF00D） | — | `0x604B97B1` | 不可行 | 第 6 B 是 `btst` 的一部分，5 B 切断指令 |
| C7 | `0x604B97B5` | `c8 36`（2 B） | 是 | — | 0x604B97EB | 不可行 | 2 B，短于 `DC` 的 5 B |

### 4.1 C1 / C2 的桩语义

- C1：`DC <stub>`；桩：`call 0x604B93D8,[d2,d3,a2,a3],0x78` → `jmp 0x604B97E9`。桩不加栈（call 自己分配 0x78），返回后 SP 回到 H1 帧。
- C2：`DC <stub>`；桩：`mov a0,(56,SP)` / `mov d1,(76,SP)` / `mov d0,d2`（复刻 3 条）→ `jmp 0x604B93DD`。桩内不要再 `call` B（会重入）。
- 两处都不需要额外保存寄存器；但桩区必须与 H1 同段或更早装载（段 3），且桩体不得踩 `0x605F2B10` 起的活 u16 表。

## 5. 未证

- U1：`a0 == ds` 只是“`0x604B8F1A` 返回 + 尾部 `+0xB10` 用法”推断，没有静态证明它等于 `O+0x10` 的同一指针。
- U2：`*(P+0x38) & 0x64202E` 在标准/V/N/M/P/ART 各档的实际值（决定 B 是否被调）。
- U3：`0x604B8F1A` 的副作用（是否改 `P+0x34`/`P+0x64`），静态只见它在 0x604B97C6 前后被用作返回值。
- U4：`0x604B9738`（关 HSL）与 `0x604B97EB`（清 bit2）是否语义重复（一个清 mask，一个清 bit2）。

## 6. 复现

```bash
python - <<'PY'
import sys, io, struct
sys.path.insert(0,'tools')
import mn10300_dis as mn
from oly_container import parse
BASE=0x60021020
img=parse(io.open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read())[0].payload
d=mn.Decoder()
# 1) 引用普查：线性解码全部 code_ranges，收集 target==0x604B93D8
# 2) 字面量：img.find(struct.pack('<I',0x604B93D8))
# 3) H1/B 逐字节：见本文各段
PY
```
