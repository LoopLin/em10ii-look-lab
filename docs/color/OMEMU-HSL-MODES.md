# om-emu 模式盘扫描：HSL 路径仍不执行

日期：2026-11-25
状态：离线实验完成，结论 NEGATIVE
脚本：`.tmp/emu_hsl_modes.mjs`（只读；内存卡，不写卡/不刷机）
数据：`.tmp/emu_hsl_modes.json`

## 目的

H0 已证明标准档不调用 HSL 选择器（`0x604B97F8` 只在 `ctx+0x10==3` 的 ART 桶内被 `0x604BA83F` 调用）。本轮用 om-emu 扫模式盘 9 个位置，每个位置拍一张，看是否有任何位置能执行：

- `0x604B500E`（`ctx+0x10` 分流）
- `0x604BAB14` / `0x604BAB42`（标准桶）
- `0x604BAB68` / `0x604BABDC`（ART 桶构建器调用点）
- `0x604BA774`（标准桶 203 B 函数）
- `0x604B97F8`（HSL 选择器）
- `0x604BA83F`（HSL 构建器）
- `0x604B922D`（HSL 发布/表）
- `0x604789CF`（HSL 刷新链）
- `0x604BAB27` / `0x604BAB67`（ART 帧 ABI 两个调用点）

## 方法

1. `Player` 以 E120、`no_browser`、内存卡启动，等 2.5 s。
2. 对 `MODE_DIAL.positions`（本模型 9 个位置）逐个 `switch_input('mode_dial', k)`，pump 1.2 s。
3. 每个位置：半按 350 ms → 全按 250 ms → 释放 900 ms → 半按释放 500 ms。
4. `setExecTrace(hook,{mode:'native'})` 统计上述 PC；同时记录 `screen()`、`mode_index`、`card_images`、指令数。

## 结果

| 位置 k | screen | mode_index | card_images | 指令数 | HSL PC 命中 |
|---:|---|---:|---:|---:|---|
| 0 | shooting | 0 | 1 | 16,221,426 | 0 |
| 1 | shooting | 1 | 2 | 23,653,574 | 0 |
| 2 | shooting | 2 | 3 | 27,433,765 | 0 |
| 3 | shooting | 3 | 4 | 31,212,475 | 0 |
| 4 | shooting | 4 | 5 | 34,995,390 | 0 |
| 5 | shooting | 5 | 6 | 38,779,625 | 0 |
| 6 | shooting | 6 | 7 | 42,561,623 | 0 |
| 7 | shooting | 7 | 8 | 46,347,145 | 0 |
| 8 | shooting | 8 | 9 | 50,134,159 | 0 |

- 9 个位置都停留在 `shooting`，`card_images` 从 1 递增到 9，说明每个位置都实际完成了一次拍摄。
- 上述 17 个 HSL/模式分流 PC 在全部 9 次拍摄中均为 0。
- `MODE_DIAL.names` 在本模型为空（只有 `position 0..8`），因此不能从名称判断哪个位置是 ART；但“所有位置都不执行”已足够否定“某个位置能触发 HSL”的假设。

## 结论

**om-emu 的 E120 静态拍照路径不执行 HSL 分发、ART 桶、选择器、发布/刷新链。** 即使模式盘切到任意位置并完成拍摄，HSL 相关 PC 仍为 0。它不能用来回答“ART 桶是否可达”或“14 个 ART 子模式是否走 HSL”。

这与此前标准档单张结果一致（HSL 五个 PC 全 0，只有 `0x60180164` 键码入口 2 次），进一步说明 om-emu 的 `S-RECFILE`/lab JPEG 替身绕过了整条 tone/HSL 应用链。

## 边界

- 本实验只证明“om-emu 不执行”，不证明真机 ART 桶不可达；真机 ART/Color Creator 仍需一次最小取证。
- 模式盘名称在本模型未加载，无法确认哪个位置对应 ART；但 9 个位置全零，单个位置漏测的可能性很低。
- 不写卡、不刷机；脚本/数据在 `.tmp/`，可按需重跑。

## 追加：带 HSL_I1 补丁仍不执行

2026-11-25 凌晨按用户要求构建了 `build/HSL_I1.BIN`（sha `62898110ce23dc9a8dc66466a70ece3a7555d397076ef6bf592133292ad9ade1`）：

- 钩 `0x604BAB27` 5 B → `jmp 0x605F2600`（标准路径原本在这里 `call 0x604BA774`）；
- 桩 43 B：先 `call 0x604BA774,[d2,d3,a2,a3],0x28`，再 `call 0x604BA83F,[a2],0x8`，最后 `jmp 0x604BAB2C`。

门禁：`model_gate` MODEL_OK、`check_stub_region` STUB_OK、`audit_beta_pack` OK、`patch_check --reach 0x604BAAE0 0x604BAB27` PASS。

om-emu 加 overlay（4 patches / 46 B）后标准档拍一张：

- `card_images=1`、`card_writes=4662`，画面仍是 `shooting`，state `0x108`；
- `0x604BAB14`、`0x604BAB27`、`0x605F2600`、`0x604BA774`、`0x604B97F8`、`0x604BA83F`、`0x604B922D`、`0x604789CF` **全部 0 次**；
- 只有 `0x60180164`（键码入口）4 次，指令 31,402,766。

结论：**om-emu 连标准路径的 `0x604BAB14/0x604BAB27` 都不执行，补丁没有机会被调用**；因此“先把固件做出来再用 om-emu 试”不能验证 HSL_I1，只能等真机或改用 libsim 直接跑桩。HSL_I1 仍未上卡/未刷机。
