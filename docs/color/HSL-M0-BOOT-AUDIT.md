# M0 开机重启审计：0x604B811D tap 是否 boot 可达

状态：只读静态 + 一次 om-emu 计数（stock 镜像，不构建、不写卡、不刷机）。
对象：`build/HSL_M0.BIN` sha `ebd5bded3b554f8ab84fcabf488f231037fb1fafe17c639ceb895930ae51b4fc`；对照 `build/HSL_H1PROBE3.BIN`（能开机，拍到 239–242）。
证据等级：静态已证 / 模拟 / 静态推断 / 未证。

## 0. 结论（先看这里）

1. **M0 的两个桩都写错了返回跳转**：`ret`/resume 的 `DC` 用的是**相对位移**编码，但 M0 桩里填的是**绝对地址**。
   - tap 桩尾 `0x605F2532: dc 2a 81 4b 60` → 目标 `0x605F2532 + 0x604B812A = 0xC0AAA65C`（应为 `0x604B8124`）。
   - APP1 桩尾 `0x605F2635: dc 5d 8f 4f 60` → 目标 `0x605F2635 + 0x604F8F5D = 0xC0AEB592`（应为 `0x604F8F56`）。
   - 对照 H1PROBE3 的 APP1 桩尾 `0x605F2649: dc 0d 69 f0 ff` → `0x604F8F56`（正确相对位移）。
   ⇒ **第一次进入任一钩子就会跳到 0xC0Ax_xxxx 的未映射区**，等于立即复位。这是最可能的 boot loop 直接原因（tap 先命中，所以先炸）。
2. **0x604B811D 的 6 B 窗口跨两条指令但边界合法**：`86`(`mov d1,d2`, 1 B) + `fc ca 66 00 01`(6 B `cmp 0x1010066,d2` 的前 5 B)。patch 到 `0x604B8124` 正好是 `c6 05 bcc` 的起点，桩内已复刻 `mov d1,d2; cmp 0x1010066,d2` ⇒ 语义闭合。**全镜像没有任何分支以 `0x604B811D..0x604B8123` 为目标**（静态已证）。
3. **boot 可达性**：该函数 `0x604B8098`（648 B）只有 2 个调用点 —— `0x604AA237`（preview host thunk `0x604AA228`，20 B）与 `0x604B85C9`（1,231 B 的帧/格式 builder）。二者都在**预览/取景链**上，不是 boot 初始化函数；但 M0 真机“开机即重启”与“LV/首帧 builder 在开机后很快启动”一致，**不能排除 boot 后 1 秒内命中**。om-emu 3,644,955 条指令（到 state 0x108）里 `0x604B811D`/`0x604B8098`/两个调用者命中 **全 0** —— 但 om-emu 不驱动预览链（t69 已证 13 个预览目标全 0），故这只是弱否定证据，**不能**据此断言 boot 不可达。
4. **寄存器保存区不是问题**：`0x605F25C0/C8/CC/D0` 落在 seg3 `0x603F0000..0x60662000`（RAM 副本），写入有效；桩的保存/恢复语义本身自洽。
5. **建议**：先把两个 resume 改成正确的**相对位移**（这是唯一需要的修复），再谈换点；若仍要“肯定在开机完成后”，用 3 个候选（§5）并在桩里加 boot gate。

## 1. 站点与边界

```
604B80E4 f8 46 30      movbu (48,a2),d1
604B80E7 80 01         mov 0x1,d0
604B80E9 f8 c9 02      asr 0x2,d1
604B80EC f2 01         and d0,d1
604B80EE 15            extbu d1
604B80EF f0 01         mov (a1),a0
604B80F1 15            extbu d1
604B80F2 f8 48 1c      movbu (28,a0),d2
604B80F5 a6            cmp d1,d2
604B80F6 c9 11         bne 0x604B8107
... (相等路径 0x604B80F8..0x604B8104 ret)
604B8107 95 08         mov 0x8,a1
604B8109 f1 79         add a2,a1
604B810B f0 45         movbu (a1),d1
604B810D f8 41 01      movbu (1,a1),d0
604B8110 f8 69 02      movhu (2,a1),d2
604B8113 f8 c1 18      asl 0x18,d1
604B8116 f8 c0 10      asl 0x10,d0
604B8119 f2 11         or DmDn
604B811B f2 19         or DmDn
604B811D 86            mov d1,d2          ← 6 B 窗口起点
604B811E fc ca 66 00 01 01  cmp 0x1010066,d2   ← 6 B 指令（窗口吃掉前 5 B）
604B8124 c6 05         bcc 0x604B8129     ← resume
604B8126 cc fa 01      jmp 0x604B8320
604B8129 fc ca 96 00 00 02  cmp 0x2000096,d2
604B812F c7 05         bls 0x604B8134
604B8131 cc ef 01      jmp 0x604B8320
604B8134 fc c2 9b ff fe fe  add 0xfefeff9b,d2
...
```

- 分支目标普查（全部 code_ranges 的 bcc/bra）：**没有**任何分支落在 `0x604B811D..0x604B8123`。
- 函数：`0x604B8098`（648 B，到 `0x604B8320`）；入口 `92 47 04 46 08 83 …`（取 look group：`movhu (1078,a2); cmp 0x101; bne`）。
- 调用者：`0x604AA237`（thunk `0x604AA228`，20 B，参数 a0=SP+8、a1=SP+12、a2=原 a1、a3=原 a0）、`0x604B85C9`（1,231 B builder，参数 d0=SP+0x44、d1=SP+0x48）。
- 无第三调用者、无函数指针字面量引用（`struct.pack` 扫描 0 命中）。

## 2. M0 的改动（vs stock，9 段 / 122 B）

| 段 | stock | M0 | 说明 |
|---|---|---|---|
| `0x604B811D` 6 B | `86 fc ca 66 00 01` | `dc e3 a3 13 00 cb` | `DC` + disp `0x0013A3E3` + nop；`0x604B811D+0x13A3E3 = 0x605F2500`（相对，正确） |
| `0x604F8F4E` 8 B | `43 1c f1 d0 fa c0 bc 00` | `dc b2 96 0f 00 cb cb cb` | 到 `0x605F2600`（相对，正确） |
| `0x605F2500` 47 B | 0 | tap 桩 | 见 §3 |
| `0x605F2530` 7 B | 0 | `01 01 dc 2a 81 4b 60` | 桩尾（含坏 jmp） |
| `0x605F2600` 6+30+14+5 B | 0 | APP1 桩 | 见 §3 |

## 3. 两个桩的问题

### 3.1 tap 桩（0x605F2500）

```
605F2500 fc 85 c8 25 5f 60   mov d1,(0x605f25c8)      ; 存 d1
605F2506 fc 89 cc 25 5f 60   mov d2,(0x605f25cc)      ; 存 d2
605F250C fc 88 d0 25 5f 60   mov a2,(0x605f25d0)      ; 存 a2
605F2512 fc de c0 25 5f 60   mov 0x605f25c0,a2        ; 标记区
605F2518 66                  mov d1,(a2)              ; 存 key(d1)
605F2519 fc a5 c8 25 5f 60   mov (0x605f25c8),d1      ; 恢复
605F251F fc a6 cc 25 5f 60   mov (0x605f25cc),d2
605F2525 fc a2 d0 25 5f 60   mov (0x605f25d0),a2
605F252B 86                  mov d1,d2                ; 复刻
605F252C fc ca 66 00 01 01   cmp 0x1010066,d2         ; 复刻
605F2532 dc 2a 81 4b 60      jmp 0x604B812A?? → 实际 0xC0AAA65C   ★
```

- 复刻与保存/恢复都对；**唯一致命的是最后一条 jmp**：`DC` 的操作数是相对位移，但这里填的是绝对地址 `0x604B812A`。实际执行 `PC = 0x605F2532 + 0x604B812A = 0xC0AAA65C`。
- 正确应为 `DC` + `(0x604B8124 - 0x605F2532)` 的 32 位补码（≈ `0xFFEC5BF2`）。
- `0x605F25C0/C8/CC/D0` 在 seg3 RAM（`0x603F0000..0x60662000`），写有效、读回正确 ⇒ 保存区无罪。

### 3.2 APP1 桩（0x605F2600）

```
605F2600 43 1c                mov a0,(28,SP)
605F2602 f8 fe f0             add 0xf0,SP
605F2605 43 00                mov a0,(0,SP)
605F2607 47 04                mov a1,(4,SP)
605F2609 42 08                mov d0,(8,SP)
605F260B 46 0c                mov d1,(12,SP)
605F260D fc dc f4 4c 89 61    mov 0x61894cf4,a0       ; EXIF 记录
605F2613 fc cc 50 30 32 4d    mov 0x4d323050,d0       ; "P02M"
605F2619 60                   mov d0,(a0)
605F261A fc dd c0 25 5f 60    mov 0x605f25c0,a1
605F2620 71                   mov (a1),d0            ; 读 tap 存的 key
605F2621 f8 10 04             mov d0,(4,a0)
605F2624 5c 00                mov (0,SP),a0
605F2626 5d 04                mov (4,SP),a1
605F2628 58 08                mov (8,SP),d0
605F262A 59 0c                mov (12,SP),d1
605F262C f8 fe 10             add 0x10,SP
605F262F f1 d0                mov a0,d0
605F2631 fa c0 bc 00          add 0xbc,d0
605F2635 dc 5d 8f 4f 60       jmp 0x604F8F5D?? → 实际 0xC0AEB592   ★
```

- 保存 6 个寄存器、加 0xF0 帧、写 8 B 到 EXIF+0（"P02M" + key），恢复后重放 stock 的两条（`mov a0,d0; add 0xbc,d0`）。
- **同一类错误**：`DC` 填绝对 `0x604F8F5D`，实际跳 `0xC0AEB592`。正确 resume 是 `0x604F8F56`；位移随桩地址而变：M0 桩尾在 `0x605F2635` 时应为 `0xFFF06921`（`0x604F8F56 - 0x605F2635`），H1PROBE3 桩尾在 `0x605F2649` 时是 `0xFFF0690D`（即它那条 `dc 0d 69 f0 ff` 正确）。
- 另外 `add 0xf0,SP` / `add 0x10,SP` 不平衡（0xF0 ≠ 0x10）：入栈 28(SP) 保存 a0 后把 SP 下移 0xF0，返回前只回 0x10 ⇒ **若它能返回，SP 会少回 0xE0**。这一条被坏 jmp 掩盖，但属于第二处缺陷。

## 4. 与 H1PROBE3 的差异

| 项 | H1PROBE3（能开机） | M0（boot loop） |
|---|---|---|
| 钩点 | `0x604B9786`（H1 fallback，仅 O==0 时走） | `0x604B811D`（look group 解码，预览/帧 builder 路径） |
| 钩指令 | `dc 7a 8d 13 00` + nop（相对，正确） | `dc e3 a3 13 00` + nop（相对，正确） |
| tap 桩 | 无 | `0x605F2500`，尾 `dc 2a 81 4b 60`（**绝对填法，跳飞**） |
| APP1 桩 | `0x605F2500`，尾 `dc 0d 69 f0 ff`（正确相对） | `0x605F2600`，尾 `dc 5d 8f 4f 60`（**绝对填法，跳飞**） |
| APP1 帧平衡 | `add 0xf0` / 恢复 `add 0x10`？ | 同样 0xF0/0x10 不平衡（潜伏） |
| 数据区 | `0x605F25C0` 一带 | 同 |
| 运行结果 | 能开机、能拍 | 开机循环 |

⇒ **差异不在“钩点是否 boot 可达”，而在 M0 桩的返回跳转编码**：H1PROBE3 的桩尾是相对位移，M0 的是绝对地址。H1PROBE3 的钩点在 O!=0 时不执行，所以即使有同类问题也未必触发；M0 的 tap 在预览/帧 builder 一旦启动就命中 ⇒ 立即跳飞复位。这与“开机即重启（不是拍第一张后）”完全吻合：开机后很快进入 LV/首帧 builder。

## 5. 安全替代 tap 点

先说明：**只修编码，`0x604B811D` 就是安全的**（边界合法、无分支目标、保存区是 RAM）。若坚持“必须开机完成后”，按以下顺序：

| # | 点 | 窗口 | 时机 | 能拿到 key? | 备注 |
|---|---|---|---|---|---|
| T1 | `0x604B8134` | `fc c2 9b ff fe fe`（6 B） | 同函数，已过两段 key 范围检查 | 是（d2 = key） | resume `0x604B813A`；比 0x811D 少两条复刻；**仍在预览路径**，需 boot gate |
| T2 | `0x604B8129` | `fc ca 96 00 00 02`（6 B） | 仅当 key ≥ 0x1010066 | 是（d2） | 条件窄，boot 早期不一定走 |
| T3 | `0x604790A2`（消费者）或 `0x60479960`（uploader） | 入口/门 | 只在 HSL 页激活时 | 否（拿不到 V/N/M/P key） | 只适合做“生效验证”，不适合 key 采样 |
| T4 | 保留 `0x604B811D` + **boot gate** | — | 桩内用 `0x605F25C0` 区做“已见首帧/计数 ≥ N 才采样” | 是 | 最省事；需真机确认首帧时刻 |

- 若采用 T1/T2，桩尾必须是 `DC` + 相对位移（如 `0x604B8134 - stub_pc`）。
- 若采用 T4，gate 变量放 `0x605F25C0` 区（RAM），**不要**放 flash；`0x605F2B10` 起是活表，桩体不要越过。

## 6. 未证 / 需真机

- U1：`0x604B8098` 在 boot 阶段（LV 初始化）是否被调用 —— om-emu 0 命中只说明它不驱动预览链；需真机 PC 计数或 M0 修好后的对照。
- U2：`0x604AA228` 的上层调用者与启动顺序（本次未追到任务表）。
- U3：APP1 桩 `add 0xf0`/`add 0x10` 不平衡是否在 H1PROBE3 里也存在（若是，说明它能返回是因为另一条路径）。
- U4：`0x605F25C0` 区是否被其它补丁/固件路径复用（t203 区段检查只说 seg3 RAM）。

## 7. 复现

```bash
python - <<'PY'
import sys, io
sys.path.insert(0,'tools')
import mn10300_dis as mn
from oly_container import parse
BASE=0x60021020
stock=parse(io.open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read())[0].payload
m0=parse(io.open('build/HSL_M0.BIN','rb').read())[0].payload
# 1) 逐字节 diff（见 §2 表）
# 2) 反汇编 0x604B80E0..0x604B8160 / 0x605F2500..0x605F2540 / 0x605F2600..0x605F2640
PY
HIT_PCS=0x604B811D,0x604B8098,0x604F8F4E node tools/emu_pc_hits.mjs   # boot 段计数（全 0，弱否定）
```
