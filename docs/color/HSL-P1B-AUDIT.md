# HSL P1b 链式探针：独立门禁裁决与实现审计

> **t134 复审（2026-11-25）**：当前对象已更新为 `f9c8545c…54de`（F1 修复版），结论 **PASS_WITH_FINDINGS**，见 §10；§0–§9 的 FAIL 仅对旧包 `f05a0955…` 有效。
> **t136 复审（2026-11-25）**：model/doc 已同步到 `f9c8545c` 语义，F4/F5/F6 关闭；新发现 F9（low，10/12 预测计数）。结论 **PASS_WITH_FINDINGS**，见 §11。

- 审核对象：`build/HSL_P1B.BIN`（69,599,232 B，sha256 `f05a0955bde06909162b6b31d4fa7aba144c573cefb29e01394068e4641973e4`，mtime 2026-11-25 18:47）
- 模型：`build/HSL_P1B.model.json`（4,753 B，sha256 `bfe970be4efbf99ed24e7e2b8578ecd38da65c8fd3bd6b07a8aa72e555d4d4ff`）
- 设计：`docs/color/HSL-P1B-PROBE.md`（t128）；构建：`tools/build_hsl_p1b.py`；笔记：`.tmp/hsl_p1b/BUILD-NOTES.md`
- 证据等级：钩点/原始字节/反汇编 = 静态已证；桩体逻辑 = 静态已证（逐字节+反汇编）；门禁 = 实跑；libsim = 模拟；真机 = 无
- 范围：只读审核；未写卡、未刷机、未改 `build/` 包；本次只新增本报告并追加 `docs/WORK-LAW.md` §9.2.1 判据。

## §0 结论（先看这里）

**FAIL / 不可进入上机或下一步构建。** 根因不是 `--reach` 红灯，而是两处实现没有按 t127 的五条修正落地：

1. **F1（blocking，high）**：`call ...,[],0x4` 的返回地址写在调用方 `SP+0`，但 11 个入口仍把第一个待保存寄存器放在 `(0,SP)`，并在调用后从 `(0,SP)` 恢复。H9 恢复出的 `d1` 被直接用于重放 `add d1,a1`；H2–H5 恢复出的 `d2` 是返回地址而不是原值。这不是“门禁口径”问题，是桩会改坏调用者状态的问题。
2. **F2（medium）**：t127 要求记录 `d3` 页标记，但 H4/H5 的 `v3` 与 H6/H7 的 `v3` 都是 `clr d3`，全桩没有写入任何 `d3` 位；模型与 Q6 却要拿 `ST` 与 `d3` 对照，当前只能靠“哪个钩点命中”区分 A/B，不能回答“d3 的 bit3/bit16 是什么”。
3. `--reach` 的 2/11 是条件钩点的结构性假阴性；**模拟器专用探针判据**可以用 `--jump 11/11 + 6 B 窗口 0 个 32 位引用 + libsim 3/3` 替代，但该替代**只适用于模拟器专用包**，生产五门不放松。判据已写入 `docs/WORK-LAW.md` §9.2.1。
4. 其余机械项通过：11 钩 insets 11/11、`--jump` 11/11、模型/审计/桩区门通过、6 B 窗口 32 位引用 0、libsim 3/3、代码 1006 B/数据 272 B。

因此：**门禁裁决本身成立（§9.2.1 可接受），但本包因 F1 不能上机；F1 修复并重构建后需重新跑本报告 §3 的全部检查。**

## §1 审核方法与独立复跑

- 从 `build/HSL_P1B.BIN` 解出 payload（`tools/oly_container.py`，base `0x60021020`），与 stock `analysis/00_0100_40300020.decoded.bin` 逐字节比较。
- 11 个钩点的原字节、`dc rel32` 目标、返回点逐条核对；不引用构建器的 `check_orig()` 作为唯一证据。
- 独立运行：`model_gate`、`audit_beta_pack`、`check_stub_region`、`patch_check --run`、`patch_check --jump`（11 条）、`verify_hsl_p1b_sim.py`。
- 扫描全镜像 4 字节小端值落在 H6/H7 的 6 B 窗口内的次数（起始地址与窗口内任意地址两种口径）。
- 逐条反汇编入口（`.tmp/hsl_p1b/e_H*.dis`）核对 t127 五条修正；对照 `BUILD-NOTES.md` 和设计文档，找实现/文档偏差。

复跑输出（本机，2026-11-25）：

```text
sha256sum build/HSL_P1B.BIN
f05a0955bde06909162b6b31d4fa7aba144c573cefb29e01394068e4641973e4

python tools/model_gate.py --pkg build/HSL_P1B.BIN      # MODEL_OK 10/7, rc=0
python tools/model_gate.py --model build/HSL_P1B.model.json  # MODEL_OK 10/7, rc=0
python tools/audit_beta_pack.py build/HSL_P1B.BIN       # [OK], len=69,599,232, hook=8414, matrix 未改
python tools/check_stub_region.py --target 0x605F2600 --caller 0x60479A2B --need 1006
                                                        # STUB_OK, 段3, 余量 457216 B, rc=0
python tools/patch_check.py --run build/HSL_P1B.BIN .tmp/hsl_p1b/hsl_p1b_check.json
                                                        # inserts 11/11 PASS; reaches 2/11 PASS, rc=1
# --jump 11 条逐条：11/11 PASS, 每条 rc=0
python tools/verify_hsl_p1b_sim.py                       # closed=true, c1/c2/c3=true, rc=0
```

`--run` 的 12 条 FAIL 与 `BUILD-NOTES.md` §6 完全一致：`0x604B9759/764`、`0x604B97A1/AA/B5`、`0x60478A5C/7E`（两组）、`0x60479105`、`0x60479A7F/86/90`。它们都在条件分支之后；`check_reach()` 的线性窗口把“分支目标 > 插入点”一律判为可跳过，因此对“条件命中才记录”的钩点结构性不可满足，不是本次包引入的新绕过。

## §2 t127 五条修正与两条 libsim bug

| # | t127 修正 | 实现证据 | 结论 |
|---|---|---|---|
| 1 | call 帧 +4（给返回地址留槽） | 11 个入口均 `add -fr,sp` 后把第一个寄存器存 `(0,sp)`；`entry_asm` 在 `call REC,[],0x4` 后从 `(0,sp)` 恢复（`tools/build_hsl_p1b.py:339-351`）；H2–H5 的原 call 也从 `(0,sp)` 恢复 `d2` | **未落地（F1）** |
| 2 | mov 基址 | H1 `add a3,a1`；H6/H7 post `mov 0x9e00a400,a0` / `mov 0x9e00cc00,a0`；与设计 §4 一致 | 通过 |
| 3 | HX 高→低 | `HX_ASM` 用 `mov d2,d1; asl 2,d1; ... lsr d1,d0`，从最高 nibble 开始；C 字段用 11 个 1 B 描述项按地址序 | 通过（高位在前是有意） |
| 4 | 节流 `==1` | REC 汇编 `mov (4,a2),d1; and 3,d1; cmp 1,d1`；`BUILD-NOTES.md:43` 写 `==1` | 代码通过；**设计文档 `HSL-P1B-PROBE.md:149` 仍写 `==0`**（F3） |
| 5 | d3 页标记 | H4/H5 `gather ... clr d2; clr d3`；H6/H7 `pre ... clr d3`；模型无 d3 字段；设计 Q6 要 `ST` 与 `d3` 对照 | **未落地（F2）** |

两条 libsim 真 bug：

- HXB 把计数放在 `(0,sp)` 跨 call，被返回地址覆盖；已删除 HXB，C 字段走统一描述表。**修法正确，但只修了“数据槽”，没有修“保存寄存器槽”**（见 F1）。
- CNT++ 原写 `DATA+0`，把魔数 `HQ1B` 改成 `IQ1B`；已改为 `(4,a2)`，节流读同一格。反汇编入口与 REC 均确认；libsim 3/3 通过。

## §3 机械检查（全部独立复跑）

| 项 | 结果 |
|---|---|
| 11 个钩点 insets | 11/11：stock 原字节与 `dc rel32` 目标全部匹配 |
| `--jump` | 11/11 PASS（`--blob .tmp/hsl_p1b/HSL_P1B.decoded.bin`，不是容器 BIN） |
| 6 B 窗口 32 位引用 | H6 `0x60478A6C..72`：起始 0 / 窗口内任意 0；H7 `0x60478A8E..94`：0 / 0 |
| 代码/数据 | 代码 1006 B（0x605F2610..0x605F29FE，预算 1008 B）；数据 272 B（0x605F2A00..0x605F2B10）；哨兵 `HQ1B` |
| 模型门 | MODEL_OK，10 条预测 / 可读出 7 条 |
| 审计门 | [OK]，len/hook/matrix 未改 |
| 桩区门 | STUB_OK，段 3，余量 457216 B |
| libsim | 3/3，`closed=true`，C1/C2/C3 全过 |

**边界**：libsim 只覆盖 C1/C2/C3，H2–H5 必须真调固件函数（0x604B922D / 0x604B93D8 / 0x604790A2），H8/H9 也未在 3 例里执行；因此 F1 不会被 libsim 3/3 发现。`--run` 的 reaches 结果必须原样报告，不能写成“七门全过”。

## §4 F1（blocking）：call 返回地址覆盖保存槽

### 证据

`entry_asm` 的固定顺序（`tools/build_hsl_p1b.py:337-353`）：

```text
add -fr,sp
mov d1,(0,sp)        # 或 d2/d3...
...
call REC,[],0x4
mov (0,sp),d1        # 恢复
...
```

`BUILD-NOTES.md:49-52` 实测：`call ...,[],0x4` 的返回地址写在调用方 `SP+0`。因此 `(0,sp)` 在调用期间不是保存值，而是返回地址。

反汇编实例：

- H9 `e_H9.dis`：`add -8,sp; mov d1,(sp); ...; call REC,[],4; mov (sp),d1; ...; mov 0x3c4,a1; add d1,a1; jmp 0x60479123`。恢复出的 `d1` 是返回地址，随后被用于 `add d1,a1`，重放的不是原 `d1`。
- H2 `e_H2.dis`：`add -12,sp; mov d2,(sp); mov d3,(4,sp); call 0x604B922D,[d2,d3,a2,a3],0x50; ...; mov (sp),d2; ...; ret`。恢复出的 `d2` 是原 call 的返回地址，不是调用者原 `d2`。
- H4/H5 同样从 `(sp)` 恢复 `d2`；H8 从 `(sp)` 恢复 `d1` 并返回给调用者；H1/H6/H7 也恢复 `(0,sp)` 的 `d1`。

### 影响

- H9 的重放直接使用被破坏的 `d1`，会把 `src+0x3C4` 算成 `0x3C4 + 返回地址`，是确定性错误（不是概率性）。
- H2–H5 把调用者 `d2` 改成返回地址；即使本帧后续不立即使用，也会在调用者后续逻辑中表现为状态破坏。
- 这不是“探针只读、不改图像”能豁免的：它改的是执行状态，可能导致死机/跑飞，属于 blocking。

### 最小修复

把每个入口的保存区整体下移 4 B，并为 call 预留 `(0,sp)`：

```text
add -(fr+4),sp
# 保存从 (4,sp) 开始
call REC,[],0x4
# 从 (4,sp) 恢复
add (fr+4),sp
```

或把 `call REC` 改为不写 `(0,sp)` 的调用形态（若工具链支持），但必须逐入口验证 H2–H5 的原 call 也不会覆盖保存槽。修复后重跑 §3 全部检查，尤其 H9/H2 的入口反汇编和 libsim 的 H9 合成入口。

## §5 F2（medium）：d3 页标记没有记录

- 设计 Q6（`HSL-P1B-PROBE.md:35`）要求 `ST=9E001800/9E005800` 与 `d3` 位一致；模型 `HSL_P1B.model.json` 的观测项没有 d3。
- H4/H5 的 `gather` 是 `mov d0,(12,sp); mov (8,sp),d1; clr d2; clr d3`；H6/H7 的 `pre` 末尾也是 `clr d3`。全桩没有把 `d3` 的 bit3/bit16 写进任何槽或 EXIF 字段。
- 结果：可以靠“H4 还是 H5 命中”判断本帧走 A 页还是 B 页，也可以靠 C 字段的 c4/c5/c6/c7 计数判断；但**不能回答“d3 的 bit3/bit16 是什么”**，也不能验证“ST 与 d3 一致”。这不是致命（页面身份仍可从命中点推出），但 t127 的修正没有完成。
- 最小修复：在 H4/H5 入口把 `d3` 原始值存入 v3（或单独 1 B 字段），在 EXIF A 行加 `D3=`；若空间不足，删掉“ST 与 d3 一致”这条预测，改为“页面身份由 H4/H5 命中点判定”，不要保留无法观测的 Q6。

## §6 F3–F6（非 blocking）

- **F3（low）**：设计文档 `HSL-P1B-PROBE.md:149` 写节流 `(CNT & 3) == 0`，实现是 `==1`（首帧就写）。哪个是最终意图需作者统一；当前实现与 `BUILD-NOTES.md` 一致，文档未同步。
- **F4（low）**：`HSL_P1B.model.json` 的 `notes` 仍写“代码预算 972 B / 数据 252 B”“20 B 槽”，实际是 1006 B / 272 B、16 B 槽；`tolerance` 被改为数字 `0`，`>=1`/“二者之一”只留在 `tolerance_note`，机器门无法再表达原比较语义。属格式修复的后遗症，不影响本次门禁，但应更新模型说明。
- **F5（info）**：`--run` reaches 2/11、`--jump` 11/11、libsim 3/3 是三个不同层；报告和后续任务不要把 `--run` 的插入 PASS 写成“所有门通过”。
- **F6（info）**：H2–H5/H8/H9 没有 libsim 覆盖，F1 只能靠反汇编发现；后续应至少给 H9 做一个合成入口测试（不改包，用现有 harness）。

## §7 模拟器专用探针门禁判据（已写入 WORK-LAW §9.2.1）

适用：只构建、只进 om-emu/libsim、不写 SD、不刷机的包，且在构建笔记/报告中明确标注“模拟器专用”。

替代判据（同时满足）：

1. `patch_check --jump` 对全部钩点 PASS（喂解码后的 payload，不是容器 BIN）。
2. 全镜像 32 位小端引用扫描：所有 6 B 条件窗口内 0 个引用（起始地址与窗口内任意地址两种口径都 0），且窗口内无函数入口。
3. libsim 冒烟通过（`closed=true`，声明的用例全过）。
4. 11 钩 insets/原字节 11/11；钩点目标在代码段内。
5. `model_gate`、`audit_beta_pack`、`check_stub_region` 通过。

不适用/不放宽：

- 生产卡包仍须五门全过，包括 `patch_check --reach`；模拟器判据不能写进 `flash.py`/`flash_gate.py`。
- `--reach` 的 FAIL 必须原样写进报告和任务结果；不能用 `--jump` 的 PASS 抹掉。
- 任何替代判据都要有 captain/用户裁决记录；执行者不得自行豁免。
- 本判据不豁免 F1/F2 这类实现缺陷；本包仍然 FAIL。

## §8 复现

```bash
# 1. 拆 payload（只读）
python tools/oly_container.py build/HSL_P1B.BIN --out .tmp/hsl_p1b/dec --code-base 0x60021020

# 2. 五门
python tools/model_gate.py --pkg build/HSL_P1B.BIN
python tools/audit_beta_pack.py build/HSL_P1B.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x60479A2B --need 1006
python tools/patch_check.py --run build/HSL_P1B.BIN .tmp/hsl_p1b/hsl_p1b_check.json

# 3. 11 条 jump + libsim
for p in "0x604B9754 0x605F2610" ...; do set -- $p; \
  python tools/patch_check.py --jump $1 $2 --blob .tmp/hsl_p1b/HSL_P1B.decoded.bin; done
python tools/verify_hsl_p1b_sim.py
```

## §9 证据边界与未做项

- 本报告没有真机证据；HSL P1B 是模拟器专用包，未写卡/未刷机。
- 没有重构建 F1 修复版；F1 是静态反汇编结论，不是运行崩溃复现。H9 的合成入口测试留待修复后做。
- 没有做 H2–H5 的 libsim 入口（需真调固件函数，当前 harness 只做字节/jump）——这正是 F1 未被 3/3 发现的原因。
- 没有验证 `PH/PL` 的 ISP 语义；这属于 P1B 设计预期，不是本报告的验收项。
- 没有修改 `build/`、`stock/`、`tools/flash.py`；没有改 t129 的包。

## §10 t134 复审：F1/F2 修复包（f9c8545c）

- 复审对象：`build/HSL_P1B.BIN`，69,599,232 B，sha256 `f9c8545cdd209db5911186b82e5e3f7c642563f60bcba905e3ed1aaa7d1154de`（mtime 2026-11-25 19:02）。
- 模型：`build/HSL_P1B.model.json`，4,753 B，sha256 `bfe970be4efbf99ed24e7e2b8578ecd38da65c8fd3bd6b07a8aa72e555d4d4ff`（未变）。
- 结论：**PASS_WITH_FINDINGS**（可进入“模拟器专用探针”使用；不是上卡包）。F1 已修；F2 的 d3 已记录，但 `M` 的语义偏离和 model/design 未同步必须在使用前处理。旧包 `f05a0955…` 的 FAIL 仍保留在 §0–§9，本节只对 `f9c8545c…` 生效。

### §10.1 F1（t132 blocking）已修

11 个入口全部把保存槽从 `(0,SP)` 移到 `(4,SP)` 起；`call REC,[],0x4` 只会覆盖 `(0,SP)`，不再踩保存寄存器：

| 入口 | frame | saves | 说明 |
|---|---:|---|---|
| H1 0x605F2610 | 16 | d1@4,d2@8,d3@12 | 无固件 call |
| H2 0x605F263B | 16 | d2@4,d3@8；d0@12 | 重放 0x604B922D,[...],0x50；restore d2/d3 |
| H3 0x605F2667 | 20 | d2@4,d3@8；d0@12,d1@16 | 重放 0x604B93D8,[...],0x78 |
| H4 0x605F2696 | 20 | d2@4,d3@8,a0@12；d0@16 | 重放 0x604790A2,[...],0x18 |
| H5 0x605F26C4 | 20 | d2@4,d3@8,a0@12；d0@16 | 重放 0x604790A2,[...],0x18 |
| H6 0x605F26F2 | 16 | d1@4,d2@8,d3@12 | 6 B 窗口 |
| H7 0x605F2731 | 16 | d1@4,d2@8,d3@12 | 6 B 窗口 |
| H8 0x605F2770 | 12 | d1@4,d3@8 | setlb 在重放末尾 |
| H9 0x605F2794 | 12 | d1@4,d2@8 | restore d1 后再 add d1,a1 |
| HA 0x605F27BD | 16 | d0@4,d1@8,d3@12 | 读 (32,SP) 属原帧，允许 |
| HB 0x605F27E8 | 16 | d0@4,d2@8,d3@12 | bra 重放为 jmp |

独立反汇编核对：H9 的 `mov (4,SP),d1` 恢复原值后才 `add d1,a1`；H2/H3/H4/H5 的 d2/d3 restore 均来自 4/8 槽，不是返回地址。`check_frames()` 的 11 条断言与上表一致；libsim 14/14（r1,r6–rB,s2–s5,c1–c3）全过，`closed=true`。

### §10.2 F2（t132 medium）已记录 d3，但 M 语义偏离

- H4/H5 的 gather 已改为 `mov (8,SP),d3`（保存的原始 d3），A 行 `M=<v2>,<v3>` 的 M2 现在确实是 H4/H5 钩点处的 d3 路由位（bit3/bit16）；M1 恒为 0。
- 这与模型/设计中的 `M=mask,out` **不一致**：实际 `M=0,d3`，publisher A 的 `mask/out` 参数没有被记录；模型的 falsifier F2“MA≠0 但 GM=0”因此**不可判定**（MA 已不存在）。
- 主问题仍可由 `c2/c3/GM/GU/PH` 回答：`c2=0 ∧ PH=0` 判不发布；`c2>0 ∧ GM=0 ∧ PH≠0` 判半套；`PH≠0 ∧ GU≠0` 判上传后。M1 不应被当作 mask 读。
- 建议：在第一次用 P1B 数据下结论前，把 model 的 A 行/observables/falsifier 改成“M=0,d3”，删除依赖 MA 的 F2，或另找 1 B 记录 MA；代码区 1008/1008 已满，后者需先腾字节。

### §10.3 机械门禁（独立复跑）

| 检查 | 结果 |
|---|---|
| `sha256sum build/HSL_P1B.BIN` | `f9c8545c…54de`，与 t133 一致 |
| `model_gate --pkg` / `--model` | MODEL_OK，10 预测/7 可读出，rc=0 |
| `audit_beta_pack` | `[OK]`，len=69,599,232，hook=8414，matrix 未改，rc=0 |
| `check_stub_region --need 1008` | STUB_OK，段 3，余量 457,216 B，rc=0 |
| `patch_check --run`（inserts） | 11/11 PASS |
| `patch_check --run`（reaches） | 2 PASS / 13 FAIL，rc=1；条件钩点结构性假阴性，按 §9.2.1 记录，不抹掉 |
| `patch_check --jump`（11 条） | 11/11 PASS，rc=0 |
| 6 B 窗口 32 位引用（H6/H7，对齐+非对齐） | 0 / 0 |
| 11 钩原字节/insets | 11/11 与设计一致；`dc rel32` 目标全部命中 |
| `verify_hsl_p1b_sim.py` | 14/14，`closed=true`，rc=0 |
| 代码/数据 | 1008/1008（0x605F2610..0x605F2A00），数据 272 B；魔数 `HQ1B` 保留 |
| P40b/写卡 | P40b 未涉及；未写卡/未刷机 |

### §10.4 发现（非 blocking，但需修文档/模型）

| ID | 级别 | 问题 | 最小修复 |
|---|---|---|---|
| F4 | medium | `build/HSL_P1B.model.json` 未同步：仍写 `M=mask,out`、20 B 槽、代码 972/数据 252、“未构建 BIN”；prediction/observables/falsifier 无 d3，F2 依赖 MA | 更新 model 的 A 行/observables/falsifier/notes；或明确“M1 不可用，只看 M2=d3” |
| F5 | low | `docs/color/HSL-P1B-PROBE.md` 仍写预算 972/252、20 B 槽、节流 `(CNT&3)==0`；实现是 1008/272、16 B 槽、`==1` | 设计文档同步；或标注“设计稿 vs 实现偏离” |
| F6 | low | `BUILD-NOTES.md` 的 model 段落仍称“格式修复、语义不变”，容易让人误以为 M 仍是 mask,out | 在 BUILD-NOTES 明确“M 语义已变，model 待更新” |
| F7 | info | libsim 的 H2–H5 用 `ret [],N` 桩替代真实固件调用；14/14 证明栈/保存槽，不证明真实 consumer 行为 | 保持边界说明；真机/链式包再补 |
| F8 | info | 代码 1008/1008 打满，后续任何修复都需先腾字节（H6/H7 合并或 2 B 描述项） | 记录预算，不在本包改 |

### §10.5 复审结论

- F1：**closed**；F2：**mechanically closed**（d3 已记录），但 M1 语义损失 + model 未同步 → **PASS_WITH_FINDINGS**，使用前必须按 §10.4 F4 更新模型/口径。
- 不把本包称为“上卡包”；它是模拟器专用探针，门禁替代判据按 `docs/WORK-LAW.md` §9.2.1。
- 旧 `f05a0955…` 的 FAIL 与本次无关；不要用本节覆盖旧记录。

## §11 t136 复审：model/doc 同步到 f9c8545c

- 复审对象：`build/HSL_P1B.model.json`，5,799 B，sha256 `bd0cdbab1b2cef9f47d965f00789c98a9125b433a3617f6ed658d856051f3e4a`（mtime 2026-11-25 19:12）；`docs/color/HSL-P1B-PROBE.md` 203 行；`.tmp/hsl_p1b/BUILD-NOTES.md` 7,878 B。
- 结论：**PASS_WITH_FINDINGS**。F4/F5/F6 关闭；新发现 F9（low，预测计数 10 vs 12）。未写卡/未刷机/未改 build 包。

### §11.1 F4（t134 medium）关闭

- model 的 `model`/`prediction`/`observables`/`falsifier`/`notes` 已改为实际语义：代码 1008/1008、数据 272 B、槽 16 B、节流 `(CNT&3)==1`、A 行 `M1=0/M2=d3`、publisher A 的 `mask/out` 未记录、F2 改用 `c2+PH+c6/c7` 而非 MA；`notes` 明确“已构建 build/HSL_P1B.BIN，sha f9c8545c…”，不再写“未构建”。
- 扫描确认 model 无 `mask,out`、`20 B`、`972`、`252`、`未构建` 字样；`model_gate --model` 为 `MODEL_OK`，12 条 prediction / 7 可读出。
- `python .tmp/t135/verify.py`：62 PASS / 0 FAIL，rc=0；其中“model 12 predictions”“M1=0/M2=d3”“no stale 972/252/mask,out”均 PASS。

### §11.2 F5（t134 low）关闭；F9（新，low）预测计数残留

- 设计文档已把 `M1=0/M2=d3`、`M=mask,out 未记录`、节流 `==1`、16 B 槽/1008/272 写入正文；Q6 明确用 `ST` 与 `M2`（bit3/bit16）自洽判定，可判。
- **F9（low，新发现）**：`docs/color/HSL-P1B-PROBE.md:168` 的 model_gate 行仍写“10 预测 / 7 可读出”，§9 预测表也只有 10 行（X/c2/c3/GM/GU/M1/M2/ST/PH/PL），没有列出 model 中新增的 `F`（F00D）与 `O`（按帧记录、无预测）。实际 `model_gate` 输出为 12 预测。语义不受影响，但计数/表格未完全同步；建议把 §9 表补 F/O 或把该行改为“12 预测（其中 O 不预测）/ 7 可读出”。
- 除此之外未发现 F5 旧表述（972/252/20 B/==0/mask,out）留在正文。

### §11.3 F6（t134 low）关闭

- `.tmp/hsl_p1b/BUILD-NOTES.md` 新增“M 语义已变（重要，覆盖旧说法）”段（约 §106 起），明确 `M1=0/M2=d3`、publisher A 的 mask/out 未记录、model/设计已在 t135 同步；不再把 model 改动说成“格式修复、语义不变”。

### §11.4 Q6 与 PH/PL

- Q6 可判：model 有 `M2` 预测（bit3/bit16）、`ST`（9E001800/9E005800），设计 §9 给出 `ST ↔ M2` 对应；`PH/PL` 取最后写入者（H7 优先），A/B 同帧都写时靠 `c6/c7` 计数区分（model notes 与设计 Q5 均写明）。
- 仍未证：`PH≠0` 的 ISP enable 语义、A/B 同帧双写时的页头归属，只能靠 c6/c7 计数推断；这是 t134 §10.4 F7/F8 已记录的边界，不是本次同步缺陷。

### §11.5 复审命令

| 命令 | 结果 |
|---|---|
| `python tools/model_gate.py --model build/HSL_P1B.model.json` | MODEL_OK，12 prediction/7 readable，rc=0 |
| `python tools/model_gate.py --pkg build/HSL_P1B.BIN` | MODEL_OK，12/7，rc=0 |
| `python .tmp/t135/verify.py` | 62 PASS / 0 FAIL，rc=0 |
| 模型 stale 词扫描 | `mask,out`/`20 B`/`972`/`252`/`未构建` 均 0 |
| `wc -l docs/color/HSL-P1B-PROBE.md` | 203 行 |
| `sha256sum build/HSL_P1B.model.json` | `bd0cdbab…3e4a` |

### §11.6 结论

- F4/F5/F6 关闭；F9（low）为“10 预测/10 行表 vs 12 预测”的计数不一致。
- 因此 t136 为 **PASS_WITH_FINDINGS**；该残留不阻塞使用，但下一次改设计文档时应顺手补齐，避免 model_gate 实际 12/7 与文档 10/7 的误读。
- 仍未写卡/未刷机；`build/HSL_P1B.BIN` 仍为 `f9c8545c…54de`，未改。
