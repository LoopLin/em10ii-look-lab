# om-emu 门 B 错误路径动态证据（E-M10 II / E120）

**日期**：2026-11-22　**任务**：t7　**性质**：只读分析（不刷机、不构建、不改固件）
**镜像**：`analysis/00_0100_40300020.decoded.bin`（E120，image_base `0x60021020`）
**模拟器**：`refs/om-emu-main`（flatpanda/om-emu，JS MN10300 + Olympus 外设），`node emu/bin/modelcheck.mjs E120 --no-port` 通过

## 0. 结论

- 门 B 的 6 条缺失用例（mount_fs、still_write、playback、menu_ui、usb_ptp_file_access、half_press）在 om-emu 上**没有一条能升为“模拟已证”的错误处理路径**。门 B 仍是 4/10，与 t5 覆盖率报告一致；本任务不修改门 B 判定。
- 但模拟器给出了两类**真实可复现**的观察：
  1. 坏 FAT 卡插入时，固件 `fileif` 挂载返回 **`0x0E08`**（随后 lab 侧自动格式化并重新挂载成功）——固件返回值可观察，但“自动格式化/上层提示”是 lab 策略，不能归因固件；
  2. 运行期拔卡→重插的挂载周期：`dcf card out` → `sdmem card info 0x0` → 重插 `mount 0x0`、`dcf card in/lists`、`drive 0x3700→0x3780`，GUI 保持 `0x108`。
- 其余路径受三个硬限制：E120 无 HLS media（不能 UI 级拔插）、无只读卡/写保护模型、拍摄链是 HLE 占位（`fopen/fwrite` 从未被调用）。usb_ptp 在模拟器里**没有设备模型**，完全不可达。
- **装置有效性已单独正对照证明**（settings 值区 watchpoint 1350 次命中 / 19 PC；三页 0 PC），见第 2 节。

## 1. 分类口径

逐条按以下四档标注，**不把“跑到入口”写成“已证错误路径”**：

| 档位 | 含义 |
| --- | --- |
| 模拟已证 | 错误条件被注入，固件走完一条可命名的错误处理（返回错误码/重试/回退/死循环）且 PC 级证据齐全 |
| 仅执行到入口 | 已执行到相关函数入口/返回值，但错误后的固件处理不可观察或未发生 |
| 未执行 | 相关代码路径在模拟器中根本未运行 |
| emu 不可达 | 模拟器缺少对应设备/介质模型，任何注入都无法到达固件该路径，需真机或扩展 HLE |

## 2. 装置正对照（captain 要求）

目的：证明“三页没跑”是真的没跑，而不是覆盖钩子/断点装置失效。

- **正对照**：在 settings 值区 `0x6038E000–0x60390000` 设 log-only watchpoint（kind=3），正常卡开机 2 s + MENU→down→down→OK。
  结果：**1350 次命中 / 19 个 PC / 258 个地址，全部为读**；boot 窗口 46 次、菜单窗口 1304 次。与 t3 文档 `ctx-emu-watch.md:71`、`ctx-schema.md:425` 记录的 2756 次 / 19 PC 同量级、同一批 PC（如 `0x60023d3c`、`0x602a4f83`、`0x602a5629`）。
- **负对照**：同一窗口对 `0x60470000–0x60480000`、`0x60480000–0x60490000`、`0x60490000–0x604A0000` 三页做 PC 覆盖，结果 **0 条 PC**；同时 sanity 函数 `0x60088705`（状态码解释器）与 `0x6056556D`（get_media_status）共 55 条 PC 被执行。
- 结论：**装置有效；三页在 boot+菜单窗口内确实未执行**，与 t9 的对照一致。settings 区 watchpoint 全读说明本次操作未写 settings 值，符合“只读分析”。
- 产物：`docs/map/use-cases/evidence/emu-device-control.json`、`.tmp/emu-gate-b/control.json`；复现 `node .tmp/emu-gate-b/control.mjs`。

## 3. 注入能力

| 能力 | 是否可用 | 说明 |
| --- | --- | --- |
| 无卡开机 | ✅（但 lab 拦截） | `sd.remove()` 后 `open_session()` 抛 `StorageError: S-CARD: the insertion's requests with the card out of the slot`，固件无卡启动路径不可观察 |
| 坏 FAT 卡 | ✅ | 拔卡后把 sector0 写成 `0xAA×512`，重插触发 `mount error 0xe08` |
| 运行期拔卡/重插（storage 层） | ✅ | `st.remove('S-MEDIA')` / `st.insert('S-MEDIA')`，S-MEDIA 语义 |
| 运行期拔卡/重插（UI 层） | ❌ | `s.card_input()` 要求 `camapp.media`，E120 为 null → `ValueError card: E120 has no card in the lab with its file system and its HLS media side` |
| 只读卡/写保护 | ❌ | `SdCard` 无 WP 位、无写保护分支，任何注入都到不了固件 |
| USB/PTP 设备 | ❌ | `emu/src` 中 PTP/USB 仅为字符串，无设备/协议模型 |
| 拍摄写卡失败 | ❌ | 拍摄链为 HLE 占位；`shoot_normal` 卡写 +464 扇区但无 `fopen/fwrite` 请求 |

## 4. 逐用例结果

| 用例 | 场景 / 注入 | 观察到的处理路径 | 分类 | 仍缺什么 |
| --- | --- | --- | --- | --- |
| mount_fs | 坏 FAT：拔卡→sector0=0xAA×512→重插 | `mount error 0xe08` → lab `format 0x0` → `mount 0x0` → `dcf card in/lists` → `drive 0x3780`；GUI `0x108` | **仅执行到入口**（fileif 返回值 0x0E08 已观察；上层提示/重试不可观察，自动格式化是 lab 策略） | 固件对 0x0E08 的用户提示、是否重试、是否要求格式化 → 真机 |
| mount_fs | 运行期拔卡→重插（storage 层） | `dcf card out`、`sdmem card info 0x0`、`drive 0x3700→0x3780`、`dcf number next folder 100 file 1` | **仅执行到入口**（挂载周期完整，但无错误条件） | 拔卡瞬间正在写卡/读卡时的错误处理 → 真机 |
| mount_fs | 无卡开机 | lab `StorageError`，启动中止 | **未执行**（固件无卡启动路径被 lab 拦截） | 无卡开机固件行为 → 真机 |
| still_write | 拔卡后全按 S2 | 无 `fopen/fwrite/recorder` 请求；卡写数 4198 不变；GUI `0x108` | **未执行**（拍摄链 HLE，写路径不经过 fileif） | 写失败/卡满/写保护的固件错误处理 → 真机；或扩展 HLE |
| playback | 拔卡→PLAY | GUI `0x108→0x0605`；无文件读取请求 | **仅执行到入口**（进入回放态，无错误条件） | 无卡/坏卡回放的提示与兜底 → 真机 |
| menu_ui | 拔卡→MENU | GUI `0x108→0x1102`；无存储错误请求 | **仅执行到入口**（进入菜单态，无错误条件） | 菜单内存储相关项的错误提示；菜单事件入口仍未静态定位 → 真机 |
| usb_ptp_file_access | 任何注入 | 无 USB/PTP 设备模型，链路完全不可达 | **emu 不可达** | 真机 USB 抓包，或扩展设备模型 |
| half_press | 按 S1 | GUI `0x108` 不变；无 AE/AF 执行证据（playui 注明 shooting 态忽略 S1，对焦在相机侧） | **仅执行到入口**（输入已接线，未触发相机侧对焦） | 半按 AE/AF 固件链 → 真机或先定位按键扫描任务 |

**合计**：模拟已证 **0**；仅执行到入口 **5**（mount_fs 两条、playback、menu_ui、half_press）；未执行 **2**（still_write、mount_fs 无卡开机）；emu 不可达 **1**（usb_ptp）。门 B 的 6 条缺失用例**全部仍未证**。

## 5. 关键返回值与 PC

- **坏卡挂载**：`fileif` 挂载返回 `0x0E08`；lab `format` 返回 `0x0`；二次 `mount` 返回 `0x0`；`drive_status` `0x3700`（未挂载）→ `0x3780`（挂载 + 媒体）。
- **运行期拔插**：`sdmem card info status 0x0`；`dcf card out detect state 1`；重插 `dcf card in state 2`、`dcf lists state 3`、`dcf number next folder 100 file 1`。
- **执行到的固件函数**（coverage，完整函数体）：`0x6056556D get_media_status`（0/1 正常路径 `0x60565584` → `0x60572BD1` → ret `0x605655E9`；**`0x2` 错误分支 `0x6056558F` 未被走到**）、`0x60088705` 状态码解释器（`0x81/0x82` → `mov 0x80,d0` + 日志 `0x60088A60`，ret `0x6008873D`）、`0x6051342B` 等待/通知、`0x60088483/0x600884CC` 锁守卫。
- 坏卡/拔插场景共 29 条 PC；无卡拍摄 174 条；普通拍摄 180 条；回放/菜单 94 条。所有 PC 均在配置的覆盖范围内，**范围外不构成证据**（这也是加正对照的原因）。

## 6. 限制（必须写进验收）

1. **E120 无 HLS media**：`s.card_input` 不可用，UI 级拔插无法模拟；只能用 storage 层 S-MEDIA 语义。
2. **无只读卡/写保护模型**：`still_write` 的“写保护/卡满”路径不可注入。
3. **lab 自动格式化**：坏卡后 `storage.insert` 自动 format，掩盖固件上层处理；`0x0E08` 只能证明驱动返回值。
4. **拍摄 HLE**：`shoot_normal` 卡写 +464 扇区但无 `fileif` 请求，写失败路径不经过固件。
5. **无 USB/PTP 设备模型**：`usb_ptp_file_access` 完全不可达。
6. **未执行页**：`0x60470000/0x60480000/0x60490000`（O ctor、CtxC/CtxR、主循环）在 boot+菜单窗口 0 PC（正对照见第 2 节），落在这三页的路径需真机或扩展 HLE。

## 7. 对门 B 的影响

- 门 B 定义（`docs/map/coverage_scope.json` v2 `error_path_gate`）要求 10/10 用例各至少一条已证错误路径；本任务**没有新增任何“模拟已证”**，因此门 B 维持 **4/10 FAIL**，不影响 t5 的 Phase 1 结论。
- 可写入用例卡的证据：mount_fs 的坏卡返回码 `0x0E08` 与拔插挂载周期（level 模拟）；playback/menu_ui/half_press 只到入口（level 模拟）；still_write/usb_ptp 明确“模拟器不可达/未执行”。
- 建议下一步（真机或扩展 HLE）：坏卡/无卡开机的屏幕提示与重试；写保护/卡满拍摄；回放无卡；菜单存储项；USB/PTP 抓包；半按 AE/AF。

## 8. 复现

```bash
cd G:/em10fw
node tools/emu_gate_b_emu.mjs mount_badfat   .tmp/emu-gate-b/final/mount_badfat.json
node tools/emu_gate_b_emu.mjs mount_reinsert .tmp/emu-gate-b/final/mount_reinsert.json
node tools/emu_gate_b_emu.mjs still_write_nocard .tmp/emu-gate-b/final/still_write_nocard.json
node tools/emu_gate_b_emu.mjs playback_nocard .tmp/emu-gate-b/final/playback_nocard.json
node tools/emu_gate_b_emu.mjs menu_nocard .tmp/emu-gate-b/final/menu_nocard.json
node tools/emu_gate_b_emu.mjs half_press .tmp/emu-gate-b/final/half_press.json
node tools/emu_gate_b_emu.mjs shoot_normal .tmp/emu-gate-b/final/shoot_normal.json
node .tmp/emu-gate-b/control.mjs        # 装置正对照（settings watchpoint + 三页负对照）
```

产物：`docs/map/use-cases/evidence/emu-*.json`（8 张：7 张场景 + 1 张装置对照），`.tmp/emu-gate-b/final/*.json`。

## 9. 与 t8 `EMU-ROOTS.md` 的关系

- `docs/map/use-cases/EMU-ROOTS.md`（t8）独立记录了菜单/半按的事件窗口：菜单事件后首个固件 PC `0x60180655`（UI_IN 按键组 push），静态消费点 `0x609A1B5B`/`0x609A1B85`/`0x60A5DBE1`/`0x6037F7C0` 在窗口内 0 次执行；`0x60470000`/`0x60480000`/`0x60490000` 三页 0 条指令；半按只到 HLE 合成 `CBC_SHOOTING_COMMON`，AE/AF 链未执行。
- 本报告的 settings watchpoint 正对照（第 2 节）与 t8 的三页 0 指令结论**相互独立且一致**，可共同作为“emu 覆盖不足”的证据。
- 两处都指向同一结论：门 B 缺失用例中，menu_ui/half_press 只能算“仅执行到入口”，still_write/usb_ptp 为“未执行/emu 不可达”。
