# HSL-M1A 审计（t276）

状态：**PASS_WITH_FINDINGS**。只读审计；未构建、未写卡、未刷机、未改包。

对象：`build/HSL_M1A.BIN` 69,599,232 B，sha256
`8006cd7fe29696729b12846e2668065b74e30351e5d34c58328fb6476de70140`；
`build/HSL_M1A.allow.json` 3 段（钩 6 B / 桩 71 B / 数据 16 B）。

## 1. 结论

M1a 作为 **tap-only、boot/no-reset + RAM 记录**的最小包，静态与 libsim 主体成立：

- 钩窗与恢复点正确；6 B stock 指令由桩完整重放；
- 桩尾是相对跳，反解为 `0x604B8124`；
- `d1==0` 守卫、CNT 饱和、FLAGS/KEY/LAST 布局、4 B 栈平衡、无 `call`、无
  `0x61894CF4` 写、APP1 未改，均复核通过；
- sim 5 例 / 66 checks / closed=true；
- 两岛在排除自身与 17 个互斥包后 `stock_all_zero/refs0/func0/overlap0`。

但 **不是“可上卡”结论**：没有真机 boot；没有读回通道；M1a 不能证明 key 进照片；
`reach` 的 1 条红不能仅凭“线性窗口假阴性”洗掉；§7 的复现命令还漏了自身排除。
详见 findings。

## 2. 字节与 ABI（独立复核）

| 项 | 实测 |
|---|---|
| 钩 `0x604B811D` stock | `86 fc ca 66 00 01`（`mov d1,d2` + `cmp 0x1010066,d2`） |
| 钩写入 | `dc e3 a3 13 00 cb`；disp32=`0x0013A3E3`，mask 后目标 `0x605F2500` |
| 钩窗 | 6 B 覆盖 `0x811D..0x8122`；`0x8123=01` 原地，恢复点 `0x8124` |
| 桩 | `0x605F2500..0x605F2547`，71 B（预算 0xBF） |
| 桩尾 | `0x605F2542 dc e2 5b ec ff`；disp32=`-0x0013A41E`，mask 后目标 `0x604B8124` |
| 数据 | `0x605F25C0` 16 B：KEY(0), CNT(+4), FLAGS(+5), LAST(+6), MAGIC `"M1A\0"`(+8) |
| `0x604B8124` | `c6 05` stock `bcc`，未改 |
| APP1 `0x604F8F4E` | `43 1c f1 d0 fa c0 bc 00`，stock 未钩 |
| 全镜像差异 | 9 段 / 74 B；声明区外 0 B |

桩的反汇编确认：

```
add 0xfc,SP            ; SP-=4
mov a2,(0,SP)          ; 只保存 a2
a2=0x605F25C0
cmp 0,d1 / beq zero    ; d1==0 不写 KEY，置 FLAGS.bit1
KEY=d1 (d1!=0)
LAST=d1&0xFFFF
FLAGS.bit0=1
CNT=min(CNT+1,255)
a2=(0,SP); add 4,SP
mov d1,d2
cmp 0x1010066,d2       ; 完整重放 6 B
jmp 0x604B8124
```

- **栈**：唯一 4 B 借栈，`add 0xfc` / `add 0x4` 平衡；无 `call`。
- **寄存器**：只保存 `a2`；`d1` 只读；`d2` 由重放覆盖；`d0` 用作
  KEY/FLAGS/CNT 临时寄存器，未保存。
- **d0 的活性**：独立反汇编 `0x604B8124` 后所有路径：`bcc`/`jmp 0x8320` 或
  `cmp 0x2000096`/`bls`/`add d2` 到 `0x813A`，`d0` 在 `0x813A` 前被重定义；
  故 d0 不保存不构成 ABI 破坏。但 sim 没有断言这一点（见 F4）。

## 3. 验证结果（实跑）

| 命令 | 结果 |
|---|---|
| `sha256sum build/HSL_M1A.BIN` | 匹配 `8006cd7f…0140` |
| `python tools/verify_hsl_m1a_sim.py` | `closed=true`，5 例 / 66 checks / 66 passed |
| `python tools/model_gate.py --pkg build/HSL_M1A.BIN` | `MODEL_OK` 7 条 / 6 可读 |
| `check_stub_region --target 0x605F2500 --caller 0x604B811D --need 71` | `STUB_OK` |
| `check_stub_region --target 0x605F25C0 --caller 0x604B811D --need 16` | `STUB_OK` |
| `audit_beta_pack.py build/HSL_M1A.BIN` | `[OK] hook=8414`，矩阵未改 |
| `patch_check.py --run …` | insert PASS；**reach 1 FAIL**（保留红） |
| `patch_check.py --jump 0x604B811D 0x605F2500` | PASS |
| `second_verify --base stock --allow build/HSL_M1A.allow.json` | PASS（block=0, warn=0） |
| `second_verify --base stock`（无 allow） | PASS（block=0, warn=7 zone） |
| 两岛 `check_w3_island --exclude`（自身 + 17 包） | 均 OK：263 区间 / 62 文件，0 重叠 |
| 独立 diff | 9 段 / 74 B，声明区外 0 B |
| 32 位引用 | 0（两岛） |
| 桩/数据内 `0x61894CF4` 字面量 | 无 |
| 桩内 `call` | 无 |

`check_w3_island` 的精确条件：**必须同时排除 `HSL_M1A` 自身**。只排除 17 个互斥包
时会命中 `HSL_M1A.allow.json` 自身 1 条重叠（`0x605F2500..2547` / `0x605F25C0..25D0`），
结果 REJECT；加上自身后才是 0。见 F2。

## 4. Findings

### F1 high — `reach` 的红不是已证的“线性窗口假阴性”

`patch_check --run` 命中 `0x604B80C7 jmp 0x604B831C`。独立反汇编确认这是真实
控制流边：`0x604B80C7` 在 tap `0x604B811D` 之前，目标 `0x604B831C` 绕过插入点。
文档称“同函数提前返回、线性窗口假阴性”，但没有给出该路径不承载 V/N/M/P key 的
路径证明；若它在任一目标 key 上被走到，M1a 就不会记录该次 key。

结论：保留红，不把“线性窗口假阴性”当成已证事实。M1a 只能声明“走到 0x811D 的
路径会记录”，不能声明“所有 V/N/M/P 拍摄都记录”。这不影响 boot/no-reset 主体，
但影响 tap 覆盖率结论。

### F2 medium — §7 复现命令漏排自身

`docs/color/HSL-M1A.md` §7 的 `check_w3_island ... --exclude <§7 列表>` 只列 17 个
互斥包，未列 `HSL_M1A`；按该命令实跑会命中 M1A 自身 allow 文件并 REJECT。
`BUILD-NOTES.md` §5 已写“加 M1a 自身”，但文档复现命令没有同步。应改成显式
`--exclude HSL_M1A,<17>`，或给 `check_w3_island` 增加 `--exclude-self`。

### F3 medium — `HSL_M1A` 与 M0B 同站位但不是同一包

两者的桩/数据都在 `0x605F2500/0x605F25C0`，M1a 是 M0B 的替代品，不能叠加。
doc §7 已写；但 `allow` 只有 3 段，未把“与 M0B 互斥”做成机器检查。卡上若同时
出现 M0B 与 M1a，会由 `check_w3_island` 的 allow 语料间接发现；构建期仍应有
mutual-exclusion 断言。

### F4 low — d0 不保存依赖“resume 后 d0 已死”的静态事实，sim 未断言

桩用 d0 做 KEY/FLAGS/CNT 临时寄存器。独立反汇编确认 resume 后所有路径在
`0x604B813A` 前不使用 d0，因此当前包正确；但 `verify_hsl_m1a_sim.py` 没有断言
“resume 后 d0 不被读”，也没有构建期 liveness 检查。未来改桩或改 stock 时容易
回归。建议加静态断言，或显式保存/恢复 d0（会多 4 B 栈）。

### F5 low — key=0 时保留旧 KEY/LAST

`d1==0` 只置 `FLAGS.bit1`，不清 `KEY`/`LAST`。因此“有效 key 后跟一次 0”会读到
旧 KEY + FLAGS=3。设计上由 FLAGS 区分，M1a 也没有读回通道；但文档应明确“读 KEY
前必须先看 FLAGS”，否则调试器可能把 stale key 当成当前 key。

## 5. 明确边界

1. **不能证明 key 进照片**：M1a 只写 `0x605F25C0`，没有 APP1/表/mask/十指针。
   key 进照片必须由 M1b（tap 直写 `X+0x8F8=0x61894CF4`）或独立读回包证。
2. **没有真机 boot**：只排除了 tap 桩尾写错这一处 boot 期缺陷；能否进 LV、不循环、
   首帧命中 tap，仍需真机。静态全绿不能替代。
3. **`0x605F25C0` 的运行期写者**：静态未见；未证；M1b marker 更可靠。
4. **栈余量**：只借 4 B，理论安全；真机栈余量未测。
5. **LV 首帧/seg3 时序**：静态判断，未真机断点。
6. **reach 红**：保留；不粉饰；要关闭必须给出 `0x604B80C7` 路径不承载目标 key 的
   CFG/真机证据。

## 6. 复现命令

```bash
sha256sum build/HSL_M1A.BIN
python tools/verify_hsl_m1a_sim.py
python tools/model_gate.py --pkg build/HSL_M1A.BIN
python tools/check_stub_region.py --target 0x605F2500 --caller 0x604B811D --need 71
python tools/check_stub_region.py --target 0x605F25C0 --caller 0x604B811D --need 16
python tools/audit_beta_pack.py build/HSL_M1A.BIN
python tools/patch_check.py --run build/HSL_M1A.BIN .tmp/hsl_m1a/hsl_m1a_check.json
python tools/patch_check.py --jump 0x604B811D 0x605F2500 --blob .tmp/hsl_m1a/HSL_M1A.decoded.bin
python tools/second_verify.py --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_M1A.allow.json build/HSL_M1A.BIN
EX='HSL_M1A,HSL_B3P0,HSL_BP0,HSL_BP1,HSL_H1PROBE,HSL_H1PROBE2,HSL_H1PROBE3,HSL_M0,P0S0A,P0S0B,P0S0R,P0S2,T0bA,T0bA2-P0,T0bA2-P0b,T0bA2-P0b2C,T0bA2-P0b2C2,T0bL'
python tools/check_w3_island.py --island 0x605F2500 --len 0xBF --exclude "$EX"
python tools/check_w3_island.py --island 0x605F25C0 --len 0x10 --exclude "$EX"
```

## 7. 裁决

**PASS_WITH_FINDINGS**，只对“M1a 作为 boot/no-reset + RAM 记录的 tap-only 最小包”
成立；**不是可上卡结论**。上卡前至少需要：真机 boot/no-reset、readback 或 M1b、
以及 F1 的 reach 路径证据。未写卡、未刷机。
