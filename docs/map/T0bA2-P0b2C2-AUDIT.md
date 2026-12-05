# T0bA2-P0b2-C2 独立审核：照片门控 + close 后读

- 包：`build/T0bA2-P0b2C2.BIN`，69,599,232 B，sha256 `a2000d7de7d2d144c8e400c14451f18a66905b5f4f4873eaa5047988dbd911f5`，mtime 2026-11-23 23:53
- 构建报告：`docs/map/T0bA2-P0b2C2-BUILD.md`；设计：`docs/map/T0bA2-P0b2C-DESIGN.md`（§5 门禁、§6 风险表）
- 审核日期：2026-11-23；审核人：qa（独立复核，不修改包）
- 结论：**不可上卡（当前包）**。技术实现大部分已修好，但书面门禁 `patch_check --reach 0x604633A8 0x60463499` 仍 FAIL，且没有用户豁免；另有“active 标志不是 JPEG 身份”的残余门控风险与记录 `S=` 语义矛盾。必须先由用户豁免/改门禁，或改钩点/门控后再审。
- 未上卡、未刷机、未推送；本次只新增本报告。

---

## 0. 结论摘要

| 项 | 结果 | 说明 |
|---|---|---|
| 五门 + CAPS + libsim | PASS | 独立复跑，全部 rc=0（除下一行） |
| 书面 reach 门禁 `0x604633A8 → 0x60463499` | **FAIL** | 8 条其他命令分支不经过 close；这是分发表，不是 close 路径 |
| builder 的替代 `0x60463488 → 0x60463499` | PASS | 能证明 close handler 到 close 的路径，但**不是设计书面门禁** |
| close 桩重发 close / d0 带回 / frame `[a2,a3],0xC` | PASS | 字节级与独立执行均通过 |
| 读严格在 close 返回后 | PASS | 桩内顺序 + libsim `read_after_close` |
| latch 成功才置位、失败下张重试 | PASS | 代码与 `latch_after_fail_retry` 均通过 |
| 照片门控能否排除非照片 close | **部分 / 有残余** | active 是时间窗标志，不是文件身份；APP1 后任意 close 可消费 active |
| 记录 `S=` 语义 | **矛盾** | 报告 §3.4 说失败保持 `....`，实际失败记录 `S=0001` |
| 包体 diff / P40b / tone / matrix / chroma | PASS | 95 段 / 1,167 B 全在 allow；四类目标 0 改动 |

**判定**：门禁文本未满足，不能由审核者自行改判为“满足”。因此结论只能是“不可上卡（待用户豁免或改门禁/钩点）”。

---

## 1. 包与改动事实（独立读取）

### 1.1 落点

| 项 | 地址 | 大小 | 原字节 | 新字节 |
|---|---|---|---|---|
| close 钩子 | `0x60463499` | 5 B | `cd 9c 0b 30 0c`（call `0x60464035`，frame `[a2,a3],0xC`） | `dc ec ef 18 00`（jmp `0x605F2485`） |
| APP1 钩子 | `0x604F8F4E` | 8 B | `43 1c f1 d0 fa c0 bc 00` | `dc 22 95 0f 00` + 3 B 零填充（jmp `0x605F2470`） |
| code1（Lap1 + Lclose） | `0x605F2470` | 396 B | 0 | 见 §2 |
| code2（loader） | `0x605F2674` | 729 B | 0 | 见 §6 |
| data | `0x605F2A00` | 272 B | 0 | 路径、header 缓冲、记录模板 |
| P40b 保留 | `0x605F2600..0x605F2674` | 116 B | — | **diff 0**，未装 P40b |

### 1.2 allow（独立读取）

5 段（十进制）：

1. `[1615213721, 1615213726]` = `0x60463499..0x6046349E` hook_close
2. `[1615826766, 1615826774]` = `0x604F8F4E..0x604F8F56` hook_app1
3. `[1616847984, 1616848380]` = `0x605F2470..0x605F25FC` code1
4. `[1616848500, 1616849229]` = `0x605F2674..0x605F294D` code2
5. `[1616849408, 1616849680]` = `0x605F2A00..0x605F2B10` data

独立全镜像 diff：**95 段 / 1,167 B**，全部落在上述 5 段；allow 外 0 B。

---

## 2. 书面门禁的裁定（核心）

### 2.1 实测

```text
python tools/patch_check.py --reach 0x604633A8 0x60463499
# rc=1  [FAIL]
```

`patch_check` 报出的不经过分支（从 `0x604633A8` 出发，其他命令处理分支在到达 `0x60463499` 前离开线性路径）：

```text
0x604633B7 -> 0x60463CA5   jmp
0x604633C2 -> 0x60463CA5   jmp
0x604633E5 -> 0x60463CA5   jmp
0x60463432 -> 0x604634B1   bra
0x60463445 -> 0x604634C9   jmp
0x60463459 -> 0x604634E1   jmp
0x6046346D -> 0x604634F9   jmp
0x60463486 -> 0x604634FE   bra
```

这 8 条不是 close 路径，而是同一个 `[AVM_FILE_IF]` 分发器对其他命令（OPEN/READ/WRITE/SEEK/STREAM_*）的分支。把分发器当 reach 的起点，失败是必然的。

### 2.2 builder 的替代检查

```text
python tools/patch_check.py --reach 0x60463488 0x60463499
# rc=0  [PASS]
```

这条是 close handler（`0x60463488`）到 close 调用（`0x60463499`）的路径，**工程上是正确的证据**：命令分发表中 id `0x80` 映射到 `0x60463488`，handler 唯一地调用 `0x60463499`。

### 2.3 裁定

- **按现行门禁文本：不满足。** 设计 §5 第 69 行写的是 `--reach 0x604633A8 0x60463499`，实测 FAIL；仓库里没有用户对这条门禁的书面豁免，也没有设计文档的正式变更。
- **按工程意图：builder 的替代 PASS 有意义，但不能由 builder 自行把门禁改成 handler 级。** 门禁的收窄属于“降低验收标准”，必须由用户/设计 owner 明确豁免或修订，否则就是自行放行。
- 因此本次审核不能给出“可申请第 8 张卡”。两种合规路径：
  1. **用户书面豁免** dispatcher 级 reach，明确接受 `0x60463488 → 0x60463499` 作为 close 路径证据；或
  2. **改钩点/改门禁**：把门禁正式改成 handler 级（并说明 dispatcher 级为何不适用），再审。
- 在豁免/修订之前，`--run` 的 ALL PASS 只证明插入字节可执行、落点正确，不替代 reach 门禁。

---

## 3. 桩的字节级核对

### 3.1 APP1 桩（Lap1 `0x605F2470`）

```text
43 1c              mov a0,(28,SP)          ; 复刻 stock 被覆盖的指令
85 31              mov 0x31,d1
fc 86 3b 2a 5f 60  movbu d1,(0x605f2a3b)  ; SHOT_ACTIVE=0x31
f1 d0              mov a0,d0
fa c0 bc 00        add 0xbc,d0
dc d6 6a f0 ff     jmp 0x604F8F56
```

只置 active，不调用 fileif、不读卡、不写 tone/matrix/chroma。

### 3.2 close 桩（Lclose `0x605F2485`）

```text
f8 fe e0           add -0x20,SP
4a 04              mov d0,(4,SP)           ; 保存 close 前的 d0（后续不再用）
4e 08              mov d1,(8,SP)
50 0c              mov d2,(12,SP)
52 10              mov d3,(16,SP)
4b 14              mov a2,(20,SP)
4f 18              mov a3,(24,SP)
dd b6 1b e7 ff 30 0c  call 0x60464035,[a2,a3],0xC   ; 原样重发 close
4a 04              mov d0,(4,SP)           ; 用 close 返回值覆盖
a0 00              cmp 0,d0
c9 2b              bne Lctail 0x605F24C9  ; close 失败：不读
fc de 00 2a 5f 60  mov 0x605f2a00,a2
f8 42 3b           movbu (59,a2),d0        ; active
a0 00              cmp 0,d0
c8 24              beq Lctail             ; 无 active：不读
00                 clr d0
f8 52 3b           movbu d0,(59,a2)        ; 清 active
f8 42 3a           movbu (58,a2),d0        ; latch
a0 00              cmp 0,d0
c9 19              bne Lctail             ; 已成功过：不读
dd 9c 01 00 00 00 04  call 0x605F2674,[],0x4 ; loader，读卡
a0 00              cmp 0,d0
c9 12              bne Lctail             ; loader 失败：不置 latch
80 31              mov 0x31,d0
f8 52 3a           movbu d0,(58,a2)       ; 成功后才置 latch
4c 00              mov (4,SP),d0          ; 还原 close 的 d0
...
dc ...             jmp 0x6046349E         ; 回到 stock 的 bra 0x604634FE
```

核对结果：
- close 参数 `[a2,a3],0xC` 与 stock 一致；close 目标 `0x60464035` 一致。
- close 返回值在 `0x2494` 后存到 `(4,SP)`，`Lctail` 用 `mov (4,SP),d0` 带回；中间 loader/96 B 拷贝不碰 `(4,SP)`。
- 栈：`-0x20` + 保存 6 个 4 B 槽（4..24）+ close frame `0xC`，无重叠；`call` 的 return address 在 close 自己的 frame 内。
- 读在 close 返回之后（`cmp 0,d0; bne Lctail` 之后才 `call loader`）。
- `d0` 在 close 失败时不改，最终 `mov (4,SP),d0` 带回原失败码；独立 `close_fail` 用例的 `D0` 为 5，`counters.open/read/close=0`，latch/active 不变。
- `second_photo_close`：`delta {open:0,read:0,close:0,stkclose:1}`，`no_reread` 通过，无重复读。

---

## 4. 照片门控：能排除什么、不能排除什么

### 4.1 四道门的实际语义

1. `close d0 == 0`
2. `active == 0x31`
3. 清 active
4. `latch == 0`

`active` 只由 APP1 钩子置位，没有文件句柄、路径、client id 参与。因此它只能表达“自上次 APP1 以来还没有 close 消费过”，**不能表达“这个 close 就是这张照片的 JPEG”**。

### 4.2 证据

- `non_jpeg_close`（无 APP1）→ 记录为模板；`open/read/close=0`，active 保持 0x31。→ 只证明“没有 APP1 时不读”。
- `close_ok`（有 APP1）→ 读一次。
- 代码路径：任何 `close d0==0` 且 active=1 的 close 都会进入读卡；这里没有 JPEG 身份判断。

### 4.3 残余风险（medium）

如果 APP1 置 active 后，在照片 JPEG close 之前出现另一个 `[AVM_FILE_IF]` 的 CLOSE（例如 AVM 电影/相册路径，或任何共享 file service 的 client），它会：
1. 通过 `close d0==0`；
2. 看到 active=1；
3. 清 active 并读卡；
4. 照片自己的 close 到达时 active=0，跳过，记录仍是模板或 E 码。

这不是“非 JPEG close 一定发生”，而是“门控没有身份，无法排除”。`non_jpeg_close` 用例只覆盖“没有 APP1”的情形，不能证明“APP1 后的非照片 close 被排除”。设计 §6 风险表把“非 JPEG close 触发”标为“C2 已消除”，但依据只有 `non_jpeg_close`（无 APP1）用例；这属于**过度表述**，应改为“无 APP1 的 close 不触发；APP1 后的非照片 close 未证”。

### 4.4 若要真正消除

需要以下之一：
- 用文件句柄/路径（close 参数 `a2`/`a3` 指向的路径）判断是否目标 `LOOKS`/照片文件；
- 让 APP1 钩子同时记录目标 close 的句柄或序号，close 时比对；
- 把读卡从“任意 close”改为“照片任务自己的 close 调用点”（但那就不再是通用 close 钩子）；
- 或接受残余，用真机连拍/多 client 场景证明不发生（不能只靠 libsim）。

---

## 5. latch / 重试 / 失败路径

| 场景 | 结果 | 证据 |
|---|---|---|
| 首次成功 | `E=00`，latch=0x31，active 清 0 | `close_ok` |
| close 返回非 0 | 不读，latch/active 不变 | `close_fail`（open/read/close=0，latch/active 不变；D0 由桩尾从 (4,SP) 带回，代码核对） |
| 首次 loader 失败 | 不置 latch，下张可重试 | `latch_after_fail_retry`：第一次 E=02 latch=0；第二次 E=00 latch=0x31 |
| 已 latch 后再 close | 不读 | `second_photo_close` delta 0/0/0/1 |
| 无卡 / 无 LOOKS / 短头 / 头 CRC | 不读 tone，E=02/09/0D | `no_card`, `no_looks`, `short_header`, `bad_header_crc` |
| sentinel 被清 | E=EE，不读 | `sentinel_cleared` |

latch 在 `0x2A3A`，与 D_SEL `0x2A38..0x2A39` 不重叠；D_SEL 保持 `31 0a`。

---

## 6. 记录 `S=` 的矛盾（medium/low）

构建报告 §3.4 写：

> `S=0001` 只在成功路径写入，失败路径保持 `....`（C 版无条件写 `0001`，C2 收紧）。

但独立 libsim 的失败用例记录：

```text
no_card            ... S=0001 E=02 ...
no_looks           ... S=0001 E=02 ...
short_header       ... S=0001 E=09 ...
bad_header_crc     ... S=0001 E=0D ...
p4_missing         ... S=0001 E=03 ...
sentinel_cleared   ... S=0001 E=EE ...
```

同时构建报告 §6 的用例表自己也列出 `S=0001`（与 §3.4 矛盾）。说明 loader 在失败路径也写了 `S=0001`，或报告文字错误。影响：
- `S=` 不能作为“成功/读到”的标志；真机验收应看 `E=00` + `R=16` + `C=014A`，不能看 `S`。
- 若设计意图是“失败保持 `....`”，则 loader 需要把 `S` 的写入移到成功分支（或失败时回写模板）；若实现选择“失败也写 0001”，则报告 §3.4 必须改。
- 这不是包体安全阻塞，但属于记录语义/文档一致性问题，必须在申请卡前修正，否则真机照片会被误读。

---

## 7. 独立复跑的门禁与统计

| 门/检查 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/T0bA2-P0b2C2.BIN` | `MODEL_OK` 7/7，rc=0 |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA2-P0b2C2.BIN` | `[OK]` len=69,599,232 hook=8414 matrix 未变，rc=0 |
| patch_check --run | `python tools/patch_check.py --run build/T0bA2-P0b2C2.BIN .tmp/t83/t0ba2p0c2_check.json` | `[ALL PASS]`，rc=0 |
| reach dispatcher | `python tools/patch_check.py --reach 0x604633A8 0x60463499` | **`[FAIL]` rc=1**（见 §2） |
| reach handler | `python tools/patch_check.py --reach 0x60463488 0x60463499` | `[PASS]` rc=0 |
| reach APP1 | `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E` | `[PASS]` rc=0 |
| check_stub_region code1 | `--target 0x605F2470 --caller 0x60463499 --need 396` | `STUB_OK`，余量 457616 B |
| check_stub_region code2 | `--target 0x605F2674 --caller 0x605F2470 --need 729` | `STUB_OK`，余量 457100 B |
| second_verify | `--base stock/... --allow build/T0bA2-P0b2C2.allow.json` | `PASS block=0 warn=0`，95 段 / 1,167 B 全在 allow |
| verify_caps | `python tools/verify_caps.py --pkg p4t0c2 --bin build/T0bA2-P0b2C2.BIN` | `CAPS_OK 5/5` |
| libsim（独立） | `.tmp/t84/sim_p0b2c2.py` | 11 用例 / 76 检查全过，closed=true，sha=a2000d7d… |

补充：
- diff 的 95 段 / 1,167 B 与报告一致；P40b、tone、matrix、chroma 四类目标 diff 均为 0。
- `build/T0bA2-P0b2C2.BIN.sim.json` 原始文件 25,298 B，未由本次审核改写。
- libsim 是 mock fileif，不是真机；`open/read/close` 计数只能证明桩内顺序，不能证明真实 file service 的重入/锁行为。

---

## 8. 验收对照

| 验收项 | 结果 | 说明 |
|---|---|---|
| 1. reach 门禁裁定 | **不通过** | 书面 dispatcher 级 FAIL；handler 级 PASS 不能自行替代，需用户豁免/改门禁 |
| 2. APP1 只置 SHOT_ACTIVE；close 四道门 | 通过（有残余） | 无 APP1 不读；APP1 后的非照片 close 未排除 |
| 3. close 原样重发、d0 带回、frame `[a2,a3],0xC` | 通过 | 字节级 + close_fail/second_photo |
| 4. 读严格在 close 后 | 通过 | 桩顺序 + `read_after_close` |
| 5. latch 成功才置位、失败重试、close_fail 不读 | 通过 | `latch_after_fail_retry`、`close_fail` |
| 6. stock 起、P40b 未装、tone/matrix/chroma 0 | 通过 | 独立 diff + CAPS |
| 7. 11 用例/76 检查、96 B 记录、E 语义 | 通过（S 语义有矛盾） | 11/76 全过；失败记录 `S=0001` 与报告 §3.4 冲突 |

---

## 9. 结论与前置条件

**结论：不可上卡（当前包）。**

不是因为包体字节有问题，而是因为：

1. **书面门禁未满足**：`--reach 0x604633A8` FAIL，且没有用户书面豁免。builder 的 handler 级 PASS 是有效工程证据，但不能自行替代门禁；审核者也不能替用户放行。
2. **门控残余**：active 是时间窗，不是 JPEG 身份；APP1 后任意 close 可消费 active，`non_jpeg_close` 没有覆盖这一情形。设计 §6 的“非 JPEG close 已消除”应降级为“无 APP1 的 close 不触发；APP1 后的非照片 close 未证”。
3. **记录 S 语义矛盾**：失败记录 `S=0001`，与报告 §3.4 和“成功才写”的意图冲突；需改代码或改文档。

### 解除条件（任一组合）

- **用户豁免** dispatcher 级 reach（书面），并接受 handler 级证据；或设计正式把门禁改为 handler 级；并且
- 门控残余被接受为真机观察项（连拍/多 client 场景），或实现身份判断（路径/句柄）；并且
- `S=` 语义修正（失败不写 0001，或报告改成“失败也写 0001，成功看 E=00/R=16”）。

满足后，当前包可以重新提交第 8 张卡审核；技术门禁与包体本身已经通过。

---

## 10. 复现与边界

```text
python tools/model_gate.py --pkg build/T0bA2-P0b2C2.BIN
python tools/audit_beta_pack.py build/T0bA2-P0b2C2.BIN
python tools/patch_check.py --run build/T0bA2-P0b2C2.BIN .tmp/t83/t0ba2p0c2_check.json
python tools/patch_check.py --reach 0x604633A8 0x60463499   # FAIL
python tools/patch_check.py --reach 0x60463488 0x60463499   # PASS
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E   # PASS
python tools/check_stub_region.py --target 0x605F2470 --caller 0x60463499 --need 396
python tools/check_stub_region.py --target 0x605F2674 --caller 0x605F2470 --need 729
python tools/second_verify.py build/T0bA2-P0b2C2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bA2-P0b2C2.allow.json
python tools/verify_caps.py --pkg p4t0c2 --bin build/T0bA2-P0b2C2.BIN
python .tmp/t84/sim_p0b2c2.py
```

边界：
- 未上卡、未刷机、未运行真机；所有“执行”证据来自 libsim（mock fileif）或静态反汇编。
- `non_jpeg_close` 只覆盖“无 APP1”的 close；APP1 后的非照片 close 不在模拟覆盖内。
- `S=0001` 的失败记录来自 libsim 实际记录，不是推断；是否在真机同样发生取决于 loader 的同一段代码，静态上未见成功门控。
- 本次只新增本报告；未改包、未改 allow/model/sim、未改 t83 产物。
