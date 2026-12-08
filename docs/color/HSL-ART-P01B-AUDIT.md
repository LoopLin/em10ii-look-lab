# P0.1B（HSL-ART-P01B）独立审计

- 对象：`build/HSL_ARTP01B.BIN`，69,599,232 B，sha256 `54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c`
- 生成：`tools/build_hsl_artp01b.py`；验证：`tools/verify_hsl_artp01b_sim.py`
- 构建报告：`docs/color/HSL-ART-P01B-BUILD.md`；模型：`build/HSL_ARTP01B.model.json`
- 日期：2026-11-26；只读审计，未构建、未写卡、未刷机。

## 0. 结论

**FAIL（验收项 F4 未满足；无运行时阻断缺陷）**

| 项 | 状态 | 判据 |
|---|---|---|
| F1 计数进独立 EXIF 字段、不覆盖 S_CNT/对象表 | ✅ 关闭 | H-CC 只写 `+0x48/+0xFC/+0x100`；写手 `CC=` 读 `+0x48`，`P=` 读 `+0xFC`；`+0x4C/0x50` 无写 |
| F2 H-D net 与 stock 相同的表述 | ✅ 关闭 | 桩重放 stock `call 0x604BA609`；该调用清 `out+0x4C`；文档已改为 net 同 stock |
| F3 H-S filter 门控 | ✅ 关闭 | data `+0x104` 三项白名单循环；未命中不写 ring/ROT，但 S/S_CNT 仍记录 |
| F4 H-S→H-CC 组合 / miss→hit | ❌ **未满足** | 有 `hs_then_hcc`（数据级组合）、`hs_miss`（单次 miss），**没有 miss→hit 序列**；构建报告第 31 行和模型 `audit_response.F4` 的 “miss→hit” 声明不成立 |
| F5 model CC 语义/元数据 | ❌ 未关闭（low） | predictions 已写 CC=count/P=DST；`notes.status` 仍指旧 `HSL_ARTP01.BIN`，`notes.layout` 仍是旧桩地址/大小 |
| 5 钩/窗口/ABI/栈 | ✅ | 见 §3；全部整指令窗口，保存/恢复与帧平衡 |
| sidecar/门禁 | ✅ | 158/158，全部门禁 rc=0；但 sidecar 不含 miss→hit |

无运行时阻断：F1/F2/F3 的代码修复成立，钩点/栈/EXIF 不越界，读侧无 publisher/consumer/fileif/uploader 调用。FAIL 的原因是 **t189 声称的 F4 证据并不存在**，而不是探针会立即破坏相机。按卡预算纪律，补测 miss→hit 并修文档前不建议写卡。

## 1. 对象与证据

| 文件 | sha256/结果 |
|---|---|
| `build/HSL_ARTP01B.BIN` | `54b2069c…cb4c`，mtime 2026-11-26 13:58 |
| `build/HSL_ARTP01B.model.json` | `9b9e3773…`，14 predictions / 6 observables；`build` 字段指向 P0.1B |
| `build/HSL_ARTP01B.allow.json` | `597d8628…`，7 段 |
| `build/HSL_ARTP01B.sim.json` | `8be55cc3…`，closed=true，158 checks / 11 cases |
| `docs/color/HSL-ART-P01B-BUILD.md` | 10,152 B；第 31 行 F4 “新增 miss→hit” 与 §6 用例表不一致 |

## 2. 独立门禁

| 命令 | 结果 |
|---|---|
| `python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN` | MODEL_OK，14/6，rc=0 |
| `python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN` | `[OK]`，hook=8414，m0 原厂，rc=0 |
| `python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json` | ALL PASS，5 insert + 5 reach，rc=0 |
| `python tools/patch_check.py --jump …` ×5 | 5/5 PASS（`--blob` 解出的 payload），rc=0 |
| `python tools/check_stub_region.py …` ×5 | 5/5 STUB_OK，余量 456,656–457,216 B，rc=0 |
| `python tools/second_verify.py build/HSL_ARTP01B.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_ARTP01B.allow.json` | PASS，block=0 warn=0，56 段/833 B 全在白名单，tone 槽无改动 |
| `python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN` | CAPS_OK 5/5（默认 release profile 9/11，未放宽） |
| `python tools/verify_caps.py --pkg hsl_artp01 --bin build/HSL_ARTP01B.BIN` | 旧档 5/5（未被新档改写） |
| `python tools/verify_hsl_artp01b_sim.py` | 158/158，closed=true，sidecar hash 不变 |

补充独立检查：5 个钩子窗口内 32-bit 立即数引用 0；diff 56 段/833 B 全在 allow；H-S/H-D/H-C/H-CC 均 `add -24,sp`/`add 24,sp`，HW `add -32,sp`/`add 32,sp`；无跨帧写。

## 3. 钩子、桩与 ABI

| 钩 | 原字节 | 新字节 | 目标 | 返回 | 桩长 |
|---|---|---|---|---|---|
| H-S `0x604B97F8` | `92 f8 26 04 fa 41 4a 02` | `dc 08 8e 13 00 cb cb cb` | `0x605F2600` | `0x604B9800` | 194 B |
| H-D `0x604BA87B` | `cd 8e fd 00 00` | `dc 55 7e 13 00` | `0x605F26D0` | `0x604BA880` | 88 B |
| H-C `0x604789CF` | `93 f8 2b 08 7e f8 02 04` | `dc 81 9d 17 00 cb cb cb` | `0x605F2750` | `0x604789D7` | 79 B |
| H-CC `0x604790A2` | `f1 d5 f1 d3 43 00` | `dc 2e 97 17 00 cb` | `0x605F27D0` | `0x604790A8` | 55 B |
| HW `0x604F8F4E` | `43 1c f1 d0 fa c0 bc 00` | `dc e2 98 0f 00 cb cb cb` | `0x605F2830` | `0x604F8F56` | 232 B |

- H-S：`a3`=ctx，`a2`=obj；写 S 记录（obj/ctx/filter/flagmode/out/+0x38），`FLAGS.bit0`，`S_CNT +1`；白名单命中才写 6×24 B ring 并推进 `ROT`。
- H-D：`obj`/`out`/`B`/`M`/`D_CNT` 记录后**重放 stock call** `0x604BA609`，不改变 net 行为。
- H-C：记录 list/dirty/frame_out/C_CNT，重放 4 条 stock 指令。
- H-CC：记录 `CC_DST/CC_OUT`，只递增 `CC_CNT`，不碰 `S_CNT`/对象表。
- HW：复制 96 B 模板到 EXIF，按描述表格式化；`CC=`=计数，`P=`=DST 低 32 位；模板 87 字符，字段偏移 n6/S11/D15/O19/F30/B41/M49/C56/X67/CC72/P79，无重叠。

## 4. F1（关闭）

- H-CC：`0x605F27DC add 1`，写 `D_CCCNT(DATA+0x48)`；`CC_DST` 写 `DATA+0xFC`，`CC_OUT` 写 `DATA+0x100`；无 `+0x4C/+0x50` 写。
- 写手：`0x28B7 mov (72,a0),d0` 读 `+0x48`，`0x28BA mov d0,(244,a0)` 写 `D_VCC(+0xF4)`；`CC` 描述符读 `D_VCC`，`P` 描述符读 `D_CCD(+0xFC)`。
- `hs_then_hcc`/`hcc_hit` 断言 `S_CNT=1`、6 槽对象表不变；`w_line` 断言 `CC=0003 P=61E05000`。代码与描述表均独立复核。

## 5. F2（关闭）

H-D 桩尾恢复后 `a0=a2`，重放 stock `call 0x604BA609`；该函数 `mov (12,a0),a0; clr d0; mov d0,(76,a0)`，即清 `out+0x4C`。桩内不另外做“零写”声明，构建报告已改成 “net 与 stock 相同，桩内确实执行一次清零”。这仍是一次实际写，但不是新增副作用。

## 6. F3（关闭）

H-S 在 `S_CNT +1` 后读 `filter`，以 `0x605F2B04` 起 3×u32（`0x01020068/0x0101006C/0x01010077`）循环比较；命中才写 ring（6×24 B，`ROT` 0..5 循环），未命中直接走 `0x26AA` 恢复/返回，不写 ring、不推进 `ROT`。`hs_miss` 用 `0xDEADBEEF` 验证 slot 保持 `0xA5A5A5A5`、ROT 不变、S_CNT +1。

## 7. F4（未满足，验收阻断）

构建报告第 31 行写 “libsim 新增 miss→hit、H-S→H-CC 组合…”，模型 `audit_response.F4` 写 “hs_miss（miss→hit）”。实际 11 个用例中：

- `hs_miss`：只跑一次 miss，检查 ring/ROT 不变；**没有后续 hit**。
- `hs_then_hcc`：先跑 H-S 命中，再把 data 区灌入独立的 H-CC 运行；是**数据级组合**，不是同一机器上的 miss→hit 序列。
- 其余 `hs_hit`、`hcc_hit`、`hd_hit`、`hc_hit`、`w_*` 均不构成 miss→hit。

因此 “miss 之后下一次 hit 的 ring/ROT/S_CNT 行为” 没有被执行证据覆盖；这与 t182 F4 的原始要求不一致。代码静态路径看似正确，但 **不能把该声明算作已证**。最小修正：在同一模拟里先以非白名单 filter 调一次 H-S（miss），再以白名单 filter 调第二次（hit），断言 `S_CNT=2`、ring slot0 写入、ROT 由 0→1、S 记录为第二次；再跑写手确认 `S=1`。

## 8. F5（未关闭，low）

模型 `build` 字段正确（P0.1B/sha/生成器/桩大小），predictions 也写了 CC=count、P=DST、filter 门控、H-CC 不碰 S_CNT/对象表；但：

- `notes.status` 仍写 `build/HSL_ARTP01.BIN`（旧包）；
- `notes.layout` 仍是旧 H-S 170 B @0x2600、H-D 0x26C0、H-C 0x2740、H-CC 0x27C0、HW 0x2820；实际为 194/0x2600、88/0x26D0、79/0x2750、55/0x27D0、232/0x2830；
- 这些旧值与 `audit_response.F4` 的 miss→hit 声明一起，容易被后续读者当成证据。

## 9. 边界与信息

- 全部证据是 **libsim/静态**；没有真机、没有写卡、没有真实 consumer/uploader 执行。
- H-S 白名单来自静态 filter 值；data 区表被踩坏则门控失效（本次未验证抗踩踏）。
- CC 计数是 u32，EXIF 只打 4 位 hex，超过 0xFFFF 会回绕；`P` 只取 DST 低 32 位。这些是已知表达限制，不构成本次 FAIL。
- `hs_then_hcc` 的“数据级组合”不是同一执行链；v3.1/P0.1 系列此前也出现过“分段验证被写成连续路径”的问题，本次单独标出。

## 10. 复现

```text
python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN
python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN
python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json
python tools/verify_hsl_artp01b_sim.py
python tools/second_verify.py build/HSL_ARTP01B.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_ARTP01B.allow.json
python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN
python tools/verify_caps.py --pkg hsl_artp01 --bin build/HSL_ARTP01B.BIN
```

## 11. 变更

本审计只新增 `docs/color/HSL-ART-P01B-AUDIT.md`；未改 `build/`、`tools/`、`stock/`、`docs/firmware/`，未写卡、未刷机。
