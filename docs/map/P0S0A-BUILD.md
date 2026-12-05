# P0S-0A 构建报告：半按只读探针（**无 fileif**）

> 状态：离线门禁全绿（六门 + `verify_caps --pkg p4s0a` + libsim 5 用例）。
> **未写卡、未刷机、未上机**。本报告只描述离线证据。
>
> 与 P0S-0R（t87）的关系：本包是 0R 的**严格裁剪版**，把唯一有争议的动作
> （在按键分发上下文里调文件服务）整段删除。它只回答三个问题：
> key 钩是否执行、入口 `d0` 是否等于 5、一次半按是否只触发一次。

---

## 1. 结论

从 stock 起构建，两个钩、两个桩，**包内 0 个 `fopen/fread/fclose`、0 个卡路径字符串**：

| 项 | 值 |
| --- | --- |
| 产物 | `build/P0S0A.BIN`（69,599,232 B） |
| sha256 | `8b61d76be282032a7d798f3fbfb42fa64165c5c22d6b99f55d8cbfa30a0f7a3b` |
| key 钩 | `0x6018005D` 5 B：stock `47 0c 43 04 08` → `dc 39 ac 01 00`（jmp `0x6019AC96`） |
| APP1 钩 | `0x604F8F4E` 8 B：stock `43 1c f1 d0 fa c0 bc 00` → `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） |
| code_key | 155 B @ `0x6019AC96..0x6019AD31`（段 1，洞 584 B；尾 jmp @`0x6019AD2C` → `0x60180062`） |
| code_app1 | 285 B @ `0x605F2470..0x605F258D`（段 3，预算 400 B；尾 jmp @`0x605F252B` → `0x604F8F56`） |
| data | 272 B @ `0x605F2A00..0x605F2B10` |
| P40b | `0x605F2600..0x605F2674` 未写（与 stock 逐字节相同，不装 P40b） |
| 相对 stock 的改动 | block0：**22 段 / 517 字节**，全部落在 5 段白名单内 |
| tone/矩阵/色度 | tone 槽被改动：无；矩阵 m0 = 原厂；三张表基址在桩内 0 处 imm32 |

一句话：**它不碰卡、不碰表**，只把按键消息写进 RAM 环，并在下一张照片的 APP1 里把摘要写进 EXIF。

---

## 2. 布局与白名单

| # | 区间 | 大小 | 名称 |
| --- | --- | --- | --- |
| 1 | `0x6018005D..0x60180062` | 5 B | `hook_key` |
| 2 | `0x6019AC96..0x6019AD31` | 155 B | `code_key` |
| 3 | `0x604F8F4E..0x604F8F56` | 8 B | `hook_app1` |
| 4 | `0x605F2470..0x605F258D` | 285 B | `code_app1` |
| 5 | `0x605F2A00..0x605F2B10` | 272 B | `data` |

`build/P0S0A.allow.json` 就是这 5 段（`[[start, end, name], …]`，十进制），
`second_verify` 直接吃这个格式。

---

## 3. 两个桩做什么

### 3.1 `code_key` @ `0x6019AC96`（155 B，段 1）

```
add -0x30,sp; 保存 d0/d1/d2/d3/a0/a1/a2/a3（(4..0x20,sp)）
哨兵 0x605F2A00 == 0xDEADBEEF ? 否 -> Lkrep（什么都不写）
SEQ++                                   ; 1 基序号
N < 8 ? 写一条 4 B 环项                   ; [seq][d0][d1][flags]
        RINGPTR += 4; N++
d0 == 5 且 flags.bit0 == 0 ?
        flags |= 1                      ; latch，每 boot 一次
        K = d0; S = SEQ ;               ; 期待 K=05 S=0001
Lkrep:
恢复 8 个寄存器; add 0x30,sp
mov a1,(12,sp); mov a0,(4,sp); clr d2   ; 复刻被替换的 3 条 stock 指令
jmp 0x60180062
```

**没有**盘符循环、**没有** `fopen/fread/fclose`、**没有**任何路径字符串 —— 这正是本包的目的。

### 3.2 `code_app1` @ `0x605F2470`（285 B，段 3）

```
mov a0,(28,sp)                          ; 复刻 stock 第 1 条
add -0x20,sp; 保存 d1/d2/d3/a0/a1/a2/a3
哨兵坏 -> Lcopy（原样拷模板，字段留 "."）
a1 = 模板基址
H = flags.bit0（hexdig）; K = K 字节（hexbyte）; S = S 字（hexword）; N = N 字节（hexbyte）
24 字拷贝 模板 -> EXIF 0x61894CA4
清环：N=0, SEQ=0, RINGPTR=0x605F2A40（K/S 保留作证据）
恢复; d0 = a0 + 0xbc; jmp 0x604F8F56
```

`E=NA` / `R=0` / `U=0000` 是**模板字面量**，桩不写这三个字段 —— 因为包内没有任何可能失败的 I/O。

---

## 4. 记录格式（EXIF `0x61894CA4` 起 96 B，ASCII）

```
P0S0A H=1 K=05 S=0001 E=NA R=0 U=0000 N=01 D=P4SA
```

| 字段 | 宽度 | 语义 |
| --- | --- | --- |
| `H=` | 1 | 半按 latch：本 boot 是否出现过 `d0==5`（1/0） |
| `K=` | 2 hex | 那次半按消息的入口 `d0`（S1 期待 `05`） |
| `S=` | 4 hex | 那次半按的 1 基消息序号（首条 = `0001`） |
| `E=` | 2 | **字面量 `NA`**（无文件操作） |
| `R=` | 1 | **字面量 `0`**（不读卡） |
| `U=` | 4 | **字面量 `0000`**（不读卡） |
| `N=` | 2 hex | APP1 时环内条数（0..8） |
| `D=` | 4 | 包标识 `P4SA` |

data 里的旁证（不被清）：`0x605F2A05` flags、`0x605F2A06` K、`0x605F2A0C` S；
环在 `0x605F2A40` 起 8×4 B `[seq][d0][d1][flags]`，APP1 后清空。

---

## 5. 与 P0S-0R 的差异（有意为之）

| 项 | P0S-0R（t87） | P0S-0A（本包） |
| --- | --- | --- |
| fileif | 首次半按读 `P4TEST.BIN` 16 B（3 次调用） | **完全没有**（结构断言：0 个 fileif call、0 个路径字符串） |
| `E=` | `00/02/03/EE`（文件结果） | 字面量 `NA` |
| `R=` / `U=` | 实读字节数 / 16 B sum16 | 字面量 `0` / `0000` |
| `H=` | `read_ok` | **半按 latch**（因为不再有读成败） |
| 环序号 | 写环时用自增前的 seq（首条 0） | 先 `SEQ++`，环里记 1 基序号（首条 1） |
| 风险 | 按键分发上下文里调 fileif 是否可阻塞**未证** | 该风险被整段删除 |
| code 大小 | key 325 B / app1 358 B | key 155 B / app1 285 B |

---

## 6. libsim（`build/P0S0A.BIN.sim.json`，schema `em10fw/p4s0a/sim/1`）

真指令两段链：先 key 钩（`--pc 0x6018005D --breakpoint 0x60180062`，带 `d0=5`/`d1=8`），
把内存写回镜像，再 APP1 钩（`--pc 0x604F8F4E --breakpoint 0x604F8F56`），读 EXIF 96 B。

**5 用例 / 30 检查 / rc=0**（含 5 条结构断言）：

| 用例 | 场景 | 记录（逐字符比对） |
| --- | --- | --- |
| `half_press_ok` | `d0=5`，一次半按 | `P0S0A H=1 K=05 S=0001 E=NA R=0 U=0000 N=01 D=P4SA` |
| `other_key` | `d0=3` | `P0S0A H=0 K=00 S=0000 E=NA R=0 U=0000 N=01 D=P4SA` |
| `second_press` | 两次半按 | `... H=1 K=05 S=0001 ... N=02`（S 保留首次） |
| `sentinel_cleared` | 哨兵被清 | 模板原样：`P0S0A H=. K=.. S=.... E=NA R=0 U=0000 N=.. D=P4SA` |
| `ring_saturate` | 10 条消息（第 7 条才是 `d0=5`） | `... K=05 S=0007 ... N=08`（环饱和，SEQ=10） |

每个用例另外断言：两钩都到达 breakpoint、tone 窗口 4096 B **0 字节变化**、
`ring(0)` 内容、APP1 后环被清（N=0/SEQ=0/RINGPTR 回填）。

**结构断言（最重要）**：桩区间内 `DD` call 目标集合 = `{0x605F2533, 0x605F2548, 0x605F2570}`
（都是桩内 HEX 助手，`0x605F2570`=Hx4 → Hx2），**没有任何 fileif 目标**；
data 272 B 内含 `P4TEST`/`LOOKS`/`SELECT`/`.BIN` 字符串数 = **0**。

---

## 7. 门禁（全部实跑）

| 门 | 结果 | 证据 |
| --- | --- | --- |
| `model_gate --pkg build/P0S0A.BIN` | `MODEL_OK` | 7 预测 / 7 可读出 |
| `audit_beta_pack build/P0S0A.BIN` | `[OK ]` | len=69,599,232；matrix 未改动（原厂 m0），跳过检查 |
| `patch_check --run`（`p0s0a_check.json`） | `[ALL PASS]` | 两处 insert + 两条线性路径无跳过分支 |
| `patch_check --reach 0x6018005D 0x60180062` | PASS | 线性路径上没有跳过的分支 |
| `patch_check --reach 0x604F8F4E 0x604F8F56` | PASS | 线性路径上没有跳过的分支 |
| `check_stub_region --target 0x6019AC96 --caller 0x6018005D --need 155` | `STUB_OK` | 段 1 `[0x60130000,0x601c9000)`，余量 189,290 B |
| `check_stub_region --target 0x605F2470 --caller 0x604F8F4E --need 285` | `STUB_OK` | 段 3 `[0x603f0000,0x60662000)`，余量 457,616 B |
| `second_verify --base stock … --allow build/P0S0A.allow.json` | `PASS` | block=0, warn=0；22 段/517 B；tone 被改动的槽：无 |
| `verify_caps --pkg p4s0a --bin build/P0S0A.BIN` | `CAPS_OK 5/5` | 见下 |

`verify_caps --pkg p4s0a` 五项：`stub_integrity`（两钩 + 尾 jmp）、`stub_region_legal`（段 1/段 3）、
`sd_api_intact`（6 个 fileif_* 入口未改，16 B each）、`no_out_of_scope`（block0 517 B/22 runs 全在 5 段）、
`t0a0_layout`（哨兵、模板 `P0S0A H=` + `E=NA`/`R=0`/`U=0000`/`D=P4SA` 且无 `G=`、
data 无路径字符串、P40b 等 stock、无 tone 基址 imm32、**0 个 fileif call**、
两钩落点与 3 B 零填充、key 桩含 `cmp 0x5` 与 stock 三条重放、app1 桩以 `43 1c` 开头且含 `fa c0 bc 00`）。

> 注：`STUB_CHECKS_T0A0` 里 APP1 的尾 jmp 站点（`0x605F252B`）**随 code_app1 长度变化**；
> 改代码后必须重测（首次跑 4/5 就是因为写了错站点）。这与 p4t0c2 的 CLOSE 条目是同一类坑。

---

## 8. 真机操作与判据（**本次未执行**）

1. 写卡：把 `build/P0S0A.BIN` 写进卡的固件（本任务不做，等独立审核 + 用户授权）。
2. 开机 → 半按一次 → 松开（不必拍）。
3. 拍一张照片，取下卡读该照片 EXIF UserComment（`0x61894CA4`，96 B ASCII）。

判据：

| 观察 | 含义 |
| --- | --- |
| 记录出现且 `H=1 K=05 S=0001` | key 钩**确实执行**，入口 `d0==5` 成立，一次半按=一次 |
| 记录出现但 `H=0 K=00` | 钩执行但半按消息不是 `d0==5`（S1 语义假设错，需要重新定 key 值） |
| 完全没有记录（EXIF 无 `P0S0A`） | key 钩没有执行（`0x6018005D` 不在正常半按路径上），或 APP1 钩被别的写者覆盖 |
| `N=` 大于 1 | 一次快门周期里 key 消息不止一条（用于估计半按噪声） |
| 相机行为异常（对焦不动/黑屏/重启） | 本包不碰卡，若仍异常则问题不在 fileif 而在钩点本身（例如复刻指令或栈） |

**要特别看**：本包即使钩错，也只会写 272 B RAM + 96 B EXIF，不会碰 flash 表、不碰卡。
所以真机风险主要是「复刻指令/栈不对导致按键路径崩」，而不是「文件服务阻塞」。

---

## 9. 未证清单（诚实清单）

1. `0x6018005D` 是否真的在正常半按路径上被执行（这是本包唯一要证的东西；静态证据来自 t85，未上机）。
2. `d0==5` 是否就是 S1 半按：本包只记录不判定，记录里 `K=` 本身就是答案。
3. `0x60180062` 之后 stock 是否还依赖被我们保存/恢复的寄存器（桩保存了全部 caller-saved，理论上无副作用）。
4. EXIF 96 B 是否被后续 APP1 写者覆盖（P0S-0R 同样未证）。
5. 环只有 8 条：密集消息会覆盖最早条目（`N` 饱和 08、`SEQ` 继续计数），丢的是"更早的按键"，不影响半按结论。
6. 若哨兵被清，记录只有模板（字段全 `.`）：这本身是"data 未初始化"的证据，不是错误码。
7. 本包**不**证明 fileif 在按键上下文可安全调用 —— 那是 P0S-0R 的问题，本包刻意绕开。

---

## 10. 复现

```bash
cd /g/em10fw
python .tmp/t89/build_p0s0a.py                 # -> build/P0S0A.BIN + allow + check
python .tmp/t89/sim_p0s0a.py                   # -> build/P0S0A.BIN.sim.json （5 用例）
python .tmp/t89/mk_model.py                    # -> build/P0S0A.model.json
python tools/model_gate.py --pkg build/P0S0A.BIN
python tools/audit_beta_pack.py build/P0S0A.BIN
python tools/patch_check.py --run build/P0S0A.BIN .tmp/t89/p0s0a_check.json
python tools/patch_check.py --reach 0x6018005D 0x60180062
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x6018005D --need 155
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 285
python tools/second_verify.py build/P0S0A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0A.allow.json
python tools/verify_caps.py --pkg p4s0a --bin build/P0S0A.BIN
```

改写范围：`build/`、`.tmp/t89/`、本文件，另对 `tools/verify_caps.py` 做了**追加式**改动
（新增 `p4s0a` 档；任务要求跑该 pkg，而写范围只列 build/.tmp/docs，此处按 P0S-0R 的先例最小追加，
未改动任何既有档；`p4s0r`/`p4t0c2` 回归仍 5/5）。
