# 间接调用解析（Phase 1）

> 由 `python tools/indirect_calls.py --md docs/map/indirect-calls.md` 生成，不要手改。
> 扫描 `docs/map/segments.json` 的全部 `code_ranges`（29 段），只统计 `calls (An)` / `jmp (An)`。
> 每个报告出来的目标都回验过：必须落在某个 `code_ranges` 区间内。

## 1. 结论（先看这个）

| 口径 | 站点数 | 占全部间接站点 |
|---|---:|---:|
| Phase 0 报告值（含误判） | 613 | 1.71% |
| Phase 0 真正指向代码的站点 | 8 | 0.02% |
| Phase 1 确定/有界多目标集合 | 437 | 1.22% |
| Phase 1 上近似（索引未知的整表） | 731 | 2.03% |
| Phase 1 合计有目标集合 | 1168 | 3.25% |

- 分母 **35932** = 全镜像 `calls (An)` 34627 + `jmp (An)` 1305（29 个 code_range 线性扫描）。
- **Phase 0 的 613（1.7%）不是真实基线**：其中 605 个 kind=abs 的 “target” 是持有指针的**槽地址**（如 `0x6166b900`、`0x6166b904`、`0x6166b90c`），不是代码。用同一套启发式在全部 35,932 站点上复核（`tools/indirect_calls.py` 的 `BASELINE_RECHECK`）得到 imm 854 / abs 618，其中目标落在 `code_ranges` 内的**只有 8 个**（全部来自 imm），即真实 before ≈ 0.02%。
- Phase 1 结果：**确定或有界的目标集合 437 个站点（1.22%）**，另有 **731 个站点（2.03%）给出整表上近似**；两者合计 **1168（3.25%）**，共 11744 条不同目标边。
- **90% 是否达到：未达到** —— 全量分母下 1.22%（确定性口径），含上近似 3.25%。差距不是“还没写够代码”，而是 78% 的站点是二级间接（C++ 虚调用），对象指针即动态类型，单点静态不可定值 —— 见 §4 的机制与计数。
- 10 用例可达集分母（`coverage_scope.json` 的 `reachable_only: true`）需要 roots 文件；本任务期间 `docs/map/` 下没有可达集产物，因此这里报的是**全量分母**，可达口径的解析率待 t2 落地后重算（脚本已按站点留了 `function` 字段，拿到函数级可达集即可过滤重算）。

## 2. 方法（怎么算“解析”）

引擎在 `tools/indirect_resolve.py`，对每个站点做一次**后向符号走查**：

1. 从站点往前找目标寄存器的**最近定义**（不是最近一次出现）；
2. 走查遇**无条件跳转/返回**即停（其后的指令只能由分支目标进入，是另一个基本块，跨过去就不成立）；条件分支沿 fall-through 继续；
3. 遇 `call` 时看它声明的保存寄存器表：在表里 = 保留；不在表里且**被调函数体确实写**该寄存器 = 中断；被调体是直落叶子（≤24 条、无分支、无 call、只有一次返回且不写该寄存器）则视为保留（实测 0x6090b175 = `mov (104,a0),a0; retf` 这类访问器被 6,318 个站点直调，保存表为空但确实不碰 a2/a3）；
4. 定义解释成值域：常量 / 镜像内槽 / 结构体字段 / 索引字段 / 栈槽 / 入口参数 / 未知；
5. 目标解释：常量→代码地址；槽→读 u32；字段→追对象值后读 u32；索引→按守卫区间枚举全表；命中已知派发表→返回**全部 handler**（多目标）。

诚实性约束（写进代码，不靠自觉）：

- 目标集合为空时一律 `unresolved`，并在 `class` 里写明**为什么**，不猜；
- `exactness` 三档：`deterministic`（单目标/整表 handler）、`bounded`（索引区间来自代码守卫，可能偏宽）、`over_approx`（索引未知，给整表代码指针集合，保证包含真目标）；
- `summary.resolved` **只统计前两档**，上近似单列，避免把“可能是这 16 个之一”算成“解析成功”；
- 所有目标回验是否在 `code_ranges` 内（`bad_target` 会计数，本次 0）。

## 3. 站点分型（按目标来源）

| 类型 | 站点数 | 占比 | 含义 |
|---|---:|---:|---|
| `double_indirection` | 28076 | 78.14% | 二级间接：`*(disp + *(obj))`（C++ 虚调用形态） |
| `object_from_call` | 2572 | 7.16% | 目标 = 直接调用的返回值 |
| `block_boundary` | 1163 | 3.24% | 走查撞基本块边界 |
| `runtime_slot` | 1019 | 2.84% | 镜像外运行期槽 |
| `nonpointer_constant` | 868 | 2.42% | 常量基址但非对象 |
| `over_approx` | 731 | 2.03% | 整表上近似（索引未知） |
| `arithmetic_base` | 517 | 1.44% | 寄存器算术基址 |
| `stack_object` | 432 | 1.20% | 栈对象字段 |
| `deterministic` | 246 | 0.68% | 确定目标 |
| `bounded` | 189 | 0.53% | 有界索引区间 |
| `entry_argument` | 87 | 0.24% | 入口参数对象 |
| `other` | 12 | 0.03% | 其它 |
| `null_install` | 6 | 0.02% | 静态为 0、运行期安装 |
| `index_unknown` | 5 | 0.01% | 动态索引且表不可枚举 |
| `peripheral_register` | 4 | 0.01% | 片上外设寄存器 |
| `unknown_object_root` | 3 | 0.01% | 未归类的对象根 |
| `table_dispatch` | 2 | 0.01% | 已知派发表（多目标） |

按解析结果类型（`kind`）：

| kind | 站点数 | exactness |
|---|---:|---|
| `unresolved` | 34764 | none |
| `table_array_open` | 731 | over_approx |
| `static_field` | 222 | deterministic |
| `table_array` | 189 | bounded |
| `imm` | 16 | deterministic |
| `abs_slot` | 8 | deterministic |
| `table_dispatch` | 2 | deterministic |

## 4. 未解析硬点分类（“为什么解不了” + “什么能解开”）

| 硬点 | 站点数 | 占比 | 机制 | 解开的条件 |
|---|---:|---:|---|---|
| `double_indirection` | 28076 | 78.14% | `vptr = *(obj); slot = *(disp + vptr); calls (slot)` —— C++ 虚调用/二级间接。唯一未知是对象指针（动态类型），单点无法静态定值 | Phase 2：枚举数据区的 vtable（每个槽位的函数指针数组），再用构造函数里的 `mov <vtable>,(obj)` 传播动态类型；或按 10 用例动态插桩（本阶段禁止） |
| `object_from_call` | 2572 | 7.16% | 目标 = 某个直接调用的返回值（a0 兼作参数与返回值），调用体不是纯访问器 | 给被调函数建返回值摘要（字段偏移/常量），把 a0 返回值映射到调用者；需要跨过程摘要库 |
| `block_boundary` | 1163 | 3.24% | 后向线性走查撞到无条件跳转/返回：其后的指令只能由分支目标进入，跨过去不成立 | 做 CFG 前驱合并（按分支目标把多个基本块的状态取并），代价高、收益多为“未知” |
| `runtime_slot` | 1019 | 2.84% | 指针取自镜像外的槽（0x6166xxxx/0xa1xxxxxx 等运行期 SDRAM 副本）或镜像内空槽 | 需要运行期 SDRAM 快照（0x6166xxxx 段）或 boot 期初始化轨迹；静态不可达 |
| `nonpointer_constant` | 868 | 2.42% | 基址是常量但不是对象（小整数/片上外设/数据地址），字段读出来不是代码指针 | 核对是否反汇编错位；多数是数据地址/外设，属误判而非漏判 |
| `arithmetic_base` | 517 | 1.44% | 基址由寄存器算术得到（指针 + 动态值），既不是常量也不是已知对象 | 扩展算术建模（乘加/多寄存器运算），预计收益小 |
| `stack_object` | 432 | 1.20% | 基址是栈对象（形参结构体/临时对象），字段在运行期写入 | 追该函数的栈帧写入序列；参数结构体在调用者里组装，可做一层跨过程传播 |
| `entry_argument` | 87 | 0.24% | 基址直接就是函数入口参数（虚派发的典型入口） | 按调用点做一层实参传播（调用者传常量对象时可解） |
| `other` | 12 | 0.03% | 其它（融合指令/未建模助记符） | 个案排查 |
| `null_install` | 6 | 0.02% | 槽在静态镜像里是 0，运行期才安装 | 需要初始化代码的数据流（boot 期写槽） |
| `index_unknown` | 5 | 0.01% | 索引值动且表无法整表枚举 | 同上，需索引区间证明 |
| `peripheral_register` | 4 | 0.01% | 基址是片上外设寄存器（0x8FF0xxxx） | 硬件寄存器语义，静态不可解 |
| `unknown_object_root` | 3 | 0.01% | 对象根无法归类（少见的操作数形态） | 个案排查 |
| `table_dispatch` | 2 | 0.01% |  | — |

**判据**：`double_indirection` 的识别规则是“站点目标寄存器 = `mov (disp,Am),An`，且 Am 的最近定义（中间不隔分支/call）是 `mov (An2),Am` 或 `mov (0,An2),Am`”。槽位偏移分布（前 12）：+0x8（7455 站）、+0x4（2975 站）、+0xC（1953 站）、+0x3C（1616 站）、+0x10（790 站）、+0x1C（698 站）、+0x14（628 站）、+0x2C（519 站）、+0x18（408 站）、+0x34（406 站）、+0x20（333 站）、+0x28（332 站） —— 与 C++ 继承层次里 vtable 槽位一致（同一偏移对应“同一个虚函数在不同类里的实现”）。

→ 这条硬点不是“正则没写对”，而是**缺少动态类型信息**：一个虚调用站点在静态镜像里对应整个类层次在该槽位的所有实现。要它变成单边，只能：

1. 枚举数据区里的 vtable（每个是一段连续代码指针），
2. 用构造函数/初始化里的 `mov imm32,(disp,obj)` 把对象与 vtable 关联，做类型传播，
3. 或用 10 用例动态插桩（本阶段禁止：只读分析，不刷机）。

## 5. 已知表与边界证据

| 表 | 几何 | 边界 | 非空槽 | handler 去重 | 用途 |
|---|---|---|---:|---:|---|
| `0x60601C44` k 派发表 | 16 槽 × 8 B `{key,handler}` | 0x60601CC4 | 10 | 8 + default 0x604B8320 | 站点 0x604B8168 `jmp (a1)`，探测环 ⇒ 多目标 |
| `0x60601CC4` mode 派发表 | 32 槽 × 8 B `{key,handler}` | 0x60601DC4 | 21 | 10 | 站点 0x604B8D86 `jmp (a1)`，bucket=key&0x1F、探测 +8、回卷 |
| `0x60600920` group/tone 目录 | 21 组 × 0x20 B | 0x60600BC0 | 21 | — | 组内 8 个 u32 是**数据指针**（tone 表），不是代码；消费者是直调 `0x604B8049` |

边界证据：`0x60601C44` 的尾哨同时是 32 槽表的基址，两表连续；
k 表查找在 0x604B8159 `cmp 0x60601cc4,a0` + `bcs` 回卷，mode 表查找在 0x604B8D77 `cmp 0x60601dc4,a1` + `bcs` 回卷，与上表几何自洽。
这两处与 tables 组独立给出的结论一致（32×8、end=0x60601DC4、21 条非空、handler 0x604B8D88..0x604B8DA1 返回 0..4 类别下标）。

两个派发站点现在都解析成**多目标集合**（`table_dispatch`，exactness=`deterministic`）：目标 = 该表全部 handler 去重，而不是循环里恰好读到的那一个槽。

## 6. 热点未解析函数（前 20）

| 函数 | 站点数 | 未解析 | 主导硬点 |
|---|---:|---:|---|
| `0x607C3E43` | 399 | 399 | `double_indirection` |
| `0x607A383E` | 282 | 282 | `double_indirection` |
| `0x607A9BA1` | 167 | 167 | `double_indirection` |
| `0x608E2A55` | 126 | 126 | `double_indirection` |
| `0x606A7DFE` | 117 | 117 | `double_indirection` |
| `0x607AE599` | 95 | 95 | `double_indirection` |
| `0x607AB070` | 89 | 89 | `double_indirection` |
| `0x607AB7F5` | 79 | 79 | `double_indirection` |
| `0x608CBBB3` | 78 | 78 | `double_indirection` |
| `0x608FE829` | 78 | 78 | `double_indirection` |
| `0x608A8F94` | 72 | 72 | `double_indirection` |
| `0x608AFB77` | 70 | 70 | `double_indirection` |
| `0x608112E0` | 66 | 66 | `double_indirection` |
| `0x607AC9B2` | 62 | 62 | `double_indirection` |
| `0x607AD358` | 61 | 61 | `double_indirection` |
| `0x607AAC22` | 60 | 60 | `double_indirection` |
| `0x607AC252` | 59 | 59 | `double_indirection` |
| `0x607AF736` | 58 | 58 | `double_indirection` |
| `0x607ABDCC` | 57 | 57 | `double_indirection` |
| `0x607B3F63` | 56 | 56 | `double_indirection` |

完整 `by_function` 在 JSON 的 `summary.by_function`。

## 7. 已解析站点（按类型取样）

| PC | 指令 | 目标 | kind | exactness | 依据 |
|---|---|---|---|---|---|
| `0x600210F7` | jmp (a0) | `0x60021114` | imm | deterministic | register holds code address 0x60021114 |
| `0x60022BCD` | calls (a0) | `0x60022BEC` +3 | table_array | bounded | 16 entries at 0x601151A4+0..15 -> 4 distinct code targets |
| `0x60027016` | jmp (a0) | `0x6002706B` | imm | deterministic | register holds code address 0x6002706B |
| `0x600274D2` | jmp (a0) | `0x600274D4` | imm | deterministic | register holds code address 0x600274D4 |
| `0x6003000E` | jmp (a0) | `0x6006D990` | imm | deterministic | register holds code address 0x6006D990 |
| `0x6006DAA9` | calls (a0) | `0x6101031F` | static_field | deterministic | field +0 of static object 0x610F1E48 -> 0x6101031F |
| `0x6006E93F` | jmp (a0) | `0x6006E950` | static_field | deterministic | field +4 of static object 0x6009C7A0 -> 0x6006E950 |
| `0x60077475` | calls (a1) | `0x6007771E` | static_field | deterministic | field +4 of static object 0x60112C58 -> 0x6007771E |
| `0x6007BA53` | jmp (a0) | `0x6007BA6B` | static_field | deterministic | field +4 of static object 0x60113620 -> 0x6007BA6B |
| `0x6008575F` | calls (a0) | `0x60022BD2` | table_array | bounded | 1 entries at 0x60115154+0..0 -> 1 distinct code targets |
| `0x60085780` | calls (a0) | `0x60085DA7` +3 | table_array | bounded | 16 entries at 0x60115174+0..15 -> 4 distinct code targets |
| `0x6008579B` | calls (a0) | `0x60085DAA` +3 | table_array | bounded | 16 entries at 0x60115184+0..15 -> 4 distinct code targets |
| `0x600857B6` | calls (a1) | `0x60085DAD` +3 | table_array | bounded | 16 entries at 0x60115194+0..15 -> 4 distinct code targets |
| `0x600857D1` | calls (a1) | `0x60085EC2` +3 | table_array | bounded | 16 entries at 0x601151B4+0..15 -> 4 distinct code targets |
| `0x60131606` | jmp (a2) | `0x6013163D` | static_field | deterministic | field +4 of static object 0x6018E694 -> 0x6013163D |
| `0x601467E7` | jmp (a0) | `0x601467ED` | static_field | deterministic | field +4 of static object 0x60193920 -> 0x601467ED |
| `0x6017309F` | calls (a0) | `0x6007F684` | imm | deterministic | register holds code address 0x6007F684 |
| `0x601730B6` | calls (a0) | `0x6007F684` | imm | deterministic | register holds code address 0x6007F684 |
| `0x604B8168` | jmp (a1) | `0x604B816A` +8 | table_dispatch | deterministic | k_dispatch: 16 slots, 9 distinct handlers |
| `0x604B8D86` | jmp (a1) | `0x604B8D88` +9 | table_dispatch | deterministic | mode_dispatch: 32 slots, 10 distinct handlers |
| `0x6050CF6B` | calls (a1) | `0x6050D730` | abs_slot | deterministic | slot 0x60618AC4 -> 0x6050D730 |
| `0x6050CF7E` | calls (a1) | `0x6050D730` | abs_slot | deterministic | slot 0x60618AC4 -> 0x6050D730 |
| `0x6050D0F6` | calls (a1) | `0x6050D723` | abs_slot | deterministic | slot 0x60618AC0 -> 0x6050D723 |
| `0x6050D10B` | calls (a1) | `0x6050D730` | abs_slot | deterministic | slot 0x60618AC4 -> 0x6050D730 |
| `0x6050D207` | calls (a1) | `0x6050D730` | abs_slot | deterministic | slot 0x60618AC4 -> 0x6050D730 |
| `0x6050D219` | calls (a1) | `0x6050D730` | abs_slot | deterministic | slot 0x60618AC4 -> 0x6050D730 |

上近似（`table_array_open`）另给 6 条：

| PC | 指令 | 目标集合 | 依据 |
|---|---|---|---|
| `0x6006B39B` | jmp (a0) | 17 个目标 | index unknown into 0x60094880: scanned 31 entries, 17 code targets (over-approximation) |
| `0x6006CF51` | jmp (a1) | 9 个目标 | index unknown into 0x60095018: scanned 9 entries, 9 code targets (over-approximation) |
| `0x600701BC` | jmp (a0) | 34 个目标 | index unknown into 0x6009C820: scanned 45 entries, 34 code targets (over-approximation) |
| `0x600701F8` | jmp (a0) | 21 个目标 | index unknown into 0x6009C85C: scanned 30 entries, 21 code targets (over-approximation) |
| `0x6007022C` | jmp (a0) | 11 个目标 | index unknown into 0x6009C898: scanned 15 entries, 11 code targets (over-approximation) |
| `0x600720C1` | jmp (a0) | 14 个目标 | index unknown into 0x6009D3D8: scanned 15 entries, 14 code targets (over-approximation) |

## 8. 未解析站点样本（每类 3 条）

| PC | 指令 | 硬点 | 说明 |
|---|---|---|---|
| `0x60022B3B` | calls (a0) | `stack_object` | field +12 of a stack object |
| `0x60022BB2` | calls (a0) | `arithmetic_base` | field +12 of an unresolved base (arith_reg) |
| `0x600235DB` | calls (a2) | `object_from_call` | walk stopped: call_clobber |
| `0x60023610` | calls (a3) | `object_from_call` | walk stopped: call_clobber |
| `0x6002727B` | calls (a0) | `runtime_slot` | indexed read from pointer 0xA1BB3B7C (outside image) |
| `0x600272B9` | calls (a0) | `runtime_slot` | indexed read from pointer 0xA1BB3B7C (outside image) |
| `0x600272F7` | calls (a0) | `runtime_slot` | indexed read from pointer 0xA1BB3B7C (outside image) |
| `0x600300B1` | jmp (a3) | `block_boundary` | walk stopped: crossed_transfer |
| `0x600300D3` | jmp (a3) | `block_boundary` | walk stopped: crossed_transfer |
| `0x600300F5` | jmp (a3) | `block_boundary` | walk stopped: crossed_transfer |
| `0x60030125` | jmp (a3) | `other` | walk stopped: fused_form |
| `0x60030D56` | calls (a1) | `peripheral_register` | field +296 of an on-chip peripheral register (0x8FF00004) |
| `0x6003166D` | calls (a0) | `peripheral_register` | field +300 of an on-chip peripheral register (0x8FF00004) |
| `0x6003193C` | calls (a0) | `object_from_call` | field +300 of an unresolved base (call_clobber) |
| `0x60031DFE` | calls (a0) | `nonpointer_constant` | field +12 of pointer 0x0000000C (outside image) |
| `0x60032786` | calls (a0) | `entry_argument` | field +272 of an unresolved base (entry_arg) |
| `0x600334B5` | calls (a0) | `nonpointer_constant` | field +0 of pointer 0x00000008 (outside image) |
| `0x60033831` | calls (a0) | `peripheral_register` | field +304 of an on-chip peripheral register (0x8FF00004) |
| `0x60034C2B` | calls (a2) | `nonpointer_constant` | field +0 of pointer 0x00000034 (outside image) |
| `0x6003658D` | calls (a1) | `entry_argument` | field +272 of an unresolved base (entry_arg) |
| `0x6003668E` | calls (a1) | `other` | walk stopped: fused_form |
| `0x60071D90` | calls (a1) | `arithmetic_base` | field +0 of an unresolved base (arith_reg) |
| `0x60071E13` | calls (a1) | `arithmetic_base` | field +0 of an unresolved base (arith_reg) |
| `0x6007D58A` | calls (a1) | `double_indirection` | field +36 of an unresolved base (entry_arg) |
| `0x6007D77B` | calls (a1) | `double_indirection` | field +36 of an unresolved base (entry_arg) |
| `0x60086C1F` | calls (a1) | `stack_object` | field +4 of a stack object |
| `0x60086CD3` | calls (a1) | `unknown_object_root` | field +4 of an unresolved base (fused_form) |
| `0x6008892A` | calls (a1) | `stack_object` | stack slot +16 (runtime parameter struct) |
| `0x6013C05C` | calls (a2) | `entry_argument` | field +0 of an unresolved base (entry_arg) |
| `0x60149C73` | calls (a1) | `double_indirection` | field +4 of an unresolved base (crossed_transfer) |
| `0x602144C9` | calls (a1) | `unknown_object_root` | field +0 of an unresolved base (operand:(d16,sp)) |
| `0x602867A5` | calls (a1) | `null_install` | field +0 of 0x60333284 is null at rest |
| `0x602E339F` | jmp (a0) | `other` | 1 entries at 0x603C27E8 contain no code pointer |
| `0x6045CEA3` | calls (a0) | `index_unknown` | indexed read from 0x605C9C0C with a dynamic index |
| `0x604ED59A` | jmp (a0) | `index_unknown` | indexed read from 0x606108A4 with a dynamic index |
| `0x605699FD` | jmp (a1) | `index_unknown` | indexed read from 0x6062D520 with a dynamic index |
| `0x605762EB` | calls (a1) | `unknown_object_root` | field +8 of an unresolved base (fused_form) |
| `0x60681923` | calls (a1) | `null_install` | register holds 0 (runtime install) |
| `0x607158EC` | calls (a1) | `null_install` | register holds 0 (runtime install) |

## 9. 复现

```bash
python tools/indirect_calls.py                    # 扫描 + 解析 + 写 json/md
python tools/indirect_calls.py --limit 500        # 冒烟
python tools/map_coverage.py                      # 仪表盘读 summary.resolved
```

JSON 结构：`summary`（total / resolved / unresolved / resolved_over_approx / by_class / by_kind / by_method / top_functions / by_function）+ `entries`（全部已解析 + 前 N 条未解析，每条带 targets 数组与 exactness）。

只读分析：不改固件、不写镜像、不刷机。

