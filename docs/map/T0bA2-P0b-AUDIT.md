# T0bA2-P0b 独立审核（正常挂载钩只读包）

> 审核对象：`build/T0bA2-P0b.BIN`
> 审核人：qa（独立复核，不参与构建）
> 日期：2026-11-23
> 结论：**FAIL — 不可上卡**。发现 1 个 high（第二次挂载返回值破坏 `file_mount` 的 d0 语义）；修复并重审前不写第 7 张卡。


> **t80 追加（2026-11-23）**：新包 `6080eae49ed6f13ba063b76387ef9f186b9b39b6140a09045828db5b02c3bc84` 已独立重审，结论为 **PASS_WITH_FINDINGS / 可申请第 7 张卡**，见 §11。旧包 `50e7134813297c3953fe02dbf4ff6f7b0f357f403c616aafc21298f66e7aff17` 的 FAIL 记录原样保留在 §0–§10。

## 0. 结论

| 项 | 结果 |
|---|---|
| 包 sha256 | `50e7134813297c3953fe02dbf4ff6f7b0f357f403c616aafc21298f66e7aff17` |
| 五门 + 能力回归 | 全部 rc=0（见 §4） |
| 字节 diff | 102 run / 1,304 B，全部落在 allow 的 5 个范围；P40b/tone/matrix/chroma 0 改动 |
| libsim | 8 例 / 40 检查全过，`closed=true`，sha 一致 |
| 钩点/帧/返回点 | 静态已证；`patch_check` PASS、`check_stub_region` STUB_OK |
| **d0 语义（latch 路径）** | **high：第二次及以后调用返回 latch 字节（实测 0x0A），不是 0** |
| 正常开机是否执行 `0x6056A10B` | 未证（P0 的 firmup 钩未执行，只能说明另一条路径；P0b 尚无真机） |
| 是否还有其他调用者 | `0x6056A0E8` 有 24 个直接调用者；钩点在共享函数内，每次调用都会触发 |
| bad_crc 记录 C=1 | 复核：该用例坏的是 payload CRC，不是头 CRC；C=1 是头 CRC 通过，语义正确；但缺“头 CRC 坏”用例（见 F4） |

**一句话**：离线门禁和只读边界都干净，但挂载桩的 latch 分支把“已触发”当成返回值交回原厂；只要第二次调用 `0x6056A0E8`，原厂就会收到非 0 的挂载结果，不能上卡。

## 1. 审核对象与证据

| 文件 | 值 |
|---|---|
| `build/T0bA2-P0b.BIN` | 69,599,232 B，sha256 `50e71348…7aff17` |
| `build/T0bA2-P0b.model.json` | pkg `T0bA2-P0b`；6 预测 / 7 可观察 |
| `build/T0bA2-P0b.allow.json` | 5 个范围（hook_mount、hook_app1、code1、code2、data） |
| `build/T0bA2-P0b.BIN.sim.json` | `closed=true`，`bin_sha256=50e71348…`，8 例 / 40 检查 |
| stock | `stock/OLY_E_120_1400_0000_0000.BIN`，sha256 `ff9d3023…` |
| 反汇编镜像 | `.tmp/t79/dec/p0b.decoded.bin`（P0b 包 block0 payload） |
| 独立复跑的 libsim | `.tmp/t78/sim_p0b.py` → `.tmp/t78/sim_p0b.json`（不改 `build/`） |

> 只读审核：未改包、未写卡、未刷机、未构建。

## 2. 钩点、帧与返回语义（静态已证）

### 2.1 原厂 5 B

stock `0x6056A10B`：

```text
cd 3b b2 e0 10   call 0x60565346,[d2,d3,a2],0x10   ; fileif_mount
82               mov d0,d2                          ; 0x6056A110 返回落点
```

注意：`T0bA2-P0b-BUILD.md:14` 写的“原 5 B = `cd e6 01 80 68`”是 P0 的 firmup 调用，不是本钩点；实际 stock 是 `cd 3b b2 e0 10`（见 F5）。

### 2.2 P0b 5 B

P0b `0x6056A10B`：

```text
dc a9 83 08 00   jmp 0x605F24B4
```

反汇编确认目标 `0x605F24B4`；`0x6056A110` 起的 stock 字节（`82 8c cd 5b b4 a0 0c…`）在 P0b 中保持原样。

### 2.3 挂载桩 `Rmount`（0x605F24B4）

```text
605F24B4  add 0xec,SP                 ; add -0x14,SP
605F24B7  mov d0,(0,SP)               ; 保存 d0（见 F6：该槽会被 loader 的 RA 覆盖）
605F24B9  mov d2,(4,SP)
605F24BB  mov d3,(8,SP)
605F24BD  mov a2,(12,SP)
605F24BF  mov a3,(16,SP)
605F24C1  call 0x60565346,[d2,d3,a2],0x10   ; 重发原 fileif_mount，帧 0x10
605F24C8  cmp 0,d0
605F24CA  bne Lmret                   ; 挂载失败：不读不写
605F24CC  mov 0x605F2A00,a2           ; DATA
605F24D2  movbu (57,a2),d0            ; latch = DATA+0x39（D_SEL+1）
605F24D5  cmp 0,d0
605F24D7  bne Lmret                   ; 已触发过：直接返回
605F24D9  mov 0x31,d0
605F24DB  movbu d0,(57,a2)            ; latch='1'
605F24DE  call 0x605F2674,[],0x4      ; LOADER
605F24E5  clr d0                      ; 首次成功：d0=0
605F24E6  mov (4,SP),d2               ; Lmret
605F24E8  mov (8,SP),d3
605F24EA  mov (12,SP),a2
605F24EC  mov (16,SP),a3
605F24EE  add 0x14,SP
605F24F1  jmp 0x6056A110
```

帧平衡：入口 `add -0x14,SP` 与 `Lmret add 0x14,SP` 对称；原 `call` 帧 `0x10` 与 stock 一致；返回点 `0x6056A110` 与 stock 一致。**这部分没有问题。**

## 3. d0 语义与 latch 缺陷（high）

### 3.1 三条路径

| 路径 | d0 来源 | 返回给 stock | 评价 |
|---|---|---|---|
| `file_mount` 失败（`bne Lmret`） | 原调用返回的 d0 | 原值 | 正确：原厂错误处理不变 |
| 首次成功（`clr d0`） | 显式清 0 | 0 | 正确 |
| 已 latch（`movbu (57,a2),d0; bne Lmret`） | **latch 字节** | **0x31 或 0x0A（非 0）** | **错误：`Lmret` 只恢复 d2/d3/a2/a3，不恢复 d0** |

### 3.2 独立复现

用 P0b 自己的 libsim 链（first mount 已执行、latch 已置位）在 `0x6056A10B` 再跑一次，断点 `0x6056A110`：

```text
status=breakpoint  PC=0x6056A110  D0=0x0A
```

`0x0A` 不是 0；stock 在这里执行 `mov d0,d2`，把这个非 0 值当成挂载/媒体结果继续走，最终 `0x6056A0E8` 返回 `d2=0x0A`（`0x6056A12F mov d2,d0; ret`）。

latch 字节本身也不稳定：`DATA+0x38` 是 `D_SEL` 的 2 字节家族字段，loader 读 `SELECT.TXT` 的 `1\n` 后写入 `31 0a`，把 `D_SEL+1` 的 latch 覆盖成 `0x0A`；若没有 SELECT，latch 保持 `0x31`。两种值都非 0，所以“第二次调用返回非 0”是确定的，只是值不同。

### 3.3 影响

`0x6056A0E8` 有 24 个直接调用者（§4），钩点在共享函数内部，**每次调用都会经过**。正常开机只要发生第二次 mount/format/卡状态检查，stock 就会收到非 0 的挂载结果；可能导致卡被判定未挂载、后续读写失败，或调用者拿错误的媒体状态继续执行。设计文档自己也标注“共享函数，每次调用都触发，不是每次挂载一次”（`docs/map/T0bA2-DESIGN.md:57`）。

### 3.4 必需修复

1. latch 放到不与 `D_SEL` 重叠的专用字节（例如 `DATA+0x3A` 或 CTRL 的保留位），不要用 `D_SEL+1`；
2. latch 分支返回前显式 `clr d0`（或跳到 `clr d0; bra Lmret` 的公共出口），保证“已触发”也返回 0；
3. 删除或说明 `(0,SP)` 的死保存（F6）；
4. 新增 **second-mount** libsim 用例：同一镜像连续两次进入 `0x6056A10B`，断言第二次 d0=0、不重复读卡、latch 不再变化；
5. 重构建后重新跑本审核的全部门禁与 diff。

## 4. 调用者与“正常挂载 helper”确认（静态推断）

`0x6056A0E8` 函数体：

```text
6056A0E8  mov d0,d3
6056A0EA  exthu d3
6056A0EB  call 0x6056556D,[d2,a2],0xc      ; get_media_status
6056A0F0  mov d0,a2
6056A0F5  call 0x6054DBBC,[d2,d3,a2,a3],0x18
6056A101  call 0x60572A99,[d2],0xb4
6056A10B  call 0x60565346,[d2,d3,a2],0x10  ; fileif_mount（本钩点）
6056A110  mov d0,d2
6056A112  call 0x6056556D,[d2,a2],0xc
6056A12A  call 0x60564240,[a2],0x8
6056A130  ret [d2,d3,a2],0x20
```

- 它在 `fileif_mount` 前后各取一次 `get_media_status`，中间调 `fileif_mount`，返回 `d2`；静态看是 fileif 的“挂载 + 媒体状态”包装，不是 firmup（firmup 的 `file_mount` 是 `0x60EB8778`，本函数不调用它）。
- `0x6056A10B` 是调用点，不是函数；直接调用者只有 `0x6056A0E8`。
- `0x6056A0E8` 有 **24** 个直接调用者（`analysis/callers.txt`）：`0x6056A770 0x6056AD98 0x6056BE51 0x6056BE6F 0x6056BEE4 0x6056BF2B 0x6056BF6E 0x6056BF7F 0x6056C012 0x6056C030 0x6056C04E 0x6056C05B 0x6056C2BB 0x6056C365 0x6056C3AA 0x6056C3EC 0x6056C63C 0x6056C72A 0x6056C85F 0x6056CA5D 0x6056CC83 0x6056CDEC 0x6056CF24 0x6056D4DD`。
- 这些调用者都在 `0x6056A7xx..0x6056D4xx`（fileif 模块）内；没有 firmup 调用边。因此“正常 fileif 挂载包装”是 **静态推断**，不是符号/真机已证。
- **正常开机是否执行**：未证。P0 的真机只证明 firmup 的 `0x60EB8592` 不走；P0b 换到 `0x6056A10B` 后尚无真机记录。`0x6056A10B` 只有在 `0x6056A0E8` 被调用时执行；24 个调用点中是否有一条在开机挂载路径上，必须由真机 `G=1/F=1` 或 trace 回答。

## 5. 离线门禁（全部实跑，rc=0）

| 门 | 命令 | 结果 |
|---|---|---|
| model_gate（pkg） | `python tools/model_gate.py --pkg build/T0bA2-P0b.BIN` | `MODEL_OK` 6/7 |
| model_gate（model） | `python tools/model_gate.py --model build/T0bA2-P0b.model.json` | `MODEL_OK` |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA2-P0b.BIN` | `[OK]` len=69,599,232 hook=8414 m0 原厂 |
| patch_check | `python tools/patch_check.py --reach 0x6056A0E8 0x6056A10B` | `[PASS]`（线性路径无跳过分支） |
| check_stub_region code1 | `python tools/check_stub_region.py --target 0x605F2470 --caller 0x6056A10B --need 377` | `STUB_OK`，seg3，余量 457,616 B |
| check_stub_region code2 | `python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F24B4 --need 897` | `STUB_OK`，余量 457,100 B |
| second_verify | `python tools/second_verify.py build/T0bA2-P0b.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b.allow.json` | `PASS block=0 warn=0`（102 runs / 1,304 B） |
| verify_caps | `python tools/verify_caps.py --pkg p4t0b --bin build/T0bA2-P0b.BIN` | `CAPS_OK 5/5`（stub_integrity、stub_region_legal、sd_api_intact 6/6、no_out_of_scope、t0b_layout） |
| libsim | `python .tmp/t78/sim_p0b.py` | 8 例 / 40 检查全过，`closed=true`，sha 一致 |

`verify_caps` 的 no_out_of_scope 明细：block0 1,304 B / 102 runs，5 个 whitelist 范围，block1 0，block2 identical，headers identical；t0b_layout 确认两钩 + 96 B 记录 `D=P4R T=0 M=0 Q=0` + 3 条路径 + P40b 未动 + tone/matrix/chroma 无 imm32 + 原 call 重发 + loader skip -0x60。

## 6. 字节 diff（独立复核）

对比 stock 与 P0b block0（base `0x60021020`）：

```text
runs = 102, bytes = 1,304
outside allow = []
P40b   0x605F2600..0x605F2674  diff 0
tone   0x605DAF44..0x605DB744  diff 0
matrix 0x605DEEE0..0x605DEF28  diff 0
chroma 0x605DEB44..0x605DEC98  diff 0
code imm32 refs: tone [] / matrix [] / chroma []
```

allow 5 段（十进制，来自 `build/T0bA2-P0b.allow.json`）：

```text
[1616290059,1616290064]  hook_mount  0x6056A10B..0x6056A110
[1615826766,1615826774]  hook_app1   0x604F8F4E..0x604F8F56
[1616847984,1616848361]  code1       0x605F2470..0x605F25E9（377 B）
[1616848500,1616849397]  code2       0x605F2674..0x605F29F5（897 B）
[1616849408,1616849680]  data        0x605F2A00..0x605F2B10（272 B）
```

结论：没有 block 外写入；P40b 未改；tone/matrix/chroma 未改；只读边界成立。

## 7. libsim 复核

独立把 `.tmp/t79/sim_p0b.py` 复制到 `.tmp/t78/`，输出改到 `.tmp/t78/sim_p0b.json`（不改 `build/`）：

```text
cases 8  checks 40/40  rc=0  closed=true  bin_sha256=50e71348…
```

两条链：mount 段（PC `0x6056A10B` → break `0x6056A110`）再 APP1 段（PC `0x604F8F4E` → break `0x604F8F56`）。`mount_ok`：

```text
mount: T0bA2 F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=0 E=00 U=D481 R=000 A=0 N=0 T=0 M=0 Q=0 D=P4R
app1 : T0bA2 F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=1 E=00 U=D481 R=000 A=0 N=0 T=0 M=0 Q=0 D=P4R
tone window unchanged (changed_bytes 0)
```

其余：`no_card/no_looks E=02`、`short_header E=09`、`p4_missing E=03`、`sentinel E=EE`、`mount_fail` 记录模板不变；失败用例 tone 均 0 改动。

### 7.1 bad_crc 的 C=1 复核（captain 指出的点）

- 本用例的 `bad_crc` 改的是 **slot payload_crc32**（`build_img` 对 `looks[0x40 + dslot*32 + 0x18] ^= 0xFF`），不是 64 B 头，也不是头 CRC 字段。
- 代码 `0x605F27D2..0x605F27E6`：先算头 CRC（0..0x23），与 `header+0x24` 比较，相等才把 `C` 置 1；随后 `0x605F27EA` 检查 `C/H`，不通过走 `E=0D`；payload CRC 失败在 `0x605F2918` 走 `E=0C`。
- 所以 `bad_crc` 记录 `H=1 C=1 X=7B606F69 E=0C` 是**正确的**：头结构/头 CRC 通过，payload CRC 失败由 `E=0C` 区分；`C=1` 不是“payload CRC 通过”。
- **但测试命名有歧义、覆盖有缺口**：没有“头 CRC 坏”的用例来证明 `C=0/E=0D`。建议把现用例改名 `bad_payload_crc`，新增 `bad_header_crc`（改头 CRC 字段或头字节，重算/不重算均可），预期 `C=0 E=0D X=00000000`。这是测试覆盖问题，不是本包的 C 记录错误（F4）。

## 8. Findings

| id | severity | 问题 | requiredFix |
|---|---|---|---|
| F1 | **high** | latch 分支 `movbu (57,a2),d0; bne Lmret` 把 latch 字节当返回值；`Lmret` 不恢复 d0。实测第二次进入 `0x6056A10B` 时 `D0=0x0A`，stock 收到非 0 挂载结果。latch 还与 `D_SEL+1` 重叠（SELECT 的 `1\n` 把 latch 覆盖成 0x0A）。 | 用专用 latch 字节；latch 分支显式 `clr d0` 后返回；新增 second-mount libsim 用例断言 d0=0、不重复读、latch 不变；重建后重审。 |
| F2 | medium | 正常开机是否执行 `0x6056A10B` 未证。P0 只证明 firmup 钩不走；P0b 尚无真机 `G=1/F=1`。 | 上卡后按计划拍 5 张，读第 2–5 张 `UserComment`；若 `G=0/F=.` 则转 P0b2，不再往 P4A1。 |
| F3 | medium | 钩点在共享 `0x6056A0E8` 内，24 个直接调用者，每次调用都触发；无法证明只在“正常挂载路径”执行，format/test/重复挂载都可能触发。 | 枚举 24 个调用者的上下文并证明只有挂载路径；或在桩内加“每次开机只读一次”的专用 latch（F1 修复时一起做）；真机 5 张验证不重复读。 |
| F4 | medium | `bad_crc` 用例名有歧义，实际坏的是 payload CRC；缺少头 CRC 坏用例，无法机检 `C=0/E=0D`。 | 改名 `bad_payload_crc`；新增 `bad_header_crc`，断言 `C=0 E=0D X=00000000`。 |
| F5 | low | `T0bA2-P0b-BUILD.md` 多处与包不符：§1 原 5 B 写成 P0 的 `cd e6 01 80 68`（实际 `cd 3b b2 e0 10`）；§2 code1 写 `0x605F2470..0x605F25F1`、code2 写 `0x605F25F1..0x605F2A00`（实际 code1 到 `0x605F25E9`，code2 `0x605F2674..0x605F29F5`）；§5 说“不再把任何东西写回 (0,sp)”，实际仍有 `mov d0,(0,SP)`。 | 修正报告地址/字节/描述；不要用 P0 的字段复制到 P0b。 |
| F6 | low | `mov d0,(0,SP)` 保存的 d0 在 `call 0x605F2674,[],0x4` 时被 loader 的 RA 覆盖，之后从未读回；当前无害但脆弱，且与报告描述矛盾。 | 删除该死保存，或改成专用槽并在所有出口显式使用；与 F1 一起改。 |
| F7 | info | libsim 的 file_mount/fopen/fread/fclose 全是 mock；8 例每个只做一次 mount；不能替代真机 fileif/锁/卡状态。 | 保留为模拟证据；真机 5 张作为 F2/F3 的判据。 |

## 9. 结论

**不可上卡。**

理由：F1 是确定性的代码缺陷，不是“未证”问题。只要第二次调用 `0x6056A0E8`，P0b 就把 latch 字节（0x0A 或 0x31）交给 stock，破坏 `file_mount` 的 d0 语义；24 个调用者使“每开机只调用一次”无法作为默认假设。修复 F1、补 second-mount 用例、修正 F5 文档后，可重建并重新走本审核。

F2/F3 是上卡后要回答的问题，不是离线可判死的项；但在 F1 修复前，不应写第 7 张卡。

## 10. 复现

```bash
# 门禁
python tools/model_gate.py --pkg build/T0bA2-P0b.BIN
python tools/model_gate.py --model build/T0bA2-P0b.model.json
python tools/audit_beta_pack.py build/T0bA2-P0b.BIN
python tools/patch_check.py --reach 0x6056A0E8 0x6056A10B
python tools/check_stub_region.py --target 0x605F2470 --caller 0x6056A10B --need 377
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F24B4 --need 897
python tools/second_verify.py build/T0bA2-P0b.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b.allow.json
python tools/verify_caps.py --pkg p4t0b --bin build/T0bA2-P0b.BIN

# 独立 libsim（不写 build/）
python .tmp/t78/sim_p0b.py

# 调用者
python tools/callers.py 0x6056A0E8

# 第二次挂载（latch）复现：在 mount_ok 的内存镜像上再从 0x6056A10B 跑，断点 0x6056A110，读 D0
# 见 .tmp/t78/remount.json：status=breakpoint, PC=0x6056A110, D0=0x0A
```

关键证据文件：

- `.tmp/t79/dec/p0b.decoded.bin`（P0b payload，反汇编用）
- `.tmp/t78/sim_p0b.json`（独立 libsim 8/40，closed=true，sha 50e71348…）
- `.tmp/t78/remount.json`（第二次进入挂载桩的 D0=0x0A）
- `analysis/callers.txt`（`0x6056A0E8` 的 24 个调用者；`tools/callers.py` 覆盖写入）
- `docs/map/T0bA2-P0b-BUILD.md`（构建报告；F5 记录其地址/字节偏差）

## 11. t80 追加审核：t79 重建包 `6080eae4…`

> 本节为 t80 追加。§0–§10 是旧包 `50e7134813297c3953fe02dbf4ff6f7b0f357f403c616aafc21298f66e7aff17` 的 FAIL 记录，原样保留；当前包是 `6080eae49ed6f13ba063b76387ef9f186b9b39b6140a09045828db5b02c3bc84`，结论见本节。

### 11.0 结论

**PASS_WITH_FINDINGS（离线）；可申请第 7 张卡，不等于已上卡/已验收。**

- 包：`build/T0bA2-P0b.BIN`，69,599,232 B，sha256 `6080eae49ed6f13ba063b76387ef9f186b9b39b6140a09045828db5b02c3bc84`，mtime 2026-11-23 23:03。
- F1 high 已修：latch 移到专用字节 `0x605F2A3A`；第二次进入 `0x6056A10B` 实测 `D0=0`，不重复读；mount 失败 d0 保留；成功/latch 出口 `clr d0`。
- F4 已修：`bad_payload_crc`（C=1/E=0C）与新增 `bad_header_crc`（C=0/E=0D/X=00000000）均在独立 libsim 中通过；C 是头 CRC 比对位，不是 payload CRC 位。
- F5/F6 已修：构建报告字节/边界与实测一致；死保存 `mov d0,(0,SP)` 已删除，两个 `nop` 放在尾 `jmp` 前。
- F2/F3 仍是**不可静态证**：正常开机是否执行 `0x6056A10B` 没有真机证据；`0x6056A0E8` 有 24 个直接调用者，latch 只保证每 boot 一次，不保证只在正常挂载路径执行。
- 只读边界：diff 101 段 / 1,305 B 全部落在 allow 的 5 个范围；P40b `0x605F2600..0x605F2674`、tone、matrix、chroma 均 0 改动；包内无 tone/matrix/chroma imm32。
- 未写卡、未刷机、未构建、未推送。

### 11.1 独立复核方法

1. 用 `tools/oly_container.py` 独立解析 `build/T0bA2-P0b.BIN` 的 payload 到 `.tmp/t80/p0b.decoded.bin`，再用 `tools/mn10300_dis.py`（base `0x60021020`）反汇编 mount 桩、header CRC 路径和记录格式化代码；不依赖 t79 的反汇编结论。
2. 用 `stock/OLY_E_120_1400_0000_0000.BIN` 的 payload 做逐字节 diff，并用 `build/T0bA2-P0b.allow.json` 判断是否越界。
3. 重跑六项离线门：`model_gate`（pkg 与 model 两种入口）、`audit_beta_pack`、`patch_check --reach`、`patch_check --run`、`check_stub_region`（code1/code2）、`second_verify`、`verify_caps --pkg p4t0b`。
4. 独立跑 libsim：把 t79 的 `sim_p0b.py` 复制到 `.tmp/t80/sim_p0b.py`，只改 `DEC/OUTDIR/输出 JSON` 路径，输出 `.tmp/t80/new.sim.json`，不覆盖 `build/T0bA2-P0b.BIN.sim.json`；结果 10 例 / 59 检查全过，`closed=true`，`bin_sha256=6080eae4…`。
5. 独立重跑第二次 mount：用 t79 已生成的后挂载镜像 `.tmp/t79/sim/second_mount.bin`（读回计数器基线 `open=3/read=31/close=3/fm=1`），从 `0x6056A10B` 跑到 `0x6056A110`，直接读寄存器与内存，不依赖 t79 的 second_mount 检查。
6. 独立枚举 `0x6056A0E8` 的直接调用者（`tools/callers.py 0x6056A0E8`），并把 24 个返回地址映射到 functions-index 的所属函数。

### 11.2 F1 closure：latch 与 d0 语义

本包 mount 桩实测（`0x605F24B4..0x605F24F6`，66 B）：

```text
605F24B4  F8 FE EC          add 0xec,SP
605F24B7  4A 04             mov d2,(4,SP)          ; 不再保存 d0
605F24B9  4E 08             mov d3,(8,SP)
605F24BB  4B 0C             mov a2,(12,SP)
605F24BD  4F 10             mov a3,(16,SP)
605F24BF  DD 87 2E F7 FF E0 10  call 0x60565346,[d2,d3,a2],0x10
605F24C6  A0 00             cmp 0x0,d0
605F24C8  C9 1C             bne 0x605F24E4      ; ① mount 失败：d0 原值放行
605F24CA  FC DE 00 2A 5F 60  mov 0x605f2a00,a2
605F24D0  F8 42 3A          movbu (58,a2),d0    ; latch 0x605F2A3A
605F24D3  A0 00             cmp 0x0,d0
605F24D5  C9 0E             bne 0x605F24E3      ; ② 已 latch：到 clr d0
605F24D7  80 31             mov 0x31,d0
605F24D9  F8 52 3A          movbu d0,(58,a2)    ; latch='1'
605F24DC  DD 98 01 00 00 00 04  call 0x605F2674,[],0x4
605F24E3  00                clr d0              ; ③ 首次成功 / ② 已 latch
605F24E4  5A 04             mov (4,SP),d2
605F24E6  5B 08             mov (8,SP),d3
605F24E8  5E 0C             mov (12,SP),a2
605F24EA  5F 10             mov (16,SP),a3
605F24EC  F8 FE 14          add 0x14,SP
605F24EF  CB                nop
605F24F0  CB                nop
605F24F1  DC 1F 7C F7 FF    jmp 0x6056A110
```

- **三条出口**：mount 失败 `bne 0x24E4`，跳过 latch/loader 与 `clr d0`，d0 保留；已 latch `bne 0x24E3`，执行 `clr d0`；首次成功顺序执行 `call loader` 后落到同一 `clr d0`。Lmret 只恢复 d2/d3/a2/a3，不回写 d0。
- **Latch 位置**：`0x605F2A3A`（`DATA+0x3A`），与 `D_SEL 0x605F2A38..0x605F2A39` 不重叠。独立重跑后读回 `0x2A3A=31`，`0x2A38..0x2A39=31 0A`。
- **第二次 mount（独立重跑）**：`status=breakpoint`，`PC=0x6056A110`，`D0=0x0`；运行前后计数器 `open 3→3`、`read 31→31`、`close 3→3`、`fm 1→2`，即增量 `0/0/0/1`；96 B 记录与第一次完全相同；latch=`31`。t78 复现的旧值 `D0=0x0A` 不再出现。
- **mount 失败 d0**：用 `.tmp/t79/sim/mount_fail.bin` 独立跑，`D0=1`（file_mount 的失败码原样返回），记录保持模板，不读 LOOKS。
- **帧/栈**：桩仅 `add -0x14,SP` 并保存 d2/d3/a2/a3；`call fileif_mount,[d2,d3,a2],0x10` 与 stock 同帧；loader `call ...,[],0x04` 与 `ret [],0x04` 对称；尾 `add 0x14,SP` 后 `jmp 0x6056A110`。

结论：F1 的 high 缺陷已从代码与运行两层关闭。

### 11.3 F2/F3：正常开机执行与 24 调用者

- `0x6056A10B` 是 `0x6056A0E8` 内的调用点，不是函数；直接到达它的只有 `0x6056A0E8`。`0x6056A10B` 的 stock 5 B `cd 3b b2 e0 10` 已核；本包 `dc a9 83 08 00` 跳到 `0x605F24B4`，`patch_check --reach 0x6056A0E8 0x6056A10B` 为 `[PASS]`。
- `0x6056A0E8` 自身：`mov d0,d3; exthu; call 0x6056556D; call 0x6054DBBC; call 0x60572A99; call 0x60565346;` 之后在 `0x6056A110` 继续 `get_media_status`、`0x60564240` 等。它是共享的 fileif 挂载/媒体包装，不是 firmup 的 `file_mount 0x60EB8778`；firmup 的正常开机结论不能外推到这里。
- `0x6056A0E8` 的直接调用者：**24 个**（`analysis/callers.txt`），返回地址 `0x6056A770..0x6056D4DD`，分属 8 个函数：
  - `0x6056A394`（1,661 B）1 个；`0x6056AA11`（1,637 B）1 个；
  - `0x6056BD34`（909 B）10 个；`0x6056C1F5`（1,910 B）7 个；
  - `0x6056C96B`（737 B）1 个；`0x6056CC4C`（267 B）1 个；
  - `0x6056CD57`（462 B）2 个；`0x6056D4BF`（1,814 B）1 个。
- `0x6056BD34` 在 `docs/analysis/sd-file-api.md:90-94` 被标注为 DCF 路径/目录名处理；因此 24 个调用者不可能只用“正常开机挂载”一条路径解释。latch 只保证**每 boot 第一次命中**时读一次，不保证第一次命中就是正常挂载路径，也不保证正常开机一定命中。
- P0 真机的既有事实是：`[firmup]` 的 `0x60EB8592` 没有执行，5 张只有 APP1 记录。P0b 换到 `0x6056A10B` 后没有新的真机记录。
- **判定：F2/F3 不可静态证。** 离线只能证明“如果 `0x6056A10B` 被执行，它不会破坏 `file_mount` 返回值、不会重复读卡、不会写表”；“正常开机是否执行、是否只在正常挂载路径执行”必须由真机回答。上卡判据：拍 5 张后第 2–5 张 `F=1/G=1/S=1` 且不重启；若 `F=.`/`G=0` 或 `S≥2`，P0b 不成立，转 P0b2/trace。

### 11.4 F4 closure：C 的语义与两个 CRC 用例

- 包内 header 解析：`0x605F27B4 movbu d0,(163,a2)` 写 **H**（头结构位）；`0x605F27D2..E6` 计算 0..0x23 的头 CRC，与 `header+0x24` 比较，把比较结果写入 **`(164,a2)` = C**；`0x605F27EA..F8` 若 `C=0` 或 `H=0` 走 `E=0D`。
- 记录格式化在 `0x605F2931..2957`：读 `162/163/164` 分别写记录偏移 `0x08/0x0C/0x10`，对应 `F/H/C` 的数字位。因此 **C = 头 CRC 比对位**，不是 payload CRC 位；H = 头结构位。
- 独立 libsim 结果：
  - `bad_header_crc`：`H=1 C=0 X=00000000 E=0D`，tone 0 改动；
  - `bad_payload_crc`：`H=1 C=1 X=7B606F69 E=0C U=0000`，tone 0 改动。
- 用例实现（`.tmp/t79/sim_p0b.py`）：`bad_payload_crc` 改 `looks[0x40 + dslot*32 + 0x18]`（槽表 `payload_crc32`）；`bad_header_crc` 改 `looks[0x24]`（头 CRC 字段）。两个用例名与坏点一致，F4 的命名/覆盖缺口已关闭。
- 保留一句边界：`C=1` 只表示头 CRC 通过，不表示 payload 数据正确；payload 正确性要看 `E=0C` 与 `U`/`X`。

### 11.5 F5/F6 closure：报告与实际字节

`docs/map/T0bA2-P0b-BUILD.md` 的关键描述已与实测一致：

| 项 | 报告 | 实测 |
|---|---|---|
| stock mount 5 B | `cd 3b b2 e0 10` | `cd 3b b2 e0 10` |
| 新 mount 5 B | `dc a9 83 08 00` | `dc a9 83 08 00` |
| code1 | `0x605F2470..0x605F25E9`，377 B | 377 B，尾 `jmp 0x6056A110` 在 `0x24F1` |
| code2 | `0x605F2674..0x605F29F5`，897 B | 897 B |
| data | `0x605F2A00..0x605F2B10`，272 B | 272 B |
| P40b | `0x605F2600..0x605F2674` 不写 | 与 stock 完全一致 |
| 死保存 | 已删除，两个 `nop` 放在尾 jmp 前 | `0x24EF/0x24F0 = CB CB`，`0x24F1` 才是 jmp |

F6 的“`(0,SP)` 保存”确实已删除；mount 桩第一条保存是 `mov d2,(4,SP)`，之后没有任何 `mov d0,(0,SP)`。`code1` 仍 377 B，`verify_caps p4t0b` 的常量未变。

### 11.6 只读边界与 diff

- stock vs 本包：**101 段 / 1,305 B**，全部落在 `build/T0bA2-P0b.allow.json` 的 5 个范围；越界段为 **0**。
- 区间分布：hook_mount 1 段/7 B、hook_app1 1 段/8 B、code1 25 段/318 B、code2 74 段/879 B、data 3 段/122 B。
- `0x605F2600..0x605F2674`（P40b）逐字节相同；tone `0x605DAF44..0x605DB744`、matrix `0x605DEEE0..0x605DEF28`、chroma `0x605DEB44..0x605DEC98` 逐字节相同。
- 在 code1+code2 中搜索 `0x605DAF44`、`0x605DEEE0`、`0x605DEB44` 的 little-endian imm32：**0 次**；本包不写 tone/matrix/chroma。
- 代码只写 `DATA 0x605F2A00..0x605F2B10` 与 EXIF `0x61894CA4` 的 96 B 记录；没有 code/stub/live-table/EXIF 之外的写目标。
- 边界：`0x605F2A3A` latch 在 data 内，与 `D_SEL 0x2A38..0x2A39` 不重叠；data 严格止于 `0x605F2B10`（live u16 表起点）。

### 11.7 门与 libsim（本 t80 重跑）

| 检查 | 命令 | 结果 |
|---|---|---|
| model gate（pkg） | `python tools/model_gate.py --pkg build/T0bA2-P0b.BIN` | `MODEL_OK`，7 predictions / 7 readable，rc=0 |
| model gate（model） | `python tools/model_gate.py --model build/T0bA2-P0b.model.json` | `MODEL_OK`，7/7，rc=0 |
| beta 包审计 | `python tools/audit_beta_pack.py build/T0bA2-P0b.BIN` | `[OK]`，len 69,599,232，hook=8414，matrix 未改动 |
| 可达性 | `python tools/patch_check.py --reach 0x6056A0E8 0x6056A10B` | `[PASS]`，线性路径无跳过分支 |
| 双钩补丁 | `python tools/patch_check.py --run build/T0bA2-P0b.BIN .tmp/t79/t0ba2p0b_check.json` | `[ALL PASS]` |
| code1 段 | `python tools/check_stub_region.py --target 0x605F2470 --caller 0x6056A10B --need 377` | `STUB_OK`，段3，余量 457,616 B |
| code2 段 | `python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F24B4 --need 897` | `STUB_OK`，段3，余量 457,100 B |
| 独立复核 | `python tools/second_verify.py build/T0bA2-P0b.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b.allow.json` | `PASS`，block=0 warn=0，101 段/1,305 B |
| 能力回归 | `python tools/verify_caps.py --pkg p4t0b --bin build/T0bA2-P0b.BIN` | `CAPS_OK 5/5`（stub_integrity / region / sd_api 6/6 / out_of_scope / t0b_layout） |
| libsim（独立） | `python .tmp/t80/sim_p0b.py` | 10 例 / 59 检查全过，rc=0，`closed=true`，sha 一致 |

libsim 的 10 个用例：`mount_ok`、`second_mount`、`no_card`、`no_looks`、`short_header`、`bad_header_crc`、`bad_payload_crc`、`p4_missing`、`sentinel_cleared`、`mount_fail`。每个用例都做“mount 段 → 回写内存 → APP1 段”两段链；`second_mount` 额外做第二次 mount（14 项检查）。失败用例 tone 全部 0 改动。

### 11.8 Findings（t80，按严重度）

| id | severity | 问题 | requiredFix |
|---|---|---|---|
| U1 | medium | **F2 未证**：正常开机是否执行 `0x6056A10B` 没有真机证据。P0 只否定 firmup `0x60EB8592`；P0b 无真机。 | 上卡后拍 5 张，读第 2–5 张 `UserComment`：`F=1/G=1/S=1` 且不重启才算成立；`F=.`/`G=0` 转 P0b2/trace。 |
| U2 | medium | **F3 未证**：`0x6056A0E8` 有 24 个直接调用者（8 个函数，含 DCF 路径 `0x6056BD34`）；latch 只保证每 boot 一次，不保证第一次命中就是正常挂载路径，也不保证正常开机一定命中。 | 真机 5 张验证 `S=1` 与不重启；若要静态收敛，需枚举 24 个调用者上下文并证明只有挂载路径（当前不能）。 |
| U3 | low | 挂载桩的 loader 在 `0x6056A0E8` **内部**运行：`fileif_mount` 返回后、wrapper 的 `get_media_status`/`0x60564240` 之前。若 `0x6054DBBC`/`0x60572A99` 持有 fileif 锁，loader 的 `fopen/fread` 可能重入/挂起；静态不能判定。 | 真机 5 张必须观察不挂起、不重启；若挂起，记录 PC/任务并停止 P0b，改钩点或改到 wrapper 返回后。 |
| U4 | low | latch 在 loader 之前置位；第一次 loader 失败（E=02/03/09/0C/0D）后，同一 boot 内不会重试，卡修正后也要重启。 | 接受则写入使用说明；若要同 boot 重试，需在失败出口清 latch 并限制重试次数（会引入重复读风险）。本包保持 once/boot。 |
| U5 | info | libsim 的 fileif 全是 mock；10 例只覆盖单次 mount（除 second_mount），没有真机卡状态/锁/中断。 | 保留为模拟证据；真机 5 张是 F2/F3 的判据。 |

**没有新的 high/blocker。** F1 已关闭；U1/U2 是必须由真机回答的“未证”，不是代码缺陷；U3/U4 是低风险边界，已写入上卡条件。

### 11.9 上卡裁决

**可申请第 7 张卡。**

条件（缺一不可）：
1. 用户明确授权写第 7 张卡；本审核不写卡。
2. 使用本包 sha `6080eae4…`，不得用旧包 `50e71348…`。
3. 真机 5 张：第 2–5 张 `F=1/G=1/S=1`，相机不重启，JPEG 可解码，EXIF 可解析；若 `F=.`/`G=0`/`S≥2`，P0b 判不成立，按 U1/U2 转 P0b2/trace。
4. 观察 U3：若挂载后第一次读卡导致挂起/重启，停止后续拍摄，保留记录并回到离线分析。
5. 记录 U4：首次 `E≠00` 后不重试，需重启再试。

**未上卡、未刷机、未构建、未推送。**

### 11.10 t80 复现

```bash
# 1) 包与布局
sha256sum build/T0bA2-P0b.BIN
# 6080eae49ed6f13ba063b76387ef9f186b9b39b6140a09045828db5b02c3bc84

# 2) 独立反汇编（解码到 .tmp，不写 build）
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import oly_container as oc
p=oc.parse(open('build/T0bA2-P0b.BIN','rb').read())[0].payload
open('.tmp/t80/p0b.decoded.bin','wb').write(p)
PY
python tools/mn10300_dis.py .tmp/t80/p0b.decoded.bin --base 0x60021020 \
  --off $((0x605F24B4-0x60021020)) --len 0x50

# 3) 门与能力回归
python tools/model_gate.py --pkg build/T0bA2-P0b.BIN
python tools/model_gate.py --model build/T0bA2-P0b.model.json
python tools/audit_beta_pack.py build/T0bA2-P0b.BIN
python tools/patch_check.py --reach 0x6056A0E8 0x6056A10B
python tools/patch_check.py --run build/T0bA2-P0b.BIN .tmp/t79/t0ba2p0b_check.json
python tools/check_stub_region.py --target 0x605F2470 --caller 0x6056A10B --need 377
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F24B4 --need 897
python tools/second_verify.py build/T0bA2-P0b.BIN \
  --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b.allow.json
python tools/verify_caps.py --pkg p4t0b --bin build/T0bA2-P0b.BIN

# 4) 独立 libsim（复制脚本、改输出路径，勿覆盖 build/*.sim.json）
python .tmp/t80/sim_p0b.py

# 5) 第二次 mount（后挂载镜像；读回 D0/计数器/latch）
#    见 .tmp/t80/second_mount.json：D0=0, open/read/close 增量 0/0/0, fm 增量 1,
#    latch=0x31, D_SEL=310a

# 6) 24 个调用者
python tools/callers.py 0x6056A0E8
```

### 11.11 t80 证据文件

- `.tmp/t80/p0b.decoded.bin` — 本包 payload（独立解码）。
- `.tmp/t80/new.sim.json` — 独立 libsim 10 例/59 检查，`closed=true`，sha `6080eae4…`。
- `.tmp/t80/second_mount.json` — 第二次 mount 独立运行：`D0=0`、PC `0x6056A110`；内存读回 latch `31`、D_SEL `31 0a`、计数器 `3/31/3/2`（基线 `3/31/3/1`）。
- `.tmp/t80/mount_fail.json` — mount 失败独立运行：`D0=1`。
- `analysis/callers.txt` — `0x6056A0E8` 的 24 个调用者（`tools/callers.py` 覆盖写入；本任务只读分析工具，未改包）。
- `docs/map/T0bA2-P0b-BUILD.md` — t79 构建报告；F5 已按实测重写。
- `build/T0bA2-P0b.allow.json` / `build/T0bA2-P0b.model.json` / `build/T0bA2-P0b.BIN.sim.json` — 本包门禁输入。

### 11.12 与旧 §9 的关系

旧 §9 的“不可上卡”只适用于旧包 `50e71348…`（F1 latch 返回 0x0A）。本包 `6080eae4…` 已用专用 latch、三条出口和 second_mount 用例关闭 F1；因此**当前裁决以 §11.0/§11.9 为准**，旧 §9 保留为历史记录。
