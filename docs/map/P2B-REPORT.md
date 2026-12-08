# P2B 集成与 P2 收口报告

> 日期：2026-11-22 · 阶段：P2B · 结论：**FAIL**（门 A 0/10，门 B 10/14）
> 本报告只汇总本次重跑输出与 t22–t26 的产物；模拟证据只作信息性说明，**不折抵任何门槛**。

## 0. 结论

- 门 A（10/10 用例有真机/模拟证据）：**0/10，FAIL**。10/10 根入口已定位，但每条都卡在只能真机观测的环节（t26）。
- 门 B（14 条错误路径全部 static_proven 且 handling 合规）：**10/14，FAIL**；覆盖 **7/10** 用例，缺 half_press、menu_ui、usb_ptp_file_access。
- 门 C（无 blocker）：**PASS**（blockers=0）。
- 四阈值（用例 1.0 / 决策面 0.8 / 间接 0.9 / 结构体 0.8）全部未达；verdict **FAIL**。
- P2 → P2B 的实质变化只有一处数字提升：结构体严格双侧 **64 → 66/147**（t23 的 CtxR+0x00 / +0x04）。门 B 无新增（t22 四条全部不可静态判为错误处理，0 升格）；t24/t25/t26 是结论与阻塞矩阵，不改变分子。
- 证据分级纪律：t24 三页结论是**模拟**（信息性）；t8 根入口是**模拟**；真机证据为 **0**。本报告没有把模拟命中写成 static_proven，也没有把 boot 的 `report_only` 算作门 B 通过。

## 1. 口径

| 指标 | 分母 | Phase 2B 口径 |
|---|---|---|
| 用例覆盖（门 A） | 10 | 每用例需 `coverage.satisfied=true`（真机证据）；模拟不计 |
| 决策面函数 | 2,398 | 含 `calls (An)` / `jmp (An)` 且从 10 用例根入口可达的函数；全镜像 15,741 另列 |
| 间接调用 | 9,079 | 10 用例可达站点；全镜像 35,932 另列；resolved = deterministic + bounded，over_approx 另列 |
| 结构体双证 | 147 | **严格双侧**（写 PC + 读 PC）；文件级 121/147 只作信息 |
| 门 B 错误路径 | 14 | status=static_proven 且 handling ∈ {returns_error_code, retry_then_callback, fallback, dead_loop}；`report_only` / `unverified` 不计 |
| 阈值 | — | 1.0 / 0.8 / 0.9 / 0.8（未放宽） |

## 2. 本次重跑（命令与真实输出）

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| 1 | `python tools/map_coverage.py` | 0 | `use cases 0/10; decision 2/2398; indirect reachable 109/9079 (whole 437/35932); struct strict 66/147; error paths 10/14 proven` |
| 2 | `python tools/map_coverage.py --gate` | 1（预期） | `VERDICT FAIL (A=False B=False C=True)`；4 条 `GATE_B_FAIL`（boot report_only、menu_ui、usb_ptp、half_press） |
| 3 | `python tools/data_classify.py --json /tmp/qa_t27/data-class.json --md /tmp/qa_t27/data-class.md` | 0 | 1005 个非代码段 / 11,769,280 B；known 23 表 / 54,568 B / 0 unbounded；boundary 14 checks / 0 failed（输出落临时目录，未覆盖 `docs/map/data-classification.json`） |
| 4 | `python tools/map_schema.py --check docs/map/map-cards --strict` | 0 | `OK: 3 card(s), 0 error(s), 0 warning(s)` |

- 第 1 条重写了 `docs/map/coverage-report.json` 与 `.md`（schema `em10fw/coverage-report/3`，phase `phase2`）。其数字与文档一致：strict **66**（t23）、error paths **10/14**（t22 未改）、decision **2/2,398**、roots **65 → 54**、reachable **7,131**。
- 镜像 `analysis/00_0100_40300020.decoded.bin` md5 `937ccf43473900830754effcd0832431`，mtime `2026-11-09 19:17:28`，未改；未打补丁、未构建、未刷机、未推送。
- 说明：MSYS 下 `/tmp` 在 bash 与原生 Python 中解析不同，第 3 条实际落在 `C:\Users\<user>\AppData\Local\Temp\qa_t27\`；这只是路径差异，不影响数字。

## 3. P2 → P2B 对照

| 指标 | P2 收口（t19） | P2B 重跑（本次） | 变化 / 来源 |
|---|---|---|---|
| 门 A 用例达标 | 0/10 | 0/10 | 无；t26 只补阻塞矩阵，不加分子 |
| 门 B 路径 | 10/14（7/10 用例） | 10/14（7/10 用例） | t22 四条 0 升格 |
| 决策面（可达） | 2/2,398 | 2/2,398 | 无 |
| 间接调用（可达） | 109/9,079 | 109/9,079 | 无（t24 只做执行实验） |
| 间接调用（全镜像） | 437/35,932 | 437/35,932 | 无 |
| 结构体严格双侧 | 64/147 | **66/147** | +2：CtxR+0x00 rec_ptr、CtxR+0x04 parent（t23） |
| 结构体文件级 | 121/147 | 121/147 | 无 |
| 结构体单侧 | 57 | 55 | t23 两条升格后减少 |
| L2 九站 | — | 31✅ / 20◐ / 30✗ | t25 新增审计 |
| 三页执行 | — | 模拟：0 条指令 | t24 新增实验 |

## 4. 门 B：t22 四条收口（0 条升格）

| 路径 | 关键位置 / 字节 | 观察 | handling 判定 |
|---|---|---|---|
| `boot.seg_load_fail_print` | `0x60042182` call `0x60073B90`；`0x6004218B` cmp 0,d1；`0x6004218D` `C8 23` beq `0x600421B0`；失败 `0x6004218F` mov `0x60042AC8`（"UserSub_FlashReadErr:"）、`0x6004219D` mov `0x60042ADE`（"LoadNo:"） | 打印后落入 `0x600421B0` 继续读 `0xa1c1803c`：无 ret、无错误码、无重试 | **report_only**（fail-open），不计入门 B |
| `menu_ui.menu_event_root` | `0x6092D86C` call `0x606B37FF`；`0x6092D875` beq 成功；失败 `0x6092D87F` 打印 `0x60BC3745`（"Error. TaskCreateFail!."）后 ret `0x6092D890` | Start 失败打印 `0x60BC3782`（"!!ChangePriority Not Success!!"）；均无错误码 | 入口仍未闭合，unverified |
| `usb_ptp.ptp_error` | `0x6018DED3` call `0x6006BE17`（TSK_PTPCOM）；`0x6018DED5`/`0x6018DEEF` 同型 TSK_PTPACY | 两次任务创建之后**没有 cmp/分支**，返回值完全不检查 | 无错误分支可证，unverified |
| `half_press.af_fail` | `0x60E19DB5` call `0x60037DCB`、`0x60E19DC2` call `0x6006BE17`；AE init `0x6058C0B2` 写 `0x618A1D40` / `0x618A1D80` / `0x618A1DBA`（经 `0x47001D97`）后 `clr d0` / ret `0x6058C0E3` | 注册与初始化返回值均不检查；AE init 恒返回 0；S1→AE/AF 因果链仍未闭合 | 失败路径未证，unverified |

结果：`coverage_scope.json` **未改**。14 条要求中 11 条 `status=static_proven`（其中 boot 一条 handling=`report_only`，故过门 10 条）、3 条 `unverified`；门 B 仍是 10/14、7/10 用例。逐条证据见 `docs/map/P2B-ERROR-PATHS.md`。

## 5. t23 类型恢复：唯一数字提升

- **CtxR 是双缓冲快照**：`+0x00 = *(O+0x3940)`（CtxB 记录）；`+0x04 = *(O+0x614)`（第二种请求记录）。两者不同型：记录 `+0x10` 分别是 4 字节指针 / 1 字节类型标签；记录 `+0x1C` 分别是 u16 变体 / u16 高字节=类型号。
- 升格两条严格双侧：
  - `CtxR+0x00 rec_ptr`：W `0x604837B5`（`74`）/ `0x604837BA`（`66`）；R `0x6047FD55` / `0x6047FD63` / `0x6047FD6E`（`f0 07`）。
  - `CtxR+0x04 parent`：W `0x604837BF`（`fa 20 14 06`）/ `0x604837C4`（`f8 32 04`）；R `0x6047FD48`（`f8 27 04`）、`0x604B5010`（`f0 06`）、`0x604B5079`（`f8 24 04`）。
- 严格双侧 **64 → 66/147（44.9%）**；单侧 **57 → 55**；证据分布 121 已证 / 19 推断 / 7 未证不变。
- **18 条字段证否读侧**：CtxR 指针全镜像只在 `0x604837B6` 与 `0x6048303D` 两处成形；两个消费者族 `0x6047FD3D` / `0x604B500E` 逐指令复核只读 `+0x00` / `+0x04`，因此 `+0x08`、`+0x0A`、`+0x0C`、`+0x0E`、`+0x12`、`+0x1C`、`+0x1D`、`+0x20..+0x2E` 在本镜像内无读侧。
- `CtxB+0x2D` / `+0x5F` 找到真实读点 `0x6047FEC6`（`f0 40`）/ `0x6047FECB`（`f0 42`），但宿主 `a2 = *(*(*(ctx+4)))` 未锚定到 CtxB，按纪律不升格。
- 顺手订正 3 处：`CtxR+0x102` / `+0x112` 写点实为 CtxB 色度读点；`CtxB+0x282` 写点 `0x604B9E61`；`CtxB+0x18/1A` 写点 `0x604B8B8E` 是函数序言。
- 产物：`docs/map/TYPE-RECOVERY.md`、`ctx-schema.md` §9、`ctx-schema.json` `meta.audit_p2b_2026_11_22`、`tools/p2b_type_recovery_patch.py`（幂等，`--write` 落盘）。

## 6. t24 三页执行结论（模拟，不计门槛）

- 三页 `0x60470000` / `0x60480000` / `0x60490000`（O ctor、CtxC/CtxR、主循环）在 om-emu E120 下**未执行**：6 个整机场景、合计 112,491,755 条指令 → 三页指令数 0、三页函数入口命中 0。
- 原因不是三页代码：19 次定点探测（12 个函数）能进入，但都在 `0x6007F104` 发出 SCPU 命令 `0x20041001` 后等第二 CPU（M4）无响应，跑到指令上限 `fault=7`；换入参不改变断点 ⇒ 缺 **SCPU 链接响应模型**（`lab.scpu_link` / `src/dev/scpu.mjs`）。帧可从函数自身 ret/retf 编码推出（`0x60482EF5` `[0xa0,0xc]`、`0x60480420` `[0xf0,0x8c]`）。
- 静态面：三页共 **838** 函数（209/371/258）、**53** 个间接站点（5/29/19）、**1,974** 条 callsite 进入（其中 558 条落在 t6 已执行页）、**23** 条 indirect entry；与 10 用例决策面交集仅 **1** 个函数 `0x604761F8`。
- 反例已排除：每场景记录到 3 条 callsite 执行但目标地址从未执行（`0x6046a78c→0x6047177c`、`0x608e4b24→0x6049b27d`、`0x6091017a→0x6049ac2e`），疑为 callgraph 从非指令边界解码的伪调用点，已建议 t2 复核；不作证据。
- 未把 HLE stub 当执行证据（`pc >= 0x8a000000` 单列不计）；未打补丁（`patched=null`）。
- 产物：`docs/map/UNEXECUTED-PAGES.md`、`emu-dynamic-calls.json` 的 `page_experiment`、`emu-dynamic-calls.md` §3c、`tools/emu_page_experiment.mjs`。

## 7. t25 L2 九站 × 九字段

- 81 格：**31 ✅ / 20 ◐ / 30 ✗**，无一站九项齐全。
- 站 6（HSL）最好 **8✅1◐**，唯一缺口是「打开后观感」无真机；站 3/4/5 各缺 2–4 格，缺的是选择器/槽位与真机的映射（地址齐全）；站 2（黑电平/阴影/WB）与站 8（后处理）**整站空白**（0 个固件 PC）；站 7 控制面齐但经验模型缺；站 1/9 无入口。
- 可指认证据：站 3 矩阵 m0 @`0x605ECECA` 18 B = `1301e5ff…`；站 4 tone 组表 rec0 五指针步进 `0x200`（池 64 槽 × 512 B，44 已用）；站 5 表 `0x605FFDC8` 8 行 × 12 dword、池首 `0x605D4829` rec0 65 B；站 6 mask 动态证实 `0x604B9854 movhu (3024,a0)` 与 `+0xBD0` 对表。
- 缺口 G1–G8 带入手点；3 条语义订正（`0x605DEEE0` 是 u16 递升序列；tone 池是 64 槽 × 0x200 B；`0x60601EC4` 起 64×8 表未登记），均不涉及 size。
- 产物：`docs/map/L2-STATIONS-AUDIT.md`。

## 8. t26 门 A 阻塞矩阵

- 判定：每条用例需 `real_minimum` 真机证据；10/10 根入口已定位，但 **0/10** 达标。
- 卡点：boot 时刻、LV 寄存器值、AE/AF 因果、单拍时序、写卡端到端、PTP 端点、挂载完成时刻、槽位→画质映射。
- 今天无授权可做：静态 S1–S8、模拟 E1–E4、只读核对；必须等授权：真机 30–45 分钟取证包（`GATE-A-BLOCKERS.md` §6），其中明确不刷机、不构建。
- 产物：`docs/map/GATE-A-BLOCKERS.md`；10 张 use-case 卡新增 `gate_a`（`satisfied=false`，`required_evidence=["真机"]`）；`index.json` `gate_a.satisfied_count=0/10`（revision 8）。

## 9. 仍未达标项（逐条，不粉饰）

1. **门 A 0/10**（阈值 10/10）：只能真机，模拟不计。
2. **门 B 10/14**（阈值 14/14）、**7/10 用例**：缺 boot 的 `report_only`、menu_ui、usb_ptp、half_press。
3. **决策面 2/2,398（0.08%）**，阈值 80%；全镜像 5/15,741。
4. **间接调用可达 109/9,079（1.20%）**，阈值 90%；全镜像 437/35,932（1.22%，含 over_approx 1,168 = 3.25%）。
5. **结构体严格双侧 66/147（44.9%）**，阈值 80%；单侧 55、未证 7、推断 19、冲突 8；文件级 121/147（82.3%）不计入门槛。
6. **三页未执行**（t24）：主循环/上下文构造页仍只能静态或真机；SCPU 模型缺口未补。
7. **L2 九站 30 个 ✗、20 个 ◐**，站 2/8 空白。

## 10. 复现

```bash
cd /g/em10fw
python tools/map_coverage.py                 # exit 0
python tools/map_coverage.py --gate          # exit 1（预期）
python tools/data_classify.py --json /tmp/qa_t27/data-class.json --md /tmp/qa_t27/data-class.md   # exit 0
python tools/map_schema.py --check docs/map/map-cards --strict   # exit 0
```

- 镜像：`analysis/00_0100_40300020.decoded.bin`，md5 `937ccf43473900830754effcd0832431`，base `0x60021020`。
- 环境：Windows + MSYS bash，Python 3.13；控制台默认 GBK，读取 JSON 请显式 `encoding='utf-8'`。
- 依赖产物：`docs/map/P2B-ERROR-PATHS.md`（t22）、`TYPE-RECOVERY.md`（t23）、`UNEXECUTED-PAGES.md`（t24）、`L2-STATIONS-AUDIT.md`（t25）、`GATE-A-BLOCKERS.md`（t26）。

## 11. 变更与证据边界

- 本次只新增 `docs/map/P2B-REPORT.md`；`tools/map_coverage.py` 的重跑重写了派生产物 `docs/map/coverage-report.json` / `.md`（schema 3，phase `phase2`），数字与 t22–t26 文档一致。
- t22–t26 的原始产物未被修改（mtime 23:19–23:50，早于本次 23:51 的重跑）。
- 证据边界：本报告中的“已证”= 静态字节级 + `_verify_paths` 机检；“模拟”= om-emu / libsim 观察，仅信息性；“真机”= 0。没有把模拟命中写成 static_proven，也没有把 `report_only` 算作门 B 通过。
