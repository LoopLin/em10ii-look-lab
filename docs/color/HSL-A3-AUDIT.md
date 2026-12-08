# HSL-A3 复审：边界、两帧脉冲与时序

审计对象：`build/HSL_A3.BIN`（sha256 `ea1b10ba16c1a8f034e76074cc06909a1ff0509b3ac5a99d0bb09371a40fae3a`）、`docs/color/HSL-A3.md`、`docs/color/HSL-A3-TIMING.md`、`build/HSL_A3.allow.json`、`build/HSL_A3.model.json`、`.tmp/t256/sim_hsl_a3.py`。

结论：**FAIL / needs_revision**。A3 的静态门、哈希和大部分 libsim 用例通过，但 F1 守卫仍有一次可复现的越界放行，F2 P02C 标记落在已验证的 96 B UserComment 窗口之外，F3 的 `seq` 仍是两次独立 `em10_run` 而不是同一进程两帧，F4 的 PHASE=1 在 out 永久非法时可能永久卡住。未写卡、未刷机、未改 BIN。

## 0. 结论表

| ID | 级别 | 结论 | 上卡影响 |
|---|---|---|---|
| F1 | blocker | `out=0xFFFFFF00` 通过 `out>=0x60000000` 与 `out+0x1460<=0x64000000`（32 位 `add` 回绕），A 被调用并写低地址，libsim `memory_fault address=0x1A4 pc=0x604B929D` | 守卫承诺的“不越过孔径”不成立，不能上卡 |
| F2 | high | P02C 写点 `0x61894D10` 不在已验证的 96 B UserComment 窗口 `0x61894CA4..0x61894D03`；按 UC 基址 `0x61894C88` 是 `UC+0x88`，不是文档写的 `+0x6C`（`+0x6C=0x61894CF4`） | 可能改到相邻 EXIF 字段；未证可写 |
| F3 | high | `seq` 是两次独立 `em10_run`（`sim_hsl_a3.py:178/185`），靠 poke 字节衔接；文件自己承认“不是同一进程” | 不能作为 F2 同进程证据 |
| F4 | high | `clear_oob` 在 `out=0x63FFFF00` 时保持 `PHASE=1`；若 out 永久非法，PHASE 永久为 1，后续 APP1 再 arm 也不会再 publish | 一次异常可能永久停发，非“下一帧重试” |
| F5 | high | H1 与 APP1 是不同任务；t257 判定 APP1 后下一次 H1 更可能是 LV 帧，不是下一张 JPEG；两帧脉冲在丢帧时可能先清 gate 再跑 consumer | “只让一帧 JPEG 走发布”无证据，时序仍不闭合 |
| F6 | medium | 共享岛 `0x605F2600` 与 P02B/P02B_W 等包重叠；`HSL_A3.allow.json` 只有本包 4 段，没有互斥检查；报告 §6.5 只列出未处理 | 单包可过，组合包会互相覆盖 |
| F7 | low | `CNT` 实际按字节回绕（255→0），文档写“饱和”；allow 实际 4 段，任务书写 5 段；P02C 偏移文档算术错误 | 不影响当前门，但需订正 |

## 1. 独立证据

### 1.1 包与门禁（只记录）

- `sha256sum build/HSL_A3.BIN` = `ea1b10ba16c1a8f034e76074cc06909a1ff0509b3ac5a99d0bb09371a40fae3a`，与报告一致。
- `audit_beta_pack` `[OK ]`，len 69,599,232，m0 未动。
- `patch_check --run` `[ALL PASS]`；两条 `--jump` `[PASS]`。
- `check_stub_region` H1 236 B / APP1 58 B 均 `STUB_OK`（余量 457,216 / 456,928 B）。
- `second_verify` `PASS`，block 0，warn 0，diff 24 段 / 282 B，tone 槽无改动。
- `model_gate` `MODEL_OK` 5 预测 / 6 可读出。
- `python .tmp/t256/sim_hsl_a3.py` => `checks 50 fails 0`。

### 1.2 H1 桩反汇编（关键边界）

`0x605F2600..0x605F26EC` 实际指令：

```
605F2609  mov 0x605F2A81,a1      ; PHASE
605F260F  movbu (a1),d0
605F2611  cmp 0x1,d0
605F2613  beq 0x605F2689          ; PHASE==1 -> clear 分支
...
605F2624  mov (12,a2),a1         ; a1 = *(P+0xC) = out
605F2627  cmp 0x0,a1
605F262B  jmp fail               ; out==0
605F262E  mov a1,d0
605F2630  and 0x3,d0
605F2635  beq 0x605F263A
605F2637  jmp fail               ; unaligned
605F263A  mov 0x60000000,d2
605F2640  cmp d2,a1
605F2642  bcc 0x605F2647
605F2644  jmp fail               ; out < 0x60000000
605F2647  mov a1,d0
605F2649  add 0x1460,d0          ; 32 位加法，无 carry 检查
605F264D  mov 0x64000000,d2
605F2653  cmp d2,d0
605F2654  bcs 0x605F265A
605F2656  beq 0x605F265A
605F2658  bra fail               ; d0 > 0x64000000
605F265A  mov 0x605F0798,a0
605F2660  mov 0x7df,d0
605F2663  call 0x604B922D,[d2,d3,a2,a3],0x50
```

`0x63FFFF00` 确实被挡住：`+0x1460 = 0x64001360 > 0x64000000`，走 fail；libsim `guard_upper` 也通过（mask 保持 0xA5A5A5A5，PHASE/ARMED 不动，无 fault）。`0x61E05001` 被 4 B 对齐挡住，`out=0` 被 null 门挡住。

**但 0xFFFFFF00 会回绕**：`out=0xFFFFFF00` 通过 `out>=0x60000000`；`add 0x1460` 得 `0x00001360`，`bcs/beq` 都通过；随后 A 被调用，第一次写 `out+0x2A4 = 0x000001A4`，libsim：

```
x_guard_ffffff00 status=memory_fault
fault={"kind":1,"pc":"0x604B929D","address":"0x1A4","size":4}
mask@OUT=0xa5a5a5a5 phase=0x00 armed=0x31 d0=0x1b0
```

`0xFFFFEBA0` 同样通过（`+0x1460` 回绕到 0），fault 在 `0xFFFFEE44`。这不是“理论边界”，是 A3 桩在 libsim 中真实进入 A 并写越界。**守卫需要检查 `add` 的 carry，或直接比较 `out <= 0x63FFEBA0` / 使用 64 位上界，不能只比较 32 位回绕后的和。**

A 的最大写范围按反汇编是 `out+0x2A4..0x3C3`、`out+0x3C4`、`out+0x1434..0x1458`，最大 `out+0x145C`；正常上界 `out+0x1460<=0x64000000` 对 `0x63FFFF00` 是保守且正确的，但被上述回绕绕过。

### 1.3 P02C 写点

APP1 桩实际指令：

```
605F2725  mov 0x61894d10,a1
605F272B  mov 0x43323050,d0      ; "P02C" 小端
605F2731  mov d0,(a1)
```

`0x61894D10` 是 `0x61894CA4 + 0x6C`。问题在于 `0x61894CA4` 是 96 B 文本窗口的起点，不是 UserComment 字段基址：

- `docs/color/HSL-INJECTION-SEMANTICS.md:30`：UserComment 基址 `0x61894C88`，`0x61894CA4 = UC+0x1C`。
- 同一文窗口按 96 B 使用：`0x61894CA4..0x61894D03`（`HSL-A-V3.1.md:117`、`HSL-A9-CLOSE-DESIGN.md:108-116`）。
- 因此 `0x61894D10` = `UC+0x88`，**比 96 B 窗口末尾 `0x4D03` 超出 0xD 字节**；`UC+0x6C` 应是 `0x61894CF4`。
- `docs/color/HSL-A3.md:38` 写“`0x61894D10`（EXIF UserComment+0x6C）”是把 `0x4CA4` 当成了 UC 基址，和 `HSL-INJECTION-SEMANTICS.md` 的基址不一致；`HSL-A3.md:113` 自己也把该写点列为未证。
- 前例：`docs/color/HSL-A11D-RUNTIME-DIFF.md:204` 明确写“不能证明 APP1 桩那 8 B（`0x61894CA4+108..115`）在真机上安全”；`+108=0x6C`，正是 A3 的 `0x4D10`。A3 重复了同一未证写点。

libsim 的 `app1_mark` 之所以通过，是因为台架把 `0x61894C80:0x100` 整段映射成 `--rw-any`；这只证明“能写”，不证明该 4 B 属于 UserComment 可写范围。**应改到 `0x61894CF4`（UC+0x6C），或给出 UserComment 字段长度/边界证据；当前不能上卡。**

### 1.4 两帧脉冲与同进程

`seq` 两例在 `.tmp/t256/sim_hsl_a3.py:178` 与 `:185` 各调用一次 `run()`；`run()` 在 `:42-58` 每次都 `subprocess.run([... em10_run.py ...])`。因此：

- 不是同一进程两帧；
- 第二帧的 `ARMED=0x00/PHASE=0x01` 和 `mask1` 是 Python 侧显式 poke 的，不是第一帧 CPU 状态的延续；
- 文件 `HSL-A3.md:85-86` 已明确承认“两次独立 `em10_run`、靠字节状态衔接，不是同一进程”，`HSL-A3.md:113` 也把真机同帧顺序列为未证。

这满足“诚实降级”，但不满足任务要求的“同一进程两帧”；不能把 `seq` 当作 F2 的同进程证据。要上卡，至少需要一个 `E.run_engine` 内连续跑两帧的台架，或在报告里把 E2 降为“单帧状态机 + 跨进程状态拼接”。

另外，t257 已给出：H1 在帧管线，APP1 在 JPEG 记录子系统，两条链不交叉；APP1 后下一次 H1 **更可能是 LV 帧**，不是下一张照片。A3 文档 §1 的“只让一帧的 JPEG 走发布路径”没有证据；`seq` 只证明 H1 的 PHASE 状态机，不证明发布落在 JPEG/下一张上。最坏时间线（t257 §3）：F1 的 consumer 被推迟时，F2 的 H1 先清 gate，consumer 读到 mask=0，HSL 静默失效；A3 没有覆盖这一例。

### 1.5 PHASE 永久卡住

`clear_oob` 只证明 `out=0x63FFFF00` 时不清、PHASE 保持 1。若 out 持续非法（例如帧对象未初始化、地址越界、P+0xC 长期为空），H1 每次进入 PHASE=1 分支都在同一守卫处跳回，`PHASE` 永远为 1；APP1 再写 `ARMED=0x31` 也不会被 PHASE=0 分支消费。结果不是“下一帧再试”，而是**永久停发**，直到重启或手工清 PHASE。文档 §6.2 的“不永久丢脉冲”只对“下一帧 out 变合法”成立，未覆盖永久非法。需要超时/重试上限，或在新 APP1 时允许把 PHASE 复位（同时给出旧 gate 的安全处理）。

### 1.6 共享岛与 allow

- `build/HSL_A3.allow.json` 实际 4 段：`hook_h1`、`hook_app1`、`stub_h1`、`stub_app1`；没有数据段 `0x605F2A80..2A83`（运行时写，构建 diff 不体现）。
- `stub_h1` 的 `0x605F2600..26EC` 与 P02B/P02B_W 的 `0x605F2610..` 包重叠；`HSL-A3.md:110-111` 已列出“F4 未处理、与其它 allow 包组合时会互相覆盖”，但没有机器互斥检查，allow 只声明本包。
- 报告“列出”了这一点，但没有解决；组合包时仍会覆盖。**F6 medium，不是单包 blocker，但上卡前应加互斥检查/声明。**

### 1.7 通过项

- 钩字节、恢复点、H1 236 B / APP1 58 B、A 调用一次、`out+0x2A4`/十指针/288 B 未在桩内手写（A 才写），table 未被写；`ctx+0x2A4` 未被写（sim 断言）。
- `out=0x63FFFF00`、`0x61E05001`、`0` 三例均跳过 A，mask 不变，无 fault。
- `pulse_publish` 的 mask 0x07DF、十指针落在 `0x605F0798..0x605F136C`、SEEN/PHASE/ARMED、stock 重放均通过。
- `pulse_clear` 的 mask 清 0、bit16 清 0、其它位保留、PHASE=0 通过。
- 静态门全部通过；未发现死循环；首帧正常（模拟）。

## 2. 必须修

1. **F1**：在 `add 0x1460,d0` 后检查 carry（或改成 `out <= 0x63FFEBA0` 的单次无符号比较），并补 `out=0xFFFFFF00`/`0xFFFFEBA0` 两例；当前 libsim 会进入 A 并 fault。
2. **F2**：P02C 改到 `0x61894CF4`，或补 UserComment 字段长度证明；`HSL-A3.md:38` 的 `+0x6C` 与 `0x4D10` 算术必须订正。
3. **F3**：补同一 `E.run_engine` 两帧；否则把 E2 明确降级为“跨进程状态拼接”，不能作为 F2 同进程证据。
4. **F4**：PHASE 永久非法时要有复位/超时；不能只说“下一帧再试”。
5. **F5**：把“H1 发布的是 LV 帧还是下一张”写成未证/推理；清 gate 放 consumer 之后或加 ack，不能把最坏时间线留成静默失效。
6. **F6**：allow 互斥检查/声明；至少把 P02B/P02B_W 的冲突写成机器可检。
7. **F7**：CNT 饱和或回绕的文档订正；allow 段数 4 vs 任务 5；P02C 偏移。

## 3. 复现命令

```bash
sha256sum build/HSL_A3.BIN
python .tmp/t256/sim_hsl_a3.py
python tools/audit_beta_pack.py build/HSL_A3.BIN
python tools/patch_check.py --run build/HSL_A3.BIN .tmp/t256/hsl_a3_check.json
python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t256/dec/a3.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2720 --blob .tmp/t256/dec/a3.decoded.bin
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 236
python tools/check_stub_region.py --target 0x605F2720 --caller 0x604F8F4E --need 58
python tools/second_verify.py build/HSL_A3.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_A3.allow.json --json
python tools/model_gate.py --pkg build/HSL_A3.BIN
```

## 4. 不能证明什么

- 不能证明真机 out 缓冲长度；`0x64000000` 只是孔径，不是分配上界。
- 不能证明 `0x61894D10` 属于 UserComment；96 B 窗口只到 `0x4D03`。
- 不能证明 APP1 后第一次 H1 是下一张照片；t257 的推理更偏向 LV。
- 不能证明两帧脉冲在丢帧/背压下不会把 gate 清在 consumer 之前。
- 不能证明 PHASE 永久非法时可恢复；当前设计没有复位路径。

结论仍是 **FAIL / needs_revision**；未写卡、未刷机、未改 BIN。E3 真机未做。
