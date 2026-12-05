# P0S-2 两阶段探针独立审核

> 审核对象：`build/P0S2.BIN`（t93 构建），只读审计，**未写卡、未刷机、未推送**。
> 审核人：qa（t94，attempt 1 `53478e33-2d9a-4166-b21a-448fac60d837`）。
> 结论日期：2026-11-24。
> 结论：**不可上卡**。技术主路径大体按设计实现，但“半按 → 第二次半按 apply”的事件语义和“照片已落卡”的前置条件不成立，且有一个静默偏移破坏路径；另有门禁 FAIL 未获用户豁免。

---

## 0. 结论一览

| 项 | 结果 | 说明 |
|---|---|---|
| 只读阶段 A | **通过（静态 + 模拟）** | 只读 P4TEST 16 B + LOOKS1 头 64 B；A 例 tone 0 变化；A 失败不重试 |
| 单槽阶段 B | **实现符合设计（静态 + 模拟）** | 只写 `0x605DAF44+(L-1)*512` 一个 512 B 槽；矩阵/色度/P40b 0 变化 |
| 事件语义 | **不成立（blocking）** | `a1` 方向位被忽略；按下和松开都会进入同一个 handler；松开可触发 A，也可在照片后触发 B |
| “照片已落卡”前置 | **不成立（blocking）** | `SHOT_DONE` 在 APP1 记录组装时置 1，不是 JPEG 文件写完成；B 可能在 JPEG 写事务进行中读卡 |
| 第一次 0x140 读 | **未检查（blocking/high）** | 短读后仍读 512 B，可能把错位数据当 payload 写入 tone 槽且 `E=00/T=1` |
| 门禁 | **未全过（process）** | `patch_check --run` rc=1：key 侧 2 条 reach FAIL；报告头部“七道门全过”与表内 FAIL 矛盾；无用户豁免 |
| 结论 | **不可上卡** | 需修 F1/F2/F3，并处理 F5 门禁后重审 |

---

## 1. 审核方法

- 包：`build/P0S2.BIN`，69,599,232 B，sha256 `8f64619c580a2d7be695b0fc0a1fd7fb14a760cd3ebe0f3a88b9fa4d886997db`（mtime 2026-11-24 01:36）。
- 独立解码：`python tools/oly_container.py --out .tmp/t94/dec --code-base 0x60021020`（包），stock 解到 `.tmp/t94/stockdec`；另用 `tools/mn10300_dis.py` 逐条反汇编，不依赖构建方转述。
- 哈希：`build/P0S2.BIN.sim.json` 为 `b30e27a5eee30354bcfdae1c4fa08926c8586b7467497f98df4ea6d4504adead`（独立跑 sim 时曾临时写入本文件，已用原 t93 脚本重跑恢复；BIN 未动）。
- 证据等级：**静态已证** = 字节/分支直接读出；**模拟** = libsim 实际执行；**静态推断** = 结构成立但运行期未测；**真机** = 本次没有。

---

## 2. 字节级核对

### 2.1 钩点

| PC | stock | 包 | 说明 |
|---|---|---|---|
| `0x60180164` | `f1 d2 f8 9a 04`（`mov a0,d2; movbu d2,(4,SP)`） | `dc 32 ab 01 00`（jmp `0x6019AC96`） | key handler 入口，5 B 整指令；stub 尾 `0x6019AECD` jmp `0x60180169` ✅ |
| `0x604F8F4E` | `43 1c f1 d0 fa c0 bc 00` | `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） | APP1 记录钩；stub 尾 `0x605F2527` jmp `0x604F8F56` ✅ |

### 2.2 布局

| 区 | 地址 | 字节 | 备注 |
|---|---|---|---|
| code_key | `0x6019AC96..0x6019AED2` | 572 | 段 1 洞 584 B，余 12 B |
| code_app1 | `0x605F2470..0x605F25BA` | 330 | 段 3 |
| data | `0x605F2A00..0x605F2B10` | 272 | sentinel、A/STG、R/N/SEQ/S、L/E/U/T、SHOT_DONE、64 B 头、16 B P4TEST、路径、96 B 模板 |
| P40b | `0x605F2600..0x605F2674` | 0 diff | 与 stock 逐字节相同 ✅ |

### 2.3 差异与只读边界

- `second_verify`：PASS，block=0，warn=0；**950 B / 59 段**，全部落在 5 个 allow 区间。
- 独立字节比较：P40b、tone 窗口 `0x605DAF44..0x605DB744`、matrix `0x605DEEE0..0x605DEF28`、chroma `0x605DEB44..0x605DEC98` 均 0 差异；code1/code2 中 tone/matrix/chroma/live 表 imm32 出现 0 次。
- A 例 tone 0 变化（独立 sim：`a_ok` 与 stock 的 tone 区 0 diff）；B 例只改 slot1（500 B 实际变化，均在 `0x605DAF44..0x605DB144`），矩阵/色度/P40b 0 变化。

---

## 3. 阶段 A（半按只读）

### 3.1 执行路径

- 入口 `d0 == 0x100`（S1 键码；t86 模拟证据）且 `STG==0` 才进入 A；先把 `STG=1` 再读，防止同一消息重复进入。
- 依次尝试 `A:`..`F:` 的 `P4TEST.BIN`；首个成功者：`fopen("rb",0)` → `fread(1,16)` → `fclose`。
- 再尝试同盘 `LOOKS1.BIN`：`fopen("rb",0)` → `fread(1,64)` → `fclose`。
- 校验：`R==16`、`sum16`；`R==64`；头 CRC-32 覆盖 `HDR[0..0x24)` 对比 `HDR[0x24]`；`L=HDR[0x0D]+1` 且 `L<4`。
- 失败：`E=02/04/05/06/08/09`，`STG=3`、`A=3`，不重试。

### 3.2 只读与计数（独立模拟）

- `a_ok`：open 2 / read 2 / close 2；tone 0 变化；`A=1 STG=1 E=00 R=64 C=1 L=1 U=014A`。
- `a_no_card`：open 6 / read 0 / close 0；`E=02 A=3 STG=3`。
- 代码中 A 侧没有任何 tone/matrix/chroma 目标地址写入；只有 DATA 区记录和 16/64 B 读缓冲。
- **通过**：A 严格只读；A 失败不重试；A 例 tone 0。

### 3.3 但 A 可能被“松开”触发

见 §5。A 本身只读，误触发不会写表；但它会消耗唯一一次 A 机会（失败则 `STG=3`），并影响后续 B。

---

## 4. 阶段 B（单槽 apply）

### 4.1 门槛与写入

- 条件：`STG==1 && A==1 && SHOT_DONE(data+0x15)!=0`；进入时 `STG=2`、清 `SHOT_DONE`。
- `fopen(LOOKS1,"rb",0)`；目标 `a3 = 0x605DAF44 + (L-1)*512`。
- 读：`fread(1,0x140,target)`（跳过文件头/槽表，直接读进目标槽）→ `fread(1,0x200,target)` → `fclose`；`T=1 A=2 R=count`；count≠0x200 → `E=0A`。
- 独立模拟 `b_ok`：open 3 / read 4 / close 3（B 增 1/2/1）；只改 slot1；500 B 实际变化；矩阵/色度/P40b 0 变化。
- **单槽实现符合设计**：只写一个槽；不碰矩阵/色度/其它槽。

### 4.2 但第一段 0x140 读没有检查返回值（F3）

```
0x6019AE71  call fread,[d2,d3,a2,a3],0x18   ; 读 0x140 到 target
0x6019AE78  mov a3,a0                        ; 不检查 d0/R
0x6019AE80  call fread,[d2,d3,a2,a3],0x18   ; 再读 0x200 到 target
```

如果第一次短读 `s<0x140`、第二次成功 `0x200`，POS 只前进了 `s`，第二次读到的 512 B 起点是 `payload_off - (0x140-s)`，即**错位数据**；但代码只看第二次 `R==0x200`，会给出 `E=00/T=1`，静默写错 tone。若第一次短读后第二次也短读，槽内是 0x140 字节文件头/槽表内容 + 部分 payload，`E=0A`；这比“不写”更糟，但仍被报告归为“已知半槽”。

报告 §9.2 只写了“B 短读留半个槽（已知窗口）”，**没有覆盖“第一次短读、第二次成功”的静默错位路径**；独立 sim 也没有该用例。

### 4.3 B fopen 失败时 A 的状态（F4）

`0x6019AE52`（fopen 返回 0）→ `mov 0x5,d3; bra 0x6019AEB1`；`0x6019AEB1` 只写 `E=d3`、`STG=3`，**不写 A**。因此 B 打开 LOOKS1 失败时记录是 `A=01 E=05`，不是报告 §3 写的 `A=2`。这是文档/状态机不一致；不影响 tone 安全，但会让现场判读误以为 A 阶段未完成。

---

## 5. 事件语义：`a1` 方向被忽略（F1，blocking）

### 5.1 静态链路

```
0x6018005D  每源/每 bit 比较旧字节(a0)与新字节(a1)
            不等 → 0x601800C7 mov (a0),d0       ; 键码
                   0x601800D2 mov d2,a1        ; 方向/旧位（按下/松开）
                   0x601800D4 call 0x60180164  ; 同一个 handler
```

- `0x60180164` 是**事件 handler**，不是边沿；它在 `0x601800D4` 被每个变化位调用一次。
- 按下（bit 0→1）和松开（bit 1→0）都会调用同一个 handler；`a1` 携带方向/旧位。
- t85 `docs/map/S1-EVENT-AUDIT.md:10,56-57` 静态已证“按下一次、松开一次各 1 个边沿”；t86 `docs/map/S1-KEYCODE-PROBE.md:9-11` 模拟确认按下 `d0=0x100,d2=1`，但**释放边沿在该模拟场景没有复现**（§4.2 边界），所以“松开是否投递”仍需真机。
- P0S2 stub 保存并恢复 `a1`，但**从未比较/测试 `a1`**；唯一门槛是 `d0==0x100`。

### 5.2 模拟证据

1. 取 `a_ok` 图像，清零 `A/STG/R/E` 得到 pre-A（sentinel 已置），以 `A1=0`（松开放向）、`D0=0x100` 在 `0x60180164` 运行：`status=breakpoint`，`A=1 STG=1 E=0 R=64`——**松开放向仍然执行 A**（若用已成功的 `a_ok` 直接跑，A 已被置 1，不能证明本次执行；见 `.tmp/t94/pre_a_release.json`）。
2. 取 `a_ok` 图像，手工置 `SHOT_DONE=1`，以 `A1=0`、`D0=0x100` 运行：`A=2 STG=2 T=1 E=0 SHD=0`，tone 被写入——**松开放向可以执行 B**。

### 5.3 后果

- 一次“半按 → 全按拍照 → 松开”可以变成“A（按下）→ 照片 → B（松开）”；若松开边沿在 JPEG 写完成前到达，B 就在写事务中读卡（见 §6）。
- 这直接否定了构建报告 `docs/map/P0S2-BUILD.md:96-97` 的“**同一半按绝不会既读又 apply**”和 `:195-196` 的“第二次半按必须在第一张照片落卡之后”；按当前代码，B 的触发条件里没有“第二次按下”，只有“第二次变化位”。
- 若真实固件不投递释放边沿，则风险不触发；但包没有把这一点作为待证前提，也没有记录 `a1` 以区分方向，属于**对象不成立**，不是“已知风险”。

### 5.4 修复方向

- 在 stub 里只接受 `a1` 的“按下”极性（先用真机/模拟确定极性），或改钩到边沿点 `0x601800D4` 并在事件参数中保留方向；
- 或者改成“按下 + 松开配对 + 照片后”的状态机，并记录方向位；
- 无论哪种，必须加一个“松开放向”sim 用例，记录 `A1`、`D0`、`STG/A/T`，证明不会在释放边沿 apply。

---

## 6. `SHOT_DONE` 不是“照片已落卡”（F2，blocking）

### 6.1 代码顺序

APP1 stub `0x605F2470`：

```
0x605F24DC  call format_record (写 96 B 模板)
0x605F24E9  movbu d0,(21,a2)        ; SHOT_DONE=1
0x605F24EE  copy 24 dwords template -> 0x61894CA4
...
```

- `SHOT_DONE=1` 发生在**记录组装/格式化完成时**，随后才把 96 B 记录拷进 EXIF。
- APP1 钩点 `0x604F8F4E` 位于**记录生产侧**（`rec_imgpro` 命令处理链）；JPEG 的**文件写**在另一个面：文件服务命令分发器 `0x604633A8`，open `0x60463CC1`、write_record `0x60463E82`、close。见 `docs/map/T0bA-CRASH-ROOT.md:15`、`docs/map/T0bA2-DESIGN.md:32`。
- APP1 stub 内没有任何文件写/close 调用；它只写 RAM 记录和 EXIF 区。

### 6.2 后果

- `SHOT_DONE=1` 只证明“这张照片的 APP1 记录已组装”，**不证明 JPEG 已 open/写完/close**。
- B 在 key 事件上下文里 `fopen/fread/fclose`，可能在 JPEG 文件写事务尚未完成时进入 fileif；这正是 t72 的 H1（fileif 共享状态重入）风险类别。`docs/map/T0bA-CRASH-ROOT.md` 的 S3/S4/S5 已静态证明 fileif 无锁、文件服务有全局门，T0bA 桩绕过门；P0S2 同样绕过。
- 构建报告 `docs/map/P0S2-BUILD.md:53,85,97` 的“记录落盘后置 1 / 照片已落卡”是**错误表述**；实际是“记录组装后置 1”。
- 真机上“第一张能拍、写入中重启”的失败形态（T0bA-CRASH-ROOT S1）正好说明：照片“看起来拍了”不等于文件已落卡。

### 6.3 修复方向

- 把 B 的触发条件改成“文件服务 close 完成 / 目录项可见 / 文件长度非 0”等真实落卡事件；不要用 APP1 记录组装当完成信号。
- 或者把 B 从 key 事件移到挂载/空闲任务，在卡写事务之外执行；这也顺带解决 UI 阻塞风险。
- 如果保留 key 事件，必须证明 key handler 与文件服务是同一串行上下文，且 APP1 到 B 之间没有未完成的写；目前没有该证据。

---

## 7. fileif 上下文与阻塞风险

- A：P4TEST 1 open/1 read/1 close；LOOKS1 1 open/1 read/1 close；失败时可能 6 次 open（A..F）。
- B：LOOKS1 1 open/2 read/1 close；`fread` 0x140 + 0x200。
- 代码中无 timeout、无重试、无日志/错误上报；fileif 层无锁（T0bA-CRASH-ROOT S4），文件服务全局门 `0x60462C3F` 被绕过（S5）。
- A/B 都在 key 事件上下文直接调用 fileif；如果卡读阻塞或 fileif 等待，UI 任务可能停在按键处理里。报告已把“可能阻塞 UI”列为风险，但**没有证明安全**；本次审核同意它是“未证风险”，不是“已证安全”。
- 对 B 而言，除了 UI 阻塞，还有“在 JPEG 写事务中读卡”的叠加风险（§6），等级高于单纯 UI 卡顿。

---

## 8. 其他问题

- **F6（low/medium）头校验只有 CRC-32**：没有 magic/version/slot_size/payload_off 检查；`L=HDR[0x0D]+1` 只做 `<4`。一个 CRC 碰巧匹配的畸形头可以进入 B，并把 512 B 写进槽 1..4。构建报告 §9.1 已承认删除 8 项结构检查；作为只读探针风险有限，但作为 apply 包应补最小结构校验。
- **F7（low）A/B 失败都不重试**：A 失败 `STG=3/A=3`，B 失败 `STG=3`；现场需要重启才能重试。报告未在记录里给出“需重启”的明确提示；操作员可能误以为再半按即可。
- **F8（low）sim 覆盖缺口**：没有“松开放向”用例、没有“第一次 0x140 短读 + 第二次成功”用例、没有“B fopen 失败”用例；矩阵/色度只靠静态/差异，没有逐例检查。模型 `build/P0S2.model.json` 说 8 cases，sim 实际 9；报告/模型表述不一致。
- **F5（process）门禁**：`patch_check --run` 返回 rc=1，key 侧 2 条 reach FAIL（`0x601800FC blt 0x6018009B`、`0x60180113 jmp 0x60180070`，均为向后循环顶，不绕过 `0x60180164`）。构建报告头部 `docs/map/P0S2-BUILD.md:3` 写“七道门 + verify_caps + libsim 9/9 全过”，表内 `:148` 又写 key reach 2 FAIL；两者矛盾。替代 CD16 扫描（1 caller `0x601800D4`、0 rel8 jump-in）是有效证据，但不是书面门禁；按 t84 先例，不能自豁免，需用户书面豁免或改钩/改门。

---

## 9. 门禁与模拟记录

| 命令 | 结果 | rc |
|---|---|---|
| `python tools/model_gate.py --pkg build/P0S2.BIN` | MODEL_OK 9 预测 / 8 可读出 | 0 |
| `python tools/model_gate.py --model build/P0S2.model.json` | 同上 | 0 |
| `python tools/audit_beta_pack.py build/P0S2.BIN` | [OK] len 69,599,232 hook=8414 matrix 未改 | 0 |
| `python tools/patch_check.py --run build/P0S2.BIN .tmp/t93/p0s2_check.json` | 两条 insert PASS；APP1 线性 PASS；**key reach 2 FAIL** | **1** |
| `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E` | PASS | 0 |
| `python tools/check_stub_region.py --target 0x6019AC96 --caller 0x60180164 --need 572` | STUB_OK 余量 189,290 B | 0 |
| `python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 330` | STUB_OK 余量 457,616 B | 0 |
| `python tools/second_verify.py build/P0S2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S2.allow.json` | PASS block=0 warn=0；950 B/59 段全在 allow；tone 未改 | 0 |
| `python tools/verify_caps.py --pkg p0s2 --bin build/P0S2.BIN` | CAPS_OK 5/5 | 0 |
| 旧档回归（显式 `--bin`）p4s0b/p4s0a/p4s0r/p4t0c2 | 各 5/5 | 0 |
| 独立 libsim（`.tmp/t94/sim_p0s2.py`） | 9 cases / 28 checks 全过，closed=true | 0 |

独立模拟关键记录：

| 用例 | 记录 | tone |
|---|---|---|
| a_ok | `A=01 R=0040 C=1 L=1 E=00 U=014A T=0` | 0 |
| a_no_card | `A=03 E=02` | 0 |
| a_bad_header_crc | `A=03 E=08 C=0` | 0 |
| a_short_header | `A=03 E=06 R=0020` | 0 |
| b_ok | `A=02 R=0200 E=00 T=1` | 只 slot1 |
| b_short_read | `A=02 R=0100 E=0A T=1` | slot1 部分 |
| b_before_shot | `A=01 STG=1 T=0 SHD=0` | 0 |
| b_after_fail | `A=03 E=02` | 0 |
| sentinel_cleared | 模板，0 fileif | 0 |

---

## 10. Findings

| ID | 等级 | 问题 | 必需修复 |
|---|---|---|---|
| F1 | **blocking/high** | `a1` 方向位被忽略；按下/松开同一 handler；松开可触发 A，并在照片后触发 B，导致“同一半按既读又 apply” | 只接受按下极性，或改边沿钩并保留方向；增加松开放向 sim 用例 |
| F2 | **blocking/high** | `SHOT_DONE` 在 APP1 记录组装时置 1，不是 JPEG 文件落卡；B 可在写事务中读卡 | 用真实文件写完成/目录可见作为 B 门槛，或把 B 移到写事务外的任务 |
| F3 | **high** | B 第一次 0x140 读返回值未检查；短读后第二次 512 B 成功会静默错位写槽 | 检查第一段返回值；或先读入独立缓冲校验后再写目标槽 |
| F4 | medium | B fopen 失败时 `A` 仍为 1，报告写 A=2；记录会误导 | 统一 A=2 并改文档；或明确失败时 A 保持 1 的语义 |
| F5 | medium/process | `patch_check --run` rc=1；报告头部“七道全过”与表内 FAIL 矛盾；无用户豁免 | 用户书面豁免，或改钩/改门；报告不得写“全过” |
| F6 | low/medium | 头校验只有 CRC-32，无 magic/version/slot_size/payload_off | 补最小结构校验 |
| F7 | low | A/B 失败都需重启才重试；记录无提示 | 记录/文档写清，或加一次重试 |
| F8 | low | sim 缺释放、首读短、B fopen 失败；模型/报告 case 数不一致 | 补用例并统一 8/9 |

---

## 11. 裁决

**不可上卡。**

理由不是“A 读得不对”或“B 写了多个槽”（这两点已通过），而是：

1. **对象语义不成立**：`d0==0x100` 只证明 S1 键码，不证明方向；`a1` 被忽略。按下/松开都会进入同一 handler，B 可以在松开边沿执行，从而在“同一次半按”里既读又 apply。构建报告 §96-97 的“绝不会”是未实现的承诺。
2. **安全前置不成立**：`SHOT_DONE` 是 APP1 记录组装信号，不是文件落卡；B 可能在 JPEG 写事务中调用 fileif。t72 已把该场景列为 H1 重入风险；P0S2 没有消除它，只是把读放在 key 事件里。
3. **静默破坏路径**：B 第一次 0x140 读不检查返回值，短读+第二次成功会错位写 512 B 并报 `E=00/T=1`。
4. **门禁未过**：`patch_check --run` rc=1；没有用户豁免，按 t84 先例不能自判“可申请”。

### 重新审核的最低条件

- F1：stub 检查方向（或改边沿钩），并提供按下/松开两个 sim 记录；证明松开不会触发 A/B。
- F2：B 的门槛改为真实文件写完成（文件服务 close/目录项可见/文件长度），或把 B 移出 key/写事务；提供“APP1 记录已组装但 JPEG 未写完时 B 不进入”的用例。
- F3：检查第一段 0x140 读；短读时不得继续写目标槽，或在独立缓冲校验后再写。
- F4：统一 A 状态与文档。
- F5：用户书面豁免 `patch_check --reach`，或改钩/改门到 PASS；报告头部不得写“全过”。
- F6/F7/F8：补头结构校验、失败重试语义、三个 sim 用例；统一模型/报告 case 数。
- 以上完成后再跑七门 + CAPS + 旧档回归 + 独立 libsim，并重新审计；本次结论保留为“旧包不可上卡”的历史记录。

---

## 12. 复现与证据

```bash
# 哈希
sha256sum build/P0S2.BIN build/P0S2.BIN.sim.json

# 门禁
python tools/model_gate.py --pkg build/P0S2.BIN
python tools/model_gate.py --model build/P0S2.model.json
python tools/audit_beta_pack.py build/P0S2.BIN
python tools/patch_check.py --run build/P0S2.BIN .tmp/t93/p0s2_check.json   # rc=1, key reach 2 FAIL
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x60180164 --need 572
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 330
python tools/second_verify.py build/P0S2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S2.allow.json
python tools/verify_caps.py --pkg p0s2 --bin build/P0S2.BIN

# 独立解码/反汇编
python tools/oly_container.py --out .tmp/t94/dec --code-base 0x60021020
python tools/mn10300_dis.py 0x6019AC96 0x6019AED2 0x605F2470 0x605F25BA

# 独立 sim（复制脚本并改 DEC/OUTDIR，避免写 build）
cp .tmp/t93/sim_p0s2.py .tmp/t94/sim_p0s2.py
python .tmp/t94/sim_p0s2.py

# 释放方向测试（关键证据）
# a_ok 图像，A1=0、D0=0x100、PC=0x60180164
python tools/em10_run.py --image .tmp/t94/release_b.bin --pc 0x60180164 --breakpoint 0x60180169 ...
```

证据文件：

- 包解码：`.tmp/t94/dec/00_0100_40300020.decoded.bin`；stock：`.tmp/t94/stockdec/...`
- 独立 sim：`.tmp/t94/sim/`；释放测试：`.tmp/t94/pre_a_release.json`（pre-A + A1=0 → A 执行）、`.tmp/t94/release_b.json`（a_ok + SHD=1 + A1=0 → B 执行）
- 门禁日志：`.tmp/t94/final_verify.log`
- 构建方报告：`docs/map/P0S2-BUILD.md`；模型：`build/P0S2.model.json`；sim：`build/P0S2.BIN.sim.json`

---

## 13. 边界

- **没有真机证据**：本审核没有写卡/刷机；“释放边沿是否投递”“JPEG 写是否仍在进行”“fileif 在 key 上下文是否阻塞”都需要真机或更强的模拟。
- 释放边沿：静态结构（`docs/map/S1-EVENT-AUDIT.md:10,56-57`）说按下/松开各一个边沿；t86 模拟没有复现释放边沿（`docs/map/S1-KEYCODE-PROBE.md:11`）。本审核用 `A1=0` 直接证明了“若释放边沿到达，stub 不区分方向”，但没有证明真实固件一定投递释放边沿。
- “照片已落卡”判断来自静态：`0x604F8F4E` 在记录生产侧，JPEG 写在 `0x604633A8`；APP1 stub 无文件写。没有真机 trace 证明 B 触发时文件写已结束。
- 矩阵/色度/P40b 的 0 变化来自独立字节 diff 和 sim；真实相机是否还有其它路径改这些表，不在本包范围。
- 本审核只写 `docs/map/P0S2-AUDIT.md`；没有修改包、构建脚本、卡或固件。独立 sim 曾临时改写 `build/P0S2.BIN.sim.json`，已用原 t93 脚本重跑恢复（sha `b30e27a5…`）。
