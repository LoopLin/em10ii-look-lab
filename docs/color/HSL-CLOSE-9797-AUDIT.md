# HSL standard close 0x604B9797 — S0I injection audit

状态：**PASS（限 consumer 路径）/ 非 ISP 发布点**  
日期：2026-11-29  
范围：只读审计 `0x604B9797`（标准 V/N/P 的 close call 5 B）能否作为 S0I 的唯一落点。  
未构建、未写卡、未刷机；没有修改 `build/` 或固件。

结论先说：

- `0x604B9797` 是精确的 5 B `CD A1 FF 00 00`（`call 0x604B9738,[],0x0`）。
- 29 个 code 段、3,670,206 条指令、627,669 条控制流里，**没有**任何 branch/jmp/call 以 `0x604B9796/0x604B9797/0x604B9798/0x604B979C` 为目标；`0x9797` 只由 `0x9794 bne` 的 fallthrough（等号支）到达。
- `0x9796` 的 1 B `98 mov a2,a0` 会先执行；进桩时 `a0=P`、`a2=P`，close 的 `a0` 参数正确，close 无调用帧；stock 的返回点是 `0x979C`。
- close 在 `0x604B9738` 只做 `out=*(P+0xC)`、清 `out+0x3C4`、清 `out+8` bit4，然后 `retf [],0x0`；它不写 288 B 表，也不写 mask。桩在 close 返回后写表/mask，再 `jmp 0x979C`，结构上成立。
- consumer `0x6047911E` 只看 `out+0x3C4 != 0`，非零时把 `out+0x2A4..0x3C3` 的 0x120 B 复制到 `dst+0x2D8`；**该复制不需要 bit4/bit16**。
- `0x07DF` 是平表 `0x605F0798+0xBD0` 的真实 mask；`0x00C3`/`0x03CF` 是 ART 表的真实 mask；consumer 只判非零，最稳是选与表内容匹配的那个，平表用 `0x07DF`。
- 但 S0I 若想走 **ISP uploader**，close 支没有十 bank 指针，也没有 bit16；只写 mask 不会让 `0x60479960` 上传；若强置 bit16 而不铺十指针，uploader 有取 0 指针的风险。因此本结论只覆盖 consumer 288 B 拷贝，不覆盖 ISP 上传。

## 1. 指令字节与入口唯一性

```text
604B978E  FC C8 0D F0 00 00   cmp 0xf00d,d0
604B9794  C9 18               bne 0x604B97AC      ; 非 0xF00D 走 B/无 B 支
604B9796  98                  mov a2,a0           ; 1 B，先执行
604B9797  CD A1 FF 00 00      call 0x604B9738,[],0x0  ; 5 B，S0I 钩点
604B979C  22 34               add 0x34,a2         ; stock 返回点
```

- 精确字节：`0x604B9797 = CD A1 FF 00 00`（5 B），目标 `0x604B9738`，调用帧 `[]`、参数 0。
- `0x604B9796` 是 1 B `98`；`0x604B9797` 的 5 B 不覆盖它。钩点替换 call，不改 `mov a2,a0`。
- 独立扫描（29 个 code 段，`docs/map/segments.json`）：
  - 3,670,206 条指令，627,669 条 branch/jmp/call；
  - 以 `0x604B9796`/`0x604B9797`/`0x604B9798`/`0x604B979C` 为目标的：**0 条**；
  - 因此 `0x9797` 不是任何跳转/分支目标；只有 `0x9794 bne` 不成立时的 fallthrough 到达。
- `0x979C` 也不是 branch 目标，只有 `0x9797 call` 的返回路径；桩 `jmp 0x979C` 不会与其它入口冲突。
- close `0x604B9738` 本身还有第二个 caller `0x604BA7E1`（`cd 57 ef 00 00`）。本钩只覆盖标准 F00D 支，不覆盖第二个 caller；若希望“所有 close 调用”都生效，`0x9797` 不是唯一。

证据等级：**静态已证**（字节/反汇编/全 code 段扫描）。

## 2. `0x9796` 与 close 的 ABI

H1 进入 fallback 时：

```text
604B974D  92             mov a0,a2       ; P
604B974E  F8 2E 04       mov (4,a2),a3   ; ctx
604B9751  25 C0 03       mov 0x3c0,a1
604B9754  F1 7D          add a3,a1
604B9756  71             mov (a1),d0     ; O
604B9757  A0 00          cmp 0x0,d0
604B9759  C8 2D          beq 0x604B9786  ; O==0 -> fallback
...
604B9786  8A 0C          mov 0xc,d2
604B9788  F1 5E          add a3,d2
604B978A  F1 E8          mov d2,a0       ; a0=ctx+0xC
604B978C  F0 60          movhu (a0),d0   ; mode
604B978E  FC C8 0D F0 00 00  cmp 0xf00d,d0
604B9794  C9 18          bne 0x604B97AC
604B9796  98             mov a2,a0       ; a0=P
604B9797  CD A1 FF 00 00 call 0x604B9738,[],0x0
```

close：

```text
604B9738  F8 20 0C       mov (12,a0),a0   ; out = *(P+0xC)
604B973B  00             clr d0
604B973C  FA 10 C4 03    mov d0,(964,a0)  ; out+0x3C4 = 0
604B9740  20 08          add 0x8,a0       ; out+8
604B9742  70             mov (a0),d0
604B9743  FC E0 EF FF FF FF and 0xffffffef,d0 ; clear bit4
604B9749  60             mov d0,(a0)
604B974A  DE 00 00       retf [],0x0
```

- `0x9796` 的 `mov a2,a0` 确认先执行，进桩时 **a0=P**，不是 `O`、不是 `out`。
- close 的 `a0` 参数是 **P**；它从 `P+0xC` 取 `out`，不需要额外参数；调用帧是 `[]`、`0x0`，没有 0x78 帧。
- close 的 `retf [],0x0` 只弹出 call 压入的 4 B 返回地址；SP 在 call/retf 后回到调用前。
- stock 的返回点是 **0x604B979C**；桩若用 `call` 调 close，close 返回到桩内下一条，桩最后必须 `jmp 0x604B979C`，不能假设 close 会直接回到 0x979C。
- close 只清 `out+0x3C4` 和 `out+8` bit4；它**不写 288 B 表**。表/mask 必须由桩在 close 返回后补写。
- `0x604B974D` 是另一个函数（B 路径的发布入口），不是 close；不要把它和 `0x604B9738` 混为一谈。

证据等级：**静态已证**（字节/反汇编/调用点）。

## 3. 桩写表、mask 与 consumer

consumer `0x604790A2` 在 `0x6047911E`：

```text
6047911E  25 C4 03       mov 0x3c4,a1
60479121  F1 65          add d1,a1       ; out+0x3C4
60479123  71             mov (a1),d0
60479124  A0 00          cmp 0x0,d0
60479126  C8 1B          beq 0x60479141
60479128  26 D8 02       mov 0x2d8,a2
6047912B  F1 6E          add d3,a2       ; dst+0x2D8
6047912D  25 A4 02       mov 0x2a4,a1
60479130  F1 65          add d1,a1       ; out+0x2A4
60479132  24 F8 03       mov 0x3f8,a0
60479135  F1 6C          add d3,a0       ; dst+0x3F8
60479137  DB             setlb
60479138  79             mov (a1),d2
60479139  9B             mov a2,a3
6047913A  6B             mov d2,(a3)
6047913B  51             inc4 a1
6047913C  52             inc4 a2
6047913D  B2             cmp a0,a2
6047913E  D7             lls
```

- `d1` 是 `out`，`d3` 是 `dst`；`out+0x3C4 != 0` 时，从 `out+0x2A4` 复制 0x120 B（288 B）到 `dst+0x2D8`。
- 该分支只判 `out+0x3C4`；**没有** bit4/bit16 判断。
- mask 为 0 时走 `0x60479141`：只把 mask 写入 `dst+0x3F8`，不复制 288 B。
- 所以 S0I 必须在 close 清 mask 之后，把 **非零 mask** 写回 `out+0x3C4`；否则 consumer 不复制。
- 288 B 表的源必须另行给出。`0x605D6D20` 是 A11A 用过的 288 B 岛，但 stock 内容全 0；A11A 用 72×`0x7FFF7FFF` 只是 falsifier。不能把“全 0 岛”当成真实 HSL 表。若用平表 `0x605F0798`，它是 12×28 B 记录，不能直接当 12×24 B 成品拷贝；需要先转换。
- mask 候选（16 位，小端）：
  - `0x605F0798+0xBD0 = 0x605F1368`：`DF 07` ⇒ **0x07DF**（平表真实 mask）；
  - `0x605ED848+0xBD0 = 0x605EE418`：`CF 03` ⇒ **0x03CF**（ART 表）；
  - `0x605F7DE0+0xBD0 = 0x605F89B0`：`C3 00` ⇒ **0x00C3**（ART 表）；
  - 表头不是 mask；不要拿首 u32 当 mask。
- consumer 只判非零，三个值都能“复制”；但最稳是 **表内容匹配的 mask**：平表用 `0x07DF`，ART 表用 `0x03CF`/`0x00C3`。不要把 `0x07DF` 写到 ART 表上还声称语义一致。
- **bit4**：close 会清 `out+8` bit4；consumer 的 288 B 拷贝不读 bit4，S0I 不必恢复。publisher B 自己按 `ds+0xBD2` 置 bit4，属于 B 路径，不是本 S0I 必需。
- **bit16**：consumer 的 288 B 拷贝不读 bit16；ISP uploader `0x60479960` 才需要 `out+8` bit16 或 `ctx+0x64` bit2，并且还要十个 `out+0x1434..0x1458` 指针。close 支没有这些指针；**只写 mask/表、不写 bit16/十指针** 是 consumer-only 的正确边界。若强置 bit16 而不铺十指针，uploader 可能取 0 指针（历史 t200/A11D 已见 0x90000000/0 取数 fault 风险）。

证据等级：consumer 复制路径 **静态已证**；表源/时序 **静态推断/未证**。

## 4. 栈与寄存器

推荐桩的骨架（伪汇编，5 B 钩在 `0x604B9797`）：

```text
; entry: a0=P, a2=P, SP=S, 已执行 0x9796
save d0/d1/d2/d3/a0/a1/a2/a3 on stack
save P (a2) and out=*(P+0xC)
if P==0 or out==0: restore; jmp 0x604B979C
call 0x604B9738,[],0x0        ; close: clear mask/bit4, retf
; close returns to this stub, not 0x979C
copy 0x120 B table -> out+0x2A4
mov  0x07DF,(out+0x3C4)       ; mask 非零
; 不置 bit16，不写十指针（consumer-only）
restore d0/d1/d2/d3/a0/a1/a2/a3
jmp 0x604B979C
```

- close 只改 `a0`/`d0`，但 H1 在 `0x979C` 还要用 `a2`、`d0`、`a0`；保存/恢复全部 caller-saved 最稳。
- `SP`：桩自己的 frame 在 `call close` 前分配；close 的 `retf [],0x0` 只弹 return，SP 回到桩 frame；桩恢复 frame 后 `jmp`，SP 与入口相同。
- close 无 0x78 帧；`call ...,[],0x0` 的返回地址由 close `retf` 弹出；不要用 `jmp close`，否则不会回到桩。
- `a0=P` 只在进桩时成立；close 返回后 `a0=out+8`，不能再用 `a0` 当 P；必须用保存的 P/out。
- `0x979C` 不是 branch 目标，桩 `jmp 0x979C` 不会与其它路径冲突。
- 表写发生在 close 返回后、`jmp 0x979C` 前；这一小段没有 call，不存在“写表前又被 close 清掉”的问题。
- 但 **H1 与 consumer 的先后顺序** 尚未证明：如果 consumer 在本帧 H1 之前已经跑过，表/mask 只会对下一帧生效；这不是钩点 ABI 问题，是 S0I 的时序证据缺口。

证据等级：ABI/栈 **静态推断**（未构建、未 libsim）；时序 **未证**。

## 5. 判定与替代

**PASS（consumer-only）**：`0x604B9797` 可以作为标准 V/N/P 的 S0I 唯一落点，前提是：

1. 只在标准 `ctx+0x0C==0xF00D` 的 fallthrough 上挂钩；不改 `0x9796`。
2. 桩自己 `call close`，保存 `P/out`，close 返回后写 288 B 表 + 非零 mask，再 `jmp 0x979C`。
3. 只承诺 consumer `0x6047911E` 的 288 B 拷贝；不承诺 ISP uploader。
4. 表源必须是一个经过 `check_stub_region`/allow/零区检查的 288 B 成品表；`0x605D6D20` 需先填真实数据，平表 `0x605F0798` 需先转换，二者都不能直接宣称可用。
5. 写 `0x07DF`（平表）或匹配的 ART mask；不置 bit16、不写十指针。

**FAIL（ISP 发布）**：如果 S0I 的目标是让 `0x60479960` 上传到 ISP，`0x9797` 单独不够：close 支没有十 bank 指针，也没有 bit16；必须另找 publisher B/A 的完整路径，或补写 `out+0x1434..0x1458` 十指针并证明其有效。替代落点：publisher B 路径 `0x604B97AC`/`0x604B93D8`，或 A 路径 `0x604B922D`（需要 `ds`/表源/十指针）；不要用 0x97EB（t265 已证不写 mask 且标准不达）。

## 6. 复现

```bash
# 1) 字节与反汇编
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x498760 --len 96

# 2) 29 个 code 段扫描 0x9796/0x9797/0x9798/0x979C 目标
#    以及 close 0x604B9738 的 caller；脚本见本轮命令记录
#    结果：目标 0 条；close caller 2 条（0x604B9797、0x604BA7E1）

# 3) consumer 0x604790A2
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x458082 --len 220

# 4) mask 字节
python - <<'PY'
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); b=0x60021020
for a in (0x605F1368,0x605EE418,0x605F89B0):
    o=a-b; print(hex(a),d[o:o+2].hex())
PY

# 5) 表岛 stock 内容
python - <<'PY'
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); b=0x60021020
for a in (0x605D6D20,0x605F0798):
    o=a-b; print(hex(a),sum(x!=0 for x in d[o:o+288]))
PY
```
