# color/ 索引（色彩数据与规格）

> **⚠️ 2026-12-18 现行提示（优先于下方旧索引与 12-17 提示）**：**A16 罐体素材已归档完成**，见 [`A16-CLOSURE-2026-12-18.md`](A16-CLOSURE-2026-12-18.md) 与实机槽色预览 [`a16-v014-preview.png`](../plans/a16-v014-preview.png)；当前正式包为 **filmkit A16 v0.4.0**（公开说明见 [`../plugins/filmkit.md`](../plugins/filmkit.md) 与 [`../releases/2026-12-18.md`](../releases/2026-12-18.md)），它沿用 12-17 的 11 卷外观参数，**A16 只改罐体显示**。上机 11 卷的离线拟合目标/误差继续看 [`MUTED-FIT-20-2026-12-17.md`](MUTED-FIT-20-2026-12-17.md) 与 [`MUTED-FIT-GALLERY-2026-12-17.md`](MUTED-FIT-GALLERY-2026-12-17.md)，发布/限制看 [`A15-RELEASE-2026-12-17.md`](A15-RELEASE-2026-12-17.md)，卷规格看 [`A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](A14-GEAR-ISO-WB-FINAL-2026-12-17.md)，ISO/WB 收尾看 [`C11-A14-CLOSEOUT-2026-12-17.md`](C11-A14-CLOSEOUT-2026-12-17.md)，B9 归档看 [`B9-ARCHIVE-2026-12-16.md`](B9-ARCHIVE-2026-12-16.md) 与 [`win-native-probe.md`](win-native-probe.md)。

> **🗄 2026-12-17 提示（当时快照，原文保留如下，已被本轮 A16 更新取代）**：
> **2026-12-17 现行提示（优先于下方旧索引）**：当前上机 11 卷的拟合看 [`MUTED-FIT-20-2026-12-17.md`](MUTED-FIT-20-2026-12-17.md)，**公开对比板图集**看 [`MUTED-FIT-GALLERY-2026-12-17.md`](MUTED-FIT-GALLERY-2026-12-17.md)（11 张离线模拟对比板，目录 [`muted-fit-2026-12-17/`](muted-fit-2026-12-17/)），插件发布与验收看 [`A15-RELEASE-2026-12-17.md`](A15-RELEASE-2026-12-17.md)，卷规格定稿看 [`A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](A14-GEAR-ISO-WB-FINAL-2026-12-17.md)，ISO/WB 真机结论与收尾看 [`C11-A14-CLOSEOUT-2026-12-17.md`](C11-A14-CLOSEOUT-2026-12-17.md)，B9 表归档看 [`B9-ARCHIVE-2026-12-16.md`](B9-ARCHIVE-2026-12-16.md) 与 [`win-native-probe.md`](win-native-probe.md)。下方“当前设计/现行规格”等是 2026-11 月底的旧阶段状态（四档常驻 HSL 固件路线已冻结/判死，详见根 README 与 PLAN-MAP）；大量 HSL-* 文档留作史料。

> 54 份（不含本索引；这是本索引的维护口径——目录内实际 `.md` 共 102 份，含历史/一次性与归档件）。按用途分五组：当前设计 / 现行规格（可直接出包）/ 分析与推导（怎么算出来的）/ 颜色研究（2026-11-24/25）/ 读法建议。
> 现行规格优先级：`look-spec-<look>.md` ＞ `look-spec-matrix.md` ＞ 其余；旧的 `looks-spec.md` 已归档到 `docs/archive/looks/`。
>
> **2026-11-29 当前状态入口**：`HSL-PERMODE-DESIGN.md`（四档常驻 HSL 设计）。
> 目标：标准 V/N/M/P 各一张固定 HSL 表；预览和 JPEG 同一张表；不是第五 look、APP1 一次性、B1/B2。
> 已证：H1 是有效参数口；标准 JPEG 消费 H1 写的 out 表/门（ARM3/4）；APP1 元数据口；表 288 B/mask/bit16；`ctx+8&7` 档位键。
> 未证：有效表 + 完整门状态稳定跑过、十 bank 指针、close 是否清表、四档选择器、预览/JPEG 一致性。
> 当前卡 I: #31（只读 timing v2），无 HSL 效果包；`HSL-INJECTION-SEMANTICS.md` 保留为旧路线 canonical，顶部已加 2026-11-29 目标变更注记。

## 〇、当前设计（2026-11-29）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `HSL-PERMODE-DESIGN.md` | 标准 V/N/M/P 四档各一张固定 HSL 表；H1 A 钩 + `ctx+8&7` 选择器 + 288 B 表 + P02H | 设计，不构建/不写卡；S0 先 V 档一张 |
| `PROBE-LEDGER.md` | 所有关键探针的“问题→答案→证据→现在还有什么用”总账（B/L/T/A/M/G 五条线） | 2026-11-29 整合；先看这一页再看单篇 |

## 一、现行规格（出包用）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `look-spec-astia.md` | astia — 固件观感规格（tone 表 + 色度块） | — |
| `look-spec-bleach-bypass.md` | bleach bypass — 固件观感规格（tone 表 + 色度块） | — |
| `look-spec-eterna.md` | eterna — 固件观感规格（tone 表 + 色度块） | — |
| `look-spec-matrix.md` | tone + 3×3 矩阵 + 色度块：四套 look 重算与矩阵编码 | — |
| `look-spec-reala-ace.md` | reala ace — 固件观感规格（tone 表 + 色度块） | — |

## 二、分析与公式（怎么来的）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `CHROMA-RESIDUAL-MP.md` | M/P 色度残差按亮度段 × 色相族分解；16 点表 vs 12 区 HSL 的量化边界（2026-11-24，只读） | — |
| `chroma-curve.md` | 色度曲线通道（chroma curve）——直出色彩的第一个真挂点 | — |
| `chroma-selector.md` | 色度曲线是怎么被选中的（2026-11-11） | — |
| `fuji-looks.md` | 富士 11 个观感的离线分析 | 2026-11-15 注：本文把观感拆成 “tone 表 + 六轴 6×sat/hue” — |
| `fuji-lut-plan.md` | 富士 LUT 复刻：怎么做的、我们能抄到什么 | 2026-11-15 注：文中“tone + 色度 + 六轴三件一起拟合”的方案只剩前两件— |
| `hs-curves.md` | 高光 / 阴影（H/S）曲线实测 | — |
| `hsl-gate.md` | HSL 门控与真实数据结构（E-M10 II 固件静态分析） | — |
| `hsl-phase1.md` | 阶段一：10 条 HSL 槽位的写入者（找到了） | — |
| `hsl-runtime.md` | HSL 运行时：装配函数、10 个槽的真实来源、Color Creator 映射 | — |
| `hsl-upload-test.md` | 10 条 HSL 槽位能不能喂进 ISP 上传通道 —— 离线模拟器实测 | — |
| `hsl-writer.md` | HSL 十条指针槽（out+0x1434…+0x1458）写入者调查 | — |
| `matrix-ctx.md` | M_ctx 追查：`settings+0x4788` 的写入点、初值与乘法语义 | ⚠️ 2026-11-15 状态：矩阵结论已作废。 S87 四档各写不同 3×3 矩阵、四档 |
| `matrix-reader.md` | 0x605ECECA 的 8 个 3×3 色彩矩阵：谁读、写到哪、字段怎么排 | ⚠️ 2026-11-15 状态：矩阵结论已作废。 S87 四档各写不同 3×3 矩阵、四档 |
| `per-mode-look.md` | 每条画质模式到底「差」在哪（修正版） | ⚠️ 2026-11-15 证据重分级：本文顶部原有一条“每档可调结论不成立”的警告，已撤回 |
| `permode-scalars.md` | 每档 colorTone（对比度 / 彩度 / 清晰度 / 灰阶）从设置到 ISP —— 静态分析报 | ⚠️ 2026-11-15 证据重分级：本文顶部原有一条“每档可调结论不成立”的警告，已撤回 |
| `raw-sim-feasibility.md` | 电脑侧 RAW→JPG 复现：可行性实测（第一轮） | — |
| `raw-sim.md` | ORF RAW → 相机 JPG 复现链路：精度与可用性 | — |
| `sixaxis.md` | 六轴色相/饱和度（E-M10 II，TruePic VII）静态逆向报告 | ⚠️ 2026-11-15 状态：六轴“生效可用”的结论已作废。 S85 改静态表画面不动（ |
| `tone-calibration.md` | tone 表口径定案：**显示值域**，索引按白点归一（2026-11-15，静态拟合，证据等级：强 | — |
| `tone-family-44.md` | 真正被上传的 tone：44 张表 → 三通道合成 → 256×u32 | — |
| `tone-pointer.md` | 0x60600920 tone 指针表：结构、索引路径、五档归属与「四档分家」结论 | — |
| `tone-table-8slots.md` | 168 个指针的 8 项到底是什么 | ⚠️ 2026-11-15 证据重分级：本文顶部原有一条“每档可调结论不成立”的警告，已撤回 |
| `wb-gap.md` | JPG 白平衡 vs ORF cam_mul：缺口在哪（以及不在哪） | — |
| `wb-tint.md` | 机内 JPG 中性区偏蓝：谁的账，以及矩阵里要不要补 R | — |

## 三、颜色研究（2026-11-24/25）

| 文件 | 是什么 | 备注 |
| :-- | :-- | :-- |
| `VIVID-BASE-FIT.md` | 相机 Vivid 源模型首轮：23 对 ORF/JPG + 色卡 | 结论：全局单基座失败；v1 留出 8.10；2026-11-25 收口 |
| `VIVID-BASE-REPRO.md` | 独立复现 Vivid 基座 | 6.02 实为 in-sample；真留出 7.55；p90 12.51 |
| `VIVID-BASE-AUDIT-2.md` | Vivid 基座复审 | PASS_WITH_FINDINGS；无 blocking |
| `FOUR-LOOK-DIFF.md` | V/N/M/P 四配方差分 | 场景 1.35/2.29/3.38；真留出 1.437/2.143/2.224；解释率 ≈0/9.4/35.1% |
| `FOUR-LOOK-AUDIT-2.md` | 四配方差分复审 | PASS_WITH_FINDINGS；无 blocking |
| `RESIDUAL-GROUPS.md` | 残差按 C/亮度/色相分组 | C 依赖最强；暗部 dL +13.1；色相散差 sd 11.8° |
| `LOOK-SCALARS.md` | per-look 标量表扫描 | NEGATIVE：tone 池/目录只选槽，无独立标量表 |
| `C-DEPENDENT-CHROMA.md` | C 依赖色度曲线候选 | 7 节点单调曲线；train 6.17 / 留出 6.41；C>45 仍不过 |
| `C-CHROMA-REPRO.md` | C 曲线独立复现 | FAIL：C>45 全口径 9.79–10.01；低 C 不升反降 |
| `C-CHROMA-AUDIT.md` | C 曲线复审 | PASS_WITH_FINDINGS；两口径需并列 |
| `OMEMU-DYNAMIC-PROBE.md` | om-emu 动态字段探针 | NEGATIVE：0x6047/48/4B 段不执行，抓不到 CtxC |
| `OMEMU-HSL-MODES.md` | om-emu 模式盘×HSL 路径扫描 | NEGATIVE：9 个位置 9 张，HSL/ART 相关 PC 全 0 |
| `HSL-I1-LIBSIM.md` | HSL_I1 构建、om-emu、libsim ABI 检查 | 静态门过；om-emu 阴性；libsim 功能 ABI 4/4，D2/D3 不可证 |
| `VIVID-BASE-AUDIT.md` | Vivid 基座首轮审计 | t102 初审 FAIL；B1/B2 已由用户口径与 t104 修正 |
| `FOUR-LOOK-AUDIT.md` | 四配方差分初审 | t111 FAIL；已由 t113/t114 修 |
| `TONE-RESIDUAL-MP.md` | M/P tone 残差 | 逐亮度/通道分解 |
| `MATRIX-RESIDUAL-MP.md` | M/P 矩阵残差 | 3×3 解释边界 |
| `LUT-ASSET-AUDIT.md` | LUT 资产审计 | 官方 F-Log2 输入域、社区 LUT 口径 |
| `OFFLINE-LAYER-REPORT.md` | 离线逐层报告 | tone/矩阵/色度分层结论 |
| `RAWPIPE-CROP-FIX.md` | 竖拍裁切修复 | rawpipe `crop_to_jpg_frame` 方向修复 |
| `hw-calibration-2026-11-21.md` | 硬件校准 | 色卡/灰卡/白平衡校准记录 |
| `kodak-looks.md` | 柯达 look 参考 | 柯达胶片模拟目标参考 |
| `look-fit-four.md` | 四档拟合 | 四档 look 拟合过程 |

## 四、读法建议

1. 只想出包 → 只读 `look-spec-*.md` 与 `look-spec-matrix.md`，推导文档不用碰。
2. 想改配方 → 口径来源是 `tone-calibration.md` 与 `fuji-*`；记住索引口径 **P=255**（相机索引 = 线性值 × 255）。
3. 拿数字前先看第三列有没有「推翻/未定」。
- `HSL-GATE2-RESULT.md` — HSLGATE2 计数器真机结果：标准档 C 恒 0，H1 不是门（2026-11-25）
- `HSL-B-PLAN.md` — 标准档造 look 对象的 B 方案：B0 对象侦察 → B1 克隆 → B2 只读 → B3 HSL（2026-11-25）
- `HSL-A-PLAN.md` — 先 A′：直接调 publisher A + 补 bit16/uploader；A′ 不行再 B（2026-11-25）
- `HSL-B-P1-RESULT.md` — B0-P1 真机 16 张：015 Color Creator、016–029 ART1–14；K 跟挡位走，但 M=FF、O=0；REC 取错，B 未判死（2026-11-26）
- `HSL-STD-VS-CC.md` — 标准档 vs Color Creator 的 HSL 差异矩阵与判定树：先填空再决定 B3（2026-11-26，方案分析）
- `HSL-B3-STRUCT.md` — B3 结构注入分层：P0 只读 → P1 对象 only → P2 页选择+bit16 → P3 表/mask（2026-11-26，只设计）
- `HSL-ART-PATH.md` — ART 的 HSL 真实路径：selector 五命中对象、filter 字、publisher A 与 bit16 置位；d3=W 是测量语义问题（2026-11-26，只读审计）
- `HSL-CC-PATH.md` — CC 的 HSL 真实路径：设置 +0x1632/33 → ctx+0x432/433 → 100 B 系数块（0x605FFE28 九桶）→ 仅 preview 与记录装配；不碰 d3/publisher A/selector/ISP 页（2026-11-26，只读）
- `HSL-CC-ART-AUDIT.md` — CC/ART 路径交叉审核：CC PASS_WITH_FINDINGS（publisher A 调用者引用错）；ART FAIL（P0 的 D 实为 dirty word，非入口寄存器；结构链静态成立、运行期未证）；标准 look 对象 +0x1D 无标准读者（2026-11-26，只读）
- `ART-HOST-MATRIX.md` — 14 个 ART 的 recipe 宿主矩阵：完整宿主只有 Grainy Film；颜色候选 Grainy Film/Gentle Sepia/Key Line；Pin Hole 只能借暗角（2026-11-30，只读）
