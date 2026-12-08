# HSL 历史文档一致性审计（地址 / 字段 / 结论矛盾清单）

任务 t153（只读审计；不改源文档、不构建、不写卡）。
范围：`docs/color/` 全部 HSL 文档、`docs/map/hsl-*.md`、`docs/analysis/future-needs-2026-11-18.md` 的 HSL 节。
方法：按关键词在范围内 grep 定位 → 只读命中行与相邻上下文 → 与最新口径（`docs/color/HSL-P1-PROBE.md`、`docs/color/ISP-HSL-PAGES.md`、`docs/color/HSL-ISP-CONSUME.md`）比对。
证据等级沿用各文档原标注；本审计自己的判断标 **[审计·推理]**。

**计数**：地址语义 5 条、字段结论 5 条、旧结论未标推翻 5 条、过度概括 2 条、H1 缺口 1 条，共 **18 条**；其中 **高 3 条**（A4、A3、C1）、中 6 条、低 9 条。

---

## 1. 地址语义冲突

### A1 `0x605F0798`（平表）vs `0x605F5A64`（真表）：选择理由已失效 [中]
- 原文：`docs/color/HSL-GATE-INJECT.md:147`「选择 `0x605F0798`（平表）而不是 `0x605F5A64`（真表）的理由：真表 `+0xBD0 = 0`」
- 对照：`docs/color/HSL-GATE-CONTRACT.md:165`「`0x605F0798` 同上；`+0xBD0=0x07DF`」；`docs/color/HSL-ISP-CONSUME.md:§2` 与 `HSL-P1-PROBE.md:104` 已明确 **mask 是调用者入参**（存 `(56,SP)` 后写 `out+0x3C4`），不读数据集里的 `+0xBD0`。
- 冲突：`+0xBD0` 在数据集内只是"默认值"，A 用入参 mask ⇒ "因为真表 `+0xBD0=0` 所以不用真表"这一理由**不成立**。
- 建议修法：`HSL-GATE-INJECT.md:147` 改为「可用性理由（平表/真表都能当 ds）；`+0xBD0` 只是数据集默认 mask，不影响 A 的行为」，并注明 `HSL-P1-PROBE.md:104` 为最新口径。

### A2 `0x9E001400` 的两种命名 [低]
- 原文：`docs/map/hsl-desc-path.md:31`「**`0x9E001400`/`0x9E001600` 不是"分区/使能寄存器组"**：里面没有 12 条记录、没有区计数、没有 enable 位」；同文 `:23/:91` 记它是 79 个 u32 的整块拷贝（源 `out+0x145C`）。
- 对照：`docs/analysis/future-needs-2026-11-18.md:192` 称「12 区描述符/使能块 `0x9E001400`」。
- 冲突：同一窗口，一处说"不是描述符/使能块"，一处当它就是。
- 建议修法：future-needs 该行加括号「(命名沿用旧稿；实际是 79×u32 整块拷贝，见 hsl-desc-path §4)」。

### A3 `out+0x3F8` 与 `dst+0x3F8` 混用 [高]
- 原文：`docs/color/HSL-A-PLAN.md:127`「`out+0x3F8` mask 非 0」。
- 冲突：`out` 与 `dst` 是两个对象（`out` 是本帧描述符、`dst` 是 ISP 页）。mask 在 `out+0x3C4`；`dst+0x3F8` 是页上的落点。写成 `out+0x3F8` 会让后来者去读 `out` 的 0x3F8（那是记录区尾部）。
- 证据：`docs/color/HSL-P1-PROBE.md:104`（mask = `out+0x3C4`）、`hsl-desc-path.md:16-17`（页 `+0x3F8` = mask 落点）。
- 建议修法：该行改「`out+0x3C4`（mask）非 0，且页 `dst+0x3F8` 非 0」。

### A4 `dst+0x3F8` 在 mask≠0 时到底写不写：**直接矛盾** [高]
- 一方：`docs/map/hsl-desc-path.md:16-19`「mask=0x07DF 时 `0x9E001800+0x3F8 = 0x000007DF` … 实测两种情况下 `+0x3F8` 都写，值就是 mask 本身」【铁证·模拟】。
- 另一方：`docs/color/HSL-H0H1-AUDIT.md:123-124`「`mask==0` → `0x60479141` 写 `dst+0x3F8 = 0`；`mask!=0` → 拷 `src+0x2A4..0x3C3` 到 `dst+0x2D8..0x3F7`，**不写** `dst+0x3F8`」；`docs/color/HSL-GATE-INJECT.md:23/168/295` 同（并据此推"页 enable 可能仍为 0"）。
- 冲突：同一指令窗口（`0x60479128..0x60479141`）被读成两种控制流。这条是"B77 为什么画面不变"的核心论据之一，**必须先定论**。
- 建议修法：以 `hsl-desc-path` 的模拟实测为准（它有 dump：`+0x3F8 = df 07 00 00`），把 H0H1-AUDIT:123-124 与 GATE-INJECT 三处标「已被 t126/t127 模拟推翻，保留为历史读法」。

### A5 HSL 文档未收录第三套 ISP 窗口 `0x9E006000` [低]
- 事实：`docs/color/ISP-HSL-PAGES.md:§2` 记 `btst 0x8000,d3` → `mov 0x9e006000,a0` + `call 0x604795BE`，与 HSL 页 A/B 同层。
- 缺失：HSL 相关文档只讨论 `0x9E001400/1600/1800/5800/A400/CC00`，无一提到 `0x9E006000`。
- 风险：若"写了没效果"实际是 ISP 走了这套窗口，现有排查会漏。
- 建议修法：`hsl-desc-path.md` §4 增补一行"第三窗口 `0x9E006000`（`0x604795BE`），非 HSL 但同帧可写"。

---

## 2. 字段结论冲突

### B1 `ctx+0x3C0` 是"look 对象"还是"tone 缓存" [中]
- `docs/color/HSL-A-PLAN.md:8`：「标准档没有 look 对象：`ctx+0x3C0=0`」。
- `docs/color/HSL-B-PLAN.md:44`：表里写「`+0x3C0` | **tone 缓存指针** | `ctx+0x3C0` 是宿主字段，不是对象内」。
- `docs/map/hsl-gate-chain.md:145`：`0x60486F9E` 写 `ctx+0x3C0`，源 `host+0x3414`（帧 ctx 唯一赋值点）。
- `docs/color/HSL-P1-PROBE.md:100`：发布者 `0x604B974D` 的 ctx 是 `*(a2+4)`，`+0x3C0` 是其间的一个开关字段。
- 冲突：四种描述（look 对象 / tone 缓存 / 宿主字段 / 发布开关），且"是不是对象"决定 B 方案（克隆对象）是否可行。
- 建议修法：统一为「`ctx+0x3C0` = 发布开关字段（u32），非 0 才走发布者 A；其指向对象的 schema **未证**」，并在 A-PLAN:8、B-PLAN:44 加注。

### B2 H1 钩点上的 `a3` 是不是 ctx [中]
- 原文：`docs/color/HSL-A-PLAN.md:22` 注释「`add a3,a1` ; a1 = `ctx+0x3C0`」——暗示 `a3` 即 ctx。
- 对照：`docs/color/HSL-P1-PROBE.md:28`「发布者 `0x604B974D` 的 ctx 是 `*(a2+4)`：`0x604B974D 92 mov a0,a2` / `0x604B974E f8 2e 04 mov (4,a2),a3` / `0x604B9751 25 c0 03 mov 0x3c0,a1` / `0x604B9754 f1 7d add a3,a1`」⇒ `a3 = *(a2+4)`，**不是**调用者 ctx。
- 冲突：注释把 `a3` 当 ctx，会让"在 H1 上读 ctx 其它字段"的探针读错一层。
- 建议修法：A-PLAN:22 注释改「a1 = `(*(a2+4))+0x3C0`」。

### B3 `C0` / `C1` 同名不同义 [低]
- `docs/color/HSL-P1-H1H2.md:87`：合成上下文用「`O=0`、`C0=0x0123`、`C1=0x4567`」——`C0/C1` 是**任意合成值**。
- `docs/color/HSL-P1-PROBE.md:99-100`：`C0` = `out+0x3C0`（发布开关），`K` = `*(a3+4)+0x3C0`。
- 冲突：同名被用于"合成常量"与"现场读数"，对照日志时极易混淆。
- 建议修法：合成值改名 `S0/S1`，或在该行注明"此 C0 与 P1-PROBE 的 C0 无关"。

### B4 `M` 的位宽（已关闭，勿重复派活）[低]
- `docs/color/HSL-P1C-PROBE.md:73` 曾写 `M=movhu (0x3C4,a0)`（u16）；`docs/color/HSL-P1-H1H2-AUDIT.md:191` 列为 F1（medium），`:226` 记「F1 已关闭：已改为 32 位 `mov (964,a0),d0`」。
- 结论：**已修**，此处只登记，避免后续审计重复提出。

### B5 "mask≠0 但画面不变"的归因有三派 [中]
- 派一 `docs/color/HSL-DIRTY-TRIGGER.md:147,179`：dirty 置位 ≠ 上传；`out+0x3C4==0` 时 consumer 只写 `dst+0x3F8=0`。
- 派二 `docs/color/HSL-PAGE-AUDIT.md:16,33,58`：B77/B79 是数据注入，不建立 mask/banks ⇒ "数据到达 ≠ 被消费"。
- 派三 `docs/color/HSL-B-PLAN.md:21`：「B77 最可能是 mask=0；page enable 是页头 `+0x34/+0x38`，不是 `dst+0x3F8`」。
- 冲突：派三与派一在"页 enable 在哪"上分歧（`+0x34` vs `+0x3F8`）；`HSL-ISP-CONSUME.md:§6` 取派三。
- 建议修法：三处互相加"参见"并统一口径：**mask=0 是主因；页 enable = 页头 `+0x34`（PH），`+0x3F8` 是 mask 落点**。

---

## 3. 旧包 / 旧真机结论：是否标了"被推翻"

### C1 S75/S76/S82/S84 横幅与新结论冲突 [高]
- 原文（4 份文档同句）：`docs/color/hsl-gate.md:1`、`hsl-phase1.md:1`、`hsl-runtime.md:1`、`hsl-upload-test.md:1`「⚠️ HSL 通道已关闭。S75/S76/S82/S84 四次真机阴性；**标准拍照模式不调用整条选择器链**。本文留作结构档案，**别再排实验**。」
- 对照：`docs/map/hsl-gate-chain.md:14`「标准档每帧都跑 HSL 主体 `0x604B974D`，它自己有一条独立的发布者 A 通路」；`docs/color/HSL-A-PLAN.md:8`「H1 每帧执行」；`HSL-B-PLAN.md:16`「H1 每帧执行（579/758 次，HSLGATE2）」。
- 冲突：「不调用整条选择器链」与「每帧都跑主体」不是同一件事，但横幅读者会以为**什么都不跑**，从而得出"改数据没用"的错误方向。
- 建议修法：横幅加一句「后续更正：主体 `0x604B974D` 每帧执行；阴性原因是**发布关闭**（`ctx+0x3C0==0` → `0x604B9738`），不是不调用」。

### C2 B77 / B79 的解释未收敛 [中]
见 B5。补充：`docs/color/HSL-PAGE-AUDIT.md:16` 把 B77/B79 合并解释；`HSL-DIRTY-TRIGGER.md:174-179` 单列 B77 三种可能。两份文档没有互相引用。

### C3 `L40` 在范围内 **0 命中** [低]
- 检索 `L40` 于 `docs/color/`、`docs/map/hsl-*.md`、`future-needs-2026-11-18.md`：无结果 ⇒ 无法审计其结论是否被推翻。属**证据缺口**，不是矛盾。

### C4 P1C「崩溃」的原因未记录 [中]
- `docs/color/HSL-B-PLAN.md:143`：「真机：HSLGATE2 计数器、H1/H2 探针、**P1C 崩溃**。」
- 对照：`docs/color/HSL-P1-H1H2-AUDIT.md:12`「H2 桩 90 B（P1C 设计上限 64 B），覆盖 `0x605F2680..0x605F2699`，与 P1C H3 的桩起点 `0x605F2680` 重叠 …合并 P1C/H3 必须搬桩」。
- 冲突/风险：「崩溃」可能只是**桩区撞车**，不是"HSL 语义不可行"。若不写明，会被当成后者。
- 建议修法：B-PLAN:143 后加「（原因：H2 桩越界并与 H3 槽重叠；非语义失败，见 P1-H1H2-AUDIT F2）」。

### C5 HSLGATE1 无独立记录 [低]
- `docs/color/` 只有 `HSL-GATE2-AUDIT.md`（t149）与 `HSL-GATE2-RESULT.md`；`HSLGATE1` 仅作为"HSLGATE2"字样出现，无独立结论文档（可能在 `docs/archive/`）。
- 建议：若 HSLGATE1 曾给出"门在另一条链"的结论，应在 `HSL-GATE2-AUDIT.md` 开头注明"H1 已被 G2 修正/继承"。

---

## 4. 过度概括："只测了 Natural，写成标准档全部"

### D1 [中]
- 原文：`docs/color/HSL-B-PLAN.md:8`「让标准拍照档（P/A/S/M + Natural/Vivid/Muted/Portrait）拥有可用的 12 区 HSL」。
- 证据面：同文 `:16` 的真机数据只有一组（HSLGATE2，PB250071/072），**未注明拍摄画质**；`HSL-A-PLAN.md:8` 的"标准档没有 look 对象"同样只有一档样本。
- 建议修法：在结论句后标「实测样本仅覆盖 <画质> 一档；其余画质未测」，把"标准档"降级为"已测画质"。

### D2 [低]
- `docs/color/hsl-gate.md:564`「标准模式（Vivid/Natural/…）显然不满足 ⇒ 走 `0x60498718` 那条别的组装路径」——"显然"是推断，未列逐模式证据。建议改「在已测样本中不满足」。

---

## 5. "H1 O=0 ⇒ 标准档没有对象"的缺口

### E1 [中]
- 原文：`docs/color/HSL-A-PLAN.md:8`「标准档没有 look 对象：`ctx+0x3C0=0`」；`HSL-B-PLAN.md:16` 同。
- 缺口：**没有 ART / Color Creator 下同一钩点的 `O`（`ctx+0x3C0`）非 0 对照**。因此无法区分三种可能：①标准档真的没有对象；②对象存在但 `ctx+0x3C0` 指向别处；③探针读的对象层级错（见 B2：`a3 = *(a2+4)`）。
- 后果：B 方案（克隆对象）建立在"ART 有对象"的假设上，而该假设**从未在同一条链上被实测过**。
- 建议修法：A-PLAN:8 / B-PLAN:16 加「未做 ART 对照；`O=0` 可能是探针层级问题，见 P1-PROBE §2」；并把 ART 对照列入必补证据（下节 1）。

---

## 6. 必须先补的 5 个证据

| # | 证据 | 为什么必须先补 | 最小做法 |
|---|---|---|---|
| 1 | **ART / Color Creator 下 H1 钩点的 `O`/`C0`/`K`/`M`/`D` 一组读数** | 决定"标准档没有对象"是事实还是探针层级问题（E1、B2）；也是 B 方案的前提 | 用 P1B 现有钩子（H9/H6/H7/HA）在 ART 档拍一张，记录 `O≠0?`、`D` 位、`M` |
| 2 | **mask≠0 时 `dst+0x3F8` 写不写**（一次模拟定论） | A4 是"页 enable"与"B77 无变化"的共同支点，两份文档直接对立 | libsim 跑 `0x604790A2`，预填 `dst+0x3F8=0xAAAA`，mask 给 0x7DF，看落点值 |
| 3 | **`d3` 的 `0x8`/`0x10000` 位来源** | 决定标准帧走 A 对还是 B 对；否则"页选错"永远无法排除 | 静态追 `0x60478016` 之前 `d3` 的装载；或钩 `0x60478A59` 记 `d3` |
| 4 | **标准档多画质（Vivid/Muted/Portrait）各一张 P1B** | 消除 D1 的过度概括；若某画质走另一条链，结论要分档 | 每档一张，记 `C0/K/M/D/PH/PL` |
| 5 | **`0x9E001400` 79×u32 的语义与消费者** | A2 只有命名冲突，没有语义；若它才是 HSL 真正的入口，现有"页 A/B"结论要重排 | 对照 ISP 手册或改值观察；先 dump `out+0x145C` 来源 |

---

## 7. 复现

```bash
grep -rn "0x605F0798\|0x605F5A64" docs/color docs/map/hsl-*.md
grep -rn "dst+0x3F8\|out+0x3F8\|out+0x3C4"   docs/color docs/map/hsl-*.md
grep -rn "0x9E001400"                        docs/color docs/map/hsl-*.md docs/analysis/future-needs-2026-11-18.md
grep -rn "S75\|B77\|P1C\|HSLGATE"            docs/color docs/map/hsl-*.md
```

本审计只读：未改任何源文档、未构建、未写卡、未刷机。
