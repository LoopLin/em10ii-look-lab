# Phase 1.5 集成报告：模拟证据并入与覆盖率重算

> 生成：2026-11-22 22:38；输入 scope v3（frozen=true）。
> 可复现：`python tools/map_coverage.py --md docs/map/coverage-report.md`。所有数字来自 `docs/map/coverage-report.json`（schema 3）。

## 0. 结论

**门 A、门 B 均未通过，Phase 1.5 验收不通过。** 本轮把 t6–t10 的模拟证据（动态间接轨迹、门 B 错误路径尝试、half_press/menu_ui 根入口、结构体字段观察、三模拟器矩阵）并入覆盖率口径，并重跑了全部命令；但：

- **没有任何门槛指标因模拟证据提升**。四项门槛仍是 0/10、2/2,387、109/9,054、52/147，全部低于门槛。
- 门 A（10/10 用例覆盖达标）0/10 不变；门 B（错误路径）已证 7/14、覆盖 4/10 不变。门 C 仍通过。
- 模拟证据的价值是“解释为什么不动”和“证明装置/路径有效”，不是“把数字做上去”。本报告把它记为信息性覆盖，不折抵门槛。

## 1. 口径与边界（先读这一节）

1. **模拟 ≠ 真机。** 本轮新增证据等级一律为“模拟”（om-emu E120 动态执行、libsim 定点 experiment），只用于解释与交叉验证；`coverage_scope.json` 的 `simulator_evidence.policy` 明确不计入门 A/B 与四项门槛。
2. **分母因 t8 根入口而扩大。** t8 在 `use-case` 卡/index 里追加了 9 个模拟根入口（half_press 3、menu_ui 6），index 根入口从 43 增至 51（归一后 42 个函数），静态可达集从 7,085 增至 7,092 个函数、间接站点从 9,045 增至 9,054。这是**保守变化**（分母变大、比率略降），不是分数提升。
3. **可达集仍是下界。** 只展开直接调用与已解析的确定/有界间接边；未解析间接调用不展开。`boot_segments` 根占主导，因此“可达集比率”不等于“每条用例各自的覆盖率”。
4. **门 A 的判定是 index coverage.satisfied（覆盖达标），不是“卡里出现过真机字样”。** 现有 3 张用例卡含个别真机条目（menu_ui 的菜单手顺、scene_art 的 14 档 ART 键、still_write 的 42 张 EXIF 链），但覆盖缺口仍在，故 0/10。
5. **未改动 t6–t10 原始产物。** 本轮只改 `coverage_scope.json`、`tools/map_coverage.py`、`coverage-report.json/.md`，并新增本报告。

## 2. P1.5 前后对比（真实数字）

| 指标 | Phase 1（t5 收尾） | Phase 1.5（本轮） | 变化原因 |
|---|---:|---:|---|
| 用例覆盖达标（门 A 口径） | 0/10 | 0/10 | 仍无 10/10 覆盖；3 卡含个别真机条目、5 卡含模拟条目 |
| 根入口（raw / 归一函数） | 43 / 34 | 51 / 42 | t8 追加 9 个模拟根（half_press 3、menu_ui 6） |
| 间接解析（10 用例可达，门槛） | 108/9,045（1.19%） | 109/9,054（1.20%） | 分母随根入口扩大；确定 64 + 有界 45 |
| 间接解析（可达，含 over_approx） | 316/9,045（3.49%） | 317/9,054（3.50%） | +over_approx 208 |
| 间接解析（全镜像） | 437/35,932（1.216%） | 437/35,932（1.22%） | 未变；含 over_approx 1,168（3.25%） |
| 决策面函数（可达） | 2/2,384（0.08%） | 2/2,387（0.08%） | 分母 +3 个可达含间接调用函数 |
| 决策面函数（全镜像） | 5/15,741 | 5/15,741（0.03%） | 未变 |
| 结构体严格双证 | 52/147（35.37%） | 52/147（35.37%） | 未变；文件级 121/147（82.31%） |
| 错误路径（门 B） | 7/14 已证、4/10 用例 | 7/14、4/10 | t7 新增“模拟已证”0 条 |
| 综合判定 | FAIL | FAIL | — |

> 说明：Phase 1 的 108/9,045 与 2/2,384 是 t5 报告中的数；本轮因 t8 根入口扩分母变为 109/9,054 与 2/2,387。分子 +1 是根入口扩大后多碰到 1 个已解析站点，不是解析率提升。

## 3. 本轮新并入的模拟证据（来源 / 场景 / 等级）

| 证据 | 来源产物 | 场景/方法 | 等级 | 关键数字 | 对门槛 |
|---|---|---|---|---|---|
| 动态间接目标 | `docs/map/emu-dynamic-calls.json`（t6） | om-emu E120 四场景：boot / live view / s1 拍摄 / 菜单 | 模拟 | 837 站 / 1,338 边 / 802 目标；4 场景；自证 190,795/190,796 一致（1 条 HLE stub 边界排除） | 0：只证明这些路径执行到的目标 |
| 动态可达站分型 | 同上（t6 §3b） | 836 个可达站重跑 `indirect_resolve` 分型 | 模拟 | 二级间接 692（82.78%）、确定 24、有界 9、上近似 21 ⇒ 确定 33（3.95%）、含上近似 54（6.46%） | 0：分母换成动态可达仍达不到 90% |
| 页执行覆盖 | 同上（t6 §7） | 158 个代码页的执行位图 | 模拟 | 82/158 页执行；0x6047/0x6048/0x6049 三页零指令 | 0：解释 O/Ctx/主循环为何不可达 |
| 门 B 模拟错误路径 | `docs/map/EMU-GATE-B.md`（t7） | 坏 FAT、拔插、无卡开机、无卡拍摄/回放/菜单、半按 | 模拟 | 新增已证 0；仅执行到入口 5、未执行 2、emu 不可达 1；mount 返回 0x0E08 | 0：门 B 仍 4/10 |
| half_press/menu_ui 根入口 | `docs/map/use-cases/EMU-ROOTS.md`（t8） | UI_IN 按键 push → 菜单链/半按回调 | 模拟 | menu_ui +6（0x60180655、0x602C90ED、0x602E2EB2、0x6092B10F、0x602F438D、0x602E3B97）；half_press +3（0x60180655、0x606A7B89、0x6090A6E6） | 0：门 A 要覆盖达标（真机） |
| 结构体字段观察 | `docs/map/ctx-emu-watch.md`（t9） | 四阶段 watchpoint/执行集对撞 | 模拟 | 69 条单侧字段 0 命中；303 个证据 PC 只执行 1 个；对照 settings 区 2,756 次/19 PC | 0：strict 52/147 不变 |
| 三模拟器矩阵 | `docs/map/EMULATOR-MATRIX.md`（t10） | libsim 定点实验、strict 可用性核查、om-emu 镜像比对 | 模拟/工具结论 | libsim 动态已证 HSL 0xBD4/+0xBD0 与 mode 表 0x60601CC4 布局；strict 缺镜像/引擎/sha 不匹配；om-emu 与主镜像同源 | 0：工具可信度，不是覆盖率 |

### 3.1 为什么这些证据不能折抵门槛（逐条）

- **动态 837 站不是全镜像可达集**：它只覆盖四条场景路径；静态热点前 15 函数 15/15 一次都没进入。把 837 当分母会把“没跑到”误当“不可解析”。
- **动态可达分型同样达不到 90%**：82.78% 是 C++ 虚调用二级间接，单点静态不可定值；换分母只是把 3.25% 抬到 3.95%（含上近似 6.46%），离 90% 仍差一个数量级。
- **门 B 只到入口**：坏卡/无卡/回放/菜单都没进入固件错误处理，`get_media_status` 走的是 0/1 正常分支；只读卡/写保护模拟器没有模型；拍摄是 HLE，写失败不可达。
- **结构体 0 命中**：69 条单侧字段的读写 PC 几乎都在未执行的三页；模拟器里没有帧作业 O 实例，无法挂 watchpoint。
- **门 A 要的是 10 条用例各自的覆盖达标**：单条真机事实（菜单手顺、ART 键、EXIF 链）有用，但填不满各卡的 missing 列表。

## 4. 门 A / B / C 现状

| 门 | 结果 | 依据 |
|---|---|---|
| A 10/10 用例覆盖达标 | ❌ | 0/10 coverage.satisfied；根入口 10/10 已定位（含模拟），但覆盖缺口未填 |
| B 错误路径真检查 | ❌ | 7/14 已证且处理合格；缺 half_press, still_write, playback, menu_ui, usb_ptp_file_access, mount_fs |
| C 无未解决 blocker | ✅ | blockers=0 |

门 B 的 14 条里未过的 7 条：

- `boot.seg_load_fail_print`（boot_segments）：static_proven；handling=report_only not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']
- `mount_fs.no_card_path`（mount_fs）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 文档中无失败路径证据：grep 无卡/坏卡/写保护/错误码 仅命中无关笔记；t2 用例卡把该失败路径明确列为 unknown。t7 模拟：无卡开机会被 lab StorageError 拦截，固件路径不可观察；坏 FAT 重插观察到 mount 返回 0x0E08，但随后自动格式化是 lab 策略，固件失败处理仍未证。
- `still_write.write_fail_path`（still_write）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 文档中无失败路径证据；t2 用例卡 unknowns 明确列“写失败/卡满/写保护的错误路径”。t7 模拟：无卡拍摄没有 fopen/fwrite，卡写不变；写失败/只读卡无模型，不可达。
- `playback.decode_fail`（playback）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡只到入口，没有解码失败分支的证据。t7 模拟：无卡 PLAY 只到 GUI 0x0605，无解码失败路径。
- `menu_ui.menu_event_root`（menu_ui）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 菜单事件入口已由 t8 模拟定位（0x60180655→0x602C90ED→0x602E2EB2→0x6092B10F），但仅模拟、且失败/错误路径未证；模拟根不计入门槛。
- `usb_ptp.ptp_error`（usb_ptp_file_access）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; t2 卡标 unverified：PTP 文件入口静态已证，端到端与错误路径均未证。t7：模拟器无 USB/PTP 设备模型，emu 不可达。
- `half_press.af_fail`（half_press）：unverified；status=unverified; no machine-checkable steps; handling=unverified not in ['dead_loop', 'fallback', 'retry_then_callback', 'returns_error_code']; 根入口仅有模拟（0x60180655 UI_IN、0x606A7B89 HLE、0x6090A6E6 回调），硬件 AE/AF 入口未定；失败路径未证。

> 注：`boot.seg_load_fail_print` 虽然机检通过，但处理方式是 `report_only`（只打印不处理），按门 B 定义不算通过——这正是门 B 从“卡存在性”改成“真实错误路径”的地方。

## 5. 仍未达标项（按严重度）

1. **门 A 0/10**：没有任何一条用例达到“覆盖达标”。half_press 的硬件 AE/AF 入口未定；usb_ptp 端到端未证；mount_fs 失败路径未知；playback/menu_ui 的消费点未闭合。
2. **门 B 7/14**：mount_fs 无卡/坏卡、still_write 写失败/卡满/写保护、playback 解码失败、menu_ui 事件入口、usb_ptp 错误路径、half_press AF 失败——六条用例没有已证错误路径。
3. **间接解析 1.20%（可达）/1.22%（全镜像）**：离 90% 差两个数量级；静态方法上限约 3.25%，要再上去只能动态插桩或收缩到真正可达的决策面。
4. **决策面 2/2,387**：卡里只覆盖 37 个地址/若干入口，决策面清单本身还没建全。
5. **结构体严格 52/147**：69 条单侧字段的缺失侧仍未补；本轮模拟 0 命中，只能回静态找 PC 或扩展模拟器原生 ISP/CPU2。
6. **分母口径**：当前用 10 用例并集（boot 主导）。并集比率对单条用例不公平，也无法回答“拍照这条链覆盖多少”。

## 6. Phase 2 任务清单（按优先级）

**P0 — 补门 A（真机证据，唯一能把 A 从 0 抬起来的路径）**

1. 定义 10 条用例的“最小真机取证包”：每条用例需要的界面状态、返回码/日志、存储副作用、可复现步骤；先做 boot_segments / live_view / full_press / scene_art 四条已有静态链的。
2. 真机执行并落证据卡（等级“真机”），逐条填 `coverage.missing`；目标 10/10 达标，而不是“有真机字样”。
3. half_press：真机 AF/AE 行为 + 半按失败（低照度/遮挡）路径；这是模拟器给不了的。

**P1 — 补门 B（错误路径）**

4. 静态优先：在 fileif 挂载/格式化、fwrite/fclose 返回值、playback 解码返回处找失败分支，写成机器可检步骤（像现有 14 条那样带 pc/bytes/分支目标）。目标新增 ≥3 条 `static_proven`（mount_fs、still_write、playback 各 1）。
5. 真机补剩余：无卡/坏卡/写保护、卡满、写失败、USB 断开、AF 失败；每条记录返回码、错误分支 PC、重试/回退/死循环。
6. 门 B 判定维持“已证 + 机检 + 处理合格”，`report_only` 不计通过。

**P1 — 缩分母 / 分用例报告**

7. 把并集可达改成“每条用例自己的可达集”，同时保留并集；报告里给出 10 行 per-use-case 覆盖率，避免 boot 掩盖其他用例。
8. 明确“可达”的下界属性：未解析间接边不展开；对决策面/间接解析分别给“上界（全镜像）”和“下界（可达）”。

**P2 — 补决策面 / 根入口**

9. 从 callgraph 生成决策面函数清单（含 `calls (An)`/`jmp (An)` 的函数），与 10 用例根做交集，产出 top-50 热点；用例卡覆盖从 2 个函数提到 ≥25 个。
10. 根入口收口：half_press 硬件 AE/AF、menu.task 启动条件、usb_ptp 端到端、mount_fs 失败路径；能静态证的写清 PC，不能的写明“需真机/需扩展 HLE”。

**P2 — 工具与证据纪律**

11. 保持 `coverage-report.json` schema 3 与 `--gate` 退出码语义；每次改动重跑四条命令并核对 sha256。
12. 模拟证据只进 `simulator_evidence`，永不写进门槛分子；报告里“模拟/真机”分栏。

## 7. P2 首轮验收标准（不刷机、不构建固件）

首轮只做静态与模拟器侧，允许“门 A/B 仍 FAIL”，但必须满足：

1. **命令全绿**：`python tools/map_coverage.py`、`python tools/map_coverage.py --gate`（按预期返回 1）、`python tools/map_schema.py --check docs/map/map-cards --strict`、`python tools/data_classify.py` 均可跑；report JSON 可解析、schema 3、phase=phase2。
2. **门 B 新增 ≥3 条 `static_proven` 错误路径**（mount_fs 挂载失败、still_write 写失败、playback 解码失败各 ≥1），每条带 pc/bytes/分支目标并能被 `_verify_paths` 机检通过。
3. **结构体**：69 条单侧字段中 ≥12 条补齐读侧 PC（或给出“全镜像无命中”的证据与不可达理由），strict 从 52 提到 ≥64；不得把单侧改标双证。
4. **决策面**：产出 2,387 个可达函数的清单与 top-50 热点，用例卡覆盖函数 ≥25 个（现 2 个）。
5. **根入口**：half_press / menu_ui / usb_ptp / mount_fs 各至少 1 条“静态已证入口”或明确的“不可静态定”结论；index root_status 与证据一致。
6. **诚实性**：报告中模拟证据与真机证据分栏；门 A 若仍 0/10 就写 0/10；不得用模拟命中冒充真机，不得改 t6–t10 原始产物。
7. **只读约束**：固件镜像 mtime/哈希不变；不构建、不刷机、不推送；新增产物限于 `docs/map/` 与 `tools/`。

## 8. 复现与输入

```bash
python tools/map_coverage.py --md docs/map/coverage-report.md
python tools/map_coverage.py --gate   # 门未过，返回 1
python tools/map_schema.py --check docs/map/map-cards --strict
python tools/data_classify.py --json /tmp/dc.json --md /tmp/dc.md   # 复核表边界时用临时输出，避免改写既有产物
```

关键输入 sha256（完整列表见 `docs/map/coverage-report.json` 的 `inputs`）：

| 输入 | sha256 前 16 位 |
|---|---|
| `docs/map/coverage_scope.json` | `4b5fbf3311cc6386…` |
| `docs/map/functions-index.json` | `1142c840425d7b96…` |
| `docs/map/indirect-calls.json` | `ab853303a737a0a8…` |
| `docs/map/ctx-schema.json` | `898e5831eda17fc3…` |
| `docs/map/segments.json` | `213ab69ec445e771…` |
| `docs/map/use-cases/index.json` | `08aa9fd780228092…` |
| `.tmp/callgraph.json` | `2682e377f0948492…` |
| `analysis/00_0100_40300020.decoded.bin` | `309682c05a96d307…` |

## 9. 风险与诚实声明

- 本报告没有把任何模拟结果写成真机；t6–t10 的原始产物未被修改，模拟结论以“信息性”并入，不改变门 A/B 判定。
- 可达集是下界，因此 1.20% 不是“解析率上限”；全镜像 1.22% 也不是“固件真实解析率”，只是当前静态方法的确定/有界目标比例。
- 决策面 2/2,387 的分母包含所有含间接调用的可达函数；分子受用例卡覆盖范围限制，不能读成“固件只有 2 个决策函数”。
- 门 B 的 `report_only` 判定（只打印不处理）是刻意从严：门 B 要的是失败路径被处理，不是“有分支”。

## 10. 变更文件

- `docs/map/coverage_scope.json`（v3，新增 `simulator_evidence`，phase=phase1b）
- `tools/map_coverage.py`（并入 use-case index 证据、模拟证据块、门 A 口径说明）
- `docs/map/coverage-report.json`（schema 3，phase=phase1b）
- `docs/map/coverage-report.md`（Phase 1.5 仪表盘 + 模拟证据段）
- `docs/map/PHASE1B-REPORT.md`（本报告）
