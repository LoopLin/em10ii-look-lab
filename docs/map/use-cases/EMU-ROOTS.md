# om-emu 事件根入口追踪：half_press / menu_ui

- 日期：2026-11-22
- 任务：t8（om-emu 注入 s1 半按/全按与菜单键，记录事件后首个固件 PC 与调用链）
- 证据等级：**模拟**（om-emu 内存内仿真，不是真机）；本文所有地址都标了来源与性质，未证项单独列出。
- 边界：只读分析；未刷机、未构建、未推送；不把模拟命中当作唯一根，也不改动已有静态结论。
- 结论先行：
  1. **菜单**：模拟可以稳定复现「按键 → 固件 GUI → 菜单态 0x1102」，事件后首个固件 PC 是 `0x60180655`（UI_IN 按键组 push），随后是菜单打开/状态机/绘制/显示队列一串 PC（见 §4）。但静态表消费点 `0x609A1B5B`/`0x609A1B85`/`0x60A5DBE1`/`0x6037F7C0` 在这些窗口里一次都没执行。
  2. **半按**：模拟只到「按键进入固件 + HLE 合成 `CBC_SHOOTING_COMMON` 回调」，真实 AE/AF 链（AE init `0x5056B092`、shooting start/end `0x50676C93`/`0x5066EC7F`）没有执行。`0x60470000`/`0x60480000`/`0x60490000` 三页在本轮事件窗口内 **0 条指令**，与 t9 的结论一致 → **emu 覆盖不足**，半按的硬件 root 仍为「未定」。

## 1. 环境与复现

- 工作区：`G:\em10fw`；仿真器检出：`refs/om-emu-main`（`emu/`）。
- 模型：`OM_EMU_MODEL=E120` = E-M10 II，firmware `fw/old/OLY_E_120_1400_0000_0000.BIN`，image base `0x60021020`。
- 启动与事件注入（与 `tools/emu_pc_hits.mjs` 同源）：
  - `loadImage/loadBlock/loadNand` + `new Player({no_browser:true, idle:false, a15:true, device:'tft'})`；
  - boot 1500 ms；`session.key('menu'|'s1'|'s1cycle', 'down'|'up')`；按键后 `session.camapp.pump()`，再 idle 300 ms。
- 观测手段：`createMachine({coverage})` 的逐指令回调（`mark(pc)`），在事件窗口内统计每 PC 的首次出现顺序、次数和 SP 帧；另用 `lab.call` 包装记录 HLE 进入固件的入口寄存器。**注意**：`M.setBreakpoints()` 对 image 地址不生效（400 次命中全落 lab stub `0x8a100007`），不要再用断点法。
- 本轮临时脚本（在 `.tmp/`，不进仓库）：
  - `.tmp/t8_diff.mjs`：baseline 与事件运行同一 boot 序列，取 `firsts`（首次出现序）与 `counts`，并用 SP 采样近似调用帧；
  - 输出：`.tmp/t8_diff_base.json`、`.tmp/t8_diff_menu.json`、`.tmp/t8_diff_s1cycle.json`、`.tmp/t8_trace_s1down.json`。
- 复现命令（近似）：
  ```
  OM_EMU_MODEL=E120 node .tmp/t8_diff.mjs menu    .tmp/t8_diff_menu.json    300
  OM_EMU_MODEL=E120 node .tmp/t8_diff.mjs s1cycle .tmp/t8_diff_s1cycle.json 300
  OM_EMU_MODEL=E120 node .tmp/t8_diff.mjs base    .tmp/t8_diff_base.json    300
  ```

## 2. 事件注入走的是固件原生路径

`s.key(id, act)` 不直接调用固件函数：它把按键写进 UI_IN 的硬件位，再由 HLE 调 `push_group(g)` → `lab.call(UI_IN_PUSH, …)`，之后由固件 K-native 的 UI_IN 任务处理。E120 上：

| 符号 | disasm | runtime |
|---|---|---|
| UI_IN 按键组 push（om-emu `A(0x5014CB74)`） | `0x5015F635` | `0x60180655` |
| UI_IN 任务入口（ports `ui_in.task`） | `0x5015D1FE` | `0x6017E21E`（本轮未作为入口执行） |

因此「事件后首个固件 PC」= `0x60180655` 是**按键进入固件**的入口；它不是 E-M10 II 的 AE/AF 或菜单状态机本身。

## 3. 运行规模与 GUI 状态

| 场景 | 指令数 | 唯一 PC | GUI state | 说明 |
|---|---:|---:|---|---|
| baseline（无键，300 ms） | 103,003 | 528 | 0x108 | 静止取景 |
| menu（down，300 ms） | 1,337,502 | 56,042 | 0x1102 | 进入菜单 |
| s1 单次 down | 511,985 | 37,984 | 0x108 | 状态不变 |
| s1cycle（down 300 ms → up） | 628,918 | 38,496 | 0x108 | 状态不变，但触发合成回调 |

`0x1102` 是 HLE 的菜单态；menu 事件 56k 个固件 PC 说明菜单确由固件 GUI 原生执行（不是 HLE 画出来的假菜单）。

## 4. 菜单：事件后的 PC 序列（模拟）

按首次出现顺序（runtime PC；括号内为 disasm）：

1. `0x60180655`（`0x5015F635`）— UI_IN 按键组 push，a0=1（按键组 1）
2. `0x602C90ED`（`0x502A80CD`）— 菜单打开后第一个新的固件分发 PC
3. `0x602E2EB2`（`0x502C1E92`）— 紧随其后，显示/GUI 状态层
4. `0x6092B10F`（`0x5090A0EF`）— 应用 GUI 状态机
5. `0x60910631`（`0x508EF611`）— 状态机内的处理分支
6. `0x609100A0`（`0x508EF080`）／`0x60910687`（`0x508EF667`）— 同层分支
7. `0x602F438D`（`0x502D336D`）— 菜单绘制入口
8. `0x602E3B97`（`0x502C2B77`）— 显示队列循环（重复出现）

这些 PC 全部在 `0x601xxxxx`/`0x602xxxxx`/`0x609xxxxx`，**不在** t9 指出的 `0x6047`/`0x6048`/`0x6049` 三页；因此它们可以作为「菜单事件分发/绘制链」的模拟候选入口，但不能代表相机主环里的菜单表消费路径。

## 5. 半按：模拟到的是按键入口 + HLE 合成回调（模拟）

s1cycle 的 s1-only 集合（相对 baseline）里，按首次出现顺序：

| 序 | runtime | disasm | 说明 |
|---|---|---|---|
| 1 | `0x60180655` | `0x5015F635` | UI_IN 按键组 push（与 menu 共用） |
| 2 | `0x7A0DEFE0` | — | lab 跳板（HLE 进入固件的 trampoline） |
| 3 | `0x606A7B89` | `0x50686B69` | `CBC_SHOOTING_COMMON` 回调派发；d0=`0xd5`（START_FOCUS）、d0=`0xd6`（END_FOCUS, d1=1） |
| 4 | `0x6090A6E6` | `0x508E96C6` | 回调内 reactive vtable 跳转（经 HLE stub `0x7A0DF0E0`） |
| 5 | `0x60677930` | `0x50656910` | 链内 |
| 6 | `0x60677530` | `0x50656510` | 链内 |
| 7 | `0x606775F2` | `0x506565D2` | 链内 |
| 8 | `0x60673589` | `0x50652569` | 链内末端 |

**没有执行**：AE init `0x5056B092`、AF upload `0x508C8554`、shooting start/end `0x50676C93`/`0x5066EC7F`、auto_through `0x5065A03F`。`camapp.mjs` 明确写着 focusing 在相机侧（S1 的 `post('START_FOCUS')`/`post('END_FOCUS')` 是 HLE 合成的），所以 `0x606A7B89` 是「HLE 进入固件回调」的入口，**不是真实半按的 AE/AF 根**。

## 6. 覆盖缺口（实测）

- 事件窗口在 `0x60470000`–`0x604A0000`：menu 与 s1cycle 均 **0 个 PC**（与 t9 一致）。
- `0x604Fxxxx` 有执行（menu 919 / s1cycle 555），说明并非整个 `0x604x` 都不可达。
- 静态菜单消费点 `0x609A1B5B`、`0x609A1B85`、`0x60A5DBE1`、`0x6037F7C0`：menu 与 s1cycle 均未执行。
- `menu.task` `0x60934EEB` 未执行；`menu.take` `0x60935102` 执行。
- 结论：om-emu 的 HLE 覆盖不到相机主环/构造器所在三页，凡依赖这三页的用例（半按 AE/AF、菜单槽位→画质等）不能以模拟结果闭合。

## 7. 证据等级与边界

| 结论 | 等级 | 理由 |
|---|---|---|
| 菜单事件经 `0x60180655` 进入固件并驱动 GUI 到 0x1102 | 模拟 | 同一窗口内可重复；固件原生执行 |
| 菜单打开/绘制链（`0x602C90ED`…`0x602E3B97`） | 模拟（候选） | 顺序稳定，但未与静态表消费点对上 |
| `0x606A7B89` 收 START_FOCUS/END_FOCUS 回调 | 模拟 | HLE 合成输入，非真实硬件按键链 |
| 真实半按 AE/AF 链 | 未证 | 相关 PC 未执行；三页 0 命中 |
| 菜单槽位→画质映射 | 未证 | 表消费点未执行；真机改顺序表只改名不换画质 |

不得把本文件的模拟命中写成 `静态已证` 或 `真机`；也不得把它们作为这两个用例的唯一 root。

## 8. 写入卡片的内容

- `half_press.json`：roots 追加 `0x60180655`（event_entry，模拟）、`0x606A7B89`（synthetic_callback，模拟）、`0x6090A6E6`（callback_chain，模拟）；root_status 明确「硬件 AE/AF 入口未定」；evidence/unknowns 追加本文件的覆盖缺口与 HLE 差异。
- `menu_ui.json`：roots 追加 `0x60180655`、`0x602C90ED`、`0x6092B10F`、`0x602F438D`、`0x602E3B97`（均模拟）；evidence/unknowns 追加本文件的序列与未执行点。
- `index.json`：同步两卡的 roots / root_count / root_status；`README.md` 文件表加入本文件。
