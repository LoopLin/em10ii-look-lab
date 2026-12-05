# T0bL 候选包构建报告（64 B LOOKS 头 + SELECT.TXT 家族选择）

> 状态：**候选包已构建，静态门全过；libsim 两例只跑到「桩能执行」这一层，字段值未闭环（见 §4）。未上卡、未刷机、未写卡。**
>
> 任务：t51（attempt `61dc33e0-36bd-4a0b-a1e4-23b4767c03a9`），设计依据 `docs/map/P4-T0BL-DESIGN.md`（t50）+ `docs/map/P4.1-T0-BUILD-PLAN.md`（t35）+ captain 的 C1–C7 裁决。

## 1. 产物

| 文件 | 大小 | sha256 |
| --- | --- | --- |
| `build/T0bL.BIN` | 69,599,232 B | `c03283bd14bee78b604a8a6b84c2e359f687dcdc06beff17165295be5ea3ecfe` |
| `build/T0bL.model.json` | — | 五字段：question / model / prediction(7) / falsifier / observables(7) |
| `build/T0bL.allow.json` | — | second_verify 用十进制区间（6 段） |
| `build/T0bL.BIN.sim.json` | — | libsim 两例的原始命令、观测记录、mock 边界、已知问题 |
| `.tmp/t51/build_t0bl.py` | 约 850 行 | 生成器（汇编 + 逐处 call 回填 + mkpatch） |

BIN 由 `stock/OLY_E_120_1400_0000_0000.BIN` 生成，**不继承 P40b**、不含任何 LOOKS apply、不碰 k/key（`0x61894C90` 起前 0x14 B 保持原值，记录写 `0x61894CA4`）。

### 1.1 内存布局（都在段 3 内，装 loader 已拷范围）

| 区间 | 内容 |
| --- | --- |
| `0x604F8F4E` 8 B | 钩：`43 1C F1 D0 FA C0 BC 00` → `DC C2 96 0F 00 00 00 00`（`jmp 0x605F2610`），恢复点 `0x604F8F56` |
| `0x605F2600` 4 B | 哨兵 `EF BE AD DE`（0xDEADBEEF） |
| `0x605F2470..0x605F24D5` | 前置段 stage2 子程序 101 B（读 P4TEST 16 B + sum16） |
| `0x605F2500..0x605F2556` | 前置段 CRC-32 子程序 86 B（头 `0x00..0x23`，poly `0xEDB88320`） |
| `0x605F2610..0x605F29FC` | 主桩 **1004 B**（预算 1008 B，余 4 B） |
| `0x605F2A00..0x605F2B10` | 数据区 0x110 B（严格止于 `0x605F2B0F`；`0x605F2B10` 起是活 u16 表，未越界） |

数据区：`+0x00` SENT_COPY · `+0x04` CTRL(ENTRY|READ_DONE<<16|E<<24) · `+0x08` `A:\SELECT.TXT` · `+0x18` `A:\LOOKS1.BIN`（`[8]` 为家族位） · `+0x28` `A:\P4TEST.BIN` · `+0x38` SELECT 内容 2 B · `+0x3C` 头缓冲 64 B（后复用为 16 B 读缓冲） · `+0x7C` 槽项 32 B · `+0x9C` STAT(P|M<<8|O<<16|R<<24) · `+0xA0` U · `+0xA2` F · `+0xA3` H · `+0xA4` C · `+0xA5` K · `+0xA6` L · `+0xA8` XCRC · `+0xAC` SLOTIDX · `+0xB0` 记录模板 96 B。

记录格式（96 B 定长，写 `0x61894CA4`，距 UserComment 区尾 `0x61894D04` 余 0x21 B）：

```
T0bL F=. H=. C=. X=.... L=. K=.. P=. S=.... G=. E=.. U=.... R=.. D=P4T0
```

## 2. 相对 t35 的偏差（必须记录）

1. **盘符候选 A..F 六个**（t35 计划只写 A..D）。顺序 A、B、C、D、E、F，命中即停；循环上限 6；model 的 `P` 预测为 `P∈{0..5}`。依据：t32 静态证据 `0x605655EC → 0x605729EC add 0x43` 指向 C..F；A/B 反而是"没依据但在允许范围"。**不硬编码 PC 的 L:，不把未证的 `0x605655EC` 返回帧塞进 T0。**
2. **桩从 1646 B 压到 1004 B**：格式化助手（hex1/hex2/hex4/dec2/set_e）改为子程序；stage2 与 CRC 拆到前置段 `0x605F2470` / `0x605F2500`；`mov 0,dn` → `clr dn`。
3. 记录里 `D=` 是模板字面量 `P4T0`（发货标记，与 T0 一致），不是运行时从卡上读的。

## 3. 门禁（全部对最终 BIN 跑过，rc=0）

| 门 | 命令 | 结果 |
| --- | --- | --- |
| model_gate | `python tools/model_gate.py --model build/T0bL.model.json` | `MODEL_OK … 预测 7 条 / 可读出 7 个` |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bL.BIN` | `[OK] len=69,599,232 hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584`；未经 matrix：未改动原厂 m0 |
| patch_check | `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56` | `[PASS] 0x604F8F4E → 0x604F8F56（所有路径，没有永久的分支）` |
| check_stub_region | `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E` | `STUB_OK … 在段3 [0x603f0000,0x60662000)，装载早于段3，余量 457216 B` |
| second_verify | `python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json` | `PASS（block=0, warn=0）`；对基线 97 段 / 1199 B |
| libsim | 见 §4 | **部分**：跑到断点、记录写出，但字段值未闭环 |

second_verify 的 ctl 行（证明钩与三处跨段跳转落在正确目标）：

```
0x604F8F4E jmp32   → 0x605F2610
0x605F2488 call32  → 0x6056570C   (前置段 fopen)
0x605F26B7 call32  → 0x6056570C   (主桩 fopen)
0x605F271C call32  → 0x6056570C   (主桩 fopen)
0x605F27B9 call32  → 0x605F2500   (前置段 CRC)
0x605F2968 jmp32   → 0x604F8F56   (恢复点)
```

另外两条 fread/fclose 的目标（`0x605649BB` / `0x60564832`）不在 diff 段首字节，由反汇编直读确认（`DD F3 2F F7 FF F0 2C` 之类），并在 `build/T0bL.BIN.sim.json` 的 mock 边界里写明。

## 4. libsim：两例跑通到断点，字段值未闭环（**不判通过**）

两例都从 `0x604F8F4E` 进、在 `0x604F8F56` 断住，桩执行完毕、记录写到 `0x61894CA4`。mock 放在 rwx 区 `0x605F2C00/2C40/2C80`，**只改模拟镜像**里各 call 的 disp32，真 BIN 不动。

| 例 | 观测记录 | 期望 |
| --- | --- | --- |
| 成功（SELECT="1\n"、头 CRC 7A35EC79、P4TEST sum=0x014A） | `T0bL F=1 H=0 C=0 X=B2D5 L=1 K=00 P=0 S=0001 G=1 E=00 U=0000 R=00 D=P4T0` | `F=1 H=1 C=1 X=7A35 L=1 K=00 S=0001 G=1 E=00 U=014A R=16` |
| 失败（哨兵清零） | `T0bL F=0 H=0 C=0 X=0000 L=0 K=00 P=0 S=0001 G=1 E=FF …` | `F=0 H=0 C=0 X=0000 L=0 S=0001 G=1 E=EE` |

已对上：`S=0001`（每张进入一次）、`G=1`（READ_DONE 置位）、`F=1/0`、`K/L`。
未对上：`H`、`C`、`X`（头校验/CRC）、`U`、`R`（阶段 2 读 P4TEST）、失败例 `E=FF`（应为 EE）。

**根因线索（已修一处、其余待查）**：本核 `call` 把返回地址写在 `(0,SP)`，凡是跨 call 用 `(0,SP)` 保存的代码都会被破坏——`Hx4` 已改成 `(4,SP)/(8,SP)`（改前整段记录错位、EXIF 里出现路径串）。剩余 helper 与记录写入段仍需按同一规则逐个复核，然后再跑两例。

另外修掉的两个构建期 bug：① 模板拷贝用 `a2` 当源指针会破坏"a2 全程 = DATA 基址"的折叠假设（已改用 `a0`）；② `fold_data_ptr` 之前不会改写裸 `(a2)`、也不处理行尾注释，导致 `mov 0x605F2A04,a2` 被吞掉却留下 `(a2)`（已重写为严格规则并加了单元自测）。

## 5. C1–C7 落地

| 裁决 | 落地 |
| --- | --- |
| C1 无 SELECT → `F=0`（有效家族 1） | 是：`fopen` 失败即 `store_byte(D_F, 0)`、家族位保持 `'1'`，直接走 `Lksel` |
| C2 发布卡强制带 SELECT；只有 LOOKS2 无 SELECT → 按 `E=02` 记 | 只做 C1 的默认家族 1；「有 LOOKS2 但无 SELECT」这条慢回退**未实现**（按 captain 裁决不探 LOOKS2，实际行为是尝试 `LOOKS1.BIN` 失败后报 `E=2`） |
| C3 改 SELECT 要关机→拔卡→改→插卡→开机 | 本包 READ_DONE 每开机只探一次，不做插卡重读；报告即为此约定背书 |
| C4 `E=02 ≡ E=NF` | 记录里写数值 `E=02`；文档等价 `NF` |
| C7 `L=default_slot+1`、`K=` 该槽 `look_id` | 是（模拟成功例 `L=1 K=00`） |
| C6 `_uc.py` 能读 96 B | `--all --min 96` 已有；默认仍是 40 B（保旧行为），读回时需显式带参数 |
| 成功路径 ≤8 次 fopen | 发布卡路径：SELECT ≤6 + LOOKS 1 + P4TEST 1 = **≤8**；无 SELECT 的慢回退才会到 13 |

## 6. 未证清单 / 下一步

1. **libsim 字段闭环**（§4）：查 `call` 写 `(0,SP)` 规则在其余 helper、`hex*`/`dec2`/`set_e`、记录写入段的影响；对齐后重跑两例，`closed` 才能置 true。
2. **头校验语义**：`H=1` 的 7 项结构位判据、`C=1` 的 CRC（CRC-32/ISO-HDLC over `0x00..0x23`，`0x24..0x27` 记 0）需要在模拟里逐位验证一次。
3. **`E=FF` 来源**：`set_e` 写 CTRL 高字节的路径（记录里 E 取自 `CTRL>>24`）需复核。
4. `verify_caps.py` 还没有 T0bL 的包（`--pkg p4t0` 的桩长仍是 954 B，对应 T0 包）；本包 1004 B + 两个前置段子程序需要新增 `p4t0l` 组。
5. 真机：**未上卡、未刷机**。真机判据见 `docs/map/P4-T0BL-DESIGN.md` §9（`F/H/C/X/L/K` + `S=1 G=1` + 「下一张才可见」）。

---

## 附：attempt 3（2026-11-23 15:4x）现状 —— 未闭环，包已重建

- 新包 `build/T0bL.BIN` 69,599,232 B，sha256 `a3a37950bf38eebde5f6aa582da7dec36be99625378dd9539dc24ef1c478dbe3`；桩 1004 B `0x605F2610..0x605F29FC`；stage2 前置段 `0x605F2470..0x605F24D5`、CRC 前置段 `0x605F2500..0x605F2556`。
- 五门全部 PASS（model_gate 7/7、audit_beta_pack OK、patch_check PASS、check_stub_region STUB_OK 457216 B、second_verify PASS block=0 warn=0）。
- 本轮修掉：`add imm8,dn` 在本核是**零扩展**（`add -1,d1` 实际 +255），全部计数循环改成自增到界；stage2 以 `add -0x10,sp` 建自己的帧（`call` 把返回地址写在 `(0,SP)`，嵌套调用会覆盖上层 RA）；桩的寄存器保存槽整体挪到 `(4,sp)..(28,sp)` 避让 `(0,SP)`；CRC 子程序改用 a0 存结果、不再动 a2。
- libsim 失败例已达标：`T0bL F=0 H=0 C=0 X=0000 L=0 K=00 P=0 S=0001 G=1 E=EE U=0000 R=00 D=P4T0`。
- libsim 成功例**仍未达标**：跑到 `0x604F8F56`（单拍成立），记录为
  `T0bL F=E H=0 C=B X=5020 L=0 K=3D P=0 S=0001 G=5 E=00 U=3D4C R=16 D=P4T0`，
  其中 `S=0001 G/E/U/R` 与 `D` 正确，`F/H/C/X/L/K` 六个字段是错值；数据区实测 `D_F=0x01`、`D_H/D_C=0x00`、`D_XCRC=0x0489`、`U=0x014A` 均正确，说明**错在"从数据区读值→写进 EXIF 模板"这一段**（`Hx1/Hx2/Hx4/Hd2` 子程序或其调用约定），不是读卡阶段。
- 复现：`python .tmp/t51/sim_t0bl.py`（成功例/失败例各一条 `tools/em10_run.py` 命令，镜像由 `.tmp/t51/dec*/00_0100_40300020.decoded.bin` + mock 生成；mock 在 `0x605F2C00/2C40/0x605F2DA0`）。

---

## 附：attempt 4（2026-11-23 15:5x）—— libsim 两例闭环，包定稿

### 结论

成功例与失败例都跑到 `0x604F8F56`，记录与 golden **逐字符相同**：

| 例 | 记录 |
|---|---|
| 成功（哨兵 intact） | `T0bL F=1 H=1 C=1 X=125F L=1 K=00 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0` |
| 失败（哨兵清零） | `T0bL F=0 H=0 C=0 X=0000 L=0 K=00 P=0 S=0001 G=1 E=EE U=0000 R=00 D=P4T0` |

`build/T0bL.BIN` 69,599,232 B，sha256 `fa5de3856895427af9d21ca102451b91128cea2b4dae55208e6ab0e60b2e8970`。
`build/T0bL.BIN.sim.json` 的 `closed=true`（schema `em10fw/p4t0l/sim/1`）。

### 根因（attempt 3 的六个错字段，其实是一条链）

1. **`fold_data_ptr` 只认 `0x` 前缀的偏移**：`(8,a2)` 这类十进制偏移不会被折叠改写，于是「a2 = 子缓冲」的遗留写法直接落到 `DATA+8`（= `SELECT` 路径首字节）。修：正则接受十进制，`int(d, 0)`。
2. **折叠 delta 会串到后面的 DATA 相对写入**：`mov D_SEL,a2` 之后 delta=0x38，随后的 `store_byte(D_F)` 发出的 `(162,a2)` 被加成 `(218,a2)`/`(170,a2)` ⇒ F/H/C 写到别的字节。修：**标签与 `call` 行把 delta 归零**（子缓冲区块一定在标签或调用处结束）；另把三处遗留的 `(a2)`/`(8,a2)` 直接改成 DATA 相对偏移（`0x08`/`0x38`/`0x20`）。
3. **stage2 前置段把 a2 改掉了**：它用 `mov D_PP4T,a2` 拼路径，`ret [],0x0` 不恢复 ⇒ 回到主桩后 a2 = `DATA+0x28`，Ldone 的 12 次字段读取全部偏移 0x28（读到模板正文，所以 F=E、K=3D、U=3D4C）。修：stage2 **完全不碰 a2**，改用 `mov a2,a0; add <off>,a0`。
4. **libsim mock 的拷贝循环用了 `add -1,d1`**：本核 `add imm8` 零扩展（见 attempt 3 的结论），`-1` 变 +255 ⇒ 拷贝越界、PC 跑飞。修：`clr d0` + `cmp d1,d0` + 自增。
5. mock 的 read 体约 0x120 B，原来的 `MOCK_CLOSE=0x605F2C80` 压在 read 体中间 ⇒ 重排为 `0x605F2C00 / 0x605F2C40 / 0x605F2DA0`（close 挪到 0x2DA0，缓冲区 HDR `0x605F2E00`、P4TEST `0x605F2F00`、位置变量 `0x605F2D80/2D84`）。

**没有为“重装 a2”腾字节**：桩仍 1004 B（上限 1008，余 4 B）。修的是偏移与前置段的寄存器契约，不是加指令。

### 六个字段的寄存器约定（写进代码注释）

`Hx1/Hx2/Hx4/Hd2` 统一约定：**a1 = EXIF 记录基址（0x61894CA4）、d0 = 记录内字节偏移、d3 = 待格式化值**；helper 内 `add d0,a1` → 写 → `sub d0,a1`，返回前恢复 a1，**不碰 a2**（a2 全程 = `DATA=0x605F2A00`）。Ldone 段逐字段：

| 字段 | 取值 | 偏移 | helper |
|---|---|---|---|
| `F=` | `movbu (0xA2,a2)` | 7 | Hx1 |
| `H=` | `movbu (0xA3,a2)` | 11 | Hx1 |
| `C=` | `movbu (0xA4,a2)` | 15 | Hx1 |
| `X=` | `mov (0xA8,a2)`（CRC 低 16 位） | 19 | Hx4 |
| `L=` | `mov (0xAC,a2)` | 26 | Hx1 |
| `K=` | `movbu (0xA5,a2)` | 30 | Hx2 |
| `P=` | `mov (0x28,sp)`（盘符索引） | 35 | Hx1 |
| `S=` | `mov d2,d3`（d2 = 本次 ENTRY 计数；入口段就写，每次进都刷） | 39 | Hx4 |
| `G=` | `mov (4,a2)` → `asr 16` 取 READ_DONE 字节 | 46 | Hx1 |
| `E=` | `mov (4,a2)>>24`（CTRL 的 E 字节） | 50 | Hx2 |
| `U=` | `mov (0xA0,a2)`（16 B 字节和） | 55 | Hx4 |
| `R=` | `mov (0x9C,a2)>>24`（STAT 的 R） | 62 | Hd2 |

### 测试头与期望 CRC（不再靠搜索凑 `X=1A2B`）

`build/T0bL.BIN.sim.json` 生成的测试头是确定值：`build_time = 0x65432100`，其余字段按 v1 格式（magic `EM10LK01`、version 1、header_size 0x40、slot_count 4、slot_size 0x280、payload_off 0x140、file_size 0xB40）。
其头 CRC-32/ISO-HDLC（覆盖 `0x00..0x23`）为 **`0x14B7125F`**，记录里 `X=` 写低 16 位 ⇒ **`125F`**。真机上的 `X` 由卡里头现算，不会是固定常数；`sim.json` 里 `test_header.x_golden` 就是这一例的期望值。

### 门禁（对 sha `fa5de385…`）

```
python tools/model_gate.py --model build/T0bL.model.json                 -> MODEL_OK 预测 7 条 / 可读出 7 个
python tools/audit_beta_pack.py build/T0bL.BIN                           -> [OK] len=69,599,232 hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56                -> [PASS]
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E-> STUB_OK 余量 457216 B
python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json -> PASS（block=0, warn=0）
python .tmp/t51/sim_t0bl.py                                              -> 两例 golden 全对，rc=0，写 build/T0bL.BIN.sim.json (closed=true)
python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN             -> CAPS_OK 5/5
```

`tools/verify_caps.py` 新增 `p4t0l` 组（不动既有断言）：`stub_integrity`（钩 jmp→0x605F2610、tail `0x605F2958` jmp→0x604F8F56）、`stub_region_legal`（0x605F2600 在 seg3，余量 457216 B）、`sd_api_intact`（fileif 六个入口 16 B 未变）、`no_out_of_scope`（block0 1161 B/96 段，全在 6 个白名单区间：钩 8 B、stage2 101 B、CRC 86 B、哨兵 4 B、桩 1004 B、数据 0x110 B）、`t0l_layout`（96 B 模板 12 字段、三条路径 `A:\\SELECT.TXT` / `A:\\LOOKS1.BIN` / `A:\\P4TEST.BIN`、3 个 fileif call32 + 两个前置段 call32 + 尾跳、`0xEDB88320` 与 0x24 边界、EXIF/模式串 imm32、`add 0x41,d0` + `cmp 6,d0` 的 A..F 循环）。
回归：`--pkg p4t0` 仍 5/5，release（`build/P40b_kfix.BIN`）仍 11/11。

### 仍未证 / 边界

- libsim 的 `fopen/fread/fclose/get_media_status` 是 **mock**（本次三处 fopen 重定向：3/5/7 个调用点；get_media_status 未重定向——桩里它只在 probe 入口调一次，本次记录 `M` 字段未做断言）。真机的 fileif 行为、无卡/坏卡、`SELECT.TXT` 与 LOOKS 家族同盘的组合，都只能上卡验证。
- `E=02`（NF）路径、`E=09/0x0A/0x0B` 分支未在模拟里各跑一例（只在代码与 `verify_caps` 的字节断言层覆盖）。
- 「下一张才可见」由 T0 已证（`P4T0-REPLAY.md`），T0bL 沿用同一钩点，未重复测。
- **未刷机、未写卡、未上卡**；卡 L: 仍是 P4T0（3/12）。

## 附：attempt 5（t56）—— 修 K/S 两处构建缺陷后重建

**新包**：`build/T0bL.BIN` 69,599,232 B，sha256 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`。
段布局与 attempt 4 相同：钩 8 B @`0x604F8F4E`、哨兵 4 B @`0x605F2600`、stage2 101 B @`0x605F2470`、CRC 86 B @`0x605F2500`、**主桩 1004 B @`0x605F2610..0x605F29FC`**、数据 `0x605F2A00..0x605F2B10`（共 1161 B / 96 段）。allow 6 段区间未变（`build/T0bL.allow.json` 由 `mk_meta.py` 重写，内容一致）。

### 缺陷与修法（只改构建脚本，不改设计、不改桩预算）

1. **`K` 恒 `00` 且越区写 `0x605F2B21`**
   - 现象：`0x605F2839 fa 52 21 01`（`movbu d0,(289,a2)`）写进活 u16 表；记录从 `DATA+0xA5` 读，故恒 `00`。
   - 根因：`store_byte()` 生成的操作数**已经是 DATA 相对**（0xA5），但 `fold_data_ptr()` 沿用了上一条 `mov D_SLT,a2` 的 `delta=0x7C`，把它加成 0x121。
   - 修法：`store_byte()` 行尾打 `# sb`；折叠时带该标记的行不吃 delta。修后同址为 `fa 52 a5 00`（`movbu d0,(165,a2)`）。
2. **`S` 恒 `0001`（ENTRY 计数失效）**
   - 现象：`0x605F263D` 是 `mov d2,(0,a2)`（写 `DATA+0`，随后被哨兵拷贝覆回 `DEADBEEF`），CTRL 低 16 位不动。
   - 根因：折叠规则"标签行 delta 归零"命中 ENTRY++ 中间的 `Lcnt` 标签，`(4,a2)` 被还原成 `(0,a2)`。
   - 修法：折叠规则改为**只有 `call` 归零，标签不归零**。修后 `0x605F263D` 为 `f8 1a 04`（`mov d2,(4,a2)`）。

两处都发生在代码生成层，桩长度不变（1004 B，上限 1008 B，余 4 B）。

### 复验

```
python tools/t0bl_flow_sim.py                 -> passed 28/28（上轮 27/28），0 fault，无区外写
   slot1_ok  T0bL F=1 H=1 C=1 X=F88B L=2 K=01 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0
双次进入检查（预置 CTRL=0x00000001 再跑 ok_f1_a）
   record T0bL F=1 H=1 C=1 X=125F L=1 K=00 P=0 S=0002 G=1 E=00 U=014A R=16 D=P4T0；CTRL=0x00010002
python tools/model_gate.py --model build/T0bL.model.json                 -> MODEL_OK 7/7
python tools/audit_beta_pack.py build/T0bL.BIN                           -> [OK] hook=8414 m0 原厂未改
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56                -> [PASS]
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E-> STUB_OK 余量 457216 B
python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json -> PASS（block=0, warn=0）
python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN             -> CAPS_OK 5/5
```

### F3 的裁决

把**文档改成实现**：`SELECT.TXT` 缺失/非法/0 字节 → `F=0`、家族 1、**先在同一盘符**试 `LOOKS1.BIN`，只有 `LOOKS<F>` 也打不开才换盘符（`P4-T0BL-DESIGN.md` §6 伪代码已同步）。理由：与"一卡一盘符"假设一致、少一次跨盘搜索、成功路径 ≤8 次 open 不变、不动桩字节预算。`E=02`（≡`NF`）语义不变。

### 边界（不变）

mock 的 `fopen/fread/fclose`；`E=02/09/0A/0B` 未各跑一例；「下一张才可见」沿用 T0 结论。**未刷机、未写卡、未上卡**；卡 L: 仍是 P4T0（3/12）。
