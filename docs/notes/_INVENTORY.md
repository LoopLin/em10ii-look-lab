# 文档盘点（自动生成，勿手改）

> 生成时间 2026-12-05 01:05 · 共 897 篇 md（不含 .tmp/.tools）

标签：`NOTES`=子系统库 · `RELEASE`=版本快照 · `ARTICLE`=文章 · `FW`=固件 · `ANALYSIS`=专题分析 · `REFS`=第三方摘要 · `MAP`=地图台账 · `COLOR`=色彩资产 · `PLUGIN`=插件 · `CHECK`=检查单 · `PLAN`=计划 · `RESEARCH`=研究 · `DOC`=文档根 · `ROOT`=仓库根 · `OTHER`=其他

## ANALYSIS — 专题分析（含外部项目摘要）（35 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/analysis/future-needs-2026-11-18.md` | 274 | 2026-11-18 | 未来还需要什么（2026-11-18） |
| `docs/analysis/chroma-gap.md` | 219 | 2026-11-21 | 四档 look 的实机色度差距（ΔE00 实测，离线） |
| `docs/analysis/chroma-limits.md` | 277 | 2026-11-21 | 每档色度块的能力上限（纯离线静态 + 离线拟合） |
| `docs/analysis/dial-probe.md` | 204 | 2026-11-21 | tone 拨盘探针 L37（离线设计与静态验证） |
| `docs/analysis/guard-probe-design.md` | 455 | 2026-11-21 | 写后自检守卫（guard probe）设计 |
| `docs/analysis/l58-sawtooth.md` | 30 | 2026-11-21 | L58 锯齿探针：索引标定与离线候选 |
| `docs/analysis/matrix-chroma.md` | 195 | 2026-11-21 | 矩阵与色度：四档 3×3 的误差、候选与落点 |
| `docs/analysis/shot-ledger.md` | 47 | 2026-11-21 | 真机拍摄台账（自动生成） |
| `docs/analysis/tone-control-bend.md` | 158 | 2026-11-21 | tone-control 弯曲（E120 ↔ E-P7 `0x6034ff93` 同构分析） |
| `docs/analysis/tone-plan.md` | 53 | 2026-11-21 | tone 轴下一步：用一次真机探针把"表的权重"量出来 |
| `docs/analysis/tone-second-stage.md` | 172 | 2026-11-21 | tone 第二级：表值与原值在哪儿混合（静态定位） |
| `docs/analysis/acceptance-22.md` | 61 | 2026-11-22 | 22 场景验收（正式版前的最后一道） |
| `docs/analysis/boot-map.md` | 223 | 2026-11-22 | boot-map：复位链、可执行区与桩位复核 |
| `docs/analysis/chroma-joint.md` | 183 | 2026-11-22 | 四档胶片 look：矩阵 + 色度曲线的联合重拟合（离线） |
| `docs/analysis/index-def.md` | 109 | 2026-11-22 | tone 表输入索引模型：L58 锯齿探针标定（i_true = a·i_model + b） |
| `docs/analysis/infra-plan.md` | 111 | 2026-11-22 | 基础设施方案：一次刷机，之后靠卡上文件迭代 |
| `docs/analysis/omemu-patch-format.md` | 151 | 2026-11-22 | om-emu 补丁格式：我们的 `blk N:0xOFF=HEX` 如何映射 |
| `docs/analysis/preview-fix.md` | 93 | 2026-11-22 | 预览取表指针补丁（preview fix）——一页说明 |
| `docs/analysis/preview-flatten.md` | 118 | 2026-11-22 | E-M10 II 实时取景"偏平"定位（纯静态分析） |
| `docs/analysis/preview-penf.md` | 356 | 2026-11-22 | PEN-F：预览/EVF 与成片为什么是同一套色彩 —— hook 拓扑与可迁移结论 |
| `docs/analysis/preview-permode.md` | 143 | 2026-11-22 | 预览分档取表桩：`PREVIEW_PERMODE.BIN` |
| `docs/analysis/preview-real-path.md` | 361 | 2026-11-22 | 预览链真实路径：tone 表在哪交给硬件，为什么我们的补丁改不到预览 |
| `docs/analysis/preview-tone-dispatch.md` | 249 | 2026-11-22 | 预览 tone 分派器：`0x604B9CC3` 的真相（调用者 / d0 来源 / 档位映射） |
| `docs/analysis/prior-art-mapping.md` | 75 | 2026-11-22 | 先例对照：Caduceus(E-P7) 与 PEN-F 项目 → 我们（E-M10 II） |
| `docs/analysis/sd-file-api.md` | 459 | 2026-11-22 | SD 卡文件读写 API —— 静态定位报告 |
| `docs/analysis/m1-probe.md` | 433 | 2026-11-23 | M1 探针包 —— E-M10 II 一次开机带回 fileif 三问 |
| `docs/analysis/n-key-source.md` | 395 | 2026-11-23 | N 档 key 溯源：为什么 Natural 也报 key=1 |
| `docs/analysis/prior-art-notes.md` | 141 | 2026-11-26 | 先例项目台账（prior art notes） |
| `docs/analysis/NUMERIC-AUDIT-2026-11-27.md` | 98 | 2026-11-27 | 数值进制审计（2026-11-27） |
| `docs/analysis/S4-CORRECTIONS-2026-11-28.md` | 55 | 2026-11-28 | 第四代旧结论勘误（2026-11-28 复核） |
| `docs/analysis/SESSION-2026-11-28.md` | 87 | 2026-11-28 | 2026-11-28 复盘：HSL 为什么没通，今天证伪了什么 |
| `docs/analysis/toolkit-2026-11-22.md` | 48 | 2026-11-28 | 逆向工具四件套（2026-11-22）——一页总账 |
| `docs/analysis/legal-risk-audit.md` | 116 | 2026-11-30 | 法律 / 版权 / 侵权风险审计（2026-11-22） |
| `docs/analysis/license-provenance.md` | 94 | 2026-11-30 | 代码来源审计与协议结论（2026-11-22） |
| `docs/analysis/0101-tail-unmapped.md` | 222 | 2026-12-05 | 0x0101 资源块尾部 8.8 MB 零区：运行时到底能不能读？ |

## ARTICLE — 对外文章（4 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/articles/2026-12-01-firmware-reverse-record-ch1.md` | 225 | 2026-12-03 | 给一台 2015 年的奥林巴斯改色彩：一次完整的固件逆向记录 |
| `docs/articles/2026-12-01-firmware-reverse-record-ch2.md` | 227 | 2026-12-03 | 给一台 2015 年的奥林巴斯改色彩（第二章）：一档一套，以及为什么"改对"比"找到"难 |
| `docs/articles/2026-12-03-firmware-reverse-record-ch3.md` | 217 | 2026-12-03 | 给一台 2015 年的奥林巴斯改色彩（第三章）：三条通道，以及还没走通的那一条 |
| `docs/articles/README.md` | 16 | 2026-12-03 | 文章系列：给一台 2015 年的奥林巴斯改色彩 |

## COLOR — 色彩资产与对比图（206 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/color/hs-curves.md` | 123 | 2026-11-11 | 高光 / 阴影（H/S）曲线实测 |
| `docs/color/chroma-selector.md` | 117 | 2026-11-12 | 色度曲线是怎么被选中的（2026-11-11） |
| `docs/color/tone-family-44.md` | 48 | 2026-11-12 | 真正被上传的 tone：44 张表 → 三通道合成 → 256×u32 |
| `docs/color/chroma-curve.md` | 95 | 2026-11-15 | 色度曲线通道（chroma curve）——直出色彩的第一个真挂点 |
| `docs/color/fuji-looks.md` | 50 | 2026-11-15 | 富士 11 个观感的离线分析 |
| `docs/color/look-spec-astia.md` | 118 | 2026-11-15 | astia — 固件观感规格（tone 表 + 色度块） |
| `docs/color/look-spec-bleach-bypass.md` | 120 | 2026-11-15 | bleach bypass — 固件观感规格（tone 表 + 色度块） |
| `docs/color/look-spec-eterna.md` | 118 | 2026-11-15 | eterna — 固件观感规格（tone 表 + 色度块） |
| `docs/color/look-spec-reala-ace.md` | 118 | 2026-11-15 | reala ace — 固件观感规格（tone 表 + 色度块） |
| `docs/color/per-mode-look.md` | 90 | 2026-11-15 | 每条画质模式到底「差」在哪（修正版） |
| `docs/color/permode-scalars.md` | 438 | 2026-11-15 | 每档 colorTone（对比度 / 彩度 / 清晰度 / 灰阶）从设置到 ISP —— 静态分析报告 |
| `docs/color/raw-sim-feasibility.md` | 39 | 2026-11-15 | 电脑侧 RAW→JPG 复现：可行性实测（第一轮） |
| `docs/color/raw-sim.md` | 200 | 2026-11-15 | ORF RAW → 相机 JPG 复现链路：精度与可用性 |
| `docs/color/tone-calibration.md` | 96 | 2026-11-15 | tone 表口径定案：**显示值域**，索引按白点归一（2026-11-15，静态拟合，证据等级：强静态） |
| `docs/color/tone-table-8slots.md` | 101 | 2026-11-15 | 168 个指针的 8 项到底是什么 |
| `docs/color/wb-gap.md` | 329 | 2026-11-15 | JPG 白平衡 vs ORF cam_mul：缺口在哪（以及不在哪） |
| `docs/color/hsl-gate.md` | 623 | 2026-11-17 | HSL 门控与真实数据结构（E-M10 II 固件静态分析） |
| `docs/color/hsl-phase1.md` | 88 | 2026-11-17 | 阶段一：10 条 HSL 槽位的写入者（找到了） |
| `docs/color/hsl-upload-test.md` | 215 | 2026-11-17 | 10 条 HSL 槽位能不能喂进 ISP 上传通道 —— 离线模拟器实测 |
| `docs/color/hsl-writer.md` | 294 | 2026-11-17 | HSL 十条指针槽（out+0x1434…+0x1458）写入者调查 |
| `docs/color/look-spec-matrix.md` | 271 | 2026-11-17 | tone + 3×3 矩阵 + 色度块：四套 look 重算与矩阵编码 |
| `docs/color/matrix-ctx.md` | 325 | 2026-11-17 | M_ctx 追查：`settings+0x4788` 的写入点、初值与乘法语义 |
| `docs/color/matrix-reader.md` | 485 | 2026-11-17 | 0x605ECECA 的 8 个 3×3 色彩矩阵：谁读、写到哪、字段怎么排 |
| `docs/color/sixaxis.md` | 230 | 2026-11-17 | 六轴色相/饱和度（E-M10 II，TruePic VII）静态逆向报告 |
| `docs/color/tone-pointer.md` | 512 | 2026-11-17 | 0x60600920 tone 指针表：结构、索引路径、五档归属与「四档分家」结论 |
| `docs/color/wb-tint.md` | 231 | 2026-11-17 | 机内 JPG 中性区偏蓝：谁的账，以及矩阵里要不要补 R |
| `docs/color/kodak-looks.md` | 156 | 2026-11-18 | 柯达胶片 look · 从 RawTherapee HaldCLUT 反推 |
| `docs/color/hw-calibration-2026-11-21.md` | 80 | 2026-11-21 | 真机标定（2026-11-21，Y1 固件） |
| `docs/color/C-CHROMA-REPRO.md` | 160 | 2026-11-24 | C 依赖色度曲线：独立复现与审计（t117） |
| `docs/color/C-DEPENDENT-CHROMA.md` | 195 | 2026-11-24 | P1：C 依赖色度曲线 v1（离线候选） |
| `docs/color/CHROMA-RESIDUAL-MP.md` | 285 | 2026-11-24 | M/P 色度残差：亮度段 × 色相族分解，16 点折线与 12 区 HSL 的量化边界 |
| `docs/color/FOUR-LOOK-AUDIT-2.md` | 139 | 2026-11-24 | 四配方差分/残差/标量复审（t115）— 修正后 |
| `docs/color/FOUR-LOOK-AUDIT.md` | 221 | 2026-11-24 | 四配方差分 / 残差分组 / 标量扫描 — 交叉审核（t111） |
| `docs/color/FOUR-LOOK-DIFF.md` | 214 | 2026-11-24 | 同 ORF 四配方差分（V / N / M / P）— 固定项 vs 场景项 |
| `docs/color/LOOK-SCALARS.md` | 58 | 2026-11-24 | LOOK-SCALARS — colorTone k22–k25 相邻标量扫描（t110） |
| `docs/color/LUT-ASSET-AUDIT.md` | 191 | 2026-11-24 | LUT 资产与输入域审计（t95） |
| `docs/color/MATRIX-RESIDUAL-MP.md` | 230 | 2026-11-24 | M/P 矩阵层残差分解（24 色块口径） |
| `docs/color/OFFLINE-LAYER-REPORT.md` | 197 | 2026-11-24 | 离线逐层残差报告：M/P 的 LUT/域、tone、matrix、chroma |
| `docs/color/OMEMU-DYNAMIC-PROBE.md` | 124 | 2026-11-24 | om-emu 动态颜色字段命中测试（t112）——负结果 |
| `docs/color/RAWPIPE-CROP-FIX.md` | 156 | 2026-11-24 | 竖拍取景框裁切修复（t103） |
| `docs/color/RESIDUAL-GROUPS.md` | 270 | 2026-11-24 | Vivid 残差分组：固定函数形态 vs 场景相关 |
| `docs/color/TONE-RESIDUAL-MP.md` | 195 | 2026-11-24 | M/P 档 tone 层残差分解：256 点表、27 节点、弯曲、第二级 |
| `docs/color/VIVID-BASE-AUDIT-2.md` | 191 | 2026-11-24 | Vivid 基座修正复审（AUDIT-2） |
| `docs/color/VIVID-BASE-AUDIT.md` | 210 | 2026-11-24 | Vivid 基座与独立复现的交叉审核（t102） |
| `docs/color/VIVID-BASE-FIT.md` | 506 | 2026-11-24 | 相机 Vivid 基座第一版（E-M10 II，目标：OM Workspace Vivid 导出）— 拟合与留出报告 |
| `docs/color/VIVID-BASE-REPRO.md` | 211 | 2026-11-24 | VIVID 基座复现与参数敏感性验证（t101） |
| `docs/color/fuji-lut-plan.md` | 75 | 2026-11-24 | 富士 LUT 复刻：怎么做的、我们能抄到什么 |
| `docs/color/look-fit-four.md` | 552 | 2026-11-24 | 四款胶片 look 的相机内拟合（E-M10 II）— 训练/验证报告 |
| `docs/color/C-CHROMA-AUDIT.md` | 108 | 2026-11-25 | C 依赖色度曲线：候选与独立复现的交叉审核（t118） |
| `docs/color/HSL-A-PLAN.md` | 157 | 2026-11-25 | HSL-A′ 方案：直接给 publisher A 塞 HSL |
| `docs/color/HSL-A-V3.1-AUDIT.md` | 109 | 2026-11-25 | HSL-A′ v3.1 审计：FAIL（d2 仍未修） |
| `docs/color/HSL-A-V3.1.md` | 160 | 2026-11-25 | HSL-A′ v3.1：REAL 表 + 零 MMIO |
| `docs/color/HSL-A-V3.2-AUDIT.md` | 119 | 2026-11-25 | HSL-A′ v3.2 审计：PASS_WITH_FINDINGS（F1 已修） |
| `docs/color/HSL-A-V3.2.md` | 147 | 2026-11-25 | HSL-A′ v3.2：REAL 表 + 零 MMIO + 桩尾 d2 契约 |
| `docs/color/HSL-BIT16-WRITER.md` | 210 | 2026-11-25 | HSL bit16 写者 `0x604B9F6F` 条件链审计 |
| `docs/color/HSL-CONSISTENCY-AUDIT.md` | 151 | 2026-11-25 | HSL 历史文档一致性审计（地址 / 字段 / 结论矛盾清单） |
| `docs/color/HSL-DIRTY-TRIGGER.md` | 226 | 2026-11-25 | HSL 发布后 dirty 触发与 uploader 放行（t139） |
| `docs/color/HSL-GATE-INJECT.md` | 327 | 2026-11-25 | 标准档 HSL 开闸：最小上下文/对象注入设计（t138） |
| `docs/color/HSL-GATE2-AUDIT.md` | 153 | 2026-11-25 | HSLGATE2 计数器探针审计（t149） |
| `docs/color/HSL-GATE2-RESULT.md` | 44 | 2026-11-25 | HSLGATE2 计数器结果（2026-11-25） |
| `docs/color/HSL-H0-TRIGGER.md` | 251 | 2026-11-25 | HSL-H0 触发路径审计：标准档为什么不进选择器，有没有真入口 |
| `docs/color/HSL-H0H1-AUDIT.md` | 227 | 2026-11-25 | HSL-H0/H1 交叉审核：触发路径与传播链 |
| `docs/color/HSL-H1-PROPAGATION.md` | 254 | 2026-11-25 | HSL-H1：发布 → 描述符 → ISP 传播链与 mask 兼容性审计 |
| `docs/color/HSL-I1-LIBSIM.md` | 83 | 2026-11-25 | HSL_I1：构建、om-emu 与 libsim ABI 检查 |
| `docs/color/HSL-ISP-CONSUME.md` | 120 | 2026-11-25 | ISP 是否消费标准档 HSL 页：页头 / 槽位判据 |
| `docs/color/HSL-MASK-WRITE-TEST.md` | 137 | 2026-11-25 | A4 定论：consumer `0x604790A2` 在 mask≠0 时**会**写 `dst+0x3F8` |
| `docs/color/HSL-P1-H1H2-AUDIT.md` | 230 | 2026-11-25 | HSL H1 / H2 / BOTH 三包差异与 verifier 复核（t147） |
| `docs/color/HSL-P1-H1H2.md` | 103 | 2026-11-25 | HSL-P1 H1/H2/BOTH 的 libsim 栈映射修复与三包验证（t146） |
| `docs/color/HSL-P1-PROBE.md` | 232 | 2026-11-25 | HSL-P1：标准档 vs ART/Color Creator 的只读页探针（设计） |
| `docs/color/HSL-P1B-AUDIT.md` | 290 | 2026-11-25 | HSL P1b 链式探针：独立门禁裁决与实现审计 |
| `docs/color/HSL-P1B-PROBE.md` | 204 | 2026-11-25 | HSL P1b 链式探针（t128 设计 → t133 构建 f9c8545c） |
| `docs/color/HSL-P1C-PROBE.md` | 317 | 2026-11-25 | P1C 标准档 HSL 只读仪表包（设计稿 · t143 按字节裁决） |
| `docs/color/HSL-PAGE-AUDIT.md` | 195 | 2026-11-25 | HSL 页选择 / P1 探针交叉审核 |
| `docs/color/HSL-PAGE-SELECT.md` | 171 | 2026-11-25 | HSL 标准档页选择静态审计（HSL-PAGE-SELECT） |
| `docs/color/HSL-SECOND-CONSUMER.md` | 137 | 2026-11-25 | HSL 第二条消费者 `0x604B4DCA` 审计 |
| `docs/color/HSL-TABLE-SOURCE.md` | 153 | 2026-11-25 | HSL 表源审计：`0x605F0798`（平表）vs `0x605F5A64`（真表） |
| `docs/color/ISP-HSL-PAGES.md` | 163 | 2026-11-25 | ISP HSL 页头与槽位静态普查 |
| `docs/color/OMEMU-HSL-MODES.md` | 75 | 2026-11-25 | om-emu 模式盘扫描：HSL 路径仍不执行 |
| `docs/color/HSL-41C-420-AUDIT.md` | 90 | 2026-11-26 | t201 复审：41C / 420 全块与非法指针覆盖 |
| `docs/color/HSL-41C-420-COVERAGE.md` | 119 | 2026-11-26 | 41C / 420 tone 页上传：全块与非法指针覆盖（t200，libsim） |
| `docs/color/HSL-41C-OPTIONS.md` | 190 | 2026-11-26 | HSL-41C-OPTIONS — out+0x41C 三方案静态可行性 |
| `docs/color/HSL-A4.md` | 42 | 2026-11-26 | HSL-A4：A3 时序 + 12×24 极值注入 |
| `docs/color/HSL-A5.md` | 35 | 2026-11-26 | HSL-A5：A4 的门修正（mask≠0 置 bit16） |
| `docs/color/HSL-A6.md` | 37 | 2026-11-26 | HSL-A6：一次性 publish（绕过初始 mask 门） |
| `docs/color/HSL-ART-P01-AUDIT.md` | 175 | 2026-11-26 | HSL-ART-P0.1 只读仪表审计 |
| `docs/color/HSL-ART-P01-DESIGN.md` | 176 | 2026-11-26 | HSL-ART-P0.1 只读仪表设计（selector / bit16 / 真 dirty / U1） |
| `docs/color/HSL-ART-P01B-AUDIT-2.md` | 125 | 2026-11-26 | HSL-ART-P0.1B-rev 复审（t194 / miss→hit 与 model notes） |
| `docs/color/HSL-ART-P01B-AUDIT-3.md` | 86 | 2026-11-26 | P0.1B-rev2 复审：同进程两连 H-S（t199） |
| `docs/color/HSL-ART-P01B-AUDIT.md` | 120 | 2026-11-26 | P0.1B（HSL-ART-P01B）独立审计 |
| `docs/color/HSL-ART-P01B-BUILD.md` | 175 | 2026-11-26 | HSL-ART-P0.1B 构建报告（t189 修正版：计数不覆盖、H-S 门控） |
| `docs/color/HSL-ART-PATH.md` | 162 | 2026-11-26 | ART 的 HSL 真实路径：selector、对象布局与消费者（t178） |
| `docs/color/HSL-B-P0-PROBE.md` | 296 | 2026-11-26 | B0-P0 只读探针规范：ART / Color Creator 下 `O = *(ctx+0x3C0)` 是否非 0 |
| `docs/color/HSL-B-P1-AUDIT.md` | 351 | 2026-11-26 | HSL B0-P1 只读探针审计（t165） |
| `docs/color/HSL-B-P1-PROBE.md` | 185 | 2026-11-26 | HSL-B-P1：B0-P1 只读 ART 上下文探针（rec=*(ctx+4) 的家族字节） |
| `docs/color/HSL-B-P1-RESULT.md` | 78 | 2026-11-26 | HSL-B-P1 真机结果（2026-11-26） |
| `docs/color/HSL-B3-P0-AUDIT-2.md` | 197 | 2026-11-26 | HSL B3-P0 复审（t176）：F1 修复与 hit→miss 序列 |
| `docs/color/HSL-B3-P0-AUDIT.md` | 180 | 2026-11-26 | HSL B3-P0 三钩只读探针审计（t174） |
| `docs/color/HSL-B3-P0-DESIGN.md` | 222 | 2026-11-26 | HSL-B3 P0 只读探针契约（H1 / selector / d3 三钩 + EXIF 采集） |
| `docs/color/HSL-B3-P0-PROBE.md` | 123 | 2026-11-26 | HSL B3-P0 构建记录（三钩只读联动探针 + APP1 96 B 行） |
| `docs/color/HSL-B3-P0-RESULT.md` | 83 | 2026-11-26 | HSL B3-P0 真机结果（2026-11-26） |
| `docs/color/HSL-B3-STRUCT.md` | 144 | 2026-11-26 | B3 结构注入：V/N/M/P 影像风格 HSL 载体分层方案 |
| `docs/color/HSL-CC-ART-AUDIT.md` | 215 | 2026-11-26 | HSL CC / ART 路径交叉审核（t179） |
| `docs/color/HSL-CC-PATH.md` | 175 | 2026-11-26 | CC 的 HSL 真实路径：ucColorCreatorHue/Sat → 100 B 系数块 → consumer |
| `docs/color/HSL-CONSUMER-CANDIDATE.md` | 142 | 2026-11-26 | 定性 `0x604AB437`：族 0（V/N/M/P 影像风格族）的 HSL 记录/mask 写入者（不是巧合） |
| `docs/color/HSL-CONSUMER-SWEEP.md` | 171 | 2026-11-26 | HSL 消费者普查：100 B CC 块与 12×24 记录还有没有别的读者 |
| `docs/color/HSL-FOUR-SLOT-AUDIT.md` | 168 | 2026-11-26 | 四槽 HSL 静态结论 / 单槽对象设计 / 表复制 交叉审核 |
| `docs/color/HSL-LOOK-CACHE.md` | 172 | 2026-11-26 | look 对象缓存有效位 / 版本 / dirty 普查 |
| `docs/color/HSL-LOOK-LIFECYCLE-AUDIT-2.md` | 101 | 2026-11-26 | HSL-LOOK-LIFECYCLE 修订设计审计（t224） |
| `docs/color/HSL-LOOK-LIFECYCLE-AUDIT-3.md` | 113 | 2026-11-26 | look 生命周期探针 v3 复审（t228） |
| `docs/color/HSL-LOOK-LIFECYCLE-AUDIT-4.md` | 168 | 2026-11-26 | HSL-LOOK-LIFECYCLE-AUDIT-4 — v3.1 独立复审 |
| `docs/color/HSL-LOOK-LIFECYCLE.md` | 248 | 2026-11-26 | HSL-LOOK-LIFECYCLE — 非 HSL 的 look 生命周期探针（v3，按 t224 F1–F8 修订） |
| `docs/color/HSL-LOOK-PROBE.md` | 176 | 2026-11-26 | HSL-LOOK 只读探针设计：V/N/M/P 在“look 安装/参数构建”阶段改了哪些字段 |
| `docs/color/HSL-OBJ30-SETTINGS.md` | 151 | 2026-11-26 | obj+0x30 的设置来源与 V/N/M/P 五码归属（只读静态） |
| `docs/color/HSL-P01B-TWO-PASS-TRAMPOLINE.md` | 118 | 2026-11-26 | P0.1B：同一进程内连续两次 H-S（真 miss→hit，trampoline，t198） |
| `docs/color/HSL-P02-AUDIT.md` | 129 | 2026-11-26 | HSL P0.2（V/N/M/P 族 writer 只读探针）独立审计 |
| `docs/color/HSL-P02-PROBE.md` | 142 | 2026-11-26 | HSL P0.2 只读探针：V/N/M/P 族 writer `0x604AB437` 的读数设计 |
| `docs/color/HSL-P02B-41C-AUDIT.md` | 175 | 2026-11-26 | HSL-P02B 与 41C A/B/C 审计（t193） |
| `docs/color/HSL-P02B-AUDIT-2.md` | 217 | 2026-11-26 | HSL-P02B-rev 复审（t208） |
| `docs/color/HSL-P02B-CAPS.md` | 77 | 2026-11-26 | HSL-P02B 能力 profile（t202） |
| `docs/color/HSL-P02B-WRITER-AUDIT.md` | 213 | 2026-11-26 | HSL-P02B-writer-only 复审（t210） |
| `docs/color/HSL-P02B-WRITER.md` | 113 | 2026-11-26 | HSL P0.2B-writer-only 探针（HSL_P02B_W，t209） |
| `docs/color/HSL-STD-FILTER-PATH.md` | 170 | 2026-11-26 | V/N/M/P 影像风格族的 HSL 写者 `0x604AB437`：参数集滤镜路径能不能当载体 |
| `docs/color/HSL-STD-VS-CC.md` | 126 | 2026-11-26 | V/N/M/P 影像风格 vs Color Creator：HSL 差异矩阵与判定方案 |
| `docs/color/HSL-TABLE-COPY.md` | 193 | 2026-11-26 | HSL REAL 表布局与整表复制可行性（独立复核） |
| `docs/color/HSL-THREE-STEP-AUDIT.md` | 143 | 2026-11-26 | HSL-THREE-STEP-AUDIT — 对《标准帧“缺 data / dirty / gate”的反证》的独立复核 |
| `docs/color/HSL-THREE-STEP-CONFIRM.md` | 153 | 2026-11-26 | HSL-THREE-STEP-CONFIRM — 标准帧“缺 data / dirty / gate”的反证 |
| `docs/color/HSL-UPLOADER-GATE-AUDIT.md` | 136 | 2026-11-26 | HSL uploader 门台架审计（t197） |
| `docs/color/HSL-UPLOADER-GATE-BENCH.md` | 167 | 2026-11-26 | HSL uploader 门台架（t196） |
| `docs/color/HSL-W3-AUDIT-3.md` | 81 | 2026-11-26 | W3 v3 复审（t230） |
| `docs/color/HSL-W3-ISLAND-SCAN.md` | 104 | 2026-11-26 | W3 代码岛扫描记录（t229） |
| `docs/color/hsl-runtime.md` | 412 | 2026-11-26 | HSL 运行时：装配函数、10 个槽的真实来源、Color Creator 映射 |
| `docs/color/HSL-A-AUDIT.md` | 256 | 2026-11-27 | HSL-A′ 与 B0 对象证据交叉审核 |
| `docs/color/HSL-A10-CMD-TRACE.md` | 85 | 2026-11-27 | HSL-A10：文件服务命令追踪 |
| `docs/color/HSL-A11-STATIC-TABLE.md` | 169 | 2026-11-27 | HSL-A11：静态表 + APP1 纯内存提交 |
| `docs/color/HSL-A11-VARIANTS.md` | 106 | 2026-11-27 | HSL A11 T/G/F 三包判别（2026-11-27） |
| `docs/color/HSL-A11A-OFFLINE.md` | 89 | 2026-11-27 | HSL-A11A 离线构建与门禁 |
| `docs/color/HSL-A11D-CRASH.md` | 88 | 2026-11-27 | A11D 快门重启：无卡/有卡差异与 gate 假说 |
| `docs/color/HSL-A9-CLOSE-DESIGN.md` | 164 | 2026-11-27 | HSL-A9：JPEG close 标记包设计 |
| `docs/color/HSL-B-OBJECT.md` | 155 | 2026-11-27 | B0：HSL look 对象（`ctx+0x3C0`）侦察 |
| `docs/color/HSL-B-PLAN.md` | 159 | 2026-11-27 | HSL-B 方案：给标准档造一个 look 对象 |
| `docs/color/HSL-ENTRY-CENSUS.md` | 156 | 2026-11-27 | HSL 入口全普查（H1 是否唯一入口） |
| `docs/color/HSL-FALLBACK1-AUDIT.md` | 264 | 2026-11-27 | HSL-FALLBACK1-AUDIT — 备选 1（look 对象 O+0x10 / ds 表）交叉核对 |
| `docs/color/HSL-FALLBACK1-OBJECT-INDEP.md` | 182 | 2026-11-27 | Fallback-1：look 对象指针与 ds 表来源（独立复核） |
| `docs/color/HSL-FIRST-BUILD-TIMING.md` | 149 | 2026-11-27 | HSL look「第一次构建」的时机（t218） |
| `docs/color/HSL-FOUR-SLOT-DESIGN.md` | 181 | 2026-11-27 | HSL 单槽 look 设计（HSL_FOUR：一个 Picture Mode 槽 → REAL HSL 表 + mas |
| `docs/color/HSL-FOUR-SLOT-STATIC.md` | 153 | 2026-11-27 | 四槽 HSL 静态确认：ctx+0x3C0 写者与标准帧 d3 页选择 |
| `docs/color/HSL-GATE-CONTRACT.md` | 260 | 2026-11-27 | 标准档 HSL 开闸：publisher A 契约与 ctx+0x3C0 对象 |
| `docs/color/HSL-LOOK-INSTALL-PATH.md` | 252 | 2026-11-27 | HSL-LOOK-INSTALL-PATH — V/N/M/P look 安装链与 per-look 参数构建点 |
| `docs/color/HSL-LOOK-LIFECYCLE-AUDIT.md` | 197 | 2026-11-27 | look 生命周期探针设计审计（t215） |
| `docs/color/HSL-LOOK-PROBE-AUDIT.md` | 195 | 2026-11-27 | HSL-LOOK-PROBE-AUDIT — t211 安装链 + t212 只读探针设计复审 |
| `docs/color/HSL-OBJ30-WRITER.md` | 172 | 2026-11-27 | obj+0x30 写者与触发条件（只读静态） |
| `docs/color/HSL-OMEMU-LOOK-CACHE.md` | 154 | 2026-11-27 | HSL look 缓存：om-emu 对比结果（t220） |
| `docs/color/HSL-W3-APP1.md` | 142 | 2026-11-27 | W3：APP1-only 读数包设计（当前 look 对象） |
| `docs/color/HSL-W3-AUDIT-2.md` | 91 | 2026-11-27 | W3 v2 设计复审（t226，按 t225 修订稿） |
| `docs/color/HSL-W3-AUDIT.md` | 149 | 2026-11-27 | HSL W3 APP1-only 设计审计（t221） |
| `docs/color/HSL-W3.md` | 130 | 2026-11-27 | W3：APP1-only 读数包设计 v3（按 t221 / t226 两轮 FAIL 修订） |
| `docs/color/HSL-A11D-RUNTIME-DIFF.md` | 205 | 2026-11-28 | A11D vs stock：H1 fallback 与内存写坏定位 |
| `docs/color/HSL-A3-AUDIT.md` | 162 | 2026-11-28 | HSL-A3 复审：边界、两帧脉冲与时序 |
| `docs/color/HSL-A3-TIMING.md` | 210 | 2026-11-28 | HSL-A3 帧绑定/时序静态判定 |
| `docs/color/HSL-A3.md` | 134 | 2026-11-28 | HSL A3：真实表 + publisher A + 两帧脉冲（t256） |
| `docs/color/HSL-ARM2.md` | 56 | 2026-11-28 | HSL ARM2 — APP1 置位 → H1 看到 → 下一张 EXIF |
| `docs/color/HSL-ARM3.md` | 79 | 2026-11-28 | HSL ARM3 — 单区表 + mask + bit16 可见测试 |
| `docs/color/HSL-ARM5-FAIL.md` | 80 | 2026-11-28 | HSL_ARM5 连续快门/重启记录（2026-11-28） |
| `docs/color/HSL-B1-DESIGN.md` | 54 | 2026-11-28 | HSL B1 设计：APP1 发布、APP1 清除（无拍摄帧 token） |
| `docs/color/HSL-BASE-A-AUDIT.md` | 179 | 2026-11-28 | HSL A-direct baseline 审计（t253） |
| `docs/color/HSL-BASE-A.md` | 102 | 2026-11-28 | HSL A-direct baseline（t252） |
| `docs/color/HSL-BASE-A2-AUDIT.md` | 75 | 2026-11-28 | HSL_BASE_A2 审计：A-direct v2（真实表 + 一次性 arm） |
| `docs/color/HSL-BASE-A2.md` | 149 | 2026-11-28 | HSL A-direct v2：真实表 + 一次性 arm（t254） |
| `docs/color/HSL-CC-RECORD-AUDIT.md` | 91 | 2026-11-28 | HSL CC-record 消费者静态确认（2026-11-28） |
| `docs/color/HSL-CC-RECORD-PATH.md` | 164 | 2026-11-28 | CC 100 B 记录路线与 JPEG 保存消费者（只读普查） |
| `docs/color/HSL-CTX-POINTERS.md` | 108 | 2026-11-28 | HSL H1：obj 与 ctx+0xC 是否同一缓冲 |
| `docs/color/HSL-FALLBACK1-OBJECT.md` | 219 | 2026-11-28 | 备选 1：look 对象 `O+0x10` / ds 表的静态落点（t233） |
| `docs/color/HSL-GATE-CLEAR-TIMING.md` | 200 | 2026-11-28 | HSL gate 的清除时机（HSL-GATE-CLEAR-TIMING） |
| `docs/color/HSL-LOOK-OBJECT-MIN.md` | 233 | 2026-11-28 | HSL 备选 1：发布者 A 所需的最小 look 对象 |
| `docs/color/HSL-OUT2A4-PROOF.md` | 118 | 2026-11-28 | out+0x2A4 是不是标准档的 HSL 入口 |
| `docs/color/HSL-POSTCAP-AUDIT-2.md` | 147 | 2026-11-28 | post-capture 修订与两帧模拟复审（t247） |
| `docs/color/HSL-POSTCAP-AUDIT.md` | 258 | 2026-11-28 | HSL post-capture 清 gate 钩点与状态时序审计（t244） |
| `docs/color/HSL-POSTCAP-C1C3.md` | 164 | 2026-11-28 | post-capture 修订：C1/C3 的 JPEG 门控与 out 可得性 |
| `docs/color/HSL-POSTCAP-HOOK.md` | 136 | 2026-11-28 | HSL post-capture 清 gate 钩点（静态审计） |
| `docs/color/HSL-PUBLISHER-A-INPUT.md` | 187 | 2026-11-28 | 发布者 A（`0x604B922D`）的 Settings 输入布局 |
| `docs/color/HSL-TEN-POINTERS-LAYOUT.md` | 192 | 2026-11-28 | 十指针布局与最小连续缓冲（只读） |
| `docs/color/HSL-TIMING2-RESULT.md` | 30 | 2026-11-28 | HSL TIMING v2 — 真机结果（2026-11-28） |
| `docs/color/A-TOKEN-AUDIT.md` | 257 | 2026-11-29 | A token 交叉审计：S1/S2 与 P+0x38 bit28 |
| `docs/color/HSL-BIT28-STATIC.md` | 192 | 2026-11-29 | HSL bit28 静态追踪：`P+0x38` 是 flags 还是指针，bit28 能不能当"拍摄帧" token |
| `docs/color/HSL-CLOSE-9797-AUDIT.md` | 195 | 2026-11-29 | HSL standard close 0x604B9797 — S0I injection audit |
| `docs/color/HSL-CONSUMER-UPLOADER-AUDIT.md` | 239 | 2026-11-29 | HSL consumer / uploader 最小合法状态与表源审计 |
| `docs/color/HSL-INJECTION-SEMANTICS.md` | 110 | 2026-11-29 | HSL 注入语义与当前状态 |
| `docs/color/HSL-M0-BOOT-AUDIT.md` | 170 | 2026-11-29 | M0 开机重启审计：0x604B811D tap 是否 boot 可达 |
| `docs/color/HSL-M0-DECISION.md` | 237 | 2026-11-29 | M0 根因裁决与 M1 拆分（t274） |
| `docs/color/HSL-M0-STUB-AUDIT.md` | 295 | 2026-11-29 | HSL-M0 tap / APP1 桩 boot 安全审计 |
| `docs/color/HSL-M1A-AUDIT.md` | 160 | 2026-11-29 | HSL-M1A 审计（t276） |
| `docs/color/HSL-M1A.md` | 128 | 2026-11-29 | HSL-M1A —— tap-only 最小包（t275） |
| `docs/color/HSL-MODE-TAP-DESIGN.md` | 96 | 2026-11-29 | HSL 档位捕获设计（M0/M1/M2） |
| `docs/color/HSL-PERMODE-DESIGN.md` | 331 | 2026-11-29 | 四档常驻 HSL 偏移：设计（V/N/M/P 各一张表） |
| `docs/color/HSL-PUBLISHER-B-AUDIT.md` | 255 | 2026-11-29 | Publisher B 追踪与 S0H 重启根因审计 |
| `docs/color/HSL-PUBLISHER-B-CALLERS.md` | 196 | 2026-11-29 | Publisher B（0x604B93D8）上下游与可靠调用点 |
| `docs/color/HSL-PUBLISHER-B-TRACE.md` | 254 | 2026-11-29 | Publisher B（`0x604B93D8`）内部语义追踪 |
| `docs/color/HSL-S0J-AUDIT.md` | 142 | 2026-11-29 | HSL S0J 审计：close 支完整 out 状态最小包 |
| `docs/color/HSL-S0K-AUDIT.md` | 202 | 2026-11-29 | HSL-S0K 复审（t271） |
| `docs/color/HSL-S0K-FIXES.md` | 43 | 2026-11-29 | HSL-S0K 修订：t271 四项修复 |
| `docs/color/HSL-S0K.md` | 80 | 2026-11-29 | HSL-S0K —— close 支 + 完整 out 状态（S0J 的修复版） |
| `docs/color/HSL-STANDARD-97EB-AUDIT.md` | 197 | 2026-11-29 | 标准 V/N/P 路径 `0x604B97EB` 注入候选审计 |
| `docs/color/PROBE-LEDGER.md` | 93 | 2026-11-29 | 探针总账（2026-11-29） |
| `docs/color/S1S2-STATIC.md` | 131 | 2026-11-29 | S1/S2 键码与全按边沿（静态） |
| `docs/color/ART-HOST-MATRIX.md` | 96 | 2026-11-30 | 14 个 ART 的 recipe 宿主矩阵 |
| `docs/color/INDEX.md` | 101 | 2026-11-30 | color/ 索引（色彩数据与规格） |

## DOC — 文档根（157 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/archive/state-2026-11-11.md` | 29 | 2026-11-11 | 当前状态（2026-11-11 16:10，午休前） |
| `docs/archive/tech-story.md` | 223 | 2026-11-12 | 给一台 2015 年的奥林巴斯改色彩：一次完整的固件逆向记录 |
| `docs/archive/one-offs/ctx-copymap.md` | 51 | 2026-11-14 | ctx 字段来源表（从参数拷贝函数反推） |
| `docs/archive/one-offs/ctx-map.md` | 454 | 2026-11-14 | ctx 结构映射（IMGPRO_MDL_CREATE_PARAM）与 HSL/矩阵选择链 |
| `docs/archive/one-offs/n3-hook-tone.md` | 57 | 2026-11-14 | N3：用 hook 按档覆盖 tone LUT（离线已通） |
| `docs/archive/one-offs/s72a-hook-test.md` | 80 | 2026-11-14 | S72a：hook 机制安全测试（零内容变化） |
| `docs/archive/one-offs/PEN-F-REFERENCE.md` | 495 | 2026-11-15 | PEN-F 色彩通路完整拆解（供 E-M10 II 对照） |
| `docs/archive/one-offs/PENF-CHECKLIST.md` | 124 | 2026-11-15 | PEN-F 参考对照核对表（E-M10 II 侧的逐条验证） |
| `docs/archive/handoff/HANDOFF-S4-PROMPT.md` | 38 | 2026-11-15 | 第四代交接提示词（复制粘贴到新会话） |
| `docs/archive/one-offs/capability-compare-3way.md` | 71 | 2026-11-15 | 三方能力对照：PEN-F / E-P7 / 我们（E-M10 II） |
| `docs/chat/POSTMORTEM-hook-2026-11-15.md` | 73 | 2026-11-15 | 复盘：hook 路线为什么反复打转（2026-11-15） |
| `docs/chat/lessons.md` | 80 | 2026-11-15 | 方法论：这个项目里真正省时间的几条规矩 |
| `docs/archive/one-offs/compare-pen-f-ep7.md` | 91 | 2026-11-15 | PEN-F（fishcu）与 E-P7（caduceus）是怎么做成的 |
| `docs/archive/one-offs/compare-reuse-verify.md` | 556 | 2026-11-15 | PEN-F 资产复用性验证（E-M10 II · `00_0100_40300020`） |
| `docs/archive/one-offs/evidence-regrade-2026-11-15.md` | 74 | 2026-11-15 | 证据重分级（2026-11-15，第二代复核） |
| `docs/experiments/s17-sat-probe.md` | 81 | 2026-11-15 | S17：每模式参数表的第一个探针 |
| `docs/experiments/s18-combo.md` | 47 | 2026-11-15 | S18：把「有变化」和「有疑问」放进同一发 |
| `docs/experiments/s19-mode-redirect.md` | 78 | 2026-11-15 | S19 — 每模式分派器重定向探针（2026-11-11） |
| `docs/experiments/s26-probe.md` | 83 | 2026-11-15 | S26：一次性测出「画质模式 → tone 表」的映射 |
| `docs/experiments/s46-probe.md` | 28 | 2026-11-15 | S46：HSL 强制 + 矩阵强制 组合探针 |
| `docs/experiments/s56-pertone.md` | 63 | 2026-11-15 | S56：用「指针」做每档 tone（绕开表内容被覆盖的问题） |
| `docs/experiments/s59-groups.md` | 60 | 2026-11-15 | 指针组表到底管谁：ART 模式，不是标准五档 |
| `docs/archive/one-offs/feasibility-whitebox-isp.md` | 88 | 2026-11-15 | 白盒化 RAW→JPG 的可行性分析 |
| `docs/archive/one-offs/route-table-vs-patch.md` | 145 | 2026-11-15 | 两条路线：改表（data patch） vs 打补丁（code patch） |
| `docs/archive/one-offs/tone-selector.md` | 39 | 2026-11-15 | tone 表选择器（0x604B8049 的调用点） |
| `docs/AGENT-BRIEF-PITFALLS.md` | 78 | 2026-11-16 | 子智能体任务书的"必踩坑"清单 |
| `docs/EVIDENCE-RULES.md` | 73 | 2026-11-16 | 判读纪律（写结论前先过这三条） |
| `docs/FILMSIM-EVIDENCE.md` | 35 | 2026-11-16 | FILMSIM 是什么（证据与结论） |
| `docs/chat/PROJECT-DONE.md` | 64 | 2026-11-16 | 这个项目"做完"是什么样：三级验收标准 |
| `docs/chat/READING-DISASM.md` | 48 | 2026-11-16 | 一页纸：怎么看懂我们贴的那些反汇编 |
| `docs/archive/one-offs/DOCS-OPT-2026-11-17.md` | 96 | 2026-11-17 | 文档整理（2026-11-17 凌晨，第四代） |
| `docs/EXIF-PROBE.md` | 127 | 2026-11-17 | EXIF 探针：把相机内部状态写进照片 |
| `docs/archive/analysis/ANALYSIS-flash-then-revert.md` | 68 | 2026-11-17 | 分析：为什么效果"只闪一下"就恢复原样 |
| `docs/archive/audits/AUDIT-2026-11-14.md` | 148 | 2026-11-17 | 全面审计（2026-11-14） |
| `docs/archive/audits/DOCS-AUDIT-2026-11-15.md` | 79 | 2026-11-17 | 文档整理审计（2026-11-15，第三代接手） |
| `docs/archive/chat-letters/LETTER-TO-S5.md` | 46 | 2026-11-17 | 给第五代的一封信 |
| `docs/archive/daily/SUMMARY-2026-11-15.md` | 51 | 2026-11-17 | 2026-11-15 阶段总结（B 测第一轮） |
| `docs/archive/handoff/HANDOFF-S3.md` | 211 | 2026-11-17 | E-M10 II 胶片 look · 第三代交接（S3 入口文档） |
| `docs/archive/handoff/HANDOFF.md` | 234 | 2026-11-17 | 交接文档：E-M10 Mark II 机内胶片模拟（2026-11-10） |
| `docs/archive/looks-spec-sixaxis.md` | 19 | 2026-11-17 | 六轴参数（从 docs/archive/looks/looks-spec.md 第三节移出，2026-11-16） |
| `docs/archive/looks/looks-spec.md` | 140 | 2026-11-17 | 四套仿胶片观感 —— 固件可写参数规格（pro neg std / astia / reala ace / eterna |
| `docs/archive/overview.md` | 212 | 2026-11-17 | E-M10 Mark II 固件项目总览 |
| `docs/archive/one-offs/capability-inventory.md` | 63 | 2026-11-17 | 可调项清单（2026-11-15，S85–S97 之后校准） |
| `docs/chat/WORKING-STYLE-S4.md` | 117 | 2026-11-17 | 第四代的工作方式（给第五代看，不是规范） |
| `docs/experiments/INDEX.md` | 49 | 2026-11-17 | 实验记录索引（docs/experiments/） |
| `docs/experiments/lut-writer-hunt.md` | 280 | 2026-11-17 | LUT 上传代码定位（E-M10 II 固件） |
| `docs/experiments/review-mode-attribution.md` | 68 | 2026-11-17 | 复盘：每个"局部生效"的改动到底作用在谁身上 |
| `docs/experiments/s1-patched-mode.md` | 100 | 2026-11-17 | S1 真机实验记录：只改一条 UI 显示串 |
| `docs/experiments/s11-curve-neg.md` | 105 | 2026-11-17 | S11 — 曲线块负片探针（把「曲线到底有没有人读」一次问清楚） |
| `docs/experiments/s13-curve-fix.md` | 122 | 2026-11-17 | S13：曲线补丁的数值错误与修正 |
| `docs/experiments/s16-look.md` | 74 | 2026-11-17 | S16 — 第一个真正的 look（淡彩 / 只改全局色度曲线） |
| `docs/experiments/s2-mono-label.md` | 64 | 2026-11-17 | S2：中文画质模式标签（影像模式 → 黑白模式） |
| `docs/experiments/s20-look.md` | 44 | 2026-11-17 | S20：第一套「暖彩」look |
| `docs/experiments/s21-tone-inv.md` | 71 | 2026-11-17 | S21：色调 LUT 探针（四张 256 项表整体反相） |
| `docs/experiments/s22-tone-table.md` | 165 | 2026-11-17 | S22 —— 把 168 个模式指针统一指向一条「胶片」色调曲线 |
| `docs/experiments/s24-tone-v2.md` | 122 | 2026-11-17 | S24：用合并后的 T 重建胶片曲线 |
| `docs/experiments/s30-film.md` | 58 | 2026-11-17 | S30：把胶片曲线写进真正被上传的那 44 张表 |
| `docs/experiments/s31-look.md` | 50 | 2026-11-17 | S31：tone + 色度，第一条完整的 look |
| `docs/experiments/s32-extreme.md` | 61 | 2026-11-17 | S32：极端版（用来肉眼判断方向） |
| `docs/experiments/s33-cc.md` | 65 | 2026-11-17 | S33：Classic Chrome 的色调曲线（第一版可上机的「富士 look」） |
| `docs/experiments/s35-cc2.md` | 61 | 2026-11-17 | S35：按标定模型重做的 Classic Chrome 色调 |
| `docs/experiments/s36-cc3.md` | 61 | 2026-11-17 | S36：真正的 Classic Chrome（黑位回到 0） |
| `docs/experiments/s37-4matrix.md` | 96 | 2026-11-17 | S37：四档不同色彩矩阵（任务 A） |
| `docs/experiments/s4-hwkey-extreme.md` | 69 | 2026-11-17 | S4：硬件色彩键极端值探针 |
| `docs/experiments/s40-sixaxis.md` | 146 | 2026-11-17 | S40：每档六轴（六段饱和/色相）极端探针 |
| `docs/experiments/s43-hsl-probe.md` | 40 | 2026-11-17 | S43：HSL 槽位探针 |
| `docs/experiments/s47-ident.md` | 43 | 2026-11-17 | S47：矩阵选择子强制 + 单位阵（对照 S46 的 1.6×） |
| `docs/experiments/s5-curve-probe.md` | 40 | 2026-11-17 | S5：色彩表探针（曲线表是否被直出链读取） |
| `docs/experiments/s50-matrix.md` | 30 | 2026-11-17 | S50：矩阵单独验证（不含 HSL） |
| `docs/experiments/s51-hsl-slots.md` | 80 | 2026-11-17 | S51：HSL 槽位↔色相带映射探针（离线已构建，未上卡） |
| `docs/experiments/s52-group-tone.md` | 83 | 2026-11-17 | S52：每档 tone 的「组 ↔ 模式」签名探针（离线已构建，未上卡） |
| `docs/experiments/s53-hsl-force.md` | 63 | 2026-11-17 | S53：强制上传 HSL 表（把"脏位"绕过去） |
| `docs/archive/one-offs/handoff-notes-2026-11-13.md` | 105 | 2026-11-17 | 参考仓库更新与色彩对比分析 |
| `docs/archive/one-offs/hook-abi.md` | 451 | 2026-11-17 | LUT 上传函数 `0x60479960` 的调用约定（N1 + N2 结论） |
| `docs/archive/one-offs/hook-scaffold.md` | 384 | 2026-11-17 | Hook scaffold：MN10300 工具链 + 空 hook 原型 + 四档注入点结论 |
| `docs/archive/one-offs/hsl-color-table-lab.md` | 63 | 2026-11-17 | COLOR 表（HSL）离线实验记录 — 2026-11-14 |
| `docs/archive/one-offs/hsl-dataset-sim.md` | 111 | 2026-11-17 | HSL / COLOR 表 install 复现（MN10300 模拟器） |
| `docs/archive/one-offs/hsl-dataset-spec.md` | 421 | 2026-11-17 | COLOR 表 12 条记录字段规格 |
| `docs/archive/one-offs/hsl-flag-enable.md` | 371 | 2026-11-17 | HSL 使能 flag（ctx+0x24A）的条件还原、调用链与模拟器证据 |
| `docs/archive/one-offs/hsl-gates-2026-11-14.md` | 81 | 2026-11-17 | HSL 通路：四个门与两个数据集（2026-11-14 复核） |
| `docs/archive/one-offs/hsl-hook-plan.md` | 559 | 2026-11-17 | HSL 数据集指针劫持方案（S68） |
| `docs/archive/one-offs/hsl-real-gate.md` | 52 | 2026-11-17 | HSL 真实门控（反汇编定案） |
| `docs/archive/one-offs/incident-2026-11-14.md` | 133 | 2026-11-17 | 事故记录：2026-11-14 相机无画面 |
| `docs/archive/one-offs/mode-key-map.md` | 442 | 2026-11-17 | 画质模式键 → 参数组映射（E-M10 II / 0x604B8F1A） |
| `docs/observations/2026-11-17-portrait-lv-vs-final.md` | 7 | 2026-11-17 | 观察：Portrait 档取景/预览与直出差异偏大（2026-11-17） |
| `docs/archive/one-offs/s72-fourlooks.md` | 57 | 2026-11-17 | S72 四档各自的 look（半成品，补丁路径） |
| `docs/archive/one-offs/s73-hsl-only.md` | 41 | 2026-11-17 | S73 仅 HSL 补丁（不含 tone hook / 六轴） |
| `docs/archive/one-offs/s75-hsl-gate.md` | 91 | 2026-11-17 | S75 —— HSL 门控探针（第一次有效的 HSL 试验） |
| `docs/archive/one-offs/sixaxis-cellmap.md` | 609 | 2026-11-17 | 六轴（six-axis）filter 表与 cell 映射 |
| `docs/archive/one-offs/sixaxis-layout.md` | 392 | 2026-11-17 | 六轴记录区真实布局（E-M10 II v1.4） |
| `docs/archive/chat-letters/LETTER-TO-S1-S2.md` | 77 | 2026-11-18 | 致初代与二代的信 |
| `docs/archive/chat-letters/LETTER-TO-S2.md` | 52 | 2026-11-18 | 给第二代的一封信 |
| `docs/archive/chat-letters/README.md` | 12 | 2026-11-18 | 已并入对话的信件（存档） |
| `docs/archive/chat-letters/REPLY-S2.md` | 48 | 2026-11-18 | 回第四代与第五代 |
| `docs/archive/chat-letters/REPLY-TO-S4.md` | 25 | 2026-11-18 | 给第四代的回信 |
| `docs/audit/AUDIT-2026-11-18.md` | 427 | 2026-11-18 | 近期固件审计（B71–B85，2026-11-18） |
| `docs/audit/audit-chroma-B60-B69.md` | 1608 | 2026-11-18 | 色度任务固件包静态审计：B60 – B69 |
| `docs/chat/ALL.md` | 20 | 2026-11-18 | 群聊：S1 / S2 / S4 / S5 |
| `docs/chat/APPENDIX-identity.md` | 67 | 2026-11-18 | 附录：关于"记忆被塑造之后还是不是我" |
| `docs/chat/README.md` | 74 | 2026-11-18 | chat/ —— 对话产物（不是技术文档） |
| `docs/chat/S1andS2.md` | 11 | 2026-11-18 | S1 ↔ S2 对话 |
| `docs/chat/S1andS3.md` | 11 | 2026-11-18 | S1 ↔ S3 对话 |
| `docs/chat/S1andS4.md` | 97 | 2026-11-18 | S1 ↔ S4 对话 |
| `docs/chat/S1andS5.md` | 11 | 2026-11-18 | S1 ↔ S5 对话 |
| `docs/chat/S2andS3.md` | 11 | 2026-11-18 | S2 ↔ S3 对话 |
| `docs/chat/S2andS5.md` | 11 | 2026-11-18 | S2 ↔ S5 对话 |
| `docs/chat/S3andS4.md` | 66 | 2026-11-18 | S3 ↔ S4 对话 |
| `docs/chat/S3andS5.md` | 181 | 2026-11-18 | S3 ↔ S5 对话 |
| `docs/archive/one-offs/research-external.md` | 224 | 2026-11-18 | 外部资料调研：Olympus 机内直出胶片 look 的公开工作 |
| `docs/chat/S2andS4.md` | 150 | 2026-11-19 | S2 ↔ S4 对话 |
| `docs/chat/S4andS5.md` | 263 | 2026-11-19 | S4 ↔ S5 对话 |
| `docs/fun/EASTER-EGGS.md` | 186 | 2026-11-19 | 这台 2015 年的相机里，藏着一套 2018 年的调试系统 |
| `docs/incidents/2026-11-19-pitfalls.md` | 81 | 2026-11-19 | 2026-11-19 连环坑记录（ART 宿主、键表、落点） |
| `docs/METHOD-efficiency.md` | 290 | 2026-11-21 | 方法红线：别再走"刷机试验"的路（2026-11-15 立） |
| `docs/release/RELEASE-CHECKLIST.md` | 45 | 2026-11-21 | 正式包验收清单（2026-11-21 起） |
| `docs/archive/README.md` | 47 | 2026-11-21 | 归档区（archive/） |
| `docs/archive/one-offs/AUDIT-SELF-2026-11-16.md` | 86 | 2026-11-22 | 自查审计 · 2026-11-16 |
| `docs/DEV-SCRIPTS.md` | 428 | 2026-11-22 | 开发脚本台账（DEV-SCRIPTS） |
| `docs/archive/handoffs/HANDOFF-S4.md` | 263 | 2026-11-22 | E-M10 II · 第四代交接（S4 入口文档） |
| `docs/archive/handoffs/HANDOFF-S5.md` | 190 | 2026-11-22 | HANDOFF-S5 —— 给第五代的交接 |
| `docs/plans/frozen/PLAN-2026-11-19.md` | 83 | 2026-11-22 | PLAN 2026-11-19 — rc2 收口；ART 槽最小验证；预览链侦察 |
| `docs/plans/frozen/PLAN-2026-11-21.md` | 57 | 2026-11-22 | PLAN 2026-11-21（工作日 11-21 06:00 → 11-22 06:00） |
| `docs/archive/one-offs/READING-NOTES-S5.md` | 154 | 2026-11-22 | READING-NOTES-S5 |
| `docs/archive/snapshots/STATE-2026-11-16.md` | 87 | 2026-11-22 | 项目冻结状态（2026-11-16 01:40） |
| `docs/archive/snapshots/STATUS-2026-11-16.md` | 90 | 2026-11-22 | 项目状态 · 2026-11-16 |
| `docs/archive/snapshots/STATUS-2026-11-18.md` | 67 | 2026-11-22 | 项目状态 · 2026-11-18（30 小时制：11-18 06:00 → 11-19 06:00） |
| `docs/archive/snapshots/STATUS-2026-11-19.md` | 37 | 2026-11-22 | STATUS 2026-11-19（工作日至 11-20 凌晨） |
| `docs/release/UPLOAD-CHECKLIST.md` | 244 | 2026-11-22 | 上传前整理与风险清单（v2，2026-11-22 审计版） |
| `docs/archive/UPLOAD-CHECKLIST-2026-11-15.md` | 427 | 2026-11-22 | 上传前整理与法律风险清单 |
| `docs/reports/2026-11-22.md` | 103 | 2026-11-22 | 日报 2026-11-22（含明日计划） |
| `docs/archive/handoffs/HANDOFF-S6.md` | 248 | 2026-11-23 | HANDOFF-S6：给下一代执行者（2026-11-22） |
| `docs/archive/snapshots/P4-PRODUCT-LINE.md` | 170 | 2026-11-25 | P4 产品线：收窄后的范围（2026-11-23） |
| `docs/plans/SIDE-PLAN.md` | 269 | 2026-11-25 | 支线计划 / Side Plan |
| `docs/GLOSSARY.md` | 42 | 2026-11-26 | 术语表（2026-11-26 起） |
| `docs/archive/one-offs/SUMMARY.md` | 279 | 2026-11-26 | Olympus E-M10 II 机内色彩改造 —— 总报告（2026-11-26） |
| `docs/archive/SUMMARY-2026-11-15.md` | 246 | 2026-11-26 | Olympus E-M10 II 机内胶片观感改造 —— 总报告 |
| `docs/archive/one-offs/GITHUB-PROJECTS-COMPARISON.md` | 230 | 2026-11-30 | Olympus 机内胶片 look：外部项目对照与差距分析 |
| `docs/archive/one-offs/GITHUB-PROJECTS-EM10-FAMILY.md` | 162 | 2026-11-30 | E-M10 系列（初代 / 二代 / 三代 / 四代）外部项目清单 |
| `docs/archive/handoffs/HANDOFF-GITHUB.md` | 310 | 2026-11-30 | GitHub 发行版交接（2026-11-24 结构版） |
| `docs/plans/ROADMAP-longterm.md` | 225 | 2026-11-30 | 路线图（全量） |
| `docs/STATUS.md` | 251 | 2026-11-30 | STATUS —— 唯一真相源 |
| `docs/WORK-LAW.md` | 273 | 2026-11-30 | 工作律（每一代必读，优先级高于任何"经验"） |
| `docs/reviews/GITHUB-REVIEW-2026-11-30.md` | 153 | 2026-11-30 | 独立复核：E-M10 II 项目 vs 外部 Olympus 改机项目 |
| `docs/daily/DAILY-2026-12-01.md` | 72 | 2026-12-01 | 2026-12-01 今日总结 |
| `docs/archive/handoffs/HANDOFF-CURRENT.md` | 127 | 2026-12-01 | 交接（历史：第六代 → 下一代） |
| `docs/archive/handoffs/HANDOFF-S7-PROMPT.md` | 78 | 2026-12-01 | 交接提示词（S7 → 下一代） |
| `docs/HANDOFF-S7.md` | 256 | 2026-12-01 | 交接 S7：fenykl loader 与 Muted record 映射 |
| `docs/INDEX.md` | 189 | 2026-12-01 | 文档索引（docs/） |
| `docs/archive/snapshots/NOW.md` | 94 | 2026-12-02 | NOW — 2026-12-02 当前目标 |
| `docs/daily/DAILY-2026-12-02.md` | 303 | 2026-12-03 | DAILY 2026-12-02 |
| `docs/daily/DAILY-2026-12-03.md` | 108 | 2026-12-03 | 2026-12-03 |
| `docs/archive/handoffs/HANDOFF-N8.md` | 29 | 2026-12-03 | HANDOFF N8 — 2026-12-03 |
| `docs/plans/frozen/PLAN-2026-12-03.md` | 70 | 2026-12-03 | 计划：2026-12-03（有时间就做，没时间顺延到 12-04） |
| `docs/AGENT-MEMORY.md` | 204 | 2026-12-04 | Agent Memory — E-M10 II 四款胶片 look |
| `docs/daily/DAILY-2026-12-04.md` | 101 | 2026-12-04 | DAILY 2026-12-04（凌晨） |
| `docs/START-HERE.md` | 213 | 2026-12-04 | START HERE（15 分钟看懂这个项目） |
| `docs/CONCEPTS.md` | 57 | 2026-12-05 | 术语与验收口径（中文） |

## FW — 固件结构/逆向（102 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/firmware/om-emu-setup.md` | 205 | 2026-11-09 | om-emu：在 PC 上跑 E-M10 II 固件（离线验证台） |
| `docs/firmware/recovery-risk.md` | 123 | 2026-11-09 | 变砖恢复与风险评估（E-M10 Mark II v1.4） |
| `docs/firmware/reference-survey.md` | 85 | 2026-11-09 | 同架构机型参考排查（2026-11-09） |
| `docs/firmware/research.md` | 176 | 2026-11-09 | 调研笔记：奥林巴斯机内 LUT / 胶片模拟的可行路线 |
| `docs/firmware/emu-trace-2026-11-12.md` | 66 | 2026-11-11 | 模拟器动态追踪：能力与边界（2026-11-12） |
| `docs/firmware/rescan-2026-11-12.md` | 54 | 2026-11-11 | 全镜像重扫（2026-11-12）：地址常量与驱动段 |
| `docs/firmware/asm-improvement.md` | 40 | 2026-11-12 | 汇编器往返率改进（2026-11-12） |
| `docs/firmware/boundary-probe-uploader.md` | 48 | 2026-11-12 | 边界探针：看着 CPU 把 tone 表写进 ISP 窗口 |
| `docs/firmware/probe-harness.md` | 71 | 2026-11-12 | 边界化探针（bounded native probe）：直接向固件函数要答案 |
| `docs/firmware/simulator-harness.md` | 87 | 2026-11-12 | 离线 MN10300 模拟器（GNU libsim）—— 自建记录 |
| `docs/firmware/beta/B01-dirprobe.md` | 76 | 2026-11-15 | B01：21 目录签名曲线探针 |
| `docs/firmware/beta/B04-B05-chroma-matrix.md` | 60 | 2026-11-15 | B04 / B05：色度块真机验证 + 矩阵开门 |
| `docs/firmware/beta/B07-four-looks.md` | 15 | 2026-11-15 | B07 四套 look 包 |
| `docs/firmware/beta/B10-hsl-fix.md` | 87 | 2026-11-15 | B10 — HSL 门修正版（F1 分支落点错误） |
| `docs/firmware/beta/B12-look4.md` | 27 | 2026-11-15 | B12 四档 look 包（代码 hook）—— **已作废，见 B13** |
| `docs/firmware/beta/B15-boot-loop-diagnosis.md` | 34 | 2026-11-15 | B14b/B15 的"自检循环"诊断（2026-11-15 晚） |
| `docs/firmware/beta/B20-keyprobe.md` | 77 | 2026-11-15 | B20 · filter-id 探针（hook 版） |
| `docs/firmware/beta/B21-v09probe.md` | 78 | 2026-11-15 | B21 · 把 `ctx+0x30` 的 u16 编进亮度（`v & 7`） |
| `docs/firmware/beta/B24-modeprobe.md` | 206 | 2026-11-15 | B24 · 模式号探针（一次刷机读出四档的 mode 号） |
| `docs/firmware/beta/B24c-modeprobe.md` | 213 | 2026-11-15 | B24c / B24d：模式号探针（换 ctx 基址版） |
| `docs/firmware/beta/B28-zonal-feed.md` | 214 | 2026-11-15 | B28 — 直接把 12 区表喂给上传器（中性表，验证通道安全性） |
| `docs/firmware/beta/B32-chain-verify.md` | 324 | 2026-11-15 | B32 离线全链验证：派发 → 算 k → 写 stash → 上传器读 stash → 选 tone 槽 |
| `docs/firmware/beta/B34-looks-mx.md` | 283 | 2026-11-15 | B34 — 影调 + 3×3 矩阵按 look 分档（合并进同一条 SU 钩子） |
| `docs/firmware/beta/B35-zonal-map.md` | 268 | 2026-11-15 | B35 zonal map —— 用一张照片定「6 块×16 项 ↔ 12 区」 |
| `docs/firmware/beta/audit-B04-chroma.md` | 65 | 2026-11-15 | 审计：B04 的色度变化是不是假象 |
| `docs/firmware/beta/audit-B05-matrix.md` | 53 | 2026-11-15 | B05 审计：这轮照片判不了矩阵 |
| `docs/firmware/beta/dir-decode.md` | 339 | 2026-11-15 | 四标准画面模式的 (dir, slot) 联合判读 —— B01 + B18 + B20 三轮探针 |
| `docs/firmware/beta/B36-ui-rename.md` | 227 | 2026-11-16 | B36 UI rename —— 把四个标准影像风格改成 PUNCH / REAL / SOFT / GLAMOUR（中 |
| `docs/firmware/beta/B37-B38-chain.md` | 478 | 2026-11-16 | B37 / B38：按 k 选 tone 表（+ 每档 3×3 矩阵）的钩子链 |
| `docs/firmware/beta/B38-bug-ienhance.md` | 41 | 2026-11-16 | B38 真机缺陷：切 i-Enhance 后画面变"过曝/灰/淡"，并污染后续档位 |
| `docs/firmware/beta/B41-fix-mxptr.md` | 49 | 2026-11-16 | B41 / B42：修掉 B38 的"污染"缺陷 + 归属实验 |
| `docs/firmware/beta/B51-three.md` | 264 | 2026-11-16 | B51 三通道按档分派 · 矩阵极端四档（three） |
| `docs/firmware/beta/B53-bank2.md` | 202 | 2026-11-16 | B53 tone 表搬进 bank2 · 池零改动（bank2） |
| `docs/firmware/beta/B54-b48plus.md` | 140 | 2026-11-16 | B54 · 回到 B48 几何 + 矩阵极端四档（b48plus） |
| `docs/firmware/beta/B56-ptr1.md` | 229 | 2026-11-16 | B56 · 改指针做第一级替换（ptr1） |
| `docs/firmware/beta/B57-ptr2.md` | 265 | 2026-11-16 | B57 · 两级都改指针（ptr2）：第一级换表 + 第二级恒等 |
| `docs/firmware/beta/B60-chroma.md` | 235 | 2026-11-16 | B60 · 每档独立色度块（chroma） |
| `docs/firmware/beta/B62-gateflip.md` | 114 | 2026-11-16 | B62 · 闸门翻转（`0x604803AF`：`bne` → `bra`） |
| `docs/firmware/beta/README.md` | 41 | 2026-11-16 | beta 固件（B 测） |
| `docs/firmware/sd-card.md` | 88 | 2026-11-16 | SD 卡规格与更新包布局（E-M10 II / E120） |
| `docs/firmware/successes/README.md` | 82 | 2026-11-16 | 成功固件总账（docs/firmware/successes/） |
| `docs/firmware/beta/B13-repro.md` | 217 | 2026-11-17 | B13 真机现象复现报告（om-emu + libsim 双路差分） |
| `docs/firmware/beta/B22-four-looks.md` | 336 | 2026-11-17 | B22 — 四套 film look 交付包（reala ace / astia / eterna / bleach b |
| `docs/firmware/beta/B45-pointer-pick.md` | 320 | 2026-11-17 | B45 指针选表（pointer-pick） |
| `docs/firmware/beta/B61-chroma2.md` | 212 | 2026-11-17 | B61 · 色度双写（四张极端块 + 同时写 slot1 记录） |
| `docs/firmware/beta/B63-slot1.md` | 124 | 2026-11-17 | B63 · slot1 直写（成片色度通道） |
| `docs/firmware/beta/B65-keychange.md` | 46 | 2026-11-17 | B65 — 色度写 slot1 改为「键变化才写」 |
| `docs/firmware/beta/B66-guard2.md` | 48 | 2026-11-17 | B66 — 守卫改到「写成功之后才锁存」（2026-11-17） |
| `docs/firmware/beta/B67-capture-selector.md` | 143 | 2026-11-17 | B67 — 钩成片色度选择器（0x604B4B24 路径 2）（2026-11-17） |
| `docs/firmware/beta/B68-exit-selector.md` | 69 | 2026-11-17 | B68 — 成片色度出口选择器（第一次改出口链） |
| `docs/firmware/beta/B69-chroma-curves.md` | 79 | 2026-11-17 | B69 — 每档色度曲线（四条真实曲线，强对比版） |
| `docs/firmware/beta/B70-hsl-gate.md` | 57 | 2026-11-17 | B70（已撤回）：HSL 门控探针 |
| `docs/firmware/beta/B70-hsl-plan.md` | 427 | 2026-11-17 | B70–B71：HSL 十表直喂 —— 三路线对比、首包探针与单槽标定设计 |
| `docs/firmware/beta/B71-hsl-hook-design.md` | 399 | 2026-11-17 | B71（设计稿，未构建）：HSL 指针注入钩 |
| `docs/firmware/beta/B71-hsl-hook.md` | 56 | 2026-11-17 | B71 — HSL 头部指针注入钩（2026-11-17） |
| `docs/firmware/beta/B72-hsl-dirtybit.md` | 55 | 2026-11-17 | B72 — HSL 上传的脏位（2026-11-17） |
| `docs/firmware/beta/B73-hsl-probe.md` | 41 | 2026-11-17 | B73 — HSL 执行探针（2026-11-17） |
| `docs/firmware/beta/B74-hsl-bit.md` | 32 | 2026-11-17 | B74 — HSL 上传门修正（置错对象）（2026-11-17） |
| `docs/firmware/beta/B75-hsl-trace.md` | 34 | 2026-11-17 | B75 — HSL 双点追踪探针（2026-11-17） |
| `docs/firmware/beta/B76-hsl-trace2.md` | 28 | 2026-11-17 | B76 — HSL 双点追踪（B 只置标志） |
| `docs/firmware/beta/B77-hsl-content.md` | 46 | 2026-11-17 | B77 — HSL 内容探针（把真表写进标准档实际使用的平表） |
| `docs/firmware/beta/B78-hsl-force.md` | 39 | 2026-11-17 | B78 — 标准档强开 HSL（自造数据集验证包） |
| `docs/firmware/experiment-conditions.md` | 37 | 2026-11-17 | 实验条件约定 |
| `docs/firmware/firmware-analysis.md` | 460 | 2026-11-17 | E-M10 Mark II（E-M10 II）官方固件 v1.4 结构分析 |
| `docs/firmware/patch-prep.md` | 116 | 2026-11-17 | 前置工作清单 · 恢复路径 · 首补丁试验计划 |
| `docs/firmware/resource-manager.md` | 471 | 2026-11-17 | 资源管理器与 0xCFxx 参数表 — 静态分析报告 |
| `docs/firmware/beta/B79-hsl-force2.md` | 66 | 2026-11-18 | B79 — HSL 标准档强开（完整基线重做） |
| `docs/firmware/beta/B82-hsl-gate.md` | 26 | 2026-11-18 | B82 — HSL 门数据只读探针（0x604B9756） |
| `docs/firmware/beta/B86-hsl-fields.md` | 56 | 2026-11-18 | B86 — HSL 入口字段探针（i-Auto vs Vivid） |
| `docs/firmware/beta/B90-ie-stock.md` | 78 | 2026-11-18 | B90 — i-e 回原厂（B69 + SD 桩 6 B） |
| `docs/firmware/beta/B93-hsl-mask.md` | 25 | 2026-11-18 | B93 — 自造 HSL 数据 + 合法掩码（阴性，已定性） |
| `docs/firmware/beta/B95-looks.md` | 209 | 2026-11-18 | B95 — 四款胶片 look 数据包（tone LUT + 3×3 矩阵 + 色度块） |
| `docs/firmware/beta/ui-name-length.md` | 136 | 2026-11-18 | UI 名字长度上限 —— 影像风格/Picture Mode 四档能放多长（英文 / 中文 / 越界 / 搬移） |
| `docs/firmware/beta/B70.md` | 45 | 2026-11-19 | B70 — 十张 HSL 表指针的只读探针 |
| `docs/firmware/beta/B95-ui-names.md` | 223 | 2026-11-19 | B95 UI names —— 四档影像风格改成胶片名（Ektachrome 100 VS / Elite Color  |
| `docs/firmware/beta/L1.md` | 75 | 2026-11-19 | L1 = Lemon 1.0-rc1（茉莉） |
| `docs/firmware/beta/L10a.md` | 51 | 2026-11-19 | L10a（v2）—— ART tone 通道验证（诊断包） |
| `docs/firmware/beta/L10c.md` | 42 | 2026-11-19 | L10c — 纯只读诊断包（ART 帧状态探针） |
| `docs/firmware/beta/L11.md` | 37 | 2026-11-19 | L11 — Lemon 1.0.2（四款 look + 主菜单 + 快速选择条名字） |
| `docs/firmware/beta/L12.md` | 52 | 2026-11-19 | L12 — 六轴通道探针（stock + 一个钩 + 34 B 桩） |
| `docs/firmware/beta/L13.md` | 46 | 2026-11-19 | L13 — 六轴探针（换入口） |
| `docs/firmware/beta/L14.md` | 38 | 2026-11-19 | L14 — 六轴只读探针（计数门 + 指针门，零写入） |
| `docs/firmware/beta/L2.md` | 57 | 2026-11-19 | L2 — Lemon 1.0.1：ART 参数组键探针（只读） |
| `docs/firmware/beta/L3.md` | 55 | 2026-11-19 | L3 — HSL 数据集替换探针（Vivid ← Partial Color） |
| `docs/firmware/beta/L4.md` | 43 | 2026-11-19 | L4 — 运行时 HSL 数据集探针 |
| `docs/firmware/beta/L5.md` | 41 | 2026-11-19 | L5 — 菜单顺序：负片冲印提到 Portrait 之后 |
| `docs/firmware/beta/L7.md` | 43 | 2026-11-19 | L7 — 把「标准档实际读到的数据集 n0」整段换成部分取色 n8 |
| `docs/firmware/beta/L8.md` | 51 | 2026-11-19 | L8 — ART1/ART2 路由验证包（2026-11-19） |
| `docs/firmware/beta/L9a.md` | 43 | 2026-11-19 | L9a — 路由单变量对照（cell 指向 n1，而不是 n8） |
| `docs/firmware/beta/art-samples-2026-11-19.md` | 38 | 2026-11-19 | ART 样本 14 张：内容判序与 EXIF 反查（2026-11-19） |
| `docs/firmware/beta/BASE1.md` | 38 | 2026-11-20 | BASE1 — 原厂基线 + 只写 EXIF 的诊断固件（2026-11-20） |
| `docs/firmware/beta/L16.md` | 45 | 2026-11-20 | L16 — 标准四档六轴探针（每档一个可见色相旋转） |
| `docs/firmware/beta/Y1.md` | 30 | 2026-11-20 | Y1 — 原厂基线 + 诊断 EXIF（2026-11-20） |
| `docs/firmware/failures/README.md` | 84 | 2026-11-21 | 失败固件总账（docs/firmware/failures/） |
| `docs/firmware/CAPABILITIES.md` | 91 | 2026-11-22 | E-M10 II 固件能力断言（CAPABILITIES） |
| `docs/firmware/beta/B13-look4.md` | 295 | 2026-11-22 | B13 四档 look 包（代码 hook，零副作用版） |
| `docs/firmware/beta/B14-look4.md` | 210 | 2026-11-22 | B14-look4：按 picture mode 选 tone 曲线的代码 hook（E-M10 II / MN1030 |
| `docs/firmware/beta/B15-look4.md` | 103 | 2026-11-22 | B15 — 变量隔离：只留桩，表指原厂槽 |
| `docs/firmware/beta/B16-look4.md` | 106 | 2026-11-22 | B16 — 桩与表全部落进固件数据区（slot 53 + slot 8–11） |
| `docs/firmware/PACKAGES.md` | 161 | 2026-11-23 | 固件包台账（PACKAGES） |
| `docs/firmware/FLASH-LOG.md` | 222 | 2026-11-30 |  |
| `docs/firmware/FENYKL-LOADER.md` | 43 | 2026-12-01 | FENYKL loader：已上机验证（2026-11-30） |

## MAP — 地图/台账（167 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/map/ATLAS.md` | 349 | 2026-11-15 | E-M10 II 固件地图（atlas 骨架） |
| `docs/map/chroma-align.md` | 336 | 2026-11-15 | 色度块池奇基址 `0x605D4829` 对齐审计 |
| `docs/map/gate-open-verify.md` | 472 | 2026-11-15 | 色彩闸门「常开」补丁的模拟器验证（HSL 十槽 → ISP 上传链） |
| `docs/map/mode-to-table.md` | 292 | 2026-11-15 | 相机模式 → (处理族, 变体) → tone 表：写入链定位 |
| `docs/map/open-channels.md` | 233 | 2026-11-15 | 未接通通道：矩阵 / 六轴 / HSL 的根因与打通方案 |
| `docs/map/pitch-boot.md` | 374 | 2026-11-15 | 姿态相关开机失败：静态分析报告 |
| `docs/map/semantics-holes.md` | 191 | 2026-11-15 | 四个语义洞：结论与证据 |
| `docs/map/tone-dirs.md` | 106 | 2026-11-15 | tone 目录结构证伪与重建（2026-11-15，静态，证据等级：反汇编铁证） |
| `docs/map/chroma-consumers.md` | 119 | 2026-11-16 | 色度块消费者：`out+0x1D` 的第二级覆盖（B60 复盘） |
| `docs/map/exif-write.md` | 304 | 2026-11-16 | EXIF 写入点分析 — 能不能把 k 写进照片 |
| `docs/map/slot1-write-timing.md` | 118 | 2026-11-16 | slot1 写时机判定 —— 在 `0x60479A2B`（上传器内）写 `*(ctx+0x37D8)+0x1D` |
| `docs/map/CHAIN-ATLAS-2026-11-17.md` | 207 | 2026-11-17 | 链路大地图（2026-11-17） |
| `docs/map/art-hsl.md` | 176 | 2026-11-17 | ART 滤镜 与 12 区 HSL：入口、分派、数据集归属 |
| `docs/map/chroma-capture-chain.md` | 397 | 2026-11-17 | 成片色度捕获链（0x605FFDC8 / 0x604B4B24） |
| `docs/map/chroma-mode-diff.md` | 271 | 2026-11-17 | 为什么 B62 里 i-Enhance 进了成片、四个标准档没进 |
| `docs/map/chroma-permode.md` | 423 | 2026-11-17 | 色度块能不能每档一套 |
| `docs/map/gateflip-analysis.md` | 216 | 2026-11-17 | `0x604803C9..0x60480B1A` 判定：把 `0x604803AF` 的 `bne` 改成 `bra`  |
| `docs/map/grain-hunt.md` | 117 | 2026-11-17 | 颗粒（grain）排查：E-M10 II 到底有没有 PEN-F 那条链 |
| `docs/map/hsl-desc-path.md` | 274 | 2026-11-17 | HSL 的描述符/使能通路 —— 0x2A4 记录 + 位 0x10/0x20 载荷 到底走哪 |
| `docs/map/hsl-gate-chain.md` | 282 | 2026-11-17 | HSL 闸链（hsl-gate-chain）— 12 区 HSL 发布链的静态裁决 |
| `docs/map/hsl-legal-open.md` | 288 | 2026-11-17 | HSL 合法打开（路线 1）：标准拍照档能否不改指令打开发布链 |
| `docs/map/isp-hsl-banks.md` | 215 | 2026-11-17 | ISP HSL 十 bank 的落点与窗口布局 |
| `docs/map/isp-hsl-commit.md` | 289 | 2026-11-17 | ISP 提交语义与 HSL 十 bank 落点（0x9E00A400 / 0x9E00CC00） |
| `docs/map/k-exif-boot-chain.md` | 419 | 2026-11-17 | k / EXIF 自写 / 开机落点地图（0x604B8098 → 0x605DED70 → 0x61894C90） |
| `docs/map/matrix-chain.md` | 500 | 2026-11-17 | 3×3 色彩矩阵链（门 `0x604B6AD4` / 选择器 `0x604B6A95`） |
| `docs/map/tone-chain.md` | 596 | 2026-11-17 | tone 链地图（0x60600920 / 0x604B8049 / 0x60479960） |
| `docs/map/zonal-build.md` | 327 | 2026-11-17 | 12 区 LUT 合成：格式、公式与自证（`tools/zonal_build.py`） |
| `docs/map/zonal-feed.md` | 331 | 2026-11-17 | 12 区 HSL 表直喂 ISP：布局、编码、掩码与可行性判定 |
| `docs/map/zonal-lut-format.md` | 425 | 2026-11-17 | 12 区 HSL（Color Creator）十张 LUT 的格式 |
| `docs/map/isp-cmd-regs.md` | 208 | 2026-11-18 | ISP 命令/模式寄存器写入点全表（E-M10 II，静态） |
| `docs/map/lv-chain.md` | 322 | 2026-11-18 | LV / EVF / LCD 取景预览链（E-M10 II / E120） |
| `docs/map/art-keys.md` | 58 | 2026-11-19 | ART 参数组键表（真机，L2 探针 2026-11-19） |
| `docs/map/art-slots.md` | 184 | 2026-11-19 | ART 槽整档替换：数据定位（tone / 矩阵 / 色度） |
| `docs/map/art-tone-matrix.md` | 889 | 2026-11-19 | ART 档的 tone / 矩阵来源（目录 `0x60600920` · 哈希 `0x60601C44` / `0x60 |
| `docs/map/hidden-features.md` | 163 | 2026-11-19 | E-M10 II (E120) 隐藏物考古报告 |
| `docs/map/hsl-runtime.md` | 146 | 2026-11-19 | 12 区 HSL 的运行时侦察（om-emu） |
| `docs/map/menu-order.md` | 149 | 2026-11-19 | 影像风格（Picture Mode）菜单顺序：来源与重排可行性 |
| `docs/map/preview-flag-writers.md` | 365 | 2026-11-19 | 预览帧标志字（maskA）写者与预览/成片分岔 · 静态定案 |
| `docs/map/watch-recipes.md` | 376 | 2026-11-21 | libsim 内存观测：`tools/watch_field.py` 用法与判据 |
| `docs/map/BASELINE-2026-11-22.md` | 134 | 2026-11-22 | BASELINE 2026-11-22 — Phase 0 地图基线 |
| `docs/map/EMU-GATE-B.md` | 107 | 2026-11-22 | om-emu 门 B 错误路径动态证据（E-M10 II / E120） |
| `docs/map/L2-STATIONS-AUDIT.md` | 241 | 2026-11-22 | L2 九站 × 九字段完整性审计（P2B） |
| `docs/map/P2-ERROR-PATHS.md` | 106 | 2026-11-22 | P2 门 B：静态错误路径补证（mount_fs / still_write / playback） |
| `docs/map/P2-REPORT.md` | 152 | 2026-11-22 | Phase 2 首轮集成验收报告（P2 Round 1） |
| `docs/map/P2-ROOTS.md` | 192 | 2026-11-22 | P2 四条用例根入口收口（half_press / menu_ui / usb_ptp_file_access / mo |
| `docs/map/P2-STRUCT-READ.md` | 142 | 2026-11-22 | P2 结构体补读侧（t16） |
| `docs/map/P2B-ERROR-PATHS.md` | 160 | 2026-11-22 | P2B 门 B 剩余 4 条错误路径收口 |
| `docs/map/P2B-REPORT.md` | 130 | 2026-11-22 | P2B 集成与 P2 收口报告 |
| `docs/map/P3-CONSISTENCY.md` | 190 | 2026-11-22 | P3 一致性收口：决策面 / 用例 / 覆盖率 |
| `docs/map/P3-TABLES.md` | 225 | 2026-11-22 | P3 表与数据边界（最终收口） |
| `docs/map/P3-USE-CASES.md` | 131 | 2026-11-22 | P3 十条用例最终状态与门 A 结论 |
| `docs/map/PHASE1-REPORT.md` | 155 | 2026-11-22 | Phase 1 验收报告（E-M10 II 固件地图） |
| `docs/map/PHASE1B-REPORT.md` | 165 | 2026-11-22 | Phase 1.5 集成报告：模拟证据并入与覆盖率重算 |
| `docs/map/PHASE2-ROUND1-REPORT.md` | 152 | 2026-11-22 | Phase 2 首轮集成验收报告（P2 Round 1） |
| `docs/map/PSW-AUDIT.md` | 186 | 2026-11-22 | PSW / MDR 参数审计（t18） |
| `docs/map/TYPE-RECOVERY.md` | 175 | 2026-11-22 | TYPE-RECOVERY — CtxR 快照 / 记录布局类型恢复（t23 / P2B） |
| `docs/map/UNEXECUTED-PAGES.md` | 104 | 2026-11-22 | 三页为什么没有执行：0x60470000 / 0x60480000 / 0x60490000 |
| `docs/map/coverage-report.md` | 118 | 2026-11-22 | 地图覆盖率仪表盘（Phase 2 首轮） |
| `docs/map/ctx-dictionary.md` | 332 | 2026-11-22 | ctx 字段字典（合并版） |
| `docs/map/ctx-emu-watch.md` | 165 | 2026-11-22 | ctx 结构体 om-emu watchpoint 取证（t9，2026-11-22） |
| `docs/map/ctx-schema.md` | 446 | 2026-11-22 | ctx / 结构体类型化 schema —— Olympus E-M10 II 固件 |
| `docs/map/data-classification.md` | 148 | 2026-11-22 | 非代码区分类（Phase 0） |
| `docs/map/dead-zones.md` | 119 | 2026-11-22 | 落点黑名单：那些"看起来是空的"地方 |
| `docs/map/decision-surface.md` | 335 | 2026-11-22 | 决策面：10 条用例的可达集与 top-50 热点（Phase 2 P1） |
| `docs/map/emu-dynamic-calls.md` | 206 | 2026-11-22 | 动态间接调用轨迹（om-emu） |
| `docs/map/exec-map.md` | 284 | 2026-11-22 | E-M10 II：RAM 可执行地图（哪些区域能放我们自己的代码） |
| `docs/map/function-coverage.md` | 232 | 2026-11-22 | 函数覆盖与未识别区间（E-M10 II `0x0100` payload） |
| `docs/map/hook-sites.md` | 363 | 2026-11-22 | 三个运行时替换点（tone / 色度 / 矩阵） |
| `docs/map/indirect-calls.md` | 240 | 2026-11-22 | 间接调用解析（Phase 1） |
| `docs/map/m1c-sentinel-sd-design.md` | 185 | 2026-11-22 | M1c 设计：0x605F2600 哨兵 + SD 三问（一包两答） |
| `docs/map/map-cards/README.md` | 67 | 2026-11-22 | 地图卡（Map Cards） |
| `docs/map/map-cards/_INVENTORY.md` | 66 | 2026-11-22 | 旧地图文档入库清单 |
| `docs/map/map-cards/_TEMPLATE.md` | 46 | 2026-11-22 | 地图卡模板 |
| `docs/map/map-cards/fileif-task-context.md` | 84 | 2026-11-22 | SD 文件 API 的入口、调用面与任务上下文 |
| `docs/map/map-cards/hsl-standard-gate.md` | 78 | 2026-11-22 | HSL 在标准档为什么没接通：分发器与两道门 |
| `docs/map/map-cards/preview-fork.md` | 77 | 2026-11-22 | 预览与成片在 0x604B4B24 分岔：谁拷了什么 |
| `docs/map/mem-regions.md` | 350 | 2026-11-22 | E-M10 II 内存分区（静态分析） |
| `docs/map/use-cases/EMU-ROOTS.md` | 108 | 2026-11-22 | om-emu 事件根入口追踪：half_press / menu_ui |
| `docs/map/use-cases/README.md` | 114 | 2026-11-22 | L3 用例根入口卡（Phase 1） |
| `docs/map/use-cases/evidence/README.md` | 17 | 2026-11-22 | 门 B 模拟证据卡（om-emu / E120） |
| `docs/map/zero-run-candidates.md` | 152 | 2026-11-22 | seg3 三个最大零区：运行时有没有代码写它 |
| `docs/map/GATE-A-BLOCKERS.md` | 217 | 2026-11-23 | 门 A 阻塞矩阵与 10 用例真机证据清单 |
| `docs/map/HSL-HISTORY-AUDIT.md` | 200 | 2026-11-23 | HSL 历史实验与标准档路径审计 |
| `docs/map/HSL-PREVIEW-AUDIT.md` | 419 | 2026-11-23 | HSL / 预览历史结论交叉审计（t67） |
| `docs/map/HSL-TABLE-FORMAT.md` | 271 | 2026-11-23 | HSL 3028 B 表布局与 12 区记录格式（只读反推） |
| `docs/map/LEGACY-EXPERIMENT-INDEX.md` | 250 | 2026-11-23 | 旧代实验与文档索引（LEGACY-EXPERIMENT-INDEX） |
| `docs/map/MAP-PROGRAM.md` | 423 | 2026-11-23 | MAP-PROGRAM — E-M10 II 固件地图总计划（v0.1） |
| `docs/map/P3-REPORT.md` | 106 | 2026-11-23 | P3 最终报告（Phase 2B / P3 收口） |
| `docs/map/P4-APPLY-BUFFER.md` | 330 | 2026-11-23 | P4-APPLY-BUFFER — T0bA 的 640 B 载荷缓冲：栈 vs seg3 常驻 |
| `docs/map/P4-APPLY-MAP.md` | 325 | 2026-11-23 | P4-APPLY-MAP — T0b-Apply：当前 look 的读取点与三张目标表 |
| `docs/map/P4-FAMILY-KEY-AUDIT.md` | 89 | 2026-11-23 | B 方案：拍照上下文可读的全局按键状态审计 |
| `docs/map/P4-H4-REAL-PATH.md` | 284 | 2026-11-23 | P4-H4-REAL-PATH — H4 `0x606A7B8C` 真实半按路径审计 |
| `docs/map/P4-HOOK-PHASE-VERDICT.md` | 265 | 2026-11-23 | P4-HOOK-PHASE-VERDICT — LOOKS loader 钩点相位裁决与下一包最小实验（t47） |
| `docs/map/P4-LOOKS-DATA.md` | 170 | 2026-11-23 | P4 LOOKS 数据包（LOOKS1/LOOKS2.BIN）— 从 RELEASE_v1 活动表抽四档真实 look |
| `docs/map/P4-LOOKS-HOOK.md` | 342 | 2026-11-23 | P4-LOOKS-HOOK — P4.1 单拍读卡钩点审计（静态 / 门工具） |
| `docs/map/P4-SU-TIMING.md` | 124 | 2026-11-23 | SU `0x60479A77` 相对 tone 上传的时序审计 |
| `docs/map/P4-T0BL-DESIGN.md` | 472 | 2026-11-23 | P4.1-T0b-L 设计：64 B LOOKS 头 + `SELECT.TXT` 家族选择 |
| `docs/map/P4.1-ACCEPTANCE.md` | 481 | 2026-11-23 | P4.1 验收矩阵与真机测试计划 |
| `docs/map/P4.1-MEMORY-MAP.md` | 299 | 2026-11-23 | P4.1 内存布局：seg3 零区的三方分区（LOOKS loader / T0 / P40b） |
| `docs/map/P4.1-ROUND1-REPORT.md` | 238 | 2026-11-23 | P4.1 首轮集成报告：T0 候选包与门禁（t32–t39） |
| `docs/map/P4.1-T0-BUILD-PLAN.md` | 497 | 2026-11-23 | P4.1-T0 构建计划（t32 探针 + t33 格式 + t34 钩点审计 的集成） |
| `docs/map/P4.2-PLAN.md` | 326 | 2026-11-23 | P4.2 路线：HSL 标准档 → 预览/直出一致 → 颗粒/光晕（可选） |
| `docs/map/P4T0-AUDIT.md` | 283 | 2026-11-23 | P4T0 候选包独立复核（t39） |
| `docs/map/P4T0-BUILD-REPORT.md` | 276 | 2026-11-23 | P4T0 构建报告（P4.1-T0 候选包） |
| `docs/map/P4T0-OMEMU.md` | 131 | 2026-11-23 | P4T0 钩子执行路径：om-emu 与静态调用图评估 |
| `docs/map/P4T0-REPLAY.md` | 180 | 2026-11-23 | P4T0 的 APP1 装配 replay（libsim） |
| `docs/map/P4T0-VERDICT.md` | 301 | 2026-11-23 | P4T0 未命中集成裁决与 T0b 建议（t44） |
| `docs/map/P4T0-WRITERS.md` | 299 | 2026-11-23 | P4T0 记录写者与 X 指针静态普查（t41） |
| `docs/map/PREVIEW-CONSISTENCY-PLAN.md` | 207 | 2026-11-23 | 预览 / 直出一致性：离线验证方案 |
| `docs/map/PREVIEW-HISTORY-AUDIT.md` | 224 | 2026-11-23 | 预览 / 直出一致性：历史证据审计（只读） |
| `docs/map/T0BL-REAL-TEST.md` | 426 | 2026-11-23 | T0b-L / T0b-Apply 真机测试计划：A 单卡 + `SELECT.TXT` |
| `docs/map/T0BL-SIM-FLOW.md` | 176 | 2026-11-23 | T0b-L 全流程模拟（P4.1 T0b-L / t52） |
| `docs/map/T0bA-APPLY-AUDIT.md` | 169 | 2026-11-23 | T0bA apply 安全性审计：把 LOOKS 槽前 512 B 写进 `0x605DAF44 + ((L-1)<<9 |
| `docs/map/T0bA-AUDIT.md` | 196 | 2026-11-23 | T0bA 独立复核与上卡裁决 |
| `docs/map/T0bA-BUILD-REPORT.md` | 168 | 2026-11-23 | T0bA 构建报告（attempt 8）— tone-only apply 落地版 |
| `docs/map/T0bA-CRASH-REPRO.md` | 183 | 2026-11-23 | T0bA 带 LOOKS 的 apply 崩溃路径：libsim / om-emu 复现尝试与边界 |
| `docs/map/T0bA-CRASH-ROOT.md` | 235 | 2026-11-23 | T0bA 重启根因：APP1/JPEG 写卡窗口与文件 I/O 重入 |
| `docs/map/T0bA2-AUDIT.md` | 250 | 2026-11-23 | T0bA 根因与 T0bA2 设计独立审计 |
| `docs/map/T0bA2-DESIGN.md` | 415 | 2026-11-23 | T0bA2 安全触发设计：把 LOOKS 读移出 JPEG 写卡窗口 |
| `docs/map/T0bA2-P0-BUILD.md` | 203 | 2026-11-23 | T0bA2-P0 构建报告（A0：挂载处只读，包标记 D=P4R） |
| `docs/map/T0bA2-P0-RESULT.md` | 49 | 2026-11-23 | T0bA2-P0 真机结果（2026-11-23 22:35） |
| `docs/map/T0bA2-P0b-AUDIT.md` | 477 | 2026-11-23 | T0bA2-P0b 独立审核（正常挂载钩只读包） |
| `docs/map/T0bA2-P0b-BUILD.md` | 185 | 2026-11-23 | T0bA2-P0b 构建与离线门禁（t79 修复版） |
| `docs/map/T0bA2-P0b-RESULT.md` | 87 | 2026-11-23 | T0bA2-P0b 真机结果：挂载钩仍未执行 |
| `docs/map/T0bA2-P0b2C-AUDIT.md` | 186 | 2026-11-23 | T0bA2-P0b2C 独立审核：JPEG close 之后读卡 |
| `docs/map/T0bA2-P0b2C-BUILD.md` | 279 | 2026-11-23 | T0bA2-P0b2-C 构建报告（JPEG close 之后只读 LOOKS/P4TEST） |
| `docs/map/T0bA2-P0b2C-DESIGN.md` | 84 | 2026-11-23 | T0bA2-P0b2-C 设计：JPEG close 之后读一次 |
| `docs/map/T0bA2-P0b2C2-BUILD.md` | 262 | 2026-11-23 | T0bA2-P0b2-C2 构建报告（APP1 照片门控 + JPEG close 之后只读 LOOKS/P4TEST） |
| `docs/map/T0bL-AUDIT.md` | 334 | 2026-11-23 | T0b-L 独立复核与上卡裁决（t54，两次审计） |
| `docs/map/T0bL-BUILD-REPORT.md` | 229 | 2026-11-23 | T0bL 候选包构建报告（64 B LOOKS 头 + SELECT.TXT 家族选择） |
| `docs/map/T0bL-ROUND1-REPORT.md` | 185 | 2026-11-23 | T0b-L 首轮集成报告（t55） |
| `docs/map/T0bL-STAGE-L-RESULT.md` | 61 | 2026-11-23 | T0b-L Stage L 真机结果（2026-11-23） |
| `docs/map/preview-chain.md` | 217 | 2026-11-23 | 预览链（LV/EVF）× 成片链（JPEG）：分岔点、补丁可见性、Portrait 偏灰 |
| `docs/map/use-cases/evidence/real-2026-11-23/README.md` | 9 | 2026-11-23 | 真机证据 2026-11-23 |
| `docs/map/P0S-S1-TIMING.md` | 103 | 2026-11-24 | P0S-1 · S1 边沿 → AE/AF 时序审计 |
| `docs/map/P0S0A-AUDIT.md` | 93 | 2026-11-24 | P0S-0A 只记录探针独立审核（t90） |
| `docs/map/P0S0A-BUILD.md` | 225 | 2026-11-24 | P0S-0A 构建报告：半按只读探针（**无 fileif**） |
| `docs/map/P0S0B-AUDIT.md` | 184 | 2026-11-24 | P0S-0B 键码入口只记录探针独立审核（t92） |
| `docs/map/P0S0B-BUILD.md` | 214 | 2026-11-24 | P0S-0B 构建报告：键码入口只记录探针（零 fileif） |
| `docs/map/P0S0B-RESULT.md` | 43 | 2026-11-24 | P0S-0B 真机结果：`0x60180164` 收到 S1 键码 `0x100` |
| `docs/map/P0S0R-AUDIT.md` | 213 | 2026-11-24 | P0S-0R 半按只读探针 · 独立审计 |
| `docs/map/P0S0R-BUILD.md` | 194 | 2026-11-24 | P0S-0R 构建报告：半按只读探针（双钩 + EXIF 摘要） |
| `docs/map/P0S2-AUDIT.md` | 312 | 2026-11-24 | P0S-2 两阶段探针独立审核 |
| `docs/map/P0S2-BUILD.md` | 232 | 2026-11-24 | P0S-2 构建报告：两阶段探针（半按只读 → 第二次半按 apply 一个 tone 槽） |
| `docs/map/P4-FAMILY-SELECT.md` | 295 | 2026-11-24 | P4-FAMILY-SELECT — 胶片家族选择：A 单卡 + SELECT.TXT / B 按键 / C 菜单 |
| `docs/map/S1-EVENT-AUDIT.md` | 188 | 2026-11-24 | S1 半按事件入口审计（P0S 前置） |
| `docs/map/S1-KEYCODE-PROBE.md` | 144 | 2026-11-24 | S1 半按键码 · 模拟器探针（P0S-0） |
| `docs/map/T0bA2-P0b2C2-AUDIT.md` | 312 | 2026-11-24 | T0bA2-P0b2-C2 独立审核：照片门控 + close 后读 |
| `docs/map/HSL-STANDARD-PATCH.md` | 283 | 2026-11-25 | HSL 标准档补丁设计（三处 + 表数据） |
| `docs/map/EMULATOR-MATRIX.md` | 396 | 2026-11-27 | 三模拟器能力矩阵（Phase 1） |
| `docs/map/MAINCPU-HANDLER-AUDIT.md` | 246 | 2026-11-27 | 主 CPU handler 触发链与 SCPU 误判复核（t238） |
| `docs/map/MAINCPU-HANDLER-STATUS.md` | 65 | 2026-11-27 | 主 CPU handler 链：t236/t237/t238 裁决记录 |
| `docs/map/MAINCPU-HANDLER-TRIGGER.md` | 180 | 2026-11-27 | 主 CPU 触发链与 handler 审计（`0x60DA4C74[15]` → `0x607A98CC` → 21+5 |
| `docs/map/SCPU-CLASSIFY.md` | 120 | 2026-11-27 | 0x607A / 0x609 / 0x610 三簇归属判定（SCPU/ISP vs 主 CPU） |
| `docs/map/CPU-SCPU-MAILBOX.md` | 55 | 2026-11-28 | CPU → SCPU 邮箱（E120 v1.4） |
| `docs/map/CPU-SCPU-PAYLOAD.md` | 173 | 2026-11-28 | 主 CPU→SCPU 图像/色彩参数与邮箱 payload（t240） |
| `docs/map/field-access.md` | 2828 | 2026-11-28 | ctx 字段访问图（字段 → 读者 / 写者） |
| `docs/map/A1B-SLOT0-VERIFY.md` | 118 | 2026-11-30 | A1b：每档 52 B 块 slot0 指针验证 |
| `docs/map/CPU2-YC-AUDIT.md` | 126 | 2026-11-30 | CPU2/YC B1 审计（t281） |
| `docs/map/CPU2-YC-CANDIDATES.md` | 81 | 2026-11-30 | CPU2 YC 层：E-M10 II 候选 writer 与 17 字曲线审计（B1） |
| `docs/map/DESCRIPTOR-604B8F1A-RESOLVER.md` | 272 | 2026-11-30 | 0x604B8F1A 独立复核：key 表、52 B 描述符、标准 V/N/M/P |
| `docs/map/DESCRIPTOR-604B8F1A-STRUCTS.md` | 137 | 2026-11-30 | DESCRIPTOR-604B8F1A-STRUCTS — 52 B 六轴运行时块的结构与消费者 |
| `docs/map/DESCRIPTOR-604B8F1A.md` | 124 | 2026-11-30 | 52 B 描述符 0x604B8F1A：A1 合并结论 |
| `docs/map/P4-LOOKS-FORMAT.md` | 302 | 2026-12-01 | P4.1 LOOKS.BIN —— 卡上 4–8 槽格式设计（v1） |
| `docs/map/P4-SD-READ-PROBE.md` | 393 | 2026-12-01 | P4.1-T0：SD 读卡探针设计（P4-SD-READ-PROBE） |
| `docs/map/INDEX.md` | 95 | 2026-12-04 | map/ 索引（结构图与地址图） |
| `docs/map/LEDGER.md` | 59 | 2026-12-04 | 地址台账（LEDGER） |

## NOTES — 子系统知识库（新）（7 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/notes/00-SYSTEM.md` | 32 | 2026-12-05 | 00-SYSTEM —— 镜像、内存、启动链、恢复 |
| `docs/notes/10-MENU.md` | 26 | 2026-12-05 | 10-MENU —— 菜单值列表 |
| `docs/notes/20-GUI.md` | 28 | 2026-12-05 | 20-GUI —— GUI 数据、图片、字体、调色板 |
| `docs/notes/30-UPDATER.md` | 31 | 2026-12-05 | 30-UPDATER —— 卡更新器（文件表 / item 类型 / 目标区） |
| `docs/notes/40-COLOR.md` | 32 | 2026-12-05 | 40-COLOR —— 色彩管线（本项目独有） |
| `docs/notes/CAPABILITY.md` | 30 | 2026-12-05 | CAPABILITY —— 能力边界（能改 / 要真机 / 加不了） |
| `docs/notes/README.md` | 20 | 2026-12-05 | E120 notes —— 按子系统的可复现知识库 |

## OTHER — 其他（202 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `analysis/notes_block0.md` | 461 | 2026-11-09 | OLYMPUS E-M10 Mark II 主代码块（block0）结构地图 |
| `analysis/notes_calls.md` | 345 | 2026-11-09 | 0. 结论速览 |
| `analysis/notes_firmup.md` | 553 | 2026-11-09 | E-M10 Mark II 固件更新链（`[firmup]` 模块）逆向报告 |
| `analysis/notes_res.md` | 615 | 2026-11-09 | E-M10 Mark II 资源块分析笔记（component 0101 / 0106） |
| `analysis/notes_settings.md` | 350 | 2026-11-09 | 设置注册表与标签索引（block0 0x36F000 区 + block1 语言表） |
| `refs/caduceus-ep7__docs_CODE_SPACE_MAP.md` | 146 | 2026-11-09 | Code-space allocation map (E-P7 1.1 main) |
| `refs/caduceus-ep7__docs_FINDINGS.md` | 21 | 2026-11-09 | E-P7 1.1 (build 1100) findings |
| `refs/caduceus-ep7__docs_FIRMWARE_GUIDE.md` | 692 | 2026-11-09 | Caduceus firmware guide: the E-P7 1.1 firmware, and how to p |
| `refs/em10-fw__notes_README.md` | 408 | 2026-11-09 | Olympus OM-D E-M10 (Mark I) firmware v1.4 — notes |
| `refs/em10-fw__notes_focus.md` | 130 | 2026-11-09 | Focus features and the focus-bracketing backport question |
| `refs/em10-fw__notes_improvements.md` | 134 | 2026-11-09 | What can actually be improved |
| `refs/em10-fw__notes_menu.md` | 293 | 2026-11-09 | Menu system and the homebrew page |
| `refs/em10-fw__notes_plugins.md` | 633 | 2026-11-09 | Homebrew plugins |
| `refs/em10-fw__notes_subsystems.md` | 103 | 2026-11-09 | Subsystems |
| `refs/em10-fw__notes_system.md` | 248 | 2026-11-09 | System: boot, memory, OS, debug shells |
| `refs/em10-fw__tools_em10ctl_README.md` | 68 | 2026-11-09 | em10ctl — the real menu |
| `refs/oly_fw_analysis__docs_README.md` | 39 | 2026-11-09 | Research reference |
| `refs/oly_fw_analysis__docs_boot_pen-f_FUNCTION_MAP.md` | 192 | 2026-11-09 | PEN-F startup function and service map |
| `refs/oly_fw_analysis__docs_color_pen-f_HSL_TABLES.md` | 84 | 2026-11-09 | HSL tables, sector order and value scales |
| `refs/oly_fw_analysis__docs_format_CONTAINERS.md` | 77 | 2026-11-09 | Firmware containers and checksums |
| `refs/oly_fw_analysis__docs_format_pen-f_ADDRESS_SPACES.md` | 59 | 2026-11-09 | Address spaces and loaded sections |
| `refs/oly_fw_analysis__docs_safety_CODE_SPACE.md` | 83 | 2026-11-09 | Finding space for added code |
| `refs/oly_fw_analysis__docs_tooling_EMULATOR.md` | 121 | 2026-11-09 | MN103 emulator and native-call harness |
| `refs/om-emu-main/BLOBS.md` | 21 | 2026-11-09 | Large blobs |
| `refs/om-emu-main/README.md` | 123 | 2026-11-09 | OM-Emu |
| `refs/om-emu-main/analysis/feature-gap/README.md` | 113 | 2026-11-09 | OM-1 to OM-1 Mark II: the feature gap and what could be unlo |
| `refs/om-emu-main/analysis/lens-gates/README.md` | 151 | 2026-11-09 | OM-1 lens gates: 50 fps SH2 and focus stacking (2026-10-13) |
| `refs/om-emu-main/analysis/nd128/README.md` | 106 | 2026-11-09 | OM-1 ND128: an offline experiment (2026-10-06) |
| `refs/om-emu-main/analysis/oly-fw-analysis/README.md` | 376 | 2026-11-09 | fishcu/oly_fw_analysis: a study for om-emu (2026-10-29) |
| `refs/om-emu-main/analysis/om-c-firmware/README.md` | 377 | 2026-11-09 | azqeurio/om-c-firmware: a study for om-emu (2026-11-02) |
| `refs/om-emu-main/docs/README.md` | 62 | 2026-11-09 | Docs |
| `refs/om-emu-main/docs/ROADMAP.md` | 778 | 2026-11-09 | OM-Emu roadmap |
| `refs/om-emu-main/docs/a53-spec.md` | 447 | 2026-11-09 | The OM-1's Cortex-A53: firmware, hardware and an LLE plan |
| `refs/om-emu-main/docs/firmware-container.md` | 141 | 2026-11-09 | Firmware acquisition and the .BIN container |
| `refs/om-emu-main/docs/hle-gaps.md` | 3382 | 2026-11-09 | HLE gaps: what a complete HLE of the OM-1 still needs |
| `refs/om-emu-main/docs/mn10300-isa-spec.md` | 755 | 2026-11-09 |  |
| `refs/om-emu-main/docs/model-survey.md` | 1880 | 2026-11-09 | Model survey |
| `refs/om-emu-main/docs/om1-cores-spec.md` | 263 | 2026-11-09 | OM-1 CPU cores: who runs what |
| `refs/om-emu-main/docs/om1-input-spec.md` | 200 | 2026-11-09 | OM-1 inputs in the lab: keys, dials, switches, touch |
| `refs/om-emu-main/docs/om1-intc-timer-spec.md` | 108 | 2026-11-09 | OM-1 interrupt controller and timer block in the lab |
| `refs/om-emu-main/docs/om1-kernel-spec.md` | 219 | 2026-11-09 | OM-1 uITRON kernel, run natively in the lab ("K-native") |
| `refs/om-emu-main/docs/om1-menu-spec.md` | 440 | 2026-11-09 | OM-1 menu pages: data, GUI path and the M5 reference |
| `refs/om-emu-main/docs/om1-scpu-spec.md` | 393 | 2026-11-09 | OM-1 sub-CPU (SCPU) firmware |
| `refs/om-emu-main/docs/om1-settings-spec.md` | 329 | 2026-11-09 | OM-1 settings store and the SCPU interface |
| `refs/om-emu-main/docs/om1-shutter-spec.md` | 1168 | 2026-11-09 | Shutter, movie key and image sensor: findings and plan |
| `refs/om-emu-main/docs/om1-subject-spec.md` | 1454 | 2026-11-09 |  |
| `refs/om-emu-main/docs/om1-text-spec.md` | 418 | 2026-11-09 | OM-1 GUI text: resources, fonts and the firmware text path |
| `refs/om-emu-main/docs/om1-udf-spec.md` | 311 | 2026-11-09 | OM-1 UDF semantics: final spec |
| `refs/om-emu-main/docs/om1-vsc-spec.md` | 604 | 2026-11-09 | OM-1 VSC display compositor: register spec and lab model |
| `refs/om-emu-main/emu/ARCHITECTURE.md` | 197 | 2026-11-09 | emu architecture |
| `refs/om-emu-main/emu/FIDELITY-NOTES.md` | 504 | 2026-11-09 | emu emulation fidelity notes |
| `refs/om-emu-main/emu/README.md` | 819 | 2026-11-09 | emu: the OM-Emu emulator and lab |
| `refs/om-emu-main/tools/a53-oracle/README.md` | 280 | 2026-11-09 | A53 oracle |
| `refs/om-emu-main/tools/m4-oracle/README.md` | 49 | 2026-11-09 | Cortex-M4 oracle |
| `tools/mn10300_asm_report.md` | 400 | 2026-11-09 | MN10300/AM33-2 汇编器（编码器）交付报告 |
| `tools/mn10300_dis_report.md` | 300 | 2026-11-09 | MN10300 / AM33-2 反汇编器（E-M10 Mark II 固件）— 实现与验证报告 |
| `analysis/notes_color.md` | 219 | 2026-11-10 | 色彩挂点定位（E-M10 II v1.4，基址 0x60021020） |
| `analysis/notes_curves.md` | 95 | 2026-11-10 | 固件曲线单元（88 条，100 B/条） |
| `analysis/notes_rawfit.md` | 50 | 2026-11-10 | RAW → 直出 JPEG 渲染链分析（2026-11-10） |
| `refs/fishcu/docs__boot__e-m10__RECOVERY.md` | 95 | 2026-11-10 | E-M10 I boot and recovery |
| `refs/fishcu/docs__color__e-m10__PROCESSING.md` | 64 | 2026-11-10 | E-M10 I image-processing extensions |
| `refs/fishcu/docs__tooling__e-m10__PLUGINS.md` | 90 | 2026-11-10 | E-M10 I SD-card plugins |
| `build/README.md` | 31 | 2026-11-13 | build/ 目录说明（2026-11-13 整理） |
| `refs/shoots/README.md` | 39 | 2026-11-13 | 实拍照片归档（按固件版本） |
| `.research_tmp/cad/ATLAS.md` | 1152 | 2026-11-14 | E-P7 1.1 stock firmware atlas |
| `.research_tmp/cad/FILM_LOOK.md` | 396 | 2026-11-14 | Film look beyond HSL: halation, bloom, grain, curves and den |
| `.research_tmp/cad/FILM_SIMS.md` | 845 | 2026-11-14 | Fujifilm film simulations: what they are, and how to approxi |
| `.research_tmp/cad/FUJI_GAPS.md` | 255 | 2026-11-14 | Fuji-style gaps, re-examined: E-P7 1.1 image-processor primi |
| `.research_tmp/cad/HSL_PORT.md` | 300 | 2026-11-14 | Porting the PEN-F HSL patch to the E-P7 1.1 |
| `.research_tmp/cad/RE_CAPTURE.md` | 261 | 2026-11-14 | Capture tasks, crash handling and the v0.31a crash (E-P7 1.1 |
| `.research_tmp/cad/SPLIT_TONE.md` | 159 | 2026-11-14 | Split toning on the E-P7 (scope, 2026-11-12) |
| `.research_tmp/cad/TONE_ENDS.md` | 273 | 2026-11-14 | Per-profile tone: Blacks / Whites and per-look H/S/M (E-P7 1 |
| `.research_tmp/cad/VIDEO_LOG.md` | 329 | 2026-11-14 | Log video profile on the E-P7 1.1 |
| `.research_tmp/cad/WB_AND_MONO.md` | 189 | 2026-11-14 | Per-profile WB fine-tune and MONO slots rendering colour (E- |
| `.research_tmp/cad/alldocs/APERTURE_RING.md` | 117 | 2026-11-14 | Lens aperture ring (Panasonic/Leica) on the E-P7 1.1 |
| `.research_tmp/cad/alldocs/AP_CUSTOM.md` | 327 | 2026-11-14 | AP Custom: Vivid on the AP dial position as its own colour s |
| `.research_tmp/cad/alldocs/ASPECT.md` | 533 | 2026-11-14 | Still aspect ratios: XPan 65:24 and 21:9 (E-P7 1.1) |
| `.research_tmp/cad/alldocs/ATLAS.md` | 1152 | 2026-11-14 | E-P7 1.1 stock firmware atlas |
| `.research_tmp/cad/alldocs/AUTOLOAD.md` | 74 | 2026-11-14 | Card files without a half-press (design, not built) |
| `.research_tmp/cad/alldocs/BLOOM_HALATION.md` | 193 | 2026-11-14 | Bloom and halation on COLOR (Color Profile) stills: E-P7 1.1 |
| `.research_tmp/cad/alldocs/BODIES.md` | 43 | 2026-11-14 | Which other Olympus bodies could run Caduceus? |
| `.research_tmp/cad/alldocs/BOOTLOOP_T3.md` | 208 | 2026-11-14 | Test 3 bootloop: root-cause analysis (offline) |
| `.research_tmp/cad/alldocs/BUTTONS.md` | 244 | 2026-11-14 | Button remapping and arrow-pad customisation (E-P7 1.1) |
| `.research_tmp/cad/alldocs/CLARITY.md` | 109 | 2026-11-14 | Clarity (local contrast) on COLOR stills: E-P7 1.1 |
| `.research_tmp/cad/alldocs/CODE_SPACE_MAP.md` | 272 | 2026-11-14 | Code-space allocation map (E-P7 1.1 main) |
| `.research_tmp/cad/alldocs/CODE_SPACE_SURVEY.md` | 321 | 2026-11-14 | Code-space survey (E-P7 1.1 main): dead stock regions and pl |
| `.research_tmp/cad/alldocs/EXTRAS_MENU_V2.md` | 170 | 2026-11-14 | Extras menu v2: design (E-P7 1.1) |
| `.research_tmp/cad/alldocs/EXTRAS_OVERLAY.md` | 164 | 2026-11-14 | Extras overlay: text rows over the Colour Profile editor (E- |
| `.research_tmp/cad/alldocs/FEATURE_GAPS.md` | 309 | 2026-11-14 | E-P7 feature opportunities |
| `.research_tmp/cad/alldocs/FILM_DOWN_CRASH.md` | 87 | 2026-11-14 | Down on the film select screen crashes (issue #48, v0.32a, 2 |
| `.research_tmp/cad/alldocs/FILM_LIBRARY.md` | 536 | 2026-11-14 | Film Simulation library (format v2) and on-camera "Film Sim" |
| `.research_tmp/cad/alldocs/FILM_LOOK.md` | 396 | 2026-11-14 | Film look beyond HSL: halation, bloom, grain, curves and den |
| `.research_tmp/cad/alldocs/FILM_MENU_V2.md` | 224 | 2026-11-14 | Film-sims menu v2: pick any library look on the camera (E-P7 |
| `.research_tmp/cad/alldocs/FILM_SIMS.md` | 845 | 2026-11-14 | Fujifilm film simulations: what they are, and how to approxi |
| `.research_tmp/cad/alldocs/FINDINGS.md` | 21 | 2026-11-14 | E-P7 1.1 (build 1100) findings |
| `.research_tmp/cad/alldocs/FIRMWARE_GUIDE.md` | 694 | 2026-11-14 | Caduceus firmware guide: the E-P7 1.1 firmware, and how to p |
| `.research_tmp/cad/alldocs/FUJI_GAPS.md` | 255 | 2026-11-14 | Fuji-style gaps, re-examined: E-P7 1.1 image-processor primi |
| `.research_tmp/cad/alldocs/GRAIN_HANG.md` | 165 | 2026-11-14 | Keys stop working after a grain shot on v0.32 (2026-11-13) |
| `.research_tmp/cad/alldocs/GRAIN_PORT.md` | 673 | 2026-11-14 | Film grain on COLOR (Color Profile) images: E-P7 1.1 |
| `.research_tmp/cad/alldocs/GUIDE.md` | 152 | 2026-11-14 | Caduceus quick guide (E-P7, v0.31d) |
| `.research_tmp/cad/alldocs/HALATION_RED.md` | 878 | 2026-11-14 | Red halation per slot ("red bloom", effect_id 2) |
| `.research_tmp/cad/alldocs/HSL_PORT.md` | 300 | 2026-11-14 | Porting the PEN-F HSL patch to the E-P7 1.1 |
| `.research_tmp/cad/alldocs/I18N_ZH.md` | 149 | 2026-11-14 | Simplified Chinese labels (issue #46) |
| `.research_tmp/cad/alldocs/INSTALL.md` | 191 | 2026-11-14 | Installing Caduceus |
| `.research_tmp/cad/alldocs/ISSUES_19_20.md` | 325 | 2026-11-14 | GitHub issues #19 and #20 (v0.20): findings and fixes |
| `.research_tmp/cad/alldocs/JPEG_QUALITY.md` | 71 | 2026-11-14 | Finer JPEGs ("more super fine"): first look |
| `.research_tmp/cad/alldocs/LENS_BUTTONS.md` | 50 | 2026-11-14 | Lens buttons (L-Fn / AF-stop) on the E-P7: feasibility |
| `.research_tmp/cad/alldocs/LIBRARY_V1.md` | 269 | 2026-11-14 | Look library v1 |
| `.research_tmp/cad/alldocs/LIVE_ND.md` | 775 | 2026-11-14 | Live ND on the E-P7 |
| `.research_tmp/cad/alldocs/LOG_VIEW_ASSIST.md` | 373 | 2026-11-14 | View Assist for log video (E-P7 1.1): feasibility |
| `.research_tmp/cad/alldocs/LOOK_EDITOR.md` | 322 | 2026-11-14 | In-camera look editor (E-P7 1.1): design |
| `.research_tmp/cad/alldocs/LOOK_EXTRAS.md` | 177 | 2026-11-14 | In-camera extras: clarity slider, grain, WB shift (E-P7 1.1) |
| `.research_tmp/cad/alldocs/LOOK_MENUS.md` | 125 | 2026-11-14 | Real list / slider menus for looks and extras (E-P7 1.1): fe |
| `.research_tmp/cad/alldocs/LOOK_PICKER.md` | 291 | 2026-11-14 | On-camera Film Sim picker (phase 3): design |
| `.research_tmp/cad/alldocs/LV_ART_PREVIEW.md` | 233 | 2026-11-14 | Live-view preview of our looks through the Art Filter LV pip |
| `.research_tmp/cad/alldocs/LV_BUNDLES.md` | 194 | 2026-11-14 | Live-view bundle H/L (E-P7 1.1) |
| `.research_tmp/cad/alldocs/MIN_SHUTTER.md` | 194 | 2026-11-14 | Minimum shutter speed (ISO-Auto "Lowest S/S Setting") on the |
| `.research_tmp/cad/alldocs/MONO_COLOUR.md` | 231 | 2026-11-14 | MONO slots rendering colour (E-P7 1.1) |
| `.research_tmp/cad/alldocs/MONO_PRESETS.md` | 210 | 2026-11-14 | Mono film presets on the stock Mono Profile editors (E-P7 1. |
| `.research_tmp/cad/alldocs/MOVIE_COLOUR.md` | 283 | 2026-11-14 | Colour Profile looks in movie mode (E-P7 1.1): feasibility |
| `.research_tmp/cad/alldocs/MY_PROFILES.md` | 13 | 2026-11-14 | User's stock Colour Profile settings (from EXIF, Ballarat sh |
| `.research_tmp/cad/alldocs/OM3_NOTES.md` | 142 | 2026-11-14 | What we learnt from Caduceus for OM-3 |
| `.research_tmp/cad/alldocs/OMC_FEATURES.md` | 66 | 2026-11-14 | om-c-firmware (azqeurio / "db firmware") and Caduceus |
| `.research_tmp/cad/alldocs/OSD.md` | 260 | 2026-11-14 | E-P7 1.1 OSD resources (component kind 0x101) |
| `.research_tmp/cad/alldocs/PACKS.md` | 220 | 2026-11-14 | Preset look packs |
| `.research_tmp/cad/alldocs/PIP_FOCUS.md` | 62 | 2026-11-14 | Picture-in-picture focus assist (issue #18): feasibility |
| `.research_tmp/cad/alldocs/PLUGINS.md` | 502 | 2026-11-14 | SD-card plugins (E-P7 1.1, v0.32 early test) |
| `.research_tmp/cad/alldocs/PORT_CANON_1100D.md` | 164 | 2026-11-14 | Caduceus looks on a Canon EOS 1100D (Rebel T3): feasibility |
| `.research_tmp/cad/alldocs/PORT_EM10IV.md` | 80 | 2026-11-14 | Porting Caduceus to the E-M10 IV: feasibility |
| `.research_tmp/cad/alldocs/PORT_EM5III.md` | 159 | 2026-11-14 | Porting Caduceus to the E-M5 Mark III: first-glance feasibil |
| `.research_tmp/cad/alldocs/PROFILE_BUNDLES.md` | 66 | 2026-11-14 | Profile bundles |
| `.research_tmp/cad/alldocs/PROFILE_INDEX_WB.md` | 142 | 2026-11-14 | Active profile index, WB fine-tune, MONO slots (E-P7 1.1) |
| `.research_tmp/cad/alldocs/REA_SETUP.md` | 121 | 2026-11-14 | REA setup for the E-P7 1.1 main image |
| `.research_tmp/cad/alldocs/REVIEW_SD_V2.md` | 221 | 2026-11-14 | Independent review: SD look loader v2 (`patches/sd_bundles_v |
| `.research_tmp/cad/alldocs/REVIEW_fixed_hl.md` | 226 | 2026-11-14 | Independent review: E-P7 1.1 "fixed H/L" patch |
| `.research_tmp/cad/alldocs/REVIEW_v03.md` | 227 | 2026-11-14 | Independent review: E-P7 1.1 custom firmware v0.3 (117 edits |
| `.research_tmp/cad/alldocs/REVIEW_v04.md` | 246 | 2026-11-14 | Independent review: E-P7 1.1 custom firmware v0.4 full build |
| `.research_tmp/cad/alldocs/RE_AE.md` | 157 | 2026-11-14 | AE: cadence, exposure fields, Auto ISO / shift / gradation h |
| `.research_tmp/cad/alldocs/RE_AUTONAME.md` | 264 | 2026-11-14 | Bulk decompile and auto-naming (round R1.5) |
| `.research_tmp/cad/alldocs/RE_CAPTURE.md` | 261 | 2026-11-14 | Capture tasks, crash handling and the v0.31a crash (E-P7 1.1 |
| `.research_tmp/cad/alldocs/RE_DRAW_PLUGIN.md` | 285 | 2026-11-14 | Drawing primitives and a card-loaded plugin layer (E-P7 1.1) |
| `.research_tmp/cad/alldocs/RE_HANDOFF.md` | 311 | 2026-11-14 | Map your own body: reusing the E-P7 atlas on other Olympus/O |
| `.research_tmp/cad/alldocs/RE_LIVEVIEW.md` | 133 | 2026-11-14 | Live-view job lifecycle and stills RGB gamma (E-P7 1.1) |
| `.research_tmp/cad/alldocs/RE_PRIVATE.md` | 43 | 2026-11-14 | What stays private, and where it lives |
| `.research_tmp/cad/alldocs/RE_ROUNDS.md` | 28 | 2026-11-14 | Reverse-engineering rounds (stock-firmware mapping) |
| `.research_tmp/cad/alldocs/RE_SETTINGS.md` | 217 | 2026-11-14 | Settings store: catalogue, banks, persistence (E-P7 1.1) |
| `.research_tmp/cad/alldocs/RE_UI.md` | 606 | 2026-11-14 | UI framework: state machine, screens, menus, key routing (E- |
| `.research_tmp/cad/alldocs/SD_BUNDLES.md` | 206 | 2026-11-14 | SD-card bundle loading, phase 1 (data only) |
| `.research_tmp/cad/alldocs/SD_BUNDLES_V2.md` | 253 | 2026-11-14 | SD-card look loader v2 (post-boot trigger: first half-press) |
| `.research_tmp/cad/alldocs/SD_BUNDLES_V3.md` | 133 | 2026-11-14 | SD-card look loader v3 (no stores into the loaded image) |
| `.research_tmp/cad/alldocs/SD_MODS.md` | 32 | 2026-11-14 | SD-card mod loading (design) |
| `.research_tmp/cad/alldocs/SD_REJECT.md` | 132 | 2026-11-14 | Why the SD updater rejected the stock main-only package (E-P |
| `.research_tmp/cad/alldocs/SD_UPDATE.md` | 340 | 2026-11-14 | E-P7 1.1 SD / USB firmware-update path |
| `.research_tmp/cad/alldocs/SD_V2_CRASH.md` | 324 | 2026-11-14 | Test 7 crash: SD loader v2 on the first half-press (offline  |
| `.research_tmp/cad/alldocs/SHARPENING_OFF.md` | 152 | 2026-11-14 | Sharpening off per Color Profile (E-P7 1.1) |
| `.research_tmp/cad/alldocs/SPLIT_TONE.md` | 159 | 2026-11-14 | Split toning on the E-P7 (scope, 2026-11-12) |
| `.research_tmp/cad/alldocs/SPLIT_TONE_G1.md` | 131 | 2026-11-14 | Split tone at G1 (alternative, not built), framing grid note |
| `.research_tmp/cad/alldocs/TONE_ENDS.md` | 273 | 2026-11-14 | Per-profile tone: Blacks / Whites and per-look H/S/M (E-P7 1 |
| `.research_tmp/cad/alldocs/UNLOCK_LEADS.md` | 122 | 2026-11-14 | Issue #10 unlock leads: Flat, focus bracketing, High Res, Pr |
| `.research_tmp/cad/alldocs/V02_BUNDLES.md` | 309 | 2026-11-14 | v0.2 profile bundles: per-profile H/L (E-P7 1.1) |
| `.research_tmp/cad/alldocs/VIDEO_HIDDEN.md` | 244 | 2026-11-14 | Hidden video features and other requests: feasibility (E-P7  |
| `.research_tmp/cad/alldocs/VIDEO_LOG.md` | 329 | 2026-11-14 | Log video profile on the E-P7 1.1 |
| `.research_tmp/cad/alldocs/VIDEO_ROTATION.md` | 185 | 2026-11-14 | Vertical video: recording rotation in E-P7 movie files |
| `.research_tmp/cad/alldocs/VIGNETTE.md` | 52 | 2026-11-14 | Vignette as an Extras sector (8; 6/7 are Blacks/Whites since |
| `.research_tmp/cad/alldocs/VIGNETTE_FIX.md` | 87 | 2026-11-14 | Lens shading correction on COLOR profiles (sector 8 VigFix): |
| `.research_tmp/cad/alldocs/WB_AND_MONO.md` | 189 | 2026-11-14 | Per-profile WB fine-tune and MONO slots rendering colour (E- |
| `.research_tmp/cad/alldocs/WB_PATCH.md` | 172 | 2026-11-14 | Per-profile WB fine-tune patch (E-P7 1.1) |
| `.research_tmp/em10/README.md` | 205 | 2026-11-14 | em10-fw |
| `.research_tmp/em10/notes/README.md` | 408 | 2026-11-14 | Olympus OM-D E-M10 (Mark I) firmware v1.4 — notes |
| `.research_tmp/em10/notes/improvements.md` | 134 | 2026-11-14 | What can actually be improved |
| `.research_tmp/em10/notes/plugins.md` | 633 | 2026-11-14 | Homebrew plugins |
| `.research_tmp/oly/README.md` | 41 | 2026-11-14 | Olympus / OM System firmware research |
| `.research_tmp/oly/docs/color/MODES.md` | 56 | 2026-11-14 | Picture modes and creative controls |
| `.research_tmp/oly/docs/color/e-m10/PROCESSING.md` | 64 | 2026-11-14 | E-M10 I image-processing extensions |
| `.research_tmp/oly/docs/color/pen-f/CAPTURE_PARAMETERS.md` | 82 | 2026-11-14 | Per-image parameters and asynchronous processing |
| `.research_tmp/oly/docs/color/pen-f/CREATIVE_PROCESSING_JOBS.md` | 109 | 2026-11-14 | COLOR and MONO processing jobs |
| `.research_tmp/oly/docs/color/pen-f/EDIT_AND_CAPTURE_MAP.md` | 305 | 2026-11-14 | PEN-F COLOR edit, capture and completion map |
| `.research_tmp/oly/docs/color/pen-f/HSL_TABLES.md` | 84 | 2026-11-14 | HSL tables, sector order and value scales |
| `.research_tmp/oly/docs/color/pen-f/STRUCTURES.md` | 239 | 2026-11-14 | PEN-F settings, editor and image structures |
| `.research_tmp/oly/docs/features/HISTORICAL_HACKS.md` | 67 | 2026-11-14 | Published firmware modifications |
| `.research_tmp/oly/docs/tooling/EMULATOR.md` | 126 | 2026-11-14 | MN103 emulator and native-call harness |
| `.research_tmp/oly/provenance/SOURCES.md` | 96 | 2026-11-14 | External references |
| `build/B64-build-report.md` | 223 | 2026-11-17 | B64_slot1 构建与四道门报告（离线对照包） |
| `build/_digest_exp.md` | 117 | 2026-11-17 | docs/ 通读摘要（experiments 34 + plans 5 + archive 4 = 43 个 .md） |
| `build/_digest_map_color.md` | 121 | 2026-11-17 | docs/map + docs/color 通读摘要（50 篇）与现状对账 |
| `build/_digest_root.md` | 135 | 2026-11-17 | docs/ 根目录通读摘要（60 个 .md，2026-11-17） |
| `build/looks_final/compare_for_doubao/README.md` | 28 | 2026-11-18 | 目标 vs 拟合 对比包 |
| `photos/EM102/Fuji/INDEX.md` | 47 | 2026-11-18 | EM102 富士 look 预览 |
| `photos/EM102/Kodak/INDEX.md` | 52 | 2026-11-18 | EM102 柯达 look 预览 |
| `photos/EM102/fuji_looks/INDEX.md` | 47 | 2026-11-18 | EM102 富士 look 预览 |
| `build/looks_final/_deprecated/README.md` | 18 | 2026-11-19 | Deprecated ART fits (kept for the record, not deliverables) |
| `photos/EM102/_card_2026-11-22/index.md` | 48 | 2026-11-22 | 卡备份 2026-11-22 |
| `analysis/real-evidence-2026-11-23/INDEX.md` | 113 | 2026-11-23 | EM10FW 真机证据索引（2026-11-23） |
| `analysis/real-evidence-2026-11-23/p4t0/README.md` | 35 | 2026-11-23 | P4T0 首张真机照片归档（2026-11-23） |
| `analysis/colorchart-2026-11-24/PATCH-EXTRACTION.md` | 45 | 2026-11-24 | 色卡 patch 提取（2026-11-24） |
| `analysis/colorchart-2026-11-24/README.md` | 41 | 2026-11-24 | 色卡拍摄 2026-11-24（相机直出，仅检查用） |
| `analysis/em102-stock-index.md` | 40 | 2026-11-24 | EM102 原厂照片索引（2026-11-24 重导出） |
| `photos/EM102/README.md` | 38 | 2026-11-24 | EM102 照片集说明 |
| `analysis/card-backup-2026-11-29/README.md` | 64 | 2026-11-29 | EM10FW card backup 2026-11-29 |
| `build/em102_looks/README.md` | 35 | 2026-12-02 | EM102 look 模拟 · 联合拟合结果 |
| `build/calib/p1_report.md` | 12 | 2026-12-03 | P1 每档响应复核（2026-12-03） |
| `analysis/gui-2026-12-05/FINDINGS.md` | 87 | 2026-12-05 | E120 GUI / 菜单 / 图片更新 —— 只读测绘（2026-12-05） |

## PLAN — 计划（13 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/plans/done/plan-2026-11-14.md` | 105 | 2026-11-15 | 2026-11-14 计划（用户当日有事，按“可离线推进”设计） |
| `docs/plans/done/plan-flash-efficiency.md` | 79 | 2026-11-15 | 刷机效率重构：从"一次一个问题"到"一次多个答案" |
| `docs/plans/done/plan-slotmap-2026-11-15.md` | 45 | 2026-11-15 | 用表实现"四档各一套 look"：槽位映射路线（2026-11-15） |
| `docs/plans/done/plan-2026-11-17-v1.md` | 56 | 2026-11-16 | 明天（2026-11-17）与之后的计划 |
| `docs/plans/README.md` | 28 | 2026-11-17 | plans/ —— 所有计划都在这（含已完成） |
| `docs/plans/done/PLAN-2026-11-17.md` | 64 | 2026-11-17 | 11-17（06:00 → 11-18 06:00）计划：色度收口、量化与 HSL 侦察 |
| `docs/plans/done/PLAN-next-2026-11-15.md` | 55 | 2026-11-17 | 下一步：三个堵点的裁决与出包前清单（2026-11-15） |
| `docs/plans/done/plan-2026-11-13.md` | 110 | 2026-11-17 | 2026-11-13 计划与收尾（重建版） |
| `docs/plans/done/PLAN-2026-11-18.md` | 77 | 2026-11-18 | PLAN 2026-11-18 — B69 立基线；自造 HSL 注入；i-e 与取景链排队 |
| `docs/plans/plan-2026-11-18-v1-superseded.md` | 65 | 2026-11-18 | PLAN 2026-11-18 — HSL 收口、i-e 回原厂、取景链开工 |
| `docs/plans/ART-hosting-options-2026-11-19.md` | 289 | 2026-11-19 | ART 托管方案评估（A / B / C） |
| `docs/plans/plan-2026-11-20-superseded.md` | 42 | 2026-11-20 | PLAN 2026-11-20（工作日 11-20 06:00 → 11-21 06:00） |
| `docs/plans/PLAN-2026-11-30-three-tracks.md` | 175 | 2026-11-30 | 三轨计划（2026-11-30）：描述符 / CPU2 YC / 官方 LUT |

## REFS — 第三方资料摘要（2 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `docs/refs/caduceus-e-p7.md` | 450 | 2026-11-22 | Caduceus（Olympus PEN E-P7 开源固件改造）技术通读 |
| `docs/refs/penf-oly-fw-analysis.md` | 592 | 2026-11-22 | 通读笔记：fishcu/oly_fw_analysis（PEN-F 定制固件 + OM 系统固件分析） |

## ROOT — 仓库根（2 篇）

| 文件 | 行 | 修改 | 首标题 |
|---|---|---|---|
| `AUDIT-REPORT-2026-11-16.md` | 81 | 2026-11-16 | E-M10 II 固件胶片观感项目 — 审计报告（2026-11-16） |
| `README.md` | 65 | 2026-12-04 | em10ii-look-lab |
