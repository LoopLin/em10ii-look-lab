# T0bA2-P0 构建报告（A0：挂载处只读，包标记 D=P4R）

> 状态：**离线构建 + 七道门 + libsim 8/8 全过；未写卡、未刷机、未跑真机。**
> 上游：`docs/map/T0bA2-DESIGN.md`（A0/P0 设计）、`docs/map/T0bA2-AUDIT.md`（t76 审计，结论「P0 可离线构建，P1 需更多证据」）。
> 真机背景：`docs/map/T0bA-CRASH-ROOT.md`（t72）、`docs/map/T0bA-APPLY-AUDIT.md`（t73）、`docs/map/T0bA-CRASH-REPRO.md`（t74）。
> 包：`build/T0bA2-P0.BIN`　69,599,232 B　sha256 `72c6eb9c49715d954689c885aec7f285a1002353af13b339073bfb0310fde62a`

---

## 1. 结论

T0bA2-P0 把「读 LOOKS」从 APP1（`0x604F8F4E`，曝光之后）**搬到挂载成功处**（`0x60EB8592`，A0 方案），APP1 只保留一个 8 B 轻钩：把常驻记录模板 96 B 拷进 EXIF 并把 `G` 改 1。**P0 只读**：不写 tone（`0x605DAF44` 家族）、不写矩阵（`0x605DEEE0` 家族）、不写色度（`0x605DEB44` 家族）——三处一个字节的写目标在包里都不存在（`verify_caps` 布局检查逐条断言「三张表的基址不作为 imm32 出现」）。

记录标记 `D=P4R`、`T=0 M=0 Q=0 R=000 A=0 N=0`：R/A/N 是 P0 字面量（P0 不 apply、不选 tone 池槽），T/M/Q 恒 0。

**A0 自身暴露并已修掉一个会改变真机行为的缺陷**（见 §4）：挂载桩最初把 `file_mount` 的返回值经栈槽转交，而 loader 调用的返回地址正好压在同一槽位，导致桩把**代码地址**当成返回值交给 stock —— stock 的 `mov d0,d1 / exthu d1 / cmp 0,d1 / beq` 会判「挂载失败」，卡永远挂不上。现在失败路径原值放行、成功路径显式 `clr d0`，d0 语义与 stock 逐条对齐。

七道门与 libsim 全绿（§6），但**这是离线证据**：真机验收见 §8（连拍 5 张不重启、JPEG 可解码、EXIF 可解析），本次未执行，也不构成真机结论。

---

## 2. 字节账与落点

| 项 | 地址 | 字节 | 说明 |
|---|---|---:|---|
| 挂载钩 | `0x60EB8592` | 5 | 原 `CD E6 01 80 68`（`call 0x60EB8778,[d2],0x68`）→ `dc 22 9f 73 ff`（`DC disp`，disp = 目标 − 站点） |
| APP1 钩 | `0x604F8F4E` | 8 | 原 `43 1C F1 D0 FA C0 BC 00`（`mov a0,(28,SP)` / `mov a0,d0` / `add 0xbc,d0`）→ `dc 22 95 0f 00` + 3 B 零填充 |
| code1 | `0x605F2470` | **377** | `Lap1`(APP1 轻钩) + `Lmount`(挂载钩) + HEX 助手 + `Lp4`(P4TEST) + `Lacrc`(共享 CRC-32) |
| code2 | `0x605F2674` | **897** | loader：盘符 A..F、头校验、槽表、640 B 流式 CRC、P4TEST |
| data | `0x605F2A00` | 272 | 哨兵 `0x605F2A00=0xDEADBEEF`、CTRL、三条路径、读缓冲、96 B 记录模板 `0x605F2AB0` |
| P40b 保留区 | `0x605F2600`..`0x605F2674` | 116 | **未安装、未写**（本包读回全 0，与 stock 逐字节相同） |

零区占用：`377 + 897 + 272 = 1546 B`（`0x605F2470..0x605F2B10` 共 1684 B，余 138 B；其中 116 B 是 P40b 预留、22 B 是断点缝）。
code1 标签：`Lap1 0x605F2470`、`Lmount 0x605F24B4`、`Hx1 0x605F24F6`、`Hx2 0x605F250B`、`Hx4 0x605F2533`、`Hse 0x605F2553`、`Lacrc 0x605F25BA`；尾部 `jmp @0x605F24AF → 0x604F8F56`（APP1 复位点）、`jmp @0x605F24F1 → 0x60EB8597`（挂载复位点）。
`allow`（`build/T0bA2-P0.allow.json`）五段：`0x60EB8592+5`、`0x604F8F4E+8`、`0x605F2470+377`、`0x605F2674+897`、`0x605F2A00+0x110`；block0 实差 **1302 B / 104 段**，全部落在白名单内；block1/block2 与容器头尾元数据未变。

---

## 3. 数据流（一次挂载 + 一次 APP1）

1. **挂载**（每次挂载都会进，但只有第一次读卡）：`0x60EB8592` → `Lmount 0x605F24B4`。保存 `d2/d3/a2/a3`，原样重发 `call 0x60EB8778,[d2],0x68`（同一目标、同一帧），`cmp 0,d0 / bne Lmret` —— 失败**原值返回 d0**，什么都不读。成功则看锁存字节 `0x605F2A39`（`D_SEL+1`，每 boot 一次）：未锁 → 写 `'1'`、`call loader`（帧 `0x04`）→ `clr d0` → 恢复寄存器 → `jmp 0x60EB8597`（stock 的 `mov d0,d1 / exthu / cmp 0,d1 / beq` 之前）。
2. **loader**（`code2 0x605F2674`）：`a2=DATA`、`a3=读缓冲 0x605F2A3C`；哨兵不符 → `E=EE`。盘符 A..F：`fopen A:\SELECT.TXT`（`0x6056570C`）读 2 B 定家族 `F`，改写 LOOKS 路径的家族字节，`fopen LOOKS<F>.BIN` 读 64 B 头 → 8 项结构位 → `H`；段首共享 `Lacrc`（`0x605F25BA`，poly `0xEDB88320`）算 `0x24` B 头 CRC → `C`、8 位十六进制 → `X=`；`H/C` 任一不符 → `E=0D`，不读 payload。`default_slot<4` 否则 `E=0B`；跳过 `default_slot×32 B` 读 32 B 槽表项 → `L=slot+1`、`K=look_id`；`payload_len==0x280 && payload_off+0x280<=0xB40` 否则 `E=0A`；**同一句柄继续读**，跳数 = `(payload_off−0x60)>>5 = 7` 块（见 §7 的偏差 ②）；再按 32 B 块流式累加 640 B 的 CRC-32，与槽表 `+0x18` 比对，不等 → `E=0C`、`U=0000`；通过 → `U=` CRC 低 16 位（`D481`）、读 P4TEST 16 B（`E=03`/`E=04`）、`fclose`；记录 `F/H/C/X/L/K/P/S/G/E/U` 写进 `DATA+0xB0`（`a1=0x605F2AB0`）。
3. **APP1**（`0x604F8F4E` → `Lap1 0x605F2470`）：复刻 stock 首条 `mov a0,(28,sp)`；把 96 B 模板拷到 EXIF `0x61894CA4`；把拷贝里的 `G` 改成 `'1'`；重建 `d0 = a0 + 0xbc`；`jmp 0x604F8F56`。**不读卡、不碰任何表。**

跳数为什么是 7：T0bL/T0bA 每次 apply 都重新 `fopen`（POS=0，跳 `payload_off>>5 = 10` 块）；P0 在同一句柄上继续，POS 已到 0x60（64 B 头 + 32 B 槽表项），所以跳 `(0x140−0x60)>>5 = 7`。构建里体现为 `add 0xFFFFFFA0,d0 / lsr 5,d0`，`verify_caps` 专门断言这个 imm32。

---

## 4. A0 的关键缺陷：桩把代码地址当成 `file_mount` 的返回值（已修）

**症状**（libsim 抓到）：`Lmount` 早期版本在成功路径把 `d0` 存在 `(0,sp)`，读完卡后在 `Lmret` 从 `(0,sp)` 取回再返回。

**根因**：`call loader,[],0x04` 会把返回地址压栈，压的正是 `(0,sp)` —— loader 的 RA 覆盖了保存的 `file_mount` 返回值。于是桩返回 `d0 = 0x605F24xx`（代码地址）。stock 在 `0x60EB8597` 做 `mov d0,d1 / exthu d1 / cmp 0,d1 / beq 0x60EB85B4`，看到一个非 0 的 `d1` 就**走挂载失败分支**：卡挂不上、后续拍摄全部无卡。这不是记录字段问题，是会改变整机行为的问题。

**修法**：不做栈往返。
- 失败（`d0≠0`）：`cmp 0,d0 / bne Lmret`，d0 原值放行 —— stock 看到的就是 `file_mount` 自己的错误码；
- 成功：loader 跑完 `clr d0` 再返回 —— stock 看到 0（挂载成功）；
- 寄存器：`d2/d3/a2/a3` 在桩内保存恢复，`d0` 是唯一对外语义。

**为什么写进报告而不是"再改设计"**：这正是 captain 提示的「A0 的 mount 任务/栈/帧问题」类。修法没有改 A0 的结构（仍是挂载处读），只是把返回值语义按 stock 的调用约定对齐。真机仍须验证（§8），因为它改的是挂载事务的返回值路径。

---

## 5. 记录格式与错误码

记录 96 B，写在 EXIF `0x61894CA4`（模板常驻 `0x605F2AB0`）：

```
T0bA2 F=. H=. C=. X=........ L=. K=.. P=. S=.... G=. E=.. U=.... R=000 A=0 N=0 T=0 M=0 Q=0 D=P4R
```

| 字段 | 含义 |
|---|---|
| `F` | 家族（`0`=缺省 / `1` / `2`，来自 `SELECT.TXT`） |
| `H` | 头结构位（1 = 8 项全过） |
| `C` | 头 CRC 位（1 = 与 `0x24` 相符） |
| `X` | 头 CRC，8 位十六进制；`C=0` 时 `00000000` |
| `L` | 槽号 1..4（0 = 未知） |
| `K` | 槽表项 `look_id`（十六进制） |
| `P` | 盘符序号 0..5（`6` = 六盘都试过） |
| `S` | 挂载触发计数：P0 由锁存保证恒 `0001`（不靠计数器） |
| `G` | 阶段位：挂载阶段 `0`，APP1 阶段被改成 `1` |
| `E` | 错误码（见下表） |
| `U` | 该槽 640 B `payload_crc32` 低 16 位（失败 `0000`） |
| `R` / `A` / `N` | P0 字面量 `000` / `0` / `0`（P0 不写表、不 apply、不选槽） |
| `T` / `M` / `Q` | `0` / `0` / `0` = tone / 矩阵 / 色度都不写 |
| `D` | 包标记 `P4R` |

| E | 含义 | 写表 |
|---|---|---|
| `00` | 成功（只读完成） | 不写（P0 无写路径） |
| `02` | 六个盘符都没打开 `LOOKS*.BIN` | 不写 |
| `03` / `04` | P4TEST 打不开 / 短读 | 不写 |
| `09` | 头短读（<64 B） | 不写 |
| `0A` | `payload_len≠0x280` 或 `payload_off+0x280>0xB40` | 不写 |
| `0B` | `default_slot≥4` 或槽表项短读 | 不写 |
| `0C` | payload CRC-32 不等 | 不写 |
| `0D` | 头结构位或头 CRC 不符 | 不写 |
| `EE` | 哨兵 `0x605F2A00≠0xDEADBEEF` | 不写（连 fileif 都不调） |

`0E`（提交短读）在 P0 里**保留不用**——P0 没有提交阶段。

---

## 6. 门禁与 libsim

| 门 | 命令 | 结果 |
|---|---|---|
| model | `python tools/model_gate.py --pkg build/T0bA2-P0.BIN` | `MODEL_OK` 预测 6 / 可读出 7 |
| patch | `python tools/patch_check.py --run build/T0bA2-P0.BIN .tmp/t77/t0ba2p0_check.json` | `[ALL PASS]`（两处钩点 + 线性路径无跳过分支） |
| 段位 | `check_stub_region --target 0x605F24B4 --caller 0x60EB8592 --need 377` | `STUB_OK` 段3，余量 457548 B |
| 段位 | `… --target 0x605F2470 --caller 0x604F8F4E --need 377` | `STUB_OK` 段3，余量 457616 B |
| 段位 | `… --target 0x605F2674 --caller 0x605F24B4 --need 897` | `STUB_OK` 段3，余量 457100 B |
| 二次 | `python tools/second_verify.py build/T0bA2-P0.BIN --base stock/… --allow build/T0bA2-P0.allow.json --json` | `PASS`，warnings 0，tone 槽「无改动」 |
| 审计 | `python tools/audit_beta_pack.py build/T0bA2-P0.BIN` | `[OK ]` hook=8414，m0 原厂未动、跳过矩阵检查 |
| 能力 | `python tools/verify_caps.py --pkg p4t0a2 --bin build/T0bA2-P0.BIN` | `CAPS_OK 5/5` |

libsim（`build/T0bA2-P0.BIN.sim.json`，schema `em10fw/p4t0a2/sim/1`，`closed=true`，**8 用例 / 40 断言 / rc=0**）。每例两段链式：先在挂载钩跑（`PC=0x60EB8592`，断 `0x60EB8597`），把内存写回镜像，再跑 APP1 钩（`PC=0x604F8F4E`，断 `0x604F8F56`）。挂载阶段记录从 run-1 的 `0x605F2AB0` 读，APP1 记录从 EXIF 读。

| 用例 | 注入 | 记录（挂载阶段，`G=0`；APP1 同串但 `G=1`） |
|---|---|---|
| `mount_ok` | 正常 LOOKS1 | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=00 U=D481` |
| `no_card` | 六盘 SELECT 都失败 | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=6 S=0001 E=02 U=0000` |
| `no_looks` | SELECT 可读、LOOKS 打不开 | 同上（`E=02`） |
| `short_header` | 头只给 32 B | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=09 U=0000` |
| `bad_crc` | 载荷 CRC 不符 | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=0C U=0000` |
| `p4_missing` | P4TEST 打不开 | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=03 U=D481` |
| `sentinel_cleared` | 哨兵清零 | `F=0 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 E=EE U=0000`（0 次 fileif） |
| `mount_fail` | `file_mount` 返回 1 | 模板原样（`S=.... E=..`），APP1 仍只改 `G` |

八例的 tone 窗口（`0x605DAF00` 起 4096 B）**逐字节等于初始镜像**——P0 一个 tone 字节都不写。挂载一次约 68k 指令（主要是 640 B 逐位 CRC），`--limit 400000` 足够。

---

## 7. 与设计/审计的偏差与取舍

1. **A1 三段式 → 两段式（code1/code2）**：`T0bA2-DESIGN` 允许 code1 = `0x605F2470..0x605F2600`、code2 = `0x605F2674..0x605F2A00`，中间 116 B 留给 P40b。本次按此落，未越界。
2. **跳数 = `(payload_off−0x60)>>5`**：P0 不重开文件，与 T0bA 的 `payload_off>>5` 不同。这不是取舍，是必须；已在 `verify_caps` 里做成断言，防止以后被"顺手统一"。
3. **`S=` 用常量 `0001` 而不是计数器**：锁存字节 `0x605F2A39` 已保证每 boot 只跑一次 loader，计数器只会引入"计数器自己写坏"的风险（T0bA2 早期版本就因为把锁存位放进 CTRL 字，导致 `S=0002`）。记录里 `S` 直接由 `Ldone` 写 `"0001"`。
4. **锁存字节放在 `D_SEL+1`（`0x605F2A39`）**：`D_SEL` 是 2 B 的 `SELECT.TXT` 读缓冲（`0x605F2A38..0x605F2A3A`），P0 只用低字节，第二字节空闲。
5. **P4TEST 移到 code1 的 `Lp4`**：code2 预算 908 B，第一版 1046 B；把 P4TEST 的 16 B 读做成 code1 的子程序后 code2 降到 897 B。
6. **`D=P4R` 是新的模型档**：`model_gate` 本身不校验 `D=`，但 `build/T0bA2-P0.model.json` 显式声明 `variant=p0-readonly`、`D=P4R`、`T=0 M=0 Q=0`，`verify_caps --pkg p4t0a2` 也断言模板里是 `D=P4R`（audit F7 的落法）。
7. **P40b 未安装**：本包读回 `0x605F2600..0x605F2674` 全 0、与 stock 相同（audit F8「116 B 要重测、不要照抄文档」的实测答案：这段现在确实是空区，P40b 的 116 B 由别的包装）。T0bA2 与 T0bL/P40b **可以共存**（不像 T0bA 占 `0x605F2470..0x605F25D4`，与 T0bL 的 stage2/CRC 冲突）。
8. **不写矩阵/色度**：P1 才考虑；P0 的三张表基址在 code1+code2 里都没有 imm32 引用。

---

## 8. t76 F1 真机验收条款（**本次未执行**）

审计 F1（high）：验收缺「5 连拍 + JPEG 完整性 + EXIF 可解析」。本包若上真机，**必须**按下面四条判定，缺一条即不算通过：

1. **连拍 5 张（带 LOOKS1.BIN 的卡）不重启**：拍摄 → 5 张连续拍完 → 相机不回卷/不重启/不黑屏；期间 `LOOKS1.BIN` 在卡上不变。
2. **JPEG 完整可解码**：5 张都能在 PC 上解码，`APP1` 段长仍是 `0xA3FE`（P40b/T0bL 的既有口径），无截断、无花屏。
3. **EXIF 可解析**：`UserComment` 96 B 记录能逐字符读出，等于 `T0bA2 … D=P4R`（挂载阶段 `G=0`，APP1 之后 `G=1`；`S=0001`、`E=00`、`L=1`、`K=01`、`U=D481`、`X=7B606F69`）。
4. **卡仍能挂载**：这一步是 A0 的核心——`file_mount` 的返回值语义没被桩破坏；连拍过程中卡不"掉"、缩略图能回放。

**回滚**：把 `0x60EB8592` 的 5 B（`CD E6 01 80 68`）和 `0x604F8F4E` 的 8 B（`43 1C F1 D0 FA C0 BC 00`）恢复成 stock，其余 `0x605F2470..0x605F25E9`、`0x605F2674..0x605F29F5`、`0x605F2A00..0x605F2B10` 留在原处（无害的零区代码/数据），或用 `second_verify` 对 stock + P40b 基线复核。**回滚不需要写卡**。

---

## 9. 未证清单

1. **A0 的真机行为**（挂载处读 1888 B 是否真的不进"JPEG 写事务"、是否触发同样的重启）—— 全篇最大未知，只能真机判定（t72 的 H-write/H-read-open/H-timing 三选一仍未分）。
2. **第一次成功挂载仍可能落在拍摄窗口**（审计 F3）：锁存只防"第二次"，防不了"第一次"。P0 的读发生在挂载成功那一刻，如果那时正在拍/正在写卡，风险与 T0bA 同类。
3. **stock 是否在挂载之后重写 tone 表**（审计 F4）：P0 不写表，所以不影响 P0；但 P1 之前必须证。
4. **`0x605F2A39` 锁存字节的存活期**：P0 假设它在一个 boot 内有效、且不被 stock 的 `D_SEL` 用法覆盖（`D_SEL` 只被 SELECT.TXT 的 2 B 读使用）。
5. **`file_mount` 的帧 `0x68` 是否对所有路径都成立**：桩原样重发，未改帧；真机若在不同挂载路径上调用（冷启动/热插拔），需要确认帧与 callee 的 `ret` 对称。
6. **P40b 的 116 B**：本包不装、不碰；将来与 P40b 同镜像时需重新核对地址是否仍空。
7. **P0 的 96 B 记录在 EXIF 的位置**（`0x61894CA4`）与 T0bL/T0bA 相同，未与其它写入者（P40b 的 `0x61894C90`、k/key 记录）重叠——按区间不重叠推断，未做真机读回。

---

## 10. 复现

```bash
# 构建（离线，从 stock 出包）
python .tmp/t77/build_t0ba2p0.py
# -> build/T0bA2-P0.BIN  build/T0bA2-P0.allow.json  .tmp/t77/t0ba2p0_check.json

# 门禁
python tools/model_gate.py --pkg build/T0bA2-P0.BIN
python tools/patch_check.py --run build/T0bA2-P0.BIN .tmp/t77/t0ba2p0_check.json
python tools/check_stub_region.py --target 0x605F24B4 --caller 0x60EB8592 --need 377
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 377
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F24B4 --need 897
python tools/second_verify.py build/T0bA2-P0.BIN --base stock/OLY_E_120_1400_0000_0000.BIN \
    --allow build/T0bA2-P0.allow.json --json
python tools/audit_beta_pack.py build/T0bA2-P0.BIN
python tools/verify_caps.py --pkg p4t0a2 --bin build/T0bA2-P0.BIN

# libsim（8 例，两段链式）
python .tmp/t77/sim_t0ba2p0.py      # -> build/T0bA2-P0.BIN.sim.json
```

---

## 11. 没做

- 没有写卡、没有刷机、没有跑真机（§8 的条款只是验收定义）。
- 没有实现 P1（tone 写），也没有为 P1 改任何地址。
- 没有改 stock、没有改 `docs/map/T0bA2-DESIGN.md`（设计若与实现冲突，以本报告的偏差清单为准，等 captain 收敛）。
- 没有 push。
