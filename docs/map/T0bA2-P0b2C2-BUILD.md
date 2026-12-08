# T0bA2-P0b2-C2 构建报告（APP1 照片门控 + JPEG close 之后只读 LOOKS/P4TEST）

状态：**离线构建完成**，本报告逐条回应 t82 的 F1–F6；十道检查全部**实跑**（含 `patch_check --reach`
的两条结果，其中 `0x604633A8` 那条**是 FAIL**，见 §6）。未写卡、未刷机、未推送。

设计依据：`docs/map/T0bA2-P0b2C-DESIGN.md`（本任务已按 C2 语义更新 §3/§4/§6）；
审核依据：`docs/map/T0bA2-P0b2C-AUDIT.md`（t82，FAIL）。
本包仍然**只读**：不写 tone / 矩阵 / 色度，不装 P40b，不写 `0x605F2600..0x605F2674`。

| 产物 | 值 |
|---|---|
| `build/T0bA2-P0b2C2.BIN` | 69,599,232 B，sha256 `a2000d7de7d2d144c8e400c14451f18a66905b5f4f4873eaa5047988dbd911f5` |
| `build/T0bA2-P0b2C2.allow.json` | 5 段白名单（hook_close / hook_app1 / code1 / code2 / data） |
| `build/T0bA2-P0b2C2.model.json` | 7 条预测 / 7 个可读出量（含 `audit_response`） |
| `build/T0bA2-P0b2C2.BIN.sim.json` | libsim **11 用例 / 76 项检查 / rc=0**，schema `em10fw/p4t0c2/sim/1` |
| `.tmp/t83/build_p0b2c2.py` | 生成器（由 `.tmp/t83/make_build.py` 从 `.tmp/t81/build_p0b2c.py` 派生） |
| `.tmp/t83/sim_p0b2c2.py` | libsim harness（由 `.tmp/t83/make_sim.py` 派生） |

---

## 1. 结论与 t82 逐条回应

C2 与 C 的唯一区别是**加了照片身份门控**：APP1 轻钩只把 `SHOT_ACTIVE` 置 1（1 B 写，不读卡），
close 桩在重发 stock close 之后，只有 `close 返回 0` **且** `SHOT_ACTIVE==1` 才读；
读成功后**才**置 latch 并清 active。

| t82 发现 | 等级 | C2 的处理 | 证据 |
|---|---|---|---|
| **F1** 首次 close 不保证是照片 JPEG | high | 加 APP1 轻钩 `SHOT_ACTIVE`（数据 `0x605F2A3B`）；close 门控要求 `d0==0 && active==1`，读前清 active | `non_jpeg_close` 用例：open/read 增量 0、记录保持模板；`cap_t0c2_layout` 检查两个钩都落在 code1 |
| **F2** latch 在读成功前就置位 | high | latch 改到 loader **返回 d0==0 之后**才写 `0x31`；失败不置位 | `latch_after_fail_retry`：首张 `E=02`、latch=0；卡恢复再拍 `E=00`、latch=0x31 |
| **F3** `--reach` 实测 FAIL 而报告称全绿 | medium | 本报告**如实列出**：`--reach 0x604633A8 0x60463499` = FAIL rc=1（7 条分发器分支跳过插入点，属预期）；`--reach 0x60463488 0x60463499` = PASS | §6 表 |
| **F4** 用例/检查数写错 | low | 本报告写实测值 11 / 76（C 报告号亦按实测改为 8 / 32，见 §6 末注） | `sim.json` `cases[*].checks` |
| **F5** close 返回值不参与「是否读」 | low | close 桩第一条门控就是 `cmp 0,d0; bne Lctail`，失败直接跳过读 | `close_fail` 用例：记录保持模板、open/read 增量 0、active 未消耗 |
| **F6** diff 只在 allow 内 | info | `second_verify` 复核：95 段 / 1167 B，全在 5 段白名单内 | §6 表 |

---

## 2. 布局与字节

| 段 | 起始 | 长度 | 预算 | 内容 |
|---|---|---|---|---|
| hook_close | `0x60463499` | 5 B | — | `dc ec ef 18 00`（jmp `0x605F2485` = `Lclose`），stock 原 5 B `cd 9c 0b 30 0c`（`call 0x60464035,[a2,a3],0x0c`） |
| hook_app1 | `0x604F8F4E` | 8 B | — | `dc 22 95 0f 00` + 3 B 零填充（jmp `0x605F2470` = `Lap1`），stock 原 8 B `43 1c f1 d0 fa c0 bc 00` |
| code1 | `0x605F2470` | **396 B** | 400 B | `Lap1`(21 B) / `Lclose` / `Lctail` / 助手 `Hx1 Hx2 Hx4 Hse` / `Lp4` / `Lacrc` |
| — | `0x605F2600` | 116 B | — | **P40b 保留，未写**（字节等同 stock） |
| code2 | `0x605F2674` | **729 B** | 908 B | loader（SELECT / LOOKS 头+槽 / P4TEST） |
| data | `0x605F2A00` | 272 B | 272 B | 哨兵 / 路径 / `D_SEL` / `D_LATCH=+0x3A` / `D_ACTIVE=+0x3B` / `D_HDR` / `D_SLT` / `D_TPL` |

零区占用 **1410 / 1684 B**（余 274 B）。code1 标签：`Lap1=0x605F2470`、`Lclose=0x605F2485`、
`Hx1=0x605F24F7`、`Hx2=0x605F250C`、`Hx4=0x605F2534`、`Hse=0x605F2554`、`Lctail=0x605F24C9`、
`Lacrc=0x605F25CD`。两条尾跳：`jmp @0x605F24F2 -> 0x6046349E`（close 返回点）、
`jmp @0x605F2480 -> 0x604F8F56`（APP1 返回点）。

---

## 3. 代码流程

### 3.1 `Lap1`（`0x605F2470`，21 B）：只置 SHOT_ACTIVE

```
mov a0,(28,sp)              # 复刻 stock 第一条（43 1c）
mov 0x31,d1
movbu d1,(0x605F2A3B)       # SHOT_ACTIVE = '1'（绝对地址 store：FC 86 3B 2A 5F 60）
mov a0,d0
add 0xbc,d0                 # stock 在 0x604F8F56 前要 d0 = a0 + 0xbc
jmp 0x604F8F56
```

不读卡、不写 EXIF、不动 sp、不改其它寄存器（`d1` 在 stock 该点已被覆盖，无需保存）。

### 3.2 `Lclose`（`0x605F2485`）：先重发 close，再四道门控

```
add -0x20,sp
mov d0,(4,sp) / mov d1,(8,sp) / mov d2,(0x0c,sp)
mov d3,(0x10,sp) / mov a2,(0x14,sp) / mov a3,(0x18,sp)
call 0x60464035,[a2,a3],0x0c     # 原样重发 stock close（不碰 d0）
mov d0,(4,sp)                    # 保存 close 返回值
cmp 0,d0 ; bne Lctail            # 门控①：close 失败 → 不读、不动 active/latch
mov 0x605F2A00,a2                # DATA base
movbu (0x3b,a2),d0 ; cmp 0,d0 ; beq Lctail   # 门控②：非照片 close → 不读
clr d0 ; movbu d0,(0x3b,a2)      # 读之前清 active（一次性）
movbu (0x3a,a2),d0 ; cmp 0,d0 ; bne Lctail   # 门控③：本 boot 已成功读过
call 0x605F2674,[],0x04          # loader，d0=0 成功 / 1 失败
cmp 0,d0 ; bne Lctail            # 门控④：读失败 → 不置 latch（下一张重试）
mov 0x31,d0 ; movbu d0,(0x3a,a2) # 只有读成功才置 latch
Lctail:
  24 字拷贝 D_TPL(0x605F2AB0) -> EXIF(0x61894CA4)
  恢复 d2/d3/a2/a3；mov (4,sp),d0；add 0x20,sp
  jmp 0x6046349E                 # stock close 的返回点
```

门控顺序是刻意的：close 失败时**不**消耗 active（同一张的其它 close 之后仍可补读），
非照片 close 也**不**消耗 active（留给真正的照片 close）；只有"确实是照片 + close 成功"
才把 active 清掉。

### 3.3 loader（`0x605F2674`，729 B）

与 C 相同：`add -0x38,sp` → 哨兵 `0x605F2A00==0xDEADBEEF` → 盘符 A..F：
`SELECT.TXT` 定 `F`，`LOOKS<F>.BIN` 读 64 B 头（8 项结构检查 → `H`，短读 `E=09`），
头 CRC（调 code1 `Lacrc`，`[a2,a3],0x04`）→ `C`/`X`（8 位十六进制），H/C 不符 `E=0D` 且 `X=00000000`；
`default_slot<4` 否则 `E=0B`；跳 `default_slot×32` B 读槽表项（`L=slot+1`、`K=SLT[0x10]`，
`payload_len==0x280 && payload_off+0x280<=0xB40` 否则 `E=0A`）；**不做 640 B payload CRC**（无 `0C`）；
`Lp4` 读 `P4TEST.BIN` 16 B（`E=03/04`），成功时把 16 B 的 little-endian u16 累加和写 `D_U`。

**C2 新增**：`Ldone` 末尾把「本次是否成功」作为返回值交回 close 桩——
`mov (D_CTRL),d3 ; asr 24,d3 ; clr d0 ; cmp 0,d3 ; beq Lrok ; mov 1,d0 ; Lrok: mov d0,(0x34,sp)`，
恢复段 `mov (0x34,sp),d0`（帧 0x38，0x34 空闲）。

### 3.4 记录（96 B @ `0x61894CA4`）

模板（构建期写入 `0x605F2AB0`）：

```
T0bA2C2 F=. H=. C=. X=........ L=. K=.. P=. S=.... E=.. U=.... R=16 D=PC2
```

`R=16`（读到的 P4TEST 字节数）与 `D=PC2` 是**字面量**，永远不变；
`S=0001` 只在**成功路径**写入，失败路径保持 `....`（C 版无条件写 `0001`，C2 收紧）。

| 字段 | 来源 | 取值 |
|---|---|---|
| `F` | SELECT.TXT 内容 | 1 / 2 / 0（无） |
| `H` | 8 项头结构检查 | 1 / 0 |
| `C` | 头 CRC vs `HDR+0x24` | 1 / 0 |
| `X` | 头 CRC 计算值 | 8 位十六进制；`C=0` 时 `00000000` |
| `L` | `default_slot+1` | 1..4 / 0 |
| `K` | 槽表项 `+0x10`（look id） | 01..04 / 00 |
| `P` | 盘符扫描序号 | 0 = 首路成功，6 = 六路全失败 |
| `S` | 成功标记 | `0001`（成功）/ `....`（未成功） |
| `E` | 错误码 | 见 §5 |
| `U` | P4TEST 16 B sum16 | e.g. `014A` / `0000` |

---

## 4. 与 C / P0b / P0 的差别

| | P0 | P0b | P0b2-C | **P0b2-C2** |
|---|---|---|---|---|
| 触发点 | `[firmup]` `0x60EB8592` | 挂载 `0x6056A10B` | JPEG close `0x60463499` | JPEG close（**加 APP1 门控**） |
| 是否读卡 | 是（挂载后） | 是（挂载后） | 是（**任意** close 后） | 是（**照片** close 成功后） |
| APP1 钩 | 记录轻钩（8 B） | 记录轻钩（8 B） | 无 | **只置 SHOT_ACTIVE（8 B，不读卡）** |
| latch | 每 boot | 每 boot | 每 boot（读之前置位） | 每 boot（**读成功才置位**） |
| 记录 | `D=P4R` | `D=P4R` | `D=P4C` | `D=PC2` |

---

## 5. 错误码与门控语义

| 码 | 含义 | 是否写表 | 是否影响拍照 |
|---|---|---|---|
| `00` | 成功 | **不写**（本包只读） | 否 |
| `02` | 六路都打不开 SELECT / LOOKS | 不写 | 否 |
| `03` | P4TEST 打不开 | 不写 | 否 |
| `04` | P4TEST 短读 | 不写 | 否 |
| `09` | LOOKS 头短读 | 不写 | 否 |
| `0A` | 槽表项 payload 约束不满足 | 不写 | 否 |
| `0B` | `default_slot>=4` 或槽表项短读 | 不写 | 否 |
| `0D` | 头结构或头 CRC 不符 | 不写 | 否 |
| `EE` | 哨兵不是 `0xDEADBEEF` | 不写 | 否 |

本包**没有** `0C`（不校验 payload CRC）。

---

## 6. 门禁（全部实跑，逐条贴结果）

| 门 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/T0bA2-P0b2C2.BIN` | `MODEL_OK`（7 预测 / 7 可读出） |
| patch_check `--run` | `python tools/patch_check.py --run build/T0bA2-P0b2C2.BIN .tmp/t83/t0ba2p0c2_check.json` | `[ALL PASS]`（两处 insert；close 段与 APP1 段均线性、无跳过分支） |
| patch_check `--reach`（分发器符号） | `python tools/patch_check.py --reach 0x604633A8 0x60463499` | **`FAIL` rc=1**：7 条分支跳过插入点（`0x604633C2 jmp 0x60463CA5`、`0x604633E5 jmp 0x60463CA5`、`0x60463432 bra 0x604634B1`、`0x60463445 jmp 0x604634C9`、`0x60463459 jmp 0x604634E1`、`0x6046346D jmp 0x604634F9`、`0x60463486 bra 0x604634FE`）——这些是**同一分发器的其它命令**分支，不是 close 路径 |
| patch_check `--reach`（close handler） | `python tools/patch_check.py --reach 0x60463488 0x60463499` | `PASS`（handler 入口 → 插入点线性） |
| patch_check `--reach`（APP1 钩自身） | `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E` | `PASS` |
| check_stub_region | `python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 396` | `STUB_OK`（段3，余量 457616 B） |
| check_stub_region | `python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F2470 --need 729` | `STUB_OK`（余量 457100 B） |
| second_verify | `python tools/second_verify.py build/T0bA2-P0b2C2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C2.allow.json` | `PASS`（block=0, warn=0；95 段 / 1167 B 全在 5 段内；tone 槽无改动） |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA2-P0b2C2.BIN` | `[OK]`（m0 未改动） |
| verify_caps | `python tools/verify_caps.py --pkg p4t0c2 --bin build/T0bA2-P0b2C2.BIN` | `CAPS_OK 5/5`（block0 1167 B / 95 runs，全在 5 段） |
| libsim | `python .tmp/t83/sim_p0b2c2.py` | **11/11 用例、76 项检查、rc=0** |

`--reach 0x604633A8` 这条**不通过**不是本包的缺陷，而是"分发器有 7 条命令分支"的事实；
把它写成"全绿"就是 t82 F3 的错误。真正的路径证明是 `0x60463488 → 0x60463499` 那条 `PASS`，
再加上 `0x60463488` 就是 `[AVM_FILE_IF] CMD:CLOSE` 的 handler（命令表 `0x605CDF28` id `0x80`）。

> C 版报告的 26 项检查是笔误，实测 32 项；C2 报告的数据一律取自 `sim.json`。

### 6.1 libsim（注入假设，**不是真机证据**）

| 用例 | 状态 | 记录 / 关键断言 |
|---|---|---|
| `close_ok` | breakpoint | `T0bA2C2 F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=00 U=014A R=16 D=PC2`；latch=0x31、active=0 |
| `non_jpeg_close`（未走 APP1） | breakpoint | 记录保持模板 `F=. … S=.... E=..`；open/read 增量 **0**；active **0x31 未被消耗** |
| `close_fail`（close 返回非 0） | breakpoint | 记录保持模板；open/read 增量 **0**；active 仍 0x31 |
| `latch_after_fail_retry` | breakpoint ×2 | 首张（`flags=1` 打不开 LOOKS）→ `E=02`、latch=**0**、active=0；卡恢复后再拍 → `E=00`、latch=**0x31**、读到数据 |
| `second_photo_close` | breakpoint | 记录不变；增量 `{open:0, read:0, close:0, stkclose:1}` |
| `no_card` | breakpoint | `F=0 H=0 C=0 X=00000000 L=0 K=00 P=6 S=0001 E=02 U=0000` |
| `no_looks` | breakpoint | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=6 S=0001 E=02 U=0000` |
| `short_header` | breakpoint | `F=1 … P=0 S=0001 E=09` |
| `bad_header_crc` | breakpoint | `F=1 H=1 C=0 X=00000000 … E=0D` |
| `p4_missing` | breakpoint | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=03 U=0000` |
| `sentinel_cleared` | breakpoint | `F=0 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=EE U=0000` |

每个用例另查：`record == golden`（逐字符）、`tone 窗口 0 字节变化`、
`BADORDER=0`（读必须发生在 stock close 返回之后）、latch / active 字节终值。

---

## 7. 真机验收条款（t76 F1，本任务**未执行**）

1. 卡根放 `SELECT.TXT`(`1`)、`LOOKS1.BIN`、`P4TEST.BIN`；连拍 5 张；
2. 不重启、不死机、JPEG 全部可解码；
3. 第 1 张 EXIF 无记录（`APP1` 段不是 `T0bA2C2`），第 2–5 张出现记录；
4. **C2 新增判读**：若第 2–5 张里出现"记录缺失但相机正常"，说明 active 门控没命中
   （APP1 钩位不对或 EXIF 写入在 APP1 之前）；若出现"记录里 `E=` 非 00"，说明 close 后读卡失败，
   但**照片仍应完好**——这正是本包要证明的"只读探针不阻断拍照"。
5. 回滚：恢复 5 B（`0x60463499`）+ 8 B（`0x604F8F4E`）即可；`second_verify` 对 stock 复核 block=0。

---

## 8. 未证清单（不得当成已证）

1. **`0x60463499` 是每张照片 JPEG 的 close**：仍来自静态调用图 + 命令表；active 门控已经把
   "任意 close 都读"缩到"照片窗口内的 close"，但"照片窗口 = APP1 之后、close 之前"仍需真机确认。
2. **`0x604F8F4E` 在照片路径上每张都执行且早于 close**：P0/P0b 时代 APP1 轻钩只在 P0b 装过，
   没有真机采样；第 3 条验收就是它的验证。
3. **close 后 `fileif` 是否可重入**：mock 只证明本包代码在 close 返回后调用、且不重入自身的
   open/read/close 序列（`BADORDER=0`）；真机文件服务是否允许，未证。
4. **记录"晚一张"**：照旧（close 后写 EXIF，若该张 EXIF 已封装则落下一张）。
5. **真机 `U=`**：`014A` 是 libsim 的 `P4TEST.BIN` 内容决定，真机取决于卡上文件。
6. **`P` 语义**：盘符扫描序号；真机正常应为 0。
7. **mock 的 fileif 语义**：路径第 4 字节分派、句柄 id 1/2/3 都是注入假设。
8. **`S=0001` 与 `R=16` 是实现选择**（`S` 不做计数、`R` 用字面量），不是设计原文。

---

## 9. 复现

```bash
cd /g/em10fw
python .tmp/t83/build_p0b2c2.py      # 重新生成 BIN / allow / check
python tools/model_gate.py --pkg build/T0bA2-P0b2C2.BIN
python tools/patch_check.py --run build/T0bA2-P0b2C2.BIN .tmp/t83/t0ba2p0c2_check.json
python tools/patch_check.py --reach 0x604633A8 0x60463499   # 预期 FAIL（7 条分发器分支）
python tools/patch_check.py --reach 0x60463488 0x60463499   # 预期 PASS
python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 396
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F2470 --need 729
python tools/second_verify.py build/T0bA2-P0b2C2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C2.allow.json
python tools/audit_beta_pack.py build/T0bA2-P0b2C2.BIN
python tools/verify_caps.py --pkg p4t0c2 --bin build/T0bA2-P0b2C2.BIN
python .tmp/t83/sim_p0b2c2.py        # libsim 11 用例
```

---

## 10. 未做

- 没有写卡、没有刷机、没有推送；
- 没有做真机验收（§7）；
- 没有把 P0b2-C2 的 tone 写入能力加回来（本包只读；写表是 P1/P2 的事）；
- 没有改 `tools/verify_caps.py` 里既有 p4t0b / p4t0c 的常量（只追加 p4t0c2 一档）。
