# P3 一致性收口：决策面 / 用例 / 覆盖率

> 任务 t28。基线 = `docs/map/P2B-REPORT.md`（t27）+ `docs/map/coverage-report.json`（2026-11-22T23:51:38）。
> 方法：**从输入重算** decision-surface（`tools/decision_surface.py` 的同一套函数），再与
> `coverage-report.json`、`use-cases/index.json`、`ctx-schema.json` 逐项对账；
> 不是把三份文件里的数字抄成一排。重算脚本 `.tmp/p3_check.py`，快照 `2026-11-22T23:54:57`。
> 只读：未改根、未改分母口径、未刷机、未构建。

## 1. 结论

- **三套数字在重算后全部 MATCH，0 项阻塞性不一致。** 根 65/54、可达 7,131、决策面 2,398、
  可达间接站点 9,079（确定/有界 109 = 64 + 45）、结构体 66/147（strict）——逐项见 §3。
- **仍然存在的 5 处差异都不是「数错了」**，而是口径或时间快照问题：历史报告里的旧分母
  （2,387 / 9,054 / 9,045）、间接调用的 class 与 exactness 两种计数、决策面分子只认 map-cards、
  证据等级统计与门 A 判定不是一回事、decision-surface 的输入指纹曾过期。逐条见 §4。
- **门判定不变**：`coverage-report.json` 仍是 `verdict: FAIL`（门 A 0/10、门 B 10/14、门 C 通过，
  四项阈值全部未达）。一致性收口不提升任何分子。
- CtxR 双缓冲链与 t24 三页结论已写入决策面注释（§5、§6），**没有扩根**：
  CtxR 整条链（构造、消费、CtxB 读点）都不在 10 用例可达集里，也不在决策面 2,398 里。

## 2. 最终数字表

以 `docs/map/coverage-report.json`（23:51）+ 本次重算（23:54:57）为准。三个来源并排列出，
"来源"列说明该行数字由谁给出、是否独立重算。

| # | 指标 | 数值 | 来源 | 独立重算 | 说明 |
|---|---|---:|---|---|---|
| 1 | 用例根地址 | 65 | `use-cases/index.json`（10 张卡 roots 求和） | ✅ | 10 条用例，根地址 4–11 个/条 |
| 2 | 根函数（enclosing 归属） | 54 | 重算 | ✅ | 11 个根地址落在已被别的根覆盖的函数里 |
| 3 | 可达函数（并集，下界） | 7,131 | 重算 | ✅ | 只展开 deterministic 64 + bounded 45 的间接边 |
| 4 | 决策面函数 | 2,398 | 重算 | ✅ | 可达 ∩ 含 `calls (An)`/`jmp (An)` 的函数 |
| 5 | 决策面 · 可达间接站点 | 9,079 | 重算 | ✅ | 全镜像 35,932 站点的 25.3% |
| 6 | ├ deterministic | 64 | `indirect-calls.json` | ✅ | |
| 7 | ├ bounded | 45 | 同上 | ✅ | 6+7 = resolved 109（1.2%） |
| 8 | └ over_approx | 208 | 同上 | ✅ | 含上近似 317（3.5%） |
| 9 | 全镜像站点 | 35,932 | `indirect-calls.json` | ✅ | 15,741 个函数含站点 |
| 10 | 全镜像 resolved | 437 | 同上 | ✅ | 248 deterministic + 189 bounded |
| 11 | 全镜像上近似合计 | 1,168 | 同上 | ✅ | 437 + 731 |
| 12 | 决策面覆盖分子 | 2 / 2,398 | `map-cards`（3 张实卡） | ✅ | 全镜像同口径 5 / 15,741 |
| 13 | 用例真机覆盖 | 0 / 10 | `coverage-report.json` | ✅ | 根已定位 10/10；门 A 需真机 |
| 14 | 错误路径 | 10 / 14 | `coverage-report.json` | ✅ | 门 B 未达；4 条按 t22 收口 |
| 15 | 结构体字段（文件级） | 121 / 147 | `ctx-schema.json` | ✅ | 82.3% |
| 16 | 结构体 strict 双侧 | 66 / 147 | `ctx-schema.json` | ✅ | 44.9%；单侧 55、未证 7、推断 19、冲突 8 |
| 17 | 门 A / B / C | false / false / true | `coverage-report.json` | — | `verdict: FAIL` |

## 3. 逐项核对（17 项 + 10 条用例）

重算方式：`sys.path.insert('tools')` → `import decision_surface`，用 `build_graph` /
`load_indirect` / `case_roots` / `reach_from` / `fn_stats` 重新算一遍，再与三份产物比对。
（`tools/decision_surface.py` 没有 `--out`，所以用 `.tmp/p3_check.py` 调用同一批函数，
不覆盖 `docs/map/decision-surface.json`；随后用工具本身重生成一次，仅刷新输入指纹。）

| # | 核对项 | 左 | 右 | 结果 |
|---|---|---:|---:|---|
| 1 | 根地址：重算 vs index 求和 | 65 | 65 | ✅ |
| 2 | 根函数：重算 vs coverage.reachability | 54 | 54 | ✅ |
| 3 | 可达函数：重算 vs coverage.reachability | 7,131 | 7,131 | ✅ |
| 4 | 决策面：重算 vs coverage.reachability.indirect_functions | 2,398 | 2,398 | ✅ |
| 5 | 决策面：重算 vs coverage.decision_functions.reachable.total | 2,398 | 2,398 | ✅ |
| 6 | 可达站点：重算 vs coverage.indirect_calls.reachable.sites | 9,079 | 9,079 | ✅ |
| 7 | resolved：重算 vs coverage | 109 | 109 | ✅ |
| 8 | deterministic：重算 vs coverage | 64 | 64 | ✅ |
| 9 | bounded：重算 vs coverage | 45 | 45 | ✅ |
| 10 | over_approx：重算 vs coverage | 208 | 208 | ✅ |
| 11 | 全镜像站点：decision-surface.totals vs coverage.whole | 35,932 | 35,932 | ✅ |
| 12 | 全镜像函数：decision-surface.totals vs coverage.whole | 15,741 | 15,741 | ✅ |
| 13 | 结构体字段：ctx-schema vs coverage | 147 | 147 | ✅ |
| 14 | strict 双侧：ctx-schema vs coverage | 66 | 66 | ✅ |
| 15 | 单侧：ctx-schema vs coverage | 55 | 55 | ✅ |
| 16 | 文件级已证：ctx-schema「静态已证」vs coverage.proven_file_level | 121 | 121 | ✅ |
| 17 | gate_a 分子：index.gate_a.satisfied_count vs coverage.use_cases.covered | 0 | 0 | ✅ |

用例级：10 条用例的 `root_addresses / root_functions / reachable_functions /
decision_functions / sites / resolved / deterministic / bounded / over_approx`
逐条与 `docs/map/decision-surface.json` 比对，**10/10 完全一致**；与 `coverage-report.json`
的 `use_cases.detail`（每条 5 项判定）也一致（`roots_located 10/10`）。

> 输入漂移测试：`decision_surface.py` 在 23:54:57 用当时的 index.json 重生成，`totals` 与
> 22:59 的产物**逐键相同**（`drift: {}`）。期间 `use-cases/index.json` 由用例 owner 改过两次
> （8,915 → 12,024 → 13,326 B，t26 加 gate_a、随后又改），但**根集合没变**，所以数字不动。

## 4. 仍不一致项与原因（5 条，均非阻塞）

### M1 历史报告里的旧分母 2,387 / 9,054 / 9,045（已被取代）

- **过期值（当时快照，未改写）**：`docs/map/PHASE1B-REPORT.md:31,37,84,124,155`（Phase 1B 口径：
  109/9,045 → 109/9,054、2/2,384 → 2/2,387、strict 52/147）、`docs/map/P2-ERROR-PATHS.md:69`
  （22:47 捕获的 `map_coverage` 输出：`decision 2/2387; indirect reachable 109/9054; struct strict 52/147`）。
- **不算过期（before 列）**：`docs/map/P2-REPORT.md:52,79` 与
  `docs/map/PHASE2-ROUND1-REPORT.md:52` 把 `2,387` 当 P2 的“before”，与 P2B 的 `2,398` 并列；
  `P2B-REPORT.md` 全文已是新值（2,398 / 9,079 / 66 / 109），无需改。
- 现状：决策面 **2,398**、可达站点 **9,079**、可达函数 **7,131**（旧值 2,387 / 9,054 / 7,092）。
- 原因：用例 owner 在 t20 之后扩了根 —— `menu_ui` 9→11、`usb_ptp_file_access` 5→9、
  `mount_fs` 6→8、`half_press` 3→6、`scene_art_color_switch` 4→7（其余 5 条不变）；
  根地址 51→65（+14）、根函数 42→54（+12）、可达函数 +39、决策面 +11、可达站点 +25。
- 处理：**不改写历史报告**（它们是当时快照）；P3 起以 2,398 / 9,079 为准，引用旧报告时以本节为准绳。
  `decision-surface.md` / `coverage-report.*` 已经是新值，无需改。

### M2 间接调用两种计数：class 246 vs exactness 248

- `indirect-calls.json.summary.by_class`：`deterministic 246`、`bounded 189`、`table_dispatch 2`；
  `by_exactness`：`deterministic 248`、`bounded 189`、`over_approx 731`、`none 34,764`。
- 原因：`resolved = exactness ∈ {deterministic, bounded}` = 248 + 189 = **437**；
  其中 2 个站点是已知派发表多目标（class=`table_dispatch`，exactness=`deterministic`）。
  两个分类轴正交，不是数字打架。任何"resolved"口径都应走 exactness。

### M3 决策面分子 2 只认 map-cards，不认用例卡

- `coverage-report.json.decision_functions.reachable.covered = 2`（`0x6046AAB6`、`0x60570DC0`，
  来自 `docs/map/map-cards/` 的 `functions[].entry` / `addresses`）。
- `use-cases/*.json` 里每张卡列的 25–30 个函数**不进入**这个分子（`tools/map_coverage.py` 第 45 行
  `CARDS="docs/map/map-cards"`）。所以"用例卡函数 ≥25"与"决策面覆盖 2/2,398"可以同时成立。
- 处理：`decision-surface.md §1` 与 `card_coverage.note` 已写明；本文件再记一次，避免被误读成矛盾。

### M4 证据等级统计（真机 3 / 模拟 5）≠ 门 A（0/10）

- `coverage-report.json.use_case_evidence.by_level = {真机: 3, 模拟: 5}`（10 张卡里 8 张有等级，
  2 张无）是**描述性**统计；门 A 要求 `coverage.satisfied` 且证据为真机，10 张卡全是 false。
- 原因：模拟证据按 `simulator_evidence.policy` 不计入任何门槛。两者不矛盾，只是统计对象不同。

### M5 decision-surface.json 的输入指纹曾过期（已修）

- 22:59 生成的 `inputs.fingerprints["docs/map/use-cases/index.json"]` 记录 8,915 B / md5 `366024f2…`；
  之后 index.json 被改成 12,024 B（23:21）、13,326 B（23:54）。数字虽未变，但指纹与文件对不上。
- 处理：已用 `python tools/decision_surface.py` 在 23:54:57 重生成，指纹刷新为 13,326 B /
  md5 `19f7230ebe5385dd8bc240cd530c791e`；`totals` 逐键与旧产物相同（drift 为空）。
- 若用例 owner 之后继续改 index.json，**需要再跑一次**该工具刷新指纹；本文件给出检查命令见 §7。

## 5. CtxR 双缓冲 → 决策面注释（t23 结论落到这里）

t23 把 CtxR 定成双缓冲快照：`+0x00 = *(O+0x3940)`（CtxB 记录）、`+0x04 = *(O+0x614)`（第二种
"请求记录"），两条记录不同型。把这条结论对到决策面上，得到的是一个**否定性**事实：

| CtxR 链上的点 | 所在函数 | 函数大小 | 在 10 用例可达集 | 在决策面 | 该函数间接站点 |
|---|---|---:|---|---|---:|
| 写 `CtxR+0x00` rec_ptr `0x604837B5` | `0x6048327A` | 1,508 B | ❌ | ❌ | 0 |
| 写 `CtxR+0x04` parent `0x604837BF` | `0x6048327A` | 1,508 B | ❌ | ❌ | 0 |
| CtxR 另一处成形 `0x6048303D` | `0x60483005` | 131 B | ❌ | ❌ | 0 |
| CtxR 消费者 `0x6047FD3D` | `0x6047F3FF` | 1,057 B | ❌ | ❌ | 0 |
| CtxR 消费者（族）`0x604B500E` | `0x604B500E` | 107 B | ❌ | ❌ | 0 |
| CtxB 读点 `0x6047FEC6` / `0x6047FECB` | `0x6047F3FF` | 1,057 B | ❌ | ❌ | 0 |

结论：**CtxR / CtxB 整条链不在 10 用例可达集里**（因此也不在 2,398 个决策面函数里）。
这不是工具遗漏——它和 t24 的独立结论吻合：CtxR 的构造与消费都在三页
（`0x60470000` / `0x60480000`），而三页在 6 个模拟场景里 0 指令。两套独立证据（静态可达 +
动态执行）指向同一处：**10 条用例的根还没有走到 context/管线初始化那一层**。

要不要因此扩根？**不扩**（t28 明令）。扩根属于用例 owner 的举证责任：需要先给出从 10 个根
到 `0x60483005` / `0x6048327A` / `0x6047F3FF` 的静态或动态路径证据。本文件只登记"现在没有"。

## 6. t24 三页结论 → 决策面注释

- 三页 `0x60470000/0x60480000/0x60490000` 共 **838** 个函数；其中**含间接站点的 46 个**，
  共 **53** 个站点（页内分布 5 / 29 / 19，与 t24 一致）。
- 这 46 个函数里，落到决策面的只有 **`0x604761F8`** 一个（也是三页函数里唯一可达的）；
  其余 45 个含站点的函数都不在可达集。⇒ "决策面 2,398"里三页只占 1 个，且这 1 个静态可达。
- 动态侧（t24，模拟）：6 场景 112,491,755 条指令，三页 **0 指令、0 函数入口**；定点探测 19 次
  全部停在 `0x6007F104` 的 SCPU 命令 `0x20041001`（缺 SCPU/M4 响应模型，fault=7）。
- 因此决策面注释必须写成：**三页在静态分母里（838 函数中的 1 个决策函数、53 个站点），但在
  动态可达性上为零**。任何"决策面 2,398 都可能在运行期被调到"的读法都是错的。

## 7. 复现与检查命令

```bash
python .tmp/p3_check.py                 # 重算 + 17 项对账 + 10 条用例比对（只读，输出 .tmp/p3_check.json）
python tools/decision_surface.py        # 重生成 decision-surface.json/.md（仅刷新指纹与时间戳）
python tools/map_coverage.py            # 重生成 coverage-report.json/.md（exit 0）
python tools/map_coverage.py --gate     # 期望 exit 1：门 A/B 未达（4 条 GATE_B_FAIL）
```

一致性断言（P3 收口后应恒成立）：

- `decision-surface.json.totals` 的 6 项 = `coverage-report.json` 对应项（root_functions /
  reachable_functions / indirect_functions / sites / resolved）。
- `ctx-schema.json.meta.counts` 的 fields / strict_double / single_side / by_evidence.静态已证
  = `coverage-report.json.struct_dual_evidence` 的 fields / strict_double / single_side /
  proven_file_level。
- `use-cases/index.json.gate_a.satisfied_count` = `coverage-report.json.use_cases.covered`。

## 8. 不能证明什么

- 本文件只做**数字一致**，不证明这些数字背后的判定是对的：可达集仍是下界——可达 9,079 个站点里
  只有 109 个确定/有界、208 个上近似，**8,762 个未解析站点不展开**；决策面分子仍受 map-cards
  覆盖范围限制（3 张实卡，覆盖 2 个决策函数：`0x6046AAB6` ← preview-fork、`0x60570DC0` ←
  fileif-task-context）。
- 门 A 0/10、门 B 10/14 是 t22/t26/t27 的结论，P3 没有推翻也没有提升；`verdict: FAIL` 保持。
- CtxR 与三页的"不在可达集"是**当前根集合**下的结论，不是"运行期不会执行"的证明；
  真机或扩根后可能改变。
- 模拟证据（t6/t24）只作信息性引用，不计入任何门槛。
