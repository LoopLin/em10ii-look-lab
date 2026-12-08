# T0bA 独立复核与上卡裁决

> 复核对象：`build/T0bA.BIN`
> sha256：`61cb6bf047c587423f46193ee7dabb897be7c8ba2e9217ab614e7eef6448f820`
> 大小：69,599,232 B（stock 同一容器，base 0x60021020）
> stock 基线：`stock/OLY_E_120_1400_0000_0000.BIN` sha256 `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`
> 复核日期：2026-11-23
> 方式：只读静态 + libsim 复跑；未刷机、未写卡、未构建、未改 t60 产物。

## 0. 结论

**PASS_WITH_FINDINGS（可申请第 5 张卡，但 F1 的 E=0E 部分写窗口必须写进授权说明）。**

- 五门与能力回归全部通过；104 处 diff / 1,330 B 全在 allow 内，矩阵、色度、四张 tone 表在包里未被改动。
- 运行时写入目标只有 tone 表 `0x605DAF44 + (L-1)*0x200`，L 由 `default_slot+1` 且 `default_slot<4` 门控；apply 段唯一表地址常量就是 `0x605DAF44`，没有矩阵/色度/代码/桩/EXIF 以外的写入。
- 640 B 预检先于 512 B 提交：CRC 不符或预检短读走 E=0C，提交前不会写表；libsim 五个失败用例 tone 变化均为 0。
- 三次连续触发后 S=0003、tone 仍是新表；但三次都是“每次进钩子重新 apply”，不能等同于“两次拍照之间表保持新值”，后者仍是静态/真机待证。
- **F1（medium）**：提交阶段短读会在已复制 k 块后返回 E=0E，留下部分更新的 tone 表，没有回滚；构建报告 §1“任何失败都不写表”与 §3/E=0E 自相矛盾，且 libsim 没有提交阶段短读用例。这是已知窗口，不是新增缺陷，但必须如实记录。

**上卡裁决：可申请第 5 张卡（tone-only 单次验证），不建议把它当作“失败绝对不写表”的包来宣传；若要求严格 fail-closed，应先修 F1 再上卡。** 当前卡账 4/12（RELEASE_v1、P40b_kfix、P4T0、T0bL），T0bA 将是第 5 张；写卡仍需用户明确同意。

## 1. 复核对象

| 项 | 值 |
|---|---|
| 包 | build/T0bA.BIN |
| sha256 | 61cb6bf047c587423f46193ee7dabb897be7c8ba2e9217ab614e7eef6448f820 |
| 大小 | 69,599,232 B |
| model | build/T0bA.model.json（7,288 B） |
| sim | build/T0bA.BIN.sim.json（11,342 B，closed=true，bin_sha256=61cb6bf0…，6 用例） |
| allow | build/T0bA.allow.json（5 段，295 B） |
| 构建报告 | docs/map/T0bA-BUILD-REPORT.md（149 行） |
| 变体 | tone-only（v1）：只写 512 B tone，矩阵/色度不写（T=1 M=0 Q=0） |

段位：hook `0x604F8F4E` 8 B；apply `0x605F2470..0x605F25D4` 356 B（CRC 47 B + 主流程 309 B）；sentinel `0x605F2600` 4 B；stub `0x605F2610..0x605F29F4` 996 B；data `0x605F2A00..0x605F2B10` 272 B。零区占用 1,628/1,684 B，余 56 B。

## 2. 字节级 diff

`python tools/second_verify.py build/T0bA.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA.allow.json` → `PASS block=0 warn=0`。

allow 五段（十进制）：

| 段 | 范围 | 字节 |
|---|---|---|
| hook | 1,615,826,766..1,615,826,774 | 8 |
| apply | 1,616,847,984..1,616,848,340 | 356 |
| sentinel | 1,616,848,384..1,616,848,388 | 4 |
| stub | 1,616,848,400..1,616,849,396 | 996 |
| data | 1,616,849,408..1,616,849,680 | 272 |

实际 diff：**104 段 / 1,330 B，0 段在 allow 之外**。按段统计（段数/字节）：

- hook 1/7（`dc c2 96 0f 00` + 3 B 0 填充）
- apply 25/318
- sentinel 1/4（EF BE AD DE）
- stub 74/879
- data 3/122

关键“未动”核对（payload 偏移逐字节比较，diff=0）：

- 矩阵四块 `0x605DEEE0..0x605DEF28`：0 处差异。
- 色度四块 `0x605DEB44..0x605DEC98`：0 处差异。
- tone 四张表 `0x605DAF44..0x605DB744`（V/N/M/P 各 512 B）：0 处差异；包内不预置 tone。
- 容器头/尾：second_verify 未报任何 header/trailer 差异。

## 3. 目标表写入范围

静态反汇编（包内 payload，base 0x60021020；工具 `tools/mn10300_dis.py`）：

- hook：`0x604F8F4E: dc c2 96 0f 00 00 00 00` → `jmp 0x605F2610`，不压栈，桩入口 SP/a0 即钩点现场。
- stub 默认槽：`0x605F27F2 movbu (73,a2),d0`（header+0x0D=default_slot），`0x605F27F6 cmp 0x4,d0`，`0x605F27F8 blt`；否则 `0x605F2802` 写 E=0B。L=`default_slot+1` 在 `0x605F284F..0x605F2854` 写入 `DATA+0xAC`。
- apply 目标计算（`0x605F255E..0x605F2570`）：

```
mov (112,a2),d0    ; DATA+0xAC = L
sub 0x1,d0
asl 0x9,d0         ; (L-1)*512
mov 0x605daf44,a1
add d0,a1          ; a1 = 0x605DAF44 + (L-1)*512
```

- 提交循环 `0x605F2574..0x605F25AD`：16 次 fread 32 B → 复制 32 B 到 (a1)，共 512 B。
- apply 段内唯一表地址字面量是 `0x605DAF44`（0x256A 处 `mov 0x605daf44,a1`）；没有 `0x605DB144/0x605DB344/0x605DB544`、没有矩阵/色度地址、没有 `0x605F2B10` 活表写入。
- L 范围 1..4（default_slot 0..3 门控），目标范围 `0x605DAF44..0x605DB744`，正好覆盖四张 tone 表，不越过 `0x605F2B10`（tone 表在 0x605D 段，与 stub 的 0x605F 段无关）。
- stub 的运行时写：`DATA+0x00..0x2B0`（路径/头/槽表/U/L/模板），以及 EXIF `0x61894CA4` 起 96 B（模板复制 `0x605F2644..0x605F265F` 的 0x18 个 dword；字段写入最大到记录 +0x4C）。不写代码段、不写桩自身、不写 0x605F2B10 活表。

结论：**目标表写入范围正确，未碰代码/桩/EXIF 之外/其他活表**。apply 段代码本身只读 `0x605F2A00` 数据区，写 tone 表与 EXIF。

## 4. 640 B 读与 512 B 写顺序

apply 主流程（0x605F249F 起）：

1. `add 0x3c,a2` → B=DATA+0x3C（IOBUF/头/槽表区）。
2. 打开 `A:\LOOKS<F>.BIN`（路径在 `DATA+0x2A18`；F 来自 `DATA+0xA8`，失败 E=03）。
3. 跳过 `payload_off>>5` 块（payload_off=0x140 → 10 块 / 320 B，`0x605F24BE..0x605F24DB`）。
4. 预检：`d3=0xFFFFFFFF`，`d2=0x14`（20），循环读 32 B 并算 CRC-32（poly 0xEDB88320，例程 0x605F2470），共 640 B（`0x605F24DD..0x605F2509`）。
5. CRC 比较：`0x605F250D mov (88,a2),d0`（B+0x58=槽表项+0x18=payload_crc32），`0x605F2511 cmp d0,d3`；不等或预检短读 → 关闭、E=0C（`0x605F25BC`），**不写表**。
6. 提交：关闭 → 重开 → 再跳 10 块（`0x605F251F..0x605F255C`），16 次读 32 B 并复制到 tone 目标（`0x605F2574..0x605F25AD`）。
7. 成功 `d0=1`，`ret`（`0x605F25B7`）；提交短读 → E=0E（`0x605F25C0`）。

顺序正确：**先整段 640 B CRC 校验，后 512 B 提交**；校验失败不会进入提交。书签/槽表读取（stub 侧）在 apply 之前完成：header CRC 在 `0x605F27BC`（覆盖 0x00..0x23，存 0x24），槽表项在 `0x605F2837`，`payload_off+0x280<=0xB40` 在 `0x605F2860..0x605F2876`。

## 5. 失败回退

libsim 六用例（复跑 `.tmp/t61/sim_t0ba.py`，与 t60 golden 逐字符一致，6/6 PASS）：

| 用例 | 结果 | tone 变化 |
|---|---|---|
| apply_ok | S=0001 E=00 A=1 N=22 K=01 U=D481 R=512 | 500 B（全在槽内） |
| header_bad | H=0 C=0 X=00000000 E=0D | 0 |
| short_read（预检） | H=1 C=1 X=7B606F69 E=0C | 0 |
| missing_file | P=6 E=02 | 0 |
| slot_oob | E=0B | 0 |
| sentinel_cleared | E=EE，一次 fileif 都没有 | 0 |

预检失败、缺文件、槽越界、sentinel 失败均不写表；这与代码路径一致。

**F1（medium）**：提交阶段短读是唯一例外。提交循环每块先 fread 再 `cmp 0x20,d0`，短读跳 `0x605F25C0` 写 E=0E，但此前已复制的 k 块（k=0..15）**已经落在 tone 表里**，没有回滚、没有重试。构建报告 §1 写“任何失败都不写表”，§3/E 码表又写“E=0E 提交部分写、已知窗口”，两句矛盾；libsim 也没有提交阶段短读用例。实际风险是：卡在读 640 B 预检成功后、提交中途出错（坏块/拔卡/CRC 之外的 I/O 错误）时，下一张可能用“部分新”的 tone 表，直到下一次成功触发重写。要严格 fail-closed，需要在提交失败后重试整段或标记表失效；当前包做不到原子提交。

## 6. 第三张是否仍用新表

独立三次触发（`.tmp/t61/three_*.img`）：把 stub 尾部 `0x605F297E` 的 jmp 改成 `ret [d2,d3,a2,a3],0x84`（另测 0xc frame），trampoline 放 `0x605F2B50`，连续 `call 0x604F8F4E` 三次，frame 0x84：

- 三次后记录：`T0bA F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0003 G=1 E=00 U=D481 R=512 A=1 N=22 T=1 M=0 Q=0 D=P4A`。
- `CTRL` low16=3，`K=01`；tone 窗口 `0x605DAF44..0x605DB744` 与 LOOKS1 槽 1 的 payload（0x140..0x340）逐字节一致；变化 500 B 全在槽 0，槽外 0。
- 两次 frame（0x84/0xc）结果相同，说明桩尾部恢复与 frame 对称。

**边界（F2 low）**：三次都是“每次进钩子重新 apply”，不是“拍一张、钩子不执行、第二张仍读新表”。静态上除 apply 外没有 tone 表写者，但“两次拍照之间表保持新值、且下一张确实使用它”仍只能靠真机（或完整模拟一次拍照序列且钩子只执行一次）证明。当前证据等级：模拟 + 静态推断，不是真机。

## 7. 门禁与能力回归

全部 rc=0：

| 命令 | 结果 |
|---|---|
| `python tools/model_gate.py --pkg build/T0bA.BIN` | MODEL_OK（7 预测 / 7 可读出） |
| `python tools/model_gate.py --model build/T0bA.model.json` | MODEL_OK（同上） |
| `python tools/audit_beta_pack.py build/T0bA.BIN` | [OK] len=69,599,232 hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584 |
| `python tools/patch_check.py --run build/T0bA.BIN .tmp/t60/t0ba_check.json` | ALL PASS（插入 0x604F8F4E→0x605F2610、0x605F297E→0x604F8F56；可达钩点） |
| `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E` | STUB_OK，段 3 [0x603F0000,0x60662000)，余量 457,216 B |
| `python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E` | STUB_OK，余量 457,616 B |
| `python tools/second_verify.py build/T0bA.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA.allow.json` | PASS block=0 warn=0 |
| `python tools/verify_caps.py --pkg p4t0a --bin build/T0bA.BIN` | CAPS_OK 5/5（stub_integrity、stub_region_legal、sd_api_intact 6/6、no_out_of_scope 1,330 B/104 runs in 5 ranges、t0a_layout） |
| `python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN` | CAPS_OK 5/5（回归未破） |
| `python tools/verify_caps.py --pkg release --bin build/RELEASE_v1.BIN` | CAPS_OK 11/11（回归未破） |

## 8. libsim 复跑

- 脚本：`.tmp/t60/sim_t0ba.py`（404 行），本次复制为 `.tmp/t61/sim_t0ba.py` 只改输出路径；`build/T0bA.BIN.sim.json` 未被改写（mtime 18:07 与复核前一致，内容与复跑结果一致）。
- 6/6 PASS；`apply_ok` 记录 `T0bA F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=1 E=00 U=D481 R=512 A=1 N=22 T=1 M=0 Q=0 D=P4A`，tone 512 B 与 LOOKS1 槽 1 payload 逐字节一致；五个失败用例 tone 变化 0。
- **边界（F5 info）**：fileif 是 mock（fopen/fread/fclose 被重定向到 0x605F2400 段的替身），不是真机文件系统；6 个用例不覆盖提交阶段短读、掉电、卡拔插；mock 结果只能证明桩逻辑与记录格式，不能证明真机 fileif/时序。

## 9. Findings

| id | 严重度 | 问题 | 证据 | 要求 |
|---|---|---|---|---|
| F1 | medium | 提交阶段短读 E=0E 留下部分更新的 tone 表，无回滚；报告 §1 与 §3 矛盾 | apply `0x605F2574..0x605F25AD` 每块写完才检查下一块；`0x605F25C0` 直接 E=0E；无重试/恢复写 | 上卡授权里写明“单次部分写窗口”；或先修成提交失败重试/失效标记；libsim 增加 commit-short 用例 |
| F2 | low | 第三张仍用新表只在“每次触发都 re-apply”的模拟里成立 | 三次 call 均进钩子；静态无其他 tone 写者 | 真机拍两张（钩子只在第一张执行）或完整拍照序列模拟 |
| F3 | low | look_id/slot 语义未收敛（1..4 vs 0/1/3/4）；T0bA 写槽 1，记录 N=22 只是 L+21 | docs/map/T0bA-BUILD-REPORT.md；t62 §8；build/LOOKS1.BIN 槽序 | T0b-Apply 前二选一；不要用 N= 当档位证据 |
| F4 | low | 构建报告有不一致/过期行（“任何失败都不写表” vs E=0E；可能的旧 sha 行） | docs/map/T0bA-BUILD-REPORT.md §1/§3/§5 | 修文档；不阻塞本包 |
| F5 | info | libsim 是 mock，只有 6 用例，无提交短读/掉电/真机 fileif | `.tmp/t61/sim_t0ba.py` 的 mock 段 | 真机证据前不要把模拟当验收 |

## 10. 上卡裁决

**可申请第 5 张卡：是（有条件）。**

- 条件 1：授权说明写明 F1——提交阶段短读会留下部分 tone 表（E=0E），并非“任何失败都不写表”。
- 条件 2：本轮只验 tone-only（T=1 M=0 Q=0），不把矩阵/色度/LOOKS 应用算进本轮。
- 条件 3：验收按“第二张”判定（APP1 在曝光后），第一张仍是旧 look；单张 EXIF 只作触发/执行证据。
- 条件 4：卡账 4/12 → T0bA 为第 5 张；写卡需用户当场明确同意，本报告不授权写卡。
- 若要求严格 fail-closed（失败绝不留下部分表），则**先修 F1 再上卡**；本报告不把当前包称为 fail-closed。

## 11. 复现

```bash
cd /g/em10fw
python tools/model_gate.py --pkg build/T0bA.BIN
python tools/model_gate.py --model build/T0bA.model.json
python tools/audit_beta_pack.py build/T0bA.BIN
python tools/patch_check.py --run build/T0bA.BIN .tmp/t60/t0ba_check.json
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E
python tools/second_verify.py build/T0bA.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA.allow.json
python tools/verify_caps.py --pkg p4t0a --bin build/T0bA.BIN
python .tmp/t61/sim_t0ba.py
```

三触发实验脚本：`.tmp/t61/mk_three.py`（生成 `three_84.img`/`three_0c.img`），运行 `.tmp/t61/run_three.py`；产物在 `.tmp/t61/`，未写 `build/`。

## 12. 边界

- 本报告只审 `build/T0bA.BIN` 与 `build/T0bA.BIN.sim.json`（sha 61cb6bf0…）；不审 t60 的其他中间产物。
- 未刷机、未写卡、未改固件、未构建；`build/T0bA.BIN.sim.json` 与 t60 产物未被改写。
- 静态结论的证据等级：写入范围/顺序/失败分支=静态已证；三触发与 6 用例=模拟；真机效果（下一张、卡上文件、时序）=未证。
- 未覆盖：真机 fileif 时序、掉电/拔卡、提交阶段短读、APP1 栈真实余量、0x605F2A00 冷启动存活、tone 表在下一张被消费的动态证据。
