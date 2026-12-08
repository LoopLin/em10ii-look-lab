# HSL-B-P1：B0-P1 只读 ART 上下文探针（rec=*(ctx+4) 的家族字节）

状态：**已构建、libsim 205/205、已写第 13 张卡，等待用户刷机；未替用户刷机**。产物 `build/HSL_BP1.BIN`
（sha256 `d444dc5355e97ac9d34b2e023b031abf62e9d80825de930d86bc512309872c3c`，69,599,232 B；卡 `L:\DCOLYMP\E1209999.BIN` 回读一致，额度 13/24）。

## 1 为什么做 B0-P1

- B0-P0（`docs/color/HSL-B-P0-PROBE.md`）真机 18 张全是 `M=S / C1=00 / O=0`：在 `0x604B9754`
  处看到的一直是**标准上下文**，`ctx+0x10 == 3`（ART 桶）一次都没出现。
- t155 的订正：ART 家族判据不在 `ctx+0x10`，而在**记录**上 ——
  `rec = *(ctx+4)`，家族字节是 `u8[rec+0x10]`（`docs/map/ctx-schema.md:93` 的 `axis_tbl` 在 rec+0x10；
  `docs/color/HSL-ENTRY-CENSUS.md:11` 的帧 consumer `0x604B500E` 按 `u8[rec+0x10]` 分派：0/0x0E=标准、3=ART）。
- 所以 B0-P1 在同一钩点读 `rec` 与 `u8[rec+0x10]`，用一包只读探针回答：
  **ART 档能不能在这个钩点读到 0x03、rec 是否落在段 3 之内。**

## 2 包结构（相对 stock 的全部改动）

| 项 | 地址 | 长度 | 说明 |
|---|---|---|---|
| 钩 H1 | `0x604B9754` | 5 B | 原 `F1 7D 71 A0 00`（add a3,a1 / mov (a1),d0 / cmp 0x0,d0）→ `DC <disp32>` |
| 只读桩 | `0x605F2680` | 165 B | 采集后原样复刻三条指令，`jmp 0x604B9759` |
| 钩 APP1 | `0x604F8F4E` | 8 B | 原 `43 1C F1 D0 FA C0 BC 00` → `DC <disp32>` + `CB CB CB`（nop 填充） |
| APP1 写手 | `0x605F2470` | 328 B | 96 B 行写 EXIF UserComment，随后 24 字拷模板、清 UIDX/N，`jmp 0x604F8F56` |
| 数据区 | `0x605F2A00` | 272 B | 哨兵 + 字段 + 96 B 模板（`0x605F2A20`）+ 16×8 B 环（`0x605F2A80`） |

钩字节：`0x604B9754` = `dc 2c 8f 13 00`，`0x604F8F4E` = `dc 22 95 0f 00 cb cb cb`。

### 2.1 桩采集的字段

桩内**没有 call**（`b'\xdd'` 在 165 B 内 0 处），不写 out、不置 bit16、不读 MMIO、不碰 fileif、不改 ctx。

| 字段 | 数据区偏移 | 来源 |
|---|---|---|
| `O` | `+0x08` | `*(ctx+0x3C0)`（=`*(a1)`，a1 = 0x3C0 + a3） |
| `REC` | `+0x0C` | `*(ctx+4)`，原样记录，不做解释 |
| `MODE` | `+0x10` | `u8[REC+0x10]`；REC==0 或不在段 3 内时**不 deref**，记 `0xFF` |
| `KEY` | `+0x14` | `*(ctx+8)` |
| `C0` | `+0x18` | `u16[ctx+0x0C]`（模式 id） |
| `SUB` | `+0x1A` | `u16[ctx+0x1C]`（子模式码） |
| `R38` | `+0x1C` | `*(R+0x38)`，R = obj = a2 |
| `UIDX` | `+0x04` | H1 命中序号（1 基，u16） |
| 环 | `+0x80` | 16 × 8 B：`[O u32][SUB u16][MODE u8][seq u8]`，槽 = `(UIDX+1) & 0xF` |

REC 的合法窗口取**段 3** `[0x603F0000, 0x60662000)`（内容池/记录池都在这一段）。真实家族字节只有
`00 / 03 / 0E` 三种，`0xFF` 是“未取到”，两者可区分。

### 2.2 EXIF 行

`0x61894CA4` 起 96 B（UserComment +0x14），64 字符正文 + 右补空格：

```
B0P1 M=.. K=........ O=........ C0=.... SUB=.... R=........ N=..
```

字段偏移：`M` 7（2 hex）、`K` 12（8）、`O` 23（8）、`C0` 35（4）、`SUB` 44（4）、`R` 51（8）、`N` 62（2）。
`N = min(UIDX, 16)`，写完整行后把 `UIDX`/`N` 清零；不 memset、不碰 `0x61894C90..97` 的 `k/key`、
不动 APP1 段长 `0xA3FE`。哨兵 `u32[0x605F2A00] == 0xDEADBEEF` 被破坏时**只整块拷模板**（字段全 `.`）。

## 3 与任务书/设计的偏差（4 条，均有理由）

| # | 偏差 | 理由 |
|---|---|---|
| D1 | 数据区布局：模板放 `0x605F2A20`、环放 `0x605F2A80` | 设计要求“模板 + 16×8 环”从 `0x2A40` 起会溢出 `0x2B10`（16 B） |
| D2 | 环记录改成 `[O][SUB][MODE][seq]` | 任务书写的 `[O!=0][K][C0][C1][R38bit28|count]` 在 8 B 里塞不下全 O；字段区与 EXIF 行已有 K/C0/R38 |
| D3 | `MODE` 无效统一写 `0xFF`（不写 `FFFFFFFF`） | 数据区字段是 1 B；`FF` 与真实家族 `00/03/0E` 可区分，文档口径一致 |
| D4 | 写手的 `M` 直接打 `u8[rec+0x10]` 的 2 hex | 本包不需要 B0-P0 那种 A/S 派生（家族字节就是要原样看） |

另有两条实现细节：桩的保存槽必须 4 字节对齐（初版按 2 B 间隔存 d1/d2/d3 被 libsim 抓到——`mov d1,(4,sp)`
写 4 B，`mov d2,(6,sp)` 覆盖了 d1 的高半；已改为 `(4,8,12,16,20,24,28,sp)`、帧 `0x20`）；
`N` 由写手现算而不是桩里存（桩要压在 165 B 内）。

## 4 静态门（全部在本 BIN 上实跑）

| 门 | 命令要点 | 结果 |
|---|---|---|
| model_gate | `--pkg build/HSL_BP1.BIN` | `MODEL_OK` 预测 9 条 / 可读出 3 个 |
| check_stub_region（桩） | `--target 0x605F2680 --caller 0x604B9754 --need 165` | `STUB_OK`（段 3，余量 457,088 B） |
| check_stub_region（写手） | `--target 0x605F2470 --caller 0x604F8F4E --need 328` | `STUB_OK`（段 3，余量 457,616 B） |
| audit_beta_pack | `build/HSL_BP1.BIN` | `[OK] hook=8414`，m0 未改动 |
| patch_check `--run` | inserts 2 / reaches 2 | `[ALL PASS]`（两条 reaches 均线性可达，无跳过分支） |
| patch_check `--reach` | `0x604B974D→0x604B9754`、`0x604F8F4E→0x604F8F4E` | 两条 `[PASS]` |
| patch_check `--jump` | 两条钩→目标，`--blob` 用解码 payload | 两条 `[PASS]` |
| second_verify（裸跑） | `--base stock` | `PASS(block=0, warn=34)`（全是“新落点不在已知表”） |
| second_verify（allow） | `--allow build/HSL_BP1.allow.json` | `PASS(block=0, warn=0)` |
| 独立覆盖自检 | 逐字节 diff stock vs 本包 payload | 差异 **555 B**，落在 5 个声明区之外 **0 B**；payload 头相同 |
| 32 位引用扫描 | 全镜像 LE32 扫入两钩窗口 | `H1: 0`、`APP1: 0` |
| caps profile | `--bin build/HSL_BP1.BIN --pkg hsl_bp1` | **`CAPS_OK 5/5`** |
| caps 回归 | 默认 release profile 跑本 BIN | `CAPS_FAIL 9/11`（未放宽）；`--pkg hsl_bp0` 仍 5/5 |

## 5 libsim（`tools/verify_hsl_bp1_sim.py`）

`closed=true`，**134/134 项**：

- `h1_mode0 / h1_mode3 / h1_mode0e`：rec 有效、`rec+0x10` = 00 / 03 / 0E → 字段区、环槽
  （`(UIDX+1)&0xF`）、`UIDX`、寄存器复原、`PC=0x604B9759`、`d0 == O` 全部对齐。
- `h1_rec_null`：`rec=0` → `MODE=FF`，不 deref。
- `h1_rec_out`：`rec=0x70000000`（image 外且不映射）→ `MODE=FF` **且不 fault**（真的没 deref）。
- `h1_wrap`：`UIDX` 预置 0x11 → 环槽 2。
- `app1_mode0 / mode3 / modeff`：实出
  `B0P1 M=00 K=0BADF00D O=CAFEB0BA C0=0DF0 SUB=0304 R=81234567 N=03`（M=03/FF 同理），
  `d0 = a0+0xBC`、`a0` 复原、`PC=0x604F8F56`、`UIDX`/`N` 清 0。
- `app1_bad`：哨兵破坏 → EXIF 行等于模板本身（字段全 `.`）。
- `static`：钩字节、桩内无 `dd`、桩内含段 3 上下界常量、写手头 `431cf8fee0`、写手内 `EXIF` 只出现 1 次、
  模板 `0x605F2A20` ≥5 次、两条尾跳目标、哨兵比较。

## 6 om-emu（带 --patch）

- `python tools/omemu_patch.py .tmp/hsl_bp1/hsl_bp1_blk.patch .tmp/hsl_bp1/omemu_bp1.json` →
  5 patches / 555 B，`stock_sha256 309682c0…`，`patched main sha256 95b26205…`（old 字节校验通过）。
- PC 断点探针（`tools/emu_pc_hits_patch.mjs`，H1 与桩两个断点）：1.5 s 引导 + 快门 50/120/300 ms，
  400 次停点**全在 `0x8a100007`**（会话自身的循环），`0x604B9754` / `0x605F2680` **0 命中**。
- 指令覆盖探针（`.tmp/hsl_bp1/omemu_bp1_probe.mjs`，PC 环 + 逐条计数）：**4,776,914 条指令**，
  `H1=0 / stub=0 / APP1=0`，连调用者区间 `0x604B974D..0x604B978F` 与 consumer `0x604790A2..0x6047915F`
  都是 0；会话状态全程停在 `0x108`。
- 结论（如实记录）：**本模拟器这一会话不执行该路径**（不是固件结论，也不是包的缺陷）。B0-P1 的判据只能
  由真机 28 张 ART + 18 张标准样张给出；模拟器侧只证明了“包能构建、钩在镜像里、桩/写手逻辑自洽”。

## 7 边界

- 只读探针：桩内无 call、不写 out、不置 bit16、不读 MMIO、不碰 fileif/uploader。
- **不动任何快捷菜单/机内菜单索引表**（前几代搬索引表导致效果表/索引表错位），不改 ctx 任何字段。
- 设计上只读；已写第 13 张卡（`CARD_OK sha=d444dc53…`），由用户手动刷机；不替用户刷机。
- 与 P40b/P1C/A′/P0S0B 共用 `0x605F2470..0x2B10` 地址段，属**独立包**，不可与它们叠加。

## 8 真机判读

1. 共 16 张，按顺序：第 1 张标准档（可能空白，作为 P0S0B 写手预热/对照）→ 第 2 张 Color Creator → 第 3–16 张 ART 14 个子模式各 1 张；每张都记下挡位名。
2. 读 EXIF UserComment 首行：ART 期望 `M=03`，标准期望 `M=00`/`M=0E`。
3. 若 ART 也全是 `M=00/0E` ⇒ F1：这个钩点的 rec+0x10 不是家族字节，ART 判据要另找入口。
4. 若 `M=FF` 占多数 ⇒ F2：`*(ctx+4)` 为空或不在段 3 内，t155 的 rec 语义需要复核。
5. `M` 恒为 `.` ⇒ F3：APP1 钩没命中或哨兵被清（探针失效，不是固件结论）。

## 9 t166 F1 修复：REC+0x10 的段尾与对齐校验

t165 审计的 F1（medium）：桩只校验 REC 基址落在段 3，没校验 `REC+0x10` 是否还在段内、也没校验对齐；
段尾附近（`REC` 逼近 `0x60662000`）会越界读，`REC` 非 4 B 对齐时读到的可能不是那个“字节”。

**修法（build_hsl_bp1.py）**：`REC_HI_SAFE = REC_HI - 0x10 = 0x60661FF0`，桩的四步校验为

```
mov 0xff,d3              ; 默认 M=FF（不 deref）
cmp 0,d2;    beq Lmode   ; REC == 0
cmp 0x603f0000,d2; blt Lmode
cmp 0x60661ff0,d2; bge Lmode   ; REC+0x10 >= 0x60662000（半开区间段末）
mov d2,d0; and 3,d0; cmp 0,d0; bne Lmode   ; 非 4B 对齐
mov d2,a1; movbu (16,a1),d3
```

新 BIN：`build/HSL_BP1.BIN` 69,599,232 B **sha256 `d444dc5355e97ac9d34b2e023b031abf62e9d80825de930d86bc512309872c3c`**；
H1 桩 165 → **173 B**（尾跳 `0x605F2728` → `0x604B9759`），写手仍 328 B，数据仍 272 B。

### 9.1 边界口径（任务书内部有一处矛盾，按规范句实现）

任务书的规范句是 `REC+0x10 < 0x60662000`，但同一句把 `REC=0x60661FF0` 标成“刚好可读”——
`0x60661FF0+0x10 = 0x60662000` 正是**半开区间的段末**，读它就是越界读（正是 F1 要防的那一下）。
本包按**规范句**实现严格上界 `REC < 0x60661FF0`，因此：

| REC | REC+0x10 | 结果 |
|---|---|---|
| `0x60661FEC` | `0x60661FFC` | 可读（段内最后一个 4 B 对齐点） |
| `0x60661FF0` | `0x60662000` | `M=FF`（越段末，不 deref） |
| `0x60661FF8` | `0x60662008` | `M=FF` |
| `0x605E0002` | — | `M=FF`（非 4 B 对齐） |

若审阅方要求 `0x60661FF0` 必须可读，上界需改成 `REC+0x10 <= 0x60662000`（会读段末那 1 个字节）。

### 9.2 复跑结果（全部在本 BIN 上实跑）

| 门 | 结果 |
|---|---|
| `model_gate` | `MODEL_OK 预测 11 条 / 可读出 3 个`（新增“REC 通过三条校验的比例 1.0”与“段尾敏感区张数 0”，falsifier 增 F5） |
| `check_stub_region` | `STUB_OK` ×2：`0x605F2680 --need 173`（余 457,088 B）、`0x605F2470 --need 328`（余 457,616 B） |
| `audit_beta_pack` | `[OK] hook=8414`，matrix 未改动 |
| `patch_check --run` | **[ALL PASS]** inserts 2/2 + reaches 2/2 |
| `patch_check --reach` | `0x604B974D→0x604B9754`、`0x604F8F4E→0x604F8F4E` 均 PASS |
| `patch_check --jump` | 两条均 PASS（`--blob` = 解码 payload） |
| `second_verify --base stock` | 裸跑 `PASS(block=0, warn=34)`；`--allow build/HSL_BP1.allow.json` → `PASS(block=0, warn=0)` |
| 独立逐字节 diff | 34 段 / **563 B**，全部落在 5 个声明区内，区外 0 B |
| 32 位绝对引用扫描 | 两个钩窗口 **0** 命中 |
| `verify_caps --pkg hsl_bp1` | **CAPS_OK 5/5**（同 BIN 默认 release profile `CAPS_FAIL 9/11`，未放宽；`--pkg hsl_bp0` 回归 5/5） |
| libsim | **205/205, closed=true**（新增 `h1_rec_edge_max` `0x60661FEC`→`M=05`、`h1_rec_edge_ff0` `0x60661FF0`→`FF`、`h1_rec_edge_out` `0x60661FF8`→`FF`、`h1_rec_unaligned`→`FF`；static 增 `stub_rec_lo/stub_rec_hi/stub_align`） |

om-emu 未随 F1 重跑：t164 那次覆盖探针 477 万条指令里 H1/stub 均 0 命中，改的是桩内部的边界判断，
不改变“本模拟器这一会话不执行该路径”的结论。
