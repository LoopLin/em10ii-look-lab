# HSL H1 / H2 / BOTH 三包差异与 verifier 复核（t147）

日期：2026-11-25  
范围：`build/HSL_H1.BIN`、`build/HSL_H2.BIN`、`build/HSL_BOTH.BIN`、`tools/build_hsl_h1h2.py`、`tools/verify_hsl_h1h2_sim.py`、`docs/color/HSL-P1C-PROBE.md`  
性质：只读复核；不写卡、不刷机、不构建新固件、不改上述产物。  
结论：**PASS_WITH_FINDINGS（无阻断）**。三个包的钩点/桩/模板/容器校验均通过；最终 verifier 可复现 3/3。但 H2 桩超出 P1C 设计预算并与 H3 槽位重叠，合并 P1C 前必须重新布局；设计文档仍把 H2 的 `M` 写成 16 位读，需订正。

## 0. 一句话结论

- **包本身**：H1、H2、BOTH 只改预期钩点/桩/模板/哨兵，保留 P0S0B 的 key 与 APP1 骨架；容器 checksum 有效。
- **verifier**：最终 `tools/verify_hsl_h1h2_sim.py`（sha `c98a39a5…`，20:47）跑出 H1 11/0、H2 10/0、BOTH 19/0，`SIM_OK 3/3`。
- **不能直接当 P1C 包**：H2 桩 90 B（P1C 设计上限 64 B），覆盖 `0x605F2680..0x605F2699`，与 P1C H3 的桩起点 `0x605F2680` 重叠；这三个包没有 H3，所以彼此无碰撞，但合并 P1C/H3 必须搬桩。
- **文档偏差**：`docs/color/HSL-P1C-PROBE.md:73` 写 H2 `M=movhu (0x3C4,a0)`（16 位），实际 stock/builder/包均为 32 位 `mov (964,a0),d0`；builder 正确，文档陈旧。

## 1. 审查方法与证据等级

只读操作：

1. 用 `tools/oly_container.py` 解析三个容器，校验块数、块 checksum、payload sha256。
2. 从 payload 直接读钩点与桩区，按 `0x60021020` 基址反汇编。
3. 以 `build/P0S0B.BIN` 与 `stock/OLY_E_120_1400_0000_0000.BIN` 为基线做逐字节 diff。
4. 跑最终 `tools/verify_hsl_h1h2_sim.py`（libsim，离线）。
5. 交叉读 `tools/build_hsl_h1h2.py` 与 `docs/color/HSL-P1C-PROBE.md`，核对偏移/字段/长度/文档声明。

证据等级：

- **静态已证**：容器结构、钩点字节、桩反汇编、diff、模板/哨兵字节。
- **模拟已证**：libsim 3/3（只证明桩的寄存器/内存搬运与返回点，不证明 ISP 真实行为）。
- **静态推断**：P0S0B 的 APP1 在哨兵为 0 时走模板复制分支（由分支指令与偏移推断，libsim 覆盖 H1/H2 输出但未覆盖 P0S0B 全链）。
- **未证**：真机上半按/报文时序、H1/H2 字段在真实 ISP 链上的语义。

## 2. 三个包的容器与 payload

| 包 | 容器大小 | 容器 sha256 | payload sha256 | 块数 |
|---|---:|---|---|---:|
| `HSL_H1.BIN` | 69,599,232 | `e0b863976a8bf799217f198bc36897aed51921d28488280303b4a62999bbb2c3` | `19fc6ca1029bcc5f4765b2d25120f10386aca6aba29f13cb71647c1f322e1a0f` | 3 |
| `HSL_H2.BIN` | 69,599,232 | `83874799d0c5edce33e762c00c042423391aed703a4a8d2d2cdaa5dafccfbfd9` | `62fe4278db6a8d707c3b840dc4a53c9794c6e73039a6f75738921eb14f5dca8a` | 3 |
| `HSL_BOTH.BIN` | 69,599,232 | `6ce06db2650fdae57f751c40ea5025d4d901321096ed9ca8950461fd2967533d` | `dc643efcf81e7820b50aadabd482400cbd5e918d5b61409f42b249db93a25766` | 3 |

`oly_container.parse()` 对三个包均成功：块签名/头尾一致/长度 16 对齐/`sum32` checksum 通过。payload 均为 21,364,672 B（与 E120 主块一致）。

## 3. 钩点覆盖

| 钩点 | stock 字节 | 包内字节 | 目标 | 返回点 | 覆盖 |
|---|---|---|---|---|---|
| H1 `0x604B9754` | `43 1C F1 D0 FA C0 BC 00`（`add a3,a1` / `mov (a1),d0` / `cmp 0,d0` 起） | `DC AC 8E 13 00`（jmp rel32） | `0x605F2600` | `0x604B9759` | 5 B，正好覆盖前 3 条指令；H1 桩重放这三条 |
| H2 `0x60479A79` | `FA 00 C4 03 A0 00`（`mov (964,a0),d0` / `cmp 0,d0`） | `DC C7 8B 17 00 00`（jmp rel32 + zero pad） | `0x605F2640` | `0x60479A7F` | 6 B，覆盖两条指令 + 1 B padding；H2 桩重放两条 |

H1 的返回点 `0x604B9759` 是 stock `cmp 0,d0` 之后的下一条；H2 的 `0x60479A7F` 是 `cmp 0,d0` 之后的下一条。两者反汇编确认，钩点没有吃掉后续指令。

## 4. H1 桩：61 B

`0x605F2600..0x605F263C`（61 B）：

```text
add -8,SP
mov a0,(4,SP)              ; 保存 a0
mov 0x605F2AB0,a0          ; TPL
add a3,a1                  ; 重放 stock
mov (a1),d0                ; X
mov d0,(8,a0)              ; O
movhu (12,a3),d0           ; C0
movhu d0,(12,a0)
movhu (16,a3),d0           ; C1（ctx+0x10）
movhu d0,(14,a0)
mov (56,a2),d0             ; R38（H1 用 a2 对象）
mov d0,(16,a0)
movhu (52,a0),d0
add 1,d0
movhu d0,(52,a0)           ; c1++
mov (4,SP),a0
add 8,SP
mov 0x3C0,a1
add a3,a1
mov (a1),d0                ; 重放 stock 的 ctx+0x3C0 读
cmp 0,d0                   ; 重放 stock
jmp 0x604B9759
```

要点：

- 无 `call`，无返回地址槽问题；帧 8 B 足够。
- 保存/恢复 `a0`；`a1` 在尾部被设成 `ctx+0x3C0`，与 stock 的 `mov 0x3C0,a1; add a3,a1` 后状态一致。
- 记录 `O/C0/C1/R38/c1`，偏移 +8/+12/+14/+16/+52，均在 96 B 模板内。

## 5. H2 桩：90 B，32 位 M

`0x605F2640..0x605F2699`（90 B）：

```text
add -0x2C,SP
mov a1,(4,SP)
mov a3,(8,SP)
mov 0x605F2AB0,a1          ; TPL
mov (964,a0),d0            ; M = 32-bit，不是 movhu
mov d0,(20,a1)             ; M
mov (8,a0),d0
and 0x10008,d0
mov d0,(36,a1)             ; F
mov (56,SP),a3             ; 原始 (12,SP)，+0x2C 后
movbu (100,a3),d0          ; K
movbu d0,(32,a1)           ; K
movhu (58,a1),d0
add 1,d0
movhu d0,(58,a1)           ; U++
mov (0,a0),d0
mov d0,(40,a1)             ; A
mov (4,a0),d0
mov d0,(44,a1)             ; A2
mov (0x41C,a0),d0
mov d0,(24,a1)             ; P0
mov (0x420,a0),d0
mov d0,(28,a1)             ; Q0
mov (4,SP),a1
mov (8,SP),a3
add 0x2C,SP
mov (964,a0),d0            ; 重放 stock 32-bit 读
cmp 0,d0
jmp 0x60479A7F
```

要点：

- `mov (964,a0),d0` 是 32 位读，和 stock `FA 00 C4 03` 一致；不是 `movhu`。
- 保存/恢复 `a1`、`a3`；`a3` 从原始 `(12,SP)` 经 `+0x2C` 变成桩内 `(56,SP)` 读取，恢复的是原 `a3`。
- 无 `call`，帧 0x2C 足够；记录的字段偏移 +20/+24/+28/+32/+36/+40/+44/+58 均在 96 B 内。
- **长度问题**：P1C 设计 H2 预算 `≤64 B`（`docs/color/HSL-P1C-PROBE.md:95`），实际 90 B。多出的字段（A/A2/P0/Q0）和更长序言导致。

## 6. 三包差异

以 `build/P0S0B.BIN` 为基线（P0S0B 已有 key/APP1 钩）：

| 对比 | diff 段数 | diff 字节 | 位置 |
|---|---:|---:|---|
| `HSL_H1 − P0S0B` | 5 | 155 | H1 钩 4 + H1 桩 55 + 尾跳 5 + 哨兵 4 + 模板 87 |
| `HSL_H2 − P0S0B` | 13 | 177 | H2 钩 5 + H2 桩 90 + 尾跳 5 + 哨兵 4 + 模板 87（部分字节相等） |
| `HSL_BOTH − P0S0B` | 16 | 241 | 两个钩 + 两个桩 + 尾跳 + 哨兵 + 模板 |
| `HSL_H1 − HSL_BOTH` | 11 | 86 | 只有 H2 钩/桩/尾/模板字段 |
| `HSL_H2 − HSL_BOTH` | 3 | 64 | 只有 H1 钩/桩/尾/模板字段 |
| `HSL_H1 − HSL_H2` | 14 | 150 | 两个钩/桩各自差异 |

所有 diff 都落在预期区域：H1 钩 `0x604B9754..58`、H1 桩 `0x605F2600..263C`、H2 钩 `0x60479A79..7E`、H2 桩 `0x605F2640..2699`、哨兵 `0x605F2A00..03`、模板 `0x605F2AB0..2B0F`。**没有意外代码/数据段被改动**。

P0S0B 骨架保留（三包同一字节）：

- key 钩 `0x60180164` = `dc 32 ab 01 00`（P0S0B 的 `0x6019AC96` 跳转）
- APP1 钩 `0x604F8F4E` = `dc 22 95 0f 00 00 00 00`（P0S0B 的 `0x605F2470` 跳转）
- APP1 桩入口 `0x605F2470` 起 = `43 1c f8 fe e0 46 04 4a…`，与 P0S0B 相同

## 7. 模板、哨兵与 checksum

- 模板 `0x605F2AB0..2B0F` 96 B：前 8 B `H1H2-V1\0`；+80 起 `P1H2raw` + 9 个空格，长度 96 B。
- 哨兵 `0x605F2A00`：三包均为 `00 00 00 00`。P0S0B 的哨兵是 `DE AD BE EF`。
- 这是**有意的行为级偏离**：P0S0B APP1 桩在 `0x605F2483..2491` 检查 `0x605F2A00 == 0xDEADBEEF`；不等则跳到 `0x605F250B`（复制模板、清 data+0x0A/0x0B，不写字段）。H1/H2 桩把字段写进模板后，哨兵为 0 使 APP1 走“只复制模板”分支，从而把 H1/H2 的字段原样写进 EXIF。**钩点/桩字节保留，行为路径改变**；文档应明说，否则下一位读者会误以为哨兵被破坏。
- 容器 checksum：`oly_container.parse()` 已逐块校验；三包均有效。
- 96 B 记录落点 `0x61894CA4..0x61894D04`，不碰 `k/key`（UserComment +0..+7）与 B73 标记（+0x10..+0x13）。

## 8. Builder 与 verifier 交叉核对

### 8.1 builder

`tools/build_hsl_h1h2.py` 211 行：

- 从 `P0S0B.BIN` 出发，只写 H1/H2 钩、对应桩、哨兵、模板；不碰 key/APP1。
- H1 patch 5 B `DC rel32`；H2 patch 6 B `DC rel32 + 00`。
- `H1_ASM` / `H2_ASM` 与上面的反汇编一致；H2 明确用 32 位 `mov (964,a0),d0`。
- 自检只覆盖“钩点字节/目标/桩长度/哨兵/模板 magic”，不解析容器 checksum；容器校验由 `oly_container` 独立完成。

### 8.2 verifier

最终 `tools/verify_hsl_h1h2_sim.py`：

- sha256 `c98a39a523f4cafc8170e3eafed8a24fb95c06f6134aa51f1c0aff7aba1c232e`，mtime 2026-11-25 20:47。
- 内容包含 `--code 0x60470000:0x60000`（H1/H2 所在段映射）与 `tpl_img`（poke 镜像真实模板），这两项是旧版缺失的。
- 运行结果：

```text
=== H1 PASS (11 checks, 0 fail) -> .tmp/hsl_h1_sim.json
=== H2 PASS (10 checks, 0 fail) -> .tmp/hsl_h2_sim.json
=== BOTH PASS (19 checks, 0 fail) -> .tmp/hsl_both_sim.json
SIM_OK 3/3
```

- 审查过程中曾在 20:45 看到旧版（无 `--code`、把模板 poke 成 0）失败 0/3；该失败**不是包缺陷**，是 verifier 旧版本。最终 20:47 版已修复并通过。报告只把最终版作为证据；旧版结果不引用。
- 断言覆盖：钩点重定向、桩跑到返回点、无 fault、模板字段、EXIF 模板格式。H2 的 `M` 是 32 位读，检查了 `M==0xDEADBEEF`（合成值），未把 16 位截断当通过。

## 9. 发现

| id | 严重度 | 问题 | 要求修复 |
|---|---|---|---|
| F1 | medium | `docs/color/HSL-P1C-PROBE.md:73` 写 `M=movhu (0x3C4,a0)`（u16），与 stock/builder/包内 32 位 `mov (964,a0),d0` 不一致。 | 把设计文档改为 32 位读，并说明 `M` 是 32 位 mask；否则后续按文档改包会截断高 16 位。 |
| F2 | medium | H2 桩 90 B，超过 P1C 设计 H2 上限 64 B；占据 `0x605F2640..2699`，与 P1C H3 桩起点 `0x605F2680` 重叠。三个 standalone 包无 H3，当前无碰撞；但不能直接并入 P1C/H3。 | 合并 P1C 前把 H2 桩压缩到 ≤64 B 或搬到不与 H3 重叠的地址；在 H1H2 文档写清“standalone only”。 |
| F3 | low | 哨兵 `0x605F2A00=0` 使 P0S0B APP1 走复制模板分支；这是让 H1/H2 字段生效的必要条件，但文档未说明。 | 在 `HSL-P1-H1H2.md` 明说“hook-level 保留、behavior-level 有意改走模板复制分支”。 |
| F4 | info | builder 自检不校验容器 checksum，也不校验 H1/H2 字段在 APP1 后的完整输出。 | 不必修包；把 `oly_container.parse` 与 verifier 作为发布前检查即可。 |
| F5 | info | H1 61 B、H2 90 B，均无 `call`；H1 保存 a0，H2 保存 a1/a3，反汇编未发现寄存器/栈 clobber。 | 无。 |

**无阻断（blocking）发现**。包可以按 standalone 探针使用；但不能把它当 P1C 的 H1/H2 直接合并包，且设计文档需订正。

## 10. 复现

```bash
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import oly_container as oc
for k in ('H1','H2','BOTH'):
    b=open(f'build/HSL_{k}.BIN','rb').read()
    bs=oc.parse(b)
    print(k, len(b), len(bs), [len(x.payload) for x in bs])
PY

python tools/verify_hsl_h1h2_sim.py
```

预期：三包 3 blocks/21,364,672 B payload；verifier `SIM_OK 3/3`、H1 11/0、H2 10/0、BOTH 19/0。

## 11. 证据边界

- 容器/钩点/桩/模板/哨兵/diff：**静态已证**（直接字节与反汇编）。
- `SIM_OK 3/3`：**模拟已证**，只覆盖桩的寄存器/内存搬运与返回；libsim 是合成上下文，不代表真机半按/报文时序。
- P0S0B APP1 的模板复制分支：**静态推断**（由指令与偏移），未在真机验证。
- H1/H2 字段的真实 ISP 语义、页面/时隙是否被消费：**未证**；本报告不把它当已证结论。
- 不写卡、不刷机、不构建；未改任何构建产物或原报告。

## 11. 复核后状态（2026-11-25）

- F1（medium）已关闭：`docs/color/HSL-P1C-PROBE.md` 的 H2 `M` 已改为 32 位 `mov (964,a0),d0`，并注明不能用 `movhu`。
- F2（medium）已记录：`docs/color/HSL-P1-H1H2.md` §5 已写明 H2 桩 90 B、standalone only、与 P1C H3 起点重叠，不能直接并入。
- F3（low）已记录：同 §5 已写明哨兵 `0x605F2A00=0` 是有意行为路径改变，不是写坏。
- 包本身与 verifier 未改；三包 sha 仍为 `e0b86397…`、`83874799…`、`6ce06db2…`。
