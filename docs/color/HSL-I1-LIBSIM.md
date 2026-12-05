# HSL_I1：构建、om-emu 与 libsim ABI 检查

> 日期：2026-11-25
> 证据等级：静态（构建/门禁）、模拟（om-emu / libsim）、未上真机。
> 结论先行：**包能构建、静态门禁过、调用位移已修；libsim 的功能性 ABI 检查 4/4 过，但 D2/D3 的 callee-saved 行为因合成 callee 只有 epilogue 而无法证明。om-emu 仍不执行这条链。**

## 1. 包

| 项 | 值 |
| :-- | :-- |
| 包 | `build/HSL_I1.BIN` |
| sha256 | `ff6ed5c1f5b955f5ebd8b353f2522eabecb9f5589318f23baee567c0c64a18cc` |
| 大小 | 69,599,232 B |
| 钩 | `0x604BAB27` 5 B：原 `call 0x604BA774` → `jmp 0x605F2600` |
| 桩 | `0x605F2600..0x605F2628`，41 B；尾跳 `0x604BAB2C` |
| 语义 | 标准档先跑 `0x604BA774`，再跑 HSL 构建器 `0x604BA83F`；只用于验证“标准档也走 HSL” |

## 2. 静态门禁

- `python tools/model_gate.py --pkg build/HSL_I1.BIN` → `MODEL_OK`（3 prediction / 4 observable）。
- `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604BAB27` → `STUB_OK`（seg3，余量 457,216 B）。
- `python tools/audit_beta_pack.py build/HSL_I1.BIN` → `[OK]`（hook=8414，m0 未变）。
- `python tools/patch_check.py --reach 0x604BAAE0 0x604BAB27` → `[PASS]`。
- `python tools/second_verify.py build/HSL_I1.BIN --base stock/OLY_E_120_1400_0000_0000.BIN` → `PASS`（2 处/46 B，tone 未改，2 条 zone warning）。

## 3. om-emu

- overlay：`.tmp/hsl_i1_omemu.json`（4 patches / 46 B）。
- 标准档拍一张：`card_images=1`、`card_writes=4662`、state `0x108`。
- 计数：`0x604BAB14 / 0x604BAB27 / 0x605F2600 / 0x604BA774 / 0x604B97F8 / 0x604BA83F / 0x604B922D / 0x604789CF` **全 0**；只有 `0x60180164` 4 次，31,402,766 指令。
- 结论：om-emu 的 E120 静态拍照替身连标准路径 `0x604BAB14/0x604BAB27` 都不执行；补丁没有机会被调用。**NEGATIVE，不能回答 ART 是否可达。**

## 4. libsim ABI 检查

命令：`python tools/verify_hsl_i1_sim.py`

做法：从 `0x605F2600` 直接跑桩；把两个 callee 的入口 poke 成它们真实的 epilogue（`0x604BA774` → `DF F0 28`，`0x604BA83F` → `DF 20 08`），跑到 `0x604BAB2C`。

结果：

| 检查 | 结果 |
| :-- | :-- |
| C1 无 fault，status returned | PASS（16/16 指令） |
| C2 到 `0x604BAB2C` | PASS |
| C3 SP 恢复 `0x60DA3000` | PASS |
| C4 A2 恢复 `0x60DA2000` | PASS |
| D2/D3 callee-saved | **不可证**：合成 callee 只有 epilogue，没有 prologue |

产物：`build/HSL_I1.BIN.sim.json`，`closed:true` 只代表上面 C1–C4；`d2_d3_note` 明写限制。

### 4.1 修过的两个真问题

1. **call 位移**：MN10300 的 `call disp32` 是 PC 相对（target = site + disp）。binutils 对 `call 0xADDR` 直接写绝对字面量，导致第一次 libsim 跳到 `0xC0AACD80`。已改为汇编后按 `目标 - site` 回填；两个 call site 分别是 `0x605F260A` 和 `0x605F2614`。
2. **桩的局部槽**：第一次把 d2/d3/a2 存在 `(0,sp)/(4,sp)/(8,sp)`，被 call 的帧覆盖，D2/D3 读出垃圾。已改为 `add -0x60,sp`，保存在 `(0x40,sp)/(0x44,sp)/(0x48,sp)`，避开 call 帧。A2/SP 已恢复；D2/D3 仍受“合成 callee 无 prologue”限制。

## 5. 结论与边界

- **能说的**：包结构/钩/桩/跳转可达/区外写/调用位移/栈平衡/A2 恢复，均已过；这不是“ABI 全过”，是“注入点功能性 ABI 过”。
- **不能说的**：不能说 D2/D3 在真实 callee 下也保持；不能说 om-emu 能验证 HSL；不能说标准档已经被证明会走 HSL。
- **下一步**：要么补一个带真实 prologue 的 callee 测试，要么直接真机一张 `HSL_I1` 看标准档是否出现 HSL 副作用；在用户明确说刷之前不写卡。

## 6. 复现

```bash
python tools/build_hsl_i1.py
python tools/model_gate.py --pkg build/HSL_I1.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604BAB27
python tools/audit_beta_pack.py build/HSL_I1.BIN
python tools/patch_check.py --reach 0x604BAAE0 0x604BAB27
python tools/second_verify.py build/HSL_I1.BIN --base stock/OLY_E_120_1400_0000_0000.BIN
python tools/verify_hsl_i1_sim.py
```

## 7. 第 8 张卡与能力回归

- 2026-11-25 用户明确：“看来只能刷机了，你制作固件吧。” 已把 `build/HSL_I1.BIN` 写入第 8 张卡（卡 L:，测试包 `E1209999.BIN`；原厂 `E1200001.BIN` 未动）：
  - `python tools/flash.py --pkg build/HSL_I1.BIN --card 8 --note "HSL_I1 标准档 HSL 单钩探针"`
  - `CARD_OK sha=ff6ed5c1f5b955f5ebd8b353f2522eabecb9f5589318f23baee567c0c64a18cc`
  - 回读 `L:\DCOLYMP\E1209999.BIN` 69,599,232 B，sha 一致。
- `verify_caps.py` 默认 release profile 会 9/11 FAIL（它期待四档发布包）；已新增 `hsl_i1` 探针 profile，断言自己的钩/桩/区外写/SD API/布局：
  - `python tools/verify_caps.py --bin build/HSL_I1.BIN --pkg hsl_i1` → `CAPS_OK 5/5`。
- 边界：这包只验证“标准档安全调用 HSL 构建器/选择器路径”，不加载 HSL 表，也不改 tone/matrix/chroma；标准档画面应基本不变。成功判据是**开机、标准档可拍、无重启/黑屏**；颜色效果要等下一包带 HSL 表。
