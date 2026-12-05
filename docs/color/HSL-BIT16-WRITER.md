# HSL bit16 写者 `0x604B9F6F` 条件链审计

- 任务：t148（resolver），只读静态审计；不改包、不写卡、不刷机。
- 镜像：`analysis/00_0100_40300020.decoded.bin`（base `0x60021020`，mtime 2026-11-09 19:17:28 未变）。
- 反汇编：`tools/mn10300_dis.py` 实读；所有地址为固件虚拟地址。
- 证据等级：**静态已证**＝指令/字节实读；**静态推断**＝由已证指令组合、但缺少运行期取值；**推理**＝未直接证。

---

## 0. 结论（三选一）

**判定：没执行（条件不满足）。**

- `0x604B9F6F` 是 `*(out+8) |= 0x10000` 的唯一写者（全镜像字节模式扫描唯一命中，见 §3）。
- 它只在标准 builder `0x604BA774` 的 **d0≠0 支**里被调用（站点 `0x604BA7EF`）；该支的入口谓词是 `0x604B50FF` 返回 1。
- `0x604B50FF` 返回 1 的充要条件（静态已证）：`u8[ctx+0x42F] ∈ {1,2,3}` **且** `u16[ctx+0x0C] ∈ {0xA200,0xA600}`。
- 标准拍摄帧走的是 d0==0 支（HSL 主体 `0x604B974D`），其关闭检查读的是 `u16[ctx+0x0C] == 0xF00D`（`0x604B978E`），不满足 `{0xA200,0xA600}`；`ctx+0x42F` 来自设置字节 `settings+0x162F`（Color Creator 设置块），标准档无写入。
- ⇒ 标准档在 `0x604BA7C8 beq 0x604BA804` 处跳走，`0x604B9F6F` **从未执行**；不是“执行后被清”。
- 反证口径（falsifier）：若在标准档帧内读到 `*(out+8)` 的 bit16=1，或断点命中 `0x604B9F77`（OR 之后），或读出的 `ctx+0x42F ∈ {1,2,3}`，则本判定被推翻。

---

## 1. 全部到达 `0x604B9F6F` 的路径

`0x604B9F6F`（18 B，函数边界 `0x604B9F6F..0x604B9F80`）是叶子，`retf []` 返回：

```
604B9F6F: f8 00 0c        mov (12,a0),d0      ; out = *(obj+0xC)
604B9F72: 90 08           mov 0x8,a0
604B9F74: f1 60           add d0,a0           ; &out[8]
604B9F76: 70              mov (a0),d0
604B9F77: fc e4 00 00 01 00  or 0x10000,d0
604B9F7D: 60              mov d0,(a0)
604B9F7E: de 00 00        retf [],0x0
```

直接引用（全镜像线性解码 call/jmp 目标扫描，共 9 条）：

| 站点 | 目标 | 所在函数 | 条件（静态已证） |
|---|---|---|---|
| `0x604BA7EF` | `0x604B9F6F` | 标准 builder `0x604BA774`（203 B） | `0x604B50FF()!=0`（见 §2） |
| `0x604BA875` | `0x604B9F6F` | 完整 builder `0x604BA83F`（A 组） | A 组（`ctx+0x24A!=0`）路径 |
| `0x604BA8B8` | `0x604BA4EB`（thunk） | 完整 builder `0x604BA83F`（B 组） | B 组（`ctx+0x24A==0`）路径 |
| `0x604BABB1` | `0x604B9F6F` | ART 处理器 `0x604BAB86` | `ctx+0x10==3` 且 `u16[ctx+0x1C]>>8==3` 且 mode∉{0x304,0x3A4} |
| `0x604BA4EB` | `0x604B9F6F` | thunk（8 B）`call …; ret [],0x4` | 仅被 `0x604BA8B8` 调用 |

另有 4 条**同函数内的兄弟调用**指向关闭发布者 `0x604B9738`（不是 `0x604B9F6F`，但同属“HSL 状态切换”）：
`0x604B9797`、`0x604B9863`、`0x604BA7E1`、`0x604BABA5`。

> 说明：`0x604B9F6F` 与 `0x604B9738` 常被一起提及，但两者不是同一函数；`0x604B9738`（21 B）只清 `out+8` 的 **bit4**（`and 0xffffffef`），不动 bit16。

---

## 2. 标准档 `0x604BA7EF` 之前的条件链

### 2.1 分支点（实读，含字节）

```
604BA7C0: cd 3f a9 00 00     call 0x604b50ff,[],0x0
604BA7C5: 14                 extbu d0
604BA7C6: a0 00              cmp 0x0,d0
604BA7C8: c8 3c              beq 0x604BA804        ; d0==0 → HSL 支
604BA7CA: f1 ec              mov d3,a0
604BA7CC: cd 19 d3 00 00     call 0x604b7ae5
...
604BA7E8: cd c7 f6 00 00     call 0x604b9eaf
604BA7ED: f1 ec              mov d3,a0
604BA7EF: cd 80 f7 00 00     call 0x604b9f6f        ; ← bit16 置位
604BA7F6: cd 13 fe 00 00     call 0x604ba609
604BA7FD: cd 61 ff 00 00     call 0x604ba75e
604BA802: ca 3a              bra 0x604BA83c
604BA804: f1 ec              mov d3,a0             ; d0==0 支
604BA806: cd f9 d2 f0 64     call 0x604b7aff,[d2,d3,a2,a3],0x64
604BA80D: cd 6d e6 30 10     call 0x604b8e7a,[a2,a3],0x10
...
604B974D: ...                                      ; HSL 主体在 d0==0 支被调
604BA83C: df f0 28           ret [d2,d3,a2,a3],0x28 ; 两支汇合
```

两条支**互斥**：`beq 0x604BA804` 直接跳过 `0x604BA7EF`；d0==0 支在 `0x604BA83C` 汇合返回，**不含** `0x604B9F6F`。

### 2.2 谓词 `0x604B50FF`（实读）

```
604B50FF: 50              inc4 a0                 ; a0 = obj+4
604B5100: f0 04           mov (a0),a1             ; a1 = ctx
604B5102: fa 41 2f 04     movbu (1071,a1),d0      ; d0 = u8[ctx+0x42F]   (1071=0x42F)
604B5106: a0 01           cmp 0x1,d0
604B5108: c8 0a           beq 0x604B5112
604B510A: a0 03           cmp 0x3,d0
604B510C: c8 06           beq 0x604B5112
604B510E: a0 02           cmp 0x2,d0
604B5110: c9 1b           bne 0x604B512b          ; ∉{1,2,3} → clr d0
604B5112: f0 00           mov (a0),a0             ; ctx
604B5114: f8 60 0c        movhu (12,a0),d0        ; u16[ctx+0x0C]
604B5117: fc c8 00 a2 00 00  cmp 0xa200,d0
604B511D: c8 0a           beq 0x604B5127
604B511F: fc c8 00 a6 00 00  cmp 0xa600,d0
...
604B512B: 00              clr d0
604B512C: de 00 00        retf [],0x0             ; 返回 0
```

⇒ 返回 1 当且仅当 **`u8[ctx+0x42F] ∈ {1,2,3}` 且 `u16[ctx+0x0C] ∈ {0xA200,0xA600}`**。

### 2.3 两个字段在标准档的取值

| 字段 | 来源 | 标准档取值 | 证据 |
|---|---|---|---|
| `ctx+0x42F` | `0x60487143` 从设置块拷 `settings+0x162F`（`movbu (5679,a3)`，5679=0x162F） | 该设置块与 `ucColorCreatorHue(+0x1632)`、`chColorCreatorSat(+0x1633)`、`ctx+0x248/0x24B(+0x162B/+0x1635)` 同族 ⇒ Color Creator 专属；标准拍摄不写 `+0x162F`（store 仅 `0x6053D6E1`、`0x6053EBDC` 两处，均在设置/菜单代码） | 写者静态已证；标准档不写为 **静态推断** |
| `ctx+0x0C` | 帧 ctx 构建 | 标准关闭检查即 `cmp 0xf00d`（`0x604B978E`），说明标准帧该字段为 `0xF00D`（另一路径见 `0xF005`） | `0x604B978E` 静态已证；“标准帧=0xF00D”为 **静态推断**（与 t63/t119 的关闭支结论一致） |

**结论链**：标准档 `ctx+0x0C=0xF00D ∉ {0xA200,0xA600}` ⇒ `0x604B50FF` 返回 0 ⇒ `0x604BA7C8 beq` 跳 `0x604BA804` ⇒ **`0x604B9F6F` 没执行**。

---

## 3. 谁会在之后清 bit16

### 3.1 全镜像 `and 0xFFFEFFFF` 扫描

字节模式 `fc e0|e1 ff ff fe ff` 共 **33 处**（0x6008C69D、0x6013582C、0x6021B3F5、0x6021BCC9、0x6021C43B、0x60284B95、0x602865D5/E8/FB、0x6028660E/21/34、0x602869CB、0x602EE11C、0x6046FC76、0x60473F21、0x60476F51、0x604AB6BB、0x604B84D8、0x604B859E…）。

其中作用于 **HSL `out+8`** 的只有 **`0x604BA4DA`**，在函数 `0x604B9F51`（1,386 B）体内：

```
604BA4C8: f8 1c 48        mov d3,(72,a0)
604BA4CB: 20 08           add 0x8,a0
604BA4CD: 70              mov (a0),d0
604BA4CE: fc e0 ff fe ff ff  and 0xfffffeff,d0   ; 清 bit8
604BA4D4: 60              mov d0,(a0)
604BA4D5: fa e4 00 10     or 0x1000,d0           ; 置 bit12
604BA4D9: 60              mov d0,(a0)
604BA4DA: fc e0 ff ff fe ff  and 0xfffeffff,d0   ; 清 bit16
604BA4E0: 60              mov d0,(a0)
604BA4E1: fc e4 00 00 f0 00  or 0xf00000,d0      ; 置 bit20..23
604BA4E7: 60              mov d0,(a0)
604BA4E8: df f0 4c        ret [d2,d3,a2,a3],0x4c
```

### 3.2 进入方式与帧序位置

- `0x604B9F51` 入口**无直接 call 调用者**（全镜像 call/jmp 目标扫描为 0）⇒ 经函数指针/跳转表进入，或该入口只是线性布局的函数头。
- 实际被调用的是其中段 **`0x604B9F53`**：唯一调用点 `0x604BA8B2`（完整 builder `0x604BA83F` 的 **B 组**），紧接着 `0x604BA8B8` 调 thunk `0x604BA4EB` → 置 bit16 ⇒ **ART 档是“先清后置”，同一帧内完成**。
- 标准档（`0x604BA774`）的调用清单（全部 12 个目标：`0x604B67B6`、`0x604B6ACD`、`0x604B85AF`、`0x604B50FF`、`0x604B7AE5`、`0x604B79DE`、`0x604B8E61`、`0x604B9738`、`0x604B9EAF`、`0x604B9F6F`、`0x604BA609`、`0x604BA75E`，加 d0==0 支的 `0x604B7AFF`、`0x604B8E7A`、`0x604B974D`、`0x604B9EBF`、`0x604B9F81`、`0x604BA622`、`0x604B79EB`）**不含 `0x604B9F51`/`0x604B9F53`**。

### 3.3 其它写 `*(out+8)` 的点

`mov (12,aN),aM` + `add 0x8`/`mov 0x8` 的 out+8 指针计算全镜像 64 处；其中真正 **store** 的只有：

| 站点 | 动作 | 是否清 bit16 |
|---|---|---|
| `0x604B9F6F` | `or 0x10000` | 置 |
| `0x604B9738` | `mov d0,(964,a0)`（mask=0）+ `and 0xffffffef` | 否（只清 bit4） |
| `0x604BA4C8` 段 | `and 0xfffeffff` | 是（仅 ART B 组会走到） |

`0x604B858D` 只是**读** out+8（`mov (a0),d0; inc4 a1`），不写。

---

## 4. falsifier（可直接执行的判据）

| 编号 | 判据 | 推翻什么 |
|---|---|---|
| F1 | 标准档帧内 `*(out+8)` bit16 == 1 | 推翻“没执行” |
| F2 | 断点 `0x604B9F77`（OR 之后）在标准档被命中 | 推翻“没执行” |
| F3 | 断点 `0x604BA7EF` 被命中且 `0x604B50FF` 返回 1 | 说明标准档谓词为真，需重判 |
| F4 | 读出标准档 `ctx+0x42F ∈ {1,2,3}` 且 `ctx+0x0C ∈ {0xA200,0xA600}` | 条件链假设错误 |
| F5 | 标准档 `0x604B9F53`（清 bit16 段）被命中且晚于 `0x604B9F6F` | 改为“执行后被清” |

推荐探针（与 t139 的 P1 对齐）：`0x604B974D` 入口记录 `ctx+0x0C`、`ctx+0x42F`、`ctx+0x3C0`；`0x604B9F77` 前后读 `*(out+8)`；`0x604789D3` 读 dirty 字。全部只读。

---

## 5. 复现

```bash
cd /g/em10fw
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import mn10300_dis as mn
data=open('analysis/00_0100_40300020.decoded.bin','rb').read(); BASE=0x60021020
dec=mn.Decoder()
for a,n in ((0x604BA7C0,14),(0x604B50FF,12),(0x604B9F6F,8),(0x604BA4C8,12)):
    off=a-BASE
    for _ in range(n):
        r=dec.match(data,off,a)
        if not r: break
        nb,m,ops,_=r
        print(f'{a:08X}: {data[off:off+nb].hex(" "):<22} {m} {ops}')
        off+=nb; a+=nb
PY
```

xref 扫描：对全部 `code_ranges` 线性解码 `call/calls/jmp` 的立即目标，统计 `0x604B9F6F`（4+1 thunk）、`0x604B9738`（4）、`0x604B9F51`（0 直接）。

---

## 6. 未闭合项

- U1：`settings+0x162F` 的菜单语义（哪个 Color Creator 选项写 1/2/3）——写者 `0x6053D6E1`/`0x6053EBDC` 上游是设置解析，未逐层追。
- U2：`0x604B9F51` 的函数入口是否真被跳转表使用（当前只有中段 `0x604B9F53` 被显式调用）；不影响本判定。
- U3：`ctx+0x0C` 的全部写者（已知 `0xF005`/`0xF00D`/`0xA200`/`0xA600` 族），标准档取值以关闭检查为间接证据。
- U4：ART 档“先清后置”是否每帧都跑（取决于 B 组进入频率），未测。

---

## 7. 一句话

`0x604B9F6F` 不是“被清掉”，而是**根本没被调用**：它的门是 `0x604B50FF()` 的 `ctx+0x42F∈{1,2,3} ∧ ctx+0x0C∈{0xA200,0xA600}`，标准拍摄帧两项都不满足，程序在 `0x604BA7C8` 就跳去了 HSL 支。
