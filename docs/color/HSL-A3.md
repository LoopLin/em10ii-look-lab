# HSL A3：真实表 + publisher A + 两帧脉冲（t256）

`build/HSL_A3.BIN` 69,599,232 B sha256 `ea1b10ba16c1a8f034e76074cc06909a1ff0509b3ac5a99d0bb09371a40fae3a`

## 1. 结论

A3 在 A2 基础上只改两件事，其余（真实表 `0x605F0798`、publisher A `0x604B922D`、两个钩点、桩区）不动：

| A2 审计项 | A3 改法 | 现在 |
|---|---|---|
| **F1 blocker**：out 守卫只判 64 MB 孔径高位，`out=0x63FFFF00` 仍放行，A 会写到 `0x64001358`；也不查 4 B 对齐 | 守卫改为四条：`out != 0`、`out & 3 == 0`、`out >= 0x60000000`、`out + 0x1460 <= 0x64000000`（用 `cmp`+`bcs` 无符号借位实现，实测语义见 §3） | `guard_upper`（`0x63FFFF00`）、`guard_unaligned`（`0x61E05001`）、`guard_null` 三例均跳过 A、不写 out、无 fault |
| **F2 high**：ARMED 是全局单字节，无帧绑定；上次置位后可能跨到下一次非 HSL 帧 | 改成**两帧脉冲**：`PHASE` 0→1 的那一帧调用 A，下一帧把 gate 清掉（`out+0x3C4=0`、`out+8 &= ~0x10000`）并回到 PHASE=0；APP1 每张照片重新置 ARMED 并写 `P02C` 标记 | `seq` 两例：第 1 帧 `mask=0x07DF / PHASE=1`，第 2 帧 `mask=0 / PHASE=0` |

桩**不**写十指针、不写 288 B 表、不写 `out+0x2A4`、不写 `ctx+0x2A4`——发布全部由 A 完成；桩只写 4 个数据字节和一个 EXIF 标记，外加（第二帧）两处 gate 清零。

### 证据等级

| 等级 | 内容 | 状态 |
|---|---|---|
| E1 静态 | 钩字节、桩编码、位移、守卫比较、门禁 | 已过（§4） |
| E2 模拟 | A 被调用/参数、记录/mask/十指针、脉冲三字节、gate 清零、三条守卫拒绝路径 | 已过（libsim 50/50） |
| E3 真机 | 连拍 ≥2 张不重启、不绿屏、JPEG 正常、第二张画面消费到新发布 | **未做**（本任务不写卡、不刷机） |

E2 只证明"按设计调用与清零"，不证明画面效果；E3 未闭环。

## 2. 包结构

| 项 | 地址 | 内容 |
|---|---|---|
| H1 钩 | `0x604B9786` | 8 B `dc 87 8e 13 00 cb cb cb` → `0x605F2600`，恢复 `0x604B978E` |
| APP1 钩 | `0x604F8F4E` | 8 B `dc d2 97 0f 00 cb cb cb` → `0x605F2720`，恢复 `0x604F8F56` |
| H1 桩 | `0x605F2600..0x605F26EC` | **236 B**（A 调用 @`0x605F2663`，帧 `0x50`；尾 jmp @`0x605F26E7`） |
| APP1 桩 | `0x605F2720..0x605F275A` | **58 B**（尾 jmp @`0x605F2755`） |
| ARMED | `0x605F2A80` | `0x31` = 已武装 |
| PHASE | `0x605F2A81` | 0 = 等待发布，1 = 已发布待清 gate |
| SEEN | `0x605F2A82` | 1 = 本 boot 至少发布过一次（只读诊断） |
| CNT | `0x605F2A83` | APP1 次数（饱和到 255 前不回绕：`add 1` 后按字节存） |
| P02C 标记 | `0x61894D10`（EXIF UserComment+0x6C） | `50 30 32 43` 小端写入 |

数据四字节都在 stock 全零区（`0x605F2A70..0x605F2B10` 实测全 0），构建时断言初值为 0。

### 脉冲状态机

| 帧 | APP1 | H1（该帧的 fallback） | 结果 |
|---|---|---|---|
| k | 写 `P02C`、`ARMED=0x31`、`CNT++` | PHASE=0 且 ARMED=0x31 且守卫通过 → 调 A；`SEEN=1, PHASE=1, ARMED=0` | 本帧发布新记录/mask/十指针 |
| k+1 | 再次 `ARMED=0x31` | PHASE=1 且守卫通过 → `out+0x3C4=0`、`out+8 &= ~0x10000`、`PHASE=0` | gate 关掉，不再把 mask 挂在 out 上 |
| k+2 | 再次 `ARMED=0x31` | PHASE=0 → 再次发布 | 以此类推，每两帧一次发布 |

因此 A3 是"隔帧脉冲"而不是"连续门开"：默认只让一帧的 JPEG 走发布路径，下一帧立刻收回。

## 3. 守卫与比较语义

守卫在桩内用无符号比较实现，`cmp dM,dN` 在 AM33 上算 `dN - dM`，`bcs` 取借位（`dN < dM`）——
本次用三个值（`0x5FFFFFFF / 0x60000000 / 0x70000000`）在 libsim 实测确认，不是照文档猜的：

```
out != 0 → 否则跳过
out & 3 == 0 → 否则跳过
out >= 0x60000000 → 否则跳过
t = out + 0x1460；t < 0x64000000 或 t == 0x64000000 → 通过，否则跳过
```

上界写成 `out + 0x1460 <= 0x64000000`（等价于 `out <= 0x63FFEBA0`），正好把 A2 审计举例的
`0x63FFFF00`（A 会写到 `0x64001358`）挡在外面；`guard_upper` 用例就是这一条。
**仍未证明缓冲区真实长度**——守卫保证"不越过 64 MB 孔径、不对齐错位、不回绕"，与 A2 报告 §3 的
"长度不可静态恢复"结论一致；A3 只是把可判定的部分判掉。

## 4. libsim（`.tmp/t256/sim_hsl_a3.py`，50 断言 / 0 失败）

运行时状态全部用 `--poke` 注入；区域 `--code 0x604B8000:0x2000`、`--code 0x604F8000:0x2000`、
`--rwx 0x605F0000:0x3000`、`--rw-any 0x61E00000:0x8000`、`--rw-any 0x61894C80:0x100`。

| 用例 | 断言要点 |
|---|---|
| `app1_mark` | `P02C` 落在 `0x61894D10`；`ARMED=0x31`；`CNT 7→8`；`d1` 保持 `0x55667788`；`d0=a0+0xBC` |
| `pulse_publish` | A 调用；`out+0x3C4=0x07DF`；十指针全落 `0x605F0798..0x605F136C`；记录块非零；`SEEN=1 / PHASE=1 / ARMED=0`；**`ctx+0x2A4` 未被写**；**表未被写**；stock 重放后 `d2=L+0xC`、`d0=0xF00D` |
| `pulse_clear` | `out+0x3C4=0`；`out+8` bit16 清 0、其余位保留；`PHASE=0`；`ARMED` 不动；A 未调用 |
| `guard_upper` | `out=0x63FFFF00` → 跳过 A、`mask` 保持 `0xA5A5A5A5`、`PHASE/ARMED` 不动、无 fault |
| `guard_unaligned` | `out=0x61E05001` → 同上 |
| `guard_null` | `out=0` → 同上 |
| `clear_oob` | PHASE=1 但 `out=0x63FFFF00` → 不碰 out、`PHASE` 保持 1（下一帧再试）、无 fault |
| `seq` | 第 1 帧发布（`mask=0x07DF, PHASE=1`），第 2 帧清 gate（`mask=0, PHASE=0`） |

`seq` 是**两次独立 `em10_run`**、靠字节状态衔接（不是同一进程），只证明状态机能走通，不证明真机同帧顺序——
与 A2 F6 的边界相同，这里如实沿用。

## 5. 静态门（全部实跑）

| 命令 | 结果 |
|---|---|
| `audit_beta_pack build/HSL_A3.BIN` | `[OK ]`，len 69,599,232，m0 原厂未动 |
| `patch_check --run build/HSL_A3.BIN .tmp/t256/hsl_a3_check.json` | `[ALL PASS]` |
| `patch_check --jump 0x604B9786 0x605F2600 --blob .tmp/t256/dec/a3.decoded.bin` | `[PASS]` |
| `patch_check --jump 0x604F8F4E 0x605F2720 --blob …` | `[PASS]` |
| `check_stub_region --target 0x605F2600 --caller 0x604B9786 --need 236` | `STUB_OK`（段 3，余量 457,216 B） |
| `check_stub_region --target 0x605F2720 --caller 0x604F8F4E --need 58` | `STUB_OK`（余量 456,928 B） |
| `second_verify … --allow build/HSL_A3.allow.json --json` | `PASS`，block 0，warn 0；相对基线 **24 段 / 282 字节**；tone 槽无改动 |
| `model_gate --pkg build/HSL_A3.BIN` | `MODEL_OK`，5 预测 / 6 可读出（仅记录，不作阻塞） |

## 6. 偏差、未证与已知风险

1. **D1 顺序**：任务书写"重放 stock 三条、写 P02C、置 ARMED"；实现是**先写标记与 ARMED，再重放三条**。
   原因：重放的最后一条是 `add 0xbc,d0`，其结果必须原样交给 `0x604F8F56`；写标记要用 `d0`，只能放在它之前。
   三条 stock 指令仍然逐字节重放、顺序不变，只是前面多了标记写入。
2. **D2 清 gate 失败不清 PHASE**：PHASE=1 但 out 不合法时，桩不碰 out、`PHASE` 保持 1，下一帧再试；
   好处是"不永久丢脉冲"，代价是可能多挂一帧的旧 mask。`clear_oob` 用例覆盖了这条。
3. **D3 隔帧发布**：脉冲语义决定每两帧才发布一次；若真机需要"每帧都新"，这不是那个包。
4. **F3（表零/重建）未处理**：表若被 stock 清零，A 会把零记录发布；本包不做表内容校验（与 A2 相同）。
5. **F4（共享岛）未处理**：`0x605F2600/2720` 与 `0x605F2A80..2A83` 仍属公共桩区/数据岛，
   与其它 allow 包组合时会互相覆盖，本包只声明自己的 allow。
6. **F5**：A 会写 `out+8` 的 bit16（发布副作用），本包第二帧把它清掉；这是设计内的"脉冲回落"，不是遗漏。
7. **未证**：真机同帧 APP1→H1 的顺序、`out` 缓冲真实长度、`0x61894D10` 是否总在 UserComment 可写范围
   （沿用 A10 的 `+0x6C` 约定）、表在真机是否已由 stock 构建。
8. **未做**：E3 真机连拍验收；`tools/verify_caps.py` 未加 `hsl_a3` 档（任务说明五门不因 caps 缺失阻塞）。

## 7. 复现

```bash
python .tmp/t256/build_hsl_a3bin.py
python .tmp/t256/sim_hsl_a3.py
python tools/audit_beta_pack.py build/HSL_A3.BIN
python tools/patch_check.py --run build/HSL_A3.BIN .tmp/t256/hsl_a3_check.json
python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t256/dec/a3.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2720 --blob .tmp/t256/dec/a3.decoded.bin
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 236
python tools/check_stub_region.py --target 0x605F2720 --caller 0x604F8F4E --need 58
python tools/second_verify.py build/HSL_A3.BIN \
    --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_A3.allow.json --json
python tools/model_gate.py --pkg build/HSL_A3.BIN
```

未写卡、未刷机；生成器与台架都在 `.tmp/t256/`，仓库只新增 `build/HSL_A3.*` 与本文。
