# HSL-LOOK-LIFECYCLE-AUDIT-4 — v3.1 独立复审

状态：只审设计；未构建 BIN、未写卡、未刷机。审计对象：

- `docs/color/HSL-LOOK-LIFECYCLE.md`（247 行 / 13,768 B，revision `796591b6…0890`）
- `build/HSL_LOOK_LIFE.model.json`（419 行 / 10,271 B，revision `25d0289c…f383`）

结论：**FAIL**。五栏表、F5 三调用点、L2′/L3 对齐继承、六钩字节、512 B 岛和 model_gate 主体成立；但 §6.4 的 U 向量在顺序门下不可达（F1 blocker），G=0x80 没有全链向量（F2 high），model 的 S 状态表仍保留 C≥1 的旧口径（F3 medium），五门栏把已跑/拟跑混写且漏门（F4 medium）。t231 的 dependency output 为空（F5 low，过程项）。

---

## 1. 通过项（有独立证据）

### 1.1 §8 结构上是真五栏

`HSL-LOOK-LIFECYCLE.md:209-215` 是单个表头 `| 静态 | libsim | om-emu | 五门 | 真机 |`，内容行五格；不是两列表。静态栏有链/常量/六钩/岛证据；libsim 标“拟跑”；om-emu 标“跑不到”；五门标“拟跑”；真机只留一个未知。结构项通过；内容项的 F4 见 §5。

### 1.2 F5 三个分配调用点：6 B、目标、参数均实读

从 `analysis/00_0100_40300020.decoded.bin`（BASE `0x60021020`）实读：

| 站点 | 6 B | 目标（16 位有符号 disp） | 参数分解 |
| :-- | :-- | :-- | :-- |
| `0x60483015` | `CD A0 01 F0 18 14` | `+0x01A0` ⇒ `0x604831B5` | `F0 18` = 保存 d2/d3/a2/a3 + 栈 0x18；`14` = 下一条 `extbu d0` |
| `0x604830AD` | `CD 08 01 F0 18 14` | `+0x0108` ⇒ `0x604831B5` | 同上 |
| `0x60483299` | `CD 1C FF F0 18 14` | `+0xFF1C`（有符号 −0xE4）⇒ `0x604831B5` | 同上 |

`0x60483299 + 0xFFFF…FF1C` 必须按 16 位有符号解释；按无符号加会得到 `0x604931B5`，文档已写 `(−0xE4)`，口径正确。三处均回 `0x604831B5`。

### 1.3 L2′/L3 对齐继承

`HSL-LOOK-LIFECYCLE.md:150-151` 明确写“继承 P/ctx 4B”，且 L1 已检查 P 4B 对齐、L2 已检查 ctx 4B 对齐；`P+0x30`/`ctx+0x10` 都是 4B 基址上的 u16，2B 对齐自然成立。该条通过。

### 1.4 六钩、岛、model_gate

实读六钩字节与文档 §2 全部一致：

- H1 `0x60483005` `2f3c39e3f1ecf1e2` → 返回 `0x6048300D`
- HC `0x604831B5` `979200f89204` → 返回 `0x604831BB`
- HX `0x6048323E` `ddcc52c0ff0004` → 返回 `0x60483245`
- HA `0x604F801C` `dde9aff8fff014` → 返回 `0x604F8023`
- HB `0x605363AE` `dd57ccf4fff014` → 返回 `0x605363B5`
- HW `0x604F8F4E` `431cf1d0fac0bc00` → 返回 `0x604F8F56`

补丁长度 `6/6/7/7/7/8` 与窗口一致；`DC rel32 CB` + `00` 填充不越界。岛 `0x605F2250..0x605F2450`（512 B）独立检查通过：`stock_all_zero=True`、`imm32_refs=0`、`func_starts_inside=0`、`allow_overlaps=0`（146 区间 / 26 个 allow 文件）；`in_code_segment=True`。`model_gate` 返回 `MODEL_OK`（7 predictions / 10 observables）。

---

## 2. F1（blocker）— U 向量在顺序门下不可达，0x08 是死位

文档 `HSL-LOOK-LIFECYCLE.md:188` 与 model `HSL_LOOK_LIFE.model.json:337-340`：

```json
{"kind":"U","value":"0x61FFC000","expect_g":"0x08",
 "why":"L2′ 末端失败（P+0x32>MAXEND）"}
```

按文档自己的顺序公式（`model:343`“先算 L0，再 L1、L2，任一失败短路”）：

- L1 上界：`P ≤ MAXEND-0x40 = 0x61FFBFC0`。
- L2′ 触发失败需要：`P+0x32 > MAXEND`，即 `P > MAXEND-0x32 = 0x61FFBFCE`。
- 因为 `0x61FFBFC0 < 0x61FFBFCE`，**不存在**既通过 L1 又触发 L2′ 末端失败的 P；L2′ 的 0x08 在顺序门下永远到不了。
- 若把 `0x61FFC000` 当作 P，L1 先失败，顺序 G 应为 `0x02`，不是 `0x08`；若把它当作 U，`0x61FFC000` 超出 u16，且 U 的值不参与“P+0x32”判定。该向量三种读法都不成立。
- 同理 L3：L2 上界 `ctx ≤ MAXEND-0x14 = 0x61FFBFEC`，L3 触发失败需要 `ctx > MAXEND-0x12 = 0x61FFBFEE`；`0x61FFBFEC < 0x61FFBFEE`，L3 的 0x08 也不可达。文档没有 T 向量，但即使补也不能用当前边界。

独立算术：

```text
L1_max=0x61FFBFC0  L2b_trigger_gt=0x61FFBFCE
L2_max=0x61FFBFEC  L3_trigger_gt=0x61FFBFEE
P=0x61FFC000: L1_ok=False, L2b_end_ok=False
sequential G for P=0x61FFC000 => 0x02, not 0x08
```

因此：

1. §6.4 的“15 条覆盖 L0/L1/L2/L2′ 各自失败”不成立；U 条不是 L2′ 失败，而是 L1 失败。
2. G 的 bit3 `0x08` 在当前 L1/L2 边界下是死位；`model.gate.bits` 的“0x08 L2′/L3 末端失败”不可达。
3. 不能把这一条当作“已按 L0/L1 重算”。必须二选一：
   - 删除 L2′/L3 的末端失败和 0x08，明确“L1/L2 边界已覆盖 U/T 读取”；或
   - 放宽 L1/L2 的末端上界，使存在合法 P/ctx 能触发 0x08，并重算全部向量与边界证明。

---

## 3. F2（high）— 没有 G=0x80 的全链向量

§6.4 的 15 条是“按 kind 单级测试”：`kind=O` 只算 L0，`kind=P` 只算 L1，`kind=ctx` 只算 L2，`kind=U` 只算 L2′。没有一条同时给出合法 O、P、ctx、U、T 并走完 L0→L1→L2→L2′→L3 的向量。

- `O=0x6175D198` 期望 0x80 只证明 L0 过，不证明 P/ctx/U/T 可读；`P=0x6175D198` 期望 0x80 只证明 L1 过，不经过 L0。`model_gate` 只检查 predictions，不执行这些 test_vectors 的顺序求值。
- 因此“能覆盖 G=0x80 全过”没有端到端证据；也没有 T（L3）向量。修 F1 时至少要补一条全链 0x80 向量和一条 T/L3 边界向量（若 L3 保留）。

---

## 4. F3（medium）— model 的 S 状态表仍保留 C≥1 旧口径

文档 §7（`HSL-LOOK-LIFECYCLE.md:198-205`）与 model `s_rule`（`:344`）已改为按序互斥：`C≥2→6`、`C=1,X=0→4`、`C=1,X≥1→5`；文档正确。

但 model 的 `s_states` 仍写：

```text
build/HSL_LOOK_LIFE.model.json:407  "4": "C>=1,X=0 分配后未安装"
```

这等于把 `C≥2,X=0` 又归回 4，和 `s_rule` 的 `C≥2→6` 冲突，也正是本任务要求消歧的重叠。必须改为 `C=1,X=0 分配后未安装`；同时检查 `s_states` 其他条目是否还有旧口径。

---

## 5. F4（medium）— §8 五门栏“已跑/拟跑”混写且漏门

`HSL-LOOK-LIFECYCLE.md:213` 的五门格：

```text
拟跑：model_gate --model（已 MODEL_OK）、check_stub_region --target 0x605F2250 --need 512、
audit_beta_pack、patch_check --reach
```

问题：

- `model_gate` 已经实际返回 `MODEL_OK`，却仍归在“拟跑”，状态矛盾；
- 只列 4 个工具，没有 `second_verify`、`verify_caps`（或项目定义的“五门”其余门）；无法证明五门纪律完整；
- 应逐项写“已跑 + 结果”或“拟跑 + 计划”，不要把已跑项混进拟跑。

这一项不否定“五栏结构”，但影响 §5.4.1 证据表的可信度。

---

## 6. F5（low，过程项）— t231 dependency output 为空

本次任务拿到的 `t231 修订 look 生命周期 v3` 的 dependency result 为“(no output recorded)”。复审只能以磁盘上的 247 行文档和 419 行 model 为准；文档 §13 有改动清单，但没有 t231 的完成摘要/命令记录。建议补 t231 输出或把 §13 作为正式变更记录归档，避免下一轮无法追溯“v3.1 改了哪些字节/表”。

---

## 7. 复现命令与结果

```bash
python tools/check_w3_island.py --island 0x605F2250 --len 0x200
# EXIT=0; stock_all_zero=True; imm32_refs=0; func_starts_inside=0;
# allow_overlaps=0 (146 ranges, 26 allow files); in_code_segment=True

python tools/model_gate.py --model build/HSL_LOOK_LIFE.model.json
# EXIT=0; MODEL_OK HSL_LOOK_LIFE.model.json  7 predictions / 10 observables

python -c "from pathlib import Path; b=Path('analysis/00_0100_40300020.decoded.bin').read_bytes(); base=0x60021020; ..."
# 六钩字节与文档 §2 全部一致（见 §1.4）

python -c "MAX=0x61FFC000; ..."
# L1_max=0x61ffbfc0  L2b_trigger_gt=0x61ffbfce
# L2_max=0x61ffbfec  L3_trigger_gt=0x61ffbfee
# P=0x61ffc000: L1_ok=False, L2b_end_ok=False; sequential G=0x02
```

`check_w3_island` 只证明 512 B 的 stock 全零/引用/函数起点/allow 重叠；不证明 384 B 代码实际装得下，也不替代 `check_stub_region`。本报告是设计复审，未构建。

---

## 8. 判定

| 项 | 结果 |
| :-- | :-- |
| §8 五栏结构 | 通过（内容见 F4） |
| G 向量逐条 O/P、按 L0/L1 求值 | **失败**（F1、F2） |
| F5 三调用点 6 B/目标/参数 | 通过 |
| L2′/L3 对齐继承 | 通过 |
| S 规则 C≥2/X=0 消歧 | 文档通过；model 状态表 **失败**（F3） |
| 六钩/岛/model_gate | 通过（model_gate 7/10，岛 512 B 全零） |

**FAIL**：F1 是 blocker，当前 §6.4 的 U 向量不能按顺序门产生 0x08；F2 使“G=0x80 全过”没有全链证据；F3/F4 是可修的口径/证据表问题。未写卡、未刷机、未构建。
