# T0bA2-P0b 构建与离线门禁（t79 修复版）

> 状态：**t79 重建包，t80 独立重审 PASS_WITH_FINDINGS（离线）；已写第 7 张卡（7/12），待真机 5 连拍；未刷机、未验收。**
> 上游：`docs/map/T0bA2-P0-RESULT.md`（P0 的 `[firmup]` 挂载钩正常开机不执行）、`docs/map/T0bA2-P0b-AUDIT.md`（t78 审核，265 行）
> 本包：`build/T0bA2-P0b.BIN` sha256 `6080eae49ed6f13ba063b76387ef9f186b9b39b6140a09045828db5b02c3bc84`，69,599,232 B
> 只读包：读 LOOKS/P4TEST，**不写 tone / 矩阵 / 色度**；记录 `D=P4R`、`T=0 M=0 Q=0`

## 0. t79 修了什么（对应 t78 的 F1/F4/F5/F6）

| t78 缺陷 | 本版处理 | 证据 |
|---|---|---|
| **F1 high**：latch 分支 `movbu (57,a2),d0; bne Lmret` 把 latch 字节当返回值，第二次进入返回 `0x0A` | latch 挪到**专用字节 `0x605F2A3A`**（原是 0x2A38..0x2A39 = `D_SEL`，被 `SELECT.TXT` 的 `"1\n"` 写成 `0x0A`）；latch 分支改为 `bne Lok` 落到公共 `clr d0`；三条出口各自决定 d0 | §5 字节级 + `second_mount` 用例：第二次 `D0=0x0`，`fopen/fread/fclose` 增量 0/0/0，`file_mount` 增量 1 |
| **F4**：`bad_crc` 语义被误读 | 改名 `bad_payload_crc`（坏槽表 `payload_crc32` → `C=1`、`E=0C`），并新增 `bad_header_crc`（坏头 CRC 字段 `0x24` → `C=0`、`E=0D`、`X=00000000`） | §6 十个用例表 |
| **F5**：报告里 stock 字节/边界写错 | 本文件按实测重写：stock 5 B `cd 3b b2 e0 10`、新 5 B `dc a9 83 08 00`、code1 `0x605F2470..0x605F25E9` 377 B、mount 桩 `0x605F24B4..0x605F24F6`、code2 `0x605F2674..0x605F29F5` 897 B、data `0x605F2A00..0x605F2B10` 272 B | 本文件 + `build/T0bA2-P0b.allow.json` |
| **F6**：`mov d0,(0,SP)` 是死保存 | **删除**（该槽被 loader 的 RA 覆盖、从未读回）；释放的 2 B 以两个 `nop` 放在 mount 尾 `jmp` **之前**，使尾 jmp 仍在 `0x605F24F1`、code1 仍 377 B（`tools/verify_caps.py` 的 p4t0b 常量不在本任务写范围，不能改） | §2 反汇编 |
| **F2/F3**（未证，不许当已证） | 见 §7：正常开机是否走 `0x6056A10B` 仍无真机证据；`0x6056A0E8` 有 24 个直接调用者（`0x6056A770..0x6056D4DD`），latch 只保证每 boot 一次、不保证只在正常挂载路径执行 | §7 |
| **F7**（info） | mock 结果只作"错误返回/挂载语义"证据，不当真机证据 | §8 证据等级 |

## 1. 钩点与桩

- **mount 钩**：`0x6056A10B`（`fileif_mount 0x60565346` 的调用点，调用方 `0x6056A0E8`）
  - stock 5 B：`cd 3b b2 e0 10` = `call 0x60565346,[d2,d3,a2],0x10`
  - 新 5 B：`dc a9 83 08 00` = `jmp 0x605F24B4`（disp = 目标 − 站点）
  - 返回点：`0x6056A110`（stock 的 `mov d0,d2`，其后 `exthu / cmp 0,d1 / beq`）
- **APP1 钩**：`0x604F8F4E` 8 B → `0x605F2470`（`dc 22 95 0f 00` + 3 B 零填充），返回 `0x604F8F56`
  - 桩复刻 stock 首条 `mov a0,(28,sp)`，再构造 `d0 = a0 + 0xbc` 后跳回
- **mount 桩（Lmount，66 B 含 2 nop）**：`add -0x14,sp` → 保存 `d2/d3/a2/a3`（**不保存也不回写 d0**）→ 原样重发 `call 0x60565346,[d2,d3,a2],0x10` → 三条出口
- **loader（code2）**：mount 成功且本 boot 未 latch 时执行；`call PH_LOADER,[],0x04`（frame 0x04 = RA），`ret [],0x04`，SP 对称

## 2. mount 桩反汇编（本包实测，`0x605F24B4`）

```text
605F24B4  F8 FE EC          add 0xec,SP            ; add -0x14,SP
605F24B7  4A 04             mov d2,(4,SP)          ; ← 不再有 mov d0,(0,SP)
605F24B9  4E 08             mov d3,(8,SP)
605F24BB  4B 0C             mov a2,(12,SP)
605F24BD  4F 10             mov a3,(16,SP)
605F24BF  DD 87 2E F7 FF E0 10   call 0x60565346,[d2,d3,a2],0x10
605F24C6  A0 00             cmp 0x0,d0
605F24C8  C9 1C             bne 0x605F24E4          ; ① mount 失败：d0 原值放行
605F24CA  FC DE 00 2A 5F 60 mov 0x605f2a00,a2       ; DATA base
605F24D0  F8 42 3A          movbu (58,a2),d0        ; latch = 0x605F2A3A（专用字节）
605F24D3  A0 00             cmp 0x0,d0
605F24D5  C9 0E             bne 0x605F24E3          ; ② 已 latch：跳到 clr d0
605F24D7  80 31             mov 0x31,d0
605F24D9  F8 52 3A          movbu d0,(58,a2)        ; latch = '1'
605F24DC  DD 98 01 00 00 00 04   call 0x605f2674,[],0x4   ; loader
605F24E3  00                clr d0                  ; ③ 首次成功 / ② 已 latch
605F24E4  5A 04             mov (4,SP),d2
605F24E6  5B 08             mov (8,SP),d3
605F24E8  5E 0C             mov (12,SP),a2
605F24EA  5F 10             mov (16,SP),a3
605F24EC  F8 FE 14          add 0x14,SP
605F24EF  CB                nop                     ; 2 B 填充（放 jmp 之前）
605F24F0  CB                nop
605F24F1  DC 1F 7C F7 FF    jmp 0x6056a110
```

## 3. 段与允许区

| 段 | 范围 | 长度 | 说明 |
|---|---|---|---|
| `hook_mount` | `0x6056A10B..0x6056A110` | 5 B | 原 stock `call` → `jmp` |
| `hook_app1` | `0x604F8F4E..0x604F8F56` | 8 B | 原 stock 3 条 → `jmp` + 3 B 零 |
| `code1` | `0x605F2470..0x605F25E9` | 377 B | Lap1 `0x605F2470`、Lmount `0x605F24B4`、HEX/SETE 助手 `0x605F24F6`、Lp4 `0x605F2567`（80 B，`ret [],0x04`）、ACRC `0x605F25BA` |
| `code2` | `0x605F2674..0x605F29F5` | 897 B | loader（读 LOOKS/P4TEST、算 CRC、写记录） |
| `data` | `0x605F2A00..0x605F2B10` | 272 B | 哨兵 `0x605F2A00=0xDEADBEEF`、路径、缓冲、96 B 模板 `0x605F2AB0`、latch `0x605F2A3A` |

- 零区占用：`377 + 897 + 272 = 1546 B`（`0x605F2470..0x605F2B10` 共 1684 B），余 138 B
- `0x605F2600..0x605F2674`（116 B）是 **P40b**，本包不写
- `0x605F25E9..0x605F2674` 是 code1/code2 之间的未用空隙，本包不写
- `0x605F2A3A` 是专用 latch 字节；`0x2A38..0x2A39` 仍是 `D_SEL`（`SELECT.TXT` 读缓冲），互不重叠

## 4. 记录格式（APP1 阶段）

```text
T0bA2 F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=1 E=00 U=D481 R=000 A=0 N=0 T=0 M=0 Q=0 D=P4R
```

| 字段 | 含义 |
|---|---|
| `F` | 家族（0 缺省 / 1 / 2），来自 `SELECT.TXT` 两字节内容 |
| `H` | 头结构位（8 项：`EM10`/`LK01`/ver 1/hsize 0x40/slots 4/slot_size 0x280/payload_off 0x140/file_size 0xB40） |
| `C` | **头 CRC 位**（与头里的 `0x24` 相符=1）；`C=0` 时 `X=00000000` |
| `X` | 头 CRC 8 位十六进制 |
| `L` | 槽号 1..4（0 = 未知） |
| `K` | 槽表项 `look_id`（十六进制两位） |
| `P` | 盘符候选序号 0..5（只记录，不判死） |
| `S` | 恒 `0001`：latch 保证每 boot 只跑一次 loader |
| `G` | 阶段位：`0` = 挂载阶段写的记录、`1` = APP1 阶段拷贝 |
| `E` | 错误码（见 §5 表） |
| `U` | 该槽 **640 B** `payload_crc32` 的低 16 位（失败 `0000`） |
| `R` / `A` / `N` | P0 字面量 `000` / `0` / `0`（本包不写表、不 apply、不选 tone 槽） |
| `T`/`M`/`Q` | `0/0/0` = tone / 矩阵 / 色度全不写 |
| `D` | 包标记 `P4R` |

E 码：`00` 成功、`02` 六盘都打不开 LOOKS、`03` P4TEST 打不开、`04` P4TEST 短读、`09` 头短读、`0A` payload 越界、`0B` default_slot≥4/槽表短读、`0C` payload CRC 不符、`0D` 头结构位或头 CRC 不符、`EE` 哨兵未武装。

## 5. F1 的字节级证明

1. **latch 不与 `D_SEL` 重叠**（同一镜像、mount 跑完后读回）：`0x605F2A3A = 0x31`（`'1'`），而 `0x605F2A38..0x605F2A39 = 31 0A`（`"1\n"`，正是被 `SELECT.TXT` 读进来的）。t78 的 F1 就是 latch 落在 `0x2A39`，被 `0x0A` 覆盖后当返回值返回。
2. **第二次进入返回 0**：`second_mount` 用例先在干净镜像上跑一次 mount（`apply_mem` 回写），再以 `PC=0x6056A10B` 跑到 `0x6056A110`：`status=breakpoint`、`D0=0x0`。
3. **不重复读卡**：mock 调用计数增量 `{open:0, read:0, close:0, fm:1}` —— 只重发了 stock 的 `file_mount`，没有任何 `fopen/fread/fclose`。
4. **记录未被第二次 mount 改动**：第二次跑完从 `0x605F2AB0` 读 96 B，与 golden 逐字符相同。

## 6. libsim（`build/T0bA2-P0b.BIN.sim.json`，10 用例 / 59 检查 / rc=0）

每例两段链：① `PC=0x6056A10B` → break `0x6056A110`（mount 桩 → loader → 记录写进 `0x605F2AB0`）；把该段内存回写镜像；② `PC=0x604F8F4E` → break `0x604F8F56`（APP1 轻钩 → 96 B 记录写 `0x61894CA4` 并置 `G=1`）。所有 file_mount/fileif 调用在**模拟镜像**里改指 mock，真包保持真调用（由 `second_verify` 解析）。

| 用例 | 记录（挂载阶段 / APP1 只改 G） | 校验点 |
|---|---|---|
| `mount_ok` | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 E=00 U=D481` | 5 项（含 tone 窗口 0 字节变化） |
| `second_mount` | 同上；第二次 `D0=0`，计数增量 0/0/0/1，latch=`31`、`D_SEL=310a` | 14 项 |
| `no_card` / `no_looks` | `H=0 C=0 X=00000000 L=0 K=00 P=6 E=02 U=0000` | 5 项 |
| `short_header` | `F=1 H=0 C=0 X=00000000 P=0 E=09` | 5 项 |
| `bad_header_crc` | `F=1 H=1 C=0 X=00000000 L=0 K=00 E=0D U=0000` | 5 项（新增，t78 F4） |
| `bad_payload_crc` | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 E=0C U=0000` | 5 项（改名，t78 F4） |
| `p4_missing` | `H=1 C=1 L=1 K=01 E=03 U=D481` | 5 项 |
| `sentinel_cleared` | `F=0 … E=EE U=0000`，0 次 fileif | 5 项 |
| `mount_fail`（`file_mount` 返回 1） | 模板原样（`F=. … S=.... E=..`），仅 APP1 阶段 `G=1` | 5 项 |

十个用例的 tone 窗口 `0x605DAF00..0x605DBF00`（4 KiB）全部 **0 字节变化**。

## 7. F2/F3：仍未证的部分（不许当已证）

- **F2**：正常开机是否真的执行 `0x6056A10B` —— 没有真机证据。P0b 的 `F=1/G=1` 只能说明"挂载钩在某个被执行的路径上跑过"，不能证明是正常开机挂载路径；P0 的 `[firmup]` 钩就是这样被真机否掉的（5 张只有 APP1 记录、`F=.`）。
- **F3**：`0x6056A0E8` 有 **24 个直接调用者**（`0x6056A770..0x6056D4DD`），钩点在共享函数内，**每次调用都触发**。format / test / 重复挂载都会命中；latch 只保证"每 boot 只读一次"，不保证"只在正常挂载路径执行"，也不保证"每 boot 一定会执行"。
- 因此本包只能证明：**如果** `0x6056A10B` 被执行，它不会破坏 `file_mount` 的返回值（F1）、不会重复读卡、不写任何表（§5/§6）。"会不会执行"必须真机回答。

## 8. 门禁（全部实跑，rc=0）

| 门 | 命令 | 结果 |
|---|---|---|
| model | `tools/model_gate.py --pkg build/T0bA2-P0b.BIN` | `MODEL_OK` 7 预测 / 7 可读出 |
| 容器 | `tools/audit_beta_pack.py build/T0bA2-P0b.BIN` | `[OK] hook=8414`，matrix 原厂 m0 未动 |
| 两钩 | `tools/patch_check.py --run build/T0bA2-P0b.BIN .tmp/t79/t0ba2p0b_check.json` | `[ALL PASS]`（`0x6056A10B→0x605F24B4`、`0x604F8F4E→0x605F2470`、`0x6056A10B→0x6056A10B` 线性可达） |
| 段内合法 | `tools/check_stub_region.py --target 0x605F24B4 --caller 0x6056A10B --need 66` | `STUB_OK`（段3，余量 457548 B） |
| 段内合法 | `tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 63` | `STUB_OK`（段3，余量 457616 B） |
| 独立复核 | `tools/second_verify.py build/T0bA2-P0b.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b.allow.json` | `PASS` block=0 warn=0（101 段 / 1305 B 全在 5 个允许区） |
| 能力 | `tools/verify_caps.py --pkg p4t0b --bin build/T0bA2-P0b.BIN` | `CAPS_OK 5/5` |
| 模拟 | `python .tmp/t79/sim_p0b.py` | 10 用例 / 59 检查 / rc=0，`closed: true`，sha 一致 |

`verify_caps` 的 `p4t0b` 档（`tools/verify_caps.py`，本任务未改它）：mount `0x6056A10B` 5 B → `0x605F24B4`、code1 377 B、尾 `0x605F24F1`、返回 `0x6056A110`；APP1 `0x604F8F4E` 8 B → `0x605F2470`；`cap_t0b_layout` 复用 P0 layout 只换 `FM/frame`；`WHITELIST0_T0B` 覆盖 5 个允许区。

## 9. 真机验收条款（t76 F1，**本次未执行**）

前置：本包未写卡；第 7 张卡需用户明确授权（6/12 卡的 `L:` 仍是 P0，`CARD_OK sha=72c6…`）。

上卡后必须按这三条判：

1. **连拍 5 张不重启**：带 `SELECT.TXT=1\n` + `LOOKS1.BIN` + `LOOKS2.BIN` + `P4TEST.BIN` 的卡，正常开机、连续拍 5 张，相机全程**不重启**、不丢卡、不出现"无法写入"。
2. **JPEG 完整可解码**：5 张全部能在电脑上解码，`APP1` 段长仍为 `0xA3FE`，`UserComment` 可读。
3. **EXIF 可解析**：第 2–5 张的 `UserComment` 出现 `T0bA2 F=1 H=1 C=1 … D=P4R`；`G=1` 只表示 APP1 轻钩跑过，**不表示挂载成功**。

判定：

- 三条全过 → P0b 只读路径在真机成立，可以进 P1（写表）的证据链。
- 任一条不过（重启 / JPEG 坏 / 无记录 / `F=.`）→ 本包不可上卡；`G=0` 或 `F=.` 说明正常挂载调用点仍未被覆盖，转 P0b2，不再往 P4A1 走。
- 回滚：把 `0x6056A10B` 原 5 B（`cd 3b b2 e0 10`）与 `0x604F8F4E` 原 8 B 写回即回 stock 语义，`second_verify` 对 stock+P40b 复核。

## 10. 证据等级与未做

| 结论 | 等级 |
|---|---|
| 钩点/帧/返回点、SP 对称、尾 jmp 位置 | 静态已证 + `patch_check` / `check_stub_region` / `verify_caps` |
| mount 桩重发原 call、三条出口的返回值语义、F1 不重叠、第二次 `D0=0`、不重复读 | libsim（真指令 + mock 存储） |
| 记录字段与 LOOKS1 槽表/640 B CRC 的对应 | libsim + 独立复算（`payload_crc32` 覆盖 640 B，非 512 B） |
| 正常开机是否执行 `0x6056A10B`（F2） | **未证** |
| 24 个调用者带来的 format/test/重复挂载风险（F3） | **未证**（只做了 latch 兜底） |
| 真机连拍 5 张不重启 / JPEG 可解码（t76 F1） | **未证**，本任务不跑真机 |

未做：写卡、刷机、真机测试、P1 写表、tools/verify_caps.py 的任何改动（写范围外）、P40b 安装。

## 11. t80 独立重审（PASS_WITH_FINDINGS）

`docs/map/T0bA2-P0b-AUDIT.md` §11 追加；旧 `50e71348…` 的 FAIL §0–§10 原样保留。

- **F1 关闭**：latch 在 `0x605F2A3A`，与 `D_SEL 0x2A38..2A39=31 0A` 不重叠；三条 d0 出口正确；独立第二次 mount：PC `0x6056A110`、`D0=0`、open/read/close 增量 0/0/0、fm +1、记录 96 B 不变、latch=31；mount 失败 `D0=1`。
- **F4 关闭**：`bad_header_crc` → H=1 C=0 X=00000000 **E=0D**；`bad_payload_crc` → H=1 C=1 X=7B606F69 **E=0C** U=0000；tone 0 改动。
- **F5/F6 关闭**：stock `cd 3b b2 e0 10`、新 `dc a9 83 08 00`；code1 377 B、code2 897 B、data 272 B；P40b 未写；尾 jmp `0x24F1`、两个 nop 在 `0x24EF/F0`；死保存已删。
- **F2/F3 不可静态证**：`0x6056A0E8` 24 个直接调用者（8 函数，含 DCF `0x6056BD34`）；latch 只保证每 boot 一次，不保证只在正常挂载路径执行，也不保证正常开机命中；P0b 无真机记录。
- 只读边界：diff 101 段/1,305 B 全在 allow；P40b/tone/matrix/chroma 逐字节 0；code 内 tone/matrix/chroma imm32 0 次。
- 六门+能力回归全 rc=0；独立 libsim 10 例/59 检查全过，closed=true，sha 一致。
- **结论：可申请第 7 张卡**；不等于已上卡/已验收。上卡条件：用户授权第 7 张；真机 5 张第 2–5 张 `F=1/G=1/S=1`、不重启、JPEG 可解码、EXIF 可解析；U3（loader 在 wrapper 内、锁重入）若挂起立即停止；U4 首次 E≠00 不重试需重启。
