# B34 — 影调 + 3×3 矩阵按 look 分档（合并进同一条 SU 钩子）

**一句话**：在 B32 的"四套 tone 按 k 分档"之上，把四套 look 的 3×3 矩阵也交给**同一条 SU 钩子**——钩子在 `0x60479A27` 截住上传器，按 stash 里的 k 选 tone 表，再把该档的 9 个 i16 拷进 `0x605ECECA`（原厂 m0）。顺带修掉 B32/B33 的两个致命 bug（SD 桩占位 jmp 未重定位、SU 桩守卫极性反了）。

| 项 | 值 |
| --- | --- |
| 包 | `build/B34_looks_mx.BIN`（69,599,232 B） |
| sha256 | `b22bdc3c739d7f75be4b5cf95f49a92c96202b5235991e43200b9ce0b0bcf530` |
| payload(块 0) sha256 | `cef42c621e67c733c73a31950730b2c0c023d0b1c894d75465458bca5f6eb2c5` |
| SU 插点 | `0x60479A27` 5 B → `DC A9 53 16 00`（jmp `0x605DEDD0`） |
| SD 插点 | `0x604B8129` 5 B → `DC 1B 6C 12 00`（jmp `0x605DED44`） |
| 桩 | SU 105 B @`0x605DEDD0`；SD 36 B @`0x605DED44`；stash 1 B @`0x605DEDC0` |
| 表 | tone 槽 22..25（`0x605DAF44..0x605DB744`）；`slot_map` @`0x605DB744`（32 B）；矩阵块 72 B @`0x605DEE60` |
| 改动 | 相对原厂 1399 B / 904 段，**块 0 之外 0 字节**（块 1/2 未改动） |
| 出包工具 | `tools/build_beta_looks_mx.py`（桩源 `.tmp/b34_su.tmpl.s` / `.tmp/b34_sd.tmpl.s`；补丁清单 `.tmp/b34.patch`，14 行纯 ASCII） |

## 0. 结论（先看这里）

1. **包已按预期产出**，三道门全过：容器区外 0 字节、回读逐项对、`audit_beta_pack.py` → `[OK ]`（数据见 §3）。【实测】
2. **四套 look 的 tone + 矩阵都在同一条 SU 钩子里按同一个 k 生效**：k=1..4 在 libsim 里逐档对上 tone 的 256 个 u16 和 m0 的 9 个 i16（§4）。【实测】
3. **k 不在 1..4 时什么都不做**：不写矩阵、tone 用原厂指针，回落路径与 stock **逐字节一致**（dest 窗口斜坡、m0 原厂、9 个寄存器全等）。【实测】
4. **B32/B33 的两个 bug 在本包被修掉**：①SD 桩最后那条 `jmp` 是 `-0x100000` 占位从未重定位（跳到 `0x604DED63`，必崩）；②SU 桩守卫 `bcc` 极性反了（`bcc` 在 MN10300 上是"d0 ≥ imm 就跳"，即 k≥1 全回落、只剩 k=0 走 look）。证据见 §2.4。【实测+反汇编】
5. ⚠️ **继承来的 k 空间与本包的守卫不匹配，这是当前最大的功能阻塞**：SD 桩算出的 k 对真实 picture-mode key 是 9/11/12/23…（B24 真机实测四档 k=9/17/6/14），而 SU 桩守卫只认 1..4 ⇒ **照现状刷机，本包在真机上等价原厂**。修法与需要拍板的事见 §6。【推理，依据 `docs/firmware/beta/B24-modeprobe.md:121` 的实测 k + 本包两条桩的反汇编】
6. **矩阵只在标准档可见**：钩子只写 m0（`0x605ECECA`），而 m0 只有"恒选 m0"的路径读；选档门 `0x604B6AD4` 本包**没打补丁**，所以非标准档仍读原厂 m1..m4。【反汇编】

判据：**开机 + 取景 + 拍照 + 回放正常** → 通道安全；**画面是否按 look 变化** 要先解决 §6 的 k 映射，否则看不到任何差异（且"看不到"无法区分"桩没跑"与"k 被守卫挡回"）。

## 1. 改了什么（逐段）

只从 `stock/OLY_E_120_1400_0000_0000.BIN` 构建（建包铁律），11 段，别处一个字节没动（`verify()` 逐块对拍，区外必须 0）。

| # | ram | 长度 | 内容 | 相对原厂改动 |
| --- | --- | --- | --- | --- |
| 1 | `0x60479A27` | 5 | `DC A9 53 16 00` = jmp `0x605DEDD0`（替换 `add 0x1230,a0` + `mov (a0),d0` 的首字节） | 5/5 |
| 2 | `0x604B8129` | 5 | `DC 1B 6C 12 00` = jmp `0x605DED44`（替换 `cmp 0x2000096,d2`） | 4/5 |
| 3 | `0x605DAF44` | 512 | k=1 reala_ace tone（256×u16） | 277 |
| 4 | `0x605DB144` | 512 | k=2 astia tone | 294 |
| 5 | `0x605DB344` | 512 | k=3 eterna tone | 275 |
| 6 | `0x605DB544` | 512 | k=4 bleach_bypass tone | 303 |
| 7 | `0x605DB744` | 32 | `slot_map` = `00 01 02 03 04` + 27×`00` | 28 |
| 8 | `0x605DED44` | 36 | SD 桩（算 k、写 stash、回到 `0x604B812F`） | 35 |
| 9 | `0x605DEDC0` | 1 | stash 初值 `0xFF`（"桩还没跑过"的哨兵） | 1 |
| 10 | `0x605DEDD0` | 105 | SU 桩（选 tone、拷矩阵、回到 `0x60479A3A`；守卫失败回 `0x60479A2C`） | 105 |
| 11 | `0x605DEE60` | 72 | 四档矩阵块，k=1..4 各 `0x12` B（= `0x605ECECA + 0x12*k` 同口径） | 72 |

- tone 表 3–6 由 `tools/build_beta_look.py` 的 `load_spec() / retarget_tone() / tone_bytes()` 从 `.tmp/looks_matrix/<look>.json` 生成（和 B22/B32 同一份实现，没有另写第二份）。
- 矩阵块由同文件的 `matrix_flat() / matrix_bytes()` 生成：**按 `0x604B6A22` 的硬件口径偶化**（m01/m21 清 LSB；m10+m12 为奇时两者一起清 LSB），对角由行和 256 反推。四套 spec 本身已按该口径量化，所以偶化对四套都是恒等——但代码路径仍然走偶化，未来换 spec 自动跟手。
- 落点为什么是 `0x605DEE60`：SU 桩 105 B 止于 `0x605DEE39`，矩阵块从 `0x605DEE60` 起 72 B 止于 `0x605DEEA8`，整个槽 53（`0x605DED44..0x605DEF44`）还剩 156 B 余量（桩上限按任务要求放到 ~150 B 也够）。槽 53 本身是原厂 tone 表，被覆盖的后果见 §7.1。

## 2. 桩

### 2.1 SU 桩（105 B @`0x605DEDD0`，反汇编）

```
605DEDD0  FA D0 30 12               add 0x1230,a0            ; a0 = S+0x1230（tone 指针槽）
605DEDD4  FC DD C0 ED 5D 60         mov 0x605dedc0,a1        ; stash
605DEDDA  F0 41                     movbu (a1),d0
605DEDDC  F8 E0 1F                  and 0x1f,d0              ; k = stash & 0x1F
605DEDDF  A0 01                     cmp 0x1,d0
605DEDE1  C4 52                     bcs 0x605dee33           ; k < 1  -> 原厂路径
605DEDE3  A0 04                     cmp 0x4,d0
605DEDE5  C5 4E                     bhi 0x605dee33           ; k > 4  -> 原厂路径
605DEDE7  83                        mov d0,d3                ; d3 = k
605DEDE8  FC DD 44 B7 5D 60         mov 0x605db744,a1        ; slot_map
605DEDEE  F1 61                     add d0,a1
605DEDF0  F0 41                     movbu (a1),d0            ; d0 = slot_map[k]
605DEDF2  28 15                     add 0x15,d0              ; 表号 = 21 + slot_map[k] -> 22..25
605DEDF4  F8 C0 09                  asl 0x9,d0               ; ×0x200
605DEDF7  FC DE 44 83 5D 60         mov 0x605d8344,a2
605DEDFD  F1 62                     add d0,a2                ; a2 = 本档 tone 表
605DEDFF  8C                        mov d3,d0                ; --- 矩阵下标 = 18*(k-1) ---
605DEE00  28 FF                     add 0xff,d0              ; add -1
605DEE02  81                        mov d0,d1
605DEE03  F8 C1 04                  asl 0x4,d1               ; 16*(k-1)
605DEE06  F8 C0 01                  asl 0x1,d0               ; 2*(k-1)
605DEE09  E1                        add d0,d1                ; 18*(k-1)
605DEE0A  FC DC 60 EE 5D 60         mov 0x605dee60,a0        ; 每档矩阵块
605DEE10  F1 64                     add d1,a0
605DEE12  FC DD CA CE 5E 60         mov 0x605ececa,a1        ; m0
605DEE18  8F 09                     mov 0x9,d3
605DEE1A  F0 60                     movhu (a0),d0            ; 拷 9 个 i16
605DEE1C  F0 71                     movhu d0,(a1)
605DEE1E  20 02                     add 0x2,a0
605DEE20  21 02                     add 0x2,a1
605DEE22  2B FF                     add 0xff,d3
605DEE24  C9 F6                     bne 0x605dee1a
605DEE26  F1 E9                     mov d2,a1                ; --- 复原原厂 0x60479A2C..0x60479A38 的三条 ---
605DEE28  FA C2 00 04               add 0x400,d2
605DEE2C  59 08                     mov (8,SP),d1
605DEE2E  DC 0C AC E9 FF            jmp 0x60479a3a           ; 原厂拷贝循环
605DEE33  70                        mov (a0),d0              ; 守卫失败：补回被 DC 吃掉的那一条
605DEE34  DC F8 AB E9 FF            jmp 0x60479a2c           ; 接原厂 `mov d2,a1`
```

入口/出口契约（反汇编确认）：

- 入口时 `a0` 已经是 `S`（`0x60479A21 mov (4,SP),a0` 已执行），`d2 = (8,SP)+0x400`（`0x60479A23` 已执行），`a3 = *(S)`（u32 源指针）、`d1` 未定义。
- 主路径把 `a2`（tone 表）、`a1 = d2`、`d2 += 0x400`、`d1 = (8,SP)`、`a3` 原样交给 `0x60479A3A` 的循环；`d3` 是循环里会被覆盖的临时量，可以随便用。
- 回落路径**必须自己补 `mov (a0),d0`**：`0x60479A27` 那条 5 字节 `DC` 吃掉了原厂 `add 0x1230,a0`（4 B）**和** `0x60479A2B` 的 `mov (a0),d0`（1 B）——`0x60479A2B` 在打了钩的镜像里**不是一个指令边界**（实测：`0x60479A27 DC…` 下一条就是 `0x60479A2C F1 E9 mov d2,a1`）。补上这一条再跳 `0x60479A2C`，`0x60479A2C..0x60479A38` 原样执行，于是 `cmp 0x0,d0 / beq 0x60479A4E` 的"指针为 0 就零填"分支也保住了（B32 直接跳 `0x60479A3A` 会绕过它）。
- 桩只破坏 `d0/d1/d3/a0/a1/a2`，这些在上传器里都是本段临时量；`(8,SP)`/`a3` 不动。

### 2.2 SD 桩（36 B @`0x605DED44`，反汇编）

```
605DED44  86                        mov d1,d2
605DED45  88                        mov d2,d0
605DED46  F8 C8 18                  asr 0x18,d0
605DED49  F8 E0 03                  and 0x3,d0
605DED4C  F8 C0 03                  asl 0x3,d0
605DED4F  F8 E1 07                  and 0x7,d1
605DED52  F2 14                     or DmDn                  ; k = ((key>>24)&3)<<3 | (key&7)
605DED54  FC DC C0 ED 5D 60         mov 0x605dedc0,a0
605DED5A  F0 50                     movbu d0,(a0)            ; 写 stash
605DED5C  89                        mov d2,d1                ; 复原 d1（原路径 d1==d2==key）
605DED5D  FC CA 66 00 01 01         cmp 0x1010066,d2         ; 重放被钩掉的那条比较
605DED63  DC CC 93 ED FF            jmp 0x604b812f           ; ← 回到 `bls`，B32/B33 这里是坏落点
```

任务要求的三件事（重放被覆盖的原指令、不破坏调用者语义、守恒栈）都在：`d1` 复原成 key、`d2` 保持 key、不碰栈、不调用任何函数、只写 stash 一个字节。

### 2.3 汇编（两趟法）与 gas 的坑

- 工具链 `.tmp/olya/toolchains/mn10300-elf/bin/mn10300-elf-{as,ld,objcopy}.exe`；`as -o x.o x.s && ld -Ttext <桩基址> -o x.elf x.o && objcopy -O binary x.elf x.bin`。
- **gas 把 `jmp <绝对符号>` / `jmp <常量表达式>` 的操作数当原样 disp32**：`jmp 0x60479A3A` 会编成 `DC 3A 9A 47 60`（等于"跳到 `0x60479A3A + 桩基址"），而不是相对位移；写 `jmp 0x60479A3A - .` 或 `- Llabel` 又报 `Error: redefined symbol cannot be used on reloc`。所以模板里用占位常量 `@@J3A@@`/`@@J2B@@`，第一趟量出这条 `jmp` 的桩内偏移，第二趟改写成 `0x60479A3A - (0x605DEDD0 + 0x5e)` 这种**纯常数表达式**再汇编；`build_beta_looks_mx.py` 之后还要自检机器码必须是 `DC + (目标-指令起始)`。
- 分支只认数值位移（`bcs 0x605dee33` 这种绝对写法会被当立即数/报错）；`bnz` 不存在，用 `bne`。
- 重汇编 `.tmp/b30_su.s` 能逐字节复现 B32 里那 74 B（证明工具链与历史产物一致）。

### 2.4 B32/B33 的两个 bug（本包修正，附证据）

| bug | 现象 | 证据 |
| --- | --- | --- |
| SD 桩收尾 jmp 是占位 | B32 里 `0x605DED63` 的位移是 `00 00 F0 FF` = `-0x100000`，落点 `0x604DED63`（无关代码中间，实测 `clr d2; call 0x47001D97…`）⇒ 第一次派发就跳飞 | 反汇编 B32 的 36 B；`.tmp/b24g_sd.s` 原文明写 `jmp -0x100000 # 占位：构建时改写最后 4 字节`；`.tmp/b24f_sd.s` 的本意是 `jmp 0x604B812F - (0x605DED44+0x1E)`；`.tmp/B32.patch` 的 `ram 0x605DED44=…f0ff` |
| SU 桩守卫极性反了 | `cmp 1,d0; bcc Lfail` 在 MN10300 上是"**d0 ≥ 1** 就跳 Lfail"⇒ k=1..4 全回落，只有 k=0 会套 look（而 k=0 是"没有档"） | `sim/mn10300/mn10300.igen`：`bcc` = `if (!(PSW & PSW_C))`，`cmp imm8,Dn` = `genericCmp(EXTEND8(IMM8),Dn)`（Dn-imm 置借位）。实证：stash=0 的镜像**没有**跳守卫，落进桩主体写出 slot_map[0]→槽 21 的 tone 与 reala 矩阵；改 `bcs` 后 k=0 回落到与 stock 逐字节一致 |

两个 bug 叠加的后果：B32/B33 即使开机，look 也不会按模式生效（SD 桩先跳飞；即便不跳飞，SU 桩守卫也是反的）。**因此 B32/B33 的"真机四档 look"结论不能当作已验证**。

## 3. 三道门（`python tools/build_beta_looks_mx.py --verify-only`，末行 `VERDICT PASS`）

### 门 1：容器 diff 全部落在声明区间

```
块 0 payload 21364672 B：差异 1399 字节 / 904 段，区外 0 字节
块 1 payload 27262912 B：未改动
块 2 payload 20971456 B：未改动
合计差异 1399 字节 / 904 段；区外 0 字节 -> OK
```

逐声明区间（改动字节数）：`0x60479A27`+5 → 5；`0x604B8129`+5 → 4；tone 槽 22/23/24/25 各 512 → 277/294/275/303；`slot_map`+32 → 28；SD 桩+36 → 35；stash+1 → 1；SU 桩+105 → 105；矩阵块+72 → 72。合计与上面 1399 一致。【实测】

### 门 2：回读

```
k=1 slot 22  T[46]=689（期望 689）逐字节一致=True -> OK
k=2 slot 23  T[46]=651（期望 651）逐字节一致=True -> OK
k=3 slot 24  T[46]=642（期望 642）逐字节一致=True -> OK
k=4 slot 25  T[46]=716（期望 716）逐字节一致=True -> OK
原厂 tone 槽 0 T[46]=584（期望 584）、槽 1 T[46]=804（期望 804）-> OK
slot_map = 0001020304000000…（期望 0001020304 + 27*00）-> OK
矩阵 k=1 @0x605DEE60 = [257, -14, 13, 24, 206, 26, 4, 6, 246] -> OK
矩阵 k=2 @0x605DEE72 = [296, -66, 26, 6, 218, 32, 11, -12, 257] -> OK
矩阵 k=3 @0x605DEE84 = [264, -46, 38, 8, 212, 36, 0, 8, 248] -> OK
矩阵 k=4 @0x605DEE96 = [185, 22, 49, 25, 188, 43, 10, 46, 200] -> OK
原厂 m0 未被静态改动 = True（275、-27、8、9、265、-18、15、29、212）
钩子 SU 0x60479A27 -> 0x605DEDD0 = dca9531600；SD 0x604B8129 -> 0x605DED44 = dc1b6c1200 -> OK
SD 桩 36 B 逐字节一致 = True；SU 桩 105 B 逐字节一致 = True
stash @0x605DEDC0 = 0xff（期望 0xff）-> OK
```

"t0/t1 的 18% 值 584/804 未动"这条硬门就是上面那行——原厂槽 0/1 的 `T[46]`，本包一个字节没碰。【实测】

### 门 3：仓库自带工具

```
[OK ] B34_looks_mx.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        · matrix: 未改动（原厂 m0），跳过检查
```

`audit_beta_pack.py` 是 `[OK ]`；它跳过矩阵检查是对的——本包的矩阵是**运行期**写进 m0 的，静态镜像里 m0 就该是原厂值（这也是门 2 里"原厂 m0 未被静态改动 = True"要成立的原因：静态改 m0 会让所有档都吃到同一套矩阵）。

`tools/patch_check.py --reach` 两条（插入点都是**条件钩子**，所以"可跳过"是设计使然，不是错误）：

- `--reach 0x604B8098 0x604B8129` → 退出码 1：**6 条不绕过 / 2 条可跳过**。
  - `0x604B80C7 jmp 0x604B831C`、`0x604B8126 jmp 0x604B8320`：两条是"key 越界 → 走 default 组"的早退，`0x604B8126` 那条本身就紧贴插入点——这两个模式根本不属于本派发表，派发器本来就不会为它们选 tone，钩子不被执行是正确行为。
  - 其余 6 条（含紧邻的 `0x604B8124 bcc 0x604B8129`）都不绕过插入点。
- `--reach 0x60479960 0x60479A27` → 退出码 1：**9 条不绕过 / 4 条可跳过**。
  - `0x60479A0A beq 0x60479A59`、`0x60479A1B beq 0x60479A59`：两条是"这条上传通道不用 tone 指针"的真条件分支（走 `0x60479A59` 的另一条路径）。上传器每次调用是否走到 tone 拷贝段，取决于调用参数——钩子挂在这条路径上，天然会被这类分支跳过。
  - `0x604799E5 btst 0x1,d0`、`0x60479A18 btst 0x2,d0`：**工具假阳性**——`patch_check.py` 把 `btst` 也当成"带目标的分支"，于是"目标 0x00000001/0x00000002"看起来像跳到低地址。这两条不是分支。
  - 其余 9 条都不绕过插入点。

完整输出另存 `.tmp/b34_gate3.txt`、`.tmp/b34_verify.txt`。

## 4. libsim（`tools/em10_run.py` + `.tmp/b34_sim.py`）

复现：`python .tmp/b34_sim.py`（脚本从 `build/B34_looks_mx.BIN` 解出块 0 当镜像，只改 `0x605DEDC0` 的 stash；poke 表照 `docs/archive/one-offs/hook-abi.md` §7；`--stop 0x60479B8F`）。

| 用例 | stash | 指令数 | dest 窗口（`0x9E00A400`，256×u16→1024 B） | `m0 @0x605ECECA` | 与 stock 寄存器 |
| --- | --- | --- | --- | --- | --- |
| stock 基线 | — | 12877 | 指针给的斜坡（`0x100+i`） | 原厂 `275,-27,8,9,265,-18,15,29,212` | — |
| **k=0 守卫回落** | 0 | 12884 | 斜坡 → **MATCH stock** | 原厂 → MATCH | 9 个全等 |
| k=1 reala | 1 | 12954 | reala_ace → MATCH | `257,-14,13,24,206,26,4,6,246` | 全等 |
| **k=2 astia** | 2 | 12954 | astia → MATCH | `296,-66,26,6,218,32,11,-12,257` | 全等 |
| k=3 eterna | 3 | 12954 | eterna → MATCH | `264,-46,38,8,212,36,0,8,248` | 全等 |
| **k=4 bleach** | 4 | 12954 | bleach_bypass → MATCH | `185,22,49,25,188,43,10,46,200` | 全等 |
| k=5 上界回落 | 5 | 12886 | 斜坡 → MATCH stock | 原厂 → MATCH | 全等 |
| k=0xFF 初值回落 | 255 | 12886 | 斜坡 → MATCH stock | 原厂 → MATCH | 全等 |
| 哨兵：k=0 且 m0 预填 `0xA5A5` | 0 | — | — | 跑完仍是 `0xA5A5`（**回落路径不写矩阵**） | — |

- 指令数差：stock 12877 → 回落 12884（+7 = 守卫那几条）/ 12886（越界多两条 `cmp`）→ 生效档 12954（+77 = 桩主体 + 9 次矩阵搬运）。**没有提前退出**（与 stock 的拷贝循环次数一致）。
- 三种"不生效"的成因被分别钉住：k=0（下界）、k=5（上界）、k=0xFF（桩没跑过的初值）。
- SD 桩单独跑（`--pc 0x605DED44 --stop 0x604B812F`，`--rwx 0x605DE000:0x1000`）：key `0x00000002` → stash `0x02`；`0x01000003` → `0x0b`；`0x02000004` → `0x14`；`0x03000005` → `0x1d`，四次都 `status=returned`、PC 落在 `0x604B812F`（B32 里这里是跳飞）。【实测】

环境说明（本包为跑通模拟器改的两处，向后兼容）：

- `tools/em10_run.py` 现在要求 `--rw` 落在镜像内，`docs/archive/one-offs/hook-abi.md` §7 的老配方（`--rw 0x61E20000` 之类）会报 `code span outside image`；因此新增 `--rw-any ADDR:LEN`（镜像外 rw 区，零 seed）与 `--rwx ADDR:LEN`（镜像内 rwx 区，给"同一页既执行又写自己数据"的桩用）。
- **引擎按区域权限拦访问**（这一点对判读很重要）：往 `rx` 区写 → `memory_fault kind=1 map=1`（地址=被写地址）；从 `rw` 区取指 → `kind=1 map=2`（地址=PC）。所以"模拟器能写代码页"这种说法是错的；但**真机上 DRAM 页的权限由一阶段/ROM 定，本 payload 不含改页属性的代码**，模拟器对这一点的沉默依旧是盲区（§7.3）。

## 5. 如何判读

1. 刷机：卡上放 `E1209999.BIN`，流程与回滚见 `docs/firmware/beta/README.md`。
2. 先读 §0.5：**照现状，本包在真机上应当与 B32 的画面语言一样"没变化"**（k 被守卫挡回）。想看到 look 差异，必须先做 §6 的映射修正。这一步之前，真机测试只能验证"通道安全"（能开机、能拍、回放正常、无花屏），不能验证 look。
3. 通道安全的判据（任一异常先怀疑 §7.1 的落点，再怀疑钩子）：
   - 开机 / 取景 / 拍照 / 回放正常，画面与 B26/B32 无差异；
   - 标准档与其它档切换时画面**不出现**突变或色偏（k 被挡回时矩阵不动，m0 保持原厂）；
   - 若出现"整屏偏色/发灰"，第一个嫌疑是 §2.4 的回落点是否被写错（本包已改成 `mov (a0),d0; jmp 0x60479A2C`，可用 `tools/mn10300_dis.py` 复核 `0x60479A27` 起 0x10 字节）。
4. 三态自证（一旦 §6 修好，用它区分"桩没跑"和"k 不对"）：stash 初值 `0xFF` ⇒ 桩没执行过；k=0 ⇒ 走原厂路径；k=1..4 ⇒ 对应 look。stash 本身可以读回（`0x605DEDC0` 一字节），但真机上要读它得有导出通道——本包没有，所以真机判读只靠**画面**。
5. 想复核离线结论：`python tools/build_beta_looks_mx.py --verify-only`（三道门）、`python .tmp/b34_sim.py`（§4 那张表）。

## 6. k 空间不匹配（必须先解，附两种修法）

现状：SD 桩算 `k = ((key>>24)&3)<<3 | (key&7)`，SU 桩守卫 `1 <= k <= 4`，`slot_map` 只有 `[0..4]` 五个非零项。

真实 key 的形状（`docs/color/tone-pointer.md` §2.1 反汇编）：`key = u8(ctx+8)<<24 | u8(ctx+9)<<16 | u16(ctx+0x0A)`，合法值都是 `0x0101xxxx / 0x0102xxxx / 0x0103xxxx / 0x01FFxxxx`。代入公式：

| 真实 key | `key>>24 & 3` | `key & 7` | k |
| --- | --- | --- | --- |
| `0x0101006B` | 1 | 3 | **11** |
| `0x01010064` | 1 | 4 | **12** |
| `0x01010079` | 1 | 1 | **9** |
| `0x01020067` | 2 | 7 | **23** |
| `0x01FF0096` | 3 | 6 | **30** |

`docs/firmware/beta/B24-modeprobe.md:121` 的真机探针也是这个结论：四档实测 `k = 9 / 17 / 6 / 14`。**没有一档落在 1..4**，所以本包（以及 B32/B33）的 SU 桩在真机上永远走回落路径。

两条修法，都需要先定"哪个模式配哪套 look"（这是产品决定，不属于本包的自动化范围）：

- **修法 A（改 SD 端）**：在 SD 桩里把 k 压成 1..4，例如 `k' = (k & 3) + 1` 或查一张 32 B 的"真实 k → look 号"表。缺点：`9` 与 `17` 的低 3 位相同（都落到 1），四档里必然有两档撞车。
- **修法 B（改 SU 端，推荐）**：`slot_map` 本来就是 32 B 的 32 项表——把四个（或更多）真实 k 直接映到 1..4，守卫改成"`k >= 32` 或 `slot_map[k] == 0` → 回落"。改动只有两处：
  1. `slot_map`（`0x605DB744`，32 B）里把对应字节填上 look 号，其余保持 0。例：`k=6→1, 9→2, 14→3, 17→4`（配法待定，按 lead 决定填）；
  2. SU 桩守卫：`cmp 0x4,d0 / bhi` 改成 `cmp 0x20,d0 / bcc`（`d0 >= 32` 回落），并在查表后加一条 `cmp 0x0,d0 / beq 回落`（`slot_map[k]==0` 回落）——约 +6 B，105 B 桩变成 ~111 B，槽 53 余量足够。
  修法 B 的一个副作用必须写清：`slot_map[k]==0` 的回落在"查表之后"，所以必须**先**判空再算表号，否则会读到槽 21 的原厂表（那不是本模式的档）。桩里现在的顺序（先 `add 0x15` 再 `asl 0x9`）要拆成"先取 `slot_map[k]`、判 0、再加 20"。

在 lead 给出配法之前，本包**保持任务规定的 1..4 守卫**（不擅自发明模式映射）。

## 7. 风险与盲区

**7.1 槽 53 不是空区**（继承自 B32 的已知风险）：`0x605DED44..0x605DEF44` 原厂是 tone 表（`T[46]=147`），且被 `0x604B8B38` 的 `mov 0x605DED44,a3` 当作模式 `0xB04/0xB05` 的 tone 表候选（`0x604B8A7E` 那段图像效果选择器）。本包的 SD 桩 + stash + SU 桩 + 矩阵块一共占了这个槽的前 356 B。E-M10 II 是否会用到 `0xB00` 段模式，静态不可证；一旦用到，那两个模式的色调会变成"桩的机器码"。这也是 B32 已经接受过的同一个风险。

**7.2 矩阵只写 m0，且本包没打选档门**：`0x604B6AD4` 那条 `8414 → 8001` 的门补丁本包**没有**，所以只有本来就选 m0 的路径（标准档）会看到本包的矩阵；m1..m4 是原厂活矩阵，一个字节没动（静态改它们会改到非标准档的画质）。"门 + 自家矩阵"这个组合的真实效果仍然**没有真机证据**（B22 §6 就写过同一句）。

**7.3 模拟器对"真机可写/可执行"零信息量**：`refs/om-emu-main/emu/src/core/mem.mjs` 的 `codePhys(a)` 只按区域 kind 判、不按页属性；`--rw/--rwx` 是我为了让搬运跑通而声明的。真正决定"能不能写 `0x605ECECA`"的是真机页属性，本 payload 里没有改页属性的代码（`docs/map/exec-map.md` §2.5：镜像入口只 map 了 3 段 `0x21xxxxxx` 设备窗口），所以这一点只能靠真机。历史线索（`B06/B22` 在 SU 期写 m0 曾在真机出图）是【推理级】支撑，不是本包的实测。

**7.4 没有真机证据**：本包全部结论来自静态反汇编 + libsim + 容器回读。上表 §4 的"MATCH"是模拟器里的等价性，不是画面效果。

## 8. 复现

```bash
# 出包（只从 stock 起包；拒绝覆盖已存在的 out）
PYTHONIOENCODING=utf-8 python tools/build_beta_looks_mx.py            # 三道门 + 反汇编 + VERDICT
PYTHONIOENCODING=utf-8 python tools/build_beta_looks_mx.py --verify-only
PYTHONIOENCODING=utf-8 python tools/build_beta_looks_mx.py --dry-run  # 只汇编/出 patch，不写 BIN

# 模拟器
PYTHONIOENCODING=utf-8 python .tmp/b34_sim.py                          # §4 那张表（8 个用例）
python tools/em10_run.py --help                                        # --rw-any / --rwx 是本包新增

# 工具门
PYTHONIOENCODING=utf-8 python tools/audit_beta_pack.py build/B34_looks_mx.BIN
python tools/patch_check.py --reach 0x604B8098 0x604B8129
python tools/patch_check.py --reach 0x60479960 0x60479A27
```

桩源码：`.tmp/b34_su.tmpl.s`（模板，含 `@@J3A@@`/`@@J2B@@` 占位）→ `.tmp/b34_su.s`（两趟后的实际汇编源）→ `.tmp/b34_su.bin`；SD 同理 `.tmp/b34_sd.tmpl.s` → `.tmp/b34_sd.bin`。补丁清单 `.tmp/b34.patch`（14 行，注释纯 ASCII）。
