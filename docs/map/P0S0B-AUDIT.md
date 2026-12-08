# P0S-0B 键码入口只记录探针独立审核（t92）

- 审核对象：`build/P0S0B.BIN`（P0S-0B，key 钩 `0x60180164` + RAM 环 + APP1 写 EXIF，零 fileif）
- 对象 sha256：`9d47f519762c892f6fd3070241d7fe54c087bc3da7efb4b2491e7a511f6b65e7`（69,599,232 B）
- 审核时间：2026-11-24
- 结论：**可申请上卡**（仅作为“0x60180164 处 d0 是否等于 0x100”的单一记录探针；不把 0x100 预先写成已证事实，不用于任何 fileif/LOOKS 动作）。

## 0. 结论与边界

1. 机械面：25 段 / 567 B 全部在 5 段白名单；P40b、tone、matrix、chroma 均 0 改动；两桩 0 fileif call、0 卡路径字符串；EXIF 记录 `0x61894CA4..0x61894D03` 避开 k/key/B73。
2. 钩/桩：key 钩 5 B 完整替换 stock 两条指令，尾跳回 `0x60180169` 并复刻 `mov a0,d2` / `movbu d2,(4,SP)`；APP1 桩复刻 stock `mov a0,(28,SP)` 并重建 `d0=a0+0xbc`；栈/寄存器平衡。
3. 键码语义：静态显示 `0x601800C7` 的 `d0 = *(table + index*8)`，即表项首 u32；`0x100` 不是调用点立即数，S1=0x100 来自 t86 的模拟实测，不是字节级静态常量。**本包就是去真机判别这一条**，报告不把它写成已证。
4. 非 0x100：`0x101`/`0x89` 只进环，不置 latch、不进 fileif；包内无 fileif、无路径串。
5. 门禁：model/audit/STUB_OK/second_verify/CAPS/libsim 全过；`patch_check --reach 0x601800D4 0x60180164` 实测 FAIL，按队长口径记为**函数入口钩的门定义例外**，不写成 `reach PASS`；替代证据见 §4。
6. `tools/verify_caps.py` 的 p4s0b 档为**追加**，旧档 p4s0a/p4s0r/p4t0b/p4t0c2 回归 5/5；见 §6。

## 1. 对象与布局

| 项 | 值 |
|---|---|
| 包 | `build/P0S0B.BIN` |
| sha256 | `9d47f519…f6b65e7` |
| key 钩 | `0x60180164`，stock `f1 d2 f8 9a 04`（mov a0,d2; movbu d2,(4,SP)）→ `dc 32 ab 01 00`（jmp `0x6019AC96`） |
| key 桩 | `0x6019AC96..0x6019AD3F`，169 B，段 1 洞（余量 189,290 B） |
| key 返回点 | `0x60180169`（stock `mov a1,d3`） |
| APP1 钩 | `0x604F8F4E`，stock 8 B → `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） |
| APP1 桩 | `0x605F2470..0x605F25B8`，328 B，段 3（余量 457,616 B） |
| 数据 | `0x605F2A00..0x605F2B10`，272 B；P40b `0x605F2600..0x605F2674` 逐字节等于 stock |
| 记录 | `0x61894CA4` 起 96 B，模板 `P0S0B H=. K=... D=.. S=.... N=..` |

## 2. 钩重放、返回点、栈/寄存器

stock：

```text
60180164  f1 d2        mov a0,d2
60180166  f8 9a 04     movbu d2,(4,SP)
60180169  f1 d7        mov a1,d3      ← 返回点
```

包内 key 桩尾部：

```text
6019ad32  f8 fe 30     add 0x30,SP
6019ad35  f1 d2        mov a0,d2       ← 重放 stock 第 1 条
6019ad37  f8 9a 04     movbu d2,(4,SP) ← 重放 stock 第 2 条
6019ad3a  dc ...       jmp 0x60180169
```

- 桩入口 `add -0x30,SP`，保存 d0/d1/d2/d3/a0/a1/a2/a3 到 `(4..0x20,SP)`；出口逐项恢复并 `add 0x30,SP`。
- `movbu d2,(4,SP)` 在恢复后的调用者栈帧上执行，写的是 stock 期望的 `(4,SP)` 槽。
- 返回点 `0x60180169` 的 `mov a1,d3` 由 stock 继续执行，桩未跳过。
- APP1 桩 `0x605F2470` 首条为 `mov a0,(28,SP)`，与 stock `0x604F8F4E` 一致；`add -0x20,SP`，保存 d1..a3；尾部恢复 `d0=a0+0xbc`，`add 0x20,SP`，`jmp 0x604F8F56`（stock 在此写 `(32,SP)`）。

独立反汇编与 `verify_caps` 的 `stub_integrity` 均确认两钩字节为目标 DC、尾跳为返回点。

## 3. d0 的静态数据流与 S1=0x100 的证据等级

关键静态链（stock）：

```text
601800b3  mov (60,SP),a0          ; 表基址（由调用者帧传入）
601800bb  asl 0x3,d0              ; index * 8
601800be  add d0,a0               ; 表项 = base + index*8
601800c7  mov (a0),d0             ; d0 = 表项首 u32
601800d4  call 0x60180164,[d2,d3],0x18
```

- 因此 `0x60180164` 入口的 `d0` 是**表项首 u32**，不是 `0x601800D4` 处的立即数。
- stock 在该调用点没有 `0x100` 立即数；`mov 0x100,d3` 是**包内**用于比较的常量（`2f 00 01`），不是 stock 的证据。
- S1=0x100 的现有证据是 t86 的 om-emu 实测（按键 `0x100` 在 `0x601800D4` 处进入 d0）；这是**模拟**，不是字节级静态常量。
- 结论：本包不把“0x100 已证”写成事实；它只负责在真机上记录“是否见到 0x100”。如果真机记录 `H=0 K=000 N>=1`，说明入口被调用但 d0 不是键码；`N=00` 说明该路径未调用。**这是探针，不是证明。**

## 4. 函数入口钩的门定义例外

`python tools/patch_check.py --reach 0x601800D4 0x60180164` 实测 **rc=1 / FAIL**：

```text
0x601800FC `blt 0x6018009B`：可跳过插入点
0x60180113 `jmp 0x60180070`：可跳过插入点
```

核查实际控制流：

- `0x601800D4` 是 `call 0x60180164`；`0x601800FC` 与 `0x60180113` 都在 **call 之后**、属于调用者循环体的回边。
- 两条分支的目标 `0x6018009B` / `0x60180070` 都是循环顶；无论走哪条，**必须先执行过 `0x601800D4` 的 call**，不可能“跳过插入点”。它们只是让循环再转一圈。
- `patch_check` 把 `[0x601800D4, 0x60180174)` 当成一条线性路径扫描，跨了调用者循环体与被调函数序言，因此对**函数入口钩**产生误报。

替代门槛（全部独立复核）：

| 证据 | 结果 |
|---|---|
| 全镜像 functions-index 76,624 个函数内扫描 `call` 目标 | 直接调用者**恰 1 处**：`0x601800D4`（`cd 90 00 c0 18`） |
| 同一扫描的 rel8 分支目标 | 指向 `0x60180164` 的 **0 处** |
| 4 字节小端 `64 01 18 60`（函数指针引用） | **0 处** |
| 钩字节 / 尾跳 / prologue 重放 | 见 §2，正确 |
| `verify_caps --pkg p4s0b` | `CAPS_OK 5/5`，`stub_integrity` 覆盖两钩 |
| `second_verify` | `PASS block=0 warn=0`，25 段 / 567 B 全在 allow |
| libsim 0x100/0x101/0x89 | 6/6 用例、26/26 检查通过（见 §7） |

**记录方式**：这是“函数入口钩的门定义例外”，不是 `reach PASS`。该例外成立；若队长不接受该例外，则应判不可上卡。本报告不把它写成 PASS，也不自行修改门定义。

## 5. 非 0x100、latch、环、清环

- code_key 在 `0x6019ACF2` 取 `mov 0x100,d3`，`0x6019ACF5` 比较；不等则直接走恢复/重放，不置 latch、不写 K/D/S。
- 但环写发生在比较之前（`0x6019ACC8..ACED`）：**每条 key message 都记一条**（0x101、0x89 等也进环），`N` 是消息条数，不是“半按次数”。
- latch 在 `0x6019ACF8..AD06` 置 bit0，`0x6019AD09..0B` 写 K（movhu 0x0100），`0x6019AD0E..15` 写 D（a0 低字节），`0x6019AD18..1F` 写 S（SEQ）。只有首次 `d0==0x100` 写 K/D/S；第二次不覆盖，S 仍 0001。
- APP1 桩在拷贝 96 B 后 `0x605F2529..253C` 清 `N=0`、`SEQ=0`、`RINGPTR=0x605F2A40`；K/D/S 保留作为证据。清环与拷贝之间没有锁/关中断，若此时有 key message，环记录可能丢失；这是未证并发边界（低）。

## 6. verify_caps.py 追加改动审计

- `.tmp/t91/add_p4s0b.py` 只做两件事：在 `_print_table` 前插入 `P4S0B_CAPS` / `STUB_CHECKS_T0B0` / `STUB_TARGETS_T0B0` / `WHITELIST0_T0B0` / `cap_t0b0_layout`；在 `--pkg` choices 与映射中追加 `"p4s0b"`。
- 既有档位未改；独立回归：
  - `p4s0a` → `CAPS_OK 5/5`
  - `p4s0r` → `CAPS_OK 5/5`
  - `p4t0b` → `CAPS_OK 5/5`
  - `p4t0c2` → `CAPS_OK 5/5`
- 追加本身在 t91 写范围之外（报告 §8 已注明）；本审核确认“只增不改”，回归通过。

## 7. 独立 libsim（6 用例 / 26 检查）

用 `.tmp/t92/sim_p0s0b.py`（从 t91 脚本复制，输出改到 `.tmp/t92`，不写 build）重跑：

| 用例 | 记录 | 检查 |
|---|---|---|
| `press_ok` d0=0x100 | `P0S0B H=1 K=100 D=34 S=0001 N=01` | latch/K(u16)=0x0100/环 1 条/APP1 清环/K,S 保留 |
| `key_s2` d0=0x101 | `H=0 K=000 D=00 S=0000 N=01` | latch 未置，只进环 |
| `key_menu` d0=0x89 | `H=0 K=000 D=00 S=0000 N=01` | latch 未置，只进环 |
| `second_press` 两次 0x100 | `H=1 K=100 D=34 S=0001 N=02` | S 仍 0001；N=2 |
| `sentinel_cleared` | 模板原文 | 哨兵坏时直接重放，不写字段 |
| `ring_saturate` 10 条 | `H=1 K=100 D=34 S=0007 N=08` | N 封顶 8，SEQ=10 |

结果：`closed=true`，`sha=9d47f519…`，`cases=6`，`fails=[]`，`rc=0`；每例 tone 窗口 0 变化、`no_fileif_call` / `no_path_string` 结构断言通过。

## 8. 独立 diff 与 EXIF

- 25 段 / 567 B；白名单外 0 段；分段：hook_key 5、code_key 167、hook_app1 7、code_app1 284、data 104。
- tone `0x605DAF44..0x605DB744` 0；matrix `0x605DEEE0..0x605DEF28` 0；chroma `0x605DEB44..0x605DEC98` 0；P40b `0x605F2600..0x605F2674` 0。
- EXIF 记录 `0x61894CA4..0x61894D03`：UserComment `0x61894C90` 的 k `+0..3`、key `+4..7`、B73 `+0x10..13` 均在记录之前，未覆盖；96 B 不越出 117 B UserComment 窗口。

## 9. Findings

| id | 严重度 | 问题 | 处理 |
|---|---|---|---|
| F1 | medium | `0x60180164` 的 d0 是表项首 u32（`0x601800C7`），不是立即数键码；S1=0x100 只有 t86 模拟实测，没有 stock 字节级常量。 | 不要把 0x100 写成已证；本包只做真机判别。 |
| F2 | medium | 环记录每条 key message（0x101/0x89 也记），`N` 不是半按次数；按下/松开是否各一条未证；S 是首次 latch 的序号，不是计数。 | 报告/判据不要把 N=01 当“一次半按”；真机需结合 K/S/环。 |
| F3 | low | APP1 拷贝 96 B 后清环，无锁/关中断；拷贝与清空间的新消息可能丢环记录。 | 记录为未证并发边界；不要从单拍 N 推断完整性。 |
| F4 | low | `patch_check --reach` 对函数入口钩误报 FAIL（0x601800FC / 0x60180113 均在 call 后）。 | 按队长口径记为门定义例外；不写成 reach PASS；若队长不接受则不可上卡。 |
| F5 | low | `tools/verify_caps.py` 在 t91 写范围外被追加 p4s0b 档。 | 已确认只增不改，旧档回归 5/5；随包记录。 |
| F6 | low | APP1 钩有 2 个调用者（0x604F8DF8 / 0x604FD5C4），哪条是照片 EXIF 路径未在真机分辨；非照片路径也可能写记录。 | 记录为未证；只影响证据归属，不影响只读安全。 |

## 10. 结论

**可申请上卡。** 该包是“`0x60180164` 的 d0 是否等于 0x100”的单一记录探针：无 fileif、无路径串、无 tone/matrix/chroma 写、P40b 未装；机械门禁（除按口径例外处理的 `--reach`）全过；替代门槛（唯一直接调用者、0 rel8/指针入口、钩/prologue/尾跳、CAPS、second_verify、libsim 三例）成立。

前提与限制：
- 不把 S1=0x100 当已证；真机记录才是判别。
- 不把 `N` 当半按次数；它只是环内消息数。
- `--reach` 是函数入口钩的门定义例外，不是 PASS；若队长不接受该例外，本结论改为不可上卡。
- 未写卡、未刷机；上卡需单独授权。

## 11. 复现

```text
python tools/oly_container.py build/P0S0B.BIN --out .tmp/t92/dec --code-base 0x60021020
# key 桩 0x6019AC96 169 B / APP1 桩 0x605F2470 328 B（base 0x60021020）
python tools/model_gate.py --pkg build/P0S0B.BIN
python tools/audit_beta_pack.py build/P0S0B.BIN
python tools/patch_check.py --run build/P0S0B.BIN .tmp/t91/p0s0b_check.json          # rc=1，例外见 §4
python tools/patch_check.py --reach 0x601800D4 0x60180164                           # rc=1，例外见 §4
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x60180164 --need 169
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 328
python tools/second_verify.py build/P0S0B.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0B.allow.json
python tools/verify_caps.py --pkg p4s0b --bin build/P0S0B.BIN
python .tmp/t92/sim_p0s0b.py
```

## 12. 边界

- 本次未写卡、未刷机、未推送；未改固件。
- 真机判据（t91 报告 §10）未执行；本报告只审离线包。
- `0x100` 语义、入口调用次数、按下/松开条数、APP1 两调用者归属、清环并发，均未真机证。
- 本报告不把机械通过当作 S1 语义已证，也不把 `--reach` 例外写成 PASS。
