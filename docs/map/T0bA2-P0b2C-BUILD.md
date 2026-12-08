# T0bA2-P0b2-C 构建报告（JPEG close 之后只读 LOOKS/P4TEST）

状态：**C 版快照（已被 C2 取代）**。未写卡、未刷机、未推送。

> **取代说明（2026-11-23，t83）**：本包的 t82 发现 F1（任意 close 都读）、F2（latch 读之前置位）、
> F5（close 返回值不参与门控）已由 **P0b2-C2** 修掉，见 `docs/map/T0bA2-P0b2C2-BUILD.md`
> （APP1 轻钩只置 `SHOT_ACTIVE`、latch 改为读成功才置位、close 返回值参与门控）。
> 本文件保留为 C 版快照；下面 §6 的两处口径按实测更正。

设计依据：`docs/map/T0bA2-P0b2C-DESIGN.md`（73 行）。本包**只读**：不写 tone / 矩阵 / 色度，
不装 P40b，不写 `0x605F2600..0x605F2674`。

---

## 1. 结论

按设计把只读探查点从「开机挂载」（P0，`[firmup]`）与「正常挂载调用点」（P0b，`0x6056A10B`）
换成 **每张 JPEG 必经的 close 调用点** `0x60463499`。桩内：

1. 先**原样重发** stock 的 `call 0x60464035,[a2,a3],0x0c`（同一目标、同一 mask/frame）；
2. 把 close 返回值原样带回（stock 之后的 `bra 0x604634FE` 行为不变）；
3. close 返回后、且本开机首次（latch 字节 `0x605F2A3A`）时读
   `SELECT.TXT` → `LOOKS<F>.BIN`（64 B 头 + 32 B 槽表项）→ `P4TEST.BIN`（16 B）；
4. **无论读卡成功与否**都把 96 B 记录模板拷到 EXIF `0x61894CA4`，失败只留 `E=`，不阻断拍照。

时间语义：本张照片用旧表、下一张生效（设计 §风险表「记录晚一张」为**用户已接受**）。

产物：

| 文件 | 说明 |
|---|---|
| `build/T0bA2-P0b2C.BIN` | 69,599,232 B，sha256 `e749fec80d073f8dc669aa286edeedaa7be6cf6052574abfbc03b0037aecaadc` |
| `build/T0bA2-P0b2C.allow.json` | 4 段白名单（hook_close / code1 / code2 / data） |
| `build/T0bA2-P0b2C.model.json` | 5 条预测 / 6 个可读出量 |
| `build/T0bA2-P0b2C.BIN.sim.json` | libsim 8 用例 / 26 项检查 / rc=0 |
| `.tmp/t81/build_p0b2c.py` | 生成器（从 `.tmp/t79/build_p0b.py` 改造） |
| `.tmp/t81/sim_p0b2c.py` | libsim harness |

---

## 2. 布局与字节

| 区 | 地址 | 长度 | 预算 | 内容 |
|---|---|---|---|---|
| hook_close | `0x60463499` | 5 B | 5 B | `dc d7 ef 18 00` = `jmp 0x605F2470`（stock `cd 9c 0b 30 0c`） |
| code1 | `0x605F2470` | **356 B** | 400 B | `Lclose` + HEX/SETE 助手 + `Lp4` + `ACRC` |
| — | `0x605F2600` | 116 B | — | **P40b 保留，未写**（字节等同 stock） |
| code2 | `0x605F2674` | **712 B** | 908 B | loader（SELECT / LOOKS 头+槽 / P4TEST） |
| data | `0x605F2A00` | **272 B** | 272 B | 哨兵 / 路径 / 读缓冲 / 槽表项 / 模板 |

零区占用 `0x605F2470..0x605F2B10` 共 1340 B / 1684 B（余 344 B）。
code1 内标签：`Lclose=0x605F2470`、`Lctail=0x605F24A1`、尾 `jmp 0x6046349E` 在 `0x605F24CA`、
`Hx1=0x605F24CF`、`Hx2=0x605F24E4`、`Hx4=0x605F250C`、`Hse=0x605F252C`、`Lp4=0x605F2540`、
`Lacrc=0x605F25A5`（..`0x605F25D4`）。

数据布局（沿用 T0bL/T0bA/P0b，DATA=`0x605F2A00`）：
`D_SENT=+0x00`(0xDEADBEEF)、`D_CTRL=+0x04`（SETE 写 E 到最高字节）、
`D_PSEL=+0x08`（`A:\SELECT.TXT`）、`D_PLKS=+0x18`（`A:\LOOKS1.BIN`，[8]=家族字节）、
`D_PP4T=+0x28`、`D_SEL=+0x38`(2 B)、**`D_LATCH=+0x3A`**（专用 latch，不与 `D_SEL` 重叠）、
`D_HDR=+0x3C`(64 B)、`D_SLT=+0x7C`(32 B)、`D_U=+0xA0`、`D_F=+0xA2`、`D_H=+0xA3`、
`D_C=+0xA4`、`D_K=+0xA5`、`D_L=+0xA6`、`D_XCRC=+0xA8`、`D_SLOTIDX=+0xAC`、`D_TPL=+0xB0`(96 B)。

---

## 3. 代码流程

### 3.1 `Lclose`（`0x605F2470`，code1）

```
add -0x20,sp ; 保存 d0/d1/d2/d3/a2/a3
call 0x60464035,[a2,a3],0x0c     # 原样重发 stock close
mov d0,(4,sp)                    # close 返回值保存（尾部原样带回）
mov 0x605F2A00,a2                # DATA base
movbu (0x3A,a2),d0 ; cmp 0,d0 ; bne Lctail
mov 0x31,d0 ; movbu d0,(0x3A,a2) # latch = '1'（每 boot 一次）
call 0x605F2674,[],0x04          # loader
Lctail:
  a1 = D_TPL, a0 = EXIF, d1 = 24
  24 × (mov (a1),d0 ; mov d0,(a0) ; add 4,a1 ; add 4,a0)   # 96 B 记录
恢复 d0/d1/d2/d3/a2/a3 ; add 0x20,sp
jmp 0x6046349E
```

要点：
* **帧平衡**：`add -0x20,sp` ↔ `add 0x20,sp`；重发 close 用 `[a2,a3],0x0c`，与 stock 完全一致。
* **返回值不被污染**：`d0` 在 close 返回后立刻存 `(4,sp)`，读卡与拷记录都用别的寄存器，
  尾部再从 `(4,sp)` 取回。t79 的 A0 教训（loader 的 RA 会覆盖 `(0,sp)`）在这里不适用，
  因为不再把 close 返回值放在栈顶槽、也不再经过任何"调用前保存"。
* **latch 与 `D_SEL` 分离**：`D_SEL`（`0x2A38..0x2A39`）会被 `SELECT.TXT` 的 `"1\n"`/`"2\n"`
  覆盖成 `0x0A`；t78/t79 的 F1 正是把 latch 放在 `D_SEL+1` 导致第二次进入返回 `0x0A`。
  本包用 `+0x3A`，libsim 的 `second_close` 用例逐字节验证 latch=`0x31`、`D_SEL`=`31 0A` 并存。

### 3.2 loader（`0x605F2674`，code2，712 B）

* 哨兵 `0x605F2A00 == 0xDEADBEEF`，否则 `E=EE`；
* 盘符 A..F：`fopen A:\SELECT.TXT` 读 2 B 定家族 `F`（打不开 `F=0`），改 LOOKS 路径家族字节，
  `fopen A:\LOOKS<F>.BIN`，六路全失败 `E=02`；
* 读 64 B 头 → 8 项结构位（`EM10`/`LK01`/ver1/hsize`0x40`/slots4/slot_size`0x280`/
  payload_off`0x140`/file_size`0xB40`）→ `H`；短读 `E=09`；
* 段首共享 `ACRC`（`0x605F25A5`，poly `0xEDB88320`）算 `0x24` B 头 CRC → `C`，
  8 位十六进制存 `D_XCRC`；`H`/`C` 任一不符 → `E=0D` 且 `X` 留 `00000000`；
* `default_slot<4` 否则 `E=0B`；跳过 `default_slot×32` B 读 32 B 槽表项 → `L=slot+1`、`K=look_id`；
* `payload_len==0x280` 且 `payload_off+0x280<=0xB40` 否则 `E=0A`；
* **不做 640 B payload CRC 预检**（设计：本包无 `E=0C`）——这是与 P0/P0b 最大的差别，
  省掉 ~47k 条指令的一整遍读+CRC；
* 调 `Lp4` 读 `P4TEST.BIN` 16 B（打不开 `E=03`、短读 `E=04`），成功时把 16 B 的
  little-endian `u16` 累加和写进 `D_U`（LOOKS1 用例 = `0x014A`）；
* 写记录 `F/H/C/X/L/K/P/S/E/U`（`S` 恒 `0001`、`R` 为模板字面量 `16`），恢复寄存器、
  `add 0x38,sp`、`ret [],0x04`。

### 3.3 记录（96 B，`0x61894CA4`）

```
T0bA2C F=. H=. C=. X=........ L=. K=.. P=. S=.... E=.. U=.... R=16 D=P4C
```

| 字段 | 含义 |
|---|---|
| `F` | 家族 1/2（`0` = SELECT 没读到） |
| `H` | 头结构位 0/1 |
| `C` | 头 CRC 比对位 0/1 |
| `X` | 头 CRC 8 位十六进制（`C=0` 时 `00000000`） |
| `L` | 槽号 = `default_slot+1`（`0` = 没读到） |
| `K` | `look_id`（槽表 `+0x10`） |
| `P` | 盘符扫描序号 0..6（`6` = 六路全失败） |
| `S` | 恒 `0001`（latch：每开机只读一次） |
| `E` | 错误码（见 §5） |
| `U` | P4TEST 16 B 的 `sum16` |
| `R` | 恒 `16`（P4TEST 读到的字节数） |
| `D` | 包标记 `P4C` |

**没有 `G=` 字段**（不再有 APP1 轻钩）；`A=`/`N=`/`T=`/`M=`/`Q=` 也不在记录里——
设计 §3 只要求这 12 个字段，本包按设计执行。

---

## 4. 与设计的取舍（3 处，均可核对）

1. **`S` 恒 `0001` vs 设计「S 每 close +1」**：latch 每 boot 只跑一次 loader，若仍做 `S++`
   则第二次 close 会把 `S` 加 1 而没有任何新读取，读数会误导。故 `S` 写常量 `0001`，
   语义是「本开销一次读」，`F/H/C/L/K` 为空时由 `E=` 说明原因。报告与 model 都以此为准。
2. **`R` 宽度 2 字符**：设计示例 `R=16`，故模板字面量 `16`、不做运行时写；
   `A/N/T/M/Q` 不出现（见 §3.3）。
3. **`U=014A` 的取得**：`U` 是 P4TEST 16 B 的 `u16` 累加和，具体数值由卡上的
   `P4TEST.BIN` 内容决定；libsim 用 `4A 01 00…` 复现设计示例的 `014A`，
   真机数值以实测为准（`R=16` 只表示读到了 16 B）。

其它实现细节：`0x605F2600..0x605F2674` 是 P40b 的 116 B，本包**不写**；
`tools/verify_caps.py` 追加了 `--pkg p4t0c` profile（任务正文允许"必要时加 p4t0c profile"），
只增不改既有档位。

---

## 5. 错误码

| E | 含义 | 记录其余字段 |
|---|---|---|
| `00` | 成功 | F/H/C/X/L/K/P/S/U 全有 |
| `02` | 六路盘符都打不开 SELECT/LOOKS（无卡/文件缺失） | `F`、`P=6` |
| `03` | P4TEST 打不开 | F/H/C/X/L/K 仍保留 |
| `04` | P4TEST 短读（<16 B） | 同上，`U=0000` |
| `09` | LOOKS 头短读（<64 B） | `F=1` |
| `0A` | 槽表 `payload_len/payload_off` 越界 | F/H/C |
| `0B` | `default_slot>=4` 或槽表项短读 | F/H/C |
| `0D` | 头结构位或头 CRC 不符 | `X=00000000` |
| `EE` | 哨兵 `0x605F2A00 != 0xDEADBEEF` | 全 0 |

**没有 `0C`**：本包不做 payload CRC 预检（设计明确取消）。
所有失败路径都仍然写 96 B 记录，且 close 返回值原样带回 —— 「失败只写 `E=`，不阻断拍照」。

---

## 6. 门禁

| 门 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/T0bA2-P0b2C.BIN` | `MODEL_OK`（5 预测 / 6 可读出） |
| patch_check | `python tools/patch_check.py --run build/T0bA2-P0b2C.BIN .tmp/t81/t0ba2p0c_check.json` | `[ALL PASS]`（insert `0x60463499`→`0x605F2470`；线性路径无跳过分支） |
| check_stub_region | `python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 356` | `STUB_OK`（段3，余量 457616 B） |
| second_verify | `python tools/second_verify.py build/T0bA2-P0b2C.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C.allow.json` | `PASS`（block=0, warn=0；diff 全在 4 段内；tone 槽无改动） |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA2-P0b2C.BIN` | `[OK]`（m0 未改动） |
| verify_caps | `python tools/verify_caps.py --pkg p4t0c --bin build/T0bA2-P0b2C.BIN` | `CAPS_OK 5/5` |
| libsim | `python .tmp/t81/sim_p0b2c.py` | **8/8 用例、32 项检查、rc=0**（原文写 26 是笔误） |

> **更正（t82 F3/F4）**：本表原写「八道门禁全绿」，其中 `patch_check --reach` 一条并未实跑；
> 补跑结果：`--reach 0x604633A8 0x60463499` = **FAIL rc=1**（7 条分发器命令分支跳过插入点，属预期行为），
> `--reach 0x60463488 0x60463499` = PASS（close handler 入口 → 插入点线性）。
> libsim 检查项数实测 **32**（非 26）。C2 报告已按实测口径记录。

### 6.1 libsim（注入假设，**不是真机证据**）

| 用例 | 状态 | 记录 |
|---|---|---|
| `close_ok` | breakpoint | `T0bA2C F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=00 U=014A R=16 D=P4C` |
| `second_close` | breakpoint | 同 `close_ok`；计数增量 `{open:0, read:0, close:0, stkclose:1}`，`D0=0` |
| `no_card` | breakpoint | `F=0 H=0 C=0 X=00000000 L=0 K=00 P=6 S=0001 E=02 U=0000 R=16 D=P4C` |
| `no_looks` | breakpoint | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=6 S=0001 E=02 U=0000 R=16 D=P4C` |
| `short_header` | breakpoint | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=09 U=0000 R=16 D=P4C` |
| `bad_header_crc` | breakpoint | `F=1 H=1 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=0D U=0000 R=16 D=P4C` |
| `p4_missing` | breakpoint | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=03 U=0000 R=16 D=P4C` |
| `sentinel_cleared` | breakpoint | `F=0 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=EE U=0000 R=16 D=P4C` |

每个用例另查：`record == golden`（逐字符）、`tone 窗口 0 字节变化`、
`BADORDER=0`（读必须发生在 stock close 返回之后）。

---

## 7. 与 P0 / P0b 的差别

| | P0 | P0b | **P0b2-C** |
|---|---|---|---|
| 钩点 | `0x60EB8592`（firmup 的 file_mount） | `0x6056A10B`（正常挂载） | **`0x60463499`（JPEG close）** |
| 触发时机 | 开机挂载（正常拍照未证执行） | 每次挂载（24 个调用者） | **每张 JPEG 必达** |
| 记录 | `D=P4R`，G= 两阶段 | `D=P4R` | **`D=P4C`，无 G=** |
| payload CRC 预检 | 有（E=0C） | 有（E=0C） | **无** |
| `U=` | payload CRC 低 16 | 同左 | **P4TEST sum16** |
| `R=` | `000` | `000` | **`16`** |
| 栈 / 帧 | 挂载桩 frame `[d2,d3,a2],0x10` | 同左 | **close `[a2,a3],0x0c`** |
| 每 boot 次数 | latch `0x2A39`（与 D_SEL 重叠） | latch `0x2A3A` | **latch `0x2A3A`** |

---

## 8. 真机验收条款（t76 F1，本任务**未执行**）

只有离线门禁 + 独立审核 + 用户授权后才允许上卡；上卡后按以下条款验收：

1. **连拍 5 张**（同一场景，触发一次读取）：第 1 张记录为空（`F=.`/`E=..`），
   **第 2–5 张**出现完整记录（`F/H/C/L/K/E=00`，`R=16`）。
2. **不重启**：5 张全程无复位、无「卡错误」提示、菜单可正常返回。
3. **JPEG 完整可解码**：5 张照片都能在电脑上正常打开（无截断/无色块）。
4. **EXIF 可解析**：`UserComment` 里能看到 `T0bA2C …` 记录，96 B 完整。
5. **APP1 段完整**：照片 APP1 = `0xA3FE`（记录区未被破坏）。
6. 第 8 张之前不做「写表」验证：本包不写 tone/矩阵/色度，写表属于 P1，另案授权。

回滚：把 `0x60463499` 的 5 B 还原为 stock `cd 9c 0b 30 0c`（镜像里其余 4 段一起回滚），
用 `second_verify` 对 stock 复核 block=0 / warn=0。

---

## 9. 未证清单（不得当成已证）

1. **`0x60463499` 是"每张 JPEG 必经"**：来自静态调用图 + 设计文档，**没有真机 PC 采样**；
   连拍验收第 1 条就是它的验证。
2. **close 后 `fileif` 是否完全无锁**：close 返回时仍在文件服务命令分发器栈里；
   mock 只能证明"本包代码在 close 之后调用、且不重入自己的 open/read/close 序列"，
   不能证明真机文件服务允许这种重入。若真机表现为读失败，会以 `E=02/03` 落记录，不阻断拍照。
3. **记录"晚一张"**：本包在 close 返回后写 EXIF，若该张的 EXIF 已经封装落盘，
   记录会出现在**下一张**的 EXIF 里（设计 §风险表已接受）。
4. **真机 `U=` 数值**：`U` 是卡上 `P4TEST.BIN` 的 `sum16`，08/014A 只是 libsim 复现值。
5. **`P` 的语义**：盘符扫描序号，`6` = 六路全失败；真机上正常应为 0（A 盘）。
6. **mock 的 fileif 语义**：open/read/close 全是注入假设（路径第 4 字节分派、句柄 id 1/2/3），
   不代表真机 `fileif` 行为；`BADORDER` 只证明本包自己没提前读。
7. **`S=0001` 的取舍**（§4.1）与 `R` 字面量（§4.2）是**实现选择**，不是设计原文。

---

## 10. 复现

```bash
cd /g/em10fw
PYTHONIOENCODING=utf-8 python .tmp/t81/build_p0b2c.py          # 生成 BIN + allow + check
PYTHONIOENCODING=utf-8 python .tmp/t81/mk_model.py             # 生成 model.json
PYTHONIOENCODING=utf-8 python .tmp/t81/sim_p0b2c.py            # libsim 8 用例
python tools/model_gate.py --pkg build/T0bA2-P0b2C.BIN
python tools/patch_check.py --run build/T0bA2-P0b2C.BIN .tmp/t81/t0ba2p0c_check.json
python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 356
python tools/second_verify.py build/T0bA2-P0b2C.BIN \
    --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C.allow.json
python tools/audit_beta_pack.py build/T0bA2-P0b2C.BIN
python tools/verify_caps.py --pkg p4t0c --bin build/T0bA2-P0b2C.BIN
```

## 11. 未做

* 未写卡、未刷机、未推送。
* 未在真机验证（§8 条款留待授权）。
* 写 tone/矩阵/色度（P1）不在本包范围。
* 未改动 stock、未改动既有 P0/P0b 产物（本包从 stock 独立构建）。
