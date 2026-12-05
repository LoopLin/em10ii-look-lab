# ART 的 HSL 真实路径：selector、对象布局与消费者（t178）

> 只读静态审计；未构建、未写卡、未刷机。字节/指令均来自 `analysis/00_0100_40300020.decoded.bin`（BASE `0x60021020`）。
> 证据等级：**静态已证**（逐字节可复核）· **静态推断**（多条指令合起来成立，缺运行期取值）· **未证**（必须真机/新探针）。

## 0 结论（先给答案，再给证据）

1. **“ART selector 存在”与“ART HSL 消费者存在”必须分开**：本审计证明前者（已证），并为后者给出**结构性可达**（selector → publisher A → mask/records → builder 置 dirty bit16 → refresh host → consumer/uploader），但**没有证明运行期真的到达**（缺 P0.1 三个计数器）。两者都不能用一个的存在去推另一个。
2. **selector 之后确实接 publisher A**：`0x604B985B` 与 `0x604B9777` 是 `0x604B922D` 的**全部**调用者；ART 走 `0x604B985B`，传入 `ds=0x605F5A64`（或 FLAT `0x605F0798`）、`out=*(obj+0x0C)`、`mask=0x41<<i`（或 `ds+0xBD0`）。
3. **“只写记录不写页”不成立**：ART builder `0x604BA83F` 在 selector 之后**显式置 dirty bit16**（`0x604BA875 → 0x604B9F6F`；另一分支经 `0x604BA8B8 → 0x604BA4EB → 0x604B9F6F`）。bit16 正是 refresh host `0x604789CF` 分发到页 B（`0x9E005800` + `0x9E00CC00`）的位。
4. **P0 的 `D=W` 只代表 selector/H1 入口时的 dirty word，不能代表最终页位**：P0 设计里 `0x60477F4C` 是 `a2=ctx`、`a3=*(ctx+8)`、`d3=*(a3)`，桩 `0x605F26CB/CC/CF/D6` 确实把这个 dirty word 写进 D；所以 `0x80003061` 是 **入口时 bit3/bit16=0**，不是“D 测错了对象”。但 bit16 在 selector **之后**才由 `0x604BA875` 置位，因此入口读数不能证明最终页面没有发起；必须用 P0.1 在 `0x604BA875` 之后复测 `*(out+8)&0x10018`。
5. **任务书里“obj+0x10 = ds”对 ART 不成立**：selector 不使用 `obj+0x10`——REAL/FLAT 都是**字面量表地址**（`0x604B9808 mov 0x605f5a64,a0`、`0x604B984A mov 0x605f0798,a0`）。`obj+0x10` 只属于标准路径的 look 对象（H1 `0x604B976A mov (16,a0),a0`）。
6. **ART 真正的 HSL 门是 `obj+0x30`（filter 字）+ `ctx+0x24A`（flag）+ `ctx+0x0C`（模式码）**，五个命中对象是“结构型滤镜”，其余 ART 不进 selector（P0 的 9 个 `S=-`）。
7. **ART14 Partial Color 的色轮 UI 是 18 个颜色位置，且没有强度设置**（用户 m11781/m11793），与 CC 的 30 位置 × 8 档不是同一套；P0 的 ART14/047 未命中 selector（S=-），所以它既不是 18×8，也不能把 CC 的 30×8 套到 ART14。

## 1 selector 的反汇编（0x604B97F8，全文 0x70 B）

| PC | 字节 | 指令 | 含义 |
| :-- | :-- | :-- | :-- |
| `0x604B97F8` | `92` | `mov a0,a2` | a2 = obj（**这就是 P0 记的 S 对象**） |
| `0x604B97F9` | `F8 26 04` | `mov (4,a2),a1` | a1 = ctx = `*(obj+4)` |
| `0x604B97FC` | `FA 41 4A 02` | `movbu (586,a1),d0` | flag = `u8[ctx+0x24A]` |
| `0x604B9800/02` | `A0 00 C8 32` | `cmp 0,d0; beq 0x604B9834` | flag==0 → 平表支 |
| `0x604B9804` | `FA 41 48 02` | `movbu (584,a1),d0` | `u8[ctx+0x248]`（读后两条路径都汇合，疑似死读） |
| `0x604B9808` | `FC DC 64 5A 5F 60` | `mov 0x605f5a64,a0` | **ds = REAL（字面量）** |
| `0x604B9812` | `FA 69 4C 02` | `movhu (588,a1),d2` | `u16[ctx+0x24C]` 作为选择子 |
| `0x604B9817` | `FC DD 54 D2 5E 60` | `mov 0x605ed254,a1` | 5 项阈值表 |
| `0x604B981D..29` | setlb 循环 | `movhu (d0,a1),d0; cmp d0,d2; ble …; inc d1; cmp 0x5,d1; llt` | 求 i（0..4） |
| `0x604B982A` | `F8 26 0C` | `mov (12,a2),a1` | a1 = out = `*(obj+0x0C)` |
| `0x604B982D/2F/31` | `80 41 F2 94 1C` | `mov 0x41,d0; asl d1,d0; exthu d0` | **mask = 0x41 << i** |
| `0x604B9832` | `CA 29` | `bra 0x604B985B` | → publisher A |
| `0x604B9834` | `F8 02 30` | `mov (48,a2),d0` | **filter = `*(obj+0x30)`** |
| `0x604B9837` | `90 00` | `mov 0x0,a0` | 默认无表 |
| `0x604B9839` | `FC C8 6C 00 01 01` | `cmp 0x101006C,d0` | filter 必须 `0x0101006C` |
| `0x604B9841/44` | `F8 61 0C` / `FC C8 01 02` | `movhu (12,a1),d0; cmp 0x201,d0` | 且 `u16[ctx+0x0C]==0x201` |
| `0x604B984A` | `FC DC 98 07 5F 60` | `mov 0x605f0798,a0` | ds = FLAT |
| `0x604B9850/52` | `B0 00 C8 10` | `cmp 0,a0; beq 0x604B9862` | 无表 → 关闭支 |
| `0x604B9854` | `FA 60 D0 0B` | `movhu (3024,a0),d0` | **mask = u16[ds+0xBD0]**（FLAT=0x7DF；REAL=0x0000） |
| `0x604B9858/5B` | `F8 26 0C` / `CD D2 F9 F0 50` | `call 0x604B922D,[d2,d3,a2,a3],0x50` | **publisher A** |
| `0x604B9862/63` | `98` / `CD D5 FE 00 00` | `call 0x604B9738` | 关闭：清 12 槽 |

- **调用者恰两个**（全镜像 call 扫描，CD/DD 双验）：`0x604BA869`、`0x604BA8AC`，都在 ART builder `0x604BA83F` 内（§2）。
- `obj+0x10`、`obj+0x1D..+0x80`、`obj+0x38` 在本函数内**都没有引用**（逐条核对 0x70 B）。

## 2 selector 之后的实际消费者

### 2.1 ART builder 两条分支都“selector → bit16”

`0x604BA83F` 是 ART 的 11 段流水线，入口同样 `92 mov a0,a2` + `F8 26 04 mov (4,a2),a1`，按 `u8[ctx+0x24A]` 分流：

- **flag≠0 支（`0x604BA84B..0x604BA88C`）**：`0x604B6467` → `0x604B6D30` → `0x604B7AE5` → `0x604B858D` → `0x604B8E61` → **`0x604BA869 call 0x604B97F8`** → `0x604BA86F call 0x604B9EAF`（重置 `ctx+0x1230`）→ **`0x604BA875 call 0x604B9F6F`（置 dirty bit16）** → `0x604BA609` → `0x604BA75E` → `0x604B79DE` → `ret`。
- **flag==0 支（`0x604BA88E..`）**：`0x604B6467` → `0x604B6BF6` → `0x604B7FE4` → `0x604B8A7E` → `0x604B8EBA` → **`0x604BA8AC call 0x604B97F8`** → `0x604B9F53` → **`0x604BA8B8 call 0x604BA4EB`**（该函数内 `0x604BA4EB` 调 `0x604B9F6F`）→ `0x604BA692`。

### 2.2 bit16 写者与它写的对象

`0x604B9F6F`（唯一 bit16 写者，4 个调用点 `0x604BA4EB/0x604BA7EF/0x604BA875/0x604BABB1`）：

```
604B9F6F  F8 00 0C  mov (12,a0),d0     ; d0 = *(obj+0x0C) = out
604B9F72  90 08     mov 0x8,a0
604B9F74  F1 60     add d0,a0           ; a0 = out+8
604B9F77  FC E4 00 00 01 00  or 0x10000,d0
604B9F7D  60        mov d0,(a0)         ; *(out+8) |= 0x10000
604B9F7E  DE 00 00  retf
```

- `out` 与 selector 发布用的 `*(obj+0x0C)` **是同一字段**（静态已证）⇒ 若无运行期改写，records/mask 与 dirty bit **指向同一 out**。
- refresh host `0x604789CF` 的 bit16 分支（t120 已证）：`0x9E005800` + `0x9E00CC00` + `call 0x60479960`；`0x604790A2`（consumer）在 bit3 分支与 bit16 分支被调用（`0x60478A67`/`0x60478A89`）。
- consumer 读 mask：`0x6047911E mov (964,a1)` → `0x60479126 beq` ⇒ **mask≠0 才会拷 12×24 B 到 `dst+0x2D8`**（t143 已裁决：mask==0 只写 `dst+0x3F8=0`）。
- uploader 门：`0x60479A79 mov (964,a0)`（`inner+0x3C4`）+ `cmp 0` ⇒ mask 非 0 才上传。

**⇒ 静态链上：selector 命中且 mask≠0 ⇒ 记录进 consumer ⇒ uploader 门通过；没有发现缺步。但运行期是否真的到达 consumer/uploader 仍未证（U1/U2）。**

### 2.3 但仍有一个未证前提

`out = *(obj+0x0C)` 的 obj 是 **ART 对象**；consumer 读的 out 是 **`*(frame_obj+0x0C)`**（`0x60478A5E mov (12,a3),a1`，a3 = 帧对象）。两者是否同一对象，取决于 ART 对象是否就是帧对象——**未证（U1）**。若不同，records 会写进 ART 自己的缓冲，而 consumer 读帧缓冲 ⇒ 表现为“selector 命中、画面无变化”（与 B77 现象一致）。

### 2.4 五个命中对象的布局（P0 实测指针 + 静态读点）

| 偏移 | 宽 | 5 个命中对象的取值/含义 | 读者（PC） | HSL 相关？ |
| --: | --: | :-- | :-- | :-- |
| `+0x04` | 4 | ctx 指针（本次未 dump，P0 未记） | `0x604B97F9`（selector）、`0x604BA840`（builder） | 结构层 |
| `+0x0C` | 4 | **out**（records/mask/dirty 的宿主） | `0x604B982A`、`0x604B9858`、`0x604B97E0`、`0x604B9F6F+0` | **HSL 相关（关键）** |
| `+0x30` | 4 | **filter 字**：`0x01020068`（039/ART6）、`0x0101006C`（043 ART10、044 ART11）、`0x01010077`（045 ART12、046 ART13） | `0x604B9834` | **HSL 门（关键）** |
| `+0x34` | 4 | 指针 → `*(ptr+0x15F4)` 与 `*(a0)` 比较 | `0x604B97BD..CD` | ART 结构层（不是 HSL） |
| `+0x38` | 4 | flags：bit28 参与 H1 的门（`btst 0x10000000`）、`btst 0x64202e` 参与 H1 尾 | `0x604B975B`、`0x604B97AC` | 标准/H1 门；ART selector **不读** |
| `+0x64` | 4 | flags，清 bit2（`and 0xfffffffb`） | `0x604B97D0..DB`、`0x604B97EB..F4` | ART 结构层 |
| `+0x10` | 4 | **selector 不读**；仅标准 look 对象作 ds | （ART 路径无） | **与 ART HSL 无关** |
| `+0x1D..+0x80` | 100 | selector 不读 | （ART 路径无） | **与 ART HSL 无关**（100 B look 块属标准路径/预览） |

> 因此“obj+0x10 = ds、+0x1D..+0x80 = look 块”是**标准 look 对象**的布局；把它套到 ART 对象上会得出错误结论（本任务要纠的正是这一点）。

## 3 为什么 d3 全 W

P0 的 `D` 列记录的是 **selector/H1 入口时的 dirty word**：`0x60477F4C` 的 `a2=ctx`、`a3=*(ctx+8)`、`d3=*(a3)`，P0 桩把这个 `d3` 写进 D；全批 `0x80003061` 表示入口时 bit3/bit16=0。它不是最终页选择结果，因为 **bit16 在 selector 之后才置**（§2.1）。因此：

- `D=W` 是**入口时 dirty 的读数**，不是“测错了字段”；
- 它证明“selector 入口时 bit16 未置”，但不能证明“selector 之后 bit16 也没置”；
- 要判最终页位，必须在 `0x604BA875` 之后读 `*(out+8)&0x10018`，并在 refresh host `0x604789CF` 入口读真 dirty 字。

⇒ P0 的 D=W 不能用来否定 ART HSL，但也不能用来证明它；需要 P0.1 的 H-D/H-C。
1. 在 `0x604BA875` **之后**（或 `0x604B9F6F` 返回处）读 `*(*(obj+0x0C)+8)` 的 bit16；
2. 在 refresh host `0x604789CF` 入口读 `d3=*(*(a3+8))`（这是真正的 dirty 字）；
3. 在 consumer `0x604790A2` 入口计数，确认 bit16 分支是否执行。

## 4 “ART selector” vs “ART HSL 消费者”（分开记账）

| 问题 | 结论 | 证据等级 |
| :-- | :-- | :-- |
| ART 有没有 HSL selector？ | **有**，`0x604B97F8`，两个调用点都在 ART builder `0x604BA83F` | 静态已证 |
| selector 会不会调 publisher A？ | **会**，`0x604B985B`（唯一另一调用者是 H1 的 `0x604B9777`） | 静态已证 |
| publisher A 会不会写 mask？ | **会**，`0x604B934F mov d0,(964,a0)`（out+0x3C4），并置/清 `out+8` bit4 | 静态已证（t120） |
| ART builder 会不会置页位 bit16？ | **会**，`0x604BA875`（flag≠0）/ `0x604BA8B8→0x604BA4EB`（flag==0） | 静态已证 |
| refresh host 的 bit16 分支会调 consumer+uploader？ | **会**（`0x9E005800`/`0x9E00CC00` + `0x604790A2` + `0x60479960`） | 静态已证（t120） |
| consumer 会因 mask≠0 拷 288 B？ | **会**（`0x60479126 beq` 只在 mask==0 时进清零块） | 静态已证（t143） |
| ART 的 out 与 consumer 读的帧 out 是否同一对象？ | **未证** | 未证 U1 |
| uploader 128 槽 vs 表 96 项越界读 | 已记录（t120），ART 同样适用 | 静态已证 |
| 运行期是否真的到达 consumer/uploader | **未证**（B77 现象与之矛盾） | 未证 U2 |

## 5 可验证的下一步（只读，P0.1）

一个只读仪表包（3 钩 + 1 dump），全部读 DRAM、不写：

1. **H-S** `0x604B97F8` 入口（5 B 可钩窗口）：记 `obj=a0`、`obj+0x30` filter、`ctx=*(obj+4)`、`u8[ctx+0x24A]`、`u16[ctx+0x0C]`、`out=*(obj+0x0C)`、`mask=u16[ds+0xBD0]`（ds 由分支决定）。
2. **H-D** `0x604BA875` 之后（或 `0x604B9F6F` 的 `retf` 处）：记 `*(out+8) & 0x10018`——**这是页位的直接答案**。
3. **H-C** `0x604789CF` 入口：记 `d3 = *(*(a3+8))`（真 dirty 字），确认 bit3/bit16 是否有置位；再在 `0x604790A2` 入口计数（区分“consumer 跑没跑”）。
4. **Dump**: 5 个 obj 的 `0x84 B`（P0 已给指针；同一会话内 dump，避免跨会话失效）。

判读：
- `H-D` bit16=1 且 `H-C` 计数>0 且 consumer 计数>0 ⇒ **ART 的 HSL 消费者存在**，缺的是“画面/ISP 侧”，转去查 uploader 与 B77；
- `H-D` bit16=0 ⇒ builder 的 `0x604B9F6F` 没跑到（分支/对象不符），这是缺步；
- bit16=1 但 consumer 0 次 ⇒ refresh host 没被调度（函数指针未注册/帧序），查 `0x6046D953`。

## 6 未证清单

| 编号 | 内容 | 影响 |
| :-- | :-- | :-- |
| U1 | ART 的 `obj` 与帧对象是否同一（`*(obj+0x0C)` vs `*(frame_obj+0x0C)`） | 决定 records 是否写进 consumer 读的缓冲 |
| U2 | bit16 置位后 consumer/uploader 是否运行期执行（B77 现象） | 决定 ART 能否作 HSL 载体 |
| U3 | 五个对象的 `+0x04` ctx 指针与 `+0x0C` out 的实际值（P0 未记） | 影响 U1 判定 |
| U4 | `u8[ctx+0x248]` 的读是否死码 | 不影响结论，仅整洁性 |
| U5 | 为什么只有 5 个 ART 进 selector（flag 的 3 个写者 `0x60491B84/0x60492857/0x6049B250` 与 filter 表的关系） | 决定“哪些 ART 可作载体” |

## 7 复现（只读）

```bash
python - <<'PY'
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
for a,n in ((0x604B97F8,0x0C),(0x604B9808,6),(0x604B984A,6),(0x604B985B,5),
            (0x604BA869,5),(0x604BA8AC,5),(0x604BA875,5),(0x604B9F6F,0x10)):
    print(hex(a), d[a-B:a-B+n].hex(' '))
PY
# callers: 0x604B97F8 -> {0x604BA869,0x604BA8AC}; 0x604B922D -> {0x604B9777,0x604B985B}
#          0x604B9F6F -> {0x604BA4EB,0x604BA7EF,0x604BA875,0x604BABB1}
```

## 8 边界

只读；未构建、未写卡、未刷机；未改 UI/菜单索引表；不声称 ART 的 HSL 已生效（U1/U2 未证），也不声称 ART 不能作载体（结构链已成立）。

F5 边界：5 个 selector 命中对象与 selector 0x70 B 是**抽检**（P0 指针 + 逐条读点），不是对所有 ART 对象/所有 ART 子模式的穷举；其余 9 个 ART 未命中 selector 的结论只覆盖本次 14 张样本。
