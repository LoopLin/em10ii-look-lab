# P3 最终报告（Phase 2B / P3 收口）

> 日期：2026-11-22 · 范围：t22–t30 · 结论：**门 A 0/10 → BLOCKED，门 B 10/14 → FAIL**
> 本报告合并 `P2B-REPORT.md`（t27）、`P3-CONSISTENCY`（t28）、`P3-TABLES.md`（t29）、`P3-USE-CASES.md`（t30）；数字以本次重跑（`tools/map_coverage.py`，2026-11-22 23:59 快照）为准。

## 0. 结论（先读这段）

- **Phase 2B / P3 执行完成**：一致性对账、表边界收口、十条用例最终状态都已落盘。
- **门 A 0/10，BLOCKED**：10/10 根入口已定位，但 10 张卡的 `coverage.satisfied` 全为 `false`；缺的是只能真机观测的一环，模拟/静态都不能折抵。
- **门 B 10/14（7/10 用例），FAIL**：仍缺 `boot.seg_load_fail_print`（`report_only`，fail-open）、`menu_ui.menu_event_root`、`usb_ptp.ptp_error`、`half_press.af_fail`。
- **门 C PASS**（blockers=0）；四项阈值（1.0 / 0.8 / 0.9 / 0.8）全部未达；总判定 **FAIL**。
- 本轮没有把“根入口定位”写成“用例已证”，没有把模拟命中写成 `static_proven`，没有把 `report_only` 算作门 B 通过。

## 1. 做了什么（P2 → P2B → P3）

| 阶段 | 任务 | 结果 |
|---|---|---|
| P2 首轮 | t19 | 门 B +3（7/14 → 10/14、7/10 用例）、结构体严格 52 → 64/147、决策面 2,398 + top-50、10 卡 ≥25 函数 |
| P2B 门 B 收口 | t22 | 剩余 4 条逐条反汇编：boot 是 fail-open（`report_only`）、menu 失败只打印、usb PTP 创建返回值不检查、half_press 的 S1→AE/AF 链未闭合；**0 条升格** |
| P2B 类型恢复 | t23 | CtxR 是双缓冲快照（`+0x00 = *(O+0x3940)`、`+0x04 = *(O+0x614)`）；CtxR+0x00 / +0x04 升严格双侧，**strict 64 → 66/147**；18 条字段证否读侧；3 处串位订正 |
| P2B 三页实验 | t24 | `0x60470000/0x60480000/0x60490000` 在 om-emu E120 零执行（6 场景 / 112,491,755 条指令）；原因=缺 SCPU/M4 响应模型，不是页面代码 |
| P2B L2 审计 | t25 | 九站 × 九字段 81 格：31✅ / 20◐ / 30✗，无一站齐全；站 2/8 整站空白 |
| P2B 门 A 阻塞 | t26 | 10 用例阻塞矩阵 + 30–45 分钟真机取证包；门 A 仍 0/10 |
| P2B 集成 | t27 | `docs/map/P2B-REPORT.md`；四命令重跑一致（0/10、10/14、109/9,079、66/147） |
| P3 一致性 | t28 | decision-surface 与 coverage-report / use-cases / ctx-schema 逐项对账：**17 项 + 10/10 用例全部 MATCH**，mismatches 0；5 处非阻塞差异已标注 |
| P3 表边界 | t29 | 三处订正落盘 + 补登 2 张表：stock **21 张 / 55,100 B / 25-25 PASS**，补丁覆盖区 2 段 / 88 B |
| P3 用例收口 | t30 | 十条用例最终状态；10/10 根已定位、门 A 仍 **0/10**；`index.gate_a.satisfied_count=0` |

## 2. 最终数字（2026-11-22 23:59 重跑）

| 指标 | 当前值 | 门槛 | 判定 |
|---|---|---|---|
| 用例覆盖（门 A） | **0/10**；`coverage.satisfied` 全 false；`gate_a.satisfied_count=0` | 1.0 | ❌ FAIL / **BLOCKED** |
| 错误路径（门 B） | **10/14** 过门（7/10 用例）；11 条 `static_proven` 状态中 boot 为 `report_only`，3 条 `unverified` | 14/14 | ❌ FAIL |
| 决策面函数（可达） | **2/2,398 = 0.08%**（全镜像 5/15,741） | 0.8 | ❌ FAIL |
| 间接调用（可达） | **109/9,079 = 1.20%**（64 deterministic + 45 bounded；over 208；含 over 317 = 3.49%） | 0.9 | ❌ FAIL |
| 间接调用（全镜像） | **437/35,932 = 1.22%**（含 over 1,168 = 3.25%；真实起点 8 = 0.02%） | — | 信息 |
| 结构体严格双侧 | **66/147 = 44.9%**（文件级 121/147 = 82.3% 仅信息；单侧 55、未证 7、推断 19、冲突 8） | 0.8 | ❌ FAIL |
| 表/数据边界 | stock **21 张 / 55,100 B / 25-25 PASS**；补丁覆盖区 **2 段 / 88 B**（不计入 stock） | — | ✅ 收口 |
| L2 九站 × 九字段 | **31 ✅ / 20 ◐ / 30 ✗**；站 6 最好 8✅1◐；站 2/8 空白 | — | 未完成 |
| 三页执行 | 838 函数 / 53 站点 / 1,974 callsite；om-emu **0 执行**（模拟） | — | 模型缺口 |
| 根入口 | 65 地址 → **54 函数**；可达函数 **7,131**；10/10 用例有根 | — | ✅ 定位 |

## 3. 现在能做什么

1. **静态定位到字节级**：任意已知调用点、表、字段、错误分支都能给出 PC + 字节 + 分支目标；门 B 的 14 条路径可由 `tools/map_coverage.py::_verify_paths` 逐条重解（当前 10 条过门）。
2. **libsim 定点实验**：指定 PC/寄存器/内存跑单条路径或单张表，读回寄存器/内存（HSL mask、mode 表布局就是这么证的）。
3. **om-emu 整机实验（模拟）**：开机/LV/半按/菜单/回放/挂载跑通，记录执行覆盖（158 个代码页中 82 页执行）、UI 事件根入口、动态间接目标；三页除外。
4. **离线改表 / 改调用 / 构建候选包**：既有 `patch_check`、`check_stub_region`、`libsim`、`second_verify`、`verify_caps` 五门 + 能力回归；本轮未构建、未刷机。
5. **表边界收口**：21 张 stock 表逐张可追溯到读取 PC 或字节边界；补丁覆盖区单列，不再把补丁布局混进 stock 表。

## 4. 现在不能做什么

1. **不能仅凭模拟过门 A**：门 A 判的是每张卡的 `coverage.satisfied`（真机证据填满 missing）；根入口非空不算。
2. **不能把 90% 间接调用静态做出来**：78.14%（28,076/35,932）是 C++ 二级虚调用（`aX=*(obj); aX=*(disp+aX); calls (aX)`），静态上限约 3.25%；可达集上也只 1.20%。
3. **不能让三页执行**：om-emu 缺 SCPU（第二 CPU / M4）链接响应模型，函数在 `0x6007F104` 发 `0x20041001` 后 stall；这不是页面代码问题。
4. **不能对无卡/坏卡/写保护的固件行为下结论**：om-emu 只到 lab 层（`StorageError`），坏 FAT 后自动格式化是 lab 策略不是固件行为，写保护没有模型。
5. **不能把 HSL 标准档 / ART 12 区说成已打通**：stock HSL 真表全 0，三处补丁未构建、未真机；只有链路口径。
6. **不能把 A1/M1c 说成能用 SD 卡**：设计完成，未构建、未刷机。

## 5. 证据边界

| 等级 | 内容 | 是否计入门槛 |
|---|---|---|
| 静态 | 字节 + PC + 分支目标；`_verify_paths` 重解；11 条错误路径 `static_proven`（10 条 handling 合规） | 是（门 B/结构体/表） |
| 模拟 | om-emu E120（镜像 sha `309682c0…`）、libsim；t24 三页、t8 根入口、t7 错误路径分类 | **否**（仅信息性） |
| 真机 | 仅 3 张卡含个别真机条目（menu_ui 手顺、scene 14 个 ART 键、still_write 42 张 EXIF），不足以填满 missing；门 A 0/10 | 是（门 A 唯一来源） |

- 未改固件：`analysis/00_0100_40300020.decoded.bin` md5 `937ccf43473900830754effcd0832431`，mtime `2026-11-09 19:17:28`；未构建、未刷机、未推送。
- 历史报告是 dated 快照：`PHASE1-REPORT.md`（门 B 7/14、strict 52/147）、`P2-REPORT.md`（strict 64/147）保留原值，不回改；本报告给出收口值。

## 6. 仍未达标 / 阻塞项

- **门 A BLOCKED**：10/10 根已定位，但每卡缺“只能真机”的一环——boot 毫秒时刻、LV 寄存器实际值、S1→AE/AF 因果、单拍触发时序、写卡端到端、解码/坏文件兜底、菜单槽位→画质映射、PTP 端点、挂载完成时刻、Standard 2/3/4 键值。
- **门 B 4 条**：boot `report_only`（fail-open）、menu_ui（失败只打印）、usb_ptp（创建返回值不检查）、half_press（AE init 恒 0、S1→AF 未闭合）。
- **决策面 2/2,398（0.08%）** vs 80%；**间接 109/9,079（1.20%）** vs 90%；**结构体严格 66/147（44.9%）** vs 80%。
- **三页 0 执行**（SCPU 模型缺口）；**L2 30 个 ✗、20 个 ◐**，站 2/8 空白；**HSK 表语义已订正但无真机闭环**。

## 7. 下一步建议（按性价比排序）

1. **门 A（唯一能让 Phase 2 收口的路径）**：按 `GATE-A-BLOCKERS.md` §6 做一次 30–45 分钟真机取证；需用户明确授权，全程不刷机、不构建。
2. **补 om-emu 的 SCPU/M4 响应模型**（`lab.scpu_link` / `src/dev/scpu.mjs`）：让 `0x6047/48/49` 三页的 838 函数、53 个间接站点可执行；这是提升间接解析与决策面的最大杠杆。
3. **门 B 剩余 4 条**：静态先找 `fwrite` 调用者与 PTP 错误消费点；最终仍需真机错误注入（无卡/坏卡/写保护）。
4. **类型恢复**：55 条单侧字段继续找读侧；18 条已证否的字段可标注“本镜像无读侧”。
5. **L2 空白站（2/8）**：先找入口（黑电平/阴影/WB、锐化/降噪/局部对比），再谈表；不要用 EXIF 层材料冒充固件链。
6. **HSL 标准档**：先写 `build/HSL.model.json` 过 `MODEL_OK`，再构建候选包、跑五门，最后才谈真机（需授权）。

## 8. 复现

```bash
cd /g/em10fw
python tools/map_coverage.py --json /tmp/qa_t31/cov.json --md /tmp/qa_t31/cov.md   # exit 0
python tools/map_coverage.py --gate                                              # exit 1（预期）
python tools/data_classify.py --json /tmp/qa_t31/data-class.json --md /tmp/qa_t31/data-class.md  # exit 0；21 表/55,100 B/25-25
python tools/map_schema.py --check docs/map/map-cards --strict                   # exit 0；OK 3 card(s)
```

- 镜像：`analysis/00_0100_40300020.decoded.bin`，md5 `937ccf43473900830754effcd0832431`，base `0x60021020`。
- 环境：Windows + MSYS bash，Python 3.13；控制台 GBK，读 JSON 请显式 `encoding='utf-8'`。

## 9. 变更文件

- 新增：`docs/map/P3-REPORT.md`（本文件）。
- 同步：`docs/plans/ROADMAP-longterm.md`（完成标记与阶段状态）、桌面 `C:\Users\<user>\Desktop\EM10FW-进度.md`（同一次更新，WORK-LAW §11）。
- 未改：固件镜像、t22–t30 的原始产物、`tools/`、`docs/map/coverage-report.*`（本轮用临时输出核对，未重写）。
