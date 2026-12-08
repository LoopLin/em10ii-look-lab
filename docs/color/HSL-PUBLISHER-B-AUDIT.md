# Publisher B 追踪与 S0H 重启根因审计

审计对象：t262 `docs/color/HSL-PUBLISHER-B-CALLERS.md`、t263 `docs/color/HSL-PUBLISHER-B-TRACE.md`、`build/HSL_S0H.BIN` 与 `build/HSL_S0G.BIN` 的补丁/模型。
范围：只读静态与 libsim；不构建、不改包、不写卡、不刷机。
结论：**FAIL / needs_revision**。S0H 的重启不是时序抖动，而是**调用帧缺失**的结构性错误；S0G 另有**覆盖活分支目标**的结构性错误。两者都不能作为上卡候选。

## 1. 结论摘要

1. Publisher B（`0x604B93D8`）只有一个调用点：`0x604B97E4 cd f4 fb f0 78`，帧 `0x78`，`a0=ds`、`a1=ctx`、`a2=P`、`a3=ctx`、`d0=u16[...]`、`d1=out`。B 的返回 `0x604B9735 df f0 78` 是 `ret [d2,d3,a2,a3],0x78`，**先 `SP += 0x78`，再从新 SP 读返回地址**。
2. `0x604B97EB` 是活路径：`0x604B97B5 c8 36 beq 0x604B97EB`（`(*(P+0x38)&0x64202E)==0` 时走清除分支）。`0x604B97E9` 只有 2 B 归 H1 所有，5 B 钩子会覆盖 `0x97EB`，因此 **C4 不可行**。
3. S0H 把 `0x604B97E4` 改成 5 B `jmp 0x605F2600`，桩只 `add -4,sp`、把返回地址压栈、再 `jmp B`；**没有 0x78 调用帧，也没有保存 d2/d3/a2/a3，还把 a0 改成了返回地址**。B 的 `ret` 会把 SP 加 0x78 后从错误位置取 PC，返回不到桩，H1 随后用错位的 SP 返回，重启是确定性的。
4. S0G 把 5 B 钩子放在 `0x604B97E9`，覆盖 `CA 0C`（`bra 0x97F5`）、`22 64`（`add 0x64,a2`）和 `72`（`mov (a2),d0`），并覆盖活目标 `0x604B97EB`；无 B 的路径从 `0x97B5 beq 0x97EB` 直接落进 5 B jmp 的中段，结构性重启。
5. `0x604B97E4` 原栈模拟 call **可行**，但必须用真正的 `call 0x604B93D8,[d2,d3,a2,a3],0x78`（或在桩里手工构造完全相同的 0x78 帧和四个保存字），并保持 `a0=ds`。C1 是正确方向，C4 不是。

## 2. Publisher B 的真实调用契约

t263 的追踪与独立静态复核一致：

- B 入口 `0x604B93D8`：
  - `0x604B93D8 43 38` `mov a0,(56,SP)`，保存 `ds`；
  - `0x604B93DA 46 4C` `mov d1,(76,SP)`，保存 `out`；
  - `0x604B93DC 82` `mov d0,d2`；
  - `0x604B93DD 97` `mov a1,a3`；
  - 之后 B 在 `0x604B9521` 用 `mov (56,SP),a0; mov (a0),d0` 解引用 `ds`。
- 返回 `0x604B9735 df f0 78`：`ret [d2,d3,a2,a3],0x78`。
- B 内没有 `add/sub SP`，只使用调用者分配的 0x78 帧。
- B 写 `out+0x2A4..0x3C3` 的 12×24 表、`out+0x3C4` 的 mask、`out+8` 的 bit4、`out+0x1434..0x1458` 的十个指针；不写 bit16、tone、MMIO 或表。

现场调用：

```text
0x604B97DC  F1 E9        mov d2,a1          ; a1 = P
0x604B97DE  F0 61        movhu (a1),d0      ; d0
0x604B97E0  F8 06 0C     mov (12,a2),d1     ; d1 = out
0x604B97E3  9D           mov a3,a1          ; a1 = ctx
0x604B97E4  CD F4 FB F0 78  call 0x604B93D8,[d2,d3,a2,a3],0x78
0x604B97E9  CA 0C        bra 0x604B97F5
0x604B97EB  22 64        add 0x64,a2        ; 活路径
0x604B97ED  72           mov (a2),d0
0x604B97EE  FC E0 FB FF FF FF  and 0xfffffffb,d0
0x604B97F4  62           mov d0,(a2)
0x604B97F5  DF B0 10     ret [d2,a2,a3],0x10
```

`a0=ds` 不是可选参数：B 在 `0x604B9521` 解引用它，S0H 把它改成 `0x605F261C` 后，B 会把该地址的指令字节当数据。

## 3. 0x97EB 是活路径

`0x604B97AC` 起：

```text
0x604B97AC  F8 02 38              mov (56,a2),d0
0x604B97AF  FC EC 2E 20 64 00     btst 0x64202e,d0
0x604B97B5  C8 36                 beq 0x604B97EB
...
0x604B97E4  CD F4 FB F0 78        call B,...,0x78
0x604B97E9  CA 0C                 bra 0x604B97F5
0x604B97EB  22 64                 add 0x64,a2
0x604B97ED  72                    mov (a2),d0
0x604B97EE  FC E0 FB FF FF FF     and 0xfffffffb,d0
0x604B97F4  62                    mov d0,(a2)
```

- 分支条件为真时**不调用 B**，直接到 `0x97EB` 清 `P+0x64` 的 bit2。
- 因此 `0x97EB` 不是死代码；任何 5 B 覆盖 `0x97E9..0x97ED` 的钩子都会破坏它。
- `0x604B97E9` 可归属的 H1 字节只有 `CA 0C`（2 B）；C4 的 5 B 方案在 t262 已被判不可行，本次独立复核确认。

## 4. S0H 的结构性重启

### 4.1 包内桩

`build/HSL_S0H.BIN` 的 `hsl_s0h.patch`：

```text
ram 0x604b97e4=dc1c8e1300          ; jmp 0x605F2600
ram 0x604f8f4e=dc0e970f00cbcbcb    ; APP1 hook
ram 0x605f2600=...                 ; H1 桩
ram 0x605f2700=...                 ; APP1 桩
```

H1 桩的关键序列（`0x605F2600`）：

```text
fc 85 30 28 5f 60   mov d1,(0x605F2830)   ; 保存 out
fc 80 34 28 5f 60   mov a0,(0x605F2834)   ; 保存 a0
fc dc 1c 26 5f 60   mov 0x605F261C,a0     ; a0 = Lafter（错误！应为 ds）
f8 fe fc            add -4,sp
43 00               mov a0,(sp)           ; 只压 4 B，把 Lafter 当返回地址
dc d8 93 4b 60      jmp 0x604B93D8        ; 没有 0x78 帧，没有保存 d2/d3/a2/a3
```

Stub 的模型说明自己写着：

> “stub uses H1 stack: push Lafter, jmp 0x604B93D8, B returns to Lafter”  
> “add -4,sp; mov a0,(sp); jmp B; no add -0x20 frame”

这句话与 MN10300 的 `ret` 语义直接矛盾。

### 4.2 `ret [d2,d3,a2,a3],0x78` 的真实语义

`refs/em10-fw__emu_isa_mn10300.igen` 的 `ret` 实现：

1. `SP += IMM8`（先加 0x78）；
2. `PC = load_word(SP)`；
3. 从 `SP-4`、`SP-8`、`SP-12`、`SP-16` 恢复 `d2/d3/a2/a3`。

`call ...,0x78` 的语义则是：

1. `store_word(SP, return_address)`（在调用者当前 SP 写返回地址）；
2. 保存 `d2/d3/a2/a3` 到 `SP-4..SP-16`；
3. `SP -= 0x78`。

所以 B 的正常入口 SP 比调用者 SP 低 0x78；`ret` 加回 0x78 后正好从 `[caller_SP]` 取返回地址，并从 `[caller_SP-4..-16]` 恢复四个寄存器。

### 4.3 S0H 实际发生的栈

设 H1 在 `0x604B97E4` 的 SP 为 `S`。S0H 桩：

```text
SP = S - 4
[S-4] = 0x605F261C
jmp B
```

B 的 `ret`：

```text
SP = (S-4) + 0x78 = S + 0x74
PC = *(S + 0x74)       ; 不是 [S-4] 的 Lafter
d2 = *(S + 0x70)
d3 = *(S + 0x6C)
a2 = *(S + 0x68)
a3 = *(S + 0x64)
```

`S+0x74` 是 H1 调用者的栈内容，不是 S0H 桩写入的返回地址。PC 落到任意值/非法地址，或返回到 H1 后继续用被抬高的 SP；H1 自己的 `ret [d2,a2,a3],0x10` 再从错位 SP 取返回地址，重启是确定性的。

### 4.4 运行期小实验

用现有 B 的 `ret` 指令做独立验证：

```text
python tools/em10_run.py --pc 0x604B9735 --stop 0x61E09000 \
  --reg SP=0x61E08000 --code 0x604B9000:0x1000 \
  --rw-any 0x61E00000:0x20000 \
  --poke 0x61E08078=0090e061 --poke 0x61E07ffc=11111111 --limit 10
```

结果：`status=returned`、`completed=1`、`PC=61e09000`，即 `ret` 取了 `[SP+0x78]=0x61E09000`，而不是 `[SP-4]=0x11111111`。这直接证明“push 一个返回地址 + jmp B”不会让 B 返回该地址。

### 4.5 另一个独立错误：a0 不是 ds

S0H 桩把 `a0` 改成 `0x605F261C` 后才跳 B。B 在 `0x604B9521`：

```text
0x604B9521  5C 38     mov (56,SP),a0
0x604B9523  70        mov (a0),d0
```

这里 `a0` 是 B 入口保存的 `ds`。S0H 传入的是代码地址，B 解引用的是代码字节，不是 `ds` 指向的帧/表。因此即使补上 0x78 帧，S0H 仍然不满足 B 的契约。

### 4.6 结论

S0H 至少有三处独立错误：

1. 没有 0x78 调用帧，`ret` 从 `[S+0x74]` 取 PC；
2. 没有保存 `d2/d3/a2/a3`，`ret` 从 H1 栈恢复垃圾；
3. `a0` 被改成返回地址，不是 `ds`，B 的 `mov (a0),d0` 直接读错对象。

所以 S0H 的重启是**结构性**的，不是“某次时序抖动”。

## 5. S0G 的结构性重启

S0G 的补丁：

```text
ram 0x604b97e9=dc178e1300
```

5 B 覆盖：

```text
0x604B97E9  CA 0C     bra 0x604B97F5
0x604B97EB  22 64     add 0x64,a2
0x604B97ED  72        mov (a2),d0
```

替换后：

```text
0x604B97E9  DC 17 8E 13 00   jmp 0x605F2600
```

`0x604B97EB` 正好落在 `DC 17 8E 13 00` 的第 3 字节（`8E`），不再是一条合法指令。无 B 的路径：

```text
0x604B97B5  C8 36     beq 0x604B97EB
```

条件为真时直接跳进 jmp 的中段，执行 `8E 13 ...`，随后取指/解码异常或跳飞，导致重启。这个路径与 S0H 无关，是 S0G 自己覆盖活目标造成的。

S0G 的桩本身保存了 d0/d1/d2/a0/a1/a2/a3，使用 `*(a2+0xC)` 取 out，并在 B 路径后 `jmp 0x604B97F5`；但无 B 路径已经被 5 B 钩子破坏，不能因为 B 路径通过就认为包可用。

## 6. C1 是否可行

**可行，但必须按真实调用帧实现。**

C1 位置 `0x604B97E4` 是 5 B 的 `call`，替换成 5 B `jmp` 不破坏任何活目标；桩应：

1. 保持进入时的 `a0=ds`、`a1=ctx`、`a2=P`、`a3=ctx`、`d0/d1`；
2. 直接执行等价于 `call 0x604B93D8,[d2,d3,a2,a3],0x78` 的调用（或手工构造同样的 0x78 帧和 `d2/d3/a2/a3` 保存字）；
3. B 返回后 `jmp 0x604B97E9`，让 H1 继续走 `bra 0x604B97F5`。

最容易出错的是 `a0`：S0H 把它改成 Lafter；C1 桩必须保留/恢复 `ds`。`a0` 在 `0x604B97E4` 时仍由 `0x604B97B8` 的 `call 0x604B8F1A` 返回，B 的 `0x604B9521` 会解引用它。

C4 位置 `0x604B97E9` 不可行：5 B 会覆盖 `0x97EB` 活目标。C2（B 入口）可行但要自己处理 B 的返回地址；C3（`0x604B9786`）只覆盖 `O==0` 分支，不是通用 publisher。

## 7. Findings

- **F1 blocker**：S0H 没有 0x78 调用帧、没有保存 `d2/d3/a2/a3`，`ret` 从 `[S+0x74]` 取 PC；S0H 重启是结构性错误。必须改用 C1 的真实 call 帧。
- **F2 blocker**：S0H 把 `a0` 改成 `0x605F261C`，B 在 `0x604B9523` 解引用它；`a0` 必须是 `ds`。这是独立于栈帧的第二个致命错误。
- **F3 high**：S0G 的 5 B 钩子覆盖 `0x604B97EB` 活分支目标；无 B 路径跳进 jmp 中段，结构性重启。C4 不可行。
- **F4 high**：`build/HSL_S0H.BIN.sim.json` 的 `closed=true` 只由 3 条静态检查组成，明确写“no emulator run; B call chain not simulatable”；其中“B returns to Lafter”与 ISA 运行结果矛盾，不能作为通过证据。
- **F5 medium**：S0H 的 APP1 桩把 16 B P02H 写到 `0x61894CF4`（UC+0x6C，在 96 B UserComment 窗口内），这一点本身不是错误；但 S0H 的 B 路径失败使整个包不可用，APP1 侧不能单独救。
- **F6 low**：t262 对 C4 “只有 2 B 归 H1” 的表述正确；建议在文档中把“5 B 会覆盖 0x97EB”写成显式一行，避免再被当作可选落点。

## 8. 复现命令

```text
sha256sum build/HSL_S0H.BIN
# 78fb16354ed6acb5c5c39d829844455f8786979ee0fd23bec9a38c096880a14f

python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x4983B8 --len 80
# 0x604B93D8 起 B 入口；0x604B9521 解引用 (56,SP)

python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x498760 --len 160
# H1 0x604B9780..0x604B97F5；0x97E4 call 0x78；0x97EB 活路径

python tools/em10_run.py --pc 0x604B9735 --stop 0x61E09000 \
  --reg SP=0x61E08000 --code 0x604B9000:0x1000 \
  --rw-any 0x61E00000:0x20000 \
  --poke 0x61E08078=0090e061 --poke 0x61E07ffc=11111111 --limit 10
# status=returned, PC=61e09000（ret 取 [SP+0x78]）
```

## 9. 建议

1. 不构建 S0H/S0G；两者都不是可上卡候选。
2. 采用 C1：`0x604B97E4` 5 B hook，桩内真实 `call B,...,0x78`，保持 `a0=ds`，返回后 `jmp 0x604B97E9`。
3. 同一进程内模拟 H1 的 B 路径与无 B 路径，断言 `0x97EB` 未被覆盖、B 返回地址来自 0x78 帧、`d2/d3/a2/a3` 从正确位置恢复。
4. 若必须手工构造帧，显式写：`[S]=return`、`[S-4..-16]=d2/d3/a2/a3`、`SP=S-0x78`；不要用“push 返回地址”冒充 call frame。
5. 保持只读；不写卡、不刷机。
