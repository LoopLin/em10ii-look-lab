# HSL-FALLBACK1-AUDIT — 备选 1（look 对象 O+0x10 / ds 表）交叉核对

状态：只读静态复核；未构建 BIN、未写卡、未刷机。审计对象：

- `docs/color/HSL-FALLBACK1-OBJECT.md`（t233，209 行 / 13,144 B）
- `docs/color/HSL-FALLBACK1-OBJECT-INDEP.md`（t234，181 行 / 12,076 B）

结论：**NEEDS_REVISION**。H1 的 `O+0x10` 指针、publisher A 从 `ds+0` 读、mask 在 `ds+0xBD0` 这几条字节成立；但 t233 与 t234 对“哪个对象是 O / 哪个对象是 X”没有收敛，t233 的 `0x6048325C` 返回 `*(X+0x3938+idx)` 与字节不符，`ctx+0x3C0` 的对象同一性因此仍是**静态推断**，不是 t233 所写的“静态已证”。备选 1 的写指针真机探针也**不具备可构建条件**。

---

## 0. 先给对象模型（本报告采用）

字节上至少有两个不同对象，不能都叫 O：

| 符号 | 定义（本报告） | `+0x10` | 证据 |
| :-- | :-- | :-- | :-- |
| **X** | `0x60482F13` 里 `malloc(0x3950)` 返回的对象；`a3` = malloc 结果，ctor 返回 `a3` | **内联 Settings 0x150 B**，`memset(X+0x10,0,0x150)`；`0x6048327A` 把 `&X+0x10` 当 Settings | `0x60482F14 mov 0x3950,d0` → `call 0x600233df` → `0x60482F1E mov a0,a3`；`0x60482F37 90 10 / f1 7c`；`0x6048327C/7E` |
| **O** | H1 处 `O = *(ctx+0x3C0)`；H1 随后 `a0 = *(O+0x10)` | **指针**，指向 publisher A 的 ds 表 | `0x604B9751/56`；`0x604B976A f8 20 10`；publisher A `0x604B922D` |
| **ds** | `O+0x10` 指向的 3028 B 表；12×28 记录在 `ds+0`，mask 在 `ds+0xBD0` | — | `0x604B935A movbu (3026,a0)`；`0x604B9770 movhu (3024,a1)` |

t233 把 X 叫作 X、把 H1 对象叫作 O；t234 把 X 叫作 O，并由此得出“O+0x10 是内联 Settings”。**t234 的“O+0x10 内联”对 X 成立，对 H1 的 O 不成立**；这是命名/对象混淆，不是同一对象同时有两种 `+0x10`。

---

## 1. 字节复核（独立，不只看结论）

### 1.1 X 的 ctor：`a3` 是 malloc 结果，不是 H1 的 O

```
60482F13 92             mov  a0,a2          ; 源/参数
60482F14 2C 50 39       mov  0x3950,d0      ; 分配 14,672 B
60482F17 DD C8 04 BA FF 00 04  call 0x600233df
60482F1E 93             mov  a0,a3          ; a3 = 新对象 X
60482F1F BF 00          cmp  0x0,a3
60482F21 C9 06          bne  0x60482F27
60482F23 00             clr  d0
60482F24 DF B0 10       ret  [d2,a2,a3],0x10
60482F27 8A 04          mov  0x4,d2
...
60482F37 90 10          mov  0x10,a0
60482F39 F1 7C          add  a3,a0          ; a0 = X+0x10
60482F3B 2D 50 01       mov  0x150,d1
60482F3E DD 59 EE B7 E6 A0 08  call memset
...
60482FF9 F1 DC          mov  a3,d0          ; 返回 X
60482FFB DF B0 10       ret  [d2,a2,a3],0x10
60482FFE F1 E0 / 20 10  mov d0,a0; add 0x10,a0; retf
```

⇒ `0x60482F37` 的 `a3` 是 **malloc(0x3950) 返回的 X**；`a3+0x10` 是 X 的内联 Settings。t234 把这个对象叫 O，才推出“O+0x10 内联”；t233 把它叫 X，是正确的命名。

### 1.2 H1：O+0x10 是 load，不是 `add 0x10`

```
604B974D 92             mov  a0,a2          ; a2 = obj（本报告称 X）
604B974E F8 2E 04       mov  (4,a2),a3      ; a3 = ctx = *(X+4)
604B9751 25 C0 03       mov  0x3c0,a1       ; imm16
604B9754 F1 7D          add  a3,a1          ; ctx+0x3C0
604B9756 71             mov  (a1),d0        ; O = *(ctx+0x3C0)
604B9757 A0 00          cmp  0x0,d0
604B9759 C8 2D          beq  0x604B9786      ; O==0 关闭支
...
604B9766 F0 01          mov  (a1),a0        ; a0 = O
604B9768 F0 05          mov  (a1),a1        ; a1 = O
604B976A F8 20 10       mov  (16,a0),a0     ; a0 = *(O+0x10) = ds
604B976D F8 25 10       mov  (16,a1),a1     ; a1 = ds
604B9770 FA 61 D0 0B    movhu (3024,a1),d0  ; mask = u16[ds+0xBD0]
604B9774 F8 26 0C       mov  (12,a2),a1     ; a1 = out
604B9777 CD B6 FA F0 50 call 0x604B922D
```

H1 的 `O` 是 `*(ctx+0x3C0)`，不是 `a2`/X。`O+0x10` 是 **load**（`f8 20 10`），所以“H1 把 O+0x10 当指针”静态成立；t233 这一条正确。

### 1.3 publisher A：源 `ds+0`，目的 `out+0x2A4`，mask `ds+0xBD0`

```
604B922D 43 30          mov  a0,(48,SP)     ; a0 = ds
604B922F F8 93 38       movhu d0,(56,SP)    ; mask
604B9232 F1 D4          mov  a1,d0
604B9234 FA C0 A4 02    add  0x2a4,d0       ; d0 = out+0x2A4
...
604B9355 5C 30          mov  (48,SP),a0     ; a0 = ds
604B935A FA 44 D2 0B    movbu (3026,a0),d1  ; ds+0xBD2
```

`ds` 的 12×28 记录在 `+0`，不是 `ds+0x2A4`；`out+0x2A4` 是目的。**t233 的“12×24 在 out+0x2A4、源 ds+0”成立；t234 的“O+0x10 内联”只适用于 X。**

### 1.4 关键失败：`0x6048325C` 没有 `+idx`

```
6048325C 25 4C 39       mov  0x394c,a1      ; refcount 偏移
6048325F F1 71          add  a0,a1
60483261 F0 61          movhu (a1),d0
60483263 40             inc  d0
60483264 F0 71          movhu d0,(a1)      ; refcount++
60483266 FA 20 38 39    mov  (14648,a0),a0  ; 固定 +0x3938，不是 +0x3938+idx
6048326A DE 00 00       retf [],0x0
```

`0x60498D8A` 的调用：

```
60498D8F 93             mov  a0,a3          ; a3 = X
60498D90 26 6C 14       mov  0x146c,a2
60498D93 F1 7E          add  a3,a2          ; a2 = X+0x146C
60498D95 72             mov  (a2),d0        ; d0 = *(X+0x146C)
60498D96 A0 00          cmp  0x0,d0
60498D98 C8 0D          beq  0x60498DA5
60498D9A DD 07 A4 FE FF 00 04  call 0x604831A1 ; mov d0,a0; call 0x6048325C
60498DA1 FA 33 14 34    mov  a0,(13332,a3)  ; X+0x3414 = retain 返回
```

`0x604831A1` 是 `mov d0,a0; call 0x6048325C; ret`。所以 `0x6048325C` 的 `a0` 是 `*(X+0x146C)` 这个 **handle**，不是 X 本身；函数返回的是 `*(handle+0x3938)`。**idx 从未进入这条链**；`+idx` 是 t233 把“分配槽 0x668+idx*0x1058”与“固定指针槽 0x3938”混在一起了。

`X+0x146C` 的直接引用只有两处（`0x60498D90`、`0x6049A20A`），都是读；`field_access --offset 0x146C` 报 0 writers / 1 reader。**没有找到把 X 写进 X+0x146C 的指令**；若该字段为 0，`0x60498D9A` 的 retain 分支根本不走，`X+0x3414` 不为“本次 retain 结果”。因此 t233 的“静态已证同一对象”不成立，只能算条件推断（条件：`*(X+0x146C)` 是一个对象且其 `+0x3938` 等于安装器写入的 look 对象）。

### 1.5 `X+0x3414` 有 9 个写者，ctx+0x3C0 的同一性需要顺序证明

`field_access --offset 0x3414`：

```
9 writers, 1 reader
write 0: 0x60485D9D, 0x60498DBA, 0x6049A254, 0x6049A5DE, 0x6049AE3C
write retain: 0x60498DA1, 0x6049A21B, 0x6049A5BB, 0x6049AA59
read: 0x60486F99  (mov (13332,a0),a0)
```

`0x60486F63` 的 ctx 构建：

```
60486F99 FA 20 14 34    mov  (13332,a0),a0  ; *(X+0x3414)
60486F9E FA 32 C0 03    mov  a0,(960,a2)    ; ctx+0x3C0 = *(X+0x3414)
```

t233 只写了“前提 `*(X+0x146C)!=0`”，没有排除 5 个清零写者在 retain 之后、`0x60486F99` 之前插入；t234 至少列出了 9 个写者，承认静态推断。两者没有收敛。`ctx+0x3C0` 的直接写者是 `0x60486F9E`，但 `+0x3C0` 是通用偏移，`field_access` 会混入大量其他结构；本报告不据此声称“唯一写者”。

---

## 2. t233 vs t234 收敛表

| 议题 | t233（resolver） | t234（structs） | 字节判定 |
| :-- | :-- | :-- | :-- |
| `0x393C` | X 相对（`X+0x393C`） | imm16，非绝对；地址 `X+0x393C` | 收敛：都是 `X+0x393C`；不要把 imm16 当绝对地址 |
| `0x60483227` | 写 `X+0x3938`（14648 十进制） | 写 `X+0x3938` | 收敛 |
| H1 `O+0x10` | 指针，H1 load | 内联 Settings 0x150 B | **冲突**；实际：H1 的 O 是 look 对象，指针；t234 的 X 才是内联。对象名未统一 |
| `ctx+0x3C0` 同一性 | 静态已证 `*(X+0x3938+idx)` | 静态推断 `*(X+0x3414)`（9 写者） | **冲突**；`0x6048325C` 固定 +0x3938、无 idx；t233 的 +idx 不成立，只能条件推断 |
| `0x6048325C` | 返回 `*(X+0x3938+idx)` | 返回 `*(a0+0x3938)` | **冲突**；字节支持 t234 的固定形式；idx 来源没有证明 |
| publisher A 源 | `ds+0` | `ds+0`（并承认 `ds+0x2A4` 不是源） | 收敛 |
| mask | `ds+0xBD0` | `ds+0xBD0` | 收敛 |
| `O+0x2B4/0xBE0` 直接写 | 内联假设下才成立，已否 | 内联可行 | **不收敛**；H1 的 O 指针路径不经过这两个内联偏移 |

---

## 3. 哪些是静态已证 / 哪些必须真机

| 项 | 等级 |
| :-- | :-- |
| H1 `O+0x10` 是 load，publisher A 源 `ds+0`、目的 `out+0x2A4`、mask `ds+0xBD0` | 静态已证（字节） |
| X 的 ctor `malloc(0x3950)`、`X+0x10` 内联 Settings 0x150 | 静态已证（字节） |
| `X+0x3938` 固定安装指针、`X+0x393C/+0x3940` 清零 | 静态已证（字节） |
| `ctx+0x3C0 = *(X+0x3414)` 的单条写点 | 静态已证（字节） |
| `ctx+0x3C0` 与安装 look 对象同一 | **静态推断**；依赖 `*(X+0x146C)` handle 与 `X+0x3414` 未被第三方改写 |
| `O+0x10` 的写者 | **未证**；全镜像未命中；可能经寄存器/表驱动 |
| `O+0x10` 指向 flash 表还是 RAM 副本 | **未证**；必须真机读值 |
| `*(X+0x146C)` 是否为 X（或哪个对象） | **未证**；只有读点，无直接写者 |
| 五门/model_gate | **设计证据**，不能替代上述静态/真机证据 |

---

## 4. 如果真机失败，最可能错在哪（3 条 falsifier）

1. **handle 不是 X**：若 `*(X+0x146C)` 不是 X（或它的 `+0x3938` 不等于安装器写入的 look 对象），`0x6048325C` 返回的就不是 `*(X+0x3938)`，`ctx+0x3C0` 不是安装对象。真机同时抓 `X`、`*(X+0x146C)`、`*(X+0x3938)`、`ctx+0x3C0`，四值不等即推翻 t233 的“同一对象”。
2. **`X+0x3414` 被第三方覆盖**：若 `0x60498DA1` retain 之后、`0x60486F99` 读取之前，任一清零写者（`0x60485D9D/0x60498DBA/0x6049A254/0x6049A5DE/0x6049AE3C`）插入，则 `ctx+0x3C0` 变成 0/旧值。抓写点顺序或看 `ctx+0x3C0` 是否为 0 即可证伪。
3. **`O+0x10` 不是有效 ds 指针**：若 H1 的 `O` 实际等于 X（即 `ctx+0x3C0` 指回 X），`O+0x10` 是内联 Settings 的头 4 字节，不是 ds；或 `*(O+0x10)` 不指向 3028 B 表（`ds+0xBD0` mask 读不到真表/平表值 `0x0000/0x07DF`），则 H1→publisher A 的 ds 路径不成立。真机读 `O`、`O+0x10`、`*(O+0x10)+0xBD0`，并与 `X` 比较即可。

补充 falsifier（不作为第四条主判据）：若 `ctx+0x3C0` 的写点不止 `0x60486F9E`，或 `0x60486F9E` 写的是参数 ctx（`O+0x2FB4`）而不是帧 ctx（`*(X+4)`），则 H1 读的 `ctx+0x3C0` 与这条链不是同一个 ctx。

---

## 5. 备选 1 的最小真机探针：尚未具备可构建条件

### 5.1 只读探针（可设计，但还没有设计）

最小只读点应在 H1 的 `0x604B976A` 之后、调用 publisher A 之前（`0x604B9777`），只读不写：

- `X = a2`（H1 入口的 obj）、`ctx = *(X+4)`、`O = *(ctx+0x3C0)`、`ds = *(O+0x10)`；
- `handle = *(X+0x146C)`、`slot = *(X+0x3938)`、`ctxC0`；
- `mask = u16[ds+0xBD0]`；
- 输出 `X/O/handle/slot/ctx/ctxC0/ds/mask`，不写 out、不读 SD、不写卡。

这能一次判掉上节 F1/F3；但它仍需要：3 B H1 窗口的 patch/恢复、boot gate（O 段内/对齐、ds 段内/对齐）、代码岛/allow、model/verify、以及“失败不 deref”的桩。当前没有这些设计。

### 5.2 写指针探针（方向清楚，但不能构建）

若只读确认 `O != X` 且 `O+0x10` 是指向 ds 的指针，才可在 H1 前把 `*(O+0x10)` 改成自备表。缺项：

1. **写者/落点**：O+0x10 的自然写者未定位；只能改 H1 前后的 load 结果或直接写对象字段，需明确改哪条、改后如何恢复。
2. **自备表**：3028 B 表放哪（RAM 副本还是 flash 常量）、12×28 + 十 bank + mask 的内容从哪来、是否只读。
3. **boot 安全**：O/ds 的段内、对齐、末端上界门；失败只写哨兵、不 deref。
4. **代码/数据岛**：H1 3 B 窗口的 patch 编码、桩大小、与 P02B/P02B_W/P40b/LOOK 等 allow 区间不重叠。
5. **证据链**：model、allow、caps、libsim/om-emu 计划、只读/写回滚；五门不能替代真机确认。
6. **授权**：真机探针需要上卡/刷机授权；当前没有。

**结论：只读探针有明确设计方向但未形成可构建包；写指针探针连落点/自备表/门都未定，不能构建。** t233/t234 只有文档，没有 BIN/model/allow，不满足“可构建条件”。

---

## 6. 复现命令（本报告实际跑过）

```bash
# 1) 看 ctor：a3 = malloc(0x3950) 结果，X+0x10 内联 Settings
python - <<'PY'
import sys; sys.path.insert(0,'tools'); import mn10300_dis as M
D=open('analysis/00_0100_40300020.decoded.bin','rb').read(); BASE=0x60021020
dec=M.Decoder()
for a,n in [(0x60482F13,30),(0x604B974D,13),(0x6048325C,10),(0x60498D8A,14),(0x60486F63,14)]:
    off=a-BASE
    for _ in range(n):
        nb,m,ops,r=dec.match(D,off,a); print(f'{a:08X} {D[off:off+nb].hex(" ")} {m} {ops}'); off+=nb; a+=nb
PY

# 2) 字段写者
python tools/field_access.py --offset 0x3414
python tools/field_access.py --offset 0x3938
python tools/field_access.py --offset 0x146C

# 3) 立即数/固定偏移扫描
python - <<'PY'
from pathlib import Path
D=Path('analysis/00_0100_40300020.decoded.bin').read_bytes(); BASE=0x60021020
for h in ('266c14','fa331434','fa32c003'):
    p=bytes.fromhex(h); hits=[]; i=0
    while True:
        j=D.find(p,i)
        if j<0: break
        hits.append(hex(BASE+j)); i=j+1
    print(h, len(hits), hits[:20])
PY
```

实测要点：

- `0x6048325C` 的指令是 `FA 20 38 39`，固定 `+0x3938`；没有 `+idx`。
- `0x60498D90` 是 `26 6C 14`，`*(X+0x146C)`；`0x6049A20A` 同形。
- `X+0x3414`：9 writers / 1 reader（5 个清零、4 个 retain 结果）。
- `0x60482F13`：`malloc(0x3950)` → `a3`；`0x60482F37` 清 `X+0x10`。
- `0x604B976A`：`F8 20 10`；`0x604B935A`：`FA 44 D2 0B`。

---

## 7. 判定

**NEEDS_REVISION**，不是 PASS。

必须修的收敛项：

- t233：删除 `0x6048325C` 的 `+idx`；改成 `*(handle+0x3938)`，并证明 `handle=*(X+0x146C)` 是 X/哪个对象；`ctx+0x3C0` 从“静态已证”降为条件推断，或补 `X+0x3414` 的写序证明。
- t234：把“O+0x10 内联 Settings”限定为 **X**，撤回对 H1 的 O 的适用；明确 X/O 两个符号。
- 两边统一对象模型；不把五门/model_gate 作为最终证据。
- 备选 1 写指针探针在对象同一性、`O+0x10` 写者、自备表、boot gate、岛/allow/model 未补齐前，不构建、不上卡。

未写卡、未刷机、未改固件；本报告只在 `docs/color/HSL-FALLBACK1-AUDIT.md`。
