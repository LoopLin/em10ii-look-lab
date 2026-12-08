# 旧地图文档入库清单

> 由 `python tools/map_schema.py --inventory docs/map` 生成。
> `候选卡` 只是关键词提示；`已有卡` 才表示该卡已存在。

| 文档 | 标题 | 二级标题 | 候选卡 | 已有卡 | 待建卡 |
|---|---|---:|---|---|---|
| `ATLAS.md` | E-M10 II 固件地图（atlas 骨架） | 12 | `boot-segments`, `tone-matrix-chain` | — | `boot-segments`, `tone-matrix-chain` |
| `BASELINE-2026-11-22.md` | BASELINE 2026-11-22 — Phase 0 地图基线 | 8 | — | — | — |
| `CHAIN-ATLAS-2026-11-17.md` | 链路大地图（2026-11-17） | 10 | — | — | — |
| `INDEX.md` | map/ 索引（结构图与地址图） | 4 | — | — | — |
| `MAP-PROGRAM.md` | MAP-PROGRAM — E-M10 II 固件地图总计划（v0.1） | 12 | — | — | — |
| `art-hsl.md` | ART 滤镜 与 12 区 HSL：入口、分派、数据集归属 | 4 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `art-keys.md` | ART 参数组键表（真机，L2 探针 2026-11-19） | 5 | — | — | — |
| `art-slots.md` | ART 槽整档替换：数据定位（tone / 矩阵 / 色度） | 11 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `art-tone-matrix.md` | ART 档的 tone / 矩阵来源（目录 `0x60600920` · 哈希 `0x60601C44` / `0x60601DC4` · 3×3 矩阵） | 13 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `chroma-align.md` | 色度块池奇基址 `0x605D4829` 对齐审计 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `chroma-capture-chain.md` | 成片色度捕获链（0x605FFDC8 / 0x604B4B24） | 7 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `chroma-consumers.md` | 色度块消费者：`out+0x1D` 的第二级覆盖（B60 复盘） | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `chroma-mode-diff.md` | 为什么 B62 里 i-Enhance 进了成片、四个标准档没进 | 8 | `hsl-standard-gate`, `mode-dispatch` | `hsl-standard-gate` | `mode-dispatch` |
| `chroma-permode.md` | 色度块能不能每档一套 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `coverage-report.md` | 地图覆盖率仪表盘（Phase 0） | 5 | — | — | — |
| `ctx-dictionary.md` | ctx 字段字典（合并版） | 9 | `ctx-schema`, `tone-matrix-chain` | — | `ctx-schema`, `tone-matrix-chain` |
| `ctx-schema.md` | ctx / 结构体类型化 schema —— Olympus E-M10 II 固件 | 7 | `ctx-schema`, `tone-matrix-chain` | — | `ctx-schema`, `tone-matrix-chain` |
| `data-classification.md` | 非代码区分类（Phase 0） | 4 | — | — | — |
| `dead-zones.md` | 落点黑名单：那些"看起来是空的"地方 | 10 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `exec-map.md` | E-M10 II：RAM 可执行地图（哪些区域能放我们自己的代码） | 12 | `boot-segments`, `stub-regions` | — | `boot-segments`, `stub-regions` |
| `exif-write.md` | EXIF 写入点分析 — 能不能把 k 写进照片 | 12 | `fileif-task-context` | `fileif-task-context` | — |
| `field-access.md` | ctx 字段访问图（字段 → 读者 / 写者） | 10 | `ctx-schema` | — | `ctx-schema` |
| `function-coverage.md` | 函数覆盖与未识别区间（E-M10 II `0x0100` payload） | 7 | — | — | — |
| `gate-open-verify.md` | 色彩闸门「常开」补丁的模拟器验证（HSL 十槽 → ISP 上传链） | 18 | `hook-sites`, `hsl-standard-gate` | `hsl-standard-gate` | `hook-sites` |
| `gateflip-analysis.md` | `0x604803C9..0x60480B1A` 判定：把 `0x604803AF` 的 `bne` 改成 `bra` 安全吗？ | 12 | — | — | — |
| `grain-hunt.md` | 颗粒（grain）排查：E-M10 II 到底有没有 PEN-F 那条链 | 7 | — | — | — |
| `hidden-features.md` | E-M10 II (E120) 隐藏物考古报告 | 6 | — | — | — |
| `hook-sites.md` | 三个运行时替换点（tone / 色度 / 矩阵） | 7 | `hook-sites`, `tone-matrix-chain` | — | `hook-sites`, `tone-matrix-chain` |
| `hsl-desc-path.md` | HSL 的描述符/使能通路 —— 0x2A4 记录 + 位 0x10/0x20 载荷 到底走哪 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `hsl-gate-chain.md` | HSL 闸链（hsl-gate-chain）— 12 区 HSL 发布链的静态裁决 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `hsl-legal-open.md` | HSL 合法打开（路线 1）：标准拍照档能否不改指令打开发布链 | 5 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `hsl-runtime.md` | 12 区 HSL 的运行时侦察（om-emu） | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `indirect-calls.md` | 间接调用扫描（Phase 0） | 4 | — | — | — |
| `isp-cmd-regs.md` | ISP 命令/模式寄存器写入点全表（E-M10 II，静态） | 7 | — | — | — |
| `isp-hsl-banks.md` | ISP HSL 十 bank 的落点与窗口布局 | 6 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `isp-hsl-commit.md` | ISP 提交语义与 HSL 十 bank 落点（0x9E00A400 / 0x9E00CC00） | 11 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `k-exif-boot-chain.md` | k / EXIF 自写 / 开机落点地图（0x604B8098 → 0x605DED70 → 0x61894C90） | 11 | `boot-segments`, `fileif-task-context` | `fileif-task-context` | `boot-segments` |
| `lv-chain.md` | LV / EVF / LCD 取景预览链（E-M10 II / E120） | 9 | `preview-fork` | `preview-fork` | — |
| `m1c-sentinel-sd-design.md` | M1c 设计：0x605F2600 哨兵 + SD 三问（一包两答） | 8 | `fileif-task-context` | `fileif-task-context` | — |
| `matrix-chain.md` | 3×3 色彩矩阵链（门 `0x604B6AD4` / 选择器 `0x604B6A95`） | 10 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `mem-regions.md` | E-M10 II 内存分区（静态分析） | 9 | — | — | — |
| `menu-order.md` | 影像风格（Picture Mode）菜单顺序：来源与重排可行性 | 10 | — | — | — |
| `mode-to-table.md` | 相机模式 → (处理族, 变体) → tone 表：写入链定位 | 8 | `mode-dispatch`, `tone-matrix-chain` | — | `mode-dispatch`, `tone-matrix-chain` |
| `open-channels.md` | 未接通通道：矩阵 / 六轴 / HSL 的根因与打通方案 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `pitch-boot.md` | 姿态相关开机失败：静态分析报告 | 10 | `boot-segments` | — | `boot-segments` |
| `preview-chain.md` | 预览链（LV/EVF）× 成片链（JPEG）：分岔点、补丁可见性、Portrait 偏灰 | 10 | `ctx-schema`, `preview-fork` | `preview-fork` | `ctx-schema` |
| `preview-flag-writers.md` | 预览帧标志字（maskA）写者与预览/成片分岔 · 静态定案 | 11 | `hook-sites`, `mode-dispatch`, `preview-fork` | `preview-fork` | `hook-sites`, `mode-dispatch` |
| `semantics-holes.md` | 四个语义洞：结论与证据 | 6 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `slot1-write-timing.md` | slot1 写时机判定 —— 在 `0x60479A2B`（上传器内）写 `*(ctx+0x37D8)+0x1D` | 7 | — | — | — |
| `tone-chain.md` | tone 链地图（0x60600920 / 0x604B8049 / 0x60479960） | 11 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `tone-dirs.md` | tone 目录结构证伪与重建（2026-11-15，静态，证据等级：反汇编铁证） | 6 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `watch-recipes.md` | libsim 内存观测：`tools/watch_field.py` 用法与判据 | 11 | `tone-matrix-chain` | — | `tone-matrix-chain` |
| `zero-run-candidates.md` | seg3 三个最大零区：运行时有没有代码写它 | 7 | `stub-regions` | — | `stub-regions` |
| `zonal-build.md` | 12 区 LUT 合成：格式、公式与自证（`tools/zonal_build.py`） | 9 | — | — | — |
| `zonal-feed.md` | 12 区 HSL 表直喂 ISP：布局、编码、掩码与可行性判定 | 7 | `hsl-standard-gate` | `hsl-standard-gate` | — |
| `zonal-lut-format.md` | 12 区 HSL（Color Creator）十张 LUT 的格式 | 8 | `hsl-standard-gate` | `hsl-standard-gate` | — |

共 56 份文档；已有候选卡 3 张。
