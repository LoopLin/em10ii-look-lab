# HSL W3 APP1-only 设计审计（t221）

> **Status: superseded (2026-11-27)** — numeric-base audit. This W3 design was never built or flashed; the erroneous decimal-derived offsets were corrected.

- 任务：t221，审 t219 的 `docs/color/HSL-W3-APP1.md` 与 `build/HSL_W3.model.json`
- 范围：只审设计；未构建 BIN、未写卡、未刷机
- 结论：**FAIL**（1 个构建阻断，2 个 high，2 个 medium，2 个 low）
- 审计对象版本：`docs/color/HSL-W3-APP1.md` revision `6339ef48de3a4d39020647d6be73d221bccffa27e7febe8dac2534ff4e3847d8`（136 行/11,204 B）；model `build/HSL_W3.model.json`

## 1. 结论摘要

W3 的总体方向成立：HX=`0x60483209` 只读、零 call、零 out/ISP 写；HW=`0x604F8F4E` 的 8 B 窗口和 stock 语义正确；72 字符行、C=FF、B 低 4 位对 v1 的 X/O/F/D 目标够用。  
但设计稿的 **HW patch 字节串是 9 B，而窗口只有 8 B**：`DC <rel32> CB 00 00 00` 会覆盖返回点 `0x604F8F56` 的首字节。这不是措辞问题，按稿构建会写坏 stock 指令边界，必须先修。

另有两个 high：  
- “每张一行”实际是“每次 APP1 调用一行”；APP1 可能一枪调用两次（主图+缩略图），设计把 P02B 的“每张一次”当已证，写行数不能直接等于照片数。  
- deref 门只检查 X/O 基址，没有检查 `X+0x3938`、`O+0x30`、`O+0x10` 的段末上界；O 靠近段末时会越段读。

## 2. 逐项核对

### 2.1 HX `0x60483209`（9 B）——通过（设计级）

stock 实读：

```
0x60483209  47 04 82 92 27 4C 39 F1 7B   ; 9 B
0x60483212  DD EE 52 C0 ...              ; 下一条
```

5 条指令拆解：

| 偏移 | 字节 | 指令 |
| --: | :-- | :-- |
| +0 | `47 04` | `mov a1,(4,SP)` |
| +2 | `82` | `mov d0,d2` |
| +3 | `92` | `mov a0,a2` |
| +4 | `27 4C 39` | `mov 0x394c,a3` |
| +7 | `F1 7B` | `add a2,a3` |

- 9 B 窗口与返回点 `0x60483212` 一致；`DC <rel32>` + `CB` + `00 00 00` 正好 9 B。  
- 桩内重放这 5 条后跳 `0x60483212`，不会跳过 `a3` 的建立；这是正确的。  
- 桩只写 `D_X/D_L/D_NEW` 和 `I++`，不 call、不写 out/ISP、不 deref；`(4,SP)` 是 stock 自己会写的帧槽，重放它不算额外副作用。  
- 该钩只在安装器被调用时执行；boot 期若安装器不执行，桩不运行；若执行，桩本身无 deref。设计级 boot-safety 成立。  
- 仍需在构建时加“桩内无 `dc/dd`、无 `0x9E00xxxx`、无 `(out+*)` 写”的机器断言；设计稿已写，属构建门，不是本轮阻断。

### 2.2 HW `0x604F8F4E`（8 B）——窗口/重放通过，patch 长度失败

stock 实读：

```
0x604F8F4E  43 1C F1 D0 FA C0 BC 00   ; 8 B
0x604F8F56  42 20 ...                  ; 返回点首字节 42
```

- `43 1C` = `mov a0,(28,SP)`；`F1 D0` = `mov a0,d0`；`FA C0 BC 00` = `add 0xbc,d0`。  
- 重放 `mov a0,(28,SP)` 并重建 `d0=a0+0xbc` 是完整的；返回 `0x604F8F56` 正确。  
- **阻断**：设计表 §2 给 HW 的 patch 也是 `DC <rel32> CB 00 00 00`，按字节算是 **9 B**，不是 8 B。第 9 字节会写到 `0x604F8F56`，把返回点的 `42` 覆盖掉。  
- 正确写法应是 8 B 形式：`DC <rel32> CB CB CB`（或 `DC <rel32> CB 00 00`），并在构建时断言 `len(patch)==window`。  
- 这不是“实现时自然会修”的小问题：设计稿是构建唯一依据，且任务明确要求 8 B→`0x604F8F56`。

### 2.3 行格式 / 字段 / ctx / B

72 字符实际布局与 §5 表一致：

```
W3 n=00 B=0 X=00000000 O=00000000 F=00000000 D=00000000 R=0000 I=00 C=FF
```

- 72 字符 + NUL = 73 B，96 B EXIF 区足够；不 memset、不碰 `0x61894C90..97` 的设计与旧包同口径。  
- `B` 低 4 位覆盖 X 已知/O≠0/F 可读/D 可读，对 v1 的 `X/O/F/D` 目标够用。  
- `C=FF`、不加 HC 符合 captain 的 v1 裁定（只审 X/O/F/D）；这不是阻断。  
- 但文档自身不一致：§0 写“`B.bit4=0`”，§5 说只取低 4 位（bit4/bit5 省略），§4 的 `D_FLAGS` 又定义了 bit4/bit5，U5 还用 bit5 表示“首张空白”。低 4 位输出时 bit4/bit5 根本不可见；应统一为“B 只输出 bit0..3，bit4/bit5 不参与判读”，或改行宽。属 low/medium，不是阻断。

### 2.4 deref 门

设计只门：

- `X != 0`、`X ∈ [0x603F0000,0x60662000)`、`(X&3)==0`；
- `O = *(X+0x3938)` 后再门 `O != 0`、段内、4 B 对齐。

缺少**段末上界**：

- `X+0x3938` 是 4 B 读；`X` 最大只能到 `0x60662000 - 0x3938 - 4 = 0x6064D9B4`，否则 `X+0x3938` 越段。  
- `O+0x30` 4 B 读；`O` 最大只能到 `0x60662000 - 0x30 - 4 = 0x60661FCC`；`O+0x10` 同理更宽松。  
- 设计只检查 O 基址，不检查 `O+0x30`/`O+0x10`，O 靠近段末会读越界。  
- 需要把上界写进同一门，并在失败时写 `FFFFFFFF`、清 B 位、继续写行；这是 high，不是 only-cosmetic。

### 2.5 代码/数据区与互斥

设计：code `0x605F2600..0x605F2A00`，data `0x605F2A00..0x605F2B10`。  
任务问的 `0x605F2810..0x605F2A00` 在设计中是**代码/模板后的代码区**，不是 data；这一带与：

- P02B code `0x605F2610..0x605F29DC`、data `0x605F2A00..0x605F2B10`
- P02B_W code `0x605F2610..0x605F2969`、data `0x605F2A00..0x605F2B10`

重叠。设计已声明“互斥单用”，所以不是共存冲突；但任务/文档把 `2810..2A00` 叫 data 是地址口径错位，构建脚本若按任务地址放数据会落进代码岛。需要把“W3 data = 2A00..B10；2810..2A00 是 code”写成硬约束。属 medium。

### 2.6 “每张一行”与首张空白

设计 §3.4 写“HW 无条件写，每张一行”，U5 依赖“APP1 每张必被调用（P02B 已证每张一次）”。  
但本仓库已有反证边界：`docs/color/HSL-B3-P0-AUDIT-2.md` 的 G2 明确写“若真机 APP1 对一枪调用两次（主图+缩略图），第二次会覆盖第一行；一枪一行未证”。W3 没有新增每枪去重/独立行机制，只靠 `D_BUF` 写一行；因此：

- 行数 = **APP1 调用次数**，不等于照片数；  
- 一枪两次时第二行覆盖第一行，`n` 也会 +2；  
- 首张空白判据“HW 先于任何 HX”只在“安装器从未命中”时成立，不能区分“首张空白”与“所有行都空白”。  

这不是说 W3 不能做，而是设计稿把未证前提写成了已证，并且行语义会误导判读。应改为“每次 APP1 调用一行”，并加每枪/每次调用区分或至少把“行数=照片数”降为待证预测。属 high。

## 3. 通过项

- HX 9 B 窗口、5 条重放、返回 `0x60483212` 字节边界正确。  
- HX 桩零 call、零 out/ISP 写、零 deref，设计级 boot-safe。  
- HW 8 B 窗口、`mov a0,(28,SP)` + `d0=a0+0xbc` 重放语义正确（patch 长度另见 F1）。  
- 72 字符行、96 B 区、C=FF、B 低 4 位对 v1 目标够用。  
- `model_gate validate()` 通过（10 predictions / 4 observables）；但这只是结构校验，不是运行证据。  
- 互斥单用的总体原则正确；冲突点在地址口径（F4）。

## 4. Findings

| id | severity | 位置 | 问题 | 必须修 |
| :-- | :-- | :-- | :-- | :-- |
| F1 | **blocker** | `HSL-W3-APP1.md` §2 HW 行 | patch `DC <rel32> CB 00 00 00` 是 9 B，窗口 8 B；覆盖 `0x604F8F56` 首字节 `42` | 改为 8 B patch（`CB CB CB` 或 `CB 00 00`），构建断言长度=8 |
| F2 | high | §3.4 / U5 | “每张一行”实为“每次 APP1 调用一行”；一枪两次会覆盖；P02B“每张一次”未证 | 改行语义为 per APP1 call；加每枪区分或把行数=照片数降为待证 |
| F3 | high | §3.2 | 只门 X/O 基址，未门 `X+0x3938`、`O+0x30`、`O+0x10` 的段末上界 | 加 `X<=0x6064D9B4`、`O<=0x60661FCC` 等上界，失败写 FFFFFFFF 继续 |
| F4 | medium | §4 / 任务地址 | `0x605F2810..2A00` 是 code 不是 data；与 P02B/P02B_W 重叠；设计说互斥但口径错位 | 明确 code/data 两段地址；构建 allow 只按实际段 |
| F5 | low | §0 vs §5/§4 | B 1 hex 只输出 bit0..3，但 §0 说 bit4=0、D_FLAGS 定义 bit4/5、U5 用 bit5 | 统一 B 的位语义；bit4/5 不参与就删除 |
| F6 | low | §2.1 / §3.1 | HX 桩的 scratch 寄存器保存/恢复未列全；`(4,SP)` 重放虽属 stock，但需明确 | 在桩规格列出保存/恢复与帧槽清单 |

## 5. 验证命令

```text
python tools/model_gate.py --model build/HSL_W3.model.json
# MODEL_OK HSL_W3.model.json 10 predictions / 4 observables; exit 0

python - <<'PY'
# 读 stock 字节 / patch 长度 / 段末上界
# HX 47048292274c39f17b 9B match; HW 431cf1d0fac0bc00 8B match
# HW next byte @0x604f8f56 = 0x42
# patch9 len 9; patch8 len 8
# X upper 0x6064d9b4; O upper 0x60661fcc
PY
```

未运行 `patch_check`/`check_stub_region`/`verify_caps`：本任务明确只审设计，且没有 W3 BIN、没有 `tools/build_hsl_w3.py`、`verify_caps` 也没有 `hsl_w3` profile。上述门属于构建任务（t223/t224 之后），不能拿“拟跑”当“已过”。

## 6. 结论

**FAIL**：F1 是构建阻断；F2/F3 是判读与安全 high。HX 方案本身可保留，HW 方案只需把 patch 改成 8 B；修完后可复审。未构建、未写卡、未刷机。
