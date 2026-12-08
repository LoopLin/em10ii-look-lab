# ctx 结构体 om-emu watchpoint 取证（t9，2026-11-22）

> 目的：为 `docs/map/ctx-schema.json` 里 69 条"只有单侧证据"的静态已证字段补读侧/写侧观察。
> 结论先说：**emu 这条路对本批字段不可用**——不是装置没装好，而是这些代码路径在 om-emu 里从不执行。
> 本文件只记录"模拟观察"这一层，**不改动 t3 的静态结论**，也不把任何推断升为已证。

## 1. 结论

| 项 | 数值 | 依据 |
|---|---|---|
| ctx-schema.json 字段总数 | 147 | `python tools/ctx_schema.py --stats` |
| 字段证据里出现的指令 PC（去重） | 303 | §6 前的对撞脚本（覆盖 writers+readers 全部条目） |
| 其中在 emu 四阶段里**被执行过**的 | 1（`0x604BDC9E`，出现在 O:cat160 写者条目的说明文字里，菜单阶段执行 1 次） | `.tmp/emu_phase_counts.json` |
| 69 条单侧「静态已证」字段中被观察到的 | **0** | 同左 |
| 因此新补到的读/写证据 | **0 条**（未升格任何字段） | 纪律：没有观察就是没有 |
| watchpoint 装置是否有效 | 有效（对照区 2756 次命中 / 19 个 PC，全部落在执行集内） | §5 |

原因（两层证据，都可复现）：
1. **本仓库自己的 coverage 证据**：四阶段共执行约 19.7 万条唯一指令，但 `0x60470000`、`0x60480000`、`0x60490000` 三个 64 KB 页**一条指令都没执行**；`0x604A/0x604B` 只有零星片段。而 69 条字段的写者/读者几乎全在 `0x6048xxxx`（O/CtxC/CtxR 构建器）与 `0x6047xxxx`（每帧主循环）。
2. **模拟器自述**：`refs/om-emu-main/docs/hle-gaps.md` §4.2「Sensor / ISP front end, live view」把这整块列为**未跑**（327,531 / 320,730 条指令，用 S-SCENE / S-EXPOSE / H-REQ 等替身代替），正是 ctx 这组结构体的宿主路径。切到组件模式（control camapp 2 / 3）也一样（§4）。

## 2. 环境与复现

```
OS/Node   : Windows, node v24.13.1
模拟器     : refs/om-emu-main（纯 JS，直接 import，无构建）
固件镜像   : unpacked/E120/OLY_E_120_1400_0000_0000.BIN.blk00000000.OE.0100.bin（OM_EMU_MODEL=E120；不设会找 E143 并 ENOENT）
会话       : Player({...PLAYER_PARSER, no_browser:true, idle:"off", a15:"on", device:"tft"}, {...env, machine:{coverage}})
观察手段   : ① coverage.mark(pc) 采逐指令执行集；② M.setWatchpoints([{id,lo,hi,kind:3,stop:false}],{onLog})
脚本       : tools/emu_ctx_phase_watch.mjs   四阶段正式取证（本文件主数据）
             tools/emu_ctx_probe3.mjs        区间覆盖直方图
             tools/emu_ctx_probe4.mjs        schema 证据 PC 与执行集对撞
             tools/emu_ctx_probe5.mjs        control camapp 2 / 3 变体
             tools/emu_ctx_probe6.mjs        watchpoint 有效性对照实验
             tools/emu_ctx_probe7.mjs        堆里按自指针签名找帧作业 O 实例
```
复现：`OM_EMU_MODEL=E120 node tools/emu_ctx_phase_watch.mjs`（约 3–5 分钟，纯读；不改固件、不刷机、不构建）。

## 3. 四阶段执行集（同一会话，状态码取自 `lab.state()`）

| 阶段 | 动作 | lab.state() | 唯一 PC | 触及页（4 KB） |
|---|---|---|---|---|
| 开机→拍摄屏 | 1500 ms 空转 | 264（0x108） | 123883 | 569 |
| LV 连续取景 | 再空转 1200 ms | 264（0x108） | 528 | 19 |
| 拍照 | S1 down 150 ms → up，再空转 3000 ms | 264（0x108） | 39369 | 350 |
| 菜单 | MENU + DOWN + OK | 4354（0x1102） | 33932 | 323 |

状态码：264 = 拍摄屏（STATE_SHOOTING），4354 = 0x1102 = 菜单。拍照确实发生了（`shoot` 阶段多跑了 3.9 万条唯一指令、350 页），但**没有一条落进成像管线**。

## 4. 目标区覆盖：为什么是 0

| 固件区间 | 含义 | 四阶段指令数 |
|---|---|---|
| 0x60460000–0x60470000 | 帧作业/显示族（job family） | **3010** |
| 0x60470000–0x60480000 | 每帧主循环 / 上传器（0x60479960 等） | **0** |
| 0x60480000–0x60490000 | O 构造器 + CtxC/CtxR 构建器 + 拨盘块链（0x60482EF5 / 0x6048327A / 0x604837B1） | **0** |
| 0x604A0000–0x604C0000 | 色度/ISP 消费者（0x604AA312 / 0x604B500E 等） | **142** |
| 0x60530000–0x60540000 | Settings 迁移例程（0x605363FA） | **140** |
| 0x605D0000–0x605E0000 | 静态 tone/曲线块 | **0** |

另有逐点验证 15 个关键函数入口（`0x6046AAB6`、`0x60482EF5`、`0x60482F14`、`0x60482FEB`、`0x60483088`、`0x6048327A`、`0x604837BF`、`0x60483817`、`0x60479960`、`0x60479B93`、`0x60486F63`、`0x60476CB7`、`0x605363FA`、`0x604B9EBF`、`0x604B500E`）：**默认会话 0 命中；control camapp 2（`camapp_components`）0 命中；control camapp 3（`camapp_native_tra`）0 命中**（`tools/emu_ctx_probe5.mjs`；两种组件模式下 `0x604A0000` 页仅 134 条、`0x604B0000` 页 8 条）。

还试过在 DRAM 里按构造器留下的自指针签名（`O+0x3944 == O+0x38A8`，因为 `0x60482FEB` 把 `&O+0x38A8` 存进 `+0x3944`）反查实例：512 MB 扫出 59 个偶然命中，**全部不自洽**（`*(O+8)` / `*(O+0x0C)` / `*(O+0x10)` 不是 DRAM 指针，`CtxC+0x0C` 也不是 0xF00C）→ emu 里根本没有帧作业 O 的实例，连"挂 watchpoint 的目标地址"都不存在（`tools/emu_ctx_probe7.mjs`）。

## 5. watchpoint 有效性的对照实验

为排除"0 命中其实是装置没装好"，在同一会话里对**确实被执行到的代码所访问的 RAM** 装 kind=3 watchpoint：

| 监视区 | 命中次数 | 去重 PC | 这些 PC 是否都在执行集里 |
|---|---|---|---|
| settings 值区 `0x6038E000–0x60390000` | 2756 | 19 | 是（19/19） |
| settings registry `0x60360000–0x60370000` | 0 | 0 | —（这串按键确实没碰该区） |

命中最多的 PC：`0x60023d3c`(1287)、`0x602a4f83`(612)、`0x602a4f9e`(333)、`0x602a5629`(277)、`0x60023d4b`(71)。→ 装置工作正常；0 命中是"代码没跑"，不是"watchpoint 没生效"。

## 6. 69 条单侧「静态已证」字段逐条

命中列 = boot/LV/shoot/menu 四阶段合计；全部为 0，故统一判定 **emu 未执行**（写侧/读侧 PC 均未进入执行集）。

| # | 对象 | 字段 | offset | 现有侧 | 写侧 PC | 读侧 PC | 命中 |
|---|---|---|---|---|---|---|---|
| 1 | CtxA | `flags2` | 0x8 | 写读 | 0x604B935E, 0x604B9743 | 0x604B84A7 | 0 |
| 2 | CtxA | `pack_ptr1` | 0x420 | 写读 | 0x604B84DF, 0x604B8501 | 0x60479960 | 0 |
| 3 | CtxA | `pack_buf0` | 0x424 | 写 | 0x604B843D, 0x604B84A7 | — | 0 |
| 4 | CtxA | `pack_buf1` | 0x824 | （无 PC） | — | — | 0 |
| 5 | CtxB | `tone_main` | 0x0 | 写 | 0x604AA241, 0x604B8B8E | — | 0 |
| 6 | CtxB | `zero_04` | 0x4 | 写 | 0x604AA243 | — | 0 |
| 7 | CtxB | `tone_bank2` | 0x8 | 写 | 0x604AA25A, 0x604B9E61 (+1) | — | 0 |
| 8 | CtxB | `zero_0C` | 0xC | 写 | 0x604AA25E | — | 0 |
| 9 | CtxB | `tone_copy` | 0x82 | 写 | 0x60480098, 0x604800CF | — | 0 |
| 10 | CtxB | `tone2` | 0x282 | 写 | 0x604B9E61 | — | 0 |
| 11 | CtxC | `head0` | 0x0 | 写 | 0x6048342A, 0x6048340E (+7) | — | 0 |
| 12 | CtxC | `head1` | 0x4 | 写读 | 0x6048342B, 0x60483427 (+1) | 0x604B9EBF | 0 |
| 13 | CtxC | `pic_group` | 0x8 | 读 | — | 0x604B810B, 0x604B4C8B | 0 |
| 14 | CtxC | `pic_type` | 0x9 | 读 | — | 0x604B810D | 0 |
| 15 | CtxC | `mode_byte` | 0x10 | （无 PC） | — | — | 0 |
| 16 | CtxC | `curve_seed` | 0x14 | 写 | 0x6048345C, 0x60483462 (+5) | — | 0 |
| 17 | CtxC | `rec_type` | 0x1C | 读 | — | 0x604B80D4, 0x604AA31D | 0 |
| 18 | CtxC | `filter_id` | 0x30 | 读 | — | 0x604B86FA, 0x0101006D | 0 |
| 19 | CtxC | `block_b` | 0x3C4 | 写 | 0x60486FCF | — | 0 |
| 20 | CtxC | `extra_39C` | 0x39C | 写 | 0x60486F93 | — | 0 |
| 21 | CtxC | `extra_3CC` | 0x3CC | 写 | 0x60486FEF | — | 0 |
| 22 | CtxC | `extra_3D4` | 0x3D4 | 写 | 0x60487009 | — | 0 |
| 23 | CtxC | `extra_3DC` | 0x3DC | 写 | 0x6048701C | — | 0 |
| 24 | CtxC | `matrix_src` | 0x3FC | 读 | — | 0x604B6ACD | 0 |
| 25 | CtxC | `color_tone` | 0x424 | 读 | — | 0x604B99D1, 0x604BDD81 | 0 |
| 26 | CtxC | `zero_425` | 0x425 | 写 | 0x604AA261 | — | 0 |
| 27 | CtxC | `ab_group` | 0x427 | （无 PC） | — | — | 0 |
| 28 | CtxC | `sel_b` | 0x42B | 读 | — | 0x604B912C | 0 |
| 29 | CtxC | `sel_c` | 0x42E | 读 | — | 0x604B88C6, 0x604B9494 | 0 |
| 30 | CtxC | `sel_mc` | 0x430 | 读 | — | 0x604B8756, 0x604B8790 (+4) | 0 |
| 31 | CtxC | `label_436` | 0x436 | 读 | — | 0x604B809E, 0x604B8605 (+1) | 0 |
| 32 | CtxC | `tail_438` | 0x438 | 写读 | 0x60483710, 0x6048370C | 0x60472640, 0x6047391B (+4) | 0 |
| 33 | CtxC | `matrix_entry` | 0x242 | 读 | — | 0x604B6BF6 | 0 |
| 34 | CtxR | `rec_ptr` | 0x0 | 写读 | 0x604837B5 | 0x604B500E | 0 |
| 35 | CtxR | `parent` | 0x4 | 写 | 0x604837BF | — | 0 |
| 36 | CtxR | `const_50` | 0x8 | 写 | 0x604837C7 | — | 0 |
| 37 | CtxR | `const_3C` | 0xA | 写 | 0x604837CC | — | 0 |
| 38 | CtxR | `const_C0` | 0xC | 写 | 0x604837D2 | — | 0 |
| 39 | CtxR | `variant` | 0xE | 写 | 0x604837D8 | — | 0 |
| 40 | CtxR | `sub_records` | 0x12 | 写读 | 0x604837F2, 0x6048380F | 0x604B5079 | 0 |
| 41 | CtxR | `rec_type` | 0x1C | 读 | — | 0x604B5079 | 0 |
| 42 | CtxR | `p20` | 0x20 | 写 | 0x60483817, 0x604837B3 (+2) | — | 0 |
| 43 | CtxR | `p22` | 0x22 | 写 | 0x60483820, 0x604837B3 (+2) | — | 0 |
| 44 | CtxR | `p24` | 0x24 | 写 | 0x60483829, 0x604837B3 (+2) | — | 0 |
| 45 | CtxR | `p28` | 0x28 | 写 | 0x60483832, 0x604837B3 (+2) | — | 0 |
| 46 | CtxR | `p2C` | 0x2C | 写 | 0x6048383B, 0x604837B3 (+2) | — | 0 |
| 47 | CtxR | `p2D` | 0x2D | 写 | 0x60483844, 0x604837B3 (+2) | — | 0 |
| 48 | CtxR | `gate_src` | 0x2E | 写 | 0x60483847 | — | 0 |
| 49 | CtxR | `cb_preview` | 0x102 | 写 | 0x6047FEC6 | — | 0 |
| 50 | CtxR | `cr_preview` | 0x112 | 写 | 0x6047FECB | — | 0 |
| 51 | model | `curve_head2` | 0xE8 | 读 | — | 0x604790A2 | 0 |
| 52 | model | `curve_2` | 0xEC | 读 | — | 0x604790A2 | 0 |
| 53 | model | `curve_ctl` | 0x13C | 写 | 0x604B4E31 | — | 0 |
| 54 | O | `dirty_bd` | 0xBD | 读 | — | 0x60479960, 0x60479BA8 (+3) | 0 |
| 55 | O | `ctxr` | 0x3770 | 写读 | 0x604837B1, 0x6048385B | 0x604B500E | 0 |
| 56 | O | `slot3938` | 0x3938 | 写 | 0x60482FBF | — | 0 |
| 57 | Settings | `variant` | 0x120 | 读 | — | 0x604835DE, 0x604837D8 | 0 |
| 58 | Settings | `sub126` | 0x126 | 读 | — | 0x604837F2 | 0 |
| 59 | Settings | `s134` | 0x134 | （无 PC） | — | — | 0 |
| 60 | Settings | `s136` | 0x136 | （无 PC） | — | — | 0 |
| 61 | Settings | `s138` | 0x138 | （无 PC） | — | — | 0 |
| 62 | Settings | `s13C` | 0x13C | （无 PC） | — | — | 0 |
| 63 | Settings | `s140` | 0x140 | 读 | — | 0x60487477 | 0 |
| 64 | Settings | `s142` | 0x142 | （无 PC） | — | — | 0 |
| 65 | Settings | `color_tone` | 0x148 | （无 PC） | — | — | 0 |
| 66 | Settings | `ab_sw` | 0x14A | （无 PC） | — | — | 0 |
| 67 | Settings | `sel_b_src` | 0x14B | （无 PC） | — | — | 0 |
| 68 | Settings | `sel_c_src` | 0x14C | （无 PC） | — | — | 0 |
| 69 | Settings | `matrix_gate` | 0x482C | 读 | — | 0x60487114 | 0 |

侧别构成：31 条只有写侧 PC、19 条只有读侧 PC、7 条两侧都有 PC 但其中一侧是"未定位/家族"这类未锚定措辞、12 条两侧列表里**没有任何 PC**（证据只落在注记或结构归属上，此类最需要人工复核）。每侧只列前 2 个 PC，完整列表以 `docs/map/ctx-schema.json` 为准。

## 7. 其余单侧条目（非「静态已证」）

- 单侧总计 94 条 = 静态已证 69 + 静态推断 18 + 未证 7。后两类本来就不要求两侧锚定，emu 同样 0 命中，不单独列表。
- 94 条里没有任何一条的证据 PC 出现在执行集中。唯一被执行过的证据 PC `0x604BDC9E`（出现在 O:cat160 写者条目说明文字里，指向 `O+0x160` 的读取）属于已双侧字段，且菜单阶段只跑 1 次、当时并无 O 实例可观测。

## 8. 结论与后续

1. **本批字段不能靠 om-emu 补证**：不是脚本问题，而是模拟器的 HLE 架构把成像/取景固件整段替换掉了（`refs/om-emu-main/docs/hle-gaps.md` §4.2）。要补，只能让 `0x6047–0x604C` 真跑起来（实现 ISP / CPU 2 侧原生路径，或换能跑该子系统的仿真方案）——那是模拟器侧的工程量，不在本仓库范围内。
2. **因此 ctx-schema.json 的证据等级一条未动**：69 条仍按 t3 口径标"静态已证（单侧）"，`meta.counts` 的 121/19/7 与 strict 52/147 全部保持不变；只在 `meta.emu_watch_2026_11_22` 记下这次模拟尝试的结果与"未观察到"的字段清单（append-only，不改动任何字段的 evidence）。
3. **装置可用**：watchpoint + coverage 组合在本仓库可复现（§3/§5）。后续如果有人补上 ISP 路径，`tools/emu_ctx_phase_watch.mjs` 直接重跑即可产出同一张表。
4. 与 t3 静态结论的关系：本文件不推翻任何一条；`0x604BDC9E`（说明文字里指向 `O+0x160` 的读取）与静态记录一致，可作"模拟侧旁证"，但只有 1 次且无实例上下文，**不作为已证**。
