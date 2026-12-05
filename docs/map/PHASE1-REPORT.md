# Phase 1 验收报告（E-M10 II 固件地图）

> 日期 2026-11-22 · 范围 `docs/map/coverage_scope.json` v2（frozen=true） · 只读分析：无固件补丁、不刷机、不推送
> 数字与 `docs/map/coverage-report.json` 同源；报告由 `tools/map_coverage.py` 生成的门结果驱动。

## 0. 结论

**Phase 1 不通过（FAIL）**。集成完成，但门 A / 门 B 未过，四项门槛全部未达：

- 门 A：10 条用例的真机/模拟证据仍是 **0/10**；根入口已定位 9/10（43 个根，归一到 34 个函数）。
- 门 B：14 条 required 错误路径中，8 条静态已证且机检通过，**7 条处理合格**；仅 **4/10** 用例有已证错误路径（boot_segments、live_view、full_press、scene_art_color_switch）。
- 门 C：通过（3 张地图卡无 blocker，scope 无 blocking_unknowns）。
- 门槛：用例 0/10、决策面 2/2,384、间接 108/9,045、struct strict 52/147 —— 全部低于 1.0/0.8/0.9/0.8。

三个必须先说清的真实数字：

1. 间接解析的真实 before 是 **8/35,932（0.02%）**，不是旧仪表盘的 613；after **437/35,932（1.22%）**，加 over_approx 共 **1,168（3.25%）**。90% 静态不可达（78.14% 是二级间接虚调用）。
2. 10 用例可达集含 **9,045** 个间接站点、2,384 个含站点函数（可达函数 7,085 个），可达 resolved **108/9,045（1.19%）**。
3. struct 文件级 **121/147（82.31%）** 看似接近门槛，但严格双证只有 **52/147（35.37%）**；scope 明确“单证不计”，门槛按严格口径判失败。

## 1. 口径与输入

- **用例与根入口**：`docs/map/use-cases/index.json`（10 条，schema `em10fw/use-case-index/1`）。每个 root 先归一到 `functions-index.json` 的函数起点（43→34），再在 `.tmp/callgraph.json` 上做闭包。
- **可达集（下界）**：直接调用边 + `indirect-calls.json` 中 `exactness ∈ {deterministic,bounded}` 的已解析间接边，迭代到不动点；未解析的间接调用**不展开**，所以 9,045 是下界，不是“全部可达”。boot_segments 根占主导。
- **before**：`docs/map/BASELINE-2026-11-22.md`；间接 before 采用 t1 复核后的真实基线 8/35,932（旧 613 已证伪：605 个 abs 目标是持有指针的槽地址，不是代码目标）。
- **struct**：门槛用 `strict_double`（写读两侧都有 PC）；文件级 121/147 只作参考。
- **错误路径**：`coverage_scope.json` 的 `error_paths`（14 条）逐条机检——40 条指令的字节/助记符/操作数 + 3 个字符串，用 `tools/mn10300_dis.py` 在 `analysis/00_0100_40300020.decoded.bin`（base 0x60021020）上重解。

## 2. 数字（before / after）

| 指标 | before（真实） | after（Phase 1） | 说明 |
|---|---:|---:|---|
| 间接解析（全镜像） | 8/35,932（0.02%） | 437/35,932（1.22%） | +over_approx 共 1,168（3.25%）；distinct targets 11,744 |
| 间接解析（10 用例可达） | 无可达集（Phase 0 未建 roots） | 108/9,045（1.19%） | +over_approx 共 316（3.49%），下界 |
| 结构体双证（严格） | 未单独统计（文件级 104/147） | 52/147（35.37%） | 文件级 121/147（82.31%），单侧 69，未证 7，推断 19，冲突 8 |
| 用例覆盖 | 0/10 | 0/10 | 根入口已定位 9/10 |
| 决策面函数（10 用例可达） | 无（Phase 0 未建 roots） | 2/2,384（0.08%） | 分母=含间接调用站点的可达函数 |
| 决策面函数（全镜像） | 5/15,741（0.03%） | 5/15,741（0.03%） | 仍是同一批 5 个函数 |
| 错误路径（门 B） | 占位：卡是否存在 | 14 条机检，7 条处理合格 | 8 条静态已证；4/10 用例有已证路径 |

## 3. 门 B：从“存在性检查”到“真错误路径”

旧的占位实现是 `any('recovery-boundary' in card.id)`——只要有一张 recovery-boundary 卡就通过，既不要求失败路径被定位，也不要求错误被处理。

新的判定（`coverage_scope.json` → `error_path_gate`，实现在 `tools/map_coverage.py::_verify_paths`）：

1. 14 条 required 路径，每条必须 `status=static_proven`；
2. 每条路径的全部步骤在镜像上重解：字节、助记符、操作数关键字都匹配；字符串检查逐字节匹配；
3. `handling ∈ {returns_error_code, retry_then_callback, fallback, dead_loop}`；`report_only`（只打印不处理）**判失败**，`unverified` 判失败；
4. 10 条用例每条至少 1 条已证错误路径。

结果：**40/40 步** 指令字节+助记符+操作数匹配，**3/3** 字符串匹配；8 条路径静态已证且机检通过，其中 **7 条**处理合格。`boot.seg_load_fail_print` 机检通过但处理方式是 `report_only`，按新规则判失败——这正是旧占位检查会漏掉的一类。

唯一机检提示：`scene_art.chroma_record_fail` 的 6 个 PC 不在 `segments.json` 的 29 个 code_ranges 内（分类器粒度，segment 级别粗），以反汇编为证，`in_code_range` 只作提示、不影响判定。

| 路径 | 用例 | 触发 → 结果 | 处理 | 状态 | 机检 | 判定 |
|---|---|---|---|---|---|---|
| `boot.seg_load_fail_print` 段装载失败只打印，不重试也不上报错误码 | boot_segments | 0x60073B90 段装载返回非 0（d0 != 0） → 打印 'UserSub_FlashReadErr:' / 'LoadNo:' 后继续执行；无重试、无错误码上传、无备用段/清屏，属 fail-open。 | report_only | static_proven | 5/5 | ❌ 处理不合格 |
| `boot.watchdog_nmi_deadloop` WDT/NMI 只打印后自旋，复位是唯一出口 | boot_segments | NMI/看门狗状态位 (0x8900) 置位，且 d2==0 走最终分支 → 打印 '[SYS WANA]WATCHDOG_TIMEROVER'（或 FATAL_SYSTEM_ERROR / Reboot Soon）后 bra 自旋到自身，靠看门狗复位退出。 | dead_loop | static_proven | 5/5 | ✅ 已证 |
| `boot.cmd_status_error` 命令接口错误变体统一收敛成返回码 0x80 | boot_segments | 命令返回 0x81 或 0x82（错误变体） → 两条 beq 都跳到 0x60088731，记录后 mov 0x80,d0 返回 0x80（收为“错误”）；未知值走 bra 0x6008873B 原样返回。 | returns_error_code | static_proven | 7/7 | ✅ 已证 |
| `live_view.capture_retry_callback` LV 取数 128 次重试后走失败回调 | live_view | d2 计数 >= 0x80（重试上界）仍失败 → 从栈上取 param，调 param+0x88 失败回调（LV 链 0x60473A76 → 再调 param+0x8C）。 | retry_then_callback | static_proven | 6/6 | ✅ 已证 |
| `full_press.art_gate_fallback` ART 合法性门失败转入全流程（降级 fallback） | full_press | ART 合法性校验任一项失败（bne 0x6046EDC0） → 不走轻路径 0x604719E6，改调 0x6046EAAF 全流程；两条路在 0x6046EDC5 ret 汇合。 | fallback | static_proven | 2/2 | ✅ 已证 |
| `scene_art.hsl_legal_open` HSL 合法性失败返回错误码 0x9EC2 | scene_art_color_switch | HSL 参数非法（cmp 0 不等，bne 0x6048F33F） → mov 0x9EC2,d0; ret —— 返回 0x9EC2 错误码。 | returns_error_code | static_proven | 4/4 | ✅ 已证 |
| `scene_art.chroma_record_fail` 色度记录指针为空返回 1 | scene_art_color_switch | rec+0 / rec+8 的记录指针为空（cmp 0 相等） → beq 0x6047FD8A → mov 0x1,d0; ret，返回 1。 | returns_error_code | static_proven | 6/6 | ✅ 已证 |
| `scene_art.grain_error_report` 颗粒处理错误按模块码 0x3904000e 上报 | scene_art_color_switch | 前一判断 cmp 0 不等（bne 0x6053FF53） → mov 0x3904000e,d0; mov 0x6053fd13,d1; call 0x60513040 上报错误（模块码 0x3904000e）。 | returns_error_code | static_proven | 5/5 | ✅ 已证 |
| `mount_fs.no_card_path` 卡未插入/坏卡/写保护的失败与重试路径 | mount_fs | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |
| `still_write.write_fail_path` 写失败/卡满/写保护的错误路径 | still_write | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |
| `playback.decode_fail` 回放解码失败的回落/报错路径 | playback | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |
| `menu_ui.menu_event_root` 菜单事件入口未定位，失败分支无从谈起 | menu_ui | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |
| `usb_ptp.ptp_error` PTP 会话/传输错误的重试与断开路径 | usb_ptp_file_access | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |
| `half_press.af_fail` 半按 AE/AF 失败路径 | half_press | 未定位 → 未定位 | unverified | unverified | — | ❌ 未证 |

失败原因（逐条）：

- `boot.seg_load_fail_print`：handling=report_only not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']
- `mount_fs.no_card_path`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 文档中无失败路径证据：grep 无卡/坏卡/写保护/错误码 仅命中无关笔记；t2 用例卡把该失败路径明确列为 unknown。
- `still_write.write_fail_path`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 文档中无失败路径证据；t2 用例卡 unknowns 明确列“写失败/卡满/写保护的错误路径”。
- `playback.decode_fail`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡只到入口，没有解码失败分支的证据。
- `menu_ui.menu_event_root`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡：菜单事件入口未定位（root 缺口），失败路径未证。
- `usb_ptp.ptp_error`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡标 unverified：PTP 文件入口静态已证，端到端与错误路径均未证。
- `half_press.af_fail`：status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡 roots=[]、root 未定；连入口都没有，失败路径无法审。

## 4. 门 A / 门 C

- **门 A**：0/10。9 张卡有根入口；`half_press` roots=[]（root 未定），`full_press` 只有逐帧路径、单拍触发 root 未定，`usb_ptp_file_access` 端到端 unverified。所有卡都缺“真机/模拟”级证据，因此覆盖率口径仍是 0。
- **门 C**：通过。3 张地图卡（fileif-task-context、hsl-standard-gate、preview-fork）无 blocker 类未解决问题；scope `blocking_unknowns=[]`。Phase 1 的已知缺口都记在“未达标项”，不伪装成 blocker。

## 5. 未达标项与原因

1. **门 A（0/10）**：本阶段只做静态只读分析，没有真机/模拟证据；这是验收定义问题，不是工具问题。
2. **门 B（7/14，4/10 用例）**：mount_fs、still_write、playback、menu_ui、usb_ptp_file_access、half_press 六条用例没有任何错误路径证据（文档与用例卡都明确标 unknown）；boot 的段装载失败是 fail-open（`report_only`）。
3. **决策面 2/2,384**：覆盖来源仍只有 3 张 map card；t2 的 10 张用例卡不参与该指标。全镜像也只有 5 个含间接调用的函数被卡片触及。建议 Phase 2 把用例卡的 37 个地址纳入覆盖来源，或补 map card。
4. **间接 1.19% vs 90%**：t1 已证明 78.14%（28,076/35,932）站点是 C++ 虚调用二级间接，对象指针即动态类型，单点静态不可定值；90% 需要动态插桩或类型恢复（Phase 1 禁止）。这不是“代码没写够”，当前静态方法的上限就在 3.25% 量级。
5. **struct strict 35.4%**：69 条只有单侧 PC（多为读侧全镜像 0 命中）；要过 80% 必须补读侧证据，不能把单侧算成双证。

## 6. 前置产物集成检查

- **t1 间接解析**：`docs/map/indirect-calls.json` schema 2；total 35,932、resolved 437、over_approx 731、distinct_targets 11,744；summary 的 total/resolved 语义被本工具直接读取。
- **t2 用例根**：10 张卡 + index；43 个 root → 34 个函数；9/10 定位；覆盖率仍 0/10（无真机）。
- **t3 ctx 双证**：147 字段；文件级 121（82.31%）；严格 52（35.37%）；单侧 69；未证 7；推断 19；冲突 8。旧记录 6 处订正已写入 `ctx-schema.json`，本工具只读 meta.counts，不重算。
- **t4 表边界**：23 张已知表、54,568 B、14/14 边界复核 PASS；HSL 真集 0x605F5A64 3,028 B、HSL 平表 0x605F0798 3,028 B、mode-dispatch 0x60601CC4 256 B。表边界不直接进四项指标，但它是 indirect 的已知表几何来源，重跑 `data_classify` 已复现 23/54,568/14-0。

## 7. 风险与需知会

- **boot 段装载 fail-open**：装载失败只打印后继续，无重试/无错误码/无备用段。按门 B 定义判失败；Phase 2 需要决定这是“设计如此”（改 scope 允许 report_only，必须用户确认）还是固件风险。
- **可达集是下界**：boot_segments 根贡献 6,669 个函数，其他用例很少（live_view 93、playback 13、menu_ui 4…）；因此“可达覆盖率”会被 boot 主导，不能解读为“其他用例也覆盖到了”。
- **冻结分母 ≠ 降低门槛**：thresholds 未改动（1.0/0.8/0.9/0.8），frozen 只表示分母固定。
- **segments code_ranges 粒度**：29 段太粗，至少一个已证代码块（chroma 0x6047FD5x）不在其中；本工具只把 code_range 当提示，避免误杀。建议 Phase 2 修 segments 分类或改用函数索引判代码。
- **map_schema 检查面窄**：`--check` 只验证 3 张 map card 的结构，不覆盖 10 张用例卡（不同 schema）；用例卡结构校验仍缺。

## 8. 下一步（Phase 2）

1. **门 A**：为 10 条用例定义可执行的证据采集（真机抓取/模拟器），先补 boot/live_view/full_press 三条最小闭环。
2. **门 B**：优先攻 mount_fs（无卡/坏卡/写保护）、still_write（写失败/卡满）——这两条是用户最关心的失败路径；再从 fileif/PTP 层找错误码返回点；menu 事件入口与 half_press root 仍是前置缺口。
3. **决策面**：要么把用例卡地址纳入覆盖来源，要么为 10 条用例补 map card；当前 2/2,384 不可接受。
4. **间接 90%**：重新定阈值（静态上限约 3.25%）或引入动态插桩/类型恢复；不得悄悄把 0.9 改小，需用户确认。
5. **struct 80%**：补 69 条单侧的读侧证据（disp 全镜像扫描 + 结构体别名分析）。
6. **工具**：把 error_paths 的 scope 校验并入 `map_schema`（或独立 validator），防止未证路径被写成已证。

## 9. 复现

```bash
# 1) 间接解析（写临时目录，避免改动 docs 产物）
python tools/indirect_calls.py --json /tmp/qa_t5/indirect.json --md /tmp/qa_t5/indirect.md
# 2) 表边界复核（--verify 默认开）
python tools/data_classify.py --json /tmp/qa_t5/data-class.json --md /tmp/qa_t5/data-class.md
# 3) 地图卡结构
python tools/map_schema.py --check docs/map/map-cards --strict
# 4) 覆盖率仪表盘 + 门
python tools/map_coverage.py
python tools/map_coverage.py --gate   # 当前返回 1
```

实测（本机 2026-11-22）：indirect 43.7s，summary 与 `docs/map/indirect-calls.json` 逐项一致（437/35,932、731、1,216/3,251、distinct 11,744）；data_classify 23 表/54,568 B/14-0 一致；map_schema `OK: 3 card(s), 0 error(s), 0 warning(s)`；map_coverage 输出见上，`--gate` 退出码 1。

## 10. 输入哈希（sha256 前缀）

| 输入 | sha256 |
|---|---|
| `docs/map/coverage_scope.json` | `a34215e791b6d763…` |
| `docs/map/functions-index.json` | `1142c840425d7b96…` |
| `docs/map/indirect-calls.json` | `ab853303a737a0a8…` |
| `docs/map/ctx-schema.json` | `733b5341d2fb5ffb…` |
| `docs/map/segments.json` | `213ab69ec445e771…` |
| `docs/map/use-cases/index.json` | `9638d7c344e72f22…` |
| `.tmp/callgraph.json` | `2682e377f0948492…` |
| `analysis/00_0100_40300020.decoded.bin` | `309682c05a96d307…` |

## 附录：门判定位置

- `tools/map_coverage.py::_verify_paths`：逐条重解错误路径（字节/助记符/操作数/字符串）。
- `tools/map_coverage.py::build`：可达集、四项指标、`gates.A/B/C`、`verdict/conclusion`。
- `docs/map/coverage_scope.json::error_path_gate`：allowed_handling 与 required_use_cases，改口径必须改这里并留痕。

