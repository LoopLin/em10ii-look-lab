# 非代码区分类（Phase 0）

> 由 `python tools/data_classify.py` 生成。分类是 `静态推断`；
> 已知表的地址/语义标 `静态已证`，来源列在 `known` 里。

> **边界列**说明 `size` 的取证：`PC:` = 某条指令读出来的（给出指令地址与字节），
> `bytes:` = 字节边界（相邻记录步长/尾哨/结构切换点），`doc:` = 沿用既有文档结论，
> `patch:` = RELEASE_v1 实测长度。注册表不允许 `size = 0`（未定表不登记），
> `--verify` 会把下面 `PC:`/`bytes:` 引用逐条回读一遍。

## 总览

| 类别 | 段数 | 字节 |
|---|---:|---:|
| all-FF | 13 | 5197760 |
| structured-data | 425 | 2631168 |
| strings | 131 | 1508352 |
| mixed-rodat | 198 | 996352 |
| zero-fill | 56 | 615424 |
| pointer-table | 120 | 320512 |
| graphics/image | 17 | 253952 |
| numeric-table | 31 | 222208 |
| bss-like | 14 | 23552 |

总计：1005 段，11769280 字节。

## 已知表（不管大小都列）

| 地址 | 大小 | 名字 | 角色 | 证据 | 边界（size 取证） | 来源 |
|---|---:|---|---|---|---|---|
| `0x605DAF44` | 512 | tone V | Ektachrome 100 VS 256 x u16 | 静态已证 | doc: 256 x u16 | docs/STATUS.md §3 |
| `0x605DB144` | 512 | tone N | Elite Color 200 256 x u16 | 静态已证 | doc: 256 x u16 | docs/STATUS.md §3 |
| `0x605DB344` | 512 | tone M | Classic Chrome 256 x u16 | 静态已证 | doc: 256 x u16 | docs/STATUS.md §3 |
| `0x605DB544` | 512 | tone P | Pro Neg Hi 256 x u16 | 静态已证 | doc: 256 x u16 | docs/STATUS.md §3 |
| `0x605DEB44` | 100 | chroma V | per-look chroma block (odd address) | 静态已证 | doc: docs/STATUS.md §3（本轮未复核） | docs/STATUS.md §3 |
| `0x605ED848` | 3028 | HSL dataset n0 | HSL 数据集 n0（默认兜底，mask@+0xBD0=0x03CF）；记录 = 12×0x1C 描述符 + 4×u32×96 + 6×u16×96 + mask u16@+0xBD0 + flag u8@+0xBD2 | 静态已证 | bytes: 15 条记录步长 0xBD4；n0 mask 0x03CF @0x605EE418，n14 end 0x605F89B4 处 n15 改为代码指针（head DE 0F 04 60） | docs/map/art-hsl.md:130; docs/map/art-slots.md:64 |
| `0x605F0798` | 3028 | HSL flat dataset | HSL 平表数据集 n4（mask@+0xBD0=0x07DF；启用条件 *(obj+0x30)==0x0101006C 且 u16[ctx+0x0C]==0x201） | 静态已证 | PC: 0x604B984A mov 0x605f0798,a0（字节 FC DC 98 07 5F 60）；mask 读 0x604B9854 movhu (3024,a0),d0 ⇒ +0xBD0；bytes: n5 mask 0x0007 @0x605F1F3C = 0x605F0798+0xBD4+0xBD0 | docs/map/art-hsl.md:31; docs/map/gate-open-verify.md:16 |
| `0x605F5A64` | 3028 | HSL real table | HSL 真集数据集 n11（12 描述符 + 10 槽；mask@+0xBD0=0x0000，描述符区在 stock 里为全 0） | 静态已证 | PC: 0x604B9808 mov 0x605f5a64,a0（字节 FC DC 64 5A 5F 60）+ 0x604B9854 movhu (3024,a0),d0 读 mask@+0xBD0；bytes: n11 mask 0x0000 @0x605F6634，n12 mask 0x03CF @0x605F7208 ⇒ 记录尾 = 0x605F6638，长度 0xBD4 | docs/map/art-hsl.md:130; docs/color/hsl-writer.md:217 |
| `0x60601C44` | 128 | k dispatch table | 16 slots x 8 B {u32 相对 key, u32 handler}；rel = key - 0x01010065，bucket = rel&0xF，线性探测 +8、到尾回卷；10 条非空 | 静态已证 | PC: 0x604B8143 mov 0x60601c44,a1；尾哨 0x604B8159 cmp 0x60601cc4,a1 ⇒ 0x60601C44 + 16×8 = 0x60601CC4 | docs/map/k-exif-boot-chain.md:104; docs/map/ATLAS.md:173 |
| `0x60601CC4` | 256 | abs-key dispatch table | 32 slots x 8 B {u32 绝对 key, u32 handler}；bucket = key&0x1F，线性探测 +8、到尾回卷；handler 返回 0..4 的类别下标（语义：推断）。本地址同时是 k 派发表 0x60601C44 的尾哨（mode-dispatch.json 的 array_end） | 静态已证 | PC: 0x604B8D63 mov 0x60601cc4,a2（字节 FC DE C4 1C 60 60）；尾哨 0x604B8D77 cmp 0x60601dc4,a1（字节 FC D9 C4 1D 60 60）⇒ 0x60601CC4 + 32×8 = 0x60601DC4 | docs/map/ATLAS.md:173; PC 0x604B8D63 |
| `0x60601DC4` | 256 | look-param dispatch table | 32 slots x 8 B {u32 相对 key, u32 handler}；rel = key - 0x01010063，bucket = rel&0x1F，线性探测 +8、到尾回卷；handler 0x604B8Cxx 读 0x605ED1FE..0x605ED252 的 u16 对（语义：推断） | 静态已证 | PC: 0x604B8BD7 mov 0x60601dc4,a2（字节 FC DE C4 1D 60 60）；尾哨 0x604B8BED cmp 0x60601ec4,a1（字节 FC D9 C4 1E 60 60）⇒ 0x60601DC4 + 32×8 = 0x60601EC4 | docs/map/ATLAS.md:300; PC 0x604B8BD7 |
| `0x60601EC4` | 512 | key&63 dispatch table | 64 slots x 8 B {u32 绝对 key, u32 handler}；bucket = key&0x3F，线性探测 +8、到尾回卷；首槽 key=0x0200007F → handler 0x604B905E；探测槽的 key 字为 0 时走默认 0x604B9186（语义：推断）。与前三张表首尾相接：0x60601C44(16)+0x60601CC4(32)+0x60601DC4(32)+本表(64) → 0x606020C4 | 静态已证 | PC: 0x604B8F4A mov 0x60601ec4,a0（字节 FC DC C4 1E 60 60，imm32@0x604B8F4C）；桶选择 0x604B8F45 and d1,0x3F + 0x604B8F47 asl 0x3；尾哨 0x604B8F61 cmp 0x606020c4,a1（字节 FC D9 C4 20 60 60，imm32@0x604B8F63）⇒ 0x60601EC4 + 64×8 = 0x606020C4 | PC 0x604B8F4A（本节新取证）；docs/map/mode-dispatch.json 未登记 |
| `0x606020C4` | 36 | 9-way code jump table | 9 slots x 4 B {u32 code ptr}，紧跟 key&63 表之后（也是它的回卷哨地址）；索引 d0 ∈ [0,8]（`cmp 0x0` bge / `cmp 0x8` bgt 两道门）、`asl2` 缩放后 `mov (d0,a0),a0` 取指针、`jmp (a0)` 间接跳转；条目 0x604B9404..0x604B942A | 静态已证 | PC: 0x604B93FA mov 0x606020c4,a0（字节 FC DC C4 20 60 60）+ 0x604B9400 mov (d0,a0),a0（字节 F3 80）；索引门 0x604B93EE cmp 0x0,d0 与 0x604B93F5 cmp 0x8,d0 ⇒ 9 项 × 4 B = 36 B ⇒ 尾 0x606020E8 | PC 0x604B93EE..0x604B9402（t29 新增） |
| `0x60600920` | 672 | group table | 21 records x 0x20 B (mode dispatch) | 静态已证 | doc: docs/map/mode-dispatch.json（21×0x20） | docs/map/mode-dispatch.json |
| `0x605D4829` | 6500 | chroma table pool | 0x64 records x 65 B | 静态已证 | doc: 0x64×65 | docs/map/segments.json calibration |
| `0x605D8344` | 32768 | tone table pool | 64 slots x 0x200 B（每槽 256×u16、10 bit tone 表）；k0..k43（44 张）被 0x60600920 组表引用；slot 53 是 ART/i-Enhance 曲线，也是补丁包 B54/B69 的落点（见 PATCH_OVERLAYS） | 静态已证 | bytes+PC: 0x60600920 rec0 五个 u32 = 0x605D8344/0x605D8544/0x605D8344/0x605DD744/0x605D8344，步进 0x200；slot53 = base+53×0x200 = 0x605DED44，首 u16 = 0x0000、末 u16 = 0x038D @0x605DEF42；池末 = 0x605D8344 + 64×0x200 = 0x605E0344 | docs/map/tone-chain.md; docs/analysis/dial-probe.md:88; docs/map/segments.json calibration |
| `0x605DED44` | 56 | SD stub pocket | RELEASE_v1 SD hook stub (B20..B60 use this area) | 真机 | patch: RELEASE_v1 stub 实测 56 B | docs/map/k-exif-boot-chain.md |
| `0x605DECC5` | 304 | stub/pointer cluster | SU/SD stub and pointer table | 真机 | patch: RELEASE_v1 实测 0x130 B | patches/RELEASE_v1.patch |
| `0x601ADE04` | 60 | matrix stub pocket | matrix hook stub, next to ISP coefficients | 真机 | patch: RELEASE_v1 stub 实测 60 B | docs/map/k-exif-boot-chain.md |
| `0x605F2600` | 1296 | A1 stub region | zero region chosen for M1c sentinel + SD probe | 静态已证 | doc: 选定注入区 0x510 B | docs/map/zero-run-candidates.md |
| `0x605F2420` | 1024 | zero run | bss-like 0x605F2470..0x605F2B10 usable | 静态已证 | doc: 0x400 B 零区 | docs/map/zero-run-candidates.md |

## 补丁覆盖区（stock 里不是表，只是补丁落点）

> 这些地址在 stock 里多为 tone 池 slot 53 的曲线；RELEASE 补丁（B54/B69 等）
> 才把它们写成矩阵/指针/桩。放在这里而不是 `known`，是为了不把补丁字节
> 当成 stock 语义，也不把未定表写成 0。

| 地址 | 大小 | 名字 | 说明 | 证据 | 边界（patch 实测） | 来源 |
|---|---:|---|---|---|---|---|
| `0x605DEE3C` | 16 | patch matrix pointer table | 补丁包（B54/B69）放的 4 个 u32 指针 → V/N/M/P 四组矩阵；stock 此处是 tone slot 53 的 u16 曲线（0x0214/0x0218/0x021D…），全镜像 0 处引用 | patch | patch: 4×u32 = 16 B（matrix-chroma.md:123 补丁列 e0 ee 5d 60 f2 ee 5d 60 …）；bytes: stock 0x605DEE3C..0x605DEE4B 为 u16 递升 | docs/analysis/matrix-chroma.md:123; docs/analysis/guard-probe-design.md:52 |
| `0x605DEEE0` | 72 | patch matrix block V/N/M/P | 补丁包把 4 组 18 B int16 3×3 矩阵（V/N/M/P）放在这里；stock 是 tone slot 53 的 u16 曲线（0x0316..0x038D），四个地址全镜像 0 处被引用 | patch | patch: 4×18 B = 72 B，止于 0x605DEF28（guard-probe-design.md:54【铁证】dump）；bytes: stock 该 72 B 为 u16 递升 0x0316..0x0378 | docs/analysis/matrix-chroma.md:124; docs/analysis/guard-probe-design.md:54; docs/analysis/future-needs-2026-11-18.md:24,51-52 |

## 边界复核（`--verify`，共 25 项）

| 项 | 地址 | 结果 | 读到的字节/字 |
|---|---|---|---|
| HSL 真集加载 PC | `0x604B9808` | PASS | 期望 FC DC 64 5A 5F 60 / 实际 FC DC 64 5A 5F 60 |
| HSL 数据集 mask 字段偏移 PC | `0x604B9854` | PASS | 期望 FA 60 D0 0B / 实际 FA 60 D0 0B |
| HSL 平表加载 PC | `0x604B984A` | PASS | 期望 FC DC 98 07 5F 60 / 实际 FC DC 98 07 5F 60 |
| n0 mask（默认兜底） | `0x605EE418` | PASS | 期望 03CF / 实际 03CF |
| n4 mask（平表） | `0x605F1368` | PASS | 期望 07DF / 实际 07DF |
| n5 mask（平表 +0xBD4 处） | `0x605F1F3C` | PASS | 期望 0007 / 实际 0007 |
| n11 mask（真集） | `0x605F6634` | PASS | 期望 0000 / 实际 0000 |
| n12 mask（真集 +0xBD4 处） | `0x605F7208` | PASS | 期望 03CF / 实际 03CF |
| k 派发表基址 PC | `0x604B8143` | PASS | 期望 FC DD 44 1C 60 60 / 实际 FC DD 44 1C 60 60 |
| k 派发表尾哨 PC | `0x604B8159` | PASS | 期望 FC D8 C4 1C 60 60 / 实际 FC D8 C4 1C 60 60 |
| 绝对键表基址 PC | `0x604B8D63` | PASS | 期望 FC DE C4 1C 60 60 / 实际 FC DE C4 1C 60 60 |
| 绝对键表尾哨 PC | `0x604B8D77` | PASS | 期望 FC D9 C4 1D 60 60 / 实际 FC D9 C4 1D 60 60 |
| look-param 表基址 PC | `0x604B8BD7` | PASS | 期望 FC DE C4 1D 60 60 / 实际 FC DE C4 1D 60 60 |
| look-param 表尾哨 PC | `0x604B8BED` | PASS | 期望 FC D9 C4 1E 60 60 / 实际 FC D9 C4 1E 60 60 |
| key&63 表基址 PC | `0x604B8F4A` | PASS | 期望 FC DC C4 1E 60 60 / 实际 FC DC C4 1E 60 60 |
| key&63 表基址 imm32 | `0x604B8F4C` | PASS | 期望 60601EC4 / 实际 60601EC4 |
| key&63 表尾哨 PC | `0x604B8F61` | PASS | 期望 FC D9 C4 20 60 60 / 实际 FC D9 C4 20 60 60 |
| key&63 表尾哨 imm32 | `0x604B8F63` | PASS | 期望 606020C4 / 实际 606020C4 |
| tone slot53 首 u16（0x605DED44） | `0x605DED44` | PASS | 期望 0000 / 实际 0000 |
| tone slot53 末 u16（0x605DED44+0x1FE） | `0x605DEF42` | PASS | 期望 038D / 实际 038D |
| stock 0x605DEEE0 是 u16 曲线（非 u32 指针） | `0x605DEEE0` | PASS | 期望 0316 / 实际 0316 |
| tone 组表 rec0 第二指针（步进 0x200） | `0x60600924` | PASS | 期望 605D8544 / 实际 605D8544 |
| 9 路跳转表基址 PC | `0x604B93FA` | PASS | 期望 FC DC C4 20 60 60 / 实际 FC DC C4 20 60 60 |
| 9 路跳转表取指针 PC | `0x604B9400` | PASS | 期望 F3 80 / 实际 F3 80 |
| 9 路跳转表首项 | `0x606020C4` | PASS | 期望 604B9404 / 实际 604B9404 |

## 最大的 40 个非代码段

| 起 | 止 | 字节 | 类别 | 熵 | 零 | FF | 可打印 | 指针 | 已知 |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| `0x6113f820` | `0x61480fe0` | 3413952 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60f8a420` | `0x61010020` | 547840 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60da5020` | `0x60e0fc20` | 437248 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60b22820` | `0x60b7d420` | 371712 | mixed-rodat | 5.02 | 0.03 | 0.00 | 0.72 | 0.46 | — |
| `0x610f2020` | `0x6113e820` | 313344 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x600b8420` | `0x600f4c20` | 247808 | zero-fill | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | — |
| `0x60a9f420` | `0x60acc420` | 184320 | strings | 4.57 | 0.04 | 0.00 | 0.79 | 0.28 | — |
| `0x610c1c20` | `0x610e5820` | 146432 | structured-data | 6.12 | 0.11 | 0.01 | 0.32 | 0.00 | — |
| `0x60359420` | `0x6037cc20` | 145408 | structured-data | 2.67 | 0.67 | 0.00 | 0.07 | 0.01 | — |
| `0x605d4420` | `0x605f2420` | 122880 | structured-data | 4.60 | 0.25 | 0.03 | 0.17 | 0.00 | tone V, tone N, tone M, tone P, chroma V, HSL dataset n0, HSL flat dataset, chroma table pool, tone table pool, SD stub pocket, stub/pointer cluster |
| `0x601ae020` | `0x601c7020` | 102400 | graphics/image | 7.75 | 0.00 | 0.01 | 0.36 | 0.01 | — |
| `0x603d7c20` | `0x603efc20` | 98304 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60ae7420` | `0x60afdc20` | 92160 | strings | 5.08 | 0.06 | 0.00 | 0.89 | 0.16 | — |
| `0x6011a020` | `0x60130020` | 90112 | all-FF | 0.01 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60b7d820` | `0x60b93020` | 88064 | strings | 4.98 | 0.03 | 0.00 | 0.75 | 0.36 | — |
| `0x601ef820` | `0x60204020` | 83968 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x6030c420` | `0x6031fc20` | 79872 | structured-data | 2.09 | 0.62 | 0.04 | 0.05 | 0.01 | — |
| `0x603ac020` | `0x603bf020` | 77824 | strings | 4.68 | 0.04 | 0.00 | 0.95 | 0.04 | — |
| `0x60044020` | `0x60056020` | 73728 | structured-data | 5.70 | 0.16 | 0.02 | 0.33 | 0.01 | — |
| `0x600fbc20` | `0x6010dc20` | 73728 | zero-fill | 0.01 | 1.00 | 0.00 | 0.00 | 0.00 | — |
| `0x60acf020` | `0x60ae1020` | 73728 | strings | 4.79 | 0.04 | 0.00 | 0.86 | 0.17 | — |
| `0x60b02020` | `0x60b13020` | 69632 | strings | 4.89 | 0.03 | 0.00 | 0.87 | 0.18 | — |
| `0x60662020` | `0x60672c20` | 68608 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60399020` | `0x603a9020` | 65536 | strings | 4.75 | 0.03 | 0.00 | 0.96 | 0.02 | — |
| `0x60ba8420` | `0x60bb7c20` | 63488 | structured-data | 2.81 | 0.57 | 0.00 | 0.11 | 0.15 | — |
| `0x603c8020` | `0x603d6020` | 57344 | graphics/image | 7.88 | 0.00 | 0.00 | 0.40 | 0.00 | — |
| `0x6005b820` | `0x60068c20` | 54272 | all-FF | 0.02 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60320020` | `0x6032b420` | 46080 | numeric-table | 1.77 | 0.70 | 0.03 | 0.06 | 0.00 | — |
| `0x60381420` | `0x6038b420` | 40960 | zero-fill | 0.21 | 0.98 | 0.00 | 0.01 | 0.00 | — |
| `0x60b17420` | `0x60b21420` | 40960 | strings | 4.93 | 0.06 | 0.00 | 0.86 | 0.14 | — |
| `0x605f8c20` | `0x60602820` | 39936 | pointer-table | 4.00 | 0.15 | 0.01 | 0.55 | 0.80 | k dispatch table, abs-key dispatch table, look-param dispatch table, key&63 dispatch table, 9-way code jump table, group table |
| `0x60c77020` | `0x60c80c20` | 39936 | structured-data | 2.63 | 0.59 | 0.02 | 0.12 | 0.13 | — |
| `0x60d19c20` | `0x60d23420` | 38912 | structured-data | 4.60 | 0.17 | 0.00 | 0.18 | 0.00 | — |
| `0x610e6c20` | `0x610f0420` | 38912 | structured-data | 5.47 | 0.20 | 0.00 | 0.21 | 0.02 | — |
| `0x60039020` | `0x60041420` | 33792 | structured-data | 3.20 | 0.47 | 0.00 | 0.21 | 0.03 | — |
| `0x600a8420` | `0x600b0420` | 32768 | zero-fill | 0.02 | 1.00 | 0.00 | 0.00 | 0.00 | — |
| `0x60bba420` | `0x60bc2420` | 32768 | mixed-rodat | 4.42 | 0.12 | 0.00 | 0.74 | 0.15 | — |
| `0x60f3e020` | `0x60f46020` | 32768 | strings | 4.96 | 0.07 | 0.00 | 0.86 | 0.08 | — |
| `0x60208420` | `0x6020fc20` | 30720 | all-FF | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | — |
| `0x60be9020` | `0x60bf0820` | 30720 | structured-data | 2.49 | 0.61 | 0.03 | 0.09 | 0.11 | — |

## 带已知表的段

| 段 | 类别 | 已知 |
|---|---|---|
| `0x601adc20..0x601ae020` | structured-data | matrix stub pocket (`0x601ADE04`) |
| `0x605d4420..0x605f2420` | structured-data | tone V (`0x605DAF44`), tone N (`0x605DB144`), tone M (`0x605DB344`), tone P (`0x605DB544`), chroma V (`0x605DEB44`), HSL dataset n0 (`0x605ED848`), HSL flat dataset (`0x605F0798`), chroma table pool (`0x605D4829`), tone table pool (`0x605D8344`), SD stub pocket (`0x605DED44`), stub/pointer cluster (`0x605DECC5`) |
| `0x605f2420..0x605f2820` | zero-fill | A1 stub region (`0x605F2600`), zero run (`0x605F2420`) |
| `0x605f2820..0x605f8c20` | structured-data | HSL real table (`0x605F5A64`), A1 stub region (`0x605F2600`) |
| `0x605f8c20..0x60602820` | pointer-table | k dispatch table (`0x60601C44`), abs-key dispatch table (`0x60601CC4`), look-param dispatch table (`0x60601DC4`), key&63 dispatch table (`0x60601EC4`), 9-way code jump table (`0x606020C4`), group table (`0x60600920`) |
