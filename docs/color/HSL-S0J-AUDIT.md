# HSL S0J 审计：close 支完整 out 状态最小包

日期：2026-11-29  
审计对象：`build/HSL_S0J.BIN`（t268 构建；sha256 `c4b5b1a352b9976913f4ac5f96d8b950b6de6e4dd528d789ca3acd0d4ecf2d7b`）  
审计者：qa（t269，attempt `93466e05-26db-4f1b-b148-8c934ff1d0e1`）  
性质：只读审计；不构建、不写卡、不刷机。本文的“通过”均指静态/模拟证据，不是真机。

## 0. 结论

**FAIL（needs_revision）**：close 支 5 B 钩、close ABI、桩的表/mask/ctx/十指针写入、8 寄存器与 SP 复原，静态和 libsim 都成立；但 S0J **不能作为一个可上卡的“完整 out 状态”包**：

1. 桩没有检查 `out` 的空指针/长度/对齐；它写到 `out+0x1458`，而 `out` 的可用长度在 stock 里没有被证明。
2. 桩没有写 dispatcher 的 dirty 字（`*(ctx+8)` 的 bit3/bit16），所以只写 mask/ctx bit4/十指针**不能保证** consumer/uploader 被调用；“out 状态完整”没有证明到 ISP 路径。
3. `patch_check --run` 不是全绿：2 个 reach FAIL；builder 的替代证据可以解释为线性窗口假阴性，但不能把这条门写成 PASS。
4. 表源说明错误：`BUILD-NOTES.md` 说 stock `0x605F5A64` 288 B 全 0，实测 58 B 非零、CRC32 `6C56FB68`；该 CRC 不是全 0 块（全 0 288 B 的 CRC32 是 `EBF26A52`）。表实际来自 S0D 包 `0x605F2700`（CRC `94575A19`，匹配），这不是 stock 表。
5. 三个岛与**其他** 309 条 allow 区间确实 0 重叠，但 `check_w3_island.py` 默认把 S0J 自己的 `build/HSL_S0J.allow.json` 也算进去，逐个报 `allow_overlaps=1`、exit 1；builder 的“工具 exit 0”在默认调用下不可复现。

## 1. 钩点与桩

| 项 | 证据 |
|---|---|
| 钩点 | `0x604B9797` 原 `CD A1 FF 00 00`（5 B `call 0x604B9738,[],0x0`），S0J 改成 `DC 4D 95 13 00`（jmp `0x605F2CE4`），返回 `0x604B979C`。 |
| 唯一性 | t266 已做 29 段、3,670,206 条指令、627,669 个控制流目标扫描：0 个 branch/jmp/call 目标落在 `0x604B9796/9797/9798/979C`；本包只改 0x9797，未改 0x979C。 |
| 桩 | `0x605F2CE4` 起 122 B；`check_stub_region.py --target 0x605F2CE4 --caller 0x604B9797 --need 122` → `STUB_OK`。 |
| 桩动作 | `add -0x24,SP`；保存 d0..d3（4/8/12/16）、a0..a3（20/24/28/32）；`call 0x604B9738,[],0x0`；从 `(20,SP)` 取回 P，`out=*(P+0xC)`；72 words 从 `0x605F20CE` 拷到 `out+0x2A4`；`movhu 0x07DF,(out+0x3C4)`；`a3=*(P+4)`，`*(a3+0x64) |= 0x10`；10 个 dword 写 `0x605F2250` 到 `out+0x1434..0x1458`；恢复 8 寄存器，`add 0x24,SP`，`jmp 0x604B979C`。 |
| close ABI | 入口 `a0=P`（0x9796 `mov a2,a0`），close `0x604B9738` 无帧、`retf [],0x0`，返回桩；close 的 `a0` 被桩保存/恢复，不依赖 close 的返回值。 |
| 栈/寄存器 | libsim 命中 `SP=0x61E20800`（与进入同）、`PC=0x604B979C`；8 个寄存器按桩的设计复原。`d0` 被恢复为进入值，不是 close 的 0（见 F6）。 |

**通过**：钩点 5 B、唯一性、桩长度、close 调用/返回、SP、寄存器（除 d0 语义外）均成立。

## 2. close 后是否被后续覆盖

`0x604B979C` 起的 stock 路径：

```
604B979C  22 34          add 0x34,a2
604B979E  72             mov (a2),d0
604B979F  A0 00          cmp 0x0,d0
604B97A1  C8 54          beq 0x604B97F5
604B97A3  F0 02          mov (a2),a0
604B97A5  00             clr d0
604B97A6  FA 10 F4 15    mov d0,(5620,a0)   ; a0+0x15F4
604B97AA  CA 4B          bra 0x604B97F5
```

- 若 `(P+0x34)==0`：直接到 `0x604B97F5` 返回，不写任何东西。
- 若 `(P+0x34)!=0`：只把 0 写到 `*(*(P+0x34)+0x15F4)`，不碰 `out+0x2A4`、`out+0x3C4`、`out+0x1434..`。
- 因此桩写的表/mask/十指针**不会被 close 后的 stock 指令覆盖**。这一项通过。

## 3. 表、mask、ctx、十指针

| 字段 | 实测 |
|---|---|
| 表 | `0x605F20CE..0x605F21ED` 288 B；CRC32 `94575A19`；与 S0D patch `0x605F2700` 的 288 B 逐字节一致（CRC 同）。 |
| mask | `out+0x3C4 = 0x07DF`（`FA 71 C4 03` 是 `movhu d0,(964,a1)`；964=0x3C4）。 |
| ctx | `a3=*(P+4)`；`P+4=ctx` 由 H1 入口 `0x604B974E mov (4,a2),a3` 证明；`*(ctx+0x64) |= 0x10`。 |
| 十指针 | `out+0x1434/1438/143C/1440/1444/1448/144C/1450/1454/1458 = 0x605F2250`（10 个相同 dword）。 |
| BANK | `0x605F2250..0x605F244F` 512 B，128 words `0x3F003F00`；对齐 4 B，长度正好 0x200。 |
| 表源 | S0D 包 `0x605F2700`（288 B，CRC `94575A19`），不是 stock `0x605F5A64`。 |

**表源问题（F3）**：`BUILD-NOTES.md:51-52` 说 stock `0x605F5A64` 是 288 B 全 0；实测该 288 B 有 58 个非零字节（前 0x150 有 81 个非零字节），CRC32 `6C56FB68`。全 0 288 B 的 CRC32 是 `EBF26A52`；`6C56FB68` 正是**非零** stock 表的 CRC。这里不是“stock 没有表”，而是 builder 的说明写错了。S0D 表本身 CRC 与 S0D patch 一致，但“stock 不能当表源”的论证不成立；表的语义（是否真是 V 固定表）也没有独立证明。

## 4. uploader/consumer 最小状态

### 4.1 consumer

- `0x604790A2`：`a0=dst`（`0x9E001800` A 页 / `0x9E005800` B 页），`a1=out`；`out=*(frame+0xC)`。
- `out+0x3C4 != 0` 时，`0x60479137..0x6047913E` 循环 **73 words / 292 B**：源 `out+0x2A4..0x3C7`，目的 `dst+0x2D8..0x3FB`；最后 mask 写 `dst+0x3F8`。mask==0 时只 `dst+0x3F8=0`。
- `dst+0x2D8` / `dst+0x3F8` 没有 CPU reader；`0x9E001800` 的绝对引用只有 `0x60478A63`、`0x6060CB31`，`0x9E005800` 只有 `0x60478A85`。因此这两块是 ISP 页，CPU 只写；consumer 的复制本身不证明 JPEG/ISP 已消费。

### 4.2 uploader

`0x60479960` 的 HSL 段在 `0x60479A77`：

```
60479A77  ...  movhu (964,a1),d0   ; out+0x3C4 mask
60479A7B  ...  cmp 0,d0; beq skip
60479A83  ...  mov (16,SP),d0      ; cache/bank-change flag
60479A87  ...  cmp 0,d0; bne go
60479A8D  F8 EC 04  btst 0x4,(100,a3) ; ctx+0x64 bit4
60479A91  ...  beq skip
go: 读 out+0x1434..0x1458 十个 u32，各拷 0x200 B 到 ISP +0x1400/1600/1800/1C00/1A00/1E00/2000/2200/2400/2600
```

- 门是 **mask + (`(16,SP)` 或 ctx+0x64 bit4)**，不是 bit16；bit16 是 dispatcher 的 dirty 位，选 B 页。
- 十个指针都指向同一个 BANK 在**指令级合法**：BANK 4 B 对齐、0x200 B 可读；uploader 会读同一块十次，写到十个 ISP 槽；不会因为“相同”而 fault。
- 但 S0J 桩只写 `ctx+0x64 bit4`，**没有写 dispatcher 的 dirty 字 `*(ctx+8)` 的 bit3/bit16**；standard F00D 本身也没有这两个 dirty 位（t265 静态）。因此标准 close 支里，S0J 之后 consumer/uploader **不一定会被调用**；“完整 out 状态”没有被送进 consumer/uploader。
- 若外部已有 dirty 位，uploader 会进入；此时 mask/ctx bit4/十指针/BANK 都合法，指针非空，不会 fault；但它上传的是十份相同 `0x3F003F00`，不是真实 HSL 表。没有证据说它会 fault，也没有证据说它产生有效 HSL。

## 5. 门禁实跑

| 命令 | 结果 |
|---|---|
| `sha256sum build/HSL_S0J.BIN` | `c4b5b1a3…d2d7b`，与 t268 一致 |
| `audit_beta_pack.py build/HSL_S0J.BIN` | `[OK]` len 69,599,232 |
| `patch_check.py --run build/HSL_S0J.BIN .tmp/hsl_s0j/hsl_s0j_check.json` | **exit 1**：插入 1/1 PASS，但 0x604B9781/0x604B9794 两条 reach FAIL |
| `patch_check.py --jump 0x604B9797 0x605F2CE4 --blob .tmp/hsl_s0j/HSL_S0J.decoded.bin` | PASS |
| `check_stub_region.py --target 0x605F2CE4 --caller 0x604B9797 --need 122` | STUB_OK |
| `model_gate.py --pkg build/HSL_S0J.BIN` | MODEL_OK 6/6 |
| `second_verify.py … --allow .tmp/hsl_s0j/second_verify_allow.json` | PASS，block=0，warn=0，diff 283 段/460 B 全在声明区 |
| `verify_hsl_s0j_sim.py` | closed=true，24/24，2 cases |
| `check_w3_island.py --island 0x605F2CE4 --len 0x100` | **exit 1**：`allow_overlaps=1`（S0J 自己的 allow） |
| 同上，排除 `build/HSL_S0J.allow.json` 后 | 309 条区间/71 个文件，0 重叠（三岛全部） |

两条 reach FAIL 的语义：`0x604B9781 bne 0x604B97A3` 与 `0x604B9794 bne 0x604B97AC` 都是**在钩点之前跳过 close 的路径**，不是跳到 0x9797 的边；`--jump` + 32 位引用 0 + libsim 能覆盖“钩点不被别的控制流进入”的风险。因此可判为线性窗口扫描的**已知假阴性**，但只能作为“记录的例外”，不能说 `patch_check --run` 全绿。

## 6. 发现

| id | 级别 | 问题 | 需要 |
|---|---|---|---|
| F1 | blocker | 桩没有检查 `out` 空/长度/对齐；写到 `out+0x1458`，而 `out` 可用长度未证；`out` 短或 0 会 fault/越界。 | 加 `out != 0`、`out+0x1460` 上界（或证明 frame 长度）与 4 B 对齐；或把写入缩到已证范围。 |
| F2 | blocker | 桩未写 dispatcher dirty（`*(ctx+8)` bit3/bit16）；只写 ctx+0x64 bit4/mask/十指针，不能保证 consumer/uploader 调用；“完整 out 状态”到 ISP 的路没有证明。 | 明确 S0J 只回答 close 支，不要把“完整 out 状态”写成已送 ISP；若要送 ISP，补 dirty 触发并证明同一帧顺序。 |
| F3 | high | `BUILD-NOTES` 说 stock 0x605F5A64 288 B 全 0，实测 58 B 非零、CRC 6C56FB68；表实际来自 S0D 包；表的语义未独立证明。 | 改正说明；给出 S0D 表与 stock 表的关系/语义证明，或改回 stock 表。 |
| F4 | high | `patch_check --run` 两条 reach FAIL；替代证据是合理的假阴性解释，但不是全绿门。 | 记录例外并保留 `--run` 失败；不要把它写成 PASS；若工作法要求全绿，本包不能上卡。 |
| F5 | medium | `check_w3_island.py` 默认把 S0J 自己的 allow 算进去，三岛均 exit 1；builder 的“0/309、exit 0”是排除自身后的结果。 | 工具排除自身 allow，或在报告中明确“309 其他/自身 1”；不要把默认 exit 0 写成事实。 |
| F6 | medium | 桩把 d0 恢复为进入值，不是 close 的 0；若 0x979C 后 `(P+0x34)==0` 直接返回，d0 与 stock 不同；未证明调用者忽略 d0。 | 恢复 close 的 d0=0，或证明 H1 调用者不使用 d0。 |
| F7 | low | 十指针全同 BANK 在指令级合法、不会 fault，但上传十份相同 `0x3F003F00`，不是有效 HSL 内容；没有“有效”证据。 | 明确这是中性/占位包，不是 HSL 修复；若要有效，需真实十块数据。 |

**通过项**：钩点唯一/5 B；close ABI；桩不覆盖返回点；表 288 B/CRC；mask 0x07DF；ctx bit4；十指针写入；BANK 512 B；8 寄存器/SP/PC；三岛 stock 零/refs 0/functions 0；309 条其他 allow 0 重叠；`--jump`/stub/model/second_verify/sim 通过。

## 7. 能否构成 S0I / 上卡结论

- **consumer-only**：close 支 + 表 + mask 可以让 consumer 复制 292 B（mask 非零时），但 S0J 没有 dirty，consumer 不保证被调用；这不是 S0I。
- **ISP/JPEG**：close 支 + 表 + mask + ctx bit4 + 十指针仍缺 dispatcher dirty（或同帧触发）与 `out` 边界证明；十指针同 BANK 只产生十份中性数据。**FAIL**。
- **上卡**：**不建议申请**。缺 F1 的 out 守卫和 F2 的触发/同帧证据；F3 的表源说明失实。补齐前只能算 close 支的静态/模拟桩，不是可上卡的完整包。

## 8. 复现命令

```bash
sha256sum build/HSL_S0J.BIN
python tools/audit_beta_pack.py build/HSL_S0J.BIN
python tools/patch_check.py --run build/HSL_S0J.BIN .tmp/hsl_s0j/hsl_s0j_check.json
python tools/patch_check.py --jump 0x604B9797 0x605F2CE4 --blob .tmp/hsl_s0j/HSL_S0J.decoded.bin
python tools/check_stub_region.py --target 0x605F2CE4 --caller 0x604B9797 --need 122
python tools/model_gate.py --pkg build/HSL_S0J.BIN
python tools/second_verify.py build/HSL_S0J.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow .tmp/hsl_s0j/second_verify_allow.json
python tools/verify_hsl_s0j_sim.py
python tools/check_w3_island.py --island 0x605F2CE4 --len 0x100   # 默认含自身 allow，exit 1
```

证据等级：钩点/close ABI/表/mask/ctx/十指针/岛/门禁为**静态已证**；libsim 24/24 为**模拟**；uploader 实际调用与真机行为**未证**。本文不把模拟写成真机。
