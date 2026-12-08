# HSL B3-P0 三钩只读探针审计（t174）

- 审计对象：`build/HSL_B3P0.BIN`，69,599,232 B，sha256 `7b8b1f94bee7ca3f7bb19313baca9a123154443dab84710a50eed8ade19f2ba3`（mtime 2026-11-26 11:34:45）。
- 设计：`docs/color/HSL-B3-P0-DESIGN.md`（t172）；构建记录：`docs/color/HSL-B3-P0-PROBE.md`（t173）。
- 方法：独立解码 `build/HSL_B3P0.BIN` 的 payload（base `0x60021020`），逐钩验原字节/替换/恢复点，逐桩反汇编，独立跑门禁与 libsim；未改包、未写卡、未刷机。
- 结论：**FAIL**。机械门禁全过，但有一个阻断性探针正确性问题：**三钩的命中标志/字段在两张照片之间不清零，APP1 行会把“本枪未命中”误报成“命中”**，四组多样本采集会串行污染。

---

## 0. 判定

| 项 | 结果 |
|---|---|
| 钩字节/恢复点 | 通过（4/4） |
| 保存/恢复、帧平衡 | 通过（三钩 + APP1） |
| 零写入（除 data/EXIF） | 通过（三钩无 ctx/out 写；无 publisher/consumer/uploader/fileif/MMIO） |
| EXIF 96 B 字段/宽度 | 通过（偏移与宽度实测一致） |
| 门禁 | 通过（model/audit/patch/jump/STUB/second_verify/caps/sim） |
| **一枪一份有效读数** | **不通过**：命中标志不清零，第二张起可复用上一张状态 |
| 四模式可区分性 | 部分：标准/CC/ART 有字段可分；ART1/ART14 无保证 |
| 结论 | **不可上卡；需修 F1 后重审** |

---

## 1. 产物与边界

| 文件 | 实测 |
|---|---|
| `build/HSL_B3P0.BIN` | 69,599,232 B；sha256 `7b8b1f94…f2ba3` |
| `build/HSL_B3P0.allow.json` | 9 段声明区 |
| `build/HSL_B3P0.model.json` | 10 条预测 / 3 条可读出 |
| `tools/verify_hsl_b3p0_sim.py` | 137/137，closed=true |
| 固件镜像 | `analysis/00_0100_40300020.decoded.bin` mtime 2026-11-09 19:17:28，未变 |
| stock | `stock/OLY_E_120_1400_0000_0000.BIN` mtime 2026-11-09 19:17:11，未变 |

只读边界：三钩不写 ctx/out、不置 bit16、不调用 publisher/consumer/uploader/fileif、不访问 MMIO；APP1 写手只写 `0x61894CA4` 起 96 B 与自身 data 区。`0x61894C90..97` 的 `k=`/`key=` 未被触碰。

---

## 2. 钩点与桩（独立字节/反汇编）

原字节与替换（payload base `0x60021020`）：

| 钩 | 原字节 | 替换 | 目标 | 恢复点 |
|---|---|---|---|---|
| H1 `0x604B9754` | `f1 7d 71 a0 00` | `dc 6c 8e 13 00` | `0x605F25C0` | `0x604B9759` |
| selector `0x604B97F8` | `92 f8 26 04 fa 41 4a 02` | `dc 48 8e 13 00 cb cb cb` | `0x605F2640` | `0x604B9800` |
| d3 `0x60477F4C` | `92 f8 2e 08 7f` | `dc 74 a7 17 00` | `0x605F26C0` | `0x60477F51` |
| APP1 `0x604F8F4E` | `43 1c f1 d0 fa c0 bc 00` | `dc 22 95 0f 00 cb cb cb` | `0x605F2470` | `0x604F8F56` |

- H1 桩 `0x605F25C0..0x605F2611`（81 B）：`add -0x20,SP`，保存 d1/d2/d3/a0/a1，读 K/O/M/B/A，增量 `+0x2C`，恢复后重放 `add a3,a1 / mov (a1),d0 / cmp 0,d0`，`jmp 0x604B9759`。出口 `a1=ctx+0x3C0`、`d0=*(a1)`。
- selector 桩 `0x605F2640..0x605F2695`（85 B）：保存 d1/d2/d3/a0/a1，复刻 `mov a0,a2 / mov (4,a2),a1 / movbu (586,a1),d0`，读 S/F/A/M/K，增量 `+0x2D`，恢复入口 a0/a1 后重放三条，`jmp 0x604B9800`。出口 `a2=obj/a1=ctx/d0=u8[ctx+0x24A]`。
- d3 桩 `0x605F26C0..0x605F26FA`（58 B）：保存 d1/d2/a0/a1，复刻 `mov a0,a2 / mov (8,a2),a3 / mov (a3),d3`，读 D/P/Q，增量 `+0x2E`，只恢复 d1/d2/a0/a1，保留 a2/a3/d3，`jmp 0x60477F51`。
- 三桩均 `add -0x20,SP` + 0 call；保存槽 4/8/12/16/20 均为 4 B 对齐；无 `dd` 调用，无 `0x9E00` MMIO，无 ctx/out 写。
- APP1 写手 `0x605F2470..0x605F25A7`（311 B；描述表 @`0x605F2565`，内联 HX @`0x605F2584`）：复制 stock 的 `mov a0,(28,SP)`；帧 `-0x20`，保存 d0–d3/a0–a3；哨兵检查；格式化 H/S/D；按 10 条描述写字段；24 字拷贝到 `0x61894CA4`；清 N？不，见 F1；恢复后 `d0=a0+0xBC`，`jmp 0x604F8F56`。

**门禁实测**：4 个钩插入/可达 4/4；`--jump` 4/4；三桩 `STUB_OK`（余 457,280 / 457,152 / 457,024 B）；`second_verify --allow` PASS block=0 warn=0；`verify_caps --pkg hsl_b3p0` CAPS_OK 5/5；同 BIN 默认 profile CAPS_FAIL 9/11（探针 profile 只放宽“本包 9 段”白名单，未放宽生产门）。

---

## 3. EXIF 96 B 与字段

模板实长 96（`0x605F2A80..0x605F2ADF`），写点 `0x61894CA4..0x61894D03`；24 字整块写，不碰 `0x61894C90..97` 的 k/key，不改 APP1 长度 `0xA3FE`。

| 字段 | 偏移 | 宽 | 来源 | 实测 |
|---|---|---|---|---|
| `B3P0` | 0 | 4 | 常量 | 是 |
| `R=HSD` | 5..9 | 3 状态位 | 0 命中非零 / N 命中零 / W d3 无位 / - 未命中 | 是 |
| `K` | 13 | 4 | u16[ctx+0x1C] | 是 |
| `O` | 20 | 8 | u32[ctx+0x3C0] | 是 |
| `M` | 31 | 4 | u16[ctx+0x0C] | 是 |
| `B` | 38 | 2 | u8[ctx+0x10] | 是 |
| `A` | 43 | 4 | u16[ctx+0x24A] | 是 |
| `S` | 50 | 8 | selector a0/obj | 是 |
| `F` | 61 | 8 | u32[obj+0x30] | 是 |
| `D` | 72 | 8 | d3 | 是 |
| `P` | 83 | 8 | *(ctx+8) | 是 |
| `N` | 94 | 2 | 本枪序号（u16 计数器显示低 2 位） | 是 |

描述表逐项核对：`04 04 0d / 08 08 14 / 0c 04 1f / 10 02 26 / 14 04 2b / 18 08 32 / 1c 08 3d / 20 08 48 / 24 08 53 / 28 02 5e / ff`，与上表偏移/宽度一致。`Q=*(ctx+0xC)` 只写 RAM `+0x34`，不入 EXIF。

**未命中语义**：第一次未命中时字段是构建期 `DEAD`/`DEADBEEF`，状态 `-`；但**第二枪起不是**，见 F1。

---

## 4. 阻断项 F1：命中标志和字段跨照片不清零

三钩只做“命中计数”，没有清零点：

- H1：`0x605F25F2 movbu (44,a0),d1` → `0x605F25F5 add 1,d1` → `0x605F25F7 movbu d1,(44,a0)`，即 `data+0x2C` 只增不清。
- selector：`0x605F2673/2678`，`data+0x2D` 只增不清。
- d3：`0x605F26E2/26E7`，`data+0x2E` 只增不清。
- APP1 写手在 `0x605F24A9/24C4/24DF` 读 `+0x2C/+0x2D/+0x2E` 决定 H/S/D，但 `0x605F2470..0x605F255B` 内**没有**写回 `+0x2C..2E` 的指令，也没有把字段重置为 `DEAD`/`DEADBEEF`。

后果：一旦某钩在第一张命中，`+0x2C` 永远非 0；第二张即使该钩未执行，APP1 仍按“命中”格式化，显示上一张的 O/K/M/B/A（或 S/F、D/P），H/S/D 也不会回到 `-`。这不是“偶发噪声”，而是**多张样本必然串行污染**：

```
shot1: H1 命中 O!=0 → H=0，字段=shot1
shot2: H1 未命中    → 仍 H=0，字段=shot1（误报）
```

设计 `HSL-B3-P0-DESIGN.md` §2 原本要求“4 槽 ×16 B 环，HP 覆盖式写入（一枪一次，取最后值）”；实际包是扁平字段 + 3 个 u8 标志，**没有环、也没有清零点**，这一偏离没有写进 `HSL-B3-P0-PROBE.md` §7 的 7 条偏差。sim 的 `h1_miss`/`app1_nohit` 都是在**干净 data** 上新建，没有覆盖“先 hit 再 miss”的序列，所以 137/137 全过仍漏掉 F1。

**修复要求（任一）**：
1. APP1 写手在拷贝 96 B 之后清 `+0x2C/+0x2D/+0x2E`，并把 K/O/M/B/A/S/F/D/P 重置为 `DEAD`/`DEADBEEF`；或
2. 按设计 §2 实现 4 槽环，APP1 取“本枪槽”，每枪覆盖；或
3. 在每枪开始处（APP1 之前唯一的每枪信号）清标志；但 APP1 之前没有可靠每枪钩，方案 1 最稳。

修完后必须加 `hit → APP1 → miss → APP1` 的 sim 用例，第二行 H/S/D 必须为 `-`，字段为哨兵；否则不能证明“一行一枪”。

---

## 5. 其他发现

| id | 级别 | 问题 | 影响/修法 |
|---|---|---|---|
| F1 | **blocker** | 命中标志/字段跨照片不清零 | 见 §4；修后重审 |
| F2 | high | ART1/ART14 没有保证可区分：包只读 `ctx+0x24A`（A）与 `obj+0x30`（F），**没有读 `ctx+0x429`**（t168 的 ART 配方索引）。若 ART1/ART14 共用 O/S/F，则四组里这两组读数相同 | 先真机看 O/S/F 是否随 ART 配方变；若不变，下一包加 `ctx+0x429` 或接受“ART 合并”并写清 |
| F3 | medium | 文档说独立 diff“34 段 / 630 B”，实测 payload diff **664 B / 34 段**（caps 也报 664 B）；630 少 34 B | 改文档为 664 B；门禁不受影响（均在 9 段 allow 内） |
| F4 | medium | `app1_bad` 声称“只拷模板（字段全 `.`）”，但模板 `0x605F2A80` 会被前一张有效拍摄改写；哨兵坏时拷到的是**上一张字段**，不是全 `.` | 哨兵坏时先清模板再拷，或改文档；sim 只测首次 app1_bad |
| F5 | medium | 包是“一次 APP1 调用一行”，不是已证的“一枪一行”；APP1 若主图+缩略图各进一次，N 会 +2，后一次覆盖前一次 | 用 N 判断重复进入；真机先确认 APP1 次数，或改为每枪只写一次 |
| F6 | low | N 是 16-bit 计数器，但 EXIF 只显示 2 位十六进制；超过 255 后低 8 位回绕，不是文档说的“饱和” | 文档改“低 2 位”，或计数饱和到 0xFF |
| F7 | info | Q=`*(ctx+0xC)` 只写 RAM，不入 EXIF；设计称其为 out 指针，但 d3 的 ctx 与 H1 的 ctx 是否同一结构未证，且 H1 的 `+0x0C` 是 u16 模式码，字段语义有歧义 | 不参与判据；报告里不要把 Q 当 out 证据 |

---

## 6. 四组样本可区分性

- **标准 vs CC vs ART**：标准可由 H1 的 O=0（H=N）、B=0/0x0E 识别；CC/ART 若有对象，O/S 非 0、B=3（ART）；selector 命中时 S/F 给出对象/滤波字，未命中 S=`-`。这组字段足以分开“标准 / 有对象”两类。
- **ART1 vs ART14**：不保证。包不读 `ctx+0x429`；如果两档的 O/S/F 相同，EXIF 行相同，无法归因到具体 ART。必须真机先验证 O/S/F 是否随 ART 配方变化；否则只能报告“ART 合并”，不能声称四组可分。
- **同组两张**：由于 F1，第二张的状态可能来自第一张；修 F1 前，不能用两张的差异判断“命中/未命中”。

---

## 7. 门禁与证据

| 检查 | 命令 | 结果 |
|---|---|---|
| 模型 | `python tools/model_gate.py --pkg build/HSL_B3P0.BIN` | MODEL_OK，10 条/3 可读，rc 0 |
| beta 包 | `python tools/audit_beta_pack.py build/HSL_B3P0.BIN` | `[OK]`，matrix 未改，rc 0 |
| 插入/可达 | `python tools/patch_check.py --run build/HSL_B3P0.BIN .tmp/hsl_b3p0/hsl_b3p0_check.json` | ALL PASS（4 inserts + 4 reaches），rc 0 |
| 跳转 | `--jump` ×4，`--blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin` | 4/4 PASS，rc 0 |
| 桩区 | `check_stub_region.py` ×3 | STUB_OK（457,280/457,152/457,024 B），rc 0 |
| 二级校验 | `second_verify.py ... --allow ...` | PASS block=0 warn=0，rc 0 |
| caps | `verify_caps.py --pkg hsl_b3p0` | CAPS_OK 5/5，rc 0 |
| caps 默认 | 同 BIN 默认 profile | CAPS_FAIL 9/11（白名单不含 4 钩；未放宽生产门） |
| libsim | `python tools/verify_hsl_b3p0_sim.py` | 137/137，closed=true，rc 0 |
| 独立 diff | payload vs stock | **664 B / 34 段**，9 段 allow 外 0 B |
| 32 位引用 | 4 个钩窗口 LE32 扫描 | 0 处 |

门禁能证明“钩/桩/字节/白名单/单次调用”正确；不能证明 F1 的跨张状态，因为 sim 没有“hit→miss”序列。

---

## 8. 结论

- **FAIL，不可上卡**。阻断项是 F1：命中标志与字段跨照片不清零，APP1 行会把未命中误报为命中；四组多样本（尤其每组 2 张）会串行污染，P0 读数不可用。
- 机械部分（钩字节、返回点、保存/恢复、零写入、EXIF 字段/宽度、门禁、单次 libsim）均通过；修 F1 后这些不需要重做，但必须补“hit→APP1→miss→APP1”的 sim 并重跑。
- F2 是探针 adequacy 问题：ART1/ART14 没有保证可区分；修 F1 时一并决定是否加 `ctx+0x429` 或接受 ART 合并。
- F3/F4/F5/F6/F7 为文档/边界问题，随包修正。
- 本审计未改包、未写卡、未刷机；只新增本文件。

## 9. 复现

```bash
cd /g/em10fw
sha256sum build/HSL_B3P0.BIN
python tools/model_gate.py --pkg build/HSL_B3P0.BIN
python tools/audit_beta_pack.py build/HSL_B3P0.BIN
python tools/patch_check.py --run build/HSL_B3P0.BIN .tmp/hsl_b3p0/hsl_b3p0_check.json
python tools/check_stub_region.py --target 0x605F25C0 --caller 0x604B9754 --need 81
python tools/check_stub_region.py --target 0x605F2640 --caller 0x604B97F8 --need 85
python tools/check_stub_region.py --target 0x605F26C0 --caller 0x60477F4C --need 58
python tools/second_verify.py build/HSL_B3P0.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_B3P0.allow.json
python tools/verify_caps.py --bin build/HSL_B3P0.BIN --pkg hsl_b3p0
python tools/verify_hsl_b3p0_sim.py
```

独立 diff 的 664 B/34 段见 §7；630 B 是 `HSL-B3-P0-PROBE.md:74` 与 `BUILD-NOTES.md:54` 的旧计数。
