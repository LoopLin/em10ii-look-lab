# P3 表与数据边界（最终收口）

> 交付物（t29）：把 t25 登记的三处语义错误改正，并把每张表的 `size` 追溯回「读取它的 PC」或「字节边界」。表格由 `.tmp/t29/gen_p3.py` 从 `docs/map/data-classification.json` 与 `tools/data_classify.py` 的 `BOUNDARY_PROOF` 直接生成，不是手抄。
>
> 只读分析：未刷机、未构建、未改固件镜像。

## 0. 结论速览

| 项 | 值 |
|---|---|
| stock 已知表 | **21 张 / 55,100 B** |
| 补丁覆盖区（不计入 stock 表） | 2 段 / 88 B |
| 边界复核 | **25 项，0 失败**（`python tools/data_classify.py` 退出码 0） |
| 非代码段分类 | 1005 段 / 11,769,280 B |
| 与 t4 版差异 | 删 4 条伪造的 `matrix ptr`；tone 池语义改写；新增 key&63 表与 9 路跳转表 |

注册表的硬规则（工具里强制）：`size` 必须是正整数、`boundary` 必须非空，否则 `SystemExit(2)`；**未定的表不登记**，绝不写 `size = 0`。

## 1. 三处订正（t25 登记 → t29 落盘）

### 1.1 `0x605DEEE0` 在 stock 里不是 u32 指针表

旧注册表里有 4 条同名条目（`matrix ptr V/N/M/P` = `0x605DEEE0`/`0x605DEEF2`/`0x605DEF04`/`0x605DEF16`，各 `size=4`、stride `0x12`、边界写 「doc: 单个 u32 指针」、证据写「静态已证」）。实测不是：

- 四个地址落在 **tone 池 slot 53** 里：`0x605D8344 + 53×0x200 = 0x605DED44`，slot 53 覆盖 `0x605DED44..0x605DEF44`。
- stock 字节是单调递增的 u16 曲线：`u16@0x605DEEE0 = 0x0316`、`u16@0x605DEF28 = 0x036F`、`u16@0x605DEF42 = 0x038D`（= slot 53 最后一个 u16 = `0x605D8344+53×0x200+0x1FE`）。
- 全镜像扫 imm32：`0x605DEEE0`/`0x605DEEF2`/`0x605DEF04`/`0x605DEF16` 以及 `0x605DEE3C` **0 处被引用**——没有代码把它们当指针表读。
- 「4 组矩阵 + 4 个指针」是**补丁包**（B54/B69）写进去的布局：[matrix-chroma.md](../analysis/matrix-chroma.md#L123)（stock 列就写作「u16 递增 dummy 表」）、[guard-probe-design.md](../analysis/guard-probe-design.md#L52)（16 B 指针表 + 72 B 四组矩阵【铁证】dump）、[future-needs-2026-11-18.md](../analysis/future-needs-2026-11-18.md#L24)。

处置：从 `known` 删除这 4 条，改为 `PATCH_OVERLAYS` 里的 2 条（`0x605DEE3C` 16 B、`0x605DEEE0` 72 B，合计 88 B），并注明 stock 语义属于 tone 池 slot 53。这样 `known` 只描述固件，补丁布局另立一节。

### 1.2 tone 池是 64 槽 × 0x200 B（原来维度写反了）

旧 role 写「`0x200 records x 64 B`」，把「多少槽」和「每槽多大」颠倒了；`size = 32768` 本来是对的，错的是切分语义。实测：

- `0x60600920` rec0 的五个 u32 = `0x605D8344` / `0x605D8544` / `0x605D8344` / `0x605DD744` / `0x605D8344`，**步进 0x200**（`u32@0x60600924 = 0x605D8544` 已入复核）。
- 独立算出的 slot 53 起点 `0x605DED44` 与文档记载的 tone 槽 53 完全重合（[dial-probe.md](../analysis/dial-probe.md#L88)），这是槽宽 0x200 的旁证。
- 池末 = `0x605D8344 + 64×0x200 = 0x605E0344`。

订正后 role：「64 slots x 0x200 B（每槽 256×u16、10 bit）；k0..k43（44 张）被 `0x60600920` 组表引用；slot 53 是 ART/i-Enhance 曲线，也是补丁包 B54/B69 的落点」。

### 1.3 补登 `0x60601EC4` 起 64 槽 × 8 B（key&63）

反汇编 `0x604B8F3C` 之后（`off 0x497F1C`）拿到完整选择逻辑：

```
604B8F45  F2 04              and d1,d0            ; key & 0x3F  → 桶号
604B8F47  F8 C0 03           asl 0x3,d0          ; ×8          → 槽偏移
604B8F4A  FC DC C4 1E 60 60  mov 0x60601ec4,a0   ; 表基（imm32@0x604B8F4C）
604B8F5F  21 08              add 0x8,a1          ; 线性探测
604B8F61  FC D9 C4 20 60 60  cmp 0x606020c4,a1   ; 尾哨（imm32@0x604B8F63）
```

⇒ `size = 0x606020C4 − 0x60601EC4 = 0x200 = 64 槽 × 8 B`。首槽 `7f 00 00 02 5e 90 4b 60` = key `0x0200007F` → handler `0x604B905E`；探测到的 key 字为 0 时跳到默认 `0x604B9186`。

### 1.4 连带补登：`0x606020C4` 的 9 路代码跳转表（t29 新发现）

`0x606020C4` 原本只是「64 槽表的回卷哨」，但它自己也是表基：

```
604B93EE  A0 00              cmp 0x0,d0          ; 索引下界
604B93F5  A0 08              cmp 0x8,d0          ; 索引上界 8
604B93F9  54                 asl2 als2 d0        ; ×4
604B93FA  FC DC C4 20 60 60  mov 0x606020c4,a0
604B9400  F3 80              mov (d0,a0),a0
604B9402  F0 F4              jmp (a0)
```

⇒ 9 项 × 4 B = 36 B，条目 `0x604B9404..0x604B942A`（相邻 handler 族）。登记它之后，四张派发表与它首尾相接、边界互相咬合，`0x606020C4` 不再是「说不出所以然的哨」。

## 2. 边界口径

`boundary` 前缀的含义（工具 docstring 同）：

| 前缀 | 含义 | 本文件里的用法 |
|---|---|---|
| `PC:` | `size` 是某条指令读出来的，给出指令地址与指令字节 | 所有派发表、HSL 两表 |
| `bytes:` | 来自字节边界：相邻记录步长、尾哨、结构切换点 | HSL 15 条记录、tone 池 |
| `doc:` | 沿用既有文档结论（本轮未复核） | tone V/N/M/P 四张 512 B、chroma V |
| `patch:` | 来自 RELEASE 补丁的实测长度 | 桩区、补丁覆盖区 |

`--verify`（默认开）会把所有 `PC:` / `bytes:` 引用逐条回读镜像：本次 **25 项全 PASS**。下面 §3 的「取证」列只写摘要，原文见 §8。

## 3. stock 已知表（21 张）

机器可读版本在 [data-classification.json](data-classification.json)（`summary` + `known` + `overlays`），人读版在 [data-classification.md](data-classification.md)；本表是它的收口摘要。

| 地址 | 大小 | 尾（不含） | 名字 | 证据 | 来源 |
|---|---:|---|---|---|---|
| `0x605DAF44` | 512 | `0x605DB144` | tone V | 静态已证 | docs/STATUS.md §3 |
| `0x605DB144` | 512 | `0x605DB344` | tone N | 静态已证 | docs/STATUS.md §3 |
| `0x605DB344` | 512 | `0x605DB544` | tone M | 静态已证 | docs/STATUS.md §3 |
| `0x605DB544` | 512 | `0x605DB744` | tone P | 静态已证 | docs/STATUS.md §3 |
| `0x605DEB44` | 100 | `0x605DEBA8` | chroma V | 静态已证 | docs/STATUS.md §3 |
| `0x605ED848` | 3028 | `0x605EE41C` | HSL dataset n0 | 静态已证 | docs/map/art-hsl.md:130; docs/map/art-slots.md:64 |
| `0x605F0798` | 3028 | `0x605F136C` | HSL flat dataset | 静态已证 | docs/map/art-hsl.md:31; docs/map/gate-open-verify.md:16 |
| `0x605F5A64` | 3028 | `0x605F6638` | HSL real table | 静态已证 | docs/map/art-hsl.md:130; docs/color/hsl-writer.md:217 |
| `0x60601C44` | 128 | `0x60601CC4` | k dispatch table | 静态已证 | docs/map/k-exif-boot-chain.md:104; docs/map/ATLAS.md:173 |
| `0x60601CC4` | 256 | `0x60601DC4` | abs-key dispatch table | 静态已证 | docs/map/ATLAS.md:173; PC 0x604B8D63 |
| `0x60601DC4` | 256 | `0x60601EC4` | look-param dispatch table | 静态已证 | docs/map/ATLAS.md:300; PC 0x604B8BD7 |
| `0x60601EC4` | 512 | `0x606020C4` | key&63 dispatch table | 静态已证 | PC 0x604B8F4A（本节新取证）；docs/map/mode-dispatch.json 未登记 |
| `0x606020C4` | 36 | `0x606020E8` | 9-way code jump table | 静态已证 | PC 0x604B93EE..0x604B9402（t29 新增） |
| `0x60600920` | 672 | `0x60600BC0` | group table | 静态已证 | docs/map/mode-dispatch.json |
| `0x605D4829` | 6500 | `0x605D618D` | chroma table pool | 静态已证 | docs/map/segments.json calibration |
| `0x605D8344` | 32768 | `0x605E0344` | tone table pool | 静态已证 | docs/map/tone-chain.md; docs/analysis/dial-probe.md:88; docs/map/segments.json calibration |
| `0x605DED44` | 56 | `0x605DED7C` | SD stub pocket | 真机 | docs/map/k-exif-boot-chain.md |
| `0x605DECC5` | 304 | `0x605DEDF5` | stub/pointer cluster | 真机 | patches/RELEASE_v1.patch |
| `0x601ADE04` | 60 | `0x601ADE40` | matrix stub pocket | 真机 | docs/map/k-exif-boot-chain.md |
| `0x605F2600` | 1296 | `0x605F2B10` | A1 stub region | 静态已证 | docs/map/zero-run-candidates.md |
| `0x605F2420` | 1024 | `0x605F2820` | zero run | 静态已证 | docs/map/zero-run-candidates.md |

合计 55,100 B。

> 注意：`0x60601CC4` 同时是 k 派发表的尾哨，`0x606020C4` 同时是 key&63 表的尾哨。尾哨地址被两张表共享是这套结构的常态（回卷判定就是把 a1 与下一张表的基址比），不是登记错误。

## 4. 补丁覆盖区（2 段 / 88 B，不计入 stock 表）

| 地址 | 大小 | 尾 | 名字 | 说明 | 来源 |
|---|---:|---|---|---|---|
| `0x605DEE3C` | 16 | `0x605DEE4C` | patch matrix pointer table | 补丁包（B54/B69）放的 4 个 u32 指针 → V/N/M/P 四组矩阵；stock 此处是 tone slot 53 的 u16 曲线（0x0214/0x0218/0x021D…），全镜像 0 处引用 | docs/analysis/matrix-chroma.md:123; docs/analysis/guard-probe-design.md:52 |
| `0x605DEEE0` | 72 | `0x605DEF28` | patch matrix block V/N/M/P | 补丁包把 4 组 18 B int16 3×3 矩阵（V/N/M/P）放在这里；stock 是 tone slot 53 的 u16 曲线（0x0316..0x038D），四个地址全镜像 0 处被引用 | docs/analysis/matrix-chroma.md:124; docs/analysis/guard-probe-design.md:54; docs/analysis/future-needs-2026-11-18.md:24,51-52 |

这些字节在 stock 里是 tone 池 slot 53 的曲线（`0x605DED44..0x605DEF44`），RELEASE 补丁把它们覆盖成矩阵与指针。放在单独一节，是为了不让「补丁布局」冒充「固件布局」——下游读数时 stock 与补丁包必须分开引用。

## 5. HSL 两表（边界最硬的两张）

记录长 `0xBD4 = 3028 B`：12×0x1C 描述符（0x150）+ 4×u32×96 + 6×u16×96（到 0xBD0）+ `u16 mask@+0xBD0` + `u8 flag@+0xBD2` + 1 B pad。

| 表 | 地址 | 大小 | 尾 | mask | 读取 PC |
|---|---:|---:|---|---|---|
| HSL n0（默认兜底） | `0x605ED848` | 3028 | `0x605EE41C` | `0x03CF` | 无（表地址来自 15 条记录步进） |
| HSL 平表 n4 | `0x605F0798` | 3028 | `0x605F136C` | `0x07DF` | `0x604B984A` `mov 0x605f0798,a0` |
| HSL 真集 n11 | `0x605F5A64` | 3028 | `0x605F6638` | `0x0000` | `0x604B9808` `mov 0x605f5a64,a0` |

- mask 字段偏移是**动态已证**的：`0x604B9854` 是 `FA 60 D0 0B` = `movhu (3024,a0),d0`，3024 = `0xBD0`。喂 A0 = 上述三个起点 + n12 起点，D0 分别读出 `0x03CF`/`0x07DF`/`0x0000`/`0x03CF`，与镜像直读逐项一致。
- 平表的启用门：`*(obj+0x30) == 0x0101006C`（PC `0x604B9834`/`0x604B9839`）且 `u16[ctx+0x0C] == 0x201`（`0x604B9844`）。
- 真集在 stock 里描述符区全 0、mask = 0 ⇒ 逻辑上「不启用」，所以真机看不到它生效（与 4 次真机阴性一致，证据等级：推断+真机阴性）。

## 6. 四张派发表 + 9 路跳转表（首尾相接）

| 表基 | 槽数 | 槽宽 | 大小 | 桶/键 | 尾哨 | 取证 PC |
|---|---:|---:|---:|---|---|---|
| `0x60601C44` | 16 | 8 | 128 | `rel&0xF`，rel = key − 0x01010065 | `0x60601CC4` | 基 `0x604B8143`／哨 `0x604B8159` |
| `0x60601CC4` | 32 | 8 | 256 | `key&0x1F`（绝对键） | `0x60601DC4` | 基 `0x604B8D63`／哨 `0x604B8D77` |
| `0x60601DC4` | 32 | 8 | 256 | `rel&0x1F`，rel = key − 0x01010063 | `0x60601EC4` | 基 `0x604B8BD7`／哨 `0x604B8BED` |
| `0x60601EC4` | 64 | 8 | 512 | `key&0x3F`（绝对键） | `0x606020C4` | 基 `0x604B8F4A`／哨 `0x604B8F61` |
| `0x606020C4` | 9 | 4 | 36 | 索引 `0..8`（代码指针） | `0x606020E8` | 基 `0x604B93FA`／门 `0x604B93EE`+`0x604B93F5` |

合计 1188 B = `0x4A4`，连续覆盖 `0x60601C44..0x606020E8`，中间无空隙：前四张表的尾哨都等于下一张表的基址；9 路跳转表没有哨，36 B 由索引上界 `cmp 0x8,d0` 推出，尾 `0x606020E8`。

## 7. 仍未登记 / 仍有疑点（诚实清单）

1. tone 池 `k44..k63` 的用途未核：本轮只核了 `0x60600920` rec0 的五个指针（步进 0x200），没有逐组核对 21 组各自引用哪几个 k。
2. `0x60600920` 组表的 `21 × 0x20 B` 语义沿用 `docs/map/mode-dispatch.json`，本轮未逐条复核（size 672 来自该文档）。
3. `0x605DEB44`（chroma V，100 B）、`0x605D4829`（`0x64 × 65 B` 记录池）仍是 `doc:` 边界，未逐字节复核——它们不在 t25 的三条订正里，留待后续。
4. `0x606020E8` 之后在同一段（`0x605F8C20..0x60602820`, rodat）里还有未登记数据。
5. 覆盖区 stock 曲线的「ART/i-Enhance」归属来自 `docs/analysis/future-needs-2026-11-18.md` 的记账，属**推断**；能确定的是它属于 tone 池 slot 53。
6. 9 路跳转表的索引来源（`0x604BDC9E` 的返回值经 `extbu` 后取 0..8）未逐一说明语义。

## 8. 每条 size 的取证原文

- `0x605DAF44` tone V（512 B，尾 `0x605DB144`）：doc: 256 x u16
- `0x605DB144` tone N（512 B，尾 `0x605DB344`）：doc: 256 x u16
- `0x605DB344` tone M（512 B，尾 `0x605DB544`）：doc: 256 x u16
- `0x605DB544` tone P（512 B，尾 `0x605DB744`）：doc: 256 x u16
- `0x605DEB44` chroma V（100 B，尾 `0x605DEBA8`）：doc: docs/STATUS.md §3（本轮未复核）
- `0x605ED848` HSL dataset n0（3028 B，尾 `0x605EE41C`）：bytes: 15 条记录步长 0xBD4；n0 mask 0x03CF @0x605EE418，n14 end 0x605F89B4 处 n15 改为代码指针（head DE 0F 04 60）
- `0x605F0798` HSL flat dataset（3028 B，尾 `0x605F136C`）：PC: 0x604B984A mov 0x605f0798,a0（字节 FC DC 98 07 5F 60）；mask 读 0x604B9854 movhu (3024,a0),d0 ⇒ +0xBD0；bytes: n5 mask 0x0007 @0x605F1F3C = 0x605F0798+0xBD4+0xBD0
- `0x605F5A64` HSL real table（3028 B，尾 `0x605F6638`）：PC: 0x604B9808 mov 0x605f5a64,a0（字节 FC DC 64 5A 5F 60）+ 0x604B9854 movhu (3024,a0),d0 读 mask@+0xBD0；bytes: n11 mask 0x0000 @0x605F6634，n12 mask 0x03CF @0x605F7208 ⇒ 记录尾 = 0x605F6638，长度 0xBD4
- `0x60601C44` k dispatch table（128 B，尾 `0x60601CC4`）：PC: 0x604B8143 mov 0x60601c44,a1；尾哨 0x604B8159 cmp 0x60601cc4,a1 ⇒ 0x60601C44 + 16×8 = 0x60601CC4
- `0x60601CC4` abs-key dispatch table（256 B，尾 `0x60601DC4`）：PC: 0x604B8D63 mov 0x60601cc4,a2（字节 FC DE C4 1C 60 60）；尾哨 0x604B8D77 cmp 0x60601dc4,a1（字节 FC D9 C4 1D 60 60）⇒ 0x60601CC4 + 32×8 = 0x60601DC4
- `0x60601DC4` look-param dispatch table（256 B，尾 `0x60601EC4`）：PC: 0x604B8BD7 mov 0x60601dc4,a2（字节 FC DE C4 1D 60 60）；尾哨 0x604B8BED cmp 0x60601ec4,a1（字节 FC D9 C4 1E 60 60）⇒ 0x60601DC4 + 32×8 = 0x60601EC4
- `0x60601EC4` key&63 dispatch table（512 B，尾 `0x606020C4`）：PC: 0x604B8F4A mov 0x60601ec4,a0（字节 FC DC C4 1E 60 60，imm32@0x604B8F4C）；桶选择 0x604B8F45 and d1,0x3F + 0x604B8F47 asl 0x3；尾哨 0x604B8F61 cmp 0x606020c4,a1（字节 FC D9 C4 20 60 60，imm32@0x604B8F63）⇒ 0x60601EC4 + 64×8 = 0x606020C4
- `0x606020C4` 9-way code jump table（36 B，尾 `0x606020E8`）：PC: 0x604B93FA mov 0x606020c4,a0（字节 FC DC C4 20 60 60）+ 0x604B9400 mov (d0,a0),a0（字节 F3 80）；索引门 0x604B93EE cmp 0x0,d0 与 0x604B93F5 cmp 0x8,d0 ⇒ 9 项 × 4 B = 36 B ⇒ 尾 0x606020E8
- `0x60600920` group table（672 B，尾 `0x60600BC0`）：doc: docs/map/mode-dispatch.json（21×0x20）
- `0x605D4829` chroma table pool（6500 B，尾 `0x605D618D`）：doc: 0x64×65
- `0x605D8344` tone table pool（32768 B，尾 `0x605E0344`）：bytes+PC: 0x60600920 rec0 五个 u32 = 0x605D8344/0x605D8544/0x605D8344/0x605DD744/0x605D8344，步进 0x200；slot53 = base+53×0x200 = 0x605DED44，首 u16 = 0x0000、末 u16 = 0x038D @0x605DEF42；池末 = 0x605D8344 + 64×0x200 = 0x605E0344
- `0x605DED44` SD stub pocket（56 B，尾 `0x605DED7C`）：patch: RELEASE_v1 stub 实测 56 B
- `0x605DECC5` stub/pointer cluster（304 B，尾 `0x605DEDF5`）：patch: RELEASE_v1 实测 0x130 B
- `0x601ADE04` matrix stub pocket（60 B，尾 `0x601ADE40`）：patch: RELEASE_v1 stub 实测 60 B
- `0x605F2600` A1 stub region（1296 B，尾 `0x605F2B10`）：doc: 选定注入区 0x510 B
- `0x605F2420` zero run（1024 B，尾 `0x605F2820`）：doc: 0x400 B 零区
- `0x605DEE3C` patch matrix pointer table（补丁覆盖 16 B，尾 `0x605DEE4C`）：patch: 4×u32 = 16 B（matrix-chroma.md:123 补丁列 e0 ee 5d 60 f2 ee 5d 60 …）；bytes: stock 0x605DEE3C..0x605DEE4B 为 u16 递升
- `0x605DEEE0` patch matrix block V/N/M/P（补丁覆盖 72 B，尾 `0x605DEF28`）：patch: 4×18 B = 72 B，止于 0x605DEF28（guard-probe-design.md:54【铁证】dump）；bytes: stock 该 72 B 为 u16 递升 0x0316..0x0378

## 9. `--verify` 复核明细（25 项）

| 项 | 地址 | 结果 | 读到 |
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

## 10. 复现

```
python tools/data_classify.py                 # 重新生成 JSON/MD 并跑 --verify
python tools/data_classify.py --no-verify     # 只分类，跳过复核
python .tmp/t29/gen_p3.py                     # 重新生成本文件（表格随 JSON 走）
```

负例（已在 t4/t29 实测）：把 `size` 改成 0 或删掉某条 `boundary` → 工具直接 `SystemExit(2)` 且不写盘；把任一 `BOUNDARY_PROOF` 的期望值改错 → 退出码 1 且不写盘。
