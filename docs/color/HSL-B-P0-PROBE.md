# B0-P0 只读探针规范：ART / Color Creator 下 `O = *(ctx+0x3C0)` 是否非 0

- 任务：t161（resolver）。**只设计，不构建、不写卡、不刷机**。
- 目的：把 t151 的 P0 断点固化为一张**只读**探针卡，回答 B 方案的唯一前提：ART / Color Creator 拍照时 `O != 0`。
- 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 未证。
- **用户纠正（m04743）**：ART 不是一种模式，是 **14 个子模式**的集合；探针必须逐子模式给读数或证明 O 不变。
- **2026-11-26 更新（m11859）**：原“禁止改 UI/菜单索引表”的硬禁令已废除；本探针仍按只读执行、未改 UI。后续若需改 UI，必须证明“UI→设置字段/模式状态→consumer”，只改索引表不算。

---

## 0. 结论与闸门

- 设计可行：钩点 `0x604B9754`（5 B）`patch_check --reach` **PASS**，桩落段 3 `0x605F2680` 时 `check_stub_region` **STUB_OK**（余量 457,088 B）。两项均实跑（§8）。
- 探针**零写硬件、零 fileif**：只在 RAM 环形缓冲记 7 个值，复用 P0S0B 已验证的 EXIF 写手把一行 96 B 文本写进 UserComment `0x61894CA4`。
- 判定门槛：**14 个 ART 子模式各 2 张，若每个子模式两张都读到 `O == 0`，B 前提作废**；只要有一个子模式稳定 `O != 0`，才允许讨论 B1。
- 本方案**不碰任何菜单/索引表**：入口是发布者之前的只读钩，仍走相机原本的 ART 菜单与效果链。

---

## 1. 钩点与字节

### 1.1 H1 现场（静态已证，实读）

```
604B974D: 92              mov a0,a2         ; a2 = R（帧对象，参数）
604B974E: f8 2e 04        mov (4,a2),a3     ; a3 = ctx = *(R+4)
604B9751: 25 c0 03        mov 0x3c0,a1      ; a1 = 0x3C0
604B9754: f1 7d           add a3,a1         ; a1 = ctx+0x3C0   ← 钩点从这里开始
604B9756: 71              mov (a1),d0       ; d0 = O = *(ctx+0x3C0)
604B9757: a0 00           cmp 0x0,d0
604B9759: c8 2d           beq 0x604B9786    ; O==0 → 关闭支
```

**5 B 窗口**：`0x604B9754..0x604B9758` = `f1 7d 71 a0 00`（add a3,a1 / mov (a1),d0 / cmp 0,d0），**恢复点 `0x604B9759`**（beq，指令边界）。

### 1.2 门禁（实跑输出）

| 门 | 命令 | 结果 |
|---|---|---|
| reach | `python tools/patch_check.py --reach 0x604B974D 0x604B9754` | `[PASS]`（无分支可跳过插入点） |
| stub region | `python tools/check_stub_region.py --target 0x605F2680 --caller 0x604B9754` | `STUB_OK`，段 3 `[0x603f0000,0x60662000)`，余量 457,088 B |

### 1.3 替换字节

`0x604B9754`：`f1 7d 71 a0 00` → `DC <disp32>`（5 B，跳桩）；disp32 = `桩地址 − 0x604B9754`（mn10300 `dc` 相对转移，同 P0S0B/T0bA 口径）。

---

## 2. 桩设计（只读）

### 2.1 地址与预算

| 项 | 地址 | 长度 |
|---|---|---|
| hook H1 | `0x604B9754` | 5 B（原 5 B） |
| stub H1 | `0x605F2680..0x605F26FF` | ≤128 B（实际 ~100 B） |
| hook APP1（复用） | `0x604F8F4E` | 8 B → `DC <disp32>` 到 `0x605F2470`（**与 P0S0B 相同**） |
| code_app1（复用） | `0x605F2470..0x605F25B8` | 328 B（P0S0B 原样） |
| data | `0x605F2A00..0x605F2AFF` | 哨兵/字段/模板/环 |

> 与 P0S0B 的差别：只把“键码钩 `0x60180164` + code_key”换成“H1 钩 + stub H1”；APP1 钩与 code_app1 **字节不变**，因此 EXIF 写手（哨兵 0 → 模板复制、24 字拷贝到 `0x61894CA4`）完全复用。

### 2.2 stub H1 流程

1. `add -0x20,sp`；保存 `d1/d2/d3/a0/a1/a2/a3`（d0 随后被复刻覆盖，不必保存）。
2. **复刻 stock**：`add a3,a1`（`f1 7d`）→ `a1 = ctx+0x3C0`。
3. 读五个量（全部只读）：
   - `O = *(a1)`；
   - `K = u16[ctx+0x1C]`（`movhu (28,a3),dX`）——**ART 子模式/模式码判别字**；
   - `C0 = u16[ctx+0x0C]`（`movhu (12,a3),dX`）；
   - `C1 = u8[ctx+0x10]`（`movbu (16,a3),dX`）——桶（3=ART、0/0x0E=标准）；
   - `R38 = *(R+0x38)`（`mov (56,a2),dX`）。
4. 写环（RAM，`0x605F2AA0` 起，16 条 × 8 B：`[O!=0][K][C0][C1][R38 bit28<<8 | count]`），`count++`（u16 饱和 0xFFFF）。
5. **复刻 stock 的判据**：`d0 = *(a1)`；`cmp 0x0,d0`（恢复 beq 需要的 PSW 标志）。
6. 恢复 7 个寄存器；`add 0x20,sp`；`jmp 0x604B9759`。

- 重入：桩内无 call、无阻塞、无中断使能变更 ⇒ 天然可重入。
- 约束：桩内**禁止**调 `0x604B922D`、禁写 `out+0x3C4`/`out+8`、禁 `0x60479960`、禁任何 fileif（仅 `mov`/`movhu`/`movbu`/`cmp`/`inc`/`movm`/`jmp`）。

### 2.3 code_app1 复用（不变）

P0S0B 的 328 B：哨兵坏 → 原样拷模板；否则格式化字段 → 24 字拷到 `0x61894CA4` → 清环 → `jmp 0x604F8F56`。本探针只改**格式化字段列表**（§3），其余照抄。

---

## 3. 记录格式与 EXIF 偏移

- 记录位置：UserComment 文本区 `0x61894CA4`，定长 **96 B**，右补空格（与 P0S0B 同区、同长度；`0x61894C90..97` 的 k/key 不碰）。
- 模板（96 B）：

```
B0P0 M=. K=.... O=........ C0=.... C1=.. R=........ N=..
```

| 字段 | 宽度 | 来源 | 说明 |
|---|---|---|---|
| `M` | 1 | 由 `C1` 派生：`3→A`（ART）、`0/0x0E→S`（标准）、其它→hex 低 4 位 | 模式类别 |
| `K` | 4 | `u16[ctx+0x1C]`（4 hex） | **子模式判别**；已知 `0x304`/`0x3A4` 是 ART 内两个特殊码（t119 实读） |
| `O` | 8 | `O = *(ctx+0x3C0)`（8 hex） | 本方案的核心观测值 |
| `C0` | 4 | `u16[ctx+0x0C]`（4 hex） | 帧类型码（标准 `F00D`/`F005`，ART 另有值） |
| `C1` | 2 | `u8[ctx+0x10]`（2 hex） | 桶索引 |
| `R` | 8 | `R38 = *(R+0x38)`（8 hex，含 bit28） | H1 发布支的门（bit28） |
| `N` | 2 | 本张的 H1 命中序号（1 基，饱和 `FF`） | 帧计数 |

- 哨兵：`u32[0x605F2A00] == 0xDEADBEEF`；不等 ⇒ 只拷模板（字段全 `.`），不写环、不派生 M。
- 环 `0x605F2AA0` 保留 16 条（含 K），供第二次读回。

---

## 4. 14 个 ART 子模式：枚举与逐子模式判据

### 4.1 用户面 14 子模式（真机菜单顺序，静态已证的是“14 个”这个数量，名称来自机型说明书）

| # | 子模式 | 探针要填的 `K` | 期望 |
|---|---|---|---|
| 1 | Pop Art | 待测 | 每子模式 2 张 |
| 2 | Soft Focus | 待测 | 同上 |
| 3 | Pale & Light Color | 待测 | 同上 |
| 4 | Light Tone | 待测 | 同上 |
| 5 | Grainy Film | 待测 | 同上 |
| 6 | Pin Hole | 待测 | 同上 |
| 7 | Diorama | 待测 | 同上 |
| 8 | Cross Process | 待测 | 同上 |
| 9 | Gentle Sepia | 待测 | 同上 |
| 10 | Dramatic Tone | 待测 | 同上 |
| 11 | Key Line | 待测 | 同上 |
| 12 | Watercolour | 待测 | 同上 |
| 13 | Vintage | 待测 | 同上 |
| 14 | Partial Color | 待测 | 同上 |

### 4.2 静态枚举的边界（诚实说明）

- **已证**：ART 桶判别 `u8[ctx+0x10]==3`（`0x604B501D cmp 3` / `0x604B501F beq 0x604B5044`）；ART 内 `t = u16[ctx+0x1C]>>8`，`t==3` 时用 `u16[ctx+0x1C]` 与 `0x304`/`0x3A4` 比较（`0x604B505B..0x604B5068`）。
- **未证**：其余 12 个子模式的 mode 码静态**没有**可读的枚举表——全镜像无直接 store 到 `(28,aN)`（扫描 0 命中），说明 `ctx+0x1C` 由块拷贝/间接写填；`0x304`/`0x3A4` 只在两处比较中出现，推不出完整 14 值集合。
- ⇒ 静态只能给出“14 个”与两个已知码；**完整码表由本探针第一轮真机读取 `K` 补齐**（每子模式 2 张，K 列即答案）。这不是“没做”，是唯一诚实的枚举路径。

### 4.3 逐子模式判据

| 观测 | 判定 |
|---|---|
| 某子模式 2 张 `O=00000000` | 该子模式 B 前提不成立 |
| 某子模式 2 张 `O!=0` 且 `R` bit28=1 | 该子模式满足 B 前提 |
| `O!=0` 但 `R` bit28=0 | 仍走关闭支（`0x604B975E btst`），B 无效 |
| 两个子模式 `K` 相同 | 说明 K 不是子模式判别字，需改用环里其它字段重判 |

---

## 5. 最小包规格

| 项 | 值 |
|---|---|
| 基包 | `stock/OLY_E_120_1400_0000_0000.BIN`（69,599,232 B） |
| 钩 1 | `0x604B9754`: `f1 7d 71 a0 00` → `DC <disp32→0x605F2680>` |
| 钩 2 | `0x604F8F4E`: `43 1c f1 d0 fa c0 bc 00` → `DC <disp32→0x605F2470> 00 00 00`（同 P0S0B） |
| 桩 | `0x605F2680`（H1，≤128 B）+ `0x605F2470`（APP1，328 B，照抄 P0S0B） |
| 数据 | `0x605F2A00` 哨兵、`0x605F2A04` 字段、`0x605F2A40` 模板 96 B、`0x605F2AA0` 环 128 B |
| allow 段 | hook1、hook2、stub1、stub2+data —— 全在既有白名单风格内 |
| 预期门禁 | `patch_check --reach` PASS、`check_stub_region` STUB_OK ×2、`second_verify --base stock` PASS、`verify_caps` CAPS_OK、model_gate 4–6 条预测 |
| 不该出现 | 任何 fileif 调用、任何 `0x9E00xxxx` 常量、任何 `0x604B922D`/`0x604B9F6F` 调用、任何菜单表地址 |

---

## 6. 真机操作（14 子模式）

1. **不需要先刷 P0S0B**：本探针是 P0S0B 的超集（保留其 APP1 钩与 code_app1），直接刷探针包；P0S0B 的键码钩不安装，少一个写点。
2. 拍摄序列：
   - **Natural（对照）** 2 张；
   - **ART 14 个子模式，每个 2 张**（第一张可能缓冲未就绪，第二张为准）；
   - **Color Creator** 2 张（若机型/固件把它归在 ART 桶）；
   - 每张间隔 ≥2 s；建议每个子模式换一次场景，避免同一画面掩盖差异。
3. 拍完读卡上 JPG 的 UserComment，把每张 `B0P0 …` 一行抄进 §4.1 表（填 `K`）。
4. 回滚：刷回 stock（或 P0S0B），本包不写卡、不改设置、不动菜单。

---

## 7. 预期与失败判据

| 场景 | 预期 | 失败判据 |
|---|---|---|
| Natural | `M=S`、`O=00000000`、`C0=F00D` | 若 `O!=0` 且 `C0=F00D`，说明族 0 帧也带对象，需重判 H1 分支 |
| ART 各子模式 | `M=A`、`C1=03`、`K` 各不相同 | **14 子模式全部两张 `O=0` ⇒ B 前提作废** |
| Color Creator | `M=A` 或 `C1` 非 3、`O` 期望非 0 | 同左；若 `C1` 显 0/0x0E 而 `O!=0`，说明 CC 走标准桶但对象存在，需改写 B 前提 |
| 任一张 | `N` 递增 | `N` 不增 ⇒ 钩未命中或环被清 |

补充：`R` 的 bit28 必须与 `O` 一起看——H1 发布支要 `O!=0` **且** bit28=1；只有 `O!=0` 不够。

---

## 8. 不做什么（硬约束）

- **不迁移、不改写任何快捷菜单/机内菜单索引表**（用户 m04743：前几代搬索引表导致效果表/索引表错位）。任何需要改 UI/菜单表的 B 入口直接判**不可行**；本探针只钩发布前的只读点，菜单与效果链原样不动。
- 不调 publisher A `0x604B922D`、不调关闭发布者 `0x604B9738`、不置 `out+8` bit16、不写 `out+0x3C4`。
- 不调 uploader `0x60479960`、不碰 `0x9E00A400/0x9E00CC00`、不碰 fileif。
- 不改 `ctx` 任何字段（只读 `+0x0C/+0x10/+0x1C/+0x3C0`）。
- 不写卡（EXIF 是相机自己写 JPG 的元数据，探针只改内存里的 96 B 文本）。

---

## 9. 复现（门禁命令）

```bash
cd /g/em10fw
python tools/patch_check.py --reach 0x604B974D 0x604B9754
python tools/check_stub_region.py --target 0x605F2680 --caller 0x604B9754
# 构建后：
python tools/second_verify.py build/HSL_BP0.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BP0.allow.json
python tools/verify_caps.py --pkg <pkg> --bin build/HSL_BP0.BIN
```

---

## 10. 未证项

- U1：14 个子模式的 `ctx+0x1C` 码值全集（静态只能给 0x304/0x3A4 两个特例）——由探针第一轮补齐。
- U2：Color Creator 是否与 ART 共用 `ctx+0x10=3`（可能走标准桶 + `ctx+0x42F`）。
- U3：`R38` 的 bit28 在 ART 各子模式下是否置位。
- U4：APP1 钩在 ART 下是否每张都命中（t43 已证 E120 的 still 走 S-RECFILE 替身时 0 命中；真机未验）。
- U5：`O` 在同一子模式内是否随场景变化（若变，需按场景取稳定值）。

---

## 11. 一句话

钩 `0x604B9754`（5 B，PASS/STUB_OK），桩只读 `K/O/C0/C1/R38` 写 RAM 环，复用 P0S0B 的 APP1 写手把一行 `B0P0` 写进 EXIF；**14 个 ART 子模式各 2 张**，任一子模式两张 `O=0` 即该子模式 B 前提不成立，全部为 0 则 B 方案作废；全程不碰菜单/索引表。

---

## 12. 构建与门禁记录（t162，2026-11-25/26，模拟器 only）

**产物**：`build/HSL_BP0.BIN` 69,599,232 B
**sha256**：`9af0d031c37b2b6743254e1fac4ecbd014f9596114e0e071c5b12df7227bf9e7`
（构建脚本 `tools/build_hsl_bp0.py`；libsim `tools/verify_hsl_bp0_sim.py`；记录 `.tmp/hsl_bp0/`）

**布局**（实际，非本文 §4 的固定槽）：`code_app1` 352 B @`0x605F2470`（结束 `0x605F25C0`，段 3 预算 400 B 余 48 B）；`stub H1` **128 B** @`0x605F2680`（打满设计上限，结束 `0x605F26FF`）；`data` 272 B @`0x605F2A00`（模板 `0x2A20`、环 `0x2A80..0x2B00`）。
钩字节：`0x604B9754` = `dc2c8f1300`；`0x604F8F4E` = `dc22950f00cbcbcb`。
`0x605F2600..0x605F2674`（P40b 地盘）**未写**。

**与本文 §4 的偏差（3 处，均为实现约束）**：
1. 数据区按本文排法（模板 `0x2A40` + 环 16×8）会越过 `0x2B10` 边界 16 B ⇒ 模板改 `0x2A20`、环改 `0x2A80..0x2B00`。
2. 环记录改 `[O u32][K u16][C1 u8][seq u8]`（8 B 放完整 O 比放 `O!=0` 标志更有用；C0/R38 在字段区与 EXIF 行）。
3. APP1 写手结构同 P0S0B（哨兵坏→只拷模板；否则格式化→24 字拷贝→清环→跳回）但字段表绑本包布局，非逐字节照抄其 328 B。
另：桩为压到 128 B 未存 `N`，`N` 由写手按 `min(UIDX,16)` 现算。

**门禁实跑**：

| 门 | 结果 |
|----|------|
| `model_gate --pkg build/HSL_BP0.BIN` | `MODEL_OK` 预测 8 条 / 可读出 3 个 |
| `check_stub_region --target 0x605F2680 --caller 0x604B9754 --need 128` | `STUB_OK`，段 3 `[0x603F0000,0x60662000)`，余 457088 B |
| `check_stub_region --target 0x605F2470 --caller 0x604F8F4E --need 352` | `STUB_OK`，余 457616 B |
| `audit_beta_pack build/HSL_BP0.BIN` | `[OK] hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584 · matrix 未改动` |
| `patch_check --run ... .tmp/hsl_bp0/hsl_bp0_check.json` | `[ALL PASS]`：inserts 2/2、**reaches 2/2**（H1 在 `0x604B974D` 的线性路径上，无跳过分支） |
| `patch_check --reach 0x604B974D 0x604B9754` | PASS |
| `patch_check --jump`（两条，`--blob` = 解码 payload） | 2/2 PASS |
| `second_verify --base stock --allow build/HSL_BP0.allow.json` | `PASS（block=0, warn=0）`；裸跑 `warn=30` 全是“新址不在已知表” |
| 覆盖自检（独立重算 `segments()/classify()`） | 30 段 / 550 B，5 个声明区外 **0 B** |
| 32 位绝对引用扫入钩窗口 | H1 0 命中、APP1 0 命中 |
| libsim `tools/verify_hsl_bp0_sim.py` | **closed=true，85/85**（桩写环/字段/寄存器复原/`d0==O`；写手出 `B0P0 M=A K=0304 O=11223344 C0=0DF0 C1=03 R=81234567 N=02`；哨兵坏只拷模板；静态断言无 call/无 fileif/无 MMIO） |

**边界**：只读探针；不调 publisher A/B、不写 out、不置 bit16、不读 MMIO、不改 ctx、不改 UI/菜单/任何索引表；**不写卡、不刷机**（未调用 `tools/flash.py`）。本文 §10 的未证项 U1–U5 仍待第一轮真机数据。

---

## 13. verify_caps 探针 profile（t163）

`tools/verify_caps.py` 新增 **独立** `hsl_bp0` profile（release 默认 `CAPS` 11 项一字未改；本包不跑 tone/matrix/chroma/UI 那几项）：

```
STUB_CHECKS_HSL_BP0 = (
    ("BP0-H1",   0x604B9754, 5, 0x605F2680, 128, 0x605F26FB, 0x604B9759),
    ("BP0-APP1", 0x604F8F4E, 8, 0x605F2470, 352, 0x605F25A8, 0x604F8F56),
)
STUB_TARGETS_HSL_BP0 = (H1 0x605F2680 / APP1 0x605F2470 / data 0x605F2A00, caller 0x604B9754 / 0x604F8F4E)
WHITELIST0_HSL_BP0  = ((0x604B9754,5),(0x604F8F4E,8),(0x605F2470,352),(0x605F2680,128),(0x605F2A00,0x110))
P4HSL_BP0_CAPS = stub_integrity / stub_region_legal / sd_api_intact / no_out_of_scope / hsl_bp0_layout
```

`cap_hsl_bp0_layout` 断言（都是本包**应有**的东西）：两个钩的字节（`dc2c8f1300` / `dc22950f00cbcbcb`）；桩 128 B 头 `f8fee0`（add -0x20,sp）且**桩内没有 call（`dd`）**——只读承诺的机器可检版本；写手 352 B 头 `431cf8fee0`（复刻 stock 的 `mov a0,(28,SP)`）、含 HX 的 `dd` call、含哨兵 `0xDEADBEEF` 比较、EXIF `0x61894CA4` 恰好 1 次、模板 `0x605F2A20` ≥5 次（先格式化进模板再整块拷）；两条尾跳 `0x605F26FB→0x604B9759`、`0x605F25A8→0x604F8F56`；`0x605F25D0..0x605F2680` 与 `0x605F2700..0x605F2A00` 全零；数据区哨兵 `efbeadde`、模板 @+0x20 以 `B0P0 M=.` 开头、字段区与环构建时全零；桩+写手里**不得**出现 `0x604B922D`(publisher A) / `0x604B9738`(fileif) / `0x60479960`(uploader) / 任何 `0x9E00xxxx` MMIO 立即数。

**实跑**：

```
$ python tools/verify_caps.py --bin build/HSL_BP0.BIN --pkg hsl_bp0
SHA256 9af0d031c37b2b6743254e1fac4ecbd014f9596114e0e071c5b12df7227bf9e7
stub_integrity      PASS  BP0-H1 jmp->0x605f2680 tail->0x604b9759; BP0-APP1 jmp->0x605f2470 tail->0x604f8f56
stub_region_legal   PASS  3/3 (H1/APP1/data 都在 seg3)
sd_api_intact       PASS  6/6 fileif_* entries unchanged
no_out_of_scope     PASS  block0 550B/30 runs in 5 whitelist ranges; block1 0B; block2 identical
hsl_bp0_layout      PASS  HSL_BP0: 2 hooks, 128 B read-only stub, 352 B writer, 272 B data
CAPS_OK 5/5
```

**回归（证明没放宽 release）**：默认 profile 跑同一个 BIN → `CAPS_FAIL 9/11`（`no_out_of_scope` 指出 5 个钩/桩地址不在 release 白名单，符合预期）；`CAPS` 元组仍是 11 项（tone_tables/nslot_fallback/curvature_gate/color_matrices/chroma_block/ui_names/stub_integrity/p40b_kfix/stub_region_legal/sd_api_intact/no_out_of_scope）；`--pkg hsl_p1c`（build/HSL_P1C.BIN）与 `--pkg hsl_i1`（build/HSL_I1.BIN）各自仍 `CAPS_OK 5/5`。

BIN 未重建，sha 仍 `9af0d031…f9e7`；未写卡、未刷机，未碰 UI/菜单索引表。
