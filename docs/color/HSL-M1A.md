# HSL-M1A —— tap-only 最小包（t275）

状态：**已构建、libsim closed、静态门已跑**。未写卡、未刷机、未改 UI/菜单/索引表。
依据：`docs/color/HSL-M0-DECISION.md`（t274，PASS_WITH_FINDINGS）§5.1。

## 1. 一句话

把 tap 钩从旧 M0 的坏尾（绝对位移 ⇒ 开机即跳飞）改成**正确的相对位移**，钩
`0x604B811D`，桩只把 V/N/M/P key 记进固定 RAM `0x605F25C0`，然后原样重放
`mov d1,d2` + `cmp 0x1010066,d2`，回到 stock 的 `bcc` 起点 `0x604B8124`。
**没有** APP1 钩、没有表、没有 mask/bit16/十指针，也没有任何固件调用。

## 2. 产物

| 文件 | 说明 |
| --- | --- |
| `build/HSL_M1A.BIN` | 69,599,232 B，sha256 `8006cd7fe29696729b12846e2668065b74e30351e5d34c58328fb6476de70140` |
| `build/HSL_M1A.allow.json` | 3 段：钩 6 B、桩 71 B、数据 16 B |
| `build/HSL_M1A.model.json` | 7 条预测（MODEL_OK 7/6） |
| `build/HSL_M1A.BIN.sim.json` | libsim sidecar（closed=true / 5 例 / 66 checks / sha256） |
| `tools/build_hsl_m1a.py` | 构建器（含“尾跳必须是相对位移”的构建期断言） |
| `tools/verify_hsl_m1a_sim.py` | 5 例 libsim + 静态断言 |
| `.tmp/hsl_m1a/` | patch / check json / 解码 payload / 反汇编 |

## 3. 字节与地址

| 项 | 值 |
| --- | --- |
| 钩 `0x604B811D` | stock `86 fc ca 66 00 01`（`mov d1,d2` + `cmp 0x1010066,d2` 的前 5 B；第 6 B `0x604B8123`=01 留在原地被跳过） |
| 钩写入 | `dc e3 a3 13 00 cb`（`jmp` 位移 `+0x13A3E3` ⇒ `0x605F2500`，末尾 `cb` = nop） |
| 桩 | `0x605F2500`，**71 B**（预算 0xBF=191，余 120），`0x605F2547` 结束 |
| 桩尾 | `0x605F2542 dc e2 5b ec ff`（`+0xFFEC5BE2` ⇒ `0x604B8124`，构建期断言 `site+disp == RESUME`） |
| 数据 | `0x605F25C0` 16 B：KEY(u32) / CNT(u8) / FLAGS(u8) / LAST(u16) / MAGIC(u32=`"M1A\0"`) |
| resume | `0x604B8124` = `c6 05` `bcc`（stock 原指令，未改） |

桩逻辑：

```
add -4,sp ; mov a2,(0,sp)          ; 只借 4 B 存 a2（无 call，SP 平衡）
a2 = 0x605F25C0
if d1 != 0: KEY=d1, LAST=d1&0xFFFF, FLAGS.bit0=1
else:       FLAGS.bit1=1
CNT++（饱和 255）
a2 复原 ; add 4,sp
mov d1,d2                          ; 重放 stock
cmp 0x1010066,d2                   ; 重放 stock（标志位与 stock 一致）
jmp 0x604B8124                     ; 相对位移
```

## 4. libsim（`tools/verify_hsl_m1a_sim.py`，closed=true 66 checks / 5 例）

| 用例 | 输入 | 断言 |
| --- | --- | --- |
| key_hit | d1=`0x01010066` | KEY=该值、CNT=1、FLAGS.bit0、LAST=0x0066、PC=0x604B8124、SP 平衡、A2 复原、D1 原样、D2=key |
| key_zero | d1=0 | KEY 保持 0、FLAGS.bit1、CNT=1 |
| key_small | d1=`0x01010000` | 仍写 KEY（M1a 不过滤；范围过滤由 stock 紧随的 cmp 做） |
| cnt_saturate | CNT 预置 255 | 保持 255（不回绕） |
| flags_accum | FLAGS=3、CNT=5 | FLAGS 保持 3、CNT=6、KEY 更新 |
| static | — | 钩是 `dc` 且目标=桩；含 `mov d1,d2`+`cmp` 字节；桩内无 `dd`（无 call）；尾跳 `site+disp==0x604B8124`；`0x604B8124` 仍是 `c6`（bcc）；`0x604F8F4E` 仍是 stock（无 APP1 钩）；数据岛初始全 0 + MAGIC |

## 5. 静态门

| 门 | 结果 |
| --- | --- |
| `model_gate --pkg build/HSL_M1A.BIN` | MODEL_OK（7 条 / 6 可读） |
| `check_stub_region --target 0x605F2500 --caller 0x604B811D --need 71` | STUB_OK（余 457472 B） |
| `check_stub_region --target 0x605F25C0 --caller 0x604B811D --need 16` | STUB_OK（余 457280 B） |
| `audit_beta_pack` | `[OK] hook=8414`，矩阵未改 |
| `patch_check --run` | inserts `[PASS]`；**reach 1 条 `[FAIL]`**（见 §6） |
| `patch_check --jump 0x604B811D 0x605F2500` | PASS |
| `second_verify --base stock` | PASS（block=0, warn=7） |
| `second_verify --allow build/HSL_M1A.allow.json` | PASS（block=0, warn=0） |
| 独立 payload diff | 9 段 / 74 B，声明区外 **0 B** |
| 32 位引用扫描(两岛，排除桩自身立即数) | 0 处 |
| `check_w3_island`（见 §7） | 两岛 OK、0 重叠（263 区间 / 62 文件） |

## 6. 诚实记录：reach 的那条红

`patch_check --run` 的 reach 报 `0x604B80C7 jmp 0x604B831C` 可跳过插入点
`0x604B811D`。这不是实现缺陷：该 `jmp` 是同一函数里的**提前返回**分支，tap 本来就
只在走到 `0x604B811D` 的路径上生效；`check_reach` 不建 CFG，只看线性窗口。按
`docs/WORK-LAW.md §9.2.1` 不改门禁，保留红色，用 `--jump` PASS + 32 位引用 0 +
libsim 五例替代。

## 7. 共存矩阵（重要的真机前提）

M1a 的桩 `0x605F2500` 与数据 `0x605F25C0` 落在 **APP1 写手 / 早期 stub 的密集区**
（`0x605F2470..0x605F2600`）。与下列 17 个包**地址互斥**，不能同卡共存：

```
HSL_B3P0  HSL_BP0  HSL_BP1  HSL_H1PROBE  HSL_H1PROBE2  HSL_H1PROBE3
HSL_M0    P0S0A    P0S0B    P0S0R        P0S2          T0bA
T0bA2-P0  T0bA2-P0b  T0bA2-P0b2C  T0bA2-P0b2C2  T0bL
```

把上述（加 M1a 自身）从 allow 语料中排除后，两岛检查：`stock_all_zero=True`、
`imm32_refs=0`、`func_starts_inside=0`、`allow_overlaps=0`（263 条区间 / 62 个
allow 文件）。M1a 的站位与 M0B 相同（M0B 用 `0x605F2500` 55 B + `0x605F25C0`），
所以 **M1a 是 M0B 的替代品，不是叠加包**。

## 8. 仍未证 / 不能由本包回答

1. **真机 boot**：M1a 只排除“tap 桩尾写错”这一处 boot 期缺陷；能否进 LV、不循环、
   首帧是否命中 tap，仍需真机。静态全绿不能替代。
2. **key 是否正确可读**：M1a 只写 `0x605F25C0`，**没有读回通道**；key 进照片必须由
   M1b（tap 直写 `X+0x8F8=0x61894CF4`，由 stock APP1 带进 UserComment）或单独读回包证。
3. **`0x605F25C0` 是否被运行期其它路径写**：静态未见，需真机；若被覆盖，M1b 的
   marker 应更可靠（写在 X 的 UC 里）。
4. **栈余量**：桩只借 4 B，理论上无风险，但真机栈余量未测。
5. **LV 首帧与 seg3 装载时序**：静态判断 seg3 早于调用者，未真机断点。

## 9. 复现

```bash
rm -f build/HSL_M1A.BIN
python tools/build_hsl_m1a.py                       # 构建 + 相对位移断言
python tools/verify_hsl_m1a_sim.py                  # 5 例 / 66 checks
python tools/model_gate.py --pkg build/HSL_M1A.BIN
python tools/check_stub_region.py --target 0x605F2500 --caller 0x604B811D --need 71
python tools/check_stub_region.py --target 0x605F25C0 --caller 0x604B811D --need 16
python tools/audit_beta_pack.py build/HSL_M1A.BIN
python tools/patch_check.py --run build/HSL_M1A.BIN .tmp/hsl_m1a/hsl_m1a_check.json
python tools/patch_check.py --jump 0x604B811D 0x605F2500 --blob .tmp/hsl_m1a/HSL_M1A.decoded.bin
python tools/second_verify.py --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_M1A.allow.json build/HSL_M1A.BIN
python tools/check_w3_island.py --island 0x605F2500 --len 0xBF --exclude <§7 列表>
python tools/check_w3_island.py --island 0x605F25C0 --len 0x10 --exclude <§7 列表>
```
