# HSL B0-P1 只读探针审计（t165）

> **2026-11-26 t167 复审**：t166 的 F1（REC 段尾/对齐）已修复，见 §12；§0–§11 保留 t165 对旧包（sha `51da30ca…`，165 B 桩）的原审计记录。凡与本附注冲突处，以 §12 为准。

> 审计对象：`build/HSL_BP1.BIN`（t164 构建）
> 审计范围：只读审计；不改包、不写卡、不刷机、不碰菜单/索引表
> 审计方式：独立解码 payload、重解桩与 APP1 写手、重跑门禁与 libsim、核对合成值；om-emu 只作为边界记录
> 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 未证

## 0 结论

**PASS_WITH_FINDINGS（无 blocking）**。

- 165 B H1 桩确实只写本包 data 区与栈，**没有写 `out`、没有写 bit16、没有写 ctx**；没有 `call`，没有 publisher / fileif / uploader / MMIO 访问。
- REC / MODE / KEY / C0 / SUB / R38 的偏移与代码一致；保存槽 4 B 对齐；APP1 写手 328 B、EXIF 行 96 B，均与设计一致。
- 包本身可被独立复现：sha、三块容器、hook/stub/allow 范围、五门、libsim 134/134 全部通过。
- 但有三类非阻塞问题必须随包记录：
  1. **F1（medium）REC 只校验基址**：`0x605F2680` 只用 `0x603F0000 <= REC < 0x60662000` 判断，未校验 `REC+0x10` 仍在本段内，也未校验 REC 对齐；REC 落在段尾附近时，`movbu (16,a1),d3` 可能读到段外。
  2. **F2（low）0xFF 语义重叠**：`MODE=0xFF` 同时表示“REC 无效”，但若 REC 有效而 `rec+0x10` 本身是 0xFF，也会被读成“无效”，无法区分。
  3. **F3（low）UIDX 是 u16 回绕**：没有饱和；N 在 APP1 时取 `min(UIDX,16)`，环槽按 `&0xF` 回绕；长跑后计数会回绕，模型只测了环槽回绕，没测 u16 回绕。
  4. **F4（low）`app1_bad` 的“字段全 .”只在全新模板上成立**：哨兵坏时走模板拷贝，而模板在上一张成功照片后已被写入字段文本；同一张卡上第二次运行不能指望看到全点。
  5. **F5（info）CAPS 5/5 是 BP1 专用档**：release 默认档 9/11 失败是预期（缺 tone/matrix/chroma/UI/P40b/SD 等 release 项），不能把 5/5 当作 release 验收，也不能把专用档说成“放宽了生产门”。

结论：**可以进入下一轮“真机只读探针”讨论，但本包仍是模拟器包；真机是否执行、REC 是否总在段内、14 个 ART 子模式是否都读到 O，仍未证。**

## 1 审计对象与门禁

| 项 | 值 |
|---|---|
| 包 | `build/HSL_BP1.BIN`，69,599,232 B |
| sha256 | `51da30ca0428cc1b5d778838f7d2e1e47c00753e64e36c219daf26de15e7a498` |
| 模型 | `build/HSL_BP1.model.json`，4,599 B，9 predictions / 3 readable |
| allow | 5 段：`0x604B9754` 5 B、`0x604F8F4E` 8 B、`0x605F2680` 165 B、`0x605F2470` 328 B、`0x605F2A00` 272 B |
| 数据区 | `0x605F2A00..0x605F2B10`（272 B） |
| 代码区 | H1 桩 `0x605F2680..0x605F2725`；APP1 写手 `0x605F2470..0x605F25B7`；`0x605F2600..0x605F2680` 为 P40b 保留区，未被本包改写 |

门禁实跑（全部 rc=0，除特别说明）：

| 门 | 结果 |
|---|---|
| `model_gate.py --pkg build/HSL_BP1.BIN` | `MODEL_OK`，9 预测 / 7 可读出 |
| `audit_beta_pack.py build/HSL_BP1.BIN` | `[OK]`，len 69,599,232，hook=8414，m0/matrix 不变 |
| `check_stub_region.py --target 0x605F2680 --caller 0x604B9754 --need 165` | `STUB_OK`，余量 457,088 B |
| `check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 328` | `STUB_OK`，余量 457,616 B |
| `patch_check.py --run build/HSL_BP1.BIN ...` | `ALL PASS`（2 insert / 2 reach） |
| `patch_check.py --jump ...`（H1、APP1 分两次） | 两次均 PASS |
| `second_verify.py --allow build/HSL_BP1.allow.json` | `PASS block=0 warn=0`，34 runs / 555 B，tone 窗口不变 |
| `verify_caps.py --pkg hsl_bp1` | `CAPS_OK 5/5` |
| `verify_caps.py` 默认 release 档 | `CAPS_FAIL 9/11`（预期：本包不是 release 包） |
| `verify_hsl_bp1_sim.py` | `134/134`，`closed=true` |

## 2 H1 桩是否真的只读

独立反汇编 `0x605F2680..0x605F2725`：

- 入口 `add -32,SP`；保存 `d1@4 d2@8 d3@12 a0@16 a1@20 a2@24 a3@28`（全部 4 B 对齐）；尾 `add 32,SP`。
- 没有一条 `dd`（call）；没有 `mov 0x9E00xxxx,aX`；没有 `movbu/movhu/mov ... (out)`；没有 publisher / fileif / uploader 调用。
- 所有写只落在 `0x605F2A00..0x605F2B10` 的 data 区：
  - `O = *(ctx+0x3C0)` → data+8；
  - `REC = *(ctx+4)` → data+0xC；
  - `MODE = u8[REC+0x10]` → data+0x10；
  - `KEY = *(ctx+8)` → data+0x14；
  - `C0 = u16[ctx+0x0C]` → data+0x18；
  - `SUB = u16[ctx+0x1C]` → data+0x1A；
  - `R38 = *(a2+0x38)` → data+0x1C；
  - `UIDX` 自增与 16×8 B 环槽写。
- 尾部恢复寄存器后重放原三条指令 `add a3,a1 / mov (a1),d0 / cmp 0,d0`，跳到 `0x604B9759`；`a1` 的入口值 0x3C0 被保留/恢复，重放后仍指向 `ctx+0x3C0`，与 stock 一致。
- 结论：**只读成立**（只读固件内存 + 写自身 data/栈），不是“只读整个系统”；相机侧 `out` 与 ctx 没有被本桩写。

## 3 REC / MODE 语义与 F1

`0x605F2680` 的 REC 检查是：

```text
d2 = *(ctx+4)
d3 = 0xFF
if d2 == 0: goto Lmode
if d2 < 0x603F0000: goto Lmode
if d2 >= 0x60662000: goto Lmode
d3 = u8[d2+0x10]
Lmode: data+0x10 = d3
```

因此：

- REC 为空 → `MODE=FF`；
- REC 落在段 3 外 → `MODE=FF`；
- REC 在段 3 内 → 读 `rec+0x10` 的低 8 位。

**F1**：检查只覆盖 `REC` 本身，没有覆盖 `REC+0x10`。若 REC 落在 `[0x60661FF0, 0x60662000)`，读 `rec+0x10` 会越过段尾；若 REC 未对齐，读到的也可能是错误字节。该指针来自 `ctx+4`，正常记录应在记录池内、不太会落在段尾，但本包声称“越界不 deref”时，应按 `REC+0x10 <= 0x60662000` 和 4 B 对齐来断言，或至少把限制写进 probe 文档。最小修复：

```text
if d2 == 0 -> FF
if d2 < 0x603F0000 -> FF
if d2 >= 0x60661FF0 -> FF        # t167 修复：严格半开；最后可读 4B 对齐点 0x60661FEC
if d2 & 3 -> FF                    # 可选
else read u8[d2+0x10]
```

并补一个 `rec = 0x60661FF8` 的模拟用例（应返回 FF 且不 fault）。F1 不阻塞当前“可审计性”，但阻塞“REC 段尾安全”这句话。

## 4 APP1 写手与 EXIF 行

独立反汇编 `0x605F2470..0x605F25B7`：

- 复刻 stock `mov a0,(28,SP)`、`add -32,SP`；保存 d1..d3/a0..a3。
- 读 data+0 哨兵；正常时用 HX 在 `0x605F2595` 把 M/K/O/C0/SUB/R/N 写进 `data+0x20` 的 96 B 模板；异常时走 `Lcopy`，直接拷贝模板。
- 把 24 dword（96 B）从 `data+0x20` 复制到 `0x61894CA4`（UserComment +0x14），避开了 `+0..+7` 的 k/key 和 `+0x10..13` 的 B73。
- 清 `UIDX/N`；恢复 a0；`d0 = a0+0xBC`；跳到 `0x604F8F56`。
- 输出行固定 96 B：`B0P1 M=.. K=........ O=........ C0=.... SUB=.... R=........ N=..`；H1 每 4 次命中写一行（`(CNT&3)==0` 的旧版逻辑已改为当前实现，见 §5）。

**F4**：`app1_bad`（哨兵坏）走模板拷贝，理论上“字段全 .”；但模板在上一张成功照片后已经被写入字段文本，下一次哨兵坏时复制到 EXIF 的是**上一次的字段值**，不是点。只在全新构建/第一次运行时成立。建议：哨兵坏时清零模板，或明确文档写“可能残留上一张字段”。不阻塞正常路径。

## 5 libsim 134/134 自洽性

`build/HSL_BP1.BIN.sim.json` 在审计前后字节相同（sha `86c70699…`），说明审计没有改动产物；`verify_hsl_bp1_sim.py` 重跑 134/134，`closed=true`。

关键合成值（`h1_mode3`）：

```text
O   = CAFEB0BA
REC = 605E0000
MODE= 03
KEY = 0BADF00D
C0  = 0DF0
SUB = 0304
R38 = 81234567
UIDX= 0001
ring= [O][SUB][MODE][seq] = CAFEB0BA 0304 03 01
```

`app1_mode3` 输出：

```text
B0P1 M=03 K=0BADF00D O=CAFEB0BA C0=0DF0 SUB=0304 R=81234567 N=03
```

这与 H1 写入的 data 区逐字段一致；`h1_rec_null` / `h1_rec_out` 都得到 `MODE=FF` 且不 fault；`app1_bad` 在全新模板上得到全点。134 项里包含“静态无 call / 无 MMIO / EXIF 只写一次”的检查，故“合成值自洽”成立。

**F2**：`MODE=FF` 既表示“REC 无效”，又是 u8 的合法值。当前已知族只有 `00/03/0E`，0xFF 不应出现在合法记录中；但若记录被踩坏成 0xFF，探针无法区分“指针无效”与“族字节异常”。低风险，建议加 `MODE_VALID` 位或在文档中写“0xFF 统一按未取到处理”。

**F3**：`UIDX` 是 u16 自增（`movhu (4,a0),d1; add 1; movhu d1,(4,a0)`），没有饱和；`N=min(UIDX,16)`，环槽 `(UIDX&0xF)` 回绕。长跑 65,536 次后 UIDX 回到 0，环槽仍然按 16 回绕；模型只测了“第 17 次回到 slot 1”，没测“u16 回绕到 0”。不影响短探针，但应写进限制。

## 6 om-emu 边界

`.tmp/hsl_bp1/omemu_bp1.json`：5 个 patch / 555 B；stock main sha `309682c0…` → patched `95b26205…`。

`.tmp/hsl_bp1/pc_hits2.json`：400 次断点全部停在 `0x8a100007`（HLE stub），H1 桩 0 次。

`.tmp/hsl_bp1/omemu_bp1_trace.json`：4,776,914 条指令；计数 H1=0、stub=0、APP1=0、caller 0x604B974D=0、consumer=0；state 0x108；watch 0。

这只能说明“本模拟器这一会话不执行该路径”，**不是固件不执行的证据**；探针文档已如此写。边界正确，不构成“动态已证”。

## 7 CAPS 5/5 与 release 9/11 的差异

`verify_caps.py --pkg hsl_bp1` 是 5 项 BP1 专用档：

1. stub_integrity（两处 hook 的 jmp/tail）；
2. stub_region_legal（3 段：H1/APP1/data）；
3. sd_api_intact 6/6；
4. no_out_of_scope（555 B / 34 runs，恰好落在 5 个 allow 范围）；
5. layout（data 偏移、环槽、模板、EXIF 96 B）。

默认 release 档是 11 项，失败 9/11，因为本包没有 release 需要的 tone/matrix/chroma/UI/P40b/SD 等钩与特征；这是**预期差异**，不是“专用档放宽了生产门”。专用档只回答“这个 BP1 包是否只改了该改的 5 段”，不回答“能否作为 release 包”。

## 8 Findings

| id | 级别 | 问题 | 最小修复 |
|---|---|---|---|
| F1 | medium | REC 只校验基址，未校验 `REC+0x10` 与对齐；段尾 REC 可能越界读 | 增加 `REC+0x10 <= 0x60662000` 与对齐检查；补 `rec=0x60661FF8` 用例 |
| F2 | low | `MODE=FF` 同时表示 REC 无效与合法 u8 值 0xFF | 加 valid 位，或文档明确 0xFF 统一按未取到 |
| F3 | low | UIDX u16 回绕、无饱和；N/环槽长跑语义未测 | 文档写限制；或饱和到 0xFFFF |
| F4 | low | `app1_bad` 在已有成功拍摄后可能复制上一张字段而不是全点 | 哨兵坏时清模板，或文档写“可能残留上一张字段” |
| F5 | info | CAPS 5/5 是专用档，非 release 验收 | 报告/文档明确写出，避免被误读 |

无 blocking。审计未发现：

- 桩写 out/bit16/ctx；
- 桩调用 publisher/fileif/uploader；
- 桩做 MMIO；
- APP1 写手越过 96 B 或写到 k/key；
- 包改了 allow 之外的段（34 runs/555 B 全部在 5 段内）；
- 包改动了 P40b `0x605F2600..0x605F2674`。

## 9 结论与下一步

- **可以进入“B0-P1 真机只读探针”讨论**：本包的结构、只读边界、EXIF 写手、门禁与 libsim 都足以支撑一次真机只读试验。
- **不能**把本包说成“已证明 ART 下 O 非 0”：真机执行、14 个 ART 子模式、REC 是否总在段内都未证。
- 上卡前建议先做 F1 的段尾检查修复（成本很低），并在 probe 文档写明 F2/F3/F4 的解释边界。
- 下一轮优先级：① 真机只读（14 子模式 ×2 张，读 O/REC/MODE）；② 若 O 全 0 则 B 方案作废；③ 若有子模式 O 非 0，再讨论 B1 clone（B0 的 `+0x18/+0x1A/+0x14C` 等仍未证，不能直接 clone）。

## 10 复现

```bash
python tools/model_gate.py --pkg build/HSL_BP1.BIN
python tools/audit_beta_pack.py build/HSL_BP1.BIN
python tools/check_stub_region.py --target 0x605F2680 --caller 0x604B9754 --need 165
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 328
python tools/patch_check.py --run build/HSL_BP1.BIN .tmp/hsl_bp1/check.json
python tools/patch_check.py --jump 0x604B9754 0x605F2680 --blob build/HSL_BP1.BIN
python tools/patch_check.py --jump 0x604F8F4E 0x605F2470 --blob build/HSL_BP1.BIN
python tools/second_verify.py build/HSL_BP1.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BP1.allow.json
python tools/verify_caps.py --pkg hsl_bp1 --bin build/HSL_BP1.BIN
python tools/verify_hsl_bp1_sim.py
```

## 11 证据索引

- `build/HSL_BP1.BIN`、`build/HSL_BP1.model.json`、`build/HSL_BP1.allow.json`、`build/HSL_BP1.BIN.sim.json`
- `.tmp/hsl_bp1/BUILD-NOTES.md`、`bp1_stub1.dis`、`bp1_app1.dis`、`h1_mode3.json`、`app1_mode3.json`、`omemu_bp1.json`、`pc_hits2.json`、`omemu_bp1_trace.json`
- `docs/color/HSL-B-P1-PROBE.md`
- 审计脚本/输出：本报告 §10 命令；`134/134` 由 `verify_hsl_bp1_sim.py` 产生

---

## 12 t167 复审附注：t166 F1 修复

### 12.1 复审对象

| 项 | 值 |
|---|---|
| 包 | `build/HSL_BP1.BIN`，69,599,232 B |
| sha256 | `d444dc5355e97ac9d34b2e023b031abf62e9d80825de930d86bc512309872c3c` |
| 桩 | 173 B（`0x605F2680..0x605F272D`；旧 165 B） |
| 尾跳 | `0x605F2728` → `0x604B9759` |
| allow | 5 段：hook 5 / hook 8 / 桩 173 / 写手 328 / data 272 |
| 模型 | `build/HSL_BP1.model.json`，5,639 B，11 predictions / 3 readable |
| libsim | `205/205`，`closed=true` |

### 12.2 F1 修复的字节级确认

独立解码 payload（`.tmp/hsl_bp1/HSL_BP1.decoded.bin`）并反汇编 `0x605F2680`：

```text
605f2697  f1 7d        add a3,a1
605f2699  75           mov (a1),d1
...
605f269d  f8 0b 04     mov (4,a3),d2        ; REC
605f26a0  f8 18 0c     mov d2,(12,a0)
605f26a3  2f ff 00     mov 0xff,d3
605f26a6  aa 00        cmp 0x0,d2
605f26a8  c8 1f        beq 0x605f26c7       ; REC==0 -> MODE=FF
605f26aa  fc ca 00 00 3f 60  cmp 0x603f0000,d2
605f26b0  c0 17        blt 0x605f26c7       ; REC<0x603F0000 -> FF
605f26b2  fc ca f0 1f 66 60  cmp 0x60661ff0,d2
605f26b8  c2 0f        bge 0x605f26c7       ; REC>=0x60661FF0 -> FF
605f26ba  88           mov d2,d0
605f26bb  f8 e0 03     and 0x3,d0
605f26be  a0 00        cmp 0x0,d0
605f26c0  c9 07        bne 0x605f26c7       ; REC 未 4B 对齐 -> FF
605f26c2  f1 e9        mov d2,a1
605f26c4  f8 4d 10     movbu (16,a1),d3     ; 只有通过四道检查才 deref
605f26c7  f8 5c 10     movbu d3,(16,a0)     ; MODE
```

四道检查与任务口径一致：

1. `REC != 0`；
2. `REC >= 0x603F0000`；
3. `REC < 0x60661FF0`（等价 `REC+0x10 < 0x60662000`，严格半开）；
4. `(REC & 3) == 0`。

因此：

- `REC = 0x60661FF0` → `bge` → `MODE=0xFF`，不 deref；
- `REC = 0x60661FEC` → 通过，读 `0x60661FFC` 的 1 字节（段内最后一个 4 B 对齐可读点）；
- `REC = 0x60661FF8` → `bge` → `0xFF`，不 deref；
- 未对齐（如 `0x605E0002`）→ `FF`；
- 空/段外 → `FF`。

保存槽仍为 `d1@4 d2@8 d3@12 a0@16 a1@20 a2@24 a3@28`，全部 4 B 对齐，frame `0x20`；尾跳 `0x605F2728` 到 `0x604B9759`。桩仍然没有 `call`、没有 out/bit16/ctx 写、没有 publisher/fileif/uploader/MMIO。

### 12.3 边界例的实测（libsim）

`verify_hsl_bp1_sim.py` 重跑 `205/205`，其中新增边界例的 data 区结果：

| 用例 | REC | 预期/实际 MODE | 结果 |
|---|---|---|---|
| `h1_rec_edge_max` | `0x60661FEC` | 读 `0x60661FFC` = `0x05` | MODE=5，无 fault，PC=0x604B9759 |
| `h1_rec_edge_ff0` | `0x60661FF0` | `0xFF` | MODE=255，无 fault |
| `h1_rec_edge_out` | `0x60661FF8` | `0xFF` | MODE=255，无 fault |
| `h1_rec_unaligned` | `0x605E0002` | `0xFF` | MODE=255，无 fault |
| `h1_rec_null` | `0x0` | `0xFF` | MODE=255，无 fault |
| `h1_rec_out` | `0x70000000` | `0xFF`，不 deref | MODE=255，无 fault |

`h1_rec_edge_max` 的 `0x05` 不是“合法族”，只是证明 `0x60661FEC` 仍可安全读；它不代表该字节在真机上是 0x05。这个用例的语义应这样读，不能写成“最后可读点必须读 05”。

205 项覆盖：`h1_mode0/3/0e` 各 17、`h1_rec_null` 17、`h1_rec_out` 3、`h1_wrap` 17、`h1_rec_edge_max/ff0/out/unaligned` 各 17、`app1_mode0/3/ff` 各 9、`app1_bad` 7、`static` 15；全部 true。

### 12.4 APP1 写手 / EXIF 未变

`0x605F2470..0x605F25B8`（328 B）仍：

- 复刻 `mov a0,(28,SP)`、`add -0x20,SP`；
- 哨兵 `u32[0x605F2A00]==0xDEADBEEF`；
- `0x605F2558 mov 0x61894CA4,a0` + `0x605F255E mov 0x18,d1`（24 dword = 96 B）；
- 尾 `0x605F2590 jmp 0x604F8F56`；
- `HX` 仍在 `0x605F2595`，写手总长 328 B。

EXIF 行仍是 `B0P1 M=.. K=........ O=........ C0=.... SUB=.... R=........ N=..`，96 B，从 `0x61894CA4` 起，避开 `k/key +0..7` 与 B73 `+0x10..13`。

### 12.5 门禁与 libsim

| 项 | 结果 |
|---|---|
| `model_gate --pkg` / `--model` | MODEL_OK，11 predictions / 3 readable |
| `audit_beta_pack` | `[OK]`，hook=8414，m0 未改 |
| `check_stub_region` H1 173 / APP1 328 | STUB_OK，457,088 / 457,616 B |
| `patch_check --run` | ALL PASS（2 insert / 2 reach） |
| `patch_check --reach` H1 / APP1 | PASS ×2 |
| `patch_check --jump` H1 / APP1 | PASS ×2（`--blob` 必须用解码 payload；用容器会报 “非 DC 远跳”） |
| `second_verify --allow` | PASS block=0 warn=0，34 runs / 563 B，tone 未改 |
| `verify_caps hsl_bp1` | CAPS_OK 5/5 |
| `verify_caps` 默认 release | CAPS_FAIL 9/11（预期；本包不是 release） |
| `verify_hsl_bp1_sim.py` | 205/205，closed=true |

### 12.6 复审 findings

| id | 级别 | 问题 | 处理 |
|---|---|---|---|
| G1 | low | 元数据陈旧：`build/HSL_BP1.model.json` 的 `title`/`model` 仍写 165 B，BUILD-NOTES §1/§2 仍是旧 sha `51da30ca…`/165 B/134；实际是 173 B/205/新 sha。 | 只改说明，不改包；下次构建同步 model/BUILD-NOTES 头部。 |
| G2 | info | `h1_rec_edge_max` 的 MODE=5 是“段内最后一个可读点”的任意字节，不是族语义。 | 报告/模型写清，不能把这个 5 当真实族。 |
| G3 | info | `patch_check --jump` 的 `--blob` 若传容器会失败；本次用 `.tmp/hsl_bp1/HSL_BP1.decoded.bin` 才 PASS。 | 复现命令固定为解码 payload。 |

**F1 状态：已修复。** 旧 t165 的 F1（只校验基址、未校验 REC+0x10/对齐）不再成立；t165 的 F2/F3/F4/F5 仍按原记录保留（0xFF 语义、UIDX 回绕、app1_bad 模板残留、CAPS 专用档），不属于本次 F1 修复范围。

### 12.7 复审结论

**PASS_WITH_FINDINGS（无 blocking）**：F1 的四条检查、173 B 桩、保存槽、tail、APP1 328 B/EXIF 96 B、205/205 sim、五门+CAPS 5/5 均已独立复核。唯一新 finding 是**元数据陈旧（G1 low）**，不影响包行为。该包仍是模拟器包：真机执行、14 个 ART 子模式、O 是否非 0 均未证；上卡仍应按 probe 文档进行，不能把本复审当作真机证据。

### 12.8 t167 复现

```bash
sha256sum build/HSL_BP1.BIN
python tools/model_gate.py --pkg build/HSL_BP1.BIN
python tools/model_gate.py --model build/HSL_BP1.model.json
python tools/audit_beta_pack.py build/HSL_BP1.BIN
python tools/check_stub_region.py --target 0x605F2680 --caller 0x604B9754 --need 173
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 328
python tools/patch_check.py --run build/HSL_BP1.BIN .tmp/hsl_bp1/hsl_bp1_check.json
python tools/patch_check.py --reach 0x604B974D 0x604B9754
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E
python tools/patch_check.py --jump 0x604B9754 0x605F2680 --blob .tmp/hsl_bp1/HSL_BP1.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2470 --blob .tmp/hsl_bp1/HSL_BP1.decoded.bin
python tools/second_verify.py build/HSL_BP1.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BP1.allow.json
python tools/verify_caps.py --pkg hsl_bp1 --bin build/HSL_BP1.BIN
python tools/verify_caps.py --bin build/HSL_BP1.BIN   # 预期 9/11 FAIL
python tools/verify_hsl_bp1_sim.py                    # 205/205
```

