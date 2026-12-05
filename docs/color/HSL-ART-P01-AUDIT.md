# HSL-ART-P0.1 只读仪表审计

审计对象：`build/HSL_ARTP01.BIN`（t181）
审计方式：只读、逐钩解码、独立门禁复跑、libsim 结果与 sidecar 核对；未构建、未写卡、未刷机。
结论：**FAIL**。5 个钩的窗口/栈/字节和大部分门禁成立，但 H-CC 的数据布局与写手字段映射有一个 blocking 缺陷：consumer 计数没有进入 EXIF，且写入位置覆盖了 H-S 的 S_CNT 与对象表首槽。U2 的主观测值因此不可用。

## 0. 结论摘要

| 项 | 结果 |
|---|---|
| H-S 8 B / H-D 5 B / H-C 8 B / H-CC 6 B / HW 8 B | 通过；窗口、stock 字节、恢复点均可复现 |
| 5 个桩的栈平衡/保存恢复 | 通过（H-S/H-D/H-C/H-CC 各 0x18；写手 0x20） |
| H-S 读 obj/ctx/filter/out 等 | 通过 |
| H-D 读 `out+8 & 0x10018`、`u16[out+0x3C4]` | 通过（读取点正确） |
| H-C 读真 dirty / frame_out | 通过 |
| H-CC consumer 计数 → EXIF | **失败**：计数写 +0x50，写手读 +0x48 的 DST；EXIF `CC` 是目标指针，不是计数 |
| H-CC 数据区不与 H-S 冲突 | **失败**：+0x4C 覆盖 S_CNT，+0x50 覆盖对象表首槽 |
| 只读性 | 基本成立；H-D 重放的 stock call 会清 `out+0x4C`（stock 行为，但“零写 out”表述不准确） |
| 门禁 | model/audit/stub/patch/jump/second_verify/caps 全部通过 |
| libsim | 175/175 通过，但没有 H-S→H-CC 组合、没有写手 CC 字段、没有显式未命中→命中序列 |

## 1. 产物与哈希

- `build/HSL_ARTP01.BIN`：69,599,232 B，sha256 `b870874ce78c364a21c6cdfa644ae167266fbfe76e84f21a59c166d2cde54e93`
- `build/HSL_ARTP01.model.json`：5,524 B，sha256 `257148d6f4e96f2092e0a7b8edfe8736e8209184de9d1a89d4f477ad6c2b99f5`
- `build/HSL_ARTP01.allow.json`：7 段；`build/HSL_ARTP01.BIN.sim.json` 599 B，175 checks
- 解码 payload：`.tmp/hsl_artp01/HSL_ARTP01.decoded.bin`

## 2. 钩/窗口/恢复点

| 钩 | 站点 | 窗口 | stock 字节 | 镜像钩字节 | 恢复点 |
|---|---|---|---|---|---|
| H-S selector | `0x604B97F8` | 8 B | `92 F8 26 04 FA 41 4A 02` | `DC 08 8E 13 00 CB CB CB` → `0x605F2600` | `0x604B9800` |
| H-D | `0x604BA87B` | 5 B | `CD 8E FD 00 00`（call `0x604BA609`） | `DC 45 7E 13 00` → `0x605F26C0` | `0x604BA880` |
| H-C | `0x604789CF` | 8 B | `93 F8 2B 08 7E F8 02 04` | `DC 71 9D 17 00 CB CB CB` → `0x605F2740` | `0x604789D7` |
| H-CC | `0x604790A2` | 6 B | `F1 D5 F1 D3 43 00` | `DC 1E 97 17 00 CB` → `0x605F27C0` | `0x604790A8` |
| HW APP1 | `0x604F8F4E` | 8 B | `43 1C F1 D0 FA C0 BC 00` | `DC D2 98 0F 00 CB CB CB` → `0x605F2820` | `0x604F8F56` |

- H-S 8 B 正好是 `mov a0,a2`（1 B）+ `mov (4,a2),a1`（3 B）+ `movbu (586,a1),d0`（4 B），没有切断 `movbu`。
- H-D 在 `0x604BA875` 的 bit16 写者 call 之后、`0x604BA87B` 的 call 之前；它重放 stock `call 0x604BA609` 后回 `0x604BA880`。`0x604BA87A` 为 1 B `mov a2,a0`，`0x604BA87B` 是合法 5 B 边界。
- H-C 从 `0x604789CF` 入口进入；H-CC 从 `0x604790A2` 入口进入；HW 与 stock 的 `mov a0,(28,SP)` 对齐。
- 5 个钩窗口的 LE32 引用扫描为 0；`patch_check --jump` 5/5 PASS。

## 3. 只读性与写点

### 3.1 数据区写点（正常）

- H-S：只写 `0x605F2A00` 数据区（+8..+0x1C，S_CNT +0x4C，对象表 +0x50..+0xDF，环索引 +0xE4）。
- H-D：只写数据区（+0x20..+0x30）。
- H-C：只写数据区（+0x34..+0x44）。
- H-CC：写数据区 +0x48..+0x53（见 §4 的越界/覆盖）。
- HW：先 `mov a0,(28,SP)`，再写 96 B EXIF（`0x61894CA4..0x61894D03`），末尾清 flags；不写 tone/矩阵/色度/UI。

### 3.2 H-D 的 stock call 不是零写

`0x605F270C` 重放 `call 0x604BA609`；该 stock 函数为：

```text
0x604BA609  mov (12,a0),a0     ; a0 = out = *(obj+0xC)
0x604BA60C  clr d0
0x604BA60D  mov d0,(76,a0)     ; out+0x4C = 0
0x604BA610  retf [],0x0
```

因此 H-D 桩内执行了一次 **out+0x4C 清零**。这是 stock 在 `0x604BA87B` 本来就会执行的行为，net effect 与 stock 相同；但 BUILD-NOTES §0 的“无写 ctx/out”不准确。若“只读”定义为桩内零写，这一条要按 blocking 处理；按“只引入观察、不改变 net 行为”口径，它是 medium。审计按后者记 F2，并要求文档改写或在 H-D 后移/替代方案上重排。

### 3.3 H-S 的 filter 门控未实现

BUILD-NOTES §3 写“只在 filter ∈ `{0x01020068,0x0101006C,0x01010077}` 时写对象表”；实际 `HS_ASM`（`tools/build_hsl_artp01.py:208-268`）没有 filter 比较，`0x605F2659..0x605F2680` 对每次 selector 命中都写 6 槽。selector 目前只被 ART builder 调用，因此不一定造成错误，但对象表可能被非目标 filter 污染，且文档/模型预测“3 个 filter 值 + 最多 3 个重复 obj”与实际代码不一致。记 F3 low/medium。

## 4. Blocking：H-CC 计数没有进入 EXIF，且覆盖 H-S 数据

### 4.1 代码事实

`HCC_ASM`（`tools/build_hsl_artp01.py:351-361`）在 `0x605F27D1..0x605F27DC`：

```text
0x605F27D1  mov a0,(0x48,a2)    ; CC_DST
0x605F27D4  mov a1,(0x4C,a2)    ; CC_OUT
0x605F27D7  mov (0x50,a2),d0
0x605F27DA  add 1,d0
0x605F27DC  mov d0,(0x50,a2)    ; CC_CNT
```

builder 的数据布局（`tools/build_hsl_artp01.py:104-106`）却是：

```text
D_CCCNT = DATA + 0x48   # u32
D_SCNT  = DATA + 0x4C   # u16
D_TBL   = DATA + 0x50   # 6 × 24 B 对象表
```

设计自身只给了 8 B（`docs/color/HSL-ART-P01-DESIGN.md:90`：`+0x48 | 8 | CC_CNT(4) + S_CNT(2) + 保留(2)`），并未给 `CC_DST/CC_OUT` 留空间；但设计 §2.4（`:71`）又要求记录 `CC_DST/CC_OUT/CC_CNT++`。builder 按 12 B 实现，必然越界。H-S 在 `0x605F2646` 用 `movhu (0x4C,a2)` 累加 S_CNT；在 `0x605F2659` 用 `mov 0x605F2A50,a1` 写对象表首槽。于是 H-CC 的 `+0x4C` 覆盖 S_CNT，`+0x50` 覆盖对象表 slot 0。H-S 先执行、H-CC 后执行时，二者必然互相破坏。

### 4.2 写手把 DST 当 CC

写手 `0x605F28A7`：

```text
0x605F28A7  mov (72,a0),d0       ; DATA+0x48 = CC_DST
0x605F28AA  mov d0,(244,a0)      ; DATA+0xF4 = D_VCC
```

描述表（`tools/build_hsl_artp01.py:126-136`）把 `D_VCC` 映射到 EXIF 的 `CC` 字段。因此 EXIF 的 `CC=` 是 **consumer 目标指针的低 4 位十六进制**，不是计数；计数在 `+0x50`，但写手不读它，而且该位置同时是对象表首槽。

### 4.3 后果

- U2 的“consumer 是否运行”还能用 `CC` 非零做弱判断，但 `CC` 是 DST 指针；DST 低 4 位可能恰好为 0（false negative），且无法看到“运行了几次”。
- 任务要求“H-CC consumer 计数能判 U2”；当前 EXIF 不满足，数据区的 count 又与 H-S 冲突，属于 blocking。
- libsim 的 `hcc_hit` 只检查 `+0x48/+0x4C/+0x50` 三个槽（`tools/verify_hsl_artp01_sim.py:269-285`），没有把 H-S 和 H-CC 串起来，也没有检查写手 `CC` 字段，所以 175/175 没有暴露该缺陷。

### 4.4 最小修复

1. 只保留计数：`D_CCCNT` 放在 `+0x48`，H-CC 只 `mov (0x48,a2),d0; add 1; mov d0,(0x48,a2)`，写手读 `+0x48`；删除 `CC_DST/CC_OUT` 或另找不覆盖 S_CNT/对象表的位置。
2. 或保留 DST/OUT，把 `D_CCCNT` 扩成 12 B，并把 `D_SCNT`/`D_TBL` 整体后移；但这会挤压 272 B 数据区和 1024 B 代码区，必须重排并重跑全部门禁。
3. 增加一个 H-S→H-CC→写手 的 libsim 组合用例，断言 `EXIF CC == count`、S_CNT 与对象表 slot 0 未被覆盖。

## 5. libsim 与 sidecar

- `tools/verify_hsl_artp01_sim.py` 复跑：175/175，`closed=true`；sidecar `build/HSL_ARTP01.BIN.sim.json` 重跑前后 sha 不变。
- 11 个 case：`hs_hit`、`hs_ring2`、`hd_hit`、`hc_hit`、`hcc_hit`、`w_x1`、`w_x0`、`w_x2`、`w_throttle`、`w_bad`、`static`。
- `w_x1/x0/x2` 用 `flags=0b111` 预置三个命中位，再检查写手后 flags 清零；这覆盖“上一次命中留下 flags”的清理，但不是“上一枪未命中→下一枪命中”的显式序列。
- 没有 H-S + H-CC 组合，也没有 `CC=count` 的断言；因此 §4 的 blocking 不在 175 项内。
- `hcc_hit` 只验证 H-CC 自身写 +0x48/+0x4C/+0x50，未验证这些偏移是否与 S_CNT/对象表冲突。

## 6. 门禁复跑

| 门 | 命令 | 结果 |
|---|---|---|
| model | `python tools/model_gate.py --pkg build/HSL_ARTP01.BIN` | MODEL_OK 11/9，rc0 |
| audit | `python tools/audit_beta_pack.py build/HSL_ARTP01.BIN` | [OK]，hook=8414，matrix 未改 |
| stub | `check_stub_region` ×5 | 5/5 STUB_OK（余量 457216/457024/456896/456768/456672） |
| patch run | `patch_check --run ... .tmp/hsl_artp01/hsl_artp01_check.json` | ALL PASS，inserts 5/5 + reaches 5/5 |
| patch jump | `patch_check --jump ...` ×5 | 5/5 PASS |
| second | `second_verify --base stock --allow build/HSL_ARTP01.allow.json` | PASS block=0 warn=0；49 段/798 B 全在 allow |
| caps | `verify_caps --pkg hsl_artp01` | CAPS_OK 5/5 |
| 默认 caps | `verify_caps --bin build/HSL_ARTP01.BIN` | CAPS_FAIL 9/11（未放宽） |
| 32-bit 引用 | 扫描 5 个钩窗口 | 0 |
| 独立 diff | payload vs stock | 49 段/798 B；声明区外 0 B |

## 7. Findings

| id | 严重度 | 问题 | 修复 |
|---|---|---|---|
| F1 | **blocker** | H-CC 的 `CC_CNT` 写 `+0x50`（覆盖对象表 slot 0）、`CC_OUT` 写 `+0x4C`（覆盖 S_CNT）；写手读 `+0x48` 的 DST 放进 EXIF `CC`，计数不可见。U2 的主观测值不成立。 | 只保留 count 在 `+0x48` 并让写手读它，或扩 12 B 并整体移 S_CNT/对象表；加组合用例。 |
| F2 | medium | H-D 重放 stock `call 0x604BA609`，该 call 清 `out+0x4C`；BUILD-NOTES “无写 ctx/out” 不准确。net effect 与 stock 相同，但“桩内零写”不成立。 | 改写文档；若要求严格零写，重排 H-D 钩/改为后置钩。 |
| F3 | medium/low | H-S 的 filter 门控未实现；BUILD-NOTES §3 声称只对 3 个 filter 写表，实际每次 selector 命中都写 6 槽。 | 实现 filter 比较（HS 预算 22 B，需核算）或改文档/模型预测。 |
| F4 | medium | libsim 没有 H-S→H-CC 组合、没有写手 `CC=count` 断言、没有显式“未命中→命中”序列；175/175 不足以证明 U2 观测链。 | 增加组合与序列用例；覆盖 slot 0/S_CNT 不被覆盖。 |
| F5 | low/info | 模型 `prediction` 只写 `CC >0 或 0`，未规定 count/字段宽度；`exif_template` 的 CC 示例为 0000，未说明是 DST 还是 count。 | 与 F1 修复同步更新模型。 |

## 8. 边界

- 仅 libsim + 静态门；未写卡、未刷机、未真机采样。
- U1/U2 的最终判断仍需真机；本次 FAIL 是“仪表实现缺陷”，不是对 ART 路径真假的结论。
- H-D/H-C/H-CC 的读值是观测值，不证明因果；H-D 的 stock call 是 stock 行为，不是新增功能。
- 代码区 0x605F2600..0x605F2A00 已满（1024 B），任何修复都要重排并重跑全部门禁。

## 9. 复现

```bash
sha256sum build/HSL_ARTP01.BIN
python tools/model_gate.py --pkg build/HSL_ARTP01.BIN
python tools/audit_beta_pack.py build/HSL_ARTP01.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B97F8 --need 170
python tools/patch_check.py --run build/HSL_ARTP01.BIN .tmp/hsl_artp01/hsl_artp01_check.json
python tools/patch_check.py --jump 0x604B97F8 0x605F2600 --blob .tmp/hsl_artp01/HSL_ARTP01.decoded.bin
python tools/second_verify.py build/HSL_ARTP01.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_ARTP01.allow.json
python tools/verify_caps.py --pkg hsl_artp01 --bin build/HSL_ARTP01.BIN
python tools/verify_hsl_artp01_sim.py
```

## 10. 变更

仅新增本审计文件；未改包、未写卡、未刷机。
