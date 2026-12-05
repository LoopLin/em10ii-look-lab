# T0bA2-P0b2C 独立审核：JPEG close 之后读卡

> 日期：2026-11-23
> 审核对象：`build/T0bA2-P0b2C.BIN`
> SHA-256：`e749fec80d073f8dc669aa286edeedaa7be6cf6052574abfbc03b0037aecaadc`
> 结论：**不可上卡（FAIL）**。离线包本身干净，但“首次 close = 照片 JPEG close”这个实验前提不成立，且 latch 在 loader 成功前就被置位；这两点会让 5 连拍验收产生假阴性。
> 本次审核未写卡、未刷机、未构建、未推送。

## 0. 结论摘要

| 问题 | 结论 |
|---|---|
| 钩点 `0x60463499` 是 close 调用、5 B、返回 `0x6046349E`、帧 `[a2,a3],0xC` | ✅ 成立 |
| 桩先原样重发 close，再把 d0 原样带回 | ✅ 成立（`4(SP)` 暂存，尾跳前重载） |
| 读严格在 close 返回之后，没有 fileif 在 close 前 | ✅ 成立（代码顺序 + libsim `BADORDER=0`） |
| latch 避开 `D_SEL`，每 boot 只读一次 | ✅ 地址成立（`0x2A3A` vs `0x2A38..0x2A39`）；❌ 语义有缺陷（见 F2） |
| 首次 close 一定对应照片 JPEG | ❌ **不成立**；`0x60463499` 是通用 `[AVM_FILE_IF] CMD:CLOSE` 的唯一 call site，任何 close 都会触发 |
| 96 B 记录位置、E 码、tone/matrix/chroma 0 改动 | ✅ 成立（记录 `0x61894CA4`，模板 `0x605F2AB0`；diff 0） |
| diff / allow / 五门 / CAPS / libsim | ⚠️ 除 `patch_check --reach` 外全部通过；`--reach` 实测 rc=1 FAIL |
| 真机验收条款（5 连拍、首张空白、第 2 张起有记录、不重启、JPEG 可解码） | ⚠️ 条款在构建报告 §8 中，未执行；因 F1/F2，首张空白与“第 2 张起有记录”不可靠 |

**判定：不可上卡。** 下面 F1、F2 是阻断项；F3 是门禁/报告不一致；F4–F5 为低风险；F6 为正面证据。

## 1. 包与钩点事实（独立复核）

- 包：`build/T0bA2-P0b2C.BIN`，69,599,232 B，SHA-256 `e749fec8…`，mtime 2026-11-23 23:39。
- 布局：hook_close `0x60463499`（5 B）；code1 `0x605F2470` 324 B；code2 `0x605F2674` 712 B；data `0x605F2A00` 139 B；P40b 保留区 `0x605F2600..0x605F2674` 未写。
- stock：`0x60463499 = cd 9c 0b 30 0c`（`call 0x60464035,[a2,a3],0xC`），`0x6046349E = ca 60`（`bra 0x604634FE`）。
- 包内：`0x60463499 = dc d7 ef 18 00`（`jmp 0x605F2470`），`0x6046349E` 未改。
- `0x60464035` 是 close handler，`ret [a2,a3],0xC`；`0x6046349E` 回命令循环。

### 1.1 桩 Lclose 的入口/出口（逐字节核对）

`0x605F2470`：

```text
F8 FE E0        add -0x20,SP
4A 04           mov d0,(4,SP)
4A 08           mov d1,(8,SP)
4A 0C           mov d2,(12,SP)
4A 10           mov d3,(16,SP)
4B 14           mov a2,(20,SP)
4F 18           mov a3,(24,SP)
DD B6 1B E7 FF 30 0C   call 0x60464035,[a2,a3],0xC   ; 先原样重发 close
4A 04           mov d0,(4,SP)                          ; 保存 close 返回值
FC DE 00 2A 5F 60      mov 0x605F2A00,a2
F8 42 3A        movbu (58,a2),d0                       ; latch = 0x2A3A
A0 00           cmp 0,d0
C9 0E           bne 0x605F24A1                         ; 已 latch：跳过 loader
80 31           mov 0x31,d0
F8 52 3A        movbu d0,(58,a2)                       ; 置 latch
DD 98 01 00 00 00 04   call 0x605F2674,[],0x4          ; loader（close 返回后）
...              copy 96 B 0x605F2AB0 → 0x61894CA4
5A 04           mov (4,SP),d0                          ; close 返回值原样带回
...              restore d1/d2/d3/a2/a3
F8 FE 14        add 0x14,SP
CB CB           nop; nop
DC 1F 7C F7 FF  jmp 0x6046349E
```

结论：close 先执行，loader 后执行；close 返回值在 `4(SP)` 暂存并在尾跳前重载；loader 的 `[],0x4` 帧不会覆盖 `4(SP)`。这一部分**成立**。

## 2. 阻断项

### F1（high）钩点是通用 `CMD:CLOSE`，首次 close 不保证是照片 JPEG

`0x604633A8` 是 `[AVM_FILE_IF]` 的 **通用文件服务命令分发器**：

- 命令表在 `0x605CDF28`，`id 0x80 → handler 0x60463488`；
- `0x60463488` 打印 `[AVM_FILE_IF] CMD:CLOSE`，然后调用 `0x60463499`；
- 同一张表还有 `CMD:OPEN / READ / WRITE / SEEK / STREAM_OPEN / STREAM_CLOSE / STREAM_READ` 等命令；
- 文档 `docs/analysis/sd-file-api.md:22,187,254,298` 明确把 `[AVM_FILE_IF]` 归到 **AVM 影片/相册** 面，而不是“只给 still JPEG 用”；
- 全镜像只有这一个 close call site，但它是**所有客户端共用的服务入口**，不是“照片 JPEG 专用”。

因此：

1. **不能证明**首次 close 一定对应照片 JPEG。开机后、第一张照片完成前，只要 AVM/相册/配置路径关闭过任何文件，这个 close 就会先触发。
2. 非 JPEG close 会**提前读卡并置 latch**；如果此时卡未挂载或 LOOKS 不在，loader 返回 `E=02/03/09`，latch 仍然是 `0x31`。
3. 之后的照片 close 会直接跳到“已 latch”分支，只复制同一个失败记录；5 连拍可能全程 `E=02`，被误读成“close 后读卡不安全”，而真实原因是“第一次 close 不是照片”。
4. “第 1 张空白、第 2 张起有记录”的验收条款依赖“首次 close = 第 1 张照片”；F1 使该条款不成立。若首次 close 是别的文件且 loader 成功，第 1 张照片反而会带记录。
5. 构建报告 §9.1 也承认“`0x60463499` 是每张 JPEG 必经”来自静态调用图 + 设计文档，**没有真机 PC 采样**；§7 表格的“每张 JPEG 必达”是“必经”而非“只此一家”，不能推出“首次 close 一定是照片”。

**必须修**：在 close 路径上建立“照片 JPEG 身份”判据（例如按文件路径/句柄/APP1 写入状态/记录生产侧标记），或把探针挂到照片记录路径的 close 之后；至少要在记录里写入首次 close 的文件路径/句柄摘要，让 5 连拍能区分“读太早”和“读不安全”。仅靠“唯一 close call site”不足以证明 JPEG 身份。

### F2（high）latch 在 loader 成功前置位，失败后不重试

代码顺序是：

```text
close 返回 → 检查 latch → 未 latch：置 latch=0x31 → 调 loader → 复制记录
```

不是“loader 成功后才置位”。后果：

- 首次 close 的 loader 失败（无卡 `E=02`、无 LOOKS `E=02`、短头 `E=09`、头 CRC `E=0D`、P4TEST 缺失 `E=03`、哨兵 `E=EE`）会永久占住本 boot 的唯一一次读；后续照片 close 全部只复制失败记录。
- 真机 5 连拍若首张前发生一次早 close 或卡未就绪，后 4 张不会重试；验收看到的 `E=02` 无法区分“close 后不可重入”与“第一次读失败”。
- 这与设计“每 boot 只读一次”的字面一致，但对**诊断探针**是致命的：一次瞬时失败就丢失全部后续样本。

**必须修**：latch 只在 loader 成功（或至少完成一次有效 close 后读）时置位；或者拆成 `ATTEMPTED` / `SUCCEEDED` 两个计数，失败后允许下一次 close 重试，并把尝试次数写进 `S=`。若坚持只读一次，至少要在记录里写“首次 close 的身份 + 失败码”，并修改验收预期，不能把 `E=02` 当成 close 后不安全的证据。

## 3. 其他发现

### F3（medium）`patch_check --reach` 实测 FAIL，报告却称“八道门禁全绿”

- 设计 §5 要求先跑 `patch_check --reach 0x604633A8 0x60463499`。
- 实测：
  `python tools/patch_check.py --reach 0x604633A8 0x60463499` → **rc=1 [FAIL]**，报多个分支（`0x604633B7/C2/E5`、`0x60463432/445/459/46D/486` 等）跳到其他 handler 或 `0x60463CA5`，会跳过插入点。
- 这些分支对应**其他命令**，不等于 close 路径会跳过；但门禁本身没有绿。
- 构建报告 §6 表格只有 `patch_check --run`，却称“八道门禁全绿”；`--run` 只证明 run 路径，不证明 reach。`--reach` 的 FAIL 与报告表述不一致。

**建议**：要么补一个“只对 close 命令路径”的可达性证明（命令字 `0x80` 的分支链），要么把 `--reach` 的失败写进报告并解释为 dispatcher 多命令的预期结果；不能把 `--run` 当成 `--reach`。

### F4（low）libsim 检查数报告不一致

- 构建报告与 §6 写“8 用例 / **26** 项检查”。
- 实际 `build/T0bA2-P0b2C.BIN.sim.json` 与独立复跑 `.tmp/t82/new.sim.json` 都是 **8 用例 / 32 项检查**（每例 4 项）。
- 不影响通过，但报告数字应改为 32，或说明 26 的统计口径。

### F5（low）close 返回值未参与“是否读”的决策

- 桩保存 close 返回值并原样带回，但无论 close 返回 0 还是非 0，都会继续调 loader 并写记录。
- 如果 close 失败（文件未正常关闭/事务未结束），随后读卡仍会执行；记录里的 `E=` 只反映 loader，不反映 close 失败。
- libsim 的 `second_close` 只测了 D0=0，没有 close 非 0 的用例。
- 建议：close 非 0 时跳过 read（或把 close 码写进记录），并加一个 `close_fail` 用例。

### F6（正面证据，info）

- diff：87 段 / 1,110 B，全部在 4 个 allow 段内；段外 0。
- P40b `0x605F2600..0x605F2674`、tone `0x605DAF44..0x605DB744`、matrix `0x605DEEE0..0x605DEF28`、chroma `0x605DEB44..0x605DEC98` 均 0 字节改动。
- code1+code2 中 tone/matrix/chroma 的 little-endian imm32 出现次数均为 0。
- 96 B 记录在 `0x61894CA4`，模板在 `0x605F2AB0`；E 码集 `02/03/04/09/0A/0B/0D/EE`（无 `0C`），与构建报告一致。

## 4. 独立复跑结果

| 门 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/T0bA2-P0b2C.BIN` | MODEL_OK（5 预测 / 7 可读出），rc=0 |
| model_gate | `python tools/model_gate.py --model build/T0bA2-P0b2C.model.json` | MODEL_OK，rc=0 |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA2-P0b2C.BIN` | [OK]，len=69,599,232 hook=8414，m0 未变，rc=0 |
| patch_check | `python tools/patch_check.py --run build/T0bA2-P0b2C.BIN .tmp/t81/t0ba2p0c_check.json` | [ALL PASS]，rc=0 |
| patch_check | `python tools/patch_check.py --reach 0x604633A8 0x60463499` | **[FAIL]，rc=1** |
| check_stub_region | `--target 0x605F2470 --caller 0x60463499 --need 356` | STUB_OK，余量 457,616 B，rc=0 |
| check_stub_region | `--target 0x605F2674 --caller 0x605F2470 --need 712` | STUB_OK，余量 457,100 B，rc=0 |
| second_verify | `--base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C.allow.json` | PASS block=0 warn=0；87 段/1,110 B，tone 未改，rc=0 |
| verify_caps | `--pkg p4t0c --bin build/T0bA2-P0b2C.BIN` | CAPS_OK 5/5，rc=0 |
| libsim | `python .tmp/t82/sim_p0b2c.py`（输出 `.tmp/t82/new.sim.json`） | 8 用例/32 检查，rc=0，closed=true，sha=e749fec8… |

独立 libsim 覆盖：`close_ok`、`no_card`、`no_looks`、`short_header`、`bad_header_crc`、`p4_missing`、`sentinel_cleared`、`second_close`；所有用例 `BADORDER=0`，`second_close` 的 open/read/close 增量为 0，`D0=0`，latch=`0x31`，`D_SEL=31 0A`。

## 5. 为什么不能“可申请第 8 张卡”

- F1 使“首次 close = 第 1 张照片”没有静态/模拟证据；这个假设正是 5 连拍验收的判读基础。
- F2 使一次早失败永久终止本 boot 的采样，验收结果不可解释。
- 这两项都不是“真机再测一次就能知道”的风险，而是包的触发/计数设计需要先改；改完重新构建、重新跑门禁和 libsim，再谈上卡。

## 6. 最小修复建议（给 t83 的输入）

1. **照片身份**：在 close 路径上判断目标文件是否为本次拍摄的 JPEG（路径/句柄/APP1 状态/记录生产侧标记四选一，优先静态可证且不改 close 语义）。
2. **latch 成功后再置位**：失败允许下一次 close 重试；`S=` 记录尝试次数，`E=` 记录最后一次失败码。
3. **close 返回值**：close 非 0 时跳过 read，并把 close 码写进记录（新字段或 `E=` 的独立码）。
4. **门禁**：补 close-command 专属 reach 证明，或把 `--reach` 的 dispatcher 分支失败写进构建报告并解释；修正 8/26→8/32。
5. **真机验收**：在修复前不要用“第 1 张空白”作为判据；至少记录首次 close 的文件身份，并允许失败重试。

## 7. 复现

```bash
cd /g/em10fw
python tools/model_gate.py --pkg build/T0bA2-P0b2C.BIN
python tools/model_gate.py --model build/T0bA2-P0b2C.model.json
python tools/audit_beta_pack.py build/T0bA2-P0b2C.BIN
python tools/patch_check.py --run build/T0bA2-P0b2C.BIN .tmp/t81/t0ba2p0c_check.json
python tools/patch_check.py --reach 0x604633A8 0x60463499
python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 356
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F2470 --need 712
python tools/second_verify.py build/T0bA2-P0b2C.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C.allow.json
python tools/verify_caps.py --pkg p4t0c --bin build/T0bA2-P0b2C.BIN
python .tmp/t82/sim_p0b2c.py
```

## 8. 证据边界

- 本次为**离线静态 + libsim**审核；fileif 仍是 mock，libsim 的 8/8 只证明“桩代码顺序正确、close 后调用、latch 行为符合实现”，不证明真机 fileif 可重入。
- 未写卡、未刷机、未构建；包的 SHA 未变。
- `analysis/callers.txt` 被 `tools/callers.py` 覆盖（副作用），仅用于枚举 `0x604633A8` 调用者：直接调用者只有 `0x6046338D`（0 个直接 caller，说明是函数指针/任务入口）；`0x60463488` 的 close handler 由命令表 `0x80` 分派。
- 本审核不修改 P0b2-C 包、不修改构建报告/设计文档。
