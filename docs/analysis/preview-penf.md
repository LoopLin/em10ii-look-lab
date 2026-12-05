# PEN-F：预览/EVF 与成片为什么是同一套色彩 —— hook 拓扑与可迁移结论

- 分析对象：`G:\em10fw\.tmp\ofw`（fishcu/oly_fw_analysis），PEN-F 3.1 build 3101，
  patch release `alpha-20261017`（`.tmp/ofw/patches/hsl/pen-f/patch.json:1-6`，stock sha256 `77398610…`）。
- 本文性质：**纯只读静态分析**。没有执行任何 probe、没有刷机、没有碰 I:/J: 盘、没有改动该仓库任何既有文件；
  本工作区只新增本文。
- 下文的路径都相对 `.tmp/ofw/`；行号为该仓库单 commit（`d565cb6`）的实际行号。
  地址是 **PEN-F build 3101 的地址，不可搬到 E-M10 II**（见 §5.8 的风险条）。

## 证据等级（本文自定）

| 级 | 含义 |
| :-- | :-- |
| **E1** | 原生静态证据：本仓库可复现的反汇编窗口、hook 汇编源码、地址级指令（`patch.json` 的 section 表、`*.s` 源码） |
| **E2** | 有执行证据的 bounded probe：作者报告在 MN103 模拟器/局部 fixture 中跑通（本次未在本机重跑） |
| **E3** | 物理机行为：作者报告的实拍/实机观察（本仓库不可复现，也没有公开像素数据） |
| **E4** | 文档推断 / 未验证说明（含作者自己标了"未证明"的部分） |

---

## 0. TL;DR（五条）

1. **一致性不是靠显示侧做出来的。** PEN-F 的 12 区 HSL 只有**一个应用点**：job 参数构建器内的
   `0x604f7506`（`.tmp/ofw/patches/hsl/pen-f/patch.json:21`，E1）。它把 job 尾部
   `job+14920` 上的 12 个有符号 H + 12 个有符号 L 翻译成 stock 12 扇区系数表的偏移，
   在 stock COLOR builder 返回**之后**写进同一张表（`.tmp/ofw/patches/hsl/pen-f/src/image_parameters/image_parameters.s:10-15,57,63-93`，E1）。
2. **"预览走另一条链"在 PEN-F 上的真实形状是"共享应用层、各自传输层"**：
   preview/recview 与 still 共用 converter `0x6052010f`（hook 一处即覆盖两条），
   但 saved recording 用另一个 converter `0x60531fdb`、compact（CPU2 每帧）又是第三条，
   各自要在自己的"参数→job"边界插 hook（`EDIT_AND_CAPTURE_MAP.md:200,202`；`patch.json:49-53`，E1）。
3. **"少 hook 一路 = 预览对、照片不对"是有明文记录的**：
   「Covering only `0x605205f9` is insufficient: preview can change while the saved JPEG remains neutral.」
   （`docs/color/pen-f/EDIT_AND_CAPTURE_MAP.md:202`；同义表述 `docs/color/pen-f/CAPTURE_PARAMETERS.md:44-49`；E1 调用图 + E3 实拍对比）。
4. **没有独立的 LCD/EVF 专用 LUT、gamma 或显示 buffer**（HSL 维度）：
   HSL 系数与 HSL LUT 都挂在 per-job lower processing context（`STRUCTURES.md:217-228`），
   上传到同一组 ISP bank（`0x9e001800/0x9e00a400` 或 `0x9e005800/0x9e00cc00`，
   `EDIT_AND_CAPTURE_MAP.md:244-266`，E1）。显示侧只镜像**滑块数值**（`0x602fc370` 的 13 字节路由，
   `STRUCTURES.md:147`，E1），不参与成像；唯一被点名的显示侧图像级消费者是 shading 的 live-view mapping
   `0x602fc73a`（`SHADING.md:34-36`，E4），与 HSL 无关。
5. **验证方法是"构建期哈希/区间 + 模拟器 bounded + 物理机三分看"，没有自动化的一致性回归测试**
   （`docs/safety/VALIDATION.md:18-21` E4 方法论；`REPRODUCING.md:98-99` E4 局限；`tests/` 54 个测试文件无 preview/recording 用例，E1）。

---

## 1. hook 清单：谁在哪条路上（Q1）

### 1.1 总表

| # | hook 名 | 地址 | 所属路 | 干什么 | 证据 |
| :-- | :-- | :-- | :-- | :-- | :-- |
| A | `color_hook` | `0x604f7506` | **所有**经过 job builder 的路（preview/recview、still、recording、compact 汇入后） | 在 stock COLOR builder 之后把 `job+14920` 的 H/L 叠加进 12 扇区表；从 builder 参数反查 job，不读全局状态 | `patch.json:21,139-143`；`image_parameters.s:10-15,27-57`（E1） |
| B | `capture_acquire` | `0x60253c7f` | **capture 池**（40 槽 `0xadafa3c0`）——preview/recview 与 still 都从这里取 owned capture | 采集完成时把"本次 capture 自己的 profile"对应的 12 字节 H/L 快照写进 owner 行 | `patch.json:49,321-325`；`EDIT_AND_CAPTURE_MAP.md:173-181`；`image_transport.s:29-31,45-51`（E1） |
| C | `capture_to_job` | `0x605205f9` | **preview/recview + still 共用**的 converter `0x6052010f` 收尾处 | 把 owner 行解包成 24 字节写进 `job+14920` | `patch.json:51,335-339`；`EDIT_AND_CAPTURE_MAP.md:200`；`image_transport.s:35-37,64-73`（E1） |
| D | `compact_acquire` | `0x605576ec` | **compact 路**（CPU2 五槽 ring `0xa1c6cab8`，每帧） | 在 slot 被构建时把 H/L 快照写到 owner 行（profile 字节在 `slot+381`） | `patch.json:50,328-332`；`EDIT_AND_CAPTURE_MAP.md:204-240`；`image_transport.s:32-34,53-62`（E1） |
| E | `compact_to_job` | `0x6055a28a` | **compact 路**的 per-frame 参数→job 转换（`0x6055a209` 之后） | 把 H/L 写进 compact job 的 `14920` 偏移 | `patch.json:52,342-346`；`EDIT_AND_CAPTURE_MAP.md:204-240`；`image_transport.s:38-41,75-94`（E1） |
| F | `recording_to_job` | `0x605323f8` | **saved recording**（`rec_ImgPro_ImageParam`，converter `0x60531fdb`） | 独立插入点：从 recording 参数块取 capture 指针，写 `job+14920` | `patch.json:53,349-353`；`EDIT_AND_CAPTURE_MAP.md:202`；`CAPTURE_PARAMETERS.md:44-49`；`image_transport.s:213-215,218-238`（E1） |
| G | `raw_acquire_hook` | `0x60af2f56` | **机内 RAW 显影**（preparer `0x60af2edc`/`0x60af3c7f` 填完 processing parameters 后走 normal recording path） | 把"当前选中编辑 profile"的 H/L 写进该 owner；不是通用 ORF-loader hook | `patch.json:68,167-171`；`CAPTURE_PARAMETERS.md:51-55`（E1/E4 混合：边界是静态，语义是文档） |
| H | `transport` / `transport_rows` | `0x6069b38c`（500 B）/ `0x6069b590`（540 B） | 纯数据层：45 行 × 12 字节（40 capture + 5 compact） | 行表本体 + 查表/解包辅助（被 B–G 调用） | `patch.json:54-55,356-367`；`CAPTURE_PARAMETERS.md:30-42`；`image_transport.s:43,96-211,240-243`（E1） |

「编辑/显示/持久化」侧还有 `hsl_set_hook 0x6073659d`、`hsl_get_pointer 0x609a4668`、
`hsl_axis 0x6069b7b8`、`hsl_ui 0x60a4feb0`、`hsl_wheel 0x6081b83a`、`persist_commit_hook` / `persist_refresh_hook`
（`patch.json:35-40`，`settings_lifecycle.s:26-31`）。它们**不参与成像**，但决定"快照里放什么值"，
所以对一致性仍然关键——见 §1.2。

### 1.2 一个容易被忽略的设计：发布"全部 profile"，而不只是当前档

`hl_publish` 对 profile 1/2/3 **各写一行**：
「Publish all profiles, independent of currently selected picture mode. Acquisition chooses its own captured profile.」
（`src/editor_storage/settings_lifecycle.s:33-42`，E1）。acquire 侧再按 owner 自带的 profile 字节选行
（capture `+18625`、compact `+381`，`image_transport.s:109-121`，E1）。

这一点直接决定了"拍摄中途换档"的行为：**capture 用的是它自己采集那一刻的 profile，而不是转换时刻的当前档**。
这也是 §5 里那两个"强制交叠"实验能解释清楚的前提。

---

## 2. "预览走另一条链"到底怎么处理的（Q2）

### 2.1 先分清三层，链的问题只在第二层

| 层 | PEN-F 的做法 | 证据 |
| :-- | :-- | :-- |
| 应用层（把 H/L 变成系数） | **唯一一处**：`0x604f7506` → `hl_override` | `image_parameters.s:10-15`（E1） |
| 传输层（把 owner 快照搬进 job） | **每条路各一个**：B/C、D/E、F、G | `patch.json:49-53,68`（E1） |
| 硬件层（写 ISP bank） | **唯一一组**上传器：`0x604b5006`（系数，73 word → bank+`0x2d8`）/ `0x604b58c4`（LUT，每 10 个 HSL 指针各 128 entry；另有 256 tone entry 由 output+`0x1230`） | `EDIT_AND_CAPTURE_MAP.md:244-266`（E1）；`STRUCTURES.md:217-228`（E1） |

所以答案是：**不是"同一函数被两条路调用"就够，也不是"两条路各自实现一遍色彩"**，而是
「**共享一个应用层 + 每条路自己一个传输 hook**」。
应用层之所以能共享，是因为它不认"哪条路"，只认 `job+14920` 这个成员（见 2.2）。

### 2.2 应用层如何做到与路无关（这条是全文最可迁移的工程点）

`hl_override` 的入口守卫链（`image_parameters.s:27-57`，E1）：

```
X  = *(a2+4)                 ; 1) builder 参数块 +4 = 内嵌 request = job+12228
d0 = *(X)                    ; 2) 身份校验：不等于 job_callback 就直接放行（hl_done）
d  = *(X+4)                  ; 3) request 里记录的 record 指针
a0 = X + 1848                ;    X+1848 = job+14076 = 16 个 52 字节 operation record
loop 16: cmp a0,d0 ; beq found ; a0 += 52     ; 找不到 → 放行
found:  if *(record) != X-12228 → 放行        ; 4) record+0 必须指回本 job
job = X - 12228              ; 5) 由 request 反推 job 基址
src = job + 14920            ;    读 job 尾部 12 H + 12 L
dst = *(orig_a2+12) + 0x2b6  ; 6) 写 stock 12 扇区表，每条 record 步进 24 字节
```
（对应 `image_parameters.s:27-57`；`a3` 在 `:54-55` 先按原始 `a2` 算好，`:56-57` 才把 `a2` 改成 `job+14920`，两处不是同一个值。）

要点：**不读任何全局变量、不依赖当前选中档、不假设调用者是谁**。
只要"这条路的 job 尾部被正确填过"，颜色就对；没填过（未知 owner）就走中性（见 §5.4）。
这使 preview 与 still 共用同一个函数也不会互相污染。

### 2.3 preview/recview 与 still：**同一個 converter**（少 hook 一路也够的那一半）

- 两条路的调用点：`0x6051c78d`（preview/recview）、`0x6051d4e9`（still），都调 `0x6052010f`，
  描述符 376 字节、capture 指针在 `+124`，前置 accessor `0x60521f80` 取 owned capture
  （`EDIT_AND_CAPTURE_MAP.md:200`，E1）。
- COLOR 把 12 个 halfword 缩成 byte 放到 processing-parameters+5684 的区间是
  `0x6052056e..0x605205f9`，hook 点在**这条区间的末端** `0x605205f9`（`patch.json:51`；E1）。
- 因此：**预览与成片共用色彩处理**这件事，在 PEN-F 上是"stock 本来就共用，所以 hook 一次覆盖两条"。
  这也是为什么作者能只用一个 `capture_to_job` 同时修好 LV 与 JPEG（E3 见 §4.2）。

> ⚠️ **术语坑**：PEN-F 文档里的 "preview/recview" 指**大 capture 的预览/回看转换**（`0x6052010f`），
> 作者在 `CAPTURE_PARAMETERS.md:46,49` 把它与 "live preview" 混着写，但**没有一条静态证据**
> 把 EVF 实时帧钉在这条 converter 上。EVF 实时帧更可能走 compact 每帧路（§2.4/§2.6），
> 但同样未证。读这两句原文时要按"作者实测 LV 与 JPEG 都变"来用，**不要**导出"LV 帧一定经 `0x6052010f`"。

### 2.4 真正的"另一条链"是 recording 与 compact —— 必须各自 hook

- **recording**：`0x60531fdb`（`rec_ImgPro_ImageParam`）与 `0x6052010f` 是**不同 converter**，
  它有自己的 saturation 拷贝，H/L 插入边界 `0x605323f8`
  （`EDIT_AND_CAPTURE_MAP.md:202`；`CAPTURE_PARAMETERS.md:44-49`，E1）。
- **compact**：CPU2 上五槽 632 字节 ring，由 309 字节请求构建，effective S 在 `slot+382`，
  逐级复制到 6032 字节 job 参数 +5684，per-frame update 在 `0x6055a209`，job 构建
  `0x6056d081 → 0x604c1c0a`（`EDIT_AND_CAPTURE_MAP.md:204-240`；`CAPTURE_PARAMETERS.md:25-28`，E1）。
  H/L 在 acquire（`0x605576ec`）与 per-frame 转换（`0x6055a28a`）两处进入。

### 2.5 明文记录的"少 hook 一路"（Q2 的第二问：有，而且写了两次）

> 「Covering only `0x605205f9` is insufficient: preview can change while the saved JPEG remains neutral.
> The independent recording copy is supported by both native conversion and physical capture comparisons.」
> —— `docs/color/pen-f/EDIT_AND_CAPTURE_MAP.md:202`

> 「Otherwise live preview can show an edit while the saved JPEG remains neutral.」
> —— `docs/color/pen-f/CAPTURE_PARAMETERS.md:44-49`

证据等级：**E1**（两个 converter 的静态调用图）+ **E3**（作者称有 physical capture comparisons）。
注意这两句是**同一个故障的两种表述**：预览对、照片中性——正是本任务要问的那种"少 hook 一路"。
PEN-F 的作者是**先发现这条独立路，再补 hook**，不是一次设计成三个的（`CAPTURE_PARAMETERS.md:44-49` 的措辞）。

### 2.6 不要把 compact 直接说成 "live view"（作者自己的边界）

- 作者对 `job+12204=1` 选择 `0902`/combiner 32 的说明是「Its user-facing meaning is unknown;
  it must not be labeled live view or High Res from this observation alone.」
  （`docs/color/pen-f/CREATIVE_PROCESSING_JOBS.md:49-50`，E4）。
- 物理层面只承诺到：「Physical tests establish the integrated edit's live-view/JPEG behavior in exercised modes.
  Neither proves arbitrary RTOS scheduling or every sensor/ISP state.」（`EDIT_AND_CAPTURE_MAP.md:287`，E3/E4）。

所以本报告的表述是：compact 是**一条独立的、每帧的、CPU2 侧的转换快照路**；
它与 LV 的关系有物理证据支持（实拍 LV 正常），但**没有一条静态证据把 compact 唯一地钉死为 LV 帧**。
移动结论时不要把这条当成"PEN-F 证明 compact=LV"。

---

## 3. 有没有独立的显示侧处理（Q3）

### 3.1 HSL 维度：没有

- HSL 的 10 个 LUT 指针在 lower processing context `+0x1434..0x1458`，tone 指针在 `+0x1230`
  （`STRUCTURES.md:217-228`，E1）——都是**per-job/per-context**，不是"显示模块自己的表"。
- 上传只有一组目标：mask `0x8` → 系数 `0x9e001800` / LUT `0x9e00a400`；
  mask `0x10000` → `0x9e005800` / `0x9e00cc00`
  （`EDIT_AND_CAPTURE_MAP.md:244-266`，E1）。预览与成片打的是同一对基址。
- 存在的 gamma 是 **job 管道内的 RGB gamma**（`0x604f6083`；`CREATIVE_PROCESSING_JOBS.md:61`，E1），
  与 HSL 一样在 job builder 里、预览与成片共用；**没有**一层「只给 LCD/EVF 用」的 gamma。
- 该仓库 PEN-F 文档里没有「LCD/EVF 专用 LUT / 显示 buffer」的任何描述；唯一提到 LCD 的一句是免责声明：
  「Native RAM writes to these records are not evidence that a drawing observer or physical LCD executed.」
  （`STRUCTURES.md:145`，E4）。

### 3.2 显示侧确实存在的东西（但都不是 HSL 成像）

| 位置 | 是什么 | 与色彩的关系 | 证据 |
| :-- | :-- | :-- | :-- |
| `0x602fc370` 起的转换器（窗口 `0x602fc370..0x602fc5dd`） | 异步绘制路由：把 13 字节（12 个有符号 saturation + cursor）转成**显示码**，stock 显示码 = S+5，cursor 255 = ALL | 这是**滑块/转盘数值的显示**，不是图像像素；文档明说它既不是 152 字节 processing builder 输出，也不是 96 字节 GUI record | `STRUCTURES.md:147`；`provenance/disassembly-windows.json` 条目 1357（E1/E4） |
| record 179 `@0x619bd870`（96 B）、209 `@0x619c0b30`（12 B）、176 `@0x619bd18c`（1556 B） | viewer 初始化 `0x60c848ed` 装 4 个回调；display-store `0x60bbaa1b` 注册 211 个 descriptor `@0x6160b31c` | 转盘/光标/数值/菜单显示；**不承载图像色彩** | `STRUCTURES.md:135-147`（E1） |
| `0x602fc73a`（窗口 `0x602fc73a..0x602fc80e`，文件名就叫 `display-level.asm`） | **creative shading 的 live-view mapping** | 唯一被点名的"显示侧图像级消费者"，但处理的是 shading，不是 H/L | `SHADING.md:34-36`（E4）；`tools/penf_shading_probe.py:176-183`（E2/E4）；`provenance/disassembly-windows.json` 条目 2317（E4，该 asm 文件本身未随仓库保留） |

### 3.3 结论与含义

PEN-F 的预览色彩一致性，**靠的是"预览也是一次普通 ISP job，吃同一张表、进同一组 bank"**，
而不是"给 LCD 单独调一套 LUT"。
工程含义：**不存在一个"预览专用 LUT"可以先被改坏**；反过来，也**不能只改显示侧**去救预览——
预览错就说明它的 job 参数或 builder 分支错了（这一点对 E-M10 II 尤其重要，见 §5.8）。

---

## 4. 它的验证方法（Q4）

### 4.1 构建期（E1）

- 每个 stock 区间先校验 span 尺寸 + before/after sha256、区间不可重叠；
  payload 改动 **5,145 main 字节 + 725 OSD 字节**（`patches/hsl/pen-f/README.md:80-86`，E1）。
- 产物与作者发布的 BIN **逐字节相同**（`README.md:3-5`，E1 可复现的构建承诺）。

### 4.2 模拟器 bounded（E2）

- 作者的方法论条目：「Use nonzero effects for transport tests. Neutral output can hide an entirely
  skipped hook.」以及「Keep output ownership separate from live editor values, and test preview and
  recording **independently**.」（`docs/safety/VALIDATION.md:18-21`，E4 文字 / E2 执行）。
- 有效覆盖要求：全部 16 个 operation record、3 个 profile、每个 owner、两组硬件 bank
  （`VALIDATION.md` 同段 + `CAPTURE_PARAMETERS.md:57-67`，E1/E2）。
- 负控制：只认 record0 会丢有效 H/L；热 LUT cache 不抑制 H/L 系数上传；
  未知 owner 必须给中性而不是越界（`EDIT_AND_CAPTURE_MAP.md:266`；`image_transport.s:96-130`，E1/E2）。
- 并发证据用"强制交叠"而非自然调度：
  在 `0x60253c07` 读满 6 扇区后切 profile → capture 里 6 旧 6 新；
  在 `0x602c5248` 写满 6 次后跑 CPU2 compact refresh → compact slot 是混合数组
  （`EDIT_AND_CAPTURE_MAP.md:289-294`，E2）。**这条同时证明两件事**：
  标量循环不原子，所以**值必须随 owner 快照**，不能在 ISP 回调里读当前设置。

### 4.3 物理机（E3）

- 「Physical live-view/JPEG and RAW-edit tests validate the integrated paths exercised.」
  （`CAPTURE_PARAMETERS.md:77`）。
- 「Builder, upload and physical HSL tests」（`CREATIVE_PROCESSING_JOBS.md:63`，12 区 HSL 行）。
- 编辑器侧另有实机项目：ALL 里切轴、profile reset、persist、custom bank assign/recall
  （`docs/color/pen-f/EDITOR.md:89-93`，E3）。

### 4.4 明确的缺口（要照抄的部分）

- **模拟器不建模 ISP**：「Comparing actual rendered pixels is a separate task: the MN103 emulator models
  CPU control flow, not the ISP, so it cannot reproduce or validate JPEG appearance on its own.」
  （`REPRODUCING.md:98-99`，E4）。
- **没有自动化的一致性测试**：`tests/` 54 个文件里没有 preview/recording 用例
  （全目录 grep `preview|recording` 无命中，E1）。一致性只由 4.2+4.3 的**人工流程**保证。
- ORF 侧的"预览"是另一回事：metadata-only 测试副本的 embedded JPEG 「still shows the original image
  until a fresh render」（`ORF_METADATA.md:47-48`）；工具自述「Embedded previews remain byte-identical
  and therefore do not display the changed recipe.」`camera_tested: False`（`tools/penf_orf_controls.py:117,122`，E2/E4）。

---

## 5. 可搬到 E-M10 II 的思路（Q5，不搬地址）

> 下面每条都是**方法**，地址全部丢弃。凡涉及 E-M10 II 具体代码的，都标为移植假设（E4），需自行静态验证。

### 5.1 先枚举"路"，再谈 hook（最重要的一条）

PEN-F 的教训是：**看到共用 converter 就以为只有一条链**（漏掉 recording），或者
**看到预览画面变就以为覆盖了拍照**（漏掉 saved JPEG；`EDIT_AND_CAPTURE_MAP.md:202`）。
移植时先产出一张 route 表，逐行填：

| 路 | 入口/触发 | 参数块从哪来 | 走到哪个 builder | 最终 buffer/job | 是否经过共享 builder |
| :-- | :-- | :-- | :-- | :-- | :-- |
| LV / EVF | 每帧 | ? | ? | ? | ? |
| still（单张） | 快门 | capture 池 | ? | ? | ? |
| 连拍/缓冲 | ? | ? | ? | ? | ? |
| 录像/动画 | ? | ? | ? | ? | ? |
| RAW 显影 | 机内 | 编辑 profile | ? | ? | ? |

PEN-F 那 5 行分别对应 §1.1 的 B/C（LV+still 共用）、D/E（compact/每帧）、F（recording）、G（RAW）。
**E-M10 II 上这张表必须自己填**，不能假设与 PEN-F 同构（`docs/color/MODES.md:38-47` 已警告：
表结构相近 ≠ 地址/load section/硬件接口可同样 patch）。

### 5.2 优选"参数表/系数层"，而不是"指针/立即数层"

PEN-F 把 HSL 做在 **builder 内的一张参数表**上（`image_parameters.s:57-93`），
所以只要 job 尾部对，谁构建 job 都对。
反例就在我们自己的 E-M10 II 预览分析里：tone 是**每帧指针分派**（`0x604B9EBF` 每帧重写 `CtxA+0x1230`，
三级优先级 + 缓存短路），我们的补丁只改了 still 侧的分派立即数，于是"直出变、预览不变"
（`G:\em10fw\docs\analysis\preview-real-path.md:9-36`，本项目静态分析，E1；跨机型对照属 E4）。

**迁移启示**：E-M10 II 上如果要做 HSL/色彩，优先找"参数块成员"（会被 builder 消费）
而不是"每帧被重写的指针"。选前者，一条 hook 天然覆盖所有 job；选后者，就得逐帧、逐路补。

### 5.3 值随 owner 快照，不在 ISP 回调里读当前设置

- PEN-F：capture 在自己 acquire 时锁定 profile 与 H/L 行（`image_transport.s:45-51`，`settings_lifecycle.s:33-42`），
  job 只携带快照；作者明文建议「Hooks should preserve the stock snapshot boundaries instead of reading
  live settings from a late ISP callback.」（`CAPTURE_PARAMETERS.md:69-81`，E4 建议 / E2 交叠实验支撑）。
- 反面证据：不这么做就会出现"6 旧 6 新"（`EDIT_AND_CAPTURE_MAP.md:291-292`，E2）。
- 对 E-M10 II：**拍摄中改参数导致的半新半旧，不是并发 bug，而是"读 live 值"的直接后果**。
  这条对我们价值最高，因为它不需要理解 PEN-F 的任何地址。

### 5.4 owner → 行 的 O(1) 映射 + 中性回退

PEN-F 用池基址/stride/上限 + `divu` 余数判定 owner（`image_transport.s:157-203`，E1），
越界返回 0，未知 owner 写 12 字节中性（`image_transport.s:96-130,210`，E1）。
好处：hook 永远不越界写、永远不崩、漏配也只是"这一路中性"而不会污染别的路。
E-M10 II 上做任何"按 buffer 指针选参数"的机制都该照抄这个防御姿态。

### 5.5 job/参数块的扩展守"尺寸类"

PEN-F 把 job 从 `14920` 扩到 `14944`（+24 字节 = 12 H + 12 L），**仍在同一个 16 KiB 分配类**里，
并同步扩展构造函数 zeroing（`CAPTURE_PARAMETERS.md:30-42`；`patch.json:153-166` 的 `constructor` 补丁，E1）。
这条的意思是：**加字段前先确认分配类的边界**，否则会出现"某些路分配小、某些路分配大"的隐蔽越界。

### 5.6 验证协议（照抄这套就够）

1. **非零值**：`VALIDATION.md:18`——中性输出会掩盖"hook 根本没跑"。
2. **逐路独立测**：`VALIDATION.md:21`——预览与录像/拍照分开测，不要用一个"看着对"结论覆盖全部。
3. **负控制**：把 hook 关掉/写中性，确认差异确实出现（否则你测的是别的表）。
4. **物理对照**：LV 看一次、拍一张看一次、RAW 显影看一次（`CAPTURE_PARAMETERS.md:77`，E3 做法）。
5. **边界/哈希**：改动区间必须 before/after 校验且不重叠（`README.md:80-86`，E1）。
6. 模拟器只能证控制流，不能证像素（`REPRODUCING.md:98-99`）——**不要用模拟器跑通当"画面对"**。

### 5.7 对 E-M10 II 的具体落点建议（按性价比排序）

1. **先做"矩形 YCbCr 选择"类**（如果目标是快速验证预览/成片同源）：
   仓库里 E-M10 的 HWCOL 机制是 5 个 word（Y 范围 / Cb / Cr / 替换 / enable|invert|preserve-luma，mode 7），
   作者报告 **live view 与成片都生效**（`docs/color/e-m10/PROCESSING.md:30-47`，E3）。
   它不依赖 12 扇区 HSL，验证成本最低；可先用它校准"我改了之后预览与照片是不是同时变"的观测流程。
2. **再做 HSL 类的"参数层"落点**：E-M10 II 的 stock COLOR/saturation 参数在哪进入 builder，需自己静态定位
   （PEN-F 是 `processing-parameters+5684` 的 12 个 halfword；**不可假设 E-M10 II 同址同构**，E4）。
3. **不要先做 per-frame 指针/立即数**（§5.2 的反例），除非目标就是只改预览。
4. **RAW 显影路单独确认**：PEN-F 用独立 hook（`0x60af2f56`）+ 走 normal recording path
   （`CAPTURE_PARAMETERS.md:51-55`）。E-M10 II 若也要覆盖机内显影，这是第四条要单独验的路。
5. **录像/动画**：E-M10 I 的 e-Portrait 中间图路由被作者明确评为「not its suitability for live view or
   fast continuous shooting」（`docs/color/e-m10/PROCESSING.md:26-28`，E4）。
   若 E-M10 II 走类似"强制中间图"的路，**不要指望它顺带覆盖 LV**——这正是 §5.1 那张表的第 4 行。

### 5.8 风险与不要照搬的东西

- **地址/MMIO 一律不搬**：`0x604f7506`、`0x9e00a400` 这类只对 PEN-F 3101 成立；
  跨机型共享 MMIO 基址也不代表语义相同（`docs/color/MODES.md:38-47`，E4）。
- **"preview 与 still 共用 converter"是 PEN-F 的事实，不是平台规律**：recording 就是反例。
- **不要用"少 hook 一路也先发"**：PEN-F 的记录里，这种状态的用户可见后果是
  "预览改了、照片中性"——最坏的一种不一致（看着对，拍下来不对）。
- **`compact` 的语义未定**（§2.6），别把它的存在当成"LV 有独立色彩链"的证据。

---

## 6. 未解决 / 待证

1. PEN-F：`compact` 与 LV 帧的**静态**唯一对应关系未建立（只有物理测试覆盖，`EDIT_AND_CAPTURE_MAP.md:287`）。
2. PEN-F：第二个 compact ring 与全局配置拷贝不被计为 qualified owner（`STRUCTURES.md:232`），
   它们是否在某些模式下成为实际来源未证。
3. E-M10 II：本文所有"落点"建议都需在本机镜像上做地址级定位后才算 E1；
   目前 §5 的 E-M10 II 部分最高只到 **E4**（外加 `PROCESSING.md` 的 E3 行为报告）。
4. E-M10 II：预览侧是否存在与 PEN-F `0x602fc73a` 对应的显示级映射，未查。

---

## 附录：地址 → 角色速查（仅 PEN-F 3101）

| 地址 | 角色 |
| :-- | :-- |
| `0x6052010f` | 大 capture converter（preview/recview + still 共用）；调用点 `0x6051c78d` / `0x6051d4e9` |
| `0x6052056e..0x605205f9` | COLOR 把 12 个 halfword 缩成 byte 到 processing-parameters+5684 |
| `0x60531fdb` | recording converter（`rec_ImgPro_ImageParam`） |
| `0x605576ec` / `0x6055a28a` | compact acquire / compact per-frame 转换 |
| `0x604f747f` | stock 12 区 HSL builder 选择 |
| `0x604f7506` | HSL builder 返回后的应用点（本 patch 的 `color_hook`） |
| `0x604b5006` / `0x604b58c4` | 系数上传 / HSL LUT 上传 |
| `0x9e001800`,`0x9e00a400` | bank A：系数 / LUT |
| `0x9e005800`,`0x9e00cc00` | bank B：系数 / LUT |
| `0x602fc370` | 13 字节 saturation+cursor → 显示码（UI 数值，非像素） |
| `0x602fc73a` | shading 的 live-view mapping（显示侧图像级，非 HSL） |
