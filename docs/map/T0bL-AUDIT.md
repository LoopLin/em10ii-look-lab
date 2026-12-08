# T0b-L 独立复核与上卡裁决（t54，两次审计）

> 审计对象：`build/T0bL.BIN`，**sha256 `fa5de3856895427af9d21ca102451b91128cea2b4dae55208e6ab0e60b2e8970`**（t51 attempt 4 定稿包）。
> 审计方式：独立重跑五门/能力回归，独立反汇编桩与钩点，复核 t52 的 28 例模拟结论；未刷机、未写卡、未推送、未构建新包。
> 结论：**FAIL（旧包）——不可上卡，需修 F1/F2 后由 t56 重建新 sha 再重审**。本报告不放行任何一张卡。
>
> **重要时点**：审计开始（16:08）时 `build/T0bL.BIN` 的 sha 为 `fa5de385…`；16:11:39 该文件被 t56 重建覆盖为 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`。本报告的静态字节、五门输出都对应旧 sha；新 sha 的包**尚未审计**，等 t56 完成后再按 captain 指令重跑。
>
> **新包重审（2026-11-23，§9）**：t56 重建后的 `build/T0bL.BIN` sha 为 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`，28/28 通过、K=01、S 可递增、0x605F2B21 不再被写；结论 **PASS_WITH_FINDINGS、可进入上卡授权流程（未上卡）**，见 §9。§0–§8 是旧包 `fa5de385…` 的 FAIL 记录，保留不覆盖。

---

## 0. 裁决摘要

| 项 | 结果 |
| --- | --- |
| 五门（model_gate / audit_beta_pack / patch_check / check_stub_region / second_verify） | 旧 sha 上 **全过**（rc=0） |
| 能力回归 verify_caps | `p4t0l` 5/5、`p4t0` 5/5、`release` 11/11（旧 sha 上） |
| 桩边界 / 数据边界 / 记录区 | 静态布局在申报范围内（1004 B 桩、0x110 数据、96 B 记录）；**但存在 1 字节运行期越区写**（F2） |
| 读卡语义（只读头、不 apply） | 无 apply/fwrite/format；头/槽表读取路径成立 |
| 单拍/计数语义 | **FAIL**：`S=` 不能递增（F1） |
| 槽 `look_id` 语义 | **FAIL**：`K=` 恒 00 且写进活表（F2） |
| 失败保留当前表 | **FAIL**：`default_slot≠0` 时越区写活表 1 B（F2） |
| `SELECT.TXT` 缺失回退 | 实现与本盘符 LOOKS1 一致，但与设计“下一个盘符”不一致；fopen 预算声明不成立（F3） |
| 可上卡？ | **不可上卡（旧包）**；需修 F1/F2 后重建并重跑本审计 |

**一句话**：包能过离线门、能在模拟里进/出桩，但 `S`/`K` 两个字段的实现是坏的，`K` 还带 1 字节活表越区写；这不是“再测一次”的问题，是构建脚本的代码生成缺陷，必须先修再谈上卡。

---

## 1. 被审计包的事实

| 项 | 值 | 证据 |
| --- | --- | --- |
| 文件 | `build/T0bL.BIN`，69,599,232 B | `sha256sum build/T0bL.BIN`（审计开始时） |
| sha256 | `fa5de3856895427af9d21ca102451b91128cea2b4dae55208e6ab0e60b2e8970` | 同上；`verify_caps` 输出 |
| 钩点 | `0x604F8F4E` 8 B = `DC C2 96 0F 00 00 00 00`（5 B `jmp 0x605F2610` + 3 B 填充） | 反汇编 `.tmp/t51/dec4/00_0100_40300020.decoded.bin`；second_verify ctl 行 |
| 恢复点 | `0x604F8F56` | 反汇编 |
| 哨兵 | `0x605F2600` = `EF BE AD DE` | 同上 |
| stage2 前置段 | `0x605F2470..0x605F24D5`（101 B） | second_verify / verify_caps |
| CRC 前置段 | `0x605F2500..0x605F2556`（86 B） | 同上 |
| 主桩 | `0x605F2610..0x605F29FC`（1004 B；预算 1008 B） | 反汇编 + allow 区间 |
| 数据区 | `0x605F2A00..0x605F2B0F`（0x110 B） | 反汇编 + allow 区间 |
| 活表 | 从 `0x605F2B10` 起（`01 00 00 00 00 00 FF 7F …`） | 反汇编 dec4 |
| 记录 | 96 B 写 `0x61894CA4..0x61894D04` | 设计 §7；记录模板在 `DATA+0xB0` |
| 静态 diff | 6 个 allow 区间，`block0` 1161 B / 96 runs；block1/2 相同 | `verify_caps --pkg p4t0l` |

> 说明：`dec4` 是 t51 旧包对应的解码镜像（mtime 15:51，与旧 BIN 同批）；不是从 16:11 的新 BIN 解出来的。

---

## 2. 独立重跑结果（旧 sha）

| 命令 | 结果 | rc |
| --- | --- | --- |
| `python tools/model_gate.py --model build/T0bL.model.json` | `MODEL_OK`，预测 7 条 / 可读出 7 个 | 0 |
| `python tools/audit_beta_pack.py build/T0bL.BIN` | `[OK] len=69,599,232 hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584` | 0 |
| `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56` | `[PASS]`，线性路径无被跳过分支 | 0 |
| `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E` | `STUB_OK`，段 3 `[0x603f0000,0x60662000)`，余量 457216 B | 0 |
| `python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json` | `PASS（block=0, warn=0）`；ctl 行确认钩与 3 处跨段跳转 | 0 |
| `python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN` | `CAPS_OK 5/5` | 0 |
| `python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN` | `CAPS_OK 5/5`（无回归） | 0 |
| `python tools/verify_caps.py --pkg release --bin build/P40b_kfix.BIN` | `CAPS_OK 11/11`（无回归） | 0 |

`verify_caps p4t0l` 的 5 条：`stub_integrity`（jmp→0x605F2610、tail→0x604F8F56）、`stub_region_legal`（0x605F2600 在段 3）、`sd_api_intact`（fileif 六入口 16 B 未变）、`no_out_of_scope`（block0 1161 B/96 runs 全在 6 个白名单区间）、`t0l_layout`（哨兵、96 B 记录模板、3 条路径、3 个 fileif call32、stage2/CRC、A..F 循环界）。

### 2.1 关于 28 例模拟重跑（必须如实说明）

第一次直接重跑 `python tools/t0bl_flow_sim.py` **没有**得到旧包的干净结果：脚本在 16:11 之后重新从 `build/T0bL.BIN` 生成模拟镜像，而该文件已被 t56 覆盖为 `0edf2efb…`。因此那一次 27 PASS / 1 FAIL 实际针对的是**新 sha 的中间产物**，按审计纪律**不计入旧包结论**，也不据此评价 t56。

随后用**旧包对应的解码镜像** `.tmp/t51/dec4/00_0100_40300020.decoded.bin` 重建了模拟基址：只把 `0x605F2400..0x605F2A00` 内 4 处 fileif `d32 call` 重定向到 mock，桩/数据/钩点字节全部来自旧包镜像，不读取 16:11 的新 BIN。该干净重跑落在 `.tmp/t54/old.flow.json`（基址镜像 sha256 `47c41e4ca5c6c85e…`），结果与 t52 16:07 的记录一致：

**28 例：27 PASS / 1 FAIL；`slot1_ok` FAIL——记录 `K=00`（期望 `01`），并出现 `stray_writes=[{addr: 0x605F2B21, base: 00, sim: 01}]`。**

这与本报告的独立反汇编（dec4）一致：F1/F2 是旧包真实缺陷，不是重建或新包的伪影。

---

## 3. Findings

### F1（high）`S=` 永远只能是 0001：ENTRY 计数写错地址并立即被覆盖

**证据链**

1. 入口段读 `CTRL` 低 16 位、加 1，然后写回：
   ```
   605F262B f80604     mov (4,a2),d1     ; CTRL
   605F262E 86         mov d1,d2
   605F262F fae2ffff   and 0xffff,d2
   605F2633 2a01       add 0x1,d2
   605F2635 fce10000ffff and 0xffff0000,d1
   605F263B f216       or  DmDn
   605F263D f81a00     mov d2,(0,a2)     ; ← 应为 mov d2,(4,a2)，实际写 DATA+0
   ```
2. 紧接着的哨兵拷贝又把 `DATA+0` 覆盖掉：
   ```
   605F2685 fca400265f60 mov (0x605f2600),d0
   605F268B f81200       mov d0,(0,a2)     ; SENT_COPY 覆盖 DATA+0
   ```
3. 模拟数据区自证：进入一次后 `ctrl = 0x00010000`，即 `CTRL` 低 16 位仍是 0（若 ENTRY 正确落盘应为 `0x00010001`）。记录里的 `S` 由本次 `CTRL` 低 16+1 计算，所以每次都是 `0001`。
4. 设计 §6 明确要求 `ENTRY++（饱和 0xFFFF）；CTRL = ENTRY | RD<<16 | E<<24`，§9 `A-T0bL-6` 要求连拍 `S=` 逐张 +1；model 的 falsifier 还把 `S>=2` 当作单拍不成立的判据。

**影响**：`S>=2` 这个证伪条件**永远不可能触发**；主图 + 缩略图各进一次也会显示 `S=0001`，单拍/多次进入的判定失效。这不是“记录格式小错”，而是 T0b-L 的核心验收字段失效，属于 high。

**修复方向**：入口递增必须写 `(4,a2)`（CTRL），不要写 `(0,a2)`；同时确认哨兵拷贝只写 `(0,a2)`（SENT_COPY），两者不能互相覆盖。修完后应在同一个模拟会话里连续调用钩子两次，断言 `CTRL` 低 16 从 1 变 2、记录 `S` 从 0001 变 0002（现有 28 例每例只进一次，抓不到 F1 的“递增”面，只抓到 `CTRL` 低 16 为 0）。

### F2（high）`K=` 恒 00，且向活表 `0x605F2B21` 写 1 字节

**证据链**

1. 反汇编：
   ```
   605F2835 fa428c00   movbu (140,a2),d0   ; 槽项 +0x10 = look_id，读到的是 1
   605F2839 fa522101   movbu d0,(289,a2)   ; ← 应写 DATA+0xA5=165，实际 289 = DATA+0x121
   ```
   `DATA=0x605F2A00`，所以 `+0x121 = 0x605F2B21`；而申报的数据区止于 `0x605F2B0F`，`0x605F2B10` 起是活 u16 表（`[静态]` 由 t32 取证，`0x605F2B14` 被 `0x60601378/0x606013AC` 引用）。
2. 记录读的是 `movbu (0xA5,a2)`，所以 `K` 恒为 `00`；`slot1_ok` 的参考模型期望 `K=01`，实际 `K=00`。
3. t52 的 28 例中 `slot1_ok` 是唯一 FAIL，且 `stray_writes` 明确记录 `{addr: 0x605F2B21, base: 00, sim: 01}`。
4. 静态顺序上，`K` 的写在 `0x605F2839`，早于 `payload_len`/`payload_off` 检查（`0x605F2841` 起），所以**即使随后走 `E=0A` 失败路径，这 1 字节也已经写进活表**；“失败保留当前表”不成立。
5. 根因在 `.tmp/t51/build_t0bl.py` 的 `store_byte()` 与 `_fold_a0()`：`mov D_SLT,a2` 被当死代码删掉，`0x7C` 基址增量被叠进 DATA 相对操作数（`0xA5+0x7C=0x121`）。

**影响**：`K=` 字段永远读不到；`default_slot≠0` 时（槽 `look_id≠0`）会改写活 u16 表 1 字节，属于未申报的越区写；如果该表正在被使用，后果不可由当前模拟证明为“无影响”。high。

**修复方向**：`store_byte` 的 DATA 相对偏移必须严格用 `addr-DATA`，不能被折叠基址叠加；`K` 写入 `DATA+0xA5`，并在修复后增加“`K=look_id`”和“数据区外 0 写入”两条模拟断言。t52 的 `no writes outside DATA/stub/mock` 检查已经能抓住它，建议保留为发布门。

### F3（medium）`SELECT.TXT` 缺失时的盘符语义与设计不一致；`≤8 次 fopen` 的声明只对 A/B/C 成立

**证据链**

1. 设计 §6 伪代码：本盘符 `fopen(SELECT)` 失败 → 直接 `下一个盘符`，只有 SELECT 打开成功才 `fopen(LOOKS<F>)`。
2. 实现：SELECT 失败时 `0x605F26C5 bra 0x605F2703`，`0x605F2714` **仍在本盘符**开 `LOOKS1.BIN`；模拟 `sel_missing` 的记录 `F=0 H=1 C=1 E=00 P=0` 说明 LOOKS1 在本盘符被打开、头校验通过。
3. 因此每个失败盘符最多 2 次 open（SELECT + LOOKS），命中盘符再 2 次，最后 P4TEST 1 次。按盘符序号 P=0..5，成功路径的 open 次数是 **3、5、7、9、11、13**；`D/E/F` 已经超过 8，最坏仍是 13。
4. `docs/map/T0bL-BUILD-REPORT.md:94` 与设计 §6 都写“发布卡路径 ≤8 次 fopen”，这个声明只在 A/B/C 成立；没有把“失败盘符也尝试 LOOKS”算进去。

**影响**：若真机把卡挂在 D/E/F，APP1 装配上下文会做 9/11/13 次 open（设计按每次约 40 ms 估计，最坏约 0.5 s），存在快门延迟/超时风险；同时文档与实现对不上，验收时容易误判。medium（不是数据损坏，但影响产品路径与验收口径）。

**修复方向（二选一，需裁决）**：
- 按设计改实现：SELECT 打不开就跳过 LOOKS，直接下一个盘符；这样成功路径最多 6 次 SELECT + 1 次 LOOKS + 1 次 P4 = 8。
- 或保留现实现，修订设计与报告：明确“同盘符 LOOKS 尝试”的语义与成功路径 open 次数（3/5/7/9/11/13），并重新评估延迟；不能继续写“≤8”。

### F4（low）构建报告顶部表格与最终包不一致

`docs/map/T0bL-BUILD-REPORT.md:11` 的产物表仍写 `c03283bd…`，而最终定稿是 `fa5de385…`（同文件 :130）；`docs/map/T0bL-BUILD-REPORT.md:3` 的头部状态还写“字段值未闭环”，而 :131 的 attempt 4 已写 `closed=true`。同一文档里三个状态并存，容易让复核者拿错哈希/误判闭环。low（文档，非包缺陷）。

**修复**：把 :11 的 sha 更新为 `fa5de385…`，把 :3 的状态改为“t51 attempt 4 定稿；libsim 两例 closed=true；未上卡”，保留历史附录但标注“已被 attempt 4 取代”。

### F5（low）真机测试计划仍写“T0b-L 尚未构建”

`docs/map/T0BL-REAL-TEST.md:3` 写“T0b-L / T0b-Apply 尚未构建、未上卡、未写卡、未刷机”，但 T0bL 已构建（本包）。该文档是计划模板，过期状态会误导执行者；应改为“T0b-L 已构建（sha `fa5de385…`），尚未上卡；T0b-Apply 未构建”。

### F6（info）能力门看不到运行期越区写

`verify_caps` 的 `no_out_of_scope` 检查的是 **BIN 静态 diff 区间**（1161 B/96 runs 在 6 个白名单区间），它不会发现桩运行期写 `0x605F2B21`。F2 是 t52 的模拟 `stray_writes` 抓到的，不是能力门抓到的。建议把“运行期区外写=0”加入发布门（或至少在 t52 脚本里保持该断言为硬失败），否则同类问题会再次漏过五门。

---

## 4. 任务重点审的六条，逐条回答

| # | 审查点 | 结论 | 依据 |
| --- | --- | --- | --- |
| ① | 是否真的只读头、不 apply | **基本 PASS，但“只写 DATA/EXIF”不成立**：无 apply 立即数、无 fwrite/format、模拟 0 fault；但 F2 会写活表 1 B | t52 `static_checks`：`forbidden_imm_hits=[]`、`fwrite_or_format_calls=[]`；本报告 §3 F2 |
| ② | 无 SELECT 默认家族 1 | **PASS**：`sel_missing`/`sel_invalid`/`sel_empty` 都是 `F=0 H=1 C=1 E=00`，按家族 1 读 LOOKS1 头 | t52 表 §3；实现 `0x605F2703` 构造 LOOKS1 路径 |
| ③ | 失败是否保留当前表 | **FAIL**：`default_slot≠0` 时 K 写入 `0x605F2B21`（活表）发生在槽约束检查之前；失败路径也写 | `0x605F2839` vs `0x605F2841`；模拟 `slot1_ok` stray write |
| ④ | 13 次 fopen 是否已降为成功 ≤8 | **PARTIAL/FAIL**：A/B/C 为 3/5/7；D/E/F 为 9/11/13，13 仍在；声明只对 A–C 成立 | 实现 `0x605F2703→0x605F2714` 同盘 LOOKS；每失败盘符 2 次 open |
| ⑤ | `H/C/L/K` 语义是否与文档一致 | **H/C/L PASS；K FAIL；S FAIL（额外）**：H=7 位结构、C=头 CRC、L=slot+1 与设计一致；K 恒 00；S 恒 0001 | 反汇编 + 模拟数据 `ctrl=0x00010000`、`K=0` |
| ⑥ | libsim mock 是否被误写成真机证据 | **PASS（文档边界清楚）**：T0BL-SIM-FLOW 头部明确“模拟；fileif 为 mock；不表示真机”；未发现真机结论 | `docs/map/T0BL-SIM-FLOW.md:3`；`T0BL-REAL-TEST.md` 仍是计划/未执行 |

---

## 5. 这些数字/结论的证据等级

| 结论 | 等级 | 说明 |
| --- | --- | --- |
| 五门/能力回归全过（旧 sha） | 静态 + 工具 | 本报告实跑，rc=0 |
| 钩点/桩/数据边界/记录 96 B | 静态已证 | 反汇编 dec4 + allow 区间 |
| F1 `S` 不能递增 | 静态已证 + 模拟 | 指令地址 + `CTRL=0x00010000`；不是真机 |
| F2 `K` 错 + 活表 1 B 写 | 静态已证 + 模拟 | 指令地址 + t52 `stray_writes` |
| F3 同盘 LOOKS / fopen 计数 | 静态已证（实现路径）+ 计数推理 | 需真机确认盘符与延迟 |
| 真机可用性、快门时序、照片 EXIF 共存 | **未证** | 本包未上卡；本次审计不产生真机证据 |

---

## 6. 可上卡裁决与下一步

**裁决：不可上卡（旧包 `fa5de385…`）。**

理由不是“五门没过”，而是：

1. `S=` 不能递增，T0b-L 的单拍/多次进入验收（A-T0bL-6）无法成立，且 `S>=2` 证伪永远不会触发；
2. `K=` 恒 00，槽表 `look_id` 语义失效；
3. `default_slot≠0` 时向活 u16 表 `0x605F2B21` 写 1 字节，超出申报的数据区 `0x605F2B0F`，违反“失败保留当前表”。

**下一步（按 captain 指令）**：

1. t56 修 F1/F2（构建脚本的 `store_byte`/`_fold_a0`/ENTRY 写地址）并重建；F3 至少先修文档/预算声明，或在实现上改成“下一盘符”。
2. 新包出来后，用新 sha 重跑：五门 + `verify_caps p4t0l/p4t0/release` + 28 例模拟 + **双进入用例**（同一会话连续进钩子两次，断言 `S=0002`）+ `stray_writes=[]`。
3. 双进入用例通过、且 F1/F2/F3 关闭后，才进入上卡授权讨论；本报告不放行。
4. 真机阶段仍需 `docs/map/T0BL-REAL-TEST.md` 的 Stage L 步骤（连拍 ≥2、读第 N 张记录、`S` 递增、照片可解码、无重启）；本次没有真机证据。

---

## 7. 复现

```bash
# 旧 sha 校验（审计开始时）
sha256sum build/T0bL.BIN
# fa5de3856895427af9d21ca102451b91128cea2b4dae55208e6ab0e60b2e8970

# 五门（旧 sha）
python tools/model_gate.py --model build/T0bL.model.json
python tools/audit_beta_pack.py build/T0bL.BIN
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
python tools/second_verify.py build/T0bL.BIN \
  --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json
python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN
python tools/verify_caps.py --pkg p4t0  --bin build/P4T0.BIN
python tools/verify_caps.py --pkg release --bin build/P40b_kfix.BIN

# 反汇编旧包对应镜像（dec4 与旧 BIN 同批）
python - <<'PY'
import sys; sys.path.insert(0,'tools')
from mn10300_dis import Decoder
BASE=0x60021020
d=open('.tmp/t51/dec4/00_0100_40300020.decoded.bin','rb').read()
for a,n in [(0x605F262B,0x18),(0x605F2835,8),(0x605F2685,0x10),(0x604F8F4E,8)]:
    for pc,nb,raw,mnem,ops,rule in Decoder().disasm(d,a-BASE,n,BASE):
        print(hex(pc), mnem, ops)
PY

# 旧包 28 例干净重跑：用 dec4 重建模拟基址（只重定向 4 处 fileif call 到 mock），
# 不读取被 t56 覆盖的 build/T0bL.BIN；驱动脚本在 .tmp/t54/run_old_sim.py
python .tmp/t54/run_old_sim.py
# 期望：27/28 PASS，slot1_ok FAIL（K=00，stray_write 0x605F2B21）
# 输出：.tmp/t54/old.flow.json（bin_sha256 已标注为旧包 fa5de385…，并注记重建方式）
```

> 新 sha `0edf2efb…` 的包不在 §0–§8 的审计范围内；t56 重建后的独立重审见 **§9**（PASS_WITH_FINDINGS）。

---

## 8. 本报告未改动的产物

- 未改 `build/T0bL.BIN`、`build/T0bL.model.json`、`build/T0bL.allow.json`、`.tmp/t51/*`、`.tmp/t52/*`（模拟脚本重跑会重写其输出 JSON，见 §2.1 的说明；本次未把它当旧包证据）。
- 未改 `docs/map/T0BL-SIM-FLOW.md`、`docs/map/T0bL-BUILD-REPORT.md`、`docs/map/T0BL-REAL-TEST.md`、`docs/map/P4-T0BL-DESIGN.md`。
- 只新增本文件 `docs/map/T0bL-AUDIT.md`。
- 未刷机、未写卡、未构建、未推送。


---

## 9. 新包重审（t56，sha256 `0edf2efb…`）

> 审计对象：`build/T0bL.BIN`，**sha256 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`**，69,599,232 B，mtime 2026-11-23 16:11:39。
> 审计方式：独立重跑五门/能力回归；独立复跑 28 例；独立做双次进入测试；独立反汇编核对 F1/F2 修法；未刷机、未写卡、未构建、未推送。
> 结论：**PASS_WITH_FINDINGS（新包）——可进入上卡授权流程，但未上卡、未验收；旧包 fa5de385 的 FAIL 记录保留在 §0–§8。**

### 9.1 新包事实与段布局

| 项 | 值 |
| --- | --- |
| 文件 / sha256 | `build/T0bL.BIN`，69,599,232 B / `0edf2efb…d4a24e9` |
| 钩点 | `0x604F8F4E` = `DC C2 96 0F 00 00 00 00`（jmp `0x605F2610` + 3 B 填充） |
| 恢复点 | `0x604F8F56` |
| 哨兵 | `0x605F2600` = `EF BE AD DE` |
| stage2 / CRC 前置段 | `0x605F2470..0x605F24D5` / `0x605F2500..0x605F2556` |
| 主桩 | `0x605F2610..0x605F29FC`（1004 B，预算 1008 B，余 4 B） |
| 数据区 | `0x605F2A00..0x605F2B10`（0x110 B；96 B 模板止于 0x605F2B0F） |
| 活 u16 表 | 从 `0x605F2B10` 起（本包只读，不写） |

### 9.2 旧 findings 的关闭情况

| 旧 finding | 新包状态 | 证据 |
| --- | --- | --- |
| **F1** `S` 不能递增（`0x605F263D` 写 `(0,a2)`） | **关闭** | 新包 `0x605F263D` = `F8 1A 04`（`mov d2,(4,a2)`）；双次进入 `CTRL=0x00010002`、`S=0002`；28 例单次进入均 `S=0001` |
| **F2** `K` 恒 00 且越区写 `0x605F2B21` | **关闭** | 新包 `0x605F2839` = `FA 52 A5 00`（`movbu d0,(165,a2)`，`DATA+0xA5`）；28 例 `slot1_ok` 得 `K=01`，`stray_writes=[]`；双次进入后 `0x605F2B21` 仍为 `00` |
| **F3** 无 `SELECT` 时同盘 LOOKS1 与设计“下一盘符”不一致 | **关闭（改文档，不改实现）** | `P4-T0BL-DESIGN.md` §6/§337 已同步为“同盘 LOOKS1 失败才换盘”；发布卡必须带 SELECT，成功路径 ≤8 次 open；无 SELECT 慢回退最坏 13 次，明确为调试/异常路径 |
| F4 构建报告旧 sha/状态陈旧 | 已由 t56 报告更新（§attempt 5）；本审计不依赖旧行 | `T0bL-BUILD-REPORT.md:189+` |
| F5 真机文档仍写“未构建” | 仍为旧文本，属文档滞后，不影响包 | `T0BL-REAL-TEST.md:3` |
| F6 能力门只比 BIN 静态差异 | 仍成立；本次另做运行期双次进入/区外写检查补足 | §9.3 |

### 9.3 独立重跑结果（新包）

| 命令 | 结果 |
| --- | --- |
| `python tools/model_gate.py --model build/T0bL.model.json` | MODEL_OK，7 预测 / 7 可读 |
| `python tools/audit_beta_pack.py build/T0bL.BIN` | `[OK]`，len=69,599,232，hook=8414，m0 未改 |
| `python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56` | `[PASS]` |
| `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E` | `STUB_OK`，段 3 `[0x603F0000,0x60662000)`，余量 457,216 B |
| `python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json` | `PASS`，block=0 warn=0（96 段 / 1161 B，全在 6 个 allow 区间；钩→桩、尾→恢复点、3 处 fileif call32） |
| `python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN` | `CAPS_OK 5/5`（SHA 0edf2efb…） |
| `python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN` | `CAPS_OK 5/5` |
| `python tools/verify_caps.py --pkg release --bin build/P40b_kfix.BIN` | `CAPS_OK 11/11` |
| 28 例独立复跑（`.tmp/t54/run_new_sim.py`，输出 `.tmp/t54/new.flow.json`） | **28/28 PASS**，0 fault，无区外写；`slot1_ok`：`T0bL F=1 H=1 C=1 X=F88B L=2 K=01 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0` |
| 双次进入（`.tmp/t54/double_entry.py`，slot1_ok 参数） | `S=0002 G=1 K=01`，`CTRL=0x00010002`，`0x605F2B21=00` |

> 28 例复跑使用独立输出路径，不覆盖 t52 的 `build/T0bL.flow.sim.json`；模拟基址由 `.tmp/t54/base_new.bin` 生成，只重定向 fileif 的 mock，不修改 `build/T0bL.BIN`。

### 9.4 六条重点审计（新包）

| # | 审计点 | 结论 |
| --- | --- | --- |
| ① | 只读头，不 apply/fwrite/format | **通过**：桩只 `fopen/fread/fclose`；头 64 B + 槽表 32 B + P4TEST 16 B；无写卡、无 apply、无 format |
| ② | 无 SELECT 默认家族 1 | **通过**：`F=0`、家族位 `1`、仍尝试同盘 `LOOKS1.BIN`（t56 定稿语义） |
| ③ | 失败保留当前表、不越区写 | **通过**：28 例 `stray_writes=[]`；双次进入后 `0x605F2B21=00`；失败发生在写表之前，表未改 |
| ④ | 13 次 fopen 降为成功 ≤8 | **通过（有 SELECT）**：SELECT ≤6 + 同盘 LOOKS 1 + P4TEST 1 = ≤8；无 SELECT 慢回退最坏 13，已文档化为调试/异常路径，不作为产品常态 |
| ⑤ | H/C/L/K 语义与文档一致 | **通过**：H/C 为头/CRC 结果，L 为槽数，K 为 `look_id`（0/1…）；`slot1_ok` K=01 |
| ⑥ | 模拟不冒充真机 | **通过**：fileif 仍是 mock；报告边界见 §9.5 |

### 9.5 边界（不得写成已证）

1. **fileif 仍是 mock**：`fopen/fread/fclose` 的返回码与真实卡行为未在真机验证；本包只证桩逻辑、字节布局与模拟调用序。
2. **E=02/09/0A/0B 未各跑一例**：模拟只覆盖了 28 例中的部分失败分支；这些错误码的单独可复现性未证。
3. **“下一张才可见”沿用 T0 结论**：APP1 入口位于拍照之后，LOOKS 头读取与表应用只可能影响下一张；本包未在真机验证该时序。
4. 未刷机、未写卡、未上卡；卡 `L:` 仍是 P4T0（3/12）。

### 9.6 裁决

**PASS_WITH_FINDINGS（新包）。** 旧包的 F1/F2 已由 t56 修复并经独立字节核对、28/28、双次进入 S=0002 与区外写检查确认；F3 以文档同步方式关闭。新包可进入“上卡授权”流程，供真机验证 §9.5 的边界；但在用户明确授权上卡且真机通过前，**不得写成已上卡/已验收**。

### 9.7 复现（新包）

```bash
sha256sum build/T0bL.BIN   # 0edf2efb…d4a24e9
python tools/model_gate.py --model build/T0bL.model.json
python tools/audit_beta_pack.py build/T0bL.BIN
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json
python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN
python .tmp/t54/run_new_sim.py      # 28/28，输出 .tmp/t54/new.flow.json
python .tmp/t54/double_entry.py     # 双次进入，S=0002
```
