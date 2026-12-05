# P3 十条用例最终状态与门 A 结论

> **一句话结论：10 条用例的根入口全部已定位（10/10），但没有一条用例达到门 A 的“覆盖达标”；门 A 仍为 0/10。** 根入口已定位 ≠ 用例已证：门 A 判的是 `docs/map/use-cases/index.json` 里各卡的 `coverage.satisfied`（需要真机证据填满该卡的 missing 列表），不是“roots 非空”。

- 基线来源：`docs/map/GATE-A-BLOCKERS.md`（t26，逐用例阻塞矩阵）+ `docs/map/coverage-report.json`（t27 重跑，2026-11-22）。
- 本文件只做收口陈述，不新增证据、不改判定；数字与 `tools/map_coverage.py` 输出一致。
- 证据等级沿用 MAP-PROGRAM §7.1；模拟/静态证据只用于解释，不计入门 A。

## 0. 基线数字（t27 重跑）

| 指标 | 当前值 | 门槛 | 结论 |
|---|---|---|---|
| 用例覆盖（门 A） | **0/10** | 1.0 | ❌ FAIL |
| 错误路径（门 B） | 10/14 已证（7/10 用例有已证路径） | — | ❌ FAIL（half_press / menu_ui / usb_ptp 缺） |
| 决策面函数 | 2/2,398（可达集） | 0.8 | ❌ |
| 间接调用解析（可达集） | 109/9,079 = 1.20%（+over 317 = 3.49%） | 0.9 | ❌ |
| 结构体严格双侧 | 66/147 = 44.9%（文件级 121/147） | 0.8 | ❌ |
| 根入口定位 | 10/10 | — | ✅（但不是门 A） |

`coverage.satisfied`：10 张卡全为 `false`；`index.gate_a.satisfied_count = 0`。

## 1. 十条用例总表

| 用例 | 静态已证根 | 模拟根 | 已证错误路径 | 仍缺的核心项 | 只能真机？ |
|---|---|---|---|---|---|
| boot_segments | 5 | 0 | 3/3（fail-open / dead_loop / 错误码） | 阶段串与首次亮屏的**毫秒时刻**、失败时的 LoadNo 值 | **是**（时序） |
| live_view | 4 | 0 | 1/1（capture retry） | `0x9E00A400`/`0x9E00CC00` 实际值、帧率、buf 消费点 | **是**（寄存器值） |
| half_press | 3 | 3 | 0/1（`af_fail` unverified） | 按键扫描→AE/AF 入口、S1 事件消费者、AF 结果 | **是**（因果） |
| full_press | 4 | 0 | 1/1（ART gate fallback） | 单拍触发 root、曝光序列入口、毫秒时序 | **是**（时序） |
| still_write | 6 | 0 | 1/1（close fail） | 拍摄上下文可达性（M1c）、写卡端到端、fwrite 调用者 | 部分（端到端要真机） |
| playback | 5 | 0 | 1/1（ALBM init fail） | 解码/显示入口、坏文件兜底 | 部分（解码要真机） |
| menu_ui | 6 | 5 | 0/1（`menu_event_root` unverified） | 按键→GUI 状态机静态入口、**槽位→画质映射** | **是**（映射） |
| usb_ptp_file_access | 8 | 0 | 0/1（`ptp_error` unverified） | USB→PTP→文件 API 端到端、`media_write` 地址 | **是**（端点抓包） |
| mount_fs | 6 | 0 | 1/1（mount fail） | 挂载完成时刻、回调槽位消费者、插卡触发条件 | **是**（时刻） |
| scene_art_color_switch | 7 | 0 | 3/3（HSL / chroma / grain） | Standard 2/3/4 键值、ART→n 表映射、真机观感 | **是**（键值/映射） |

“静态已证根”只计 `roots[].evidence = "静态已证"`；`half_press` 的 3 条模拟根（`0x60180655`/`0x606A7B89`/`0x6090A6E6`）不计入左列。部分卡的 `status` 仍写 `partial`/`unverified`，与本表一致：**根已定位，用例未证**。

## 2. 逐条最终状态

### 2.1 boot_segments — 根已定位，用例未证

- 已证根（5，全静态）：`0x60021020` 复位 → `0x60021114` 主初始化 → `0x6004212D` 段加载器 → `0x6018CEEB` / `0x6018D744` 两个启动任务入口；装载顺序 1→2→3→7→4→5→6 与 `[dst, used_end)` 拷贝边界已在 `docs/map/exec-map.md` 逐 PC 取证。
- 已证错误路径（3）：`boot.seg_load_fail_print`（`report_only`，fail-open）、`boot.watchdog_nmi_deadloop`（`dead_loop`）、`boot.cmd_status_error`（`returns_error_code`）。
- 仍缺：阶段串 `m_1…m_c` 的实机出现顺序与时刻；装载失败时 `LoadNo:` 的实机值；首次亮屏/LV 的毫秒时刻（模拟器无硬件时钟，不能替代）。
- 判定：**只能真机**（时序类）；离线能做的静态链已收口，emu boot 轨迹只作信息性对照。

### 2.2 live_view — 根已定位，用例未证

- 已证根（4，全静态）：`0x6046AAB6` 取景帧唯一入口（模式派发器 default 支）← `0x6046DA6C`（唯一 caller，DMA 描述符+帧调度）→ `0x60477F4C` ISP 参数装配 → `0x60479D0C` 显示/扫描输出块。
- 已证错误路径（1）：`live_view.capture_retry_callback`。
- 仍缺：`0x9E00A400`/`0x9E00CC00` 写入后的**实际值**（现只有代码侧写入事实）、LV 帧率、`buf(SP+0xE4)` 的真实消费点（静态未定位）、`param+8`/`param+0x48` 的填写者。
- 判定：**只能真机**（寄存器值与帧率）；静态可继续补 buf/param 的填写者，但补不出真实值。

### 2.3 half_press — 根未定，用例未证

- 静态已证入口（3）：`0x6017E21E` UI_IN 输入任务入口（任务表项 `0x6003A1A4`）、`0x60E19DBC` SERV_S1 注册点、`0x6058C0B2` AE 初始化入口（唯一调用点 `0x605978B7`）。
- 模拟根（3，来自 `EMU-ROOTS.md`，**不计**）：`0x60180655` UI_IN 按键组 push、`0x606A7B89` HLE 合成 CBC_SHOOTING_COMMON 回调、`0x6090A6E6` 回调内 reactive vtable 跳转。
- 已证错误路径：0/1（`half_press.af_fail` = `unverified`；`SERV_S1` 注册与 AE init 都不检查返回值，AE init 恒返回 0）。
- 仍缺：物理按键扫描 → AE/AF 的**固件入口**（`0x600366EB` 的表项消费者未定位）；S1 事件到 AF 的因果；真机 AF 结果（EXIF FocusDistance / 对焦框）。
- 判定：**只能真机**（因果与 AF 结果）；这是 10 条里唯一 `root_status` 明确写“root 未定”的用例。

### 2.4 full_press — 逐帧路径已定位，单拍触发 root 未定

- 已证根（4，全静态）：`0x60477961` 成片帧对象 builder（唯一 caller `0x6046AC52`）、`0x604B8107` 拍摄键组装、`0x604B8098` 模式派发器、`0x604F8F4E` APP1/EXIF 单张装配。
- 已证错误路径（1）：`full_press.art_gate_fallback`。
- 仍缺：单拍（vs 连拍/自拍）的触发分支选择点（`0x6046AC52` 附近未闭合）；曝光序列入口；快门→曝光→APP1→写卡的毫秒时序。
- 判定：**只能真机**（时序）；静态还能继续找 `0x6046AC52` 的分支条件，但“哪一次按下算单拍”必须真机对照。

### 2.5 still_write — 文件入口已定位，端到端未证

- 已证根（6，全静态）：`0x604F8F4E`/`0x604F93C1` APP1 装配、fileif `0x6056570C` fopen / `0x605649BB` fread / `0x605648AF` fwrite / `0x60564832` fclose。
- 已证错误路径（1）：`still_write.close_fail_path`。
- 仍缺：拍摄任务上下文能否安全调用 fileif（M1c 探针）；`fwrite` 的真实调用者；拍 1 张→卡上文件/扇区增量→EXIF UserComment 的端到端；写入中拔卡属风险步骤，需单独授权。
- 判定：**部分只能真机**——静态可继续找 `0x605648AF` 的调用者，端到端与失败注入必须真机。

### 2.6 playback — 文件入口已定位，解码/显示未定位

- 已证根（5，全静态）：`0x6057FF6E`/`0x605814FB` 相册初始化、`0x60E8F8BB` size_check、`0x60E8F995` play_file_read、`0x60E8FA94` create_file。
- 已证错误路径（1）：`playback.albm_init_fail_path`。
- 仍缺：JPEG 解码入口、显示提交链、坏文件/0 字节文件的兜底；相册 `[ALBM][INIT]` 会删 0 字节文件，需真机确认提示行为。
- 判定：**部分只能真机**（解码/兜底行为）；静态可继续展开 `0x605814FB` 内的解码调用。

### 2.7 menu_ui — 菜单事件入口与显示链有模拟证据，槽位→画质未定

- 已证根（6，全静态）：`0x609A1B5B`/`0x609A1B85` 名字 sid 消费、`0x60A5DBE1` 选项表消费、`0x6037F7C0` 顺序表、`0x60934EEB` GUI_TASK 入口、`0x6092D86C` 创建点（`0x6092D8B7` 启动）。
- 模拟根（5，**不计**）：`0x60180655` UI_IN push、`0x602C90ED` 菜单首个分发 PC、`0x6092B10F` 应用 GUI 状态机、`0x602F438D` 绘制入口、`0x602E3B97` 显示队列循环。
- 已证错误路径：0/1（`menu_ui.menu_event_root` = `unverified`；GUI_TASK 创建失败只打印 `Error. TaskCreateFail!.`，无错误码）。
- 仍缺：按键→GUI 状态机的**静态**入口（模拟有、静态未闭合）；**槽位→画质映射**（真机只改顺序表会出现“名字变、画质不变、黑屏”，已放弃该路）；`0x6092D8B7` 启动后 GUI_TASK 首次调度时刻。
- 判定：**只能真机**（映射必须靠菜单逐档拍照读 EXIF k）。

### 2.8 usb_ptp_file_access — 任务侧入口已定位，端到端未证

- 已证根（8 静态 + 1 推断）：PTP 工具函数 `0x60E5FA6B` fat_read / `0x60E5FD2E` find_dos_file / `0x60E5FC05` DeleteDosFile / `0x60E5FE3D` create_dos_dir / `0x60E60647` dcf_mount；任务创建 `0x6018DECD`（TSK_PTPCOM）/ `0x6018DEEF`（TSK_PTPACY）；任务主体 `0x60E5837F`（PTPCOM，按消息 1/2 分派）/ `0x60E55060`（PTPASY，静态推断）。
- 已证错误路径：0/1（`usb_ptp.ptp_error` = `unverified`；两个任务创建点 `0x6018DED3`/`0x6018DEF5` 后无 cmp/分支，返回值完全不检查）。
- 仍缺：USB 主机事件 → PTP 命令 → fileif API 的端到端链；`tpc_ptp_utl_media_write` 地址（字符串 `0x60F513D8` 无 4 字节引用）；PTP 错误注入。
- 判定：**只能真机**（usbmon/Wireshark 端点抓包；om-emu 无 USB/PTP 设备模型）。

### 2.9 mount_fs — 挂载入口与失败分支已定位，完成时刻未定

- 已证根（6 静态 + 2 推断）：`0x60565346` fileif_mount / `0x605653BE` umount（**静态推断**，调用者 3 函数/5 点）、`0x6056556D` get_media_status、`0x60EB8778` firmup file_mount、`0x60B945AC` 观察者注册、`0x60B946EF` 挂载完成通知、`0x60EB8522` mount 任务入口（任务表项 `0x6003A134`）、`0x60EB859D` 失败分支（另有 `0x60EB8545`/`0x60EB8577`）。
- 已证错误路径（1）：`mount_fs.mount_fail_path`。
- 仍缺：挂载**完成时刻**（UI 可用 + 读卡成功的时点）；观察者回调槽位的消费者；插卡/无卡触发条件（谁调 `0x60565346`）；写保护开关行为（emu 无模型）。
- 判定：**只能真机**（完成时刻与写保护）；静态可继续追 `0x60B945AC`/`0x60B946EF` 的槽位。

### 2.10 scene_art_color_switch — 根最全，仍缺真机键值/映射

- 已证根（7，全静态）：`0x604B8098` 派发器、`0x604B8107` 键组装、`0x604B8F1A` 选择器、`0x604B9223` 包装、`0x604AA228` 每帧模式应用、`0x604B986B` 场景表选择器次级入口、`0x604B974D` 模式/ART 切换应用。
- 已证错误路径（3）：`scene_art.hsl_legal_open`、`scene_art.chroma_record_fail`、`scene_art.grain_error_report`。
- 仍缺：Standard 2/3/4 的键值（现为推断，Vivid=1 已证）；ART 键 → `n0…n14` 表槽位的映射；打开 HSL 后的观感（4 次真机均阴性）；菜单槽位 → 画质的对照。
- 判定：**只能真机**（EXIF k 与画面）；静态已能把键表/选择器/表池全部指到 PC，但“哪个键对应哪档”必须真机读。

## 3. 门 A 结论

1. **门 A = 0/10，维持 FAIL。** 判据是 10 张卡的 `coverage.satisfied` 全为 `false`，`index.gate_a.satisfied_count=0`；`tools/map_coverage.py` 的 `A_use_case_real_evidence=false`。
2. **“根入口 10/10”不能写成“用例已证”。** 根只证明“从这条 PC 能进入该用例的代码”，不证明行为正确、时序正确、错误路径正确，更没有真机观测。10 条里只有 3 张卡含个别真机条目（menu_ui 手顺、scene 14 ART 键、still_write 42 张 EXIF），都不足以填满该卡 missing。
3. **每条都缺“只能真机”的一环**（见 §2 判定列）：boot 毫秒时刻、LV 寄存器值、S1→AE/AF 因果、单拍时序、写卡端到端、解码/兜底、菜单槽位→画质、PTP 端点、挂载完成时刻、Standard 键值。
4. **今天能做的替代验证不改变分子。** 静态补证（如 half_press 的 `0x600366EB` 消费者、still_write 的 fwrite 调用者、playback 的解码入口）与模拟（E1–E4）只能收窄 unknowns；门 A 的分子只认真机。
5. **最快能抬门 A 的路径**：按 `GATE-A-BLOCKERS.md` §6 的 30–45 分钟包，一次真机会话可同时覆盖 boot/LV/半按/全按/写卡/回放/菜单/挂载/USB 的观测点；但“覆盖达标”要求每张卡 missing 全清，单次会话未必够，需按 §3 逐条补齐。

## 4. 复现

```bash
python tools/map_coverage.py            # 应输出 use_cases 0/10、error_paths 10/14、indirect 109/9079、strict 66/147
python -c "import json;d=json.load(open('docs/map/use-cases/index.json',encoding='utf-8'));print(d['gate_a']['satisfied_count'],d['gate_a']['total'])"
```

- 输入：`docs/map/coverage_scope.json`（frozen，required_evidence=["真机"]）、`docs/map/use-cases/*.json`、`docs/map/coverage-report.json`。
- 本文件与 `GATE-A-BLOCKERS.md` 分工：后者写“怎么取证”，本文件写“现在到哪一步、门 A 为什么还是 0”。
- 未改任何证据等级，未把模拟写入真机，未刷机/未构建。
