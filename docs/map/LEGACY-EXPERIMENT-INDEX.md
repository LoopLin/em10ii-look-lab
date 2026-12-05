# 旧代实验与文档索引（LEGACY-EXPERIMENT-INDEX）

> 状态：**只读汇编，未构建、未刷机、未写卡**（2026-11-23）。
> 目的：把冻结的 S3/S4/S5、SUMMARY、`s??`、`docs/color/*`、`docs/firmware/beta/*`、`docs/analysis/*` 里的结论，按主题对到当前 `STATUS.md` 与 `docs/map/`；标出当时的证据等级与"现在还算不算"。
> 三条硬规则：**旧文档不是事实**；**地址必须带机型**；**本文件不新增未复核断言**。

## 0. 一页结论

- 扫描范围（实际打开/抽取）：`docs/archive/handoff/HANDOFF-S3.md`、`docs/archive/handoffs/HANDOFF-S4.md`、`docs/archive/handoffs/HANDOFF-S5.md`、`docs/archive/handoffs/HANDOFF-S6.md`、`docs/archive/one-offs/SUMMARY.md`、`docs/archive/snapshots/STATUS-2026-11-16.md`、`docs/archive/snapshots/STATUS-2026-11-18.md`、`docs/archive/snapshots/STATUS-2026-11-19.md`、`docs/archive/snapshots/STATE-2026-11-16.md`、`docs/color/` 31 篇、`docs/analysis/` 30 篇、`docs/firmware/beta/` 82 个条目、`docs/archive/one-offs/s72-fourlooks.md`、`s72a-hook-test.md`、`s73-hsl-only.md`、`s75-hsl-gate.md`。
- 边界更正：任务书写的 `HANDOFF-S3`（`docs/` 下）不存在，实际在 `docs/archive/handoff/HANDOFF-S3.md`；`docs/color/pen-f/` 不存在（`HANDOFF-S6` 仍把它列为冻结目录，路径已失效）；`docs/s??*` 是 4 个文件，不是目录。
- 本索引共 **61 条**，按主证据粗分：真机约 24 条、模拟约 4 条、静态约 15 条、文档自述/未复核约 18 条（可重叠）。
- **最值得复核的 10 条见 §4**。其中三条会改写"钩子/桩位"结论：`0x60479960` 入口边界、`0x60DB0000` 是否装载、`0x60DA4E08` 是否可用。
- 三类重点：**§3.1 只有成/败没有机制**（B61–B67、B60、B63、S35、S60）；**§3.2 与 STATUS/当前代码冲突**（SUMMARY 过度概括、exec-map 旧推荐、S72a 的 `+0x20` 修正）；**§3.3 可复用但未进 map**（PEN-F 传输层拓扑、27 点重采样、chroma-limits、guard-probe、CONFIG.BIN）。

## 1. 判定口径

### 1.1 证据等级（沿用 `docs/map/MAP-PROGRAM.md` §7.1）

| 等级 | 含义 | 本索引里的典型载体 |
| :-- | :-- | :-- |
| 真机 | 成片/照片里可复现，带包 sha 或照片号 | STATUS 的 B68/B69、L39、P40b |
| 模拟 | libsim / om-emu / strict 跑出来的 | H4、M1b 命中、S72a libsim |
| 静态已证 | 反汇编/字节级可复核 | matrix-reader、tone-pointer、sd-file-api |
| 静态推断 | 结构合理但缺运行期确认 | 每档 tone 早期结论、preview L1 |
| 未证 / 文档自述 | 只有旧文一句话，找不到一手记录 | S35、S60 |

### 1.2 当前状态

- **仍成立**：当前 `STATUS.md` 或新代码仍支持。
- **部分成立（条件化）**：只在某条路径/某个装载模型/某个档位成立；引用时必须带条件。
- **已推翻**：有更新的真机或反汇编证据否定。
- **未复核**：本索引只做了文档对账，没有重跑实验/重读镜像。
- **仅方向性**：可作假设或方法，不能当验收依据。

### 1.3 读一条旧结论时至少看三件事

1. 证据载体：包 sha、照片号、PC、字节串；没有就降级。
2. 条件：哪条路径（标准/ART/预览/录制）、哪一档、哪种装载模型、哪个基址。
3. 当前是否已有新证据（`docs/STATUS.md`、`docs/map/` 新文档）。

### 1.4 本文件不做的事

- 不把 PEN-F / E-P7 的地址搬进 E-M10 II 结论；只搬方法与判据。
- 不把"改了没反应"写成"通道不存在"；区分"没接上/门没开/被覆盖"。
- 不把模拟命中写成真机，不把"任务完成"写成"门通过"。

## 2. 主题索引

> 列说明：**当时证据** 是旧文自报的等级；**现在状态** 是本索引对账结论；**对应当前文档** 只给能继续查的入口。

### 2.1 tone

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| T-01 | "tone 44 张"；实际 54 张，支路另用 t44–t53（S4 §8.1） | 静态 | **已推翻旧口径**；54 张成立 | `docs/color/tone-pointer.md`、`docs/map/tone-dirs.md` |
| T-02 | tone 表是 10 位**显示值**，索引按白点归一，18% 灰≈索引 22（`tone-calibration`） | 强静态 | **部分成立**：显示值域成立；索引刻度被 L58 锯齿标定判为"a,b 定不出来"（`index-def`） | `docs/color/tone-calibration.md`、`docs/analysis/index-def.md` |
| T-03 | 每档 tone 结构成立（21 目录 + handler→目录），待一次单目录真机扰动（S4 §0） | 静态推断 | **已成立**：B59 四档中位 85.7/83.1/81.5/71.7 | `docs/map/tone-dirs.md`、`docs/STATUS.md` §3 |
| T-04 | 上传前只取 27 个固定索引（0,10,…,250,255）重采样，其余 229 项从不被读（`tone-second-stage`） | 静态已证 | **仍成立**（STATUS 第 59 行引用） | `docs/analysis/tone-second-stage.md` |
| T-05 | 单点改表结构性无效；改在"节点"上才有效（同上，预言 1/3） | 静态推断 | **仍成立**（L36/L39 的 27 节点样条路线间接证实） | `docs/STATUS.md` §5 |
| T-06 | 上传前还有一级"弯曲"：门 `0x604B9F15`→`0x60481E2D`，读 5 个 int16 拨盘；不是自适应（STATUS §3） | 静态（文档自述） | **未复核**：缺一手反汇编记录，只有 STATUS 一句话 | `docs/STATUS.md` 第 60 行 |
| T-07 | tone 表不是对比度来源；原厂 `0x605DAF44` 是近线性斜坡，对比度来自弯曲级（S4/STATUS §4） | 真机 + 静态 | **仍成立** | `docs/STATUS.md` §4 |
| T-08 | "每档只有 Portrait 独立 tone"（SUMMARY、S72 头注） | 真机（S95） | **已推翻**：B59/L39 四档各自曲线；S72 头注本身也把它归为旧结论 | `docs/STATUS.md` §3 |

### 2.2 矩阵

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| M-01 | 8 个预设 3×3 矩阵在 `0x605ECECA`；读取者是 `0x604B6A95`/`0x604B6ACD`/`0x604B6BF6`，不是指针表（`matrix-reader`） | 静态已证 | **仍成立** | `docs/color/matrix-reader.md` |
| M-02 | 矩阵落点是 register image 的 `+0x58`，不是 `param+0x3C0..0x3F4`（同上 §0.3） | 静态已证 | **仍成立** | `docs/color/matrix-reader.md` §2 |
| M-03 | 编码规则：写入前"对角线 -128"，合成 `(A×B)>>8`（同上 §1.5/1.6） | 静态已证 | **仍成立** | 同上 |
| M-04 | S87 四槽各写不同矩阵、四张照片一模一样；实际落点早 1 字节，写的是乱码 Q8（S4 §5） | 真机 | **仍成立**：标准拍照门 `ctx+0x429=0`，选择子 `0x604B6A95` 返 NULL | `docs/STATUS.md` §4、`docs/map/` 矩阵门记录 |
| M-05 | "矩阵整体已证伪/不可用"（SUMMARY §5） | 推断（非干净实验） | **已推翻**：B51 极端矩阵、B59 真矩阵成片可辨 | `docs/STATUS.md` §3 第 54 行 |
| M-06 | 矩阵不是 V/M 偏暗的原因；四档矩阵与拟合矩阵逐元素相同（`matrix-chroma`） | 静态 | **仍成立**（STATUS 第 61 行） | `docs/analysis/matrix-chroma.md` |

### 2.3 色度

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| C-01 | 65 块色度池 `0x605D4829`，100 B/块；块值编成 17 项轴表（S4 §4.2） | 真机（S13/S14） | **仍成立** | `docs/analysis/chroma-limits.md` §1 |
| C-02 | 标准档只读 k=0；改 60 块（不含 k=0）全不变（S15） | 真机 | **部分成立（条件化）**：默认路径仍读 k=0；B68/B69 从出口链 slot1 实现每档，属另一条路 | `docs/STATUS.md` §3、`docs/analysis/chroma-gap.md` |
| C-03 | 曲线按 (组, 级别) 两级索引：组 `0x605FFDC8` 8×12，级别由 `ctx+0x40E` 与阈值 `0x605D4800` 分桶（`chroma-selector`） | 真机 + 静态 | **仍成立** | `docs/color/chroma-selector.md` |
| C-04 | B68 色度块 1:1 进成片，后面没有第二级曲线覆写（STATUS-16 B68 判读） | 真机 | **仍成立** | `docs/archive/snapshots/STATUS-2026-11-16.md` B68 节 |
| C-05 | 四档 ΔE00：V 5.82 / N 4.35 / M 4.12 / P 4.11（`chroma-gap`） | 离线拟合 + 真机样本 | **仍成立**（进入 STATUS 验收口径） | `docs/analysis/chroma-gap.md` §0 |
| C-06 | V 5.82 的唯一过关来源是把镜头眩光 F=0.092 算进目标；不扣眩光 8.35（同上） | 离线拟合 | **仍成立**（已知限制） | `docs/analysis/chroma-gap.md` §0 |
| C-07 | L62 只压 V 档色度 y[16] → 整张绿屏；N/M/P 正常（STATUS §5.y） | 真机 | **仍成立**（判死，不再上机迭代） | `docs/STATUS.md` §5.y |

### 2.4 HSL

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| H-01 | HSL 数据结构两层：开头 12×28 B 扇区记录 + 10 张 96 项曲线表，末尾 u16 掩码 + 1 B 标志（`hsl-gate`） | 静态已证 | **仍成立** | `docs/color/hsl-gate.md` §2 |
| H-02 | 标准档不调用 HSL builder；S75/S76/S82/S84 四次全阴（S4 §5） | 真机 | **仍成立**（STATUS 判死：只在 ART/COLOR 宿主） | `docs/STATUS.md` §4 |
| H-03 | B76 钩子/门/bank 拷贝全通；B77 把真表内容写进平表后成片仍无变化 ⇒ ISP 不消费标准档这十张表 | 真机 | **仍成立** | `docs/archive/snapshots/STATUS-2026-11-16.md` B77 节 |
| H-04 | S43 改 4 个槽、Vivid 与色彩创造没反应：10 个槽指针由 dataset 基址运行期算，不在静态槽位（`hsl-runtime`） | 模拟 + 静态 | **仍成立** | `docs/color/hsl-runtime.md` §2 |
| H-05 | HSL 只能借 ART/色彩模式宿主（STATUS §4） | 真机 | **仍成立** | `docs/STATUS.md` §4 |

### 2.5 预览 / 取景

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| P-01 | 预览 tone 指针落在 `CtxA+0x1230`；上传器 `0x60479960` 内 `0x60479A27/0x60479A2B` 是唯一交硬件点（`preview-real-path`） | 静态已证 | **仍成立**；注意 `0x60479960` 的入口边界争议见 X-01，本条是函数体内地址 | `docs/analysis/preview-real-path.md` §0 |
| P-02 | 预览每帧在 `0x604B9EBF` 重写指针，三级优先级：缓存条目 → R1 返回值 → 默认（同上） | 静态已证 | **仍成立** | 同上 §1.2 |
| P-03 | 推荐落点 L1：1 字节"强制每帧重算"；L1b 拆 config 位门（同上 §5） | 静态推断 | **仅方向性**：未上机，未做真机对照 | 同上 §5 |
| P-04 | PEN-F：preview/recview 与 still 共用 converter，recording 与 compact 各自；应用层发布"全部 profile"而非当前档（`preview-penf`） | PEN-F 真机 + 源码 | **方法仍成立，地址不可搬**；E-M10 II 的预览链不同 | `docs/analysis/preview-penf.md` |
| P-05 | per-mode 预览取表桩 `0x6066159E`、49 B，可只给部分分支（`preview-permode`） | 静态 + 模拟 | **未复核**：无 E-M10 II 真机记录 | `docs/analysis/preview-permode.md` |
| P-06 | L55 上目测 OLED 预览与直出只剩细微差别（STATUS §3.x） | 真机（用户目测） | **仅方向性**：非像素级比对，正式验收仍看 `acceptance-22` | `docs/STATUS.md` §3.x |

### 2.6 EXIF / 判别键

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| E-01 | key 不是查表来的，是 `ctx+8..0xB` 三字段（`ucPictureGroup/Type/Mode`）拼成；塌缩发生在 `src` 之前（`n-key-source`） | 静态已证 | **仍成立** | `docs/analysis/n-key-source.md` §0 |
| E-02 | 全镜像没有"菜单项→key"代码表；唯一候选 `0x605E9CCB` 只被菜单描述记录指针引用，改它无效（同上） | 静态 + L34 真机 | **仍成立** | 同上 §2 |
| E-03 | 真机 42 张 EXIF 有 `k=N+档位号 01..04`（`k-exif`） | 真机 | **仍成立** | `docs/map/k-exif-boot-chain.md` |
| E-04 | 原厂 SD 桩 `0x605DED44` 在 key==2 时清 stash；B90 五张正常、i-e 与官方无可测差异（STATUS-16 补记） | 真机 | **仍成立** | `docs/archive/snapshots/STATUS-2026-11-16.md` 补记 |
| E-05 | EXIF k 从 stash 写，连拍/快切档慢一帧；需改用对象键（STATUS-19 §三） | 真机 | **仍成立**；P4.0 后 N 写 k=0 是另一层问题 | `docs/archive/snapshots/STATUS-2026-11-19.md` |
| E-06 | `0x111B` 记录实际使用的 tone 曲线（曾当真机结论） | 真机（曾） | **已推翻**：条件性诊断字段，原厂自己也是零（STATUS §4 判死表） | `docs/STATUS.md` §4 |

### 2.7 卡加载 / 文件 API

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| L-01 | seg3 used_end `0x60662000`、seg4 dst `0x60673000`；`0x60662000..0x60673000` 是装载器空档（S6/exec-map） | 静态 + 真机重启 | **仍成立** | `docs/archive/handoffs/HANDOFF-S6.md`、`docs/map/exec-map.md` |
| L-02 | 装载顺序 1→2→3→7→4→5→6（S6） | 静态已证 | **仍成立** | `docs/map/exec-map.md` |
| L-03 | `0x60DB0000` "已在段内"（S4 §8.5）vs exec-map "在 `0x60DA5000` 之后未拷贝" | 静态（互相矛盾） | **未复核**：按 used_end 更可能"未装载"；见 X-02 | `docs/map/exec-map.md`、`docs/archive/handoffs/HANDOFF-S4.md` §8 |
| L-04 | S35 空钩 `0x60DB0000` 真机通过（SUMMARY/S3） | 文档自述，无 build 产物 | **未证，应降级 D**；exec-map 已指出没有一手记录 | `docs/map/exec-map.md` |
| L-05 | fileif：fopen `0x6056570C` / fread `0x605649BB` / fwrite `0x605648AF` / fclose `0x60564832`（`sd-file-api`） | 静态已证 | **仍成立**；P4-T0 已在真机走通 fopen/fread/fclose | `docs/analysis/sd-file-api.md`、`docs/map/P4-SD-READ-PROBE.md` |
| L-06 | fileif 可从拍摄任务上下文调用（S6/未来计划） | 未证 | **未证**（M1c 未测） | `docs/firmware/PACKAGES.md` |
| L-07 | firmup 挂载 `0x60EB8522` 依次 File Init / Un Mount / file_mount，三条失败支打印后仍落 mount_ok | 静态已证 | **仍成立** | `docs/map/P2-ROOTS.md` |

### 2.8 模拟器

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| S-01 | om-emu 不执行 tone/ISP；M1b 补丁下 `0x60479A2B`/`0x60672C58` 命中均 0，整机不重启（WORK-LAW） | 模拟 + 真机对照 | **仍成立**；不能拿它证"补丁会执行/会崩" | `docs/WORK-LAW.md` |
| S-02 | om-emu 的 EXIF 可能是模型编造，未与真机逐字段一致前不可当写入值（WORK-LAW） | 模拟审计 | **仍成立** | `docs/WORK-LAW.md` |
| S-03 | libsim（内核指令级）与 strict（独立实现）必须同时过（WORK-LAW） | 流程 | **仍成立** | `docs/WORK-LAW.md` |
| S-04 | `tools/emu_pc_hits.mjs` 400 次全落 `0x8a100007` 是工具假象，不是命中（`omemu-patch-format` §6） | 模拟 | **仍成立** | `docs/analysis/omemu-patch-format.md` |
| S-05 | om-emu 补丁的 `old` 不能从 `loadImage()` 查，必须对 patch 前的 block（同上 §1） | 静态 + 字节比对 | **仍成立** | 同上 |

### 2.9 桩位 / 可执行区

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| B-01 | `0x60DE0000` / `0x60E00000` 不进内存，跳过去即崩（B13） | 真机 | **仍成立** | `docs/map/dead-zones.md` |
| B-02 | `0x60DA4E08` 是栈区，B14b/B15/B45 三次真机俯仰重启（dead-zones §2） | 真机 | **仍成立**；exec-map 的"最推荐"是旧结论，见 X-03 | `docs/map/dead-zones.md` §2 |
| B-03 | bank2 `0x605DEF44` 起开机初始化整片重写（STATUS） | 真机 | **仍成立** | `docs/STATUS.md` §4 |
| B-04 | `0x603D7B04` 后 1070 B 被指针当数据表（STATUS） | 真机 | **仍成立** | `docs/STATUS.md` §4 |
| B-05 | FF 洞 `0x601F8400` 被运行时清零；L10a v1 开机重启（STATUS-19） | 真机 | **仍成立**（判死） | `docs/STATUS.md` §4 |
| B-06 | `0x601ADE04` 只在矩阵路径真机 PASS；B82–B84 用到 HSL 每帧门 `0x604B9756` 上四档花屏/重启（dead-zones §5） | 真机 | **仍成立（路径限定）**；旧 PASS 不继承 | `docs/map/dead-zones.md` §5 |
| B-07 | `0x60672C20..0x60672FF6` 是 bss 尾对齐填充，从无代码执行（toolkit C3） | 静态 | **未复核**：需"只跳不写"的 P0 预飞行 | `docs/analysis/toolkit-2026-11-22.md` §三 |

### 2.10 构建 / 流程

| ID | 原结论（出处） | 当时证据 | 现在状态 | 对应当前文档 |
| :-- | :-- | :-- | :-- | :-- |
| G-01 | 只从 stock 构建，禁止在上一版 BIN 上打补丁；桩从 `.s` 汇编、表从 spec 生成（S4 §0） | 流程 + 多次代价 | **仍成立** | `docs/WORK-LAW.md`、`docs/METHOD-efficiency.md` |
| G-02 | 桩尾 `jmp 0x0` 只编 2 B，`[:-5]` 切掉最后两条指令→自循环；L13/L14 三次硬死（STATUS-19） | 真机 + 构建复现 | **已修**，教训仍成立 | `docs/archive/snapshots/STATUS-2026-11-19.md` §一 |
| G-03 | 出包三/五道门：t0/t1、look 表逐项、区外 0 字节；加上 model gate/能力回归（S4/WORK-LAW） | 流程 | **仍成立** | `docs/WORK-LAW.md` §五道门 |
| G-04 | P40b 真机 V k=1 / N k=0，未达模型 k=2；N 塌缩因 SD 桩 key==2 清 stash（PACKAGES/STATUS） | 真机 | **仍成立**（P4.0 已知） | `docs/archive/snapshots/P4-PRODUCT-LINE.md` |

## 3. 三类重点

### 3.1 只有"成/败"没有机制证据

| 条目 | 出处 | 缺什么 | 能否补 |
| :-- | :-- | :-- | :-- |
| B61–B67 色度槽位尝试 | `docs/firmware/PACKAGES.md` A 节第 6 行 | 只写"槽位/指针落点不对（B67 重启崩）"；没有逐包改的地址、崩法、对照 | 能：以 B68 的 slot1 写点为基准，逐包对差异 |
| B60 "只改预览侧色度" | 同上第 5 行 | 结论"两链共用，B68 反证"是事后解释；原包无像素/地址证据 | 能：`preview-real-path` 已给两链结构，可重放 |
| B63 每帧写 slot1 | `docs/archive/snapshots/STATUS-2026-11-16.md` §五 | 只有"写卡时重启"的**假设**；当时计划的区分实验③（回 B59 单验证不写 slot1）未执行 | 能：一次对照即可区分"B63 引入"与"慢卡偶发" |
| L1–L13 系列 | `docs/firmware/failures/README.md` | 多数是落点/构建/写保护类工程失败；只有 L8/L9/L12 有通道级机制 | 部分：工程失败不应拿来给通道判死 |
| S35 空钩真机通过 | SUMMARY / `archive/handoff/HANDOFF-S3.md` | 没有 build 产物、没有照片号、没有复现记录 | 能：查 `build/` 是否有 S35 包；没有就降级 D |
| S60 dir0–3/7/20 | `failures/README.md` | 表内自己写"无记录" | 不能；标未测即可 |

### 3.2 与 STATUS / 当前代码冲突

| 编号 | 冲突 | 两边说法 | 判定/建议 |
| :-- | :-- | :-- | :-- |
| X-01 | 上传器入口 `0x60479960` vs `0x60479980` | `docs/map/hook-sites.md` 表：`0x60479960` 原字节 `43 08 47 0C 96`；`s72a-hook-test.md`：真入口是 `0x60479980`，`0x60479960` 是上一函数尾，整体偏 0x20 | **当前 decoded bin 反汇编不支持 S72a**：`0x60479960` 正是 `43 08 47 0C 96` 序言；`0x60479980` 落在指令中段。S71/S72 死因另有其因（S72 头注自述 S72d 重放正常、S79 证入口执行，问题在蹦床代码）。以 decoded bin 为准复核 hook-sites；若 S72a 用的是另一份 decode，注明来源 |
| X-02 | `0x60DB0000` 是否装载 | S4 §8.5"已在段内"；exec-map"`0x60DA5000` 后未拷贝"；S35 无一手记录 | **未复核**。按段表 used_end=`0x60DA5000`，`0x60DB0000` 不在拷贝范围，更可能"未装载"。需用 `tools/execmap.py` + 装载日志确认 |
| X-03 | `0x60DA4E08` 可用性 | `docs/map/exec-map.md`（2026-11-15）列为"最推荐 504 B 洞、两种装载模型都会拷"；`dead-zones.md` §2：栈区、B14b/B15/B45 三次真机俯仰重启 | **以真机为准**：exec-map 该条应标作废；任何新桩位不得只看"文件里有洞" |
| X-04 | SUMMARY 的"全面证伪" | `docs/archive/one-offs/SUMMARY.md`：HSL/六轴/矩阵/"每档独立影调/颜色"全部证伪、色度标准档只读 k=0、tone 每档只有 Portrait 独立 | **过度概括**：矩阵、每档 tone、每档色度已被 B51/B59/B68/B69 真机推翻；HSL 标准档与六轴标准帧仍死。SUMMARY 只能作 2026-11-15 时点史料 |
| X-05 | "标准档只读 k=0" | S15 真机 vs B68/B69 每档色度 | **条件不同**：旧结论描述默认块路径；B68/B69 走出口链 slot1。引用必须带"默认路径"限定 |
| X-06 | S72a 的 +0x20 修正 | 同上 X-01 | 见 X-01；这是本索引里最该先裁定的一条 |
| X-07 | `0x601ADE04` 旧 PASS 是否可复用 | 旧文把它当通用口袋；dead-zones §5 限定为矩阵路径，HSL 门用它会花屏/重启 | **旧 PASS 不继承**；按路径标注，不写成"已验证口袋" |

### 3.3 可复用但未进当前 map

| 材料 | 可复用什么 | 为什么没进 | 建议落点 |
| :-- | :-- | :-- | :-- |
| `docs/analysis/preview-penf.md` | "共享应用层、各自传输层"；应用层发布全部 profile；preview/recview 与 still 共 converter，recording/compact 各自 | 是 PEN-F 结论，E-M10 II 链路不同；地址不可搬 | P4.1 四路径验收的判据来源（`P4.1-ACCEPTANCE.md` §4/§7） |
| `docs/analysis/tone-second-stage.md` | 27 个采样索引、单点无效的判据、三条可证伪预言 | 当前 map 只记了链路，没把"哪些表项会被读"写成验收判据 | map tone 链说明 + 验收假通过防线 |
| `docs/analysis/chroma-limits.md` | 100 B 块的数学作用、16 点表达力上限（~90% 已用掉） | 属"能力上限"分析，不是地址表 | P4 look 规格的上限声明 |
| `docs/analysis/matrix-chroma.md` | "矩阵不是偏暗原因"、四档矩阵逐元素对照、保守候选 | 矩阵已冻结，未进 P4 文档 | P4 矩阵冻结依据 |
| `docs/color/hsl-upload-test.md` | 假结构布局、门控、离线跑法（可复现） | 结论是"ISP 不消费"，已判死 | 只作方法参考，不再当通道候选 |
| `docs/analysis/guard-probe-design.md` | 写后自检（H1/H2、32 B 环形记录、tick 区分"跳过/写成功"） | 未上机 | P4 T0/LOOKS 的自检模板 |
| `docs/analysis/infra-plan.md` | `CONFIG.BIN`/`DIAG.BIN` 定长头 + 变长段格式 | 与 P4 `LOOKS.BIN` 目的重叠，未选它 | 可裁剪后作为 LOOKS 失败诊断的备选 |
| `docs/analysis/n-key-source.md` | key 塌缩链、无"菜单→key"表 | 已进 P4.0 解释，但没进 map 的键表文档 | map 键表/EXIF 链说明 |
| `docs/analysis/acceptance-22.md` | 22 场景 × 4 张的验收法、三层判读 | 属旧代验收，P4 另起 | P4.1 最终验收引用 |

## 4. 最值得复核的 10 条

| # | 条目 | 为什么现在值得 | 复核成本 | 方法与产物 |
| :-- | :-- | :-- | :-- | :-- |
| 1 | X-01 上传器入口 `0x60479960` vs `0x60479980` | 所有以 `0x60479960` 为钩子的包、文档都依赖它；S72a 的修正是本索引里最可能的"假纠正" | 低：两条反汇编 + 查 S72d/S79 记录 | `mn10300_dis` 两段；产出"入口裁定"一页，回写 hook-sites 注 |
| 2 | X-02 `0x60DB0000` 是否装载 | 决定 S35"空钩真机通过"是否成立，也决定该洞能否再用 | 低：段表 + execmap + 装载日志 | 用 `tools/execmap.py` 核 used_end；查 `build/` 有无 S35 包 |
| 3 | X-03 `0x60DA4E08` 是否可用 | map 内部矛盾；新桩位选择会直接踩 | 低：dead-zones + 三次重启包记录 | 在 exec-map 该条加"作废/真机否定"标注 |
| 4 | S35 无一手记录 | 防止"真机通过"继续被引用 | 极低：查 build 目录 | 若找不到包，降级为"未证"，SUMMARY 加注 |
| 5 | X-04 SUMMARY 过度概括 | 旧文仍在仓库顶层，最容易被后来者当事实 | 中：重写一段结论 + 指向 STATUS | 在 SUMMARY 顶部加"已被 STATUS 取代"的具体条目表 |
| 6 | X-05 色度 k=0 的条件化 | 影响"每档色度是否已通"的表述，也影响 P4 色度验收 | 低：加路径限定 | 在 S4/S15 旧文与 STATUS 引用处统一写"默认路径" |
| 7 | T-02 18% 灰索引 22 vs `index-def` 定不出 | tone 数值虽冻结，但解释链仍有分歧；影响后续任何 tone 反演 | 中：对照 L36/L39 与 L58 数据 | 一页"索引刻度：已知/未知"说明 |
| 8 | P-03/P-05 预览 L1 与按档 fix | P4 预览验收前必须知道哪条是真路，哪条只是推理 | 中：离线复算 + 一次真机 | 先离线对 `0x604B9EBF` 三级优先做字节级复核 |
| 9 | B61–B67 机制缺口 | 若未来重开色度槽位，需要知道当年为何败 | 中：逐包对 B68 写点 | 一张"包→改动地址→崩法"对照表 |
| 10 | X-07 `0x601ADE04` 路径限定 | 防止再被当通用口袋 | 低：引用 dead-zones §5 | 在桩位候选表加"仅矩阵路径"列 |

## 5. 与当前 map 的对账规则

1. **优先级**：真机 > 静态已证 > 静态推断 > 模拟（仅信息性）> 文档自述。
2. **旧文引用**：必须带包 sha / 照片号 / PC / 字节串之一；没有就写"文档自述，未复核"。
3. **地址**：新增任何地址前查四性质（文件存在、被映射、可执行、无引用），并标机型；其他机型地址只作方法参考。
4. **条件化**：同一结论若只对某条路径成立，引用时把路径写全（标准/ART/预览/录制/compact）。
5. **判死用语**：区分"没接上 / 门没开 / 被覆盖 / 不存在"；"改了没反应"不自动等于"不存在"。

## 6. 复现与读取清单

### 6.1 本索引用到的只读命令

```bash
# 文档清单与标题
ls docs/color docs/analysis docs/firmware/beta
# 抽取结论段（本索引用 python 生成 .tmp/t65_concl.txt，再读）
# 反汇编上传器两段（核 X-01）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off $((0x60479960-0x60021020)) --len 40
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off $((0x60479980-0x60021020)) --len 30
```

### 6.2 已读文档分组

- **交接/总览**：`HANDOFF-S3`（archive）、`HANDOFF-S4`、`HANDOFF-S5`、`HANDOFF-S6`、`SUMMARY`、`STATUS-2026-11-16/18/19`、`STATE-2026-11-16`。
- **tone/矩阵/色度/HSL**：`color/tone-calibration`、`tone-pointer`、`tone-table-8slots`、`matrix-reader`、`matrix-ctx`、`chroma-selector`、`chroma-curve`、`hsl-gate`、`hsl-runtime`、`hsl-upload-test`、`hsl-writer`。
- **预览/EXIF/键**：`analysis/preview-penf`、`preview-real-path`、`preview-tone-dispatch`、`preview-flatten`、`n-key-source`、`tone-second-stage`。
- **卡/模拟器/桩位**：`analysis/sd-file-api`、`omemu-patch-format`、`m1-probe`、`dead-zones`、`exec-map`、`toolkit-2026-11-22`。
- **实验记录**：`s72-fourlooks`、`s72a-hook-test`、`s73-hsl-only`、`s75-hsl-gate`；`firmware/PACKAGES.md`、`firmware/failures/README.md`。

---

> 本文件只做索引，不替代任何一手记录；条目冲突时以 §5 的优先级重查，不以本文件裁决。
