# T0b-L 首轮集成报告（t55）

> 对象：`build/T0bL.BIN`，sha256 `0edf2efbda8e55ebf0a3405451820b7a3dc37c02e90e90ed675bbfb53d4a24e9`（t56 重建，t54 重审）。
> 合并：t51 构建、t52 全流程模拟、t53 真机计划、t54 独立审计。
> 本报告只做集成与文档同步；**未构建、未刷机、未写卡、未上卡、未推送**。真机结论除 T0 基线外一律标“待证”。

---

## 0. 结论：达到“可申请上第 4 张卡”，但不是“已可上卡”

| 问题 | 回答 |
| --- | --- |
| T0b-L 是否达到“可申请上第 4 张卡”？ | **是。** t54 独立审计结论 **PASS_WITH_FINDINGS**：五门/能力回归全过，28/28 通过，F1/F2 已修、F3 已按文档裁决关闭；无 blocker。 |
| 是否已经上卡/验收？ | **没有。** 未刷机、未写卡、未上卡；卡 `L:` 仍是 P4T0（额度 **3/12 不变**）。 |
| 上第 4 张卡的条件 | ① 用户明确说“写第 4 张卡（T0b-L）”，且只对本次包有效；② 先做 Stage L（只验记录、不 apply），不把 Stage L 画面不变当失败；③ 读回工具先扩到“全段扫描 + 96 B 全长度”（`build/_uc.py` 目前只读第一个 APP1、截 40 B）。 |
| 仍缺的真机证据（不是包 blocker） | 真实 fileif 契约（当前 mock）、`E=02/09/0A/0B` 未各跑一例、盘符/挂载/EXIF 共存、快门时序、下一张可见（Stage A 才验）。 |

**一句话**：包本身可以进入“上卡授权”流程；批不批、什么时候写第 4 张卡，由用户决定。Stage L 通过前，不得写“LOOKS 已可用”。

---

## 1. 四段式

### 1.1 改了什么

| 层 | 内容 | 证据 |
| --- | --- | --- |
| 钩点 | `0x604F8F4E` 8 B：`43 1C F1 D0 FA C0 BC 00` → `DC C2 96 0F 00 00 00 00`（5 B `jmp 0x605F2610` + 3 B 填充；恢复点 `0x604F8F56`） | 反汇编 + second_verify ctl |
| 桩 | 主桩 `0x605F2610..0x605F29FC`（1004 B，预算 1008 B，余 4 B）；哨兵 `0x605F2600=EF BE AD DE`；stage2 `0x605F2470`（101 B）；CRC 前置段 `0x605F2500`（86 B） | 反汇编 / allow 区间 |
| 数据 | `0x605F2A00..0x605F2B10`（0x110 B）；96 B 记录写 `0x61894CA4` | 布局检查 / verify_caps |
| 卡协议 | 读 `SELECT.TXT`（2 B，`1\n`/`2\n`）选家族；读 `LOOKS1/2.BIN` 的 64 B 头 + 32 B 槽表项；只读头，不读 640 B 载荷、不 apply；再读 `P4TEST.BIN` 16 B | 静态扫描 + 28 例 |
| 记录 | `T0bL F=.. H=.. C=.. X=.... L=.. K=.. P=.. S=.... G=.. E=.. U=.... R=.. D=P4T0`（96 B 定长） | t52/t54 记录 |

**BIN**：69,599,232 B，sha256 `0edf2efb…d4a24e9`。
**model**：`build/T0bL.model.json`，sha256 `28dd7715f896ad236a81b6b16a1b21533dc378e8ff64a7521e5aec6e40d83824`，7 预测 / 7 可读。
**sim**：`build/T0bL.flow.sim.json`，sha256 `b514436eddf9443f876f5ea097a4d2dd0774403a423b0495f29c40609ac3979d`，28 例、28 PASS。
**allow**：`build/T0bL.allow.json`，sha256 `b0863153b34aaed7c5dcef56ae8b439c9ec7a766a77effd357bb9974f4a56840`。

### 1.2 为什么

- LOADER 相位在 `P4-HOOK-PHASE-VERDICT.md` 已裁决为 **C = APP1 `0x604F8F4E`**：T0 真机证明该点每张 JPEG 进入一次，读卡成立；代价是“下一张才可见”（用户接受，按胶片过片理解）。
- T0 只读 16 B `P4TEST.BIN`，证明 `get_media_status → fopen → fread → fclose` 链路可用；T0b-L 在同一钩点只加“读 64 B 头 + 槽表项 + 家族选择”，**不 apply 表**，所以 Stage L 画面不变是设计。
- 家族选择定 **A 单卡双文件 + `SELECT.TXT`**：`fileif` 没有目录枚举，只能按固定名 `fopen`；`SELECT.TXT` 让电脑改一行就能切家族，不消耗刷卡额度。
- 先做 T0b-L 而不是直接 T0b-Apply：用最小代价验证“盘符、SELECT、头结构、CRC、槽约束、记录格式”这些真实卡行为，避免把 apply 问题和读卡问题混在一起。

### 1.3 预期

成功（`SELECT=1`、好头、好槽、P4TEST 在）：
```text
T0bL F=1 H=1 C=1 X=125F L=1 K=00 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0
```
失败（无 LOOKS 文件，`E=02`）：
```text
T0bL F=0 H=0 C=0 X=0000 L=0 K=00 P=0 S=0001 G=1 E=02 U=0000 R=00 D=P4T0
```
- `S` 每次进入 +1（双次进入独立测试已证 `S=0002`）；`G=1` 表示本张跑过 probe。
- 第 N 张的 `T0bL` 行通常描述第 N−1 张的读卡；改卡后要拍 2–3 张，第二张才是“第一次可能看到新 look”的照片（Stage A 才看画面）。
- `E` 语义：`00` 全过；`02` 六路都没打开 SELECT/LOOKS；`03` 句柄成功但 fread 0 / P4TEST 打不开；`04` P4TEST 短读；`09` 头短读；`0A` 槽约束失败；`0B` 槽号越界/槽表读不全；`EE` 哨兵被清（停止该卡结论）。

### 1.4 不符怎么查

| 现象 | 先查 | 处置 |
| --- | --- | --- |
| 没有 `T0bL` 行 | `S=` 是否递增；是否只写缩略图；`_uc.py` 是否截断 | 全段扫描；不要直接判固件失败 |
| `S=` 不递增 | 是否新照片/时钟；是否读回旧文件 | 核对 `DateTimeOriginal` 与 mtime |
| `F=0` 但期望 1/2 | SELECT 是否在卡根、2 B、无 BOM、首字节 `'1'/'2'` | 十六进制核对，重写 2 B |
| `H=0` | magic/version/header_size/slot_count/slot_size/payload_off/file_size | 对照 §4.2 自检 |
| `C=0` | 头 CRC 是否 = `crc32(bytes[0:36])` | 复算并与 `X=` 比 |
| `E=02`（有 SELECT） | 三文件是否同分区/同盘符；`P=` | 三文件放同一分区 |
| `E=0A/0B` | 槽表 `payload_len/off/default_slot` | 好文件则查生成脚本 |
| 相机重启/黑屏 | 桩/包异常 | **STOP**，保留照片与卡，不继续写卡 |
| Stage L 画面变了 | 误刷成 T0b-Apply 或旧包 | 记 FAIL，核对 BIN sha |

---

## 2. 门禁与独立审计输出（新包）

| 命令 | 结果 |
| --- | --- |
| `sha256sum build/T0bL.BIN` | `0edf2efb…d4a24e9` |
| `model_gate.py --model build/T0bL.model.json` | `MODEL_OK`，7 预测 / 7 可读 |
| `audit_beta_pack.py build/T0bL.BIN` | `[OK]`，len=69,599,232，hook=8414，m0 未改 |
| `patch_check.py --reach 0x604F8F4E 0x604F8F56` | `[PASS]`（线性路径无跳过分支） |
| `check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E` | `STUB_OK`，段 3 `[0x603F0000,0x60662000)`，余量 457,216 B |
| `second_verify.py build/T0bL.BIN --base stock/… --allow build/T0bL.allow.json` | `PASS`，block=0 warn=0（96 段 / 1161 B，全在 6 个 allow 区间） |
| `verify_caps.py --pkg p4t0l --bin build/T0bL.BIN` | `CAPS_OK 5/5`（stub_integrity / stub_region_legal / sd_api_intact 6/6 / no_out_of_scope / t0l_layout） |
| `verify_caps.py --pkg p4t0 --bin build/P4T0.BIN` | `CAPS_OK 5/5` |
| `verify_caps.py --pkg release --bin build/P40b_kfix.BIN` | `CAPS_OK 11/11` |

**t54 独立审计**（`docs/map/T0bL-AUDIT.md` §9）：五门全过；28/28；双次进入 `S=0002`、`K=01`、`0x605F2B21=00`；F1/F2 关闭（字节 `f8 1a 04` / `fa 52 a5 00`）；F3 按 t56“文档改成实现（同盘 LOOKS1）”关闭。旧包 `fa5de385…` 的 FAIL 记录保留在 §0–§8，不被覆盖。

---

## 3. 模拟器全流程结果摘要（证据等级：模拟）

- **28 例全部执行成功**：进入 `0x604F8F4E` → 桩 → 卡模型 → 记录 → 恢复 `0x604F8F56`，**0 fault**；28/28 逐字段与独立参考模型一致（t56 重建后）；`slot1_ok` 得 `K=01`。
- **覆盖**：六盘符（`ok_f1_a..f`）、SELECT 缺失/非法/空、LOOKS1+2 缺失、F=2 无 LOOKS2、7 项头结构位、CRC 错、`default_slot` 越界、槽 `payload_len/off` 错、头短读、P4 缺失/短读、哨兵清零。
- **mock 边界**：libsim 只把镜像内 3 类 fileif 调用（fopen 3 处、fread 5 处、fclose 7 处）重定向到 mock；真 `build/T0bL.BIN` 原样未动。真实 fileif 的返回约定、错误码、栈帧未验证。
- **不能当执行证据**：om-emu E120 still 仍走 `S-RECFILE` 替身，`0x604F8F4E` 与 5 个调用点 **0 命中**，`get_media_status` 109 次；不能拿它证明 T0b-L 跑过。

**只能真机验证**：真实盘符/挂载、SELECT 编码/大小写、头与槽的真实读长、`E=02/09/0A/0B` 各错误码、EXIF 与 APP1 其余字段共存、快门时序（每次一拍进入一次）、Stage A 的“第二张画面”。

---

## 4. 上卡前：授权、卡文件、预期记录、失败恢复

### 4.1 用户授权事项

- **写第 4 张卡（T0b-L）需要用户明确授权**：一句“写第 4 张卡（T0b-L）”只对本次包 sha `0edf2efb…` 有效；换包/重刷要重新问。
- **第 5 张卡（T0b-Apply）与第 4 张分开授权**，不得合并成“随便刷”。
- 当前额度 **3/12 已用**（T0 是第 3 张）；写 T0b-L 后到 4/12，写 T0b-Apply 后到 5/12。
- 改 `SELECT.TXT`、换卡、开关机**不消耗**刷卡额度；只有固件包写卡才消耗。
- 本报告不代替用户授权，也不自动写卡。

### 4.2 卡文件准备

| 文件 | 大小 | 必需 | 作用 |
| --- | --: | :-: | --- |
| `SELECT.TXT` | 2 B（允许 1 B） | 发布卡必需 | `1\n` / `2\n` 选家族 |
| `LOOKS1.BIN` | 2,880 B（0xB40） | 家族 1 测试必需 | 64 B 头 + 4×32 B 槽表 + 4×640 B 载荷 |
| `LOOKS2.BIN` | 2,880 B | 家族 2 测试必需 | 同构，槽内容不同 |
| `P4TEST.BIN` | 16 B | 建议带 | 16 B 读，`U=014A`；不带则 `E=03` |

- 全部放**卡根**，不要放 `\DCIM\`；三文件必须**同一分区**。
- 发布卡必须带 `SELECT.TXT`：成功路径 ≤8 次 `open`；无 SELECT 的慢回退最坏 13 次，只作调试/异常。
- 上卡前用 PC 自检：文件大小、magic `EM10LK01`、version=1、header_size=0x40、slot_count=4、slot_size=0x280、payload_off=0x140、file_size=0xB40、头 CRC、槽 0 `look_id`。

### 4.3 预期 EXIF 记录

- 成功：`T0bL F=1 H=1 C=1 X=125F L=1 K=00 P=0 S=0001 G=1 E=00 U=014A R=16 D=P4T0`（`X` 随头 CRC 变，`L/K` 随 `default_slot/look_id` 变）。
- 无 LOOKS：`E=02`、`H=0 C=0 L=0`、`U=0000 R=00`，照片正常。
- 一拍延迟：记录写在第 N 张，通常描述第 N−1 张的读卡；Stage L 画面不变，Stage A 第二张才看新 look。
- 读回：`T0bL` 行 96 B，现有 `build/_uc.py` 只读第一个 APP1 且截 40 B，上卡前必须扩为全段扫描 + 全长度；只命中缩略图 = `INVALID`。

### 4.4 失败恢复

| 现象 | 处置 |
| --- | --- |
| 记录缺失/`S` 不递增 | 先全段扫描、核对照片时间；不直接判固件失败 |
| `E=02/09/0A/0B` | 按坏文件/无文件场景预期记录；不是包失败 |
| 相机重启/黑屏/卡错误 | **STOP**，保留照片与卡，不继续写卡，交构建方 |
| 画面在 Stage L 变了 | 记 FAIL，核对是否误刷 T0b-Apply/旧包 |
| 需要回退 | 删 `SELECT.TXT`、移除 `LOOKS*.BIN`，回到“当前表 + 内置四档”，**不需要刷机**；怀疑包本身才刷回 T0/stock（需用户授权与额度） |

---

## 5. 文档同步

- `docs/plans/ROADMAP-longterm.md`：在 P4.1 状态区新增 **T0b-L 首轮状态（2026-11-23）**：候选包已构建（t56，sha `0edf2efb…`）、t54 审计 PASS_WITH_FINDINGS、28/28、可申请第 4 张卡、**未上卡**、额度 3/12 不变；下一步 T0b-Apply；Stage L 只验记录。
- `C:\Users\<user>\Desktop\EM10FW-进度.md`：P4.1 段落与表行更新为“T0b-L 候选已过审、可申请第 4 张卡、未上卡、3/12”；下一步仍为 T0b-Apply；不写“验收通过”。

---

## 6. 边界与未证（不得写成已证）

1. **fileif 仍是 mock**：真实 `fopen/fread/fclose` 的返回码、短读语义、栈帧未验证。
2. **E=02/09/0A/0B 未各跑一例**：模拟覆盖了这些分支，但未逐码单独复现。
3. **“下一张才可见”沿用 T0 结论**：Stage L 不 apply，画面不变是设计；Stage A 的时序仍待真机。
4. **盘符/挂载/SELECT 编码/EXIF 共存**：均待真机。
5. **读回工具未扩**：`build/_uc.py` 的 40 B 截断会让 96 B 记录读不全；上卡前必须先解决。
6. **未上卡**：本报告不构成“已上卡/已验收”。

---

## 7. 复查命令

```bash
sha256sum build/T0bL.BIN build/T0bL.model.json build/T0bL.allow.json build/T0bL.flow.sim.json
python tools/model_gate.py --model build/T0bL.model.json
python tools/audit_beta_pack.py build/T0bL.BIN
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
python tools/second_verify.py build/T0bL.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/T0bL.allow.json
python tools/verify_caps.py --pkg p4t0l --bin build/T0bL.BIN
python tools/t0bl_flow_sim.py          # 28 例；会写 build/T0bL.flow.sim.json
```

---

## 8. 本报告变更的文件

- 新增 `docs/map/T0bL-ROUND1-REPORT.md`（本文件）。
- 更新 `docs/plans/ROADMAP-longterm.md`、`C:\Users\<user>\Desktop\EM10FW-进度.md`。
- 未改 `build/T0bL.BIN`、`build/T0bL.model.json`、`build/T0bL.allow.json`、`build/T0bL.flow.sim.json`、t51/t52/t53/t54 产物；未构建、未刷机、未写卡、未推送。
