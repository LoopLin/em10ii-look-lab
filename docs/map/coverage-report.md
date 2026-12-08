# 地图覆盖率仪表盘（Phase 2 首轮）

> 由 `python tools/map_coverage.py --md docs/map/coverage-report.md` 生成。分母见 `docs/map/coverage_scope.json`（version=3，frozen=true）。
> 可达集是**下界**：只展开直接调用与已解析间接边，未解析间接调用不展开。

## 结论

**FAIL**：Phase 2 首轮已并入 t14–t21 的静态证据；门 A（10/10 用例覆盖达标 0/10）与门 B（错误路径 10/14 已证、仅 7/10 用例有已证错误路径）仍未通过，Phase 2 首轮验收不通过。

## 门槛指标

| 指标 | 当前 | 门槛 | 过？ |
|---|---:|---:|---|
| 10 条用例（真机/模拟证据） | 0/10（0.00%） | 100.00% | ❌ |
| 决策面函数覆盖（可达 2,398 个含间接调用函数） | 2/2,398（0.08%） | 80.00% | ❌ |
| 间接调用解析（可达 9,079 站点） | 109/9,079（1.20%） | 90.00% | ❌ |
| 结构体严格双证（147 字段） | 66/147（44.90%） | 80.00% | ❌ |

门 B（错误路径）不计百分比，逐条列在下面：已证且处理合格 10/14 条，覆盖 7/10 条用例。

## before / after（真实数字）

| 指标 | Phase 0（真实基线） | Phase 1 | 说明 |
|---|---:|---:|---|
| 间接解析（全镜像） | 8/35,932（0.02%） | 437/35,932（1.22%） | +over_approx 后 1,168（3.25%） |
| 间接解析（10 用例可达） | 无可达集（Phase 0 未建 roots） | 109/9,079（1.20%） | +over_approx 后 317（3.49%），下界 |
| 结构体双证（严格） | 未单独统计（文件级 104/147） | 66/147（44.90%） | 文件级 121/147（82.31%），单侧 55 |
| 用例覆盖 | 0/10 | 0/10 | 根入口已定位 10/10；3 卡含真机条目、5 卡含模拟条目，均未达标 |
| 决策面函数（10 用例可达） | 无（Phase 0 未建 roots） | 2/2,398（0.08%） | 含间接调用站点的可达函数 |
| 决策面函数（全镜像） | 5/15,741（Phase 0 仪表盘） | 5/15,741（0.03%） | 仍是同一批 5 个函数 |
| 错误路径（门 B） | 占位：检查 recovery-boundary 卡是否存在 | 机检 14 条、已证 10 条 | 4/10 用例有已证路径 |

## 门

| 门 | 结果 | 依据 |
|---|---|---|
| A 10/10 用例覆盖达标（index coverage.satisfied） | ❌ | 0/10 用例覆盖达标（index coverage.satisfied）；3 张卡含真机条目、5 张卡含模拟条目（均未使 coverage 达标）；根入口已定位 10/10 |
| B 错误路径真检查 | ❌ | 已证 10/14，缺用例 half_press, menu_ui, usb_ptp_file_access |
| C 无未解决 blocker | ✅ | blockers=0 |

综合：**NOT PASS**。

## P1.5 模拟证据（信息性，不计入门槛）

> 来源：t6 `docs/map/emu-dynamic-calls.json`、t7 `docs/map/EMU-GATE-B.md`、t8 `docs/map/use-cases/EMU-ROOTS.md`、t9 `docs/map/ctx-emu-watch.md`、t10 `docs/map/EMULATOR-MATRIX.md`。等级一律“模拟”，不与真机混算。

| 证据 | 观测 | 对门槛的作用 |
|---|---|---|
| 动态间接调用 | 837 站 / 1,338 边 / 802 目标；4 个场景；自证 190,795/190,796 一致 | 0（只证明这些路径执行到的目标） |
| 页执行 | 82/158 代码页执行；0x6047/0x6048/0x6049 零指令 | 0（解释静态热点/字段为何不可达） |
| 动态可达站分型 | 836 站：确定 33（3.95%）/ 含上近似 54（6.46%）/ 二级间接 692 | 0（换分母仍达不到 90%） |
| 门 B 模拟错误路径 | 新增已证 0；仅执行到入口 5、未执行 2、emu 不可达 1 | 0（门 B 仍 4/10） |
| 根入口 | half_press +3、menu_ui +6（模拟） | 0（门 A 要真机证据） |
| 结构体字段 | 69 条单侧 0 命中；303 个证据 PC 只执行 1 个 | 0（strict 52/147 不变） |
| 三模拟器矩阵 | libsim 动态已证 HSL 0xBD4/+0xBD0、mode 0x60601CC4 布局；strict 不可用 | 0（工具可信度，不是覆盖率） |

结论：模拟证据没有提升任何门槛指标；它只能说明“这些执行路径上发生了什么”，不能替代真机证据，也不能证明未出现的站点不可解析。

## 错误路径逐条（门 B）

| 路径 | 用例 | 触发 → 结果 | 处理 | 状态 | 机检 | 判定 |
|---|---|---|---|---|---|---|
| `boot.seg_load_fail_print` 段装载失败只打印，不重试也不上报错误码 | boot_segments | 0x60073B90 段装载返回非 0（d0 != 0） → 打印 'UserSub_FlashReadErr:' / 'LoadNo:' 后继续执行；无重试、无错误码上传、无备用段/清屏，属 fail-open。 | report_only | static_proven | ✅ 5/5 | ❌ handling=report_only not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code'] |
| `boot.watchdog_nmi_deadloop` WDT/NMI 只打印后自旋，复位是唯一出口 | boot_segments | NMI/看门狗状态位 (0x8900) 置位，且 d2==0 走最终分支 → 打印 '[SYS WANA]WATCHDOG_TIMEROVER'（或 FATAL_SYSTEM_ERROR / Reboot Soon）后 bra 自旋到自身，靠看门狗复位退出。 | dead_loop | static_proven | ✅ 5/5 | ✅ 已证 |
| `boot.cmd_status_error` 命令接口错误变体统一收敛成返回码 0x80 | boot_segments | 命令返回 0x81 或 0x82（错误变体） → 两条 beq 都跳到 0x60088731，记录后 mov 0x80,d0 返回 0x80（收为“错误”）；未知值走 bra 0x6008873B 原样返回。 | returns_error_code | static_proven | ✅ 7/7 | ✅ 已证 |
| `live_view.capture_retry_callback` LV 取数 128 次重试后走失败回调 | live_view | d2 计数 >= 0x80（重试上界）仍失败 → 从栈上取 param，调 param+0x88 失败回调（LV 链 0x60473A76 → 再调 param+0x8C）。 | retry_then_callback | static_proven | ✅ 6/6 | ✅ 已证 |
| `full_press.art_gate_fallback` ART 合法性门失败转入全流程（降级 fallback） | full_press | ART 合法性校验任一项失败（bne 0x6046EDC0） → 不走轻路径 0x604719E6，改调 0x6046EAAF 全流程；两条路在 0x6046EDC5 ret 汇合。 | fallback | static_proven | ✅ 2/2 | ✅ 已证 |
| `scene_art.hsl_legal_open` HSL 合法性失败返回错误码 0x9EC2 | scene_art_color_switch | HSL 参数非法（cmp 0 不等，bne 0x6048F33F） → mov 0x9EC2,d0; ret —— 返回 0x9EC2 错误码。 | returns_error_code | static_proven | ✅ 4/4 | ✅ 已证 |
| `scene_art.chroma_record_fail` 色度记录指针为空返回 1 | scene_art_color_switch | rec+0 / rec+8 的记录指针为空（cmp 0 相等） → beq 0x6047FD8A → mov 0x1,d0; ret，返回 1。 | returns_error_code | static_proven | ✅ 6/6 | ✅ 已证 |
| `scene_art.grain_error_report` 颗粒处理错误按模块码 0x3904000e 上报 | scene_art_color_switch | 前一判断 cmp 0 不等（bne 0x6053FF53） → mov 0x3904000e,d0; mov 0x6053fd13,d1; call 0x60513040 上报错误（模块码 0x3904000e）。 | returns_error_code | static_proven | ✅ 5/5 | ✅ 已证 |
| `mount_fs.mount_fail_path` fileif 挂载请求失败：记录错误码 0x9417 后返回 0xFF（无重试、无备用卡） | mount_fs | fileif_mount 的挂载请求（ID 0x2000B，经 0x6006D2DA 发出）返回非 0（0x60565398 cmp 0,d0 不相等） → 释放请求块 → d0=0x9417 → 调 0x6056480E 记录 fileif.c:0x46D（并调 0x60572686 保存错误码到 0x618A19E0）→ 返回 0xFF；函数内无重试、无备用卡切换。 | returns_error_code | static_proven | ✅ 10/10 | ✅ 已证 |
| `still_write.close_fail_path` 写后关闭请求失败（写缓冲无法落盘/卡满/写保护）：记录 0x9417 后返回 0xFF | still_write | 该写链的关闭请求（ID 0x10002，经 0x6006D2DA 发出）返回非 0（0x60564876 cmp 0,d0 不相等） → 释放请求块 → d0=0x9417 → 记录 fileif.c:0x4AD（调 0x60569E38，再调 0x60572686 保存错误码）→ 返回 0xFF；调用方据此判定写卡失败。 | returns_error_code | static_proven | ✅ 11/11 | ✅ 已证 |
| `playback.albm_init_fail_path` 回放相册初始化/单帧调用失败：打印 [ALBM][INIT]error end，返回错误码 | playback | 0x605814FB 单帧回放调用返回非 0（d0→d2），且 0x6054A388 返回 0 走到 0x60580271 → d2 != 0 → 打印 0x6063153E '[ALBM][INIT]error end' → GUI 状态置 2（0x615E05EC）→ 0x6058029B mov d2,d0; ret，把错误码返回给调用方。 | returns_error_code | static_proven | ✅ 15/15 | ✅ 已证 |
| `menu_ui.menu_event_root` 菜单事件入口未定位，失败分支无从谈起 | menu_ui | 未定位 → 未定位 | unverified | unverified | — | ❌ status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 菜单事件入口已由 t8 模拟定位（0x60180655→0x602C90ED→0x602E2EB2→0x6092B10F），但仅模拟、且失败/错误路径未证；模拟根不计入门槛。 |
| `usb_ptp.ptp_error` PTP 会话/传输错误的重试与断开路径 | usb_ptp_file_access | 未定位 → 未定位 | unverified | unverified | — | ❌ status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡标 unverified：PTP 文件入口静态已证，端到端与错误路径均未证。t7：模拟器无 USB/PTP 设备模型，emu 不可达。 |
| `half_press.af_fail` 半按 AE/AF 失败路径 | half_press | 未定位 → 未定位 | unverified | unverified | — | ❌ status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 根入口仅有模拟（0x60180655 UI_IN、0x606A7B89 HLE、0x6090A6E6 回调），硬件 AE/AF 入口未定；失败路径未证。 |

处理方式 `report_only`（只打印不处理）不算通过——这是门 B 与占位检查的区别。

## 用例根入口

| 用例 | 根入口数 | root_status | 用例卡证据 |
|---|---:|---|---|
| `boot_segments` 开机 / 段装载 | 5 | 已定位 | ❌ |
| `live_view` Live View | 4 | 已定位 | ❌ |
| `half_press` 半按（AE/AF） | 6 | root 未定：硬件 AE/AF 入口未闭合（需真机/扩展 HLE）；已定位 UI_IN 任务入口 0x6017E21E、SERV_S1 注册点 0x60E19DBC、AE 初始化入口 0x6058C0B2（地址静态已证）；模拟根见 EMU-ROOTS.md | ❌ |
| `full_press` 全按（曝光） | 4 | 逐帧路径已定位；单拍触发 root 未定 | ❌ |
| `still_write` JPEG/ORF 写卡 | 6 | 已定位 | ❌ |
| `playback` 回放 | 5 | 文件入口已定位；解码/显示入口未定位 | ❌ |
| `menu_ui` 菜单 / UI | 11 | 菜单事件入口与显示链有模拟证据（EMU-ROOTS.md）；GUI_TASK/menu.task 创建 0x6092D86C、启动 0x6092D8B7 与入口 0x60934EEB 已静态定位；菜单槽位→画质映射仍未定案 | ❌ |
| `usb_ptp_file_access` USB/PTP 文件访问 | 9 | 任务侧入口已定位：创建点 0x6018DECD/0x6018DEEF，任务表项 0x60E5837F(PTPCOM)/0x60E55060(PTPASY)；USB 主机事件→PTP 命令→文件 API 的端到端链未证 | ❌ |
| `mount_fs` 卡挂载 / 文件系统 | 8 | 挂载入口 0x60EB8522（任务表项 0x6003A134）与三条失败分支 0x60EB8545/0x60EB8577/0x60EB859D 已静态定位；插卡/无卡触发条件与任务表消费者未闭合 | ❌ |
| `scene_art_color_switch` 场景 / ART / 色彩切换 | 7 | 已定位（t20 增补 0x604AA228 每帧模式应用、0x604B974D 模式/ART 切换应用、0x604B986B 场景表选择器次级入口；可达 42 / 决策面 26） | ❌ |

## 可达集与输入

- 根入口 65 个（归一到函数入口后 54 个），可达函数 7131 个；含间接调用站点的可达函数 2398 个。
- 边界说明：下界：未解析的间接调用不展开；boot_segments 根占主导。

| 输入 | sha256 |
|---|---|
| `docs/map/coverage_scope.json` | `e1b4147a4a7fdfcd…` |
| `docs/map/functions-index.json` | `1142c840425d7b96…` |
| `docs/map/indirect-calls.json` | `ab853303a737a0a8…` |
| `docs/map/ctx-schema.json` | `74ce0e399639b1b6…` |
| `docs/map/segments.json` | `213ab69ec445e771…` |
| `docs/map/use-cases/index.json` | `22ef9bc415b660aa…` |
| `.tmp/callgraph.json` | `2682e377f0948492…` |
| `analysis/00_0100_40300020.decoded.bin` | `309682c05a96d307…` |

## 复现

```bash
python tools/map_coverage.py --md docs/map/coverage-report.md
python tools/map_coverage.py --gate   # 门不过返回 1
```

