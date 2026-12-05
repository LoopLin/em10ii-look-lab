# HSLGATE2 计数器探针审计（t149）

日期：2026-11-25  
对象：`build/HSL_GATE2.BIN`（69,599,232 B，sha256 `66ec2397cd4dcb77e1b1b4a7be82f2f1576d747d81ad244754c3ab9195687eea`）、`tools/build_hsl_gate2.py`  
性质：只读静态审计；不写卡、不刷机、不改包、不构建。  
结论：**PASS_WITH_FINDINGS（无阻断）**。钩点、返回点、栈配平、d1 恢复、四个分类槽/总计数、分支覆盖、模板 magic/tail、P0S0B APP1 写手路径均核对通过；发现 4 条非阻断问题（总计数包含 C=0、计数 u16 溢出未处理、APP1 走哨兵 0 的复制分支、builder 自检未含容器 checksum）。

## 0. 结论摘要

- H1 钩 `0x604B9754` 5 B `dc ac 8e 13 00` → `0x605F2600`，返回 `0x604B9759` 正确；桩在段 3 `[0x603F0000,0x60662000)` 内。
- 栈：`add -8,SP`；`d1→(0,SP)`、`a0→(4,SP)`；无 `call`，所有分支汇合 `.Ldone` 后恢复 `a0`/`d1`、`add 8,SP`。配平。
- 偏移：O +8(u32)、C0 +12(u16)、C1 +14(u16)、R38 +16(u32)、C +20(u16)、F +22(u8)、F00D +24(u16)、A200 +26(u16)、A600 +28(u16)、other +30(u16)、total +52(u16)。**无重叠**。
- 分支：`0xF00D→+24`、`0xA200→+26`、`0xA600→+28`、`0→不分类`、其他→`+30`；每值只走一条，A600 落入 `.Ldone`，无双计数；total 每次 +1（包含零）。
- 模板：`0x605F2AB0` 96 B，magic `HSLGATE2`，+80 `P2GATE`+10 空格；APP1 写手仍是 P0S0B 的 `0x605F2470` 桩，通过哨兵 0 走 `0x605F250B` 的 96 B 模板复制路径。
- 只读：未改包/构建产物；未写卡/刷机。

## 1. 证据等级

- **静态已证**：容器结构、钩点/返回字节、stub 反汇编、偏移/分支、模板/哨兵。
- **静态推断**：P0S0B APP1 的哨兵 0 分支由指令与偏移确定；本包未跑 libsim，不声称 APP1 端到端已证。
- **未证**：真机上 H1 每帧/每次调用次数、C 值分布、计数 u16 溢出前的持续时间；本报告不把这些当已证。

## 2. 包与钩点

`tools/oly_container.py` 解析：3 blocks，payload 21,364,672 B，payload sha256 `df247160f2b1b44a05d46902a2b1ed79d0aefee03c7caa97ef236c5b22ce79b4`；容器 sha 与任务一致。

```text
stock 0x604B9754: F1 7D 71 A0 00   add a3,a1 / mov (a1),d0 / cmp 0,d0
pkg   0x604B9754: DC AC 8E 13 00   jmp 0x605F2600
pkg   0x604B9759: C8 2D            beq 0x604B9786（stock 同字节）
```

- 5 B 覆盖 stock 的三条指令（`add a3,a1` 2 B + `mov (a1),d0` 1 B + `cmp 0,d0` 2 B）；返回点正是 stock 的 `beq`。
- `check_stub_region.py --target 0x605F2600 --caller 0x604B9754`：`STUB_OK`，段 3 `[0x603f0000,0x60662000)`，余量 457,216 B。

## 3. 栈与 d1/a0 配平

stub 入口到出口：

```text
add -8,SP
mov d1,(0,SP)
mov a0,(4,SP)
mov 0x605F2AB0,a0          ; TPL
...
.Ldone:
movhu (52,a0),d0
add 1,d0
movhu d0,(52,a0)
mov (4,SP),a0
mov (0,SP),d1
add 8,SP
mov 0x3c0,a1
add a3,a1
mov (a1),d0
cmp 0,d0
jmp 0x604B9759
```

- 帧 8 B 正好容纳 `d1`(0) + `a0`(4)；没有 `call`，因此不存在“返回地址覆盖 SP+0”的 H1/H2 类问题。
- 所有分类路径（F00D/A200/A600/other/zero）都汇合 `.Ldone`；`d1` 在计数分支被覆盖，但出口从 `(0,SP)` 恢复；`a0` 从 `(4,SP)` 恢复。
- `a1` 没有保存/恢复，但出口按 stock 重新设为 `ctx+0x3C0`，与 H1 原流程一致；`d0` 也按 stock 重放。
- SP 在出口恢复（`add 8,SP`）。

## 4. 偏移与重叠（96 B 模板）

| 字段 | 偏移 | 宽度 | 说明 |
|---|---:|---:|---|
| O | +8 | u32 | `*(ctx+0x3C0)`，H1 原门值 |
| C0 | +12 | u16 | `ctx+0x0C` 首份快照 |
| C1 | +14 | u16 | `ctx+0x10` |
| R38 | +16 | u32 | `*(obj+0x38)`（a2+56） |
| C | +20 | u16 | 分类用 `ctx+0x0C` |
| F | +22 | u8 | `ctx+0x42F` |
| F00D | +24 | u16 | C==0xF00D 计数 |
| A200 | +26 | u16 | C==0xA200 计数 |
| A600 | +28 | u16 | C==0xA600 计数 |
| other | +30 | u16 | 非零且非上述三值 |
| total | +52 | u16 | 每次 H1 进入 +1 |

**重叠检查**：+8..11、+12..13、+14..15、+16..19、+20..21、+22、+24..25、+26..27、+28..29、+30..31、+52..53，互不重叠；+23、+32..51、+54..95 空闲。与 `tools/build_hsl_gate2.py:119` 的 `C:20,F:22,F00D:24,A200:26,A600:28,other:30,count:52` 一致。

## 5. 分支语义

反汇编（`0x605F2632..0x605F267C`）：

```text
movhu (12,a3),d0
cmp 0xf00d,d0 ; beq .Lf00d
cmp 0xa200,d0 ; beq .La200
cmp 0xa600,d0 ; beq .La600
cmp 0,d0      ; beq .Ldone
movhu (30,a0),d1; add 1,d1; movhu d1,(30,a0); bra .Ldone
.Lf00d: movhu (24,a0),d1; add 1,d1; movhu d1,(24,a0); bra .Ldone
.La200: movhu (26,a0),d1; add 1,d1; movhu d1,(26,a0); bra .Ldone
.La600: movhu (28,a0),d1; add 1,d1; movhu d1,(28,a0)
.Ldone: movhu (52,a0),d0; add 1,d0; movhu d0,(52,a0)
```

- 四个非零分类 + “其他”各只走一条；`A600` 落入 `.Ldone`，无额外 `bra`，不会双计数。
- `C==0` 直接 `.Ldone`，不进入 F00D/A200/A600/other；total 仍 +1。
- **语义提示**：`total` 是“所有 H1 进入次数”，包含 `C==0`；不是四类之和。build 文档也写“total H1 invocations”，但若下游把 total 当四类之和会差一个 zero 计数。建议在记录/文档中写明。

## 6. 模板、哨兵与 APP1 写手

- 模板 `0x605F2AB0..0x605F2B0F` 96 B：前 8 B `HSLGATE2`；+80 起 `P2GATE` + 10 空格（`50 32 47 41 54 45 20…`）。
- 哨兵 `0x605F2A00` = `00 00 00 00`。
- APP1 钩 `0x604F8F4E` 与桩 `0x605F2470` 与 P0S0B 逐字节相同（diff 未触及）。
- P0S0B APP1 写手在 `0x605F2483..2491` 取 `*(0x605F2A00)` 与 `0xDEADBEEF` 比较；不等（本包为 0）跳到 `0x605F250B`：
  - `0x605F250B..2527` 从 `0x605F2AB0` 复制 24×4=96 B 到 `0x61894CA4`；
  - `0x605F2529..253C` 清 `data+0x0A/0x0B`、写 `data+0x10`（ring ptr）；
  - 这些是 **data 区**（0x605F2A00），不是模板 0x605F2AB0，故不会清掉 H1 的 O/C/C0/C1/R38/计数。
- 因此 APP1 走的是 P0S0B 的 **哨兵-不匹配复制分支**，不是“正常字段更新分支”；这是让 stub 预先写好的模板字段原样进入 EXIF 的必要行为。H1/H2 包已用同一路径通过 libsim 3/3；本包未跑 verifier，故本报告只把它标为“静态路径一致”，不称端到端已证。

## 7. 发现

| id | 严重度 | 问题 | 建议 |
|---|---|---|---|
| F1 | low | `total +52` 包含 `C==0` 的进入，不等于四个分类槽之和；build 文档只写“total H1 invocations”，未强调差值。 | 在 `HSL_GATE2` 记录说明或下游解析中写明 `total = F00D+A200+A600+other+zero`；若只想看四类，使用四项相加。 |
| F2 | low | 四个分类槽与 total 都是 u16，`add` 后 `movhu` 截断；超过 65,535 次会回绕，没有饱和/溢出标记。 | 长跑前复位/分段；或在文档注明“u16 回绕，仅适合短探针”。 |
| F3 | info | APP1 走哨兵 0 的复制分支，而非 P0S0B 正常字段更新分支；本包没有对应 verifier。 | 如果对 APP1 端到端有要求，另做 libsim/真机确认；当前只能确认代码路径与 P0S0B 相同。 |
| F4 | info | builder 自检只覆盖 sentinel/template/hook/stub，不校验容器 checksum；独立 `oly_container.parse` 已确认容器有效。 | 发布前把容器 checksum 检查纳入自检即可。 |

无 blocking 发现。未发现地址/偏移/栈/分支/模板阻断问题。

## 8. 复现

```bash
sha256sum build/HSL_GATE2.BIN
# 66ec2397cd4dcb77e1b1b4a7be82f2f1576d747d81ad244754c3ab9195687eea

python - <<'PY'
import sys; sys.path.insert(0,'tools')
import oly_container as oc
from mn10300_dis import Decoder
B=0x60021020
b=oc.parse(open('build/HSL_GATE2.BIN','rb').read())[0].payload
print(b[0x604B9754-B:0x604B9754-B+5].hex())  # dcac8e1300
for pc,nb,raw,mn,ops,rule in Decoder().disasm(b,0x605F2600-B,0x93,B):
    print(hex(pc), raw.hex(), mn, ops)
PY

python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9754
```

预期：钩点 `dc ac 8e 13 00`；stub 147 B；`STUB_OK` 段 3；tpl `HSLGATE2`、尾 `P2GATE`。

## 9. 证据边界

- 本报告是静态审计：钩点/桩/偏移/分支/模板/哨兵为字节与反汇编证据。
- 未运行 libsim/真机；H1 的真实调用次数、C 值分布、APP1 在真实 JPEG 上的输出未证。
- 未改包、未写卡、未刷机、未构建；仅新增本审计文件。
