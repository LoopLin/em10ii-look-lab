# B45 指针选表（pointer-pick）

> 一句话：在 tone 上传器「取表指针」那一步之前插一个 5 字节远跳，桩按当前指针查三个原厂指纹、换成我们的表；**全程不写内存**，所以没有 B38/B43 那种污染。

- 包：`build/B45_ptrpick.BIN`（69,599,232 B，sha256 `5170cadf6424c74c…`）
- 源：只从 `stock/OLY_E_120_1400_0000_0000.BIN` 起包（一包一根）
- 构建：`python tools/build_b45.py`（可复现，自检 PASS）
- 状态：**离线三门全部通过；真机未测**（本任务不刷机、不碰 I: 盘）

---

## 1. 预期效果

四个标准画质档从「同一个 tone 表」变成各看各的：

| 档位 | 原厂 tone 指针 | B45 之后显示 |
|---|---|---|
| vivid | `0x605D8544` | reala（槽 22） |
| natural | `0x605D8544` | reala（槽 22） |
| muted | `0x605D8944` | eterna（槽 24） |
| portrait | `0x605D9144` | bleach（槽 25） |

切换档位立刻生效（上传器每次都从指针重新拷表）；关机重开保持不变（改的是固件里的表，不是运行期状态）；i-Enhance / ART / Color Creator 与原厂一致（那几条链的影调表槽 44–53，本包一个字节都没碰）。

**已知限制（固件事实，不是 bug）**：vivid 与 natural 在固件里共用同一个 tone 指针 `0x605D8544`，任何"按指针换表"的补丁都只能让这两档显示同一套 look。想让 natural 单独一套，得另找区分点（例如上游的 `ctx+0x0E` 模式号），不是本包的范围。

## 2. 改了什么

只改两处，都是"读"，没有"写"：

1. `0x60479A23`（上传器 `0x60479960` 里）写 5 字节远跳 `DC E5 B3 92 00` → `0x60DA4E08`。它盖掉 `add 0x400,d2`（4 B）和 `add 0x1230,a0` 的首字节 `FA`，剩下 `D0 30 12` 成为死字节；桩最后跳到 `0x60479A3A`，永远不会执行到半条指令。
2. `0x60DA4E08` 放 84 字节的桩：先把被绕过的 5 条指令原样补回来，再按 `*(ctx+0x1230)` 查三个原厂指纹换成我们的表，未知模式原样放行，最后 `jmp 0x60479A3A`（正常拷贝）或 `jmp 0x60479A4E`（空指针分支）。

表：reala→槽 22、astia→槽 23（本包不引用，留给以后换映射）、eterna→槽 24、bleach→槽 25，基址 `0x605D8344 + k*0x200`。

## 3. 预期解决

- **B38/B43 的"污染"**：那两版在桩里 `mov a2,(a3)` 把表指针写回 `ctx+0x1230`（持久状态），并往 `0x605ECECA` 原地拷 9 个 i16。B45 的桩只有 `mov`/`cmp`/`beq`/`bra`/`jmp` 和寄存器搬运，**没有任何 store**；libsim 逐字节比对了 `ctx+0x1230` 与 `0x605ECECA` 跑前跑后，均未变化。
- **"四档同表"**：改成"按原厂指针查指纹"，vivid/natural→reala、muted→eterna、portrait→bleach，四档至少三套不同的 look（vivid 与 natural 共指针，见上文限制）。
- 换档是"下一次上传就生效"，不需要清缓存、不需要重启。

---

## 4. 插入点

上传器 `0x60479960` 的第二段（tone 相关）关键代码（stock）：

```
60479A01  mov (4,SP),a0            ; a0 = ctx
60479A03  add 0x420,a0
60479A07  mov (a0),d0              ; *(ctx+0x420)：0x400 B u32 块的源
60479A0A  beq 0x60479A59           ; 源为空 -> 只拷 tone 的路径（见 §10）
60479A0C  movbu (16,SP),d0         ; flag
60479A0F  cmp 0x0,d0
60479A11  bne 0x60479A1D           ; flag!=0 -> 路径 1
60479A13  mov (12,SP),a1           ; a1 = O
60479A15  mov (100,a1),d0          ; *(O+0x64)
60479A18  btst 0x2,d0
60479A1B  beq 0x60479A59           ; bit2=0 -> 只拷 tone 的路径
60479A1D  mov (8,SP),d2            ; d2 = dest 窗口
60479A1F  mov (a0),a3              ; a3 = *S+0x41C（0x400 B u32 块）
60479A21  mov (4,SP),a0            ; a0 = ctx
60479A23  add 0x400,d2             ; ← 钩子起点（5 B）
60479A27  add 0x1230,a0
60479A2B  mov (a0),d0              ; d0 = tone 指针  ← 桩跳回 0x60479A3A 前先走这里
60479A2C  mov d2,a1
60479A2E  add 0x400,d2
60479A32  cmp 0x0,d0
60479A34  beq 0x60479A4E
60479A36  mov (8,SP),d1
60479A38  mov (a0),a2              ; ← 原厂在这里取表指针；B45 在桩里把它换成我们的表
60479A3A  setlb                    ; 拷贝循环（a2 是 u16 源，d1 是 u16 目标，a1/d2 是 u32 目标）
```

钩子字节：`DC E5 B3 92 00`（disp = `0x60DA4E08 - 0x60479A23 = 0x92B3E5`）。`patch_check --jump` 复核 PASS。

## 5. 桩

`0x60DA4E08`，84 B，objdump 逐条：

```
60da4e08: fa c2 00 04   add   1024,d2        ; 复原被盖掉的 add 0x400,d2
60da4e0c: fa d0 30 12   add   4656,a0        ; a0 = ctx+0x1230
60da4e10: 70            mov   (a0),d0        ; d0 = 原厂 tone 指针（只读）
60da4e11: f1 e9         mov   d2,a1          ; 0x60479A2C，被绕过 -> 必须补
60da4e13: fa c2 00 04   add   1024,d2        ; 0x60479A2E，被绕过 -> 必须补
60da4e17: a0 00         cmp   0,d0
60da4e19: c8 3e         beq   60da4e57 <Lnull>
60da4e1b: fc cd 44 85 5d 60  mov 0x605D8544,d1
60da4e21: a4            cmp   d1,d0
60da4e22: c8 18         beq   60da4e3a <M1>
60da4e24: fc cd 44 89 5d 60  mov 0x605D8944,d1
60da4e2a: a4            cmp   d1,d0
60da4e2b: c8 17         beq   60da4e42 <M2>
60da4e2d: fc cd 44 91 5d 60  mov 0x605D9144,d1
60da4e33: a4            cmp   d1,d0
60da4e34: c8 16         beq   60da4e4a <M3>
60da4e36: f0 08         mov   (a0),a2        ; 未知模式：原样（重新读 = stock 语义）
60da4e38: ca 18         bra   60da4e50 <Lload>
60da4e3a: fc de 44 af 5d 60  mov 0x605DAF44,a2   ; 槽 22 reala
60da4e40: ca 10         bra   60da4e50 <Lload>
60da4e42: fc de 44 b3 5d 60  mov 0x605DB344,a2   ; 槽 24 eterna
60da4e48: ca 08         bra   60da4e50 <Lload>
60da4e4a: fc de 44 b5 5d 60  mov 0x605DB544,a2   ; 槽 25 bleach
60da4e50: 59 08         mov   (8,SP),d1      ; 0x60479A36
60da4e52: dc e8 4b 6d ff  jmp   60479a3a
60da4e57: dc f7 4b 6d ff  jmp   60479a4e
```

两条 `jmp` 的 disp 是用 `目标 - (桩址 + 偏移)` 表达式编出来的（`-0x92B418` / `-0x92B409`），objdump 与 `patch_check --jump` 双向确认落在 `0x60479A3A` / `0x60479A4E`。

### 5.1 用户伪码漏了两条指令

钩子盖到 `0x60479A27`，桩跳回 `0x60479A3A`，中间 `0x60479A2C mov d2,a1` 与 `0x60479A2E add 0x400,d2` 被跳过。而拷贝循环的两端是：

- `a1`（u32 目标起点）= 第一次 `add 0x400` 之后的 `d2`，循环跑到 `d2`（= 第二次 `add 0x400` 之后）为止；
- `d1`（u16 目标起点）= `(8,SP)`。

少了这两条，`a1`/`d2` 就是调用者的残值，真机上会写飞。桩里已补上，libsim 用例 D 端到端验证：`(8,SP)` 起的 0x400 B 窗口落进的是槽 22 的表、`(8,SP)+0x400` 落进的是 0x400 B u32 块，收尾 `D1 = dest+0x400`、`D2 = dest+0x800`，与 `docs/archive/one-offs/hook-abi.md` §4 的窗口表一致。

### 5.2 寄存器纪律

被允许改的：`d0`（指针）、`d1`（`(8,SP)` 与比对用）、`a2`（表指针）。`a0` 结束时等于 `ctx+0x1230`（stock 在 `0x60479A2B` 之后也是这个值）、`a1 = dest+0x400`、`d2 = dest+0x800`、`a3` 原封不动、`d3` 不碰。桩不碰 SP，不建栈帧。

## 6. 映射表

| `*(ctx+0x1230)` | 档位 | 换成 | 槽 | 槽地址 |
|---|---|---|---|---|
| `0x605D8544` | vivid / natural | reala_ace | 22 | `0x605DAF44` |
| `0x605D8944` | muted | eterna | 24 | `0x605DB344` |
| `0x605D9144` | portrait | bleach_bypass | 25 | `0x605DB544` |
| 其它 | 未知模式 | 原样（重新读指针） | — | — |
| `0` | 空指针 | 走原厂空分支 `0x60479A4E` | — | — |
| — | （astia 备用） | astia | 23 | `0x605DB144` |

四张表都过了 `tone_bytes` 校验（256 项、0–1023、单调）与 `retarget_tone`（相机口径索引 22→46 重采样），`T[46]` 实测 689 / 651 / 642 / 716。

## 7. 为什么桩不放 `0x605DEEB0`

任务书建议 `0x605DEEB0`（备选 `0x605DED44`），但实测这两个地址都**不是空槽**：

- `0x605DEEB0` 起 144 B 全是升序 u16（`d4 02 d7 02 da 02 …`），是槽 53（基址 `0x605DED44`）那张 tone 表的尾部（从 `tone[182]` 起）。
- 槽 53 不是死数据：`0x604B8AC3` 起把 `u16(obj+0x240)` 依次与 `0xB00..0xB05` 比较，`0xB04`/`0xB05` 两支在 `0x604B8B38` 把 `0x605DED44` 装进 `a3`，随后 `call 0x604B84A7,[d3,a2,a3],0x18` —— 这是 ART 滤影调表的选择链。
- `docs/AGENT-BRIEF-PITFALLS.md:14` 也记过这笔代价："0x605DED44 一带（tone 槽 53 内，≈200 B）……代价：Art 的 0xB04/0xB05 影调异常"。

任务要求 "i-Enhance / ART / Color Creator 与原厂一致"，所以 B45 改用 `docs/map/exec-map.md` 里早已验证过的口袋 `0x60DA4E08`（504 B 全 FF、0 个 u32 引用、B14b/B15 真机开过机），桩只占 84 B，止于 `0x60DA4E5C`，离装载器 `used_end 0x60DA5000` 还有 0x1A4 B。

## 8. 与 B38 / B41 / B43 的差别

| | B38 | B41 | B43 | B45 |
|---|---|---|---|---|
| 改 tone 表指针 | 写 `ctx+0x1230` | 不写 | 写 `ctx+0x1230` | **不写**，只在桩里换 `a2` |
| 动 `0x605ECECA` | 原地拷 9 个 i16 | 不动 | 不动 | **不动** |
| stash | 有 | 无 | 有 | **无** |
| 四档 | 同表 | 矩阵 | 同表 | 三套（按指纹） |
| 持久状态污染 | 有 | — | 有 | **无** |

libsim 的三条 no-write 断言（`ctx+0x1230` 不变、`0x605ECECA` 16 B 不变）就是给这件事上的锁。

## 9. 三道门

### 9.1 门 1：`audit_beta_pack.py`

```
$ python tools/audit_beta_pack.py build/B45_ptrpick.BIN
[OK ] B45_ptrpick.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        · matrix: 未改动（原厂 m0），跳过检查
exit=0
```

检查项：容器签名/型号/size、32 位字累加和、pool[0]、tone 区 256×u16 单调、pool 168 指针 0x200 对齐、色度块、矩阵 m0（本包未动，跳过）。

### 9.2 门 2：`patch_check.py`

三条远跳逐个复核（`--blob` 必须是**解码后的 payload**，容器 BIN 会误报"不是 DC 远跳"）：

```
$ python tools/patch_check.py --jump 0x60479A23 0x60DA4E08 --blob .tmp/b45/payload.bin
[PASS] 0x60479A23 → 0x60DA4E08
$ python tools/patch_check.py --jump 0x60DA4E52 0x60479A3A --blob .tmp/b45/payload.bin
[PASS] 0x60DA4E52 → 0x60479A3A
$ python tools/patch_check.py --jump 0x60DA4E57 0x60479A4E --blob .tmp/b45/payload.bin
[PASS] 0x60DA4E57 → 0x60479A4E
```

可达性（从函数入口线性走到插入点）：

```
$ python tools/patch_check.py --reach 0x60479960 0x60479A23
[ok  ] 0x6047996F `bne (0x60479972,PC)` → 不绕过
[ok  ] 0x60479987 `beq (0x604799b3,PC)` → 不绕过
[ok  ] 0x6047999B `bne (0x604799a1,PC)` → 不绕过
[ok  ] 0x604799A5 `bne (0x604799a8,PC)` → 不绕过
[ok  ] 0x604799AF `bne (0x604799b3,PC)` → 不绕过
[ok  ] 0x604799D7 `beq (0x60479a01,PC)` → 不绕过
[ok  ] 0x604799DE `bne (0x604799ea,PC)` → 不绕过
[FAIL] 0x604799E5 `btst 0x1,d0` 目标 0x00000001：从这条分支可以跳过插入点 0x60479A23
[ok  ] 0x604799E8 `beq (0x60479a01,PC)` → 不绕过
[FAIL] 0x60479A0A `beq (0x60479a59,PC)` 目标 0x60479A59：从这条分支可以跳过插入点 0x60479A23
[ok  ] 0x60479A11 `bne (0x60479a1d,PC)` → 不绕过
[FAIL] 0x60479A18 `btst 0x2,d0` 目标 0x00000002：从这条分支可以跳过插入点 0x60479A23
[FAIL] 0x60479A1B `beq (0x60479a59,PC)` 目标 0x60479A59：从这条分支可以跳过插入点 0x60479A23
exit=1
```

四条 FAIL 要分开看：

- **两条假 FAIL**（`0x604799E5`、`0x60479A18`）：`patch_check` 的 `BRANCH` 正则 `^(b\w+|jmp|bra)` 把 `btst 0x1,d0` / `btst 0x2,d0` 也当成条件分支，目标被读成 `0x1` / `0x2`。这两条不是分支，改不了控制流。
- **两条真绕过**（`0x60479A0A`、`0x60479A1B` → `0x60479A59`）：那是"只拷 tone"的孪生路径，`*(ctx+0x420)==0` 或（`flag==0` 且 `*(O+0x64)` bit2=0）时走它，**完全不经过钩子**。见 §10。

即：插入点本身是指令边界（工具先过了边界检查才逐条比分支）、在标准路径上线性可达（路径 1 的 8 条分支都不跳过它），`--jump` 三条全 PASS；唯一的结构性缺口是 §10 那条孪生路径。

改动区外 0 字节（`build_b45.py` 自检，独立复核过一遍）：

```
== 差异面 ==
  改动 1236 字节；区外 0 字节 -> OK
```

1236 B = 钩子 5 + 桩 82（尾部 2 B FF 与原值相同未计入）+ 槽 22/23/24/25 里真正变化的表项。逐区间落点：`0x60479A23..0x60479A28`、`0x605DAF44..0x605DB143`（槽 22）、`0x605DB146..0x605DB343`（槽 23 首项恰好相同）、`0x605DB344..0x605DB543`（槽 24）、`0x605DB544..0x605DB743`（槽 25）、`0x60DA4E08..0x60DA4E5B`（桩）。

### 9.3 门 3：libsim（`tools/em10_run.py`，跑的是本包解码后的 payload）

夹具：`SP=0x61E00800`、`A0=0x61E00000`（假 ctx）、`D2=0x61E02000`（dest 窗口）、`(8,SP)=dest`；`--poke 0x61E01230=<指针>` 写 `*(ctx+0x1230)`；`--code 0x60479900:0x200` + `--code 0x60da4e08:0x60`；dest/ctx 用 `--rw-any`，`0x605ECE00:0x200` 用 `--rw`（读回矩阵区）。

| 用例 | poke `*(ctx+0x1230)` | 断言 | 实测 |
|---|---|---|---|
| A | `0x605D8544`（vivid/natural） | `A2 == 0x605DAF44` | `0x605daf44` ✅ |
| B | `0x605D9144`（portrait） | `A2 == 0x605DB544` | `0x605db544` ✅ |
| C | `0x12345678`（未知） | `A2 == 0x12345678` | `0x12345678` ✅ |
| E（加测） | `0x605D8944`（muted） | `A2 == 0x605DB344` | `0x605db344` ✅ |
| F（加测） | `0`（空指针） | 落到 `0x60479A4E`，`A2` 不被碰 | `PC=0x60479a4e`、`A2=0x11111111` ✅ |
| D（端到端） | `0x605D8544` + 放行到 `0x60479A77` | 窗口内容 == 槽 22 表；`D1=dest+0x400`、`D2=dest+0x800` | 逐项一致 ✅ |

A/B/C/E 每次都同时断言：

- `status=returned`，`PC=0x60479A3A`；
- `A2` 等于期望表指针；
- `*(ctx+0x1230)` 跑完仍是 poke 进去的那 4 字节（A `44855d60`、B `44915d60`、C `78563412`、E `44895d60`）——**没有回写**；
- `0x605ECECA` 起 18 B 与 payload 原字节逐字节相同（`1301e5ff080009000901eeff0f001d00`）——**矩阵区没被碰**；
- `D2=0x61E02800`（= dest+0x800）、`A1=0x61E02400`（= dest+0x400）、`A0=0x61E01230` —— 寄存器纪律成立。

用例 D 更硬：它让真正的拷贝循环跑完 256 次迭代，`(8,SP)` 起的 0x400 B 窗口里落的正是槽 22 的表（前 16 项 `0, 0x1a, 0x35, 0x53, 0x72, 0x8b, 0xa3, 0xb9, 0xcf, 0xe4, 0xf8, 0x109, 0x119, 0x128, 0x139, 0x148`），`dest+0x400` 起落的是 0x400 B u32 块——说明桩补的两条被绕过指令位置正确。

夹具脚本 `.tmp/b45/gate3.py`（探针不入库），报告 `.tmp/b45/gate3_report.json`：`ALL PASS`。

## 10. 已知未覆盖：孪生路径 `0x60479A59`

`*(ctx+0x420)==0`（u32 块源为空）或（`flag==0` 且 `*(O+0x64)` bit2=0）时，上传器走 `0x60479A59`：

```
60479A59  mov (4,SP),a0
60479A5B  add 0x1230,a0        ; 5 B 钩子的备选点
60479A5F  mov (a0),d0
60479A60  cmp 0x0,d0
60479A62  beq 0x60479A77
60479A64  mov (8,SP),a1
60479A66  mov (a0),a2          ; 直接从原厂指针取表
60479A68  mov a1,a3 ; add 0x400,a3 ; setlb ; 256×u16 步长 4 写进 (8,SP)
```

这条路径**不经过钩子**，所以它上传的仍是原厂 tone 表。后果不是污染，而是"这次上传没换成我们的 look"。

判断依据（为什么本包先按路径 1 交付）：

- 真机 trace（`docs/archive/one-offs/hook-abi.md:310`）记的是 `O+0x64 = 2`，即 bit2 置位 → 走路径 1；
- 真机命中的是 `0x60479A27`（`docs/firmware/beta/B20-keyprobe.md:61`，拷贝循环跑满 256 项）；
- `docs/archive/one-offs/hook-abi.md` §4 的 13/13 窗口实测也都是路径 1 里的那次 tone 拷贝。

**备用方案（未写进本包，等真机证据）**：若真机上出现"部分场景/部分帧回原厂色调"，在 `0x60479A5B` 加第二个 5 B 钩子（`FA D0 30 12` + `70` = `add 0x1230,a0` + `mov (a0),d0`），桩加一个入口：重放这两条 → `cmp 0x0,d0` / `beq 0x60479A77` → 同一套指纹换 `a2` → `mov (8,SP),a1` → `jmp 0x60479A68`。桩还有 0x1A4 B 空间，够。

## 11. 真机自检步骤（未执行，留给出包后）

1. 刷入 `build/B45_ptrpick.BIN`（官方升级流程；包 sha256 与本文一致）。
2. 开机，P/A/S/M 任一档，超控面板里依次选 picture mode：vivid / natural / muted / portrait，同一场景各拍一张：
   - vivid 与 natural 应**相同**（同一个原厂指针 → reala）；
   - muted 应明显不同于 vivid（eterna，更高的中间调、更平）；
   - portrait 应明显不同于前两者（bleach，去饱和 + 高对比）；
   - 换档后立刻取景/拍摄就应变，不需要重启。
3. 关机重开再拍一组：四档应与第 2 步完全一致（本包改的是固件里的表，不依赖运行期状态）。
4. 回归检查原厂功能（本包承诺不动它们）：
   - i-Enhance（含各档强度）；
   - ART 滤镜，特别是 `u16(obj+0x240) == 0xB04 / 0xB05` 那两类（它们的影调表槽 53 在 `0x605DED44`，B45 一个字节没碰）；
   - Color Creator / 色彩创造。
5. 若第 2 步里某一档**没有变化**：先怀疑 §10 的孪生路径（该档 `*(ctx+0x420)` 为空），按备用方案加第二钩；不要改回"写指针"的老做法。

## 12. 回滚

- 刷回 `stock/OLY_E_120_1400_0000_0000.BIN`（sha256 以 `stock/` 里那份为准），流程与刷 B45 相同。
- 本包只改 blk0 里三处区间（钩子 5 B、桩 84 B、槽 22–25 各 0x200 B），没有任何持久状态/校准数据，回滚不需要额外清理。
- 离线复核：`python tools/audit_beta_pack.py <包>` 应 `[OK ]`；差异面应只剩上面这些区间。

## 13. 文件与复现

| 文件 | 说明 |
|---|---|
| `build/B45_ptrpick.BIN` | 69,599,232 B，sha256 `5170cadf6424c74cc5db27a17c106cee57da4402579de380db85603aaad297ee` |
| `tools/build_b45.py` | 一键构建 + 自检（`--force` 覆盖，`--dry-run` 只出 `.s`/patch） |
| `.tmp/b45.patch` | 交给 `tools/mkpatch.py` 的补丁行（ASCII 注释） |
| `.tmp/b45/stub.s` / `stub.dis` | 桩源码与反汇编 |
| `.tmp/b45/payload.bin` | 解码后的 payload（`patch_check --blob` / `em10_run --image` 都用它） |
| `.tmp/b45/gate3.py` / `gate3_report.json` | libsim 夹具与报告（探针，不入库） |

复现：

```bash
cd /g/em10fw
python tools/build_b45.py --force
python tools/audit_beta_pack.py build/B45_ptrpick.BIN
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import oly_container as oc
open('.tmp/b45/payload.bin','wb').write(oc.parse(open('build/B45_ptrpick.BIN','rb').read())[0].payload)
PY
python tools/patch_check.py --jump 0x60479A23 0x60DA4E08 --blob .tmp/b45/payload.bin
python .tmp/b45/gate3.py
```

payload sha256 = `a9d74a415c6a33bbb1d5c921ebde33fdcdbda85c5573ae4100a83fc8c3d0fcfc`（四次构建一致，构建确定性）。
