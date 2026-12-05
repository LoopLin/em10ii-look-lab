# 定性 `0x604AB437`：族 0（V/N/M/P 影像风格族）的 HSL 记录/mask 写入者（不是巧合）

- 任务：t184（resolver）。只读静态；**不构建、不写卡、不刷机**。
- 结论先行：**它是族 0（V/N/M/P 影像风格族，`ctx+0x10==0`）的 HSL 记录/mask 写入者**，不是同偏移巧合；但它只写 **mask 低 12 位** 与 **12 条记录的第 15 位（enable）**，**不写记录数据、不置 dirty（bit3/16）、不调 consumer/uploader**。
- 证据标签：**静态已证** / **静态推断**。

---

## 1. 调用链（逐字节）

```text
0x6046EAAA  (370 B，0 直接 call ⇒ 经函数指针进入；art-hsl.md 记“族 0”管线)
6046EAAA: cf f0            movm [d2,d3,a2,a3],(SP)
6046EAAC: f8 fe f8         add 0xf8,SP
6046EAAF: 93               mov a0,a3
6046EAB0: 7f               mov (a3),d3        ; d3 = *(arg) = obj
...
6046EC10: f1 ec            mov d3,a0          ; a0 = obj
6046EC12: dd b5 c5 03 00 f0 d8  call 0x604AB1C7,[d2,d3,a2,a3],0xd8
```

```text
0x604AB1C7 (applier，帧 0xD8)
604AB1C7: 43 04            mov a0,(4,SP)      ; 保存 obj
604AB1C9: f8 20 04         mov (4,a0),a0      ; ctx = *(obj+4)
604AB1CC: f8 40 10         movbu (16,a0),d0   ; ctx+0x10（模式桶）
604AB1CF: a0 00            cmp 0x0,d0
604AB1D1: c8 05            beq 0x604AB1D6     ; **ctx+0x10 != 0 → 直接返回**
604AB1D3: df f0 d8         ret [d2,d3,a2,a3],0xd8
604AB1D6: 5c 04            mov (4,SP),a0      ; obj
604AB1D8: f8 00 30         mov (48,a0),d0     ; obj+0x30 = 模式/参数集码
604AB1DB: fc c8 6d 00 01 01  cmp 0x101006d,d0
604AB1E1: c8 2e            beq 0x604AB20F
604AB1E3: fc c8 6d 00 02 01  cmp 0x102006d,d0
604AB1E9: c8 26            beq 0x604AB20F
604AB1EB: fc c8 7a 00 01 01  cmp 0x101007a,d0
604AB1F1: c9 05            bne 0x604AB1F6
604AB1F3: cc 44 02         jmp 0x604AB437
604AB1F6: fc c8 7a 00 02 01  cmp 0x102007a,d0
604AB1FC: c9 05            bne 0x604AB201
604AB1FE: cc 39 02         jmp 0x604AB437
```

⇒ 三个 `jmp 0x604AB437`（`0x604AB1F3/FE/209`）对应 `obj+0x30 ∈ {0x101007A, 0x102007A, 0x103007A}`；**前置条件是 `ctx+0x10==0`（族 0（V/N/M/P 影像风格族））**。

---

## 2. `0x604AB437` 做什么

```text
604AB437: 5c 04            mov (4,SP),a0
604AB439: f8 20 04         mov (4,a0),a0        ; ctx
604AB43C: fa 40 34 04      movbu (1076,a0),d0   ; idx = ctx+0x434（settings +0x1639）
604AB440: 5c 04            mov (4,SP),a0        ; obj
604AB442: f8 04 30         mov (48,a0),d1       ; d1 = obj+0x30
604AB445/44D: cmp 0x102007a / 0x103007a
604AB457: mov 0x605ed6e0,a0; movhu (d0,a0),d2   ; 分支表 A（0x102007A）
604AB469: mov 0x605ed728,a0; movhu (d0,a0),d2   ; 分支表 B（0x103007A）
604AB47B: mov 0x605ed674,a0; movhu (d0,a0),d2   ; 默认表
604AB485: mov 0x605ed698,a0; movhu (d0,a0),d3
604AB48D: mov 0x605ed6bc,a0; movhu (d0,a0),d1   ; d1 &= 0xfff
604AB495: 5f 04            mov (4,SP),a3
604AB49B: 23 0c            add 0xc,a3           ; a3 = obj+0xC
604AB49D: f0 03            mov (a3),a0
604AB49F: f0 07            mov (a3),a1          ; **a0 == a1 = *(obj+0xC) = out**
604AB4A1: fa 00 c4 03      mov (964,a0),d0      ; out+0x3C4（mask）
604AB4A6: and 0xfffff000,d0                     ; 清低 12 位
604AB4AC: or DmDn                                ; 或上表值低 12 位
604AB4AE: fa 15 c4 03      mov d1,(964,a1)      ; **写回 mask**
```

随后 12 次同样的读改写，偏移 **0x2A4 / 0x2BC / 0x2D4 / 0x2EC / 0x304 / 0x31C / 0x334 / 0x34C / 0x364 / 0x37C / 0x394 / 0x3AC**（步长 **0x18 = 24**）：

```text
604AB4B6: fa 00 a4 02      mov (676,a0),d0      ; 记录 i 的第 0 个字
604AB4BA: and 0x7fff,d2
604AB4BE: mov 0x8000,d1
604AB4C1: f2 04            and d1,d0            ; 只留 bit15
604AB4C3: f2 18            or DmDn
604AB4C5: fa 11 a4 02      mov d0,(676,a1)      ; **置 bit15**
```

- **偏移族与 HSL 记录完全一致**：`0x2A4 + 0x18*i`（12 条）与 `0x3C4`（mask）——这是 HSL out 的布局（t122/H1 已证）。
- **基址相同**：`a0` 与 `a1` 都是从同一个 `*(a3)` 读的 ⇒ 读改写同一个对象，不是“拷到另一个结构”。
- 表：默认 `0x605ED674/698/6BC`；`0x102007A` → `0x605ED6E0/704`；`0x103007A` → `0x605ED728/74C`。索引是 `ctx+0x434`（settings `+0x1639`，1 字节）。

---

## 3. 它是不是“族 0 帧的隐藏消费者”？

| 问题 | 答案 | 依据 |
|---|---|---|
| 基址是 HSL out（`*(obj+0xC)`）？ | **是** | `0x604AB49B add 0xc,a3` → `mov (a3),a0/a1` |
| 会在族 0 帧运行？ | **会**（前提 `ctx+0x10==0` 且 `obj+0x30∈{0x101007A,0x102007A,0x103007A}`） | `0x604AB1CC/1D1` 门 + `0x604AB1DB..1FE` 分派 |
| 写记录数据？ | **不写**（只写每条第 0 个字的 bit15） | §2 |
| 写 mask？ | **写**（低 12 位，来自表 `&0xFFF`） | `0x604AB4A6/AC/AE` |
| 置 dirty（bit3/bit16）？ | **不置** | 全函数无 `or 0x8/0x10000` 于 `out+8` |
| 调 consumer/uploader？ | **不调** | 全函数无 call（纯算术 + 表读） |

**定性**：这是 **V/N/M/P 影像风格族路径上的 HSL“记录使能与 mask”写入者**（不是数据消费者）；它解释了“HSL 引擎不只给 CC/ART”——族 0 帧确实写 mask 和每条记录的 enable 位，只是不写系数、不置脏位。

---

## 4. 对既有结论的修订

- t168 的“族 0 帧 mask=0”**需要限定**：publisher A 不是唯一 mask 写者；`0x604AB4AE` 会在族 0（V/N/M/P 影像风格族）把 mask 低 12 位写成本次表值（默认表 idx=0 → `0x2C71 & 0xFFF = 0xC71 ≠ 0`）。
- 但 **“V/N/M/P 影像风格四槽 HSL 不生效”仍成立**：`dirty` 的 bit3/bit16 无写者（t139/t168），uploader 门 `*(out+0x41C)!=0` 也没有标准写入者；mask≠0 只让 consumer 的条件块更“有内容”，不会触发上传。
- 下一步最小读数（沿用 H1 钩，不新增钩点）：在族 0 帧读 `obj+0x30`、`ctx+0x434`、`out+0x3C4`、`out+0x2A4/0x2B2/…` 的 bit15；若 mask 低 12 位 ≠0 且 12 条 bit15 全 1，则本函数在真机族 0 帧确实运行（判据可写进 P0 模板的 `M=`/`D=` 字段）。

---

## 5. 还需要什么（最小）

1. **一次族 0 帧读数**（P0 现有 H1 钩即可，不需新补丁）：`out+0x3C4` 与 12 条记录的 bit15、`ctx+0x10`、`obj+0x30`。
2. **确认 `ctx+0x10==0` 时 0x6046EAAA 会被调用**：静态上 `0x6046EAAA` 0 直接 call（函数指针），调用者应由 `ctx+0x10` 分派表 `0x605D10FC` 提供；这一跳需要 1 条探针（在 0x6046EAAA 入口记 `ctx+0x10`）。
3. 若要判“族 0 帧是否还有别的 HSL 写者”：把本次方法与 t183 的 xref 表叠加，重点看 `0x604AB5xx` 一带（同族 applier）。

---

## 6. 复现

```bash
cd /g/em10fw
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import mn10300_dis as mn
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020; dec=mn.Decoder()
for start,n in ((0x6046EAAA,20),(0x604AB1C7,10),(0x604AB437,40)):
    a=start; off=a-B
    for _ in range(n):
        r=dec.match(d,off,a)
        if not r: break
        nb,m,o,_=r; print(f'{a:08X}: {m} {o}'); off+=nb; a+=nb
PY
```

---

## 7. 一句话

`0x604AB437` 是**族 0（V/N/M/P 影像风格族，`ctx+0x10==0`）的 HSL 记录/mask 写入者**：按 `obj+0x30` 的模式码选表、按 `ctx+0x434` 取值，写 `out+0x3C4` 低 12 位并给 12 条记录置 bit15（enable）；它不写系数、不置 dirty、不调 consumer/uploader —— 所以“HSL 只给 CC/ART”要修正为“**HSL 的 enable/mask V/N/M/P 影像风格也写，但数据与上传只在 CC/ART**”。
