# T0b-L 全流程模拟（P4.1 T0b-L / t52）

> 证据等级：**模拟**（libsim / penf-mn103，fileif 为 mock）。本文所有“通过”只表示**桩内分支与记录格式**按设计工作；不表示真机 fileif、盘符或快门时序可用。未上卡、未刷机、未写卡。

## 1. 结论

- **执行链路通**：28 个用例全部执行成功（进入 `0x604F8F4E` → 桩 → 读卡模型 → 记录 → `0x604F8F56` 恢复，0 fault），其中 27 例记录逐字段与独立参考模型一致；`slot1_ok` 一例暴露出下面的 F1/F2。
- **t56 已修**：上轮暴露的 F1（`K` 恒 `00`、越区写 `0x605F2B21`）与 F2（`S` 恒 `0001`）都已修掉，重建后 **28/28 全过**、0 fault、无区外写；新包 `build/T0bL.BIN` sha256 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`（桩仍 1004 B）。详见 §9。
- **上轮发现 2 个构建期代码生成缺陷**（不是设计问题，也不是模拟器问题），1 个失败用例把它们暴露出来 —— 根因与修法保留如下：
  - **F1 `K` 恒 `00`**：K 的存储指令落在 `DATA+0x121`（`0x605F2B21`，**活 u16 表内**），而记录从 `DATA+0xA5` 读 ⇒ `K=00`；若槽 `look_id≠0`，还会把 1 字节写进活表。根因：`.tmp/t51/build_t0bl.py` 的 `store_byte()` 生成 DATA 相对操作数，而 `_fold_a0()` 删掉了前一条 `mov D_SLT,a2`，汇编器把 0x7C 的基址增量叠进该操作数（0xA5+0x7C=0x121）。
  - **F2 `S` 无法递增**：ENTRY++ 的存储写成 `mov d2,(0,a2)`（应为 `(4,a2)`）⇒ `CTRL` 低 16 位恒 0，记录 `S` 每次都是 `0001`；随后哨兵拷贝又把 `DATA+0` 覆盖回 `DEADBEEF`，所以只有 `CTRL` 留下痕迹。根因同上：`mov D_CTRL,a2` 被 `_fold_a0()` 当死代码删掉，`a2` 仍是 DATA 基址。
- **F3 语义与设计伪代码不一致（非缺陷）**：本盘符 `SELECT.TXT` 缺失/非法/0 字节时，实现**不回退、直接在同一盘符试 LOOKS1**（`F=0 H=1 C=1 E=00`），而 `P4-T0BL-DESIGN.md` §6 写的是“换下一个盘符”。
- **不改表**：28 例全部 0 fault，桩内静态扫描无 apply 窗口立即数、无 `fwrite`/`format` 调用；唯一的区外写入就是 F1 的 `0x605F2B21`（1 字节）。成功路径都只写 `DATA`、`EXIF` 记录与调用者栈帧。
- **om-emu 复测（APP1 HLE 缺口）**：E120 still 仍走 `S-RECFILE` 替身（`standIns` 含 `S-RECFILE`，JPEG 由 lab 现编），`0x604F8F4E` 与 5 个调用点命中 **0**；`get_media_status` 109 次。**不能**拿 om-emu 当 T0b-L 执行证据。

## 2. 装置

| 项 | 值 |
| --- | --- |
| 包 | `build/T0bL.BIN`（69,599,232 B） |
| 包 sha256 | `fa5de3856895427af9d21ca102451b91128cea2b4dae55208e6ab0e60b2e8970` |
| 模拟镜像 | `.tmp/t52/base_sim.bin`（sha256 `47c41e4ca5c6c85e2e21383ac6f184bc350b6c55b1e0bbd7791f37a9a03fdd44`） |
| 引擎 | `.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe (libsim, PFMN002)` |
| 桩 | `0x605F2610..0x605F29FC`（1004 B）；哨兵 `0x605F2600`；前置段 `0x605F2470`/CRC `0x605F2500` |
| 数据区 | `0x605F2A00..0x605F2B0F`；记录 96 B @ `0x61894CA4` |
| 模拟补丁 | simulation image only: d32 calls in 0x605F2400..0x605F2A00 that target fileif fopen/fread/fclose are retargeted to mocks at 0x605F2C00/0x605F2C80/0x605F2D80; the shipped build/T0bL.BIN keeps the real fileif targets |
| 卡模型 | "host-side card at 0x61E20000 via --poke: drive letter, per-file exists flags, SELECT bytes, 64 B header + 128 B slot table (LOOKS1/LOOKS2), 16 B P4TEST" |

模拟补丁只改**内存镜像**的 3 类 call 目标（fopen 3 处、fread 5 处、fclose 7 处），真 `build/T0bL.BIN` 原样未动。

卡模型（`0x61E20000`，0x300 B）布局：`+0x00` 盘符、`+0x01` exists 位（b0 SELECT / b1 LOOKS1 / b2 LOOKS2 / b3 P4TEST）、`+0x02..05` 各文件长度、`+0x06` 当前家族、`+0x08` SELECT 内容、`+0x10/0x110` LOOKS1/2（64 B 头 + 128 B 槽表）、`+0x210` P4TEST 16 B、`+0x2F0/2F4/2F8` 读位置计数。LOOKS1/2 用同一份“64 B 头 + 4×640 B”布局（本轮只读头与槽表，载荷不取）。

每个用例：`tools/em10_run.py --pc 0x604F8F4E --breakpoint 0x604F8F56`，从 `0x61E08000` 起给 0x8000 B 栈/堆，`A0=0x61E08000`、`SP=0x61E10000`；停止后从 memory dump 取记录 96 B 与数据区 0x110 B。

## 3. 覆盖矩阵（28 例）

| 用例 | 场景 | F | H | C | X | L | K | P | S | G | E | U | R | 结果 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ok_f1_a` | SELECT=F1 on A | 1 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `ok_f2_a` | SELECT=F2 on A | 2 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `ok_f1_c` | drive C | 1 | 1 | 1 | 125F | 1 | 00 | 2 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `ok_f1_f` | drive F | 1 | 1 | 1 | 125F | 1 | 00 | 5 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `sel_missing` | SELECT.TXT absent | 0 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `sel_invalid` | SELECT="X" | 0 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `sel_empty` | SELECT 0 bytes | 0 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `looks_missing` | LOOKS absent | 0 | 0 | 0 | 0000 | 0 | 00 | 6 | 0001 | 1 | 02 | 0000 | 00 | PASS |
| `magic_bad` | magic bad | 1 | 0 | 1 | 7933 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `version_bad` | version=2 | 1 | 0 | 1 | 1578 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `hsize_bad` | header_size=0x30 | 1 | 0 | 1 | 9EB5 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `slotcount_bad` | slot_count=5 | 1 | 0 | 1 | 7778 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `slotsize_bad` | slot_size=0x200 | 1 | 0 | 1 | 5390 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `payloadoff_bad` | payload_off=0x100 | 1 | 0 | 1 | E4A5 | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `filesize_bad` | file_size=0x800 | 1 | 0 | 1 | C3AE | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `crc_bad` | header CRC wrong | 1 | 1 | 0 | 125F | 1 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `default_slot_bad` | default_slot=5 | 1 | 1 | 1 | 5918 | 0 | 00 | 0 | 0001 | 1 | 0B | 0000 | 00 | PASS |
| `slot_plen_bad` | slot payload_len=0x200 | 1 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 0A | 0000 | 00 | PASS |
| `slot_poff_bad` | slot payload_off=0xB00 | 1 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 0A | 0000 | 00 | PASS |
| `header_short` | LOOKS header 32 B | 1 | 0 | 0 | 0000 | 0 | 00 | 0 | 0001 | 1 | 09 | 0000 | 00 | PASS |
| `p4_missing` | P4TEST absent | 1 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 03 | 0000 | 00 | PASS |
| `p4_short` | P4TEST 8 B | 1 | 1 | 1 | 125F | 1 | 00 | 0 | 0001 | 1 | 04 | 01C6 | 08 | PASS |
| `ok_f1_b` | drive B | 1 | 1 | 1 | 125F | 1 | 00 | 1 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `ok_f1_d` | drive D | 1 | 1 | 1 | 125F | 1 | 00 | 3 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `ok_f1_e` | drive E | 1 | 1 | 1 | 125F | 1 | 00 | 4 | 0001 | 1 | 00 | 014A | 16 | PASS |
| `slot1_ok` | default_slot=1 | 1 | 1 | 1 | F88B | 2 | 00 | 0 | 0001 | 1 | 00 | 014A | 16 | **FAIL** |
| `f2_looks2_missing` | F=2 but LOOKS2 absent | 0 | 0 | 0 | 0000 | 0 | 00 | 6 | 0001 | 1 | 02 | 0000 | 00 | PASS |
| `sentinel_cleared` | sentinel broken | 0 | 0 | 0 | 0000 | 0 | 00 | 0 | 0001 | 1 | EE | 0000 | 00 | PASS |

说明：`F`=家族（0/1/2）、`H`=头结构位、`C`=头 CRC 位、`X`=算出 CRC 低 16、`L`=slot+1、`K`=look_id、`P`=命中的盘符序号、`S`=进入次数、`G`=READ_DONE、`E`=错误码、`U`=P4TEST 前 16 B 和、`R`=读到的字节数。

## 4. 用例语义（按组）

- **成功路径**：`ok_f1_a/c/f`（盘符 A/C/F）、`ok_f1_b/d/e`（B/D/E）——六盘符各 1 例；`F=1/2` 取决于 `SELECT.TXT` 首字节，`P` 是盘符循环序号。
- **SELECT 异常**：缺失、非法（`X\n`）、0 字节 —— 都是“本盘符试 LOOKS1，失败继续下一个盘符”；记录 `F=0 H=1 C=1 E=00`（见 F3）。
- **LOOKS 缺失**：LOOKS1 与 LOOKS2 都缺 → 6 盘全败 `E=02 P=6`；`F=2` 但 LOOKS2 缺 → **不回退** LOOKS1，同样 `E=02 P=6`。
- **头结构位**：magic/version/header_size/slot_count/slot_size/payload_off/file_size 各错 1 位 → `H=0 C=1`，`X` 仍写算出值（不同值域覆盖了 CRC 的输入变化）。
- **CRC**：头 CRC 错 → `H=1 C=0 X=125F`。
- **槽表**：`default_slot=5`（越界）→ `E=0B L=0`；槽 `payload_len≠0x280` 或 `payload_off+0x280>0xB40` → `E=0A`；`default_slot=1` → `L=2`（K 见 F1）。
- **短读/缺失**：头只读 32 B → `E=09`；P4TEST 缺失 → `E=03`；P4TEST 只读 8 B → `E=04`（`U` 含缓冲残留，不作断言）。
- **哨兵**：清零 → `E=EE`，且**完全不碰 fileif**（mock 计数 0）。

## 5. Findings

### F1（中，t56 已修）`K` 恒 `00`，且向活表 `0x605F2B21` 写 1 字节

证据：`slot1_ok` 的记录 `L=2 K=00`；数据区 `K`(DATA+0xA5)=0；模拟内存 `0x605F2B21` 由 `00` 变 `01`（即 look_id=1）。反汇编：

```
605f2835 fa428c00  movbu (140,a2),d0   # 0x8C = 槽项 +0x10，读到的确是 look_id=1
605f2839 fa522101  movbu d0,(289,a2)   # 应写 DATA+0xA5=165，实际 289 ⇒ 0x605F2B21
605f283d fa668e00  movhu (142,a2),d1   # 槽 payload_len
```

根因（构建脚本）：`.tmp/t51/build_t0bl.py:257` `store_byte()` 生成 `movbu src,(addr-DATA,a2)`；`:526` 处调它写 D_K。它前面的 `mov D_SLT,a2` 被 `_fold_a0()`（`:274-275`）当死代码删除，汇编器又把 `D_SLT-DATA=0x7C` 的基址增量叠进该 DATA 相对操作数 ⇒ `0xA5+0x7C=0x121`。

影响：`K` 字段永远读不到；`default_slot≠0` 时活表被写 1 字节（本模拟无功能后果，但真机若该表在使用中，属于未申报的越区写）。

### F2（中，t56 已修）`S` 无法递增（ENTRY 计数失效）

证据：每次进入后 `CTRL=0x00010000`（ENTRY 低 16 位=0），记录 `S` 恒 `0001`。反汇编：

```
605f262b f80604  mov (4,a2),d1    # 读 CTRL 低 16
605f2633 2a01    add 0x1,d2
605f263d f81a00  mov d2,(0,a2)    # 应写 (4,a2)，实际写 DATA+0
605f268b f81200  mov d0,(0,a2)    # 哨兵拷贝又覆盖 DATA+0
```

根因：同 F1 的 `_fold_a0()` —— `build_t0bl.py:300` 的 `mov D_CTRL,a2` 被删除，`a2` 仍是 DATA 基址，于是 `mov (a2)/(a2)` 都落在 `DATA+0`。

影响：设计要求的“每拍 `S` +1”在真机上不成立（至少不会超过 1）；`READ_DONE` 单独写在 `(4,a2)` 是对的，所以防重入仍然有效。

### F3（低，t56 已对齐文档）SELECT 缺失时的盘符语义

实现（三例一致）：`F=0 H=1 C=1 E=00 P=0`，即本盘符 SELECT 打不开就**直接在同一盘符试 LOOKS1**；`P4-T0BL-DESIGN.md` §6 写“本盘符没有 SELECT → 下一个盘符”。两条都安全（最终都会 6 盘扫完），但报告/设计要对齐。

## 6. 能证 / 不能证

| 能证（模拟） | 不能证 |
| --- | --- |
| 桩进入/退出、寄存器与栈平衡（每条用例都停在 `0x604F8F56`，无 fault） | 真实 fileif ABI：`fopen/fread/fclose` 是 mock，真实实现的返回约定、错误码、栈帧未验证 |
| 头结构位、CRC、槽表检查的分支与错误码 | 真实盘符行为（A..F 在真机是不是这些名字、SD 是否挂载） |
| 记录 96 B 的偏移与格式、`S=1 G=1` | 快门时序：一次 JPEG 是否只进一次钩子、`S` 是否按拍递增（F2 已表明实现不递增） |
| 哨兵失败时的“完全不碰 fileif” | 与 EXIF 其余字段的共存（真机 APP1 段长/填充） |
| 桩内无 apply/写卡（静态扫描 + 0 fault + 无区外写） | 真机 tone/矩阵/色度是否被别处改（本桩不写，但整机仍可能） |

## 7. 真机前缺口

1. **F1/F2 需要在 t51 构建脚本修掉后再打一版包**（`store_byte` 的 `a2` 假设、`_fold_a0` 的删除规则），并重跑本模拟 28 例 + t51 的 golden 两例；本任务不改固件。
2. **真实 fileif 契约**：mock 只按设计返回 (fd/0/长度)，真机 `fopen` 的失败码、`fread` 的短读语义、`get_media_status` 的 0x3780 含义需真机或真实 fileif 仿真。
3. **盘符与挂载**：A..F 六候选只是探测序；真机 SD 挂载点、卡根路径大小写、`SELECT.TXT` 编码需上卡。
4. **快门时序**：需要真机在“拍一张”时确认 `0x604F8F4E` 恰进入一次；若多次，`S`/`G` 的语义按 F2 修正后才有意义。
5. **EXIF 共存**：记录写 `0x61894CA4`（96 B），真机上需确认与 APP1 其余字段、`k/key` 区、厂商注释不冲突。
6. **失败回退**：本桩失败只写记录、不改图像（已证）；真机上仍需确认 EXIF 写失败不影响 JPEG 生成。

## 8. 复现

```
python tools/t0bl_flow_sim.py            # 28 例，写 build/T0bL.flow.sim.json
python .tmp/t52/gen_doc.py               # 由 json 生成本文（数字一致）
node .tmp/t43/still_probe2.mjs           # om-emu E120 still：0x604F8F4E 0 命中（APP1 HLE 缺口复测）
```

附：`build/T0bL.flow.sim.json` 每例含 `command`、`record`、`model`、`checks[]`、`data{}`、`stray_writes[]`；静态检查字段 `static_checks`（`forbidden_imm_hits=[]`、`fwrite_or_format_calls=[]`、`ok=true`）。

## 9. t56 修复结果（本轮）

### 9.1 两处构建缺陷的修法（都在构建脚本，不改设计、不改桩布局）

| 缺陷 | 直接原因 | 修法（`.tmp/t51/build_t0bl.py`） | 复验 |
| --- | --- | --- | --- |
| F1 `K` 写 `DATA+0x121` | `store_byte()` 发的偏移本身已是 DATA 相对，但 `fold_data_ptr()` 仍把上一条 `mov D_SLT,a2` 留下的 `delta=0x7C` 叠进 `(d,a2)` | `store_byte()` 行尾打 `# sb` 标记；折叠时带标记的行**不吃 delta**，按 DATA 相对原样输出 | `605F2839` 由 `fa522101` → `fa52a500`（`movbu d0,(165,a2)`），槽 `look_id=1` 时记录 `K=01`、`0x605F2B21` 不再变 |
| F2 `S` 恒 `0001` | ENTRY++ 中间的 `Lcnt` 标签把 delta 归零，写指令变成 `mov d2,(0,a2)` | 折叠规则改为**只有 `call` 归零**，标签不再归零 | `605F263D` 变成 `f81a04`（`mov d2,(4,a2)`）；预置 `CTRL=0x00000001` 再跑一次，记录 `S=0002`、`CTRL=0x00010002` |

两处合计 0 字节变化：桩仍 **1004 B @0x605F2610..0x605F29FC**，stage2 101 B、CRC 86 B、数据 `0x605F2A00..0x605F2B10` 不变。

### 9.2 F3 的裁决：**把设计文档改成实现**

- 实现（三例一致）：本盘符 `SELECT.TXT` 缺失/非法/0 字节 → `F=0`、家族 1、**先在同一盘符**试 `LOOKS1.BIN`；只有 `LOOKS<F>` 也打不开才换下一个盘符。
- 理由：① 与 §1.2 "一卡一盘符"的假设一致——发布卡三个文件放同一分区；② 少一次跨盘搜索，成功路径 `≤8` 次 open 不变；③ 代码不改，桩字节预算（余 4 B）不动。
- 动作：`docs/map/P4-T0BL-DESIGN.md` §6 的伪代码已改成上面的语义（原来写"本盘符没有 SELECT/LOOKS → 下一个"），并在注释里记了 t56 定稿。
- 失败码不变：六路都打不开时仍 `E=02`（≡`NF`）。

### 9.3 本轮结果（28 例）

```
python tools/t0bl_flow_sim.py   -> passed 28/28, 0 fault, 无区外写
  slot1_ok   T0bL F=1 H=1 C=1 X=F88B L=2 K=01 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0
  ok_f1_a    T0bL F=1 H=1 C=1 X=125F L=1 K=00 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0
  sentinel_cleared  T0bL F=0 H=0 C=0 X=0000 L=0 K=00 P=0 S=0001 G=1 E=EE U=0000 R=00 D=P4T0
```

`S` 在单进程用例里仍是 `0001`（每次模拟只进入一次）；递增由单独的双次进入检查证明：预置 `CTRL=0x00000001` 后跑 `ok_f1_a`，记录 `S=0002 G=1 E=00`、数据区 `CTRL=0x00010002`、`DATA+0` 仍为哨兵拷贝 `DEADBEEF`（不再被 ENTRY 覆盖）。

产物：`build/T0bL.flow.sim.json`（28 例逐字段）、`build/T0bL.BIN`（sha `0edf2efb…`）。
未上卡、未刷机、未写卡；mock 边界与 §6 相同。
