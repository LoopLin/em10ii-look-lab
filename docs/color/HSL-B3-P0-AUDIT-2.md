# HSL B3-P0 复审（t176）：F1 修复与 hit→miss 序列

状态：**PASS_WITH_FINDINGS / 不可上卡（仅模拟器）**。t174 的阻断 F1 已修：APP1 写手在 96 B 拷完后调用 CLR 块，清三个命中标志并把字段复位为 `DEAD`/`DEADBEEF`；`hit → APP1 → miss → APP1` 第二行实测为 `R=---`、字段全哨兵、`N=02`。没有新的阻断项；F2–F7 仍按 t174 的边界记录，未扩范围。未写卡、未刷机、未改包。

## 1. 包与复核对象

| 项 | 值 |
| --- | --- |
| 包 | `build/HSL_B3P0.BIN` |
| 大小 | 69,599,232 B |
| sha256 | `3772149bbba566770f2f81171477d4c9125c0d56f068faf54a225426ed9359c8` |
| allow | 10 段（4 钩 + 写手 318 B + 3 桩 + CLR 58 B + 数据 272 B） |
| 解码 | `.tmp/hsl_b3p0/HSL_B3P0.decoded.bin`，sha256 `37527afdabf8542f52c7aa98ae1fe25ebac2cb7fa5c51cb9a56aba2a92d42575` |
| 性质 | 只读联动探针，libsim/om-emu 用；未上卡 |

钩字节未变：

- H1 `0x604B9754` `dc 6c 8e 13 00` → `0x605F25C0`，恢复 `0x604B9759`
- selector `0x604B97F8` `dc 48 8e 13 00 cb cb cb` → `0x605F2640`，恢复 `0x604B9800`
- d3 `0x60477F4C` `dc 74 a7 17 00` → `0x605F26C0`，恢复 `0x60477F51`
- APP1 `0x604F8F4E` `dc 22 95 0f 00 cb cb cb` → `0x605F2470`，恢复 `0x604F8F56`

## 2. F1 修复证据（CLR 真在写手出口执行）

写手尾部反汇编（`tools/mn10300_dis.py`，base `0x60021020`）：

```text
0x605F253B  Lcl: mov (a1),d0
0x605F253C       mov d0,(a0)
0x605F253D       add 4,a1
0x605F253F       add 4,a0
0x605F2541       add -1,d1
0x605F2543       cmp 0,d1
0x605F2545       bne Lcl
0x605F2547       call 0x605F2700,[],0x4      ; CLR
0x605F254E       mov (4,SP),d0
...
0x605F2567       jmp 0x604F8F56
```

`call 0x605F2700` 的原始字节是 `dd b9 01 00 00 00 04`，`mn10300_dis` 解出目标 `0x605F2700`。拷贝循环 0x253B..0x2545 结束后才进入 0x2547，所以 CLR 发生在 96 B 写完之后，不是之前。

CLR 块 0x605F2700..0x605F2737（58 B）：

```text
605F2700  fc dc 00 2a 5f 60   mov 0x605F2A00,a0
605F2706  fc cd ef be ad de   mov 0xDEADBEEF,d1
605F270C  f8 14 08            mov d1,(8,a0)    ; O
605F270F  f8 14 18            mov d1,(24,a0)   ; S
605F2712  f8 14 1c            mov d1,(28,a0)   ; F
605F2715  f8 14 20            mov d1,(32,a0)   ; D
605F2718  f8 14 24            mov d1,(36,a0)   ; P
605F271B  fc cd ad de 00 00   mov 0xDEAD,d1
605F2721  f8 14 04            mov d1,(4,a0)    ; K
605F2724  f8 14 0c            mov d1,(12,a0)   ; M
605F2727  f8 14 14            mov d1,(20,a0)   ; A
605F272A  2d de 00            mov 0xDE,d1
605F272D  f8 14 10            mov d1,(16,a0)   ; B
605F2730  04                  clr d1
605F2731  f8 14 28            mov d1,(40,a0)   ; N
605F2734  f8 14 2c            mov d1,(44,a0)   ; 0x2C..0x2F 三个命中标志
605F2737  df 00 04            ret [],0x4
```

关键点：

1. CLR 在 96 B 拷贝之后执行（0x2547 > 0x2545）。
2. 三钩命中标志 `data+0x2C/2D/2E` 由 `f8 14 2c` 一次 4 B 写清零，覆盖 `+0x2F` 未用字节。
3. 字段复位值与 t175 声明一致：`O/S/F/D/P=0xDEADBEEF`，`K/M/A=0x0000DEAD`，`B=0x000000DE`，`N=0`。
4. 写手有两条到 Lcopy 的路径：哨兵有效直接格式化，哨兵坏 `0x605F2493` 跳 `0x605F2495` → Lcopy；两条都从 Lcopy 落到 0x2547，所以 CLR 在两条路径都执行。

写手读命中标志在 `0x605F24A9/24C4/24DF`，均早于 0x2547；因此这一枪的状态先被读出、格式化，再被清零，顺序正确。

## 3. hit → APP1 → miss → APP1 独立复核

直接读 `.tmp/hsl_b3p0/sim_app1_seq_{1,2}.json` 的 memory capture：

**第一枪（命中态）**，EXIF `0x61894CA4`：

```text
B3P0 R=000 K=0304 O=CAFEB0BA M=0DF0 B=03 A=0003 S=61E00000 F=0000CAFE D=00010008 P=61E11000 N=01
```

第一枪结束后 DATA（`0x605F2A00`）：

- `+0x2C..0x2E` = `00 00 00`，三个命中标志已清；
- `O=0xDEADBEEF`、`K=0x0000DEAD`、`S=0xDEADBEEF`，字段已复位；
- `+0x30` 序号 = 1，`+0x28` N = 0（CLR 复位）。

**第二枪**：把第一枪结束时的 DATA 原样 poke 回去，不再写命中标志/字段；EXIF：

```text
B3P0 R=--- K=DEAD O=DEADBEEF M=DEAD B=DE A=DEAD S=DEADBEEF F=DEADBEEF D=DEADBEEF P=DEADBEEF N=02
```

- `R=---` 表示三个命中标志全 0；
- `K/M/A` 显示 `DEAD`（字段值 0x0000DEAD 的 4 位十六进制），`O/S/F/D/P` 显示 `DEADBEEF`，`B=DE`；
- `N=02` 来自 `+0x30` 序号（第一枪 1、第二枪 2），不是被 CLR 清掉的 `+0x28`；`+0x28` 在第二枪后仍是 0，但 EXIF 已写成 02。
- 第二枪的 DATA 仍是 `flags=00 00 00`、`O/S` 哨兵，证明它没有从第一枪继承命中态。

这与 t174 的阻断场景（第一枪命中、第二枪 miss 仍显示旧 `R=000`/旧字段）相反：旧字段已被 CLR 覆盖，第二枪只能显示 `---`/哨兵。

## 4. ABI、零写入、96 B 写区

三钩 ABI 未动（独立反汇编）：

- H1：入口 `a1=0x3C0`、`a3=ctx`、`a2=obj`；桩内 `add a3,a1`、`mov (a1),d1` 取 O；出口恢复 `a1=0x3C0`，重放 `add a3,a1 / mov (a1),d0 / cmp 0,d0`，离开时 `a1=ctx+0x3C0`、`d0=*(a1)`。
- selector：复刻 `mov a0,a2 / mov (4,a2),a1 / movbu (586,a1),d0`；出口只恢复 a0，重放后 `a2=obj`、`a1=ctx`、`d0=u8[ctx+0x24A]`。
- d3：复刻 `mov a0,a2 / mov (8,a2),a3 / mov (a3),d3`；出口只恢复 d1/d2/a0/a1，保留 `a2/a3/d3`。

三个桩均 `add -0x20,sp` + 保存、0 次 `call`、`add 0x20,sp` 平衡；不写 ctx/out、不置 bit16、不碰 fileif/publisher/consumer/uploader/MMIO。APP1 写手仍只写 `0x61894CA4..0x61894D03` 的 96 B；CLR 只写 `0x605F2A00..0x605F2A2F` 数据区。

## 5. 门禁复跑

| 门 | 命令 | 结果 |
| --- | --- | --- |
| 模型 | `python tools/model_gate.py --pkg build/HSL_B3P0.BIN` | `MODEL_OK`，11 条预测 / 3 可读 |
| beta 包 | `python tools/audit_beta_pack.py build/HSL_B3P0.BIN` | `[OK]`，hook=8414，matrix 未动 |
| 插入/可达 | `python tools/patch_check.py --run build/HSL_B3P0.BIN .tmp/hsl_b3p0/hsl_b3p0_check.json` | `[ALL PASS]`，inserts 4/4、reaches 4/4 |
| 跳转 | `--jump` ×4 | 4/4 `PASS` |
| 桩区 | `check_stub_region` ×4 | `STUB_OK` 457,280 / 457,152 / 457,024 / 456,960 B |
| 二级校验 | `second_verify.py ... --allow build/HSL_B3P0.allow.json` | `PASS`（block=0, warn=0；diff 40 段/721 B） |
| caps | `verify_caps.py --bin ... --pkg hsl_b3p0` | `CAPS_OK 5/5`；同 BIN 默认 profile `CAPS_FAIL 9/11`（未放宽） |
| libsim | `python tools/verify_hsl_b3p0_sim.py` | 149/149，`closed=true` |
| 32 位引用 | 全镜像 LE32 扫描（4 钩/桩/CLR 地址） | 0 处 |

`patch_check --run` 的第二个参数是已有 spec 文件（不是输出路径）；首次误传 `t176_check.json` 得到 `FileNotFoundError`，改用 `.tmp/hsl_b3p0/hsl_b3p0_check.json` 后 `ALL PASS`。

## 6. Findings

| id | 级别 | 问题 | 处理 |
| --- | --- | --- | --- |
| G1 | low | `HSL-B3-P0-PROBE.md` §1 仍写“9 段 / 10 条预测 / 137 项”，实际 allow 10 段、model 11 条、libsim 149 项（§5/§6 已写 11/149，属同一文档内不一致）。 | 改文档，不影响包。 |
| G2 | medium | CLR 在**每次 APP1 写手调用**后清标志。若真机 APP1 对一枪调用两次（主图+缩略图），第二次调用没有新命中，会写 `R=---` 覆盖第一行；「一枪一行」仍未证（t174 F5 的延伸）。 | 真机先确认 APP1 次数；若两次，需独立每枪信号或环，不能只靠 CLR。 |
| G3 | medium | `app1_bad` 仍只拷模板；模板被上一张有效拍摄改过后，坏哨兵输出的是上一张字段，不是全 `.`（t174 F4 未修，CLR 只复位 data 字段、不复位模板）。 | 坏哨兵路径先清模板再拷；或文档明确“仅首次坏哨兵全 `.`”。 |
| G4 | low | CLR 把 `data+0x28` N 复位为 0；EXIF 的 `N` 读 `+0x30` 序号，所以输出 02 正确，但 DATA 里的 N 与 EXIF N 语义不同。 | 文档写清两个计数器；不改包。 |
| G5 | low | `N` 仍只显示 2 位十六进制；`+0x30` 是 u16，超过 255 截断（t174 F6 仍在）。 | 真机样本远小于 255 时可接受；否则饱和/扩位。 |
| G6 | info | 默认 caps profile 仍 `9/11`，本包 5/5 是 `hsl_b3p0` 专用档；不是放宽发布门。 | 报告已写明。 |

## 7. F2–F7 边界（不误判 blocking）

- **F2（ART1/ART14 可区分）**：仍高但非本次 F1 阻断；包未读 `ctx+0x429`，只读 `ctx+0x24A` 与 `obj+0x30`。真机若两档 O/S/F 相同，行会相同；这是 P0 的证据边界，不是 CLR 修复能解决的。
- **F3（文档 630 vs 664）**：已随重建更新为 721 B/40 段，本轮实测一致；关闭。
- **F4（app1_bad 模板旧值）**：仍在，见 G3；非阻断，但真机坏哨兵样本不可当“全 `.`”证据。
- **F5（一行一次 APP1，非一枪一行）**：仍在，并被 G2 放大；需要真机 APP1 次数。
- **F6（N 截断）**：仍在，见 G5；低。
- **F7（Q 语义）**：仍在；Q 只写 RAM，不进 EXIF，不参与判据。

## 8. 结论与下一步

**PASS_WITH_FINDINGS**：F1 已修，且不是在“干净 DATA”上假测——第一枪真实留下 `flags=0`/哨兵字段，第二枪从这份真实 RAM 起步，输出 `R=---`、字段全哨兵、`N=02`。三钩 ABI、零写入、APP1 96 B、10 段 allow、721 B diff、caps、libsim 全部复核通过。

仍不能上卡：这是模拟器包，F2/F5（ART 可区分、APP1 每枪次数）只有真机能回答；G2/G3 需在下一包或文档中处理。建议真机最小验证顺序：

1. 先拍 2 张（第一张走 HSL，第二张不触发），确认第二行 `R=---`、字段全哨兵、`N=02`；这直接验证 F1 的真机行为。
2. 同一轮记录 APP1 调用次数（或看 `N` 是否 +2），判定 F5/G2。
3. 再拍 ART1/ART14 各 2 张，比较 O/S/F；若相同，再决定是否加 `ctx+0x429`（F2）。

## 9. 复现

```bash
cd /g/em10fw
sha256sum build/HSL_B3P0.BIN
python tools/model_gate.py --pkg build/HSL_B3P0.BIN
python tools/audit_beta_pack.py build/HSL_B3P0.BIN
python tools/patch_check.py --run build/HSL_B3P0.BIN .tmp/hsl_b3p0/hsl_b3p0_check.json
python tools/patch_check.py --jump 0x604B9754 0x605F25C0 --blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin
python tools/patch_check.py --jump 0x604B97F8 0x605F2640 --blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin
python tools/patch_check.py --jump 0x60477F4C 0x605F26C0 --blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2470 --blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin
python tools/check_stub_region.py --target 0x605F25C0 --caller 0x604B9754 --need 81
python tools/check_stub_region.py --target 0x605F2640 --caller 0x604B97F8 --need 85
python tools/check_stub_region.py --target 0x605F26C0 --caller 0x60477F4C --need 58
python tools/check_stub_region.py --target 0x605F2700 --caller 0x605F2470 --need 58
python tools/second_verify.py build/HSL_B3P0.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_B3P0.allow.json
python tools/verify_caps.py --bin build/HSL_B3P0.BIN --pkg hsl_b3p0
python tools/verify_hsl_b3p0_sim.py
```

第二行文本直接从 memory capture 读（不是只看 verifier 的 149/149）：

```bash
python - <<'PY'
import json
for n in ('1','2'):
    d=json.load(open(f'.tmp/hsl_b3p0/sim_app1_seq_{n}.json',encoding='utf-8'))
    mem={int(m['address']):bytes.fromhex(m['hex']) for m in d['memory']}
    print(n, mem[0x61894C00][0xA4:0xA4+96].decode('latin-1'))
PY
```

## 10. 变更与边界

- 只新增本文档；未改 `build/HSL_B3P0.BIN`、`tools/`、`stock/`、旧审计报告。
- 未写卡、未刷机、未推送。
- 包仍为模拟器 only；真机行为、ART 可区分性、APP1 每枪调用次数均未证。
