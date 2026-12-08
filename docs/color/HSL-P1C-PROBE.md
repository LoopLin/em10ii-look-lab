# P1C 标准档 HSL 只读仪表包（设计稿 · t143 按字节裁决）

> t141 设计 → t142 语义修订 → **t143 按字节裁决 C1**。**只设计，不构建 BIN、不写卡、不刷机**。
> 上游：`HSL-GATE-CONTRACT.md`（t137）、`HSL-DIRTY-TRIGGER.md`（t139）、`HSL-ISP-CONSUME.md`（t140）、
> `HSL-P1-PROBE.md`、`HSL-H1-PROPAGATION.md`、`HSL-PAGE-SELECT.md`、`HSL-GATE-INJECT.md`（t138）。
> 证据等级：**静态已证**（反汇编可复现，§12）／**静态推断**／**未证**。

---

## 0 一页结论

1. **按字节：CPU 只会把 0 写进 `dst+0x3F8`**（§6.1）。它既不是 mask 副本，也不是页 enable —— 只是个"mask=0 闩锁"（`Z`）。
   旧表述"consumer 在 M≠0 时拷 mask（MA/MB）"**作废**，本稿已删除相关字段与状态判定。
2. **页 enable 在页头 `+0x34/+0x38`（PH/PL）**，源 `out+0x00/+0x04`（P0/Q0）。拷贝 `dst+0x34 ← src[0x00..0xB8)`
   静态已证（`0x604790B3 9f34` / `0x604790B5 f16f` / `0x604790B7 2eb800` / `0x604790BB db`）；ISP 把它当 enable = **推断**，falsifier F7。
3. **默认方案零 MMIO**：H3/H4 只是 consumer 调用点透传，记 `c3/c4` 与 `D=d3&0x10008`；不读 `0x9E001BF8/0x9E005BF8`
   （**本包不测 `Z`**；要看 `Z` 属于另一个包的取证目标，见 §8）。
4. **判 ISP 的只有三样：`M`（mask 源）、`P0/Q0`（页 enable 源）、`c3/c4`（consumer 跑没跑、哪页）**。`+0x3F8` 不参与任何判定。
5. **S 取值 0–5**（四个卡点 + 没跑到 + 全非 0）：`0` c1=0；`1` O=0；`2` M=0；`3` c3+c4=0；`4` P0|Q0=0；`5` 全非 0。
6. **一张照片一行 EXIF 齐全部判读字段**（94 字符 + NUL = 95 ≤ 96，§7）；不再两行交替、不再"两张凑齐"。
7. 其余不变：4 观测钩 + 1 写出钩；不改 `ctx`/`mask`/`tone`/页头/fileif/卡；恢复 P0 → P0S0B → S0。

---

## 1 目标

| # | 问题 | 判据 |
| --: | :-- | :-- |
| Q1 | 标准档 HSL 主体跑没跑 | `c1` |
| Q2 | `ctx+0x3C0` 是否为 0；`ctx+0x0C`/`ctx+0x10` 是什么 | `O`、`C0`、`C1` |
| Q3 | publisher A 有没有写 mask | `M`=u16(out+0x3C4) |
| Q4 | consumer 跑没跑、跑哪页 | `c3`/`c4`、`D` |
| Q5 | 页 enable（PH/PL）是什么 | `P0`/`Q0`（= out+0x00/+0x04） |
| Q6 | uploader 进没进、走哪条旁路 | `U`、`F`（out+0x08 的 bit16/bit3）、`K`（obj+0x64） |

**非目标**：不改画面、不改任何表、不写 SD、不证明 ISP 内部行为、**不测 `+0x3F8`**。

---

## 2 钩点总表（4 观测 + 1 写出；零 MMIO）

`jmp` 口径：`DC disp32`，**`target = 指令地址 + disp`**（t133）。6 B 钩后跟 1 B 填充，返回 `pc+6`；5 B 钩返回 `pc+5`。

| 编号 | PC | 原字节（静态已证） | 替换 | 桩入口 | 返回 PC | 重放 / 透传 |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| H1 | `0x604B9754` | `F1 7D 71 A0 00`（`add a3,a1`/`mov (a1),d0`/`cmp 0x0,d0`） | `DC disp32`（5 B） | `0x605F2610` | `0x604B9759` | 三条全重放；**a1 还原成 `ctx+0x3C0`** |
| H2 | `0x60479A79` | `FA 00 C4 03 A0 00`（`mov (964,a0),d0`/`cmp 0x0,d0`） | `DC disp32` + `CB` | `0x605F2640` | `0x60479A7F` | 两条重放（`d0`=mask 保持） |
| H3 | `0x60478A67` | `CD 3B 06 F0 18`（`call 0x604790A2,[d2,d3,a2,a3],0x18`） | `DC disp32` + `CB` | `0x605F2680` | `0x60478A6C` | **透传**：桩内同参 `call` 后回原流程；只 `c3++`、记 `D` |
| H4 | `0x60478A89` | `CD 19 06 F0 18`（页 B 同款） | `DC disp32` + `CB` | `0x605F26B0` | `0x60478A8E` | 同上；只 `c4++`、记 `D` |
| HW | `0x604F8F4E` | `43 1C F1 D0 FA C0 BC 00`（8 B） | `DC disp32` + 3×`CB` | `0x605F26E0` | `0x604F8F56` | 前两条重放；`add 0xbc,d0` 桩内重建 |

> **H3/H4 只做两件事**：`call` 透传 + 计数/记 `d3`。**不读 `+0x3F8`**（它在 consumer 里只会被写 0，见 §6.1）。
> **透传风险**：桩内 `call` 把返回地址写到自己 `(0,SP)`（t133 口径），H3/H4 帧要留 4 B 返回槽（R4）。

---

## 3 字段表

### H1 `0x604B9754`（`a3 = ctx`、`a1 = ctx+0x3C0`、`a2 = R`）

| 字段 | 取法 | 宽度 | 含义 |
| :-- | :-- | --: | :-- |
| `O` | `mov (a1),aX` | u32 | `*(ctx+0x3C0)`；标准档预期 0 |
| `C0` | `movhu (0x0C,a3)` | u16 | `ctx+0x0C`；预期 `F00D` |
| `C1` | `movhu (0x10,a3)` | u16 | `ctx+0x10` |
| `R38` | `mov (0x38,a2)` | u32 | 第二道门 `btst 0x10000000` 来源（只进 RAM） |
| `c1` | 计数 +1 | u16 | H1 命中次数 |

### H2 `0x60479A79`（`a0 = inner = out = *(obj+0x0C)`）

| 字段 | 取法 | 宽度 | 含义 |
| :-- | :-- | --: | :-- |
| `M` | `mov (964,a0),d0` | u32 | **mask 源**（publisher A 写；0 = 没发布；32 位读，不能用 movhu） |
| `F` | `mov (0x08,a0) & 0x00010008` | u32 | `out+0x08` 的 bit16/bit3（EXIF 记 6 hex） |
| `K` | `movbu (0x64,obj)`，`obj = *(12,SP)`（原始帧） | u8 | uploader 旁路位 bit1/bit2/bit4 |
| `U` | 计数 +1 | u16 | uploader 进入次数（EXIF 饱和 9） |
| `P0` `Q0` | `mov (0x00,a0)` / `mov (0x04,a0)` | u32×2 | **页头 `+0x34/+0x38` 的源（PH/PL）** |
| `A` `A2` | `mov (0x41C,a0)` / `mov (0x420,a0)` | u32×2 | 表路 1/2 的门（只进 RAM） |

### H3 `0x60478A67` / H4 `0x60478A89`（consumer 调用点）

| 字段 | 取法 | 宽度 | 含义 |
| :-- | :-- | --: | :-- |
| `c3`/`c4` | 计数 +1 | u16 | 页 A / 页 B 的 consumer 调用次数 |
| `D` | `d3 & 0x10008` | u32 | H3 应 `0008`（bit3）、H4 应 `10000`（bit16） |

---

## 4 桩布局（紧排，预算 0x3F0 = 1008 B）

| 块 | 地址 | 预算 | 内容 |
| :-- | :-- | --: | :-- |
| 哨兵 `"P1C"` | `0x605F2600` | 4 | `50 31 43 00` |
| H1 | `0x605F2610` | ≤64 | 保存 → gather → `c1++` → 重放 3 条 → 还原 a1 → `jmp 0x604B9759` |
| H2 | `0x605F2640` | ≤64 | 保存 → gather（含 `(12+F,SP)`）→ `U++` → 重放 2 条 → `jmp 0x60479A7F` |
| H3 | `0x605F2680` | ≤48 | 保存 → `call 0x604790A2,[...],0x18` → `c3++`、记 `D` → `jmp 0x60478A6C` |
| H4 | `0x605F26B0` | ≤48 | 同上（页 B）→ `c4++` → `jmp 0x60478A8E` |
| HW | `0x605F26E0` | ≤80 | 算 `S` → 写 EXIF → 重放前两条 → `jmp 0x604F8F56` |
| 估算合计 | | **≈ 290 B** | 余量 ~718 B |
| 数据区 | `0x605F2A00` | 272 | §5 |

**寄存器保存**（t133 口径）：`call` 把返回地址写在**调用方 `(0,SP)`** ⇒ 保存从 `(4,SP)` 起（`SAVE_BASE=4`）。
帧：H1 `0x14`、H2 `0x2C`（读原始帧 `(12,SP)` ⇒ 桩内读址 `(12+F,SP)`）、H3/H4 `0x18`（含 4 B 透传返回槽）、HW `0x14`。

---

## 5 数据区（`0x605F2A00`，272 B）

| 偏移 | 大小 | 内容 |
| --: | --: | :-- |
| `+0x000` | 4 | magic `"P1C"` |
| `+0x004` | 2 | `N`；`+0x006` `S` |
| `+0x008` | 4 | `O`；`+0x00C` `C0`；`+0x00E` `C1` |
| `+0x010` | 4 | `R38`；`+0x014` `M` |
| `+0x018` | 4 | `A`；`+0x01C` `A2` |
| `+0x020` | 4 | `K`（u8） |
| `+0x024` | 4 | `F`；`+0x028` `P0`；`+0x02C` `Q0` |
| `+0x030` | 4 | `D` |
| `+0x034` | 2×4 | `c1`/`c3`/`c4`/`U` |
| `+0x03C` | 4 | 保留（`Z` 不采集，见 §6） |

---

## 6 `+0x3F8`（`Z`）的真实语义与 `S`

### 6.1 consumer 对 `dst+0x3F8` 的两条路径（静态已证）

```
0x6047911E  25 c4 03      mov  0x3c4,a1        ; a1 = src+0x3C4（src = out）
0x60479121  f1 65         add  d1,a1
0x60479123  71            mov  (a1),d0         ; d0 = mask
0x60479124  a0 00         cmp  0x0,d0
0x60479126  c8 1b         beq  0x60479141       ; 仅 d0 == 0 进"写 0"块
0x60479128  26 d8 02      mov  0x2d8,a2         ; mask ≠ 0：dst+0x2D8 ← src+0x2A4（12×24 B）
0x6047912D  25 a4 02      mov  0x2a4,a1
0x60479132  24 f8 03      mov  0x3f8,a0         ; a0 = dst+0x3F8 = 拷贝循环的**终点**，不是 store 目标
0x6047913F  ca 0c         bra  0x6047914b       ; 跳过写块
0x60479141  79            mov  (a1),d2         ; 此块只在 mask == 0 时进入 ⇒ d2 == 0
0x60479142  58 00         mov  (0,SP),d0
0x60479144  fa c0 f8 03   add  0x3f8,d0
0x60479148  f1 e0         mov  d0,a0
0x6047914A  68            mov  d2,(a0)         ; dst+0x3F8 ← 0
```

⇒ **CPU 只会把 0 写进 `dst+0x3F8`，且只在 mask==0 时写；mask≠0 时完全不写。**

### 6.2 裁决（t143）

- 该字记作 **`Z`（mask-zero latch）**：mask=0 时被清零，mask≠0 时保持原值。
- **不是 mask 副本**（无任何路径把 mask 写进去），也**不是页 enable**。
- 任务书旧表述（"M=0 写 0、M≠0 拷 mask"、"MA/MB 字段"、"consumer 跑了但 MA\|MB=0"这一态）**全部作废**。
- 本包**不采集 `Z`**；要用它判"ISP 是否把记录块关掉"属于另一个包的取证目标（届时读 MMIO 必须单独论证副作用）。

### 6.3 状态 `S`（取值 0–5）

```
if c1 == 0:                 S = 0   # 没跑到（HSL 主体未执行）
elif O == 0:                S = 1   # 上游关断（ctx+0x3C0 == 0）
elif M == 0:                S = 2   # 发布关断（publisher A 未写 mask）
elif (c3 + c4) == 0:        S = 3   # consumer 未跑（dirty 页未选）
elif (P0 | Q0) == 0:        S = 4   # consumer 跑了，页 enable（PH|PL）= 0
else:                       S = 5   # 全非 0
```

判 ISP 只用 `M`、`P0/Q0`、`c3/c4`；`Z` 不参与。

---

## 7 EXIF：一张照片一行（≤96 B）

```
P1C n=01 S=2 O=00000000 C0=F00D C1=0000 M=7DF P0=00000000 Q0=00000000 U=1 F=010008 K=00 D=0000
```

| 字段 | 宽度 | 来源 | 说明 |
| :-- | --: | :-- | :-- |
| `n` | 2 十进制 | `N` | 第几次写 |
| `S` | 1 | §6.3 | 状态 0–5 |
| `O` | 8 hex | `*(ctx+0x3C0)` | 0 = 上游关断 |
| `C0` `C1` | 4 hex ×2 | `ctx+0x0C` / `+0x10` | `C0` 预期 `F00D` |
| `M` | 3 hex | `out+0x3C4` | mask 源 |
| `P0` `Q0` | 8 hex ×2 | `out+0x00/+0x04` | 页头 `+0x34/+0x38`（PH/PL）的源 |
| `U` | 1 十进制 | uploader 次数（饱和 9） | |
| `F` | 6 hex | `out+0x08 & 0x10008` | `010008` = bit16+bit3；`000000` = 都没有 |
| `K` | 2 hex | `obj+0x64` 低字节 | 旁路位 bit1/bit2/bit4 |
| `D` | 4 hex | `d3 & 0x10008` | `0008`=页 A、`10000`=页 B |

**装不进这一行的**（只进 RAM 环）：`R38`、`A`/`A2`（各 11 B）—— 行宽 94/96，余 2 B，刻意取舍。
`Z`（`+0x3F8`）**不采集**（§6.2）。

写规则：不 memset、写整行后补 `00`、不碰 `0x61894C90..97`、不动 APP1 段长 `0xA3FE`；每 APP1 写 1 次。

---

## 8 如果要测 `Z`（不在本包内）

`Z` 只能经 MMIO 读 `0x9E001BF8`（页 A）/ `0x9E005BF8`（页 B）取得；t140 已证 CPU 侧 0 处 imm32 引用，属新增读。
若将来要测，必须单独出一个包并论证读副作用（falsifier：`M=0` 且 consumer 跑过，读出非 0 ⇒ 有别的写者或读副作用）。
本包**明确不做**，避免把"未证副作用"混进标准档判读。

---

## 9 风险与 falsifier

| 编号 | 风险 | 等级 | falsifier |
| :-- | :-- | :-- | :-- |
| R1 | 6 B 钩改对齐/时序 | 低 | 有包/无包同场景对比：卡顿/漏帧/新噪声 |
| R3 | H2 读 `(12+F,SP)` 越界 | 中 | libsim 断言读址∈`[SP,SP+F+0x18]` |
| R4 | H3/H4 透传 `call` 返回槽冲突 | 中 | 帧留 4 B；libsim 跑 1 帧，崩在 consumer 返回即命中 |
| R5 | HW 写 EXIF 与 k/key 竞争 | 低 | 照片 `k=`/`key=` 仍正常 |
| R6 | `S` 顺序掩盖真实状态 | 低 | `U` 与 `c1` 同读即可分辨 |
| **F7** | **P0/Q0 即 PH/PL（页 enable）** | **推断** | `P0|Q0=0` 却画面有 HSL 效果，或 `P0|Q0≠0` 却页不生效 ⇒ 推断不成立 |

falsifier 汇总：F1 `c1=0` 且 `U>0` ⇒ HSL 主体不在本帧路径；F2 `O≠0` ⇒ 推翻"标准档 ctx+0x3C0 恒 0"；
F3 `M≠0` 且 `c3+c4=0` ⇒ 发布成功但 consumer 未跑；F4 `M≠0`、`c3+c4>0`、`P0|Q0≠0` 而画面不变 ⇒ ISP 不消费（或走 `0x9E006000` 窗口）；
F5 崩在 H2 ⇒ 帧偏移错；F6 崩在 H3/H4 返回 ⇒ 返回槽被覆盖；F7 见上。

---

## 10 判读表

| 观测 | 结论 | 下一步 |
| :-- | :-- | :-- |
| `S=0` | HSL 主体没跑 | 查 `0x6046E9B5` 的 class-3 分支 |
| `S=1`（`O=0`） | 上游关断 | **A′ 有希望**（`HSL-GATE-INJECT.md` §3） |
| `S=2`（`M=0`） | 发布关断 | 查 `R38` bit28 与 `0x604B9764` 门 |
| `S=3`（`M≠0`，`c3+c4=0`） | 发布成功但 consumer 没跑 | 补 dirty 位（bit3 无写者；可借 bit16 `0x604B9F6F`） |
| `S=4`（`P0|Q0=0`） | consumer 跑了，页 enable=0 | 找 `+0x34/+0x38` 正向写者，或 A′ 里补写 |
| `S=5` | 全非 0 | 画面仍不变 ⇒ ISP 不消费（或 `0x9E006000` 窗口） |

---

## 11 恢复路径（P0S0B）

1. **P0**：空操作包，确认打包/写卡/刷机链路。
2. **P0S0B**（`build/P0S0B.BIN`，sha `9d47f519…f6b65e7`）：键码钩 `0x60180164` + APP1 写 EXIF、零 fileif。
3. **S0 原厂**：`stock/OLY_E_120_1400_0000_0000.BIN`。

`S=0..4` 都属"相机正常、HSL 没开到"；只有开机即崩/连续重启才走 1→2→3。

---

## 12 复现（只读）

```bash
cd G:/em10fw
python - <<'PY'
import sys, itertools; sys.path.insert(0,'tools')
import mn10300_dis as mn
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); BASE=0x60021020
dec=mn.Decoder()
def dis(a,n=10):
    for pc,nb,raw,mnem,ops,rule in itertools.islice(dec.disasm(d,a-BASE,n*4,BASE),n):
        print(f"{pc:08X} {raw.hex():<14} {mnem:<6} {ops}")
dis(0x604B974D); dis(0x60479A77); dis(0x60478A5C); dis(0x60478A78); dis(0x6047911E); dis(0x604790B3); dis(0x604F8F4E)
PY
```

---

## 13 边界

- **只到模拟器/离线**：已构建 `build/HSL_P1C.BIN`（sha256 `02b36000e69075b7c8535db160714a27e4fe0cc466cc51ed2f4d85a25adac412`）并跑完 §15 的门禁；**未写卡、未刷机、未用 flash.py**。
- 设计稿（§1–§14）是 t143 的只读裁决；实现细节与文档偏离记在 `.tmp/hsl_p1c/BUILD-NOTES.md`（紧排布局、H3/H4 5 B 钩、EXIF 94 字符）。
- `+0x34/+0x38 = 页 enable` 是**推断**（拷贝关系静态已证，ISP 语义未证），F7 已给 falsifier。
- `Z`（`+0x3F8`）不采集；本包不依赖它判任何状态。
- `R38`/`A`/`A2` 只进 RAM 环，不进 EXIF（行宽 94/96）。

---

## 14 t143 裁决记录

| # | 旧（t142 及以前） | 新（t143） | 依据 |
| --: | :-- | :-- | :-- |
| 1 | `dst+0x3F8` = "mask 落点"，有 `MA`/`MB` 字段 | 删除 `MA`/`MB`；该字记 `Z`，本包不采集 | §6.1 字节：只有 mask==0 分支写 0，M≠0 分支 `0x6047913F bra` 跳过 |
| 2 | 变体 B 用 MMIO 读 `+0x3F8` 并据此判七态 | **删除变体 B**；要测 `Z` 另立包（§8） | 避免把未证 MMIO 副作用混入标准档判读 |
| 3 | `S` 七态（含"MA\|MB=0"） | `S` 取值 0–5（§6.3），不含 `Z` | 任务书旧表述作废 |
| 4 | 行内 `MX`（`+0x3F8` 值） | 行内改为 `C1` + `K`，`F` 压到 6 hex；行宽 94 | 腾出 12 B，补回 `ctx+0x10`/`obj+0x64` |
| 5 | 判 ISP 用 `M`/`P0/Q0`/`c3/c4` | 不变（明确写死） | §0-4 |

---

## 15 t145 门禁记录（模拟器/离线，未写卡）

`build/HSL_P1C.BIN` = 69,599,232 B，sha256 `02b36000e69075b7c8535db160714a27e4fe0cc466cc51ed2f4d85a25adac412`（容器 3 块、32 位字和 0、锚点与 stock 一致）。

| 门 | 命令 | 结果 |
| --: | :-- | :-- |
| model | `python tools/model_gate.py --pkg build/HSL_P1C.BIN` | `MODEL_OK`：8 条预测 / 6 条可读出 |
| stub region | `python tools/check_stub_region.py --target 0x605F2600 --caller 0x60479A2B --need 682` | `STUB_OK` 段3 `[0x603F0000,0x60662000)`，余量 457,216 B |
| beta pack | `python tools/audit_beta_pack.py build/HSL_P1C.BIN` | `[OK]` hook=8414，m0 未改动 |
| inserts | `python tools/patch_check.py --run build/HSL_P1C.BIN .tmp/hsl_p1c/hsl_p1c_check.json` | 5/5 `[PASS]` |
| reaches | 同上（`reaches` 段） | 3 PASS / 2 FAIL：`0x60478A5C beq→0x60478A78`、`0x60478A7E beq→0x60478A9A`——H3/H4 是**条件**钩点，`check_reach` 只做线性窗口扫描、不建 CFG，属工具语义而非实现缺陷（与 P1/P1B 同因） |
| jump | `python tools/patch_check.py --jump SITE DEST --blob .tmp/hsl_p1c/HSL_P1C.decoded.bin` | 5/5 `[PASS]`（`--blob` 必须是解码 payload，不是容器） |
| 32 位引用扫描 | 全镜像扫 LE32 是否落在 5 个钩窗口 | 命中 0 / 0 |
| libsim | `python tools/verify_hsl_p1c_sim.py` | `closed=true` 6/6（h1/h2/h3/h4/hw/hws2 + static_checks） |
| **caps profile** | `python tools/verify_caps.py --bin build/HSL_P1C.BIN --pkg hsl_p1c --verbose` | **`CAPS_OK 5/5`** |
| release 默认门 | `python tools/verify_caps.py --bin build/HSL_P1C.BIN` | `CAPS_FAIL 9/11`（**默认 profile 未被放宽**；P1C 本来就不是 release 候选） |
| second_verify | `python tools/second_verify.py build/HSL_P1C.BIN --base stock/OLY_E_120_1400_0000_0000.BIN` | `PASS（block=0, warn=47）`——47 条 WARN 全是"落点不在已知表"（桩/数据区新址） |
| second_verify（声明落点） | 同上 + `--allow .tmp/hsl_p1c/second_verify_allow.json` | `PASS（block=0, warn=0）`；自检 47 段/665 B **0 字节**落在 8 个声明区（5 钩 + 哨兵 + 桩 + 数据）之外 |

`hsl_p1c` profile（`tools/verify_caps.py`，与 release 的 `CAPS` 完全独立、默认 profile 一字未改）：

- `STUB_CHECKS_HSL_P1C`：5 条（钩点地址/覆盖长度/桩地址/桩长/入口末尾 `jmp ret` 地址/返回 PC）。H3/H4 按 **5 B**，H2 6 B、HW 8 B。
- `STUB_TARGETS_HSL_P1C`：5 个入口 + 哨兵 `0x605F2600` + 数据区 `0x605F2A00`，均在段 3 早装载区。
- `WHITELIST0_HSL_P1C`：8 段 = 5 个钩 + `(0x605F2600,4)` 哨兵 + `(0x605F2610,682)` 桩 + `(0x605F2A00,0x110)` 数据区。
- caps：`stub_integrity`、`stub_region_legal`、`sd_api_intact`、`no_out_of_scope`、`p1c_layout`。
- `p1c_layout` 额外断言：哨兵 `b"P1C\0"`；5 个钩的实际字节 `dcbc8e1300` / `dcd48b1700cb` / `dc409c1700` / `dc509c1700` / `dcbd970f00cbcbcb`；**H3/H4 钩后首字节仍是 stock 的 `fc dc`**（证明 5 B 钩没吃掉 `mov 0x9E00A400,a0` / `mov 0x9E00CC00,a0`）；桩 682 B 非空、`0x605F28BA..0x605F2A00` 全零；数据区 magic 后全零；EXIF 写点 `0x61894CA4` 在桩内出现 4 次。

## 16 上机例外（2026-11-25）

用户明确授权：“上机测试，这次算例外。” 允许在 `patch_check --reach` 对 H3/H4 条件钩点报 2/5 FAIL 的情况下写第 9 张卡并上机测试 P1C。

例外依据：`--jump` 5/5 PASS、全镜像 32 位引用扫描 0 命中、libsim 6/6 `closed=true`、`CAPS_OK 5/5`、`second_verify PASS（block=0, warn=0）`；`reaches` FAIL 是 `check_reach()` 线性窗口不建 CFG 的工具语义，不是 P1C 新增缺陷。

边界：**仅此一次、仅 P1C**；不成为后续探针包惯例；`check_reach` 的 CFG 化仍是待办。写卡只走 `tools/flash.py`，成功后只认 `CARD_OK sha=…` 并回读；相机仍由用户手动刷。
