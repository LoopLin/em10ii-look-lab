# Phase 2 首轮集成验收报告（P2 Round 1）

日期：2026-11-22
任务：t19（P2 首轮集成验收与报告；`docs/map/P2-REPORT.md` 为同文别名）
范围：把 t14–t21 的静态产物接入统一覆盖率与验收；不刷机、不构建、不推送，未改 t6–t10 原始产物。

> **一句话结论：P2 首轮 7 条验收全部 PASS；Phase 2 门 A（0/10）与门 B（10/14、7/10 用例）仍未通过，dashboard verdict 仍是 FAIL。** 两者不矛盾：首轮验收的是“静态补证与集成是否按口径完成”，不是“Phase 2 出口门是否通过”。

## 0. 结论

| 项目 | 结果 |
| --- | --- |
| P2 首轮 7 条验收 | **PASS 7/7** |
| 门 A（10/10 用例覆盖达标） | **FAIL 0/10**（无真机） |
| 门 B（14 条错误路径、10 用例） | **FAIL**：10/14 proven、7/10 用例有已证路径 |
| 四项门槛（阈值未改 1.0/0.8/0.9/0.8） | 全部未达 |
| dashboard verdict | **FAIL**（A=False B=False C=True） |

## 1. 口径

- 门 A 只认 `docs/map/use-cases/index.json` 的 `coverage.satisfied`（真机证据）；模拟/静态证据不计。
- 门 B 只认 `static_proven` + `_verify_paths` 逐字节机检通过 + handling ∈ {returns_error_code, retry_then_callback, fallback, dead_loop}；`report_only`/`unverified` 不计。
- 结构体门槛用 strict double（写侧 PC + 读侧 PC 都锚定），单证不计；文件级 121/147 只作参考。
- 可达集是**下界**：只展开直接调用与已解析间接边（deterministic 64 + bounded 45），`unresolved`/`over_approx` 不展开。
- 模拟证据（om-emu/libsim）全部单列，不折抵任何门槛。

## 2. 命令与退出码（本机实跑）

| 命令 | 退出码 | 结果 |
| --- | --- | --- |
| `python tools/map_coverage.py` | 0 | 生成 `coverage-report.json`（57 KB 级）/`.md`；phase=phase2，schema=em10fw/coverage-report/3 |
| `python tools/map_coverage.py --gate` | **1**（预期） | `VERDICT FAIL (A=False B=False C=True)`；4 条 `GATE_B_FAIL` |
| `python tools/map_schema.py --check docs/map/map-cards --strict` | 0 | `OK: 3 card(s), 0 error(s), 0 warning(s)` |
| `python tools/data_classify.py` | 0 | 23 张表 / 54,568 B / 14 项边界复核 0 失败 |
| `python tools/indirect_resolve.py --check` | N/A | 该脚本没有 `--check`（只有 `--limit`），不存在可跑的 check 模式 |

实跑输出（`--gate` 首行）：

```text
use cases 0/10; decision 2/2398; indirect reachable 109/9079 (whole 437/35932); struct strict 64/147; error paths 10/14 proven
```

## 3. 最新数字（P1.5 → P2 首轮）

| 指标 | P1.5 | P2 首轮 | 说明 |
| --- | --- | --- | --- |
| 用例覆盖（门 A） | 0/10 | **0/10** | 无真机 |
| 根地址 → 根函数 | 51 → 42 | **65 → 54** | t17 四条根入口 + t20 scene 3 条 |
| 可达函数 | 7,092 | **7,131** | 下界 |
| 可达间接站点 | 109/9,054（1.20%） | **109/9,079（1.20%）** | 分子不变、分母扩大 |
| 全镜像间接 | 437/35,932（1.216%） | 437/35,932（1.216%） | 含 over_approx 1,168（3.25%） |
| 决策面函数（可达） | 2/2,387 | **2/2,398** | 分子口径见 §4.4 |
| 结构体 strict | 52/147（35.4%） | **64/147（43.5%）** | 文件级仍 121/147（82.3%） |
| 门 B 错误路径 | 7/14、4/10 用例 | **10/14、7/10 用例** | 新增 mount_fs/still_write/playback |
| 用例卡函数数 | 2 | **10 卡 ≥25（scene 26）** | 最小 full_press 25 |

决策面清单：`docs/map/decision-surface.json`（schema `em10fw/decision-surface/1`）含 **2,398** 个可达决策面函数 + **top-50**；`cross_check.match=true`，与 `coverage-report.json` 的 54/7,131/2,398/9,079/109 完全一致。

## 4. 七条验收逐条

### ① 命令全绿、report 可解析、schema 3、phase=phase2 — **PASS**

- map_coverage 0；`--gate` 1（预期，门未过）；map_schema 0；data_classify 0。`indirect_resolve.py` 无 `--check`，不适用。
- `coverage-report.json` JSON 可解析，`schema=em10fw/coverage-report/3`，`phase=phase2`（`coverage_scope.json` 已加 `phase2_round1` 元数据并把 `phase` 置为 `phase2`；`map_coverage.py` 只把 phase 改为读 scope、把结论里写死的 7/14、4/10 改为计算值，门槛/分母未动）。

### ② 门 B 新增 ≥3 条 static_proven — **PASS**

- `mount_fs.mount_fail_path`：0x6056539A `bne` → 记录 0x9417 → 0x60564824 `mov 0xFF`。
- `still_write.close_fail_path`：0x60564878 `bne` → 记录 fileif.c:0x4AD → 0x605648AA `mov 0xFF`。
- `playback.albm_init_fail_path`：0x60580274 `bne` → `[ALBM][INIT]error end`、状态置 2 → 返回 d2。
- 三条均带 pc/bytes/分支目标，`_verify_paths` 全部重解通过（无 GATE_B_FAIL 行）；详见 `docs/map/P2-ERROR-PATHS.md`。

### ③ 结构体 69 条中 ≥12 条补读侧（或不可达证据），strict ≥64 — **PASS**

- 12 条升为严格双侧：Settings +0x120/+0x126/+0x134/+0x136/+0x138/+0x13C/+0x140/+0x142/+0x14A/+0x14B/+0x14C，CtxC +0x427。
- 2 条只补写侧（CtxC+0x42B/+0x42E）；6 个 offset 给出全镜像 0 命中/不可达证据（CtxA+0x1224/+0x122C、O+0x37A8、model+0x17A8 等）。
- strict 52→**64/147（43.5%）**，single_side 57，未证 7、推断 19、冲突 8；证据分布 121/19/7 未变。详见 `docs/map/P2-STRUCT-READ.md`。

### ④ 决策面 2,387 清单 + top-50、用例覆盖 ≥25 函数 — **PASS**

- 实际清单为 **2,398**（t20 scene 8→26 后从 2,387 增长），含 top-50；`decision-surface.json` 729 KB。
- 10 张用例卡函数数：30/30/30/25/30/30/30/30/30/26，全部 ≥25。
- **口径解释**：`card_coverage` 仍是 **2/2,398**，因为该分子只认 `docs/map/map-cards` 的 `functions[].entry`/`addresses`（preview-fork 0x6046AAB6、fileif-task-context 0x60570DC0），**不读** `docs/map/use-cases` 的函数清单；用例卡里的 26 个 scene 函数是“用例覆盖证据”，不是 dashboard 决策面分子。不能把这个 2 读成“地图只覆盖 2 个函数”。

### ⑤ 四条根入口各 ≥1 静态已证或明确“不可静态定” — **PASS（half_press 为明确未定）**

| 用例 | 结论 | 证据 |
| --- | --- | --- |
| mount_fs | 静态已证入口 0x60EB8522；失败分支 0x60EB8545/0x60EB8577/0x60EB859D | 任务表项 0x6003A134；失败打印后仍落 mount_ok（fail-open） |
| menu_ui | 静态已证 GUI_TASK/menu.task：创建 0x6092D86C、启动 0x6092D8B7、入口 0x60934EEB | 仍缺 MENU 键→状态机消息路径、槽位→画质 |
| usb_ptp_file_access | 静态已证任务侧创建点 0x6018DECD/0x6018DEEF、任务表项 0x60E5837F/0x60E55060 | 端到端（USB 事件→PTP 命令→文件 API）未证 |
| half_press | **明确“root 未定”**：UI_IN 0x6017E21E、SERV_S1 注册 0x60E19DBC、AE 初始化 0x6058C0B2 已静态定位 | S1→AE/AF 因果链未闭合，需真机/扩展 HLE |

index `root_status` 与上述证据一致（含 t8 模拟根保留）。

### ⑥ 诚实性：模拟/真机分栏、不折抵门槛、门 A 0/10 如实写 — **PASS**

- 本报告 §5 分栏：静态、模拟、真机（真机为空）。
- 门 A 仍写 0/10；门 B 仍写 10/14、7/10；verdict 仍 FAIL。
- t6–t10 原始产物（`emu-dynamic-calls.*`、`indirect-calls.*`、`ctx-emu-watch.*`、`EMULATOR-MATRIX.md` 等）未改；模拟命中未写入任何 `static_proven`。

### ⑦ 只读约束：镜像不变、不构建/刷机/推送、产物限于 docs/map 与 tools — **PASS**

- `analysis/00_0100_40300020.decoded.bin`：md5 `937ccf43473900830754effcd0832431`，mtime `2026-11-09 19:17:28`（未变）。
- 无构建、无刷机、无 push（工作区不是 git 仓库）。
- 本轮新增/改动均落在 `docs/map/` 与 `tools/map_coverage.py`（phase 元数据修正）。

## 5. 证据分栏

| 证据 | 条目 | 是否计入门槛 |
| --- | --- | --- |
| **静态** | 门 B 10 条 `static_proven`；结构体 strict 64/147；决策面 2,398 清单；四条根入口静态定位；scene 3 条新根（t20） | 计入（静态口径） |
| **模拟** | om-emu 动态 837 站/1,338 边/802 目标（4 场景）；门 B 分类 5 仅执行到入口 / 2 未执行 / 1 不可达；half_press/menu_ui 模拟根；设置区正对照 1,350 命中/19 PC | **不计入**；仅信息性 |
| **真机** | 无 | 无（门 A 因此 0/10） |

## 6. 门 A/B 现状

- 门 A：0/10。9/10 卡已定位根入口（含模拟），但没有任何用例有真机 `coverage.satisfied`。
- 门 B：10/14 proven；仍有 4 条不通过：
  - `boot.seg_load_fail_print`：`report_only`（失败只打印、fail-open，不强行升格）；
  - `menu_ui.menu_event_root`：入口静态定位但错误路径未证；
  - `usb_ptp.ptp_error`：无 USB/PTP 设备模型，端到端未证；
  - `half_press.af_fail`：AE/AF 入口未闭合，失败路径未证。

## 7. 已知缺口（只记录，不派生任务）

1. 门 A 需要真机证据；模拟器无法替代。
2. usb_ptp 端到端链、half_press S1→AE/AF 因果链、menu_ui 菜单槽位→画质映射仍未闭合。
3. playback 只证到 ALBM 初始化/单帧调用失败；解码器本体（0x605814FB 内部）未展开。
4. still_write 纯 fwrite 失败走致命记录（`clr d0`），关闭层才返回 0xFF；写保护/卡满需真机验证。
5. `decision-surface.card_coverage=2/2,398` 只统计 map-cards，与用例卡函数清单是两套口径，不要混读。
6. `indirect_resolve.py` 无 `--check`；P2 验收第①条的“若存在”按不适用处理。

## 8. 复现

```bash
cd /g/em10fw
python tools/map_coverage.py            # exit 0, phase=phase2
python tools/map_coverage.py --gate     # exit 1（预期）, 4 条 GATE_B_FAIL
python tools/map_schema.py --check docs/map/map-cards --strict   # exit 0
python tools/data_classify.py           # exit 0
md5sum analysis/00_0100_40300020.decoded.bin
```

## 9. 改动文件

- `docs/map/P2-REPORT.md`（本文件；`docs/map/PHASE2-ROUND1-REPORT.md` 为同文别名）
- `docs/map/PHASE2-ROUND1-REPORT.md`
- `docs/map/coverage_scope.json`（新增 `phase2_round1` 元数据，`phase=phase2`；门槛/分母/路径定义未改）
- `docs/map/coverage-report.json`、`docs/map/coverage-report.md`（重跑生成，phase=phase2，schema 3）
- `tools/map_coverage.py`（仅元数据：phase 读 scope；结论中的 7/14、4/10 改为实时计算值；md 标题改 Phase 2 首轮）
