# ctx 字段字典（合并版）

> 生成日期：2026-11-21。范围：只读合并 `docs/map/{tone-dirs, open-channels, semantics-holes, chroma-consumers, chroma-mode-diff, mode-to-table, exif-write, dead-zones, CHAIN-ATLAS-2026-11-17}.md`、`docs/analysis/{n-key-source, tone-second-stage}.md`，另抽查 `tone-chain / chroma-permode / ctl 相关` 与 `docs/archive/one-offs/hook-abi.md`、`docs/AGENT-BRIEF-PITFALLS.md`。
> 机器可读版：`tools/ctx_fields.json`（同名分组、同字段集）。
> 证据等级：**铁证** = 有真机或模拟器实测/逐条反汇编坐实；**静态** = 反汇编/数据区扫描已读但未实测；**推理** = 由已证事实推断；**未验** = 有访问但语义未定。

---

## 0. 结论先行

1. **所谓 "ctx" 至少有四个不同对象，`*(O+0x0C)` 与 `*(O+0x3940)` 只是其中两个。** 本字典分 `CtxA`（tone/上传参数束）、`CtxB`（每图记录）、`CtxC`（派发参数对象，实例就是 `O+0x164`）、`CtxR`（图像处理对象 `O+0x3770`）。四个的字段偏移**不可互换**。
2. **任务书里 "`CtxB` 的 `+0x37D8` / `+0x38EC`" 不是记录的字段**：记录长 `0x1058`（4184）字节，`+0x37D8`（14328）已越界。那几个偏移是 **`O` 相对地址**（`O+0x393C` / `O+0x38EC` / `O+0x37A4`），或 **`CtxC` 相对地址**（`CtxC+0x37D8 ≡ O+0x393C`，因为 `O = CtxC − 0x164`）。换算表见 §1.0。
3. **第三个 "派发 ctx" 应当单列（CtxC），但它的实例与 `O+0x164` 同物**：`0x6048379A mov a3,a0` + `0x6048379B call 0x604AA228` ⇒ 派发器拿到的 `a0` 就是 `O+0x164`（本轮反汇编复核，铁证）。`*(O+0x04)` 这个取法（hook-abi / B24）与 `O+0x164` 的**字段集合完全一致**，但真机三轮（B24c/d/e）都没坐实 ⇒ 判为"同一对象的两种取法，倾向同物，未证"。
4. **最烧脑的一条：`CtxA` 里 `+0x1230`/`+0x1234`/`+0x41C`/`+0x420` 的"宿主"其实由 `CtxC` 持有指针**：`0x604B9EAF mov (12,a0),a0` ⇒ `a0 = *(CtxC+0x0C)`，再写 `a0+0x1230`。所以"tone 表指针"既不属于 `CtxC`，也不是裸全局，而是 **`CtxA = *(CtxC+0x0C)`**。这一条把 hook-abi 的 `S=*(O+0x0C)` 与 tone-second-stage 的 `*(ctx+0x1230)` 接上了。
5. **同名不同物共 9 条**（§2），其中 `+0x30`、`+0x0E`、`+0x3C0`、`+0x1C` 四条最容易把人带沟里：同一个偏移在不同对象上分别是"变体位 / 条件码 / 缓存条目 / 记录类型"。
6. **最重要的三个未知字段**：`CtxC+0x3C0`（tone 缓存条目，写者全镜像未定位）、`CtxR+0x12`（7×u16 来源 `settings+0x126`，语义整片空白）、`CtxA+0x1434` 起的十指针（只知上传去向，不知谁写）。
7. **规模：106 个字段**（`CtxA` 13 / `CtxB` 14 / `CtxC` 26 / `CtxR` 21 / `Settings` 12 / `O` 槽 20）、**9 条同名不同物**、**24 条未知**、**7 条文档冲突**。证据分布：铁证 70 / 静态 24 / 未验 12。

---

## 1.0 口径换算（先看这张，再看表）

`O` = 采集上下文大对象（`0x6048327A` 的 arg0）。`CtxC = O+0x164` 是本轮坐实的实例偏移。于是：

| 文档里的写法 | 等价于 | 说明 |
|---|---|---|
| `ctx` （ctx-map / chroma-consumers / semantics-holes） | `CtxC = O+0x164` | 帧参数包，每帧 `memset` 后重填 |
| `ctx+0x37D8`（chroma-consumers 修法 1） | `O+0x393C` = slot1 单元格 | `0x37D8 + 0x164 = 0x393C` ✔ |
| `O+0x393C` / `O+0x3940` / `O+0x3938` | 3 槽环指针数组 | 不是记录字段 |
| `O+0x38EC`（覆盖闸门） | `CtxC+0x3788` | 任务书按 `O` 相对写，正确；按 `CtxC` 相对要减 `0x164` |
| `O+0x37A4`（成片读的记录槽） | `CtxC+0x36B0` | 同上 |
| `S`（hook-abi） | `CtxA = *(O+0x0C)` | 参数束，含 `+0x1230` |
| `S`（mode-to-table / chroma-permode §5.1） | `O+0x10` = settings | **同名不同物**：另一个 `S` |
| `out` / `tone 对象` / `记录` | `CtxB = *(O+0x3940)` | 步长 `0x1058`，3 槽环，起点 `O+0x668` |
| `obj`（open-channels / mode-to-table） | `CtxR = O+0x3770` = `*(CtxC+4)` | 图像处理对象，族在 `+0x10` |
| `a1`（chroma-consumers 的 `R`） | `O+0x3770` = `CtxR` | 同一个 |

> 一句话记法：**看到 `movhu (12,a)` 写 `0xF00C/0xF00D` → 那是 `CtxC`；看到 `mov (12,a),a` 取指针 → 那个 `a` 是 `CtxC`，取出来的就是 `CtxA`。**

---

## 1. 字段总表

### 1.1 `CtxA = *(O+0x0C)` —— tone / 上传参数束（13 字段）

| offset | 名字（中/英） | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x04` | 标志字 / flags（`0x00100000` = tone 变体） | u32 | 未定位 | `0x60479960`（决定 `+0x41C`/`+0x1230` 段是否上传） | 静态 | hook-abi |
| `+0x08` | 标志字 2 / chan-select flags（bit0 = 通道/变体选择） | u32 | 未定位 | `0x60479960` | 静态 | hook-abi |
| `+0x3C4` | 尾段使能掩码 / tail-window enable | u32 | `0x604B934F`、`0x604B9693`、`0x604B973C`（写 0 = 关） | `0x60479960`（`!=0` 才跑尾段 12 窗口） | 铁证(读)/静态(写) | hook-abi、ctx-map |
| `+0x41C` | 打包缓冲指针 A / packed buf ptr → `dest+0xC00` | u32 | `0x604B84DF`、`0x604B8501`、`0x604B855A`；`0x604B84A7`(flag=0) | `0x60479960` | 铁证 | hook-abi、tone-chain |
| `+0x420` | 打包缓冲指针 B → `dest+0x400` | u32 | 同上（`flag=1` 时） | `0x60479960` | 铁证 | hook-abi |
| `+0x424` | 单窗内联打包区 A / inline packed 256×u32 | 0x400B | `0x604B84A7`(flag=0) | 经 `+0x41C` 间接 | 铁证 | tone-chain、hook-abi |
| `+0x824` | 单窗内联打包区 B / inline packed（双窗用） | 0x400B | `0x604B84A7`(flag=1)、`0x604B851D` | 经 `+0x420` 间接 | 铁证 | tone-chain、hook-abi |
| `+0x1224` | 通道 A 表指针（256×u16，取低 10 bit） | u32 | `0x604B85AF` / `0x604BE5BD` | `0x604B843D`、`0x604B84A7` | 铁证 | hook-abi、tone-chain |
| `+0x1228` | 通道 B 表指针 | u32 | 同上 | 同上 | 铁证 | 同上 |
| `+0x122C` | 通道 C 表指针 | u32 | 同上 | 同上 | 铁证 | 同上 |
| `+0x1230` | **tone LUT 指针**（256×u16 → `dest+0x000`） | u32 | `0x604B9EAF`（重置为 `0x605D8144`）、`0x604B9EBF`、`0x604B9ED6`、`0x604B9EFF`、`0x604B9F4E`、`0x604B9F60`、`0x60476DE1`(清) | **`0x60479A2B`（全镜像唯一读点）**、`0x60479A59`(空指针分支) | 铁证 | tone-second-stage（逐条）、tone-chain、hook-abi |
| `+0x1234` | tone 工作副本（就地重采样后回指） | 0x200B | `0x604B9E61`→`0x60482199`（写回 `0x60482392`/`0x604823B3..FF`/`0x60482413`） | 上传器（`0x604B9F4E` 把 `+0x1230` 改指这里后） | 铁证 | tone-second-stage |
| `+0x1434` | 尾段 128 项源指针 ×10（`+0x1434/38/3C/40/44/48/4C/50/54/58`） | 10×u32 | **未定位** | `0x60479960`（成对写 `dest+0x1400/1600/1800/1C00/1A00/1E00/2000/2200/2400/2600`） | 静态 | hook-abi |

> `+0x1458` 之后仍是 `+0x1434` 组的一部分，别当新字段。`0x1224/28/2C` 的"三通道打包"写入点是 `0x604B84A7`/`0x604B850F..8515`（`A|B<<10|C<<20`）。

### 1.2 `CtxB = *(O+0x3940)` —— 每图记录（tone/色度输出对象，14 字段）

记录长度 `0x1058`，3 槽环，起点 `O+0x668`，选槽 `0x604831B5`（`mulqu 0x1058`）。`0x6048328A` 见非 0 就跳过分配，**不清零**。

| offset | 名字（中/英） | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x00` | 主 tone 曲线指针 / main tone ptr（`*(O+0x3940)` 的结果槽） | u32 | `0x604AA241` | 记录使用者；`0x6047FD48` 链 | 铁证 | chroma-consumers、本轮反汇编 |
| `+0x04` | 保留（恒 0） | u32 | `0x604AA243` | — | 铁证 | 同上 |
| `+0x08` | 副曲线指针（bank2，`0x605DEF4E+0x200*k`） | u32 | `0x604AA25A` | 色彩链 | 铁证 | semantics-holes §4、本轮反汇编 |
| `+0x0C` | 保留（恒 0） | u32 | `0x604AA25E` | — | 铁证 | 本轮反汇编 |
| `+0x10` | 色轴/六轴表指针 | u32 | `0x604AA283`（`0x604B9223` 返回） | `0x6047FD65`（`rec+0x10 != 0` 才继续） | 铁证 | chroma-consumers、chroma-mode-diff |
| `+0x18` | 子表指针 A（`0x604B8B8E` 输出 1） | u32 | `0x604AA28F`（`call 0x604B8B8E`，`a1=a2+0x18`） | 未定位 | 未验 | 本轮反汇编 + tone-chain |
| `+0x1A` | 子表指针 B（输出 2） | u16? | 同上（`d0=a2+0x1A`） | 未定位 | 未验 | 本轮反汇编 |
| `+0x1C` | **变体位标签 / variant label**（缓存钥匙，`u8`） | u8 | `0x604AA32F`（= `CtxC+0x30` 的 bit0/bit2） | `0x604800D1`（`cmp slot1+0x1C`）、`0x604B80F2`（与缓存条目比对） | 铁证 | semantics-holes §3、chroma-consumers |
| `+0x1D` | **色度块 / chroma block（100 B）** | 0x64B | `0x604AA30E..31D`、`0x604803B1..C5`（`slot1+0x1D → 新鲜记录+0x1D`） | `0x604AA314`、`0x6047FEB5` 链 | 铁证 | chroma-consumers、chroma-mode-diff |
| `+0x2D` | 块内 `Cb y[16]`（= `+0x1D+0x10`） | 16B | 同上 | `0x6047FEB9`（`0x1D+0x10`） | 铁证 | chroma-consumers |
| `+0x5F` | 块内 `Cr y[16]`（= `+0x1D+0x42`） | 16B | 同上 | `0x6047FEBD` | 铁证 | 同上 |
| `+0x82` | 本记录 tone LUT 副本（256×u16） | 0x200B | `0x60480098..CF` 区域 | 记录消费者 | 铁证 | chroma-consumers |
| `+0x282` | 第二份 tone（`0x604B9E61` 的 out 缓冲） | 0x200B | `0x604B9E61`（`a1=a2+0x282`） | 二级合成 | 铁证 | semantics-holes §4、chroma-consumers |
| `+0x2A4` | 六轴记录（6×4 B） | 24B | `0x604B922D`（基址 `a1+0x2A4`） | 色轴链 | 铁证(写)/未验(读) | chroma-consumers |

> `+0x484..+0x1057` 目前**没有任何字段归属**（chroma-consumers 的布局只到 `0x484`）——见 §3。

### 1.3 `CtxC = *(O+0x04)`（实例 = `O+0x164`）—— 派发参数对象（26 字段）

`0x6048327A` 每帧 `memset(ctx,0,276)`（BLOCK A）或 `memset(ctx,0,1116)`（BLOCK B）后整块重填。BLOCK B 模拟器实测 25/27 条通过。

| offset | 名字（中/英） | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x00` | 头字 0（`w[O+4]`，即上游指针之一） | u32 | `0x6048340E`/`0x6048359E` | 未定位 | 静态 | ctx-map |
| `+0x04` | 头字 1（`w[O+8]`） | u32 | 同上 | `0x604B9EAF` 家族（作为 `obj` 基址） | 静态 | ctx-map、本轮反汇编 |
| `+0x08` | `ucPictureGroup`（key 第 3 字节） | u8 | BLOCK A/B ← `src+0`；`0x6048327A` 内部整块搬运；`0x604AA271` 清 0 | `0x604B810B`（key 组装）；`0x604B4C8B` 色度哈希 | 铁证 | semantics-holes §1、n-key-source |
| `+0x09` | `ucPictureType`（key 第 2 字节） | u8 | 同上；`0x604AA273` 清 0 | `0x604B810D` | 铁证 | 同上 |
| `+0x0A` | `usPictureMode`（key 低 16 位） | u16 | `0x604833C9`、`0x604837CC`；`0x604AA278` 改成 2 | `0x604B8110`；`0x604B4C8B` | 铁证 | semantics-holes §1、n-key-source |
| `+0x0C` | 模式子标签 / mode subtag（`0xF00C`、`0xF00D`、`0xF012`、`0x0201`、`0xA200`、`0xA600`、`0xF001`、`0x0504/0x0505`） | u16 | `0x60483446`(=`0xF00C`)、`0x604835xx`(=`0xF00D`) | `0x604B98xx` 命令分派、hsl-gate、`0x604B6BF6`、`0x604B8AC3` | 铁证 | ctx-map、CHAIN-ATLAS §2.4、hsl-* |
| `+0x0E` | **变体/槽位编码 / variant slot**（高半字节=模式族 `0x00/0x30/0x40`，低半字节=`0/2/3/4`） | u16 | `0x604835DE` ← `settings+0x120`；`0x604837D8/DE` | `0x604B8049`（选择器）、`0x604B9E2D`、所有 handler | 铁证 | tone-dirs、mode-to-table §0 |
| `+0x10` | 模式字节（BLOCK A=5、BLOCK B=0） | u8 | `0x604834xx`/`0x604835xx` | 未定位 | 静态 | ctx-map |
| `+0x14` | 16×u32 组（`src+0xA4`） | 0x40B | BLOCK A/B | 未定位 | 静态 | ctx-map |
| `+0x1C` | **记录类型 / record type**（`0x209`；ART 侧同偏移见 `0x304`/`0x3A4`） | u16 | 未定位（疑整块搬运） | `0x604B80D4`（`cmp 0x209`）、`0x604AA31D` | 铁证(读)/静态(写) | semantics-holes §3、open-channels §9 |
| `+0x30` | **filter id / 档位键**（与 `O+0x30` 同值形；此处低半 = `settings+0x142`） | u32（低半 u16 已证） | `0x60483852/56`（写的是 `CtxR+0x30` 的同一批值） | `0x604B86FA`（`mov (48,a0)` 与 `0x0101006D/0x0102006D/0x01010077/…` 比较） | 铁证(读)/推理(写归属) | tone-chain、semantics-holes §3、B13/B20 |
| `+0x3C0` | **tone 缓存条目指针**（`+8` = 缓存 LUT 指针，`+0x1C` = 标签字节） | u32 | **未定位**（字节模式扫描噪点过大） | `0x604B80CF`、`0x604B9EC7`、`0x604B4B25`、`0x604970AA`、`0x604B7B0C` | 铁证(读)/未验(写) | semantics-holes §1、ctx-map、chroma-permode §6 |
| `+0x3C4` | 4×half 组（`src+228`，与 `CtxA+0x3C4` 掩码**不是同一个东西**） | 8B | `0x6048360E..19` | 未定位 | 静态 | ctx-map |
| `+0x3FC` | 运行时矩阵源（12 B，`encode` 后进 `image+0x58`） | 12B | 未定位 | `0x604B6ACD`（`a1=ctx+0x3FC`） | 静态 | CHAIN-ATLAS §2.2 |
| `+0x40E` | **族 / family**（值域 `{0,3,0x0E}`，第二张表选择子） | u16 | `0x604836A5` ← `settings+0x11E`；`0x60487080` 组 | `0x604B4CC1`、`0x604B9E2D`、`0x604B947B` | 铁证 | chroma-permode §5.1、mode-to-table |
| `+0x424` | **colorTone 枚举**（`0=标准`、`2` = 走 g1 的一支…） | u8 | BLOCK B ← `*(src+0x148)`；`0x6048327A` 固定清零 | `0x604B99D1`、`0x604BDD81`（`==2` 选 g1） | 铁证 | n-key-source、semantics-holes §2 |
| `+0x425` | 保留（强制 0；旧说"= src+329"已作废） | u8 | `0x604836xx`（恒 0）、`0x604AA26C` | `0x604B8DB5`（只做恒 0 比较） | 铁证 | ctx-map、ctx-copymap |
| `+0x427` | **A/B 参数组开关 / colorTone 细类** | u8 | BLOCK B ← `src+0x14A` | 24 处读（`0x604B8F72..920C`），选 n4/n5、n0/n1 | 铁证 | n-key-source、ctx-map |
| `+0x429` | **矩阵门 / matrix gate**（`0` = 关死矩阵预设） | u8 | `0x60487114` ← `settings+0x482C`（唯一写者） | `0x604B6ACD` 前门 | 铁证 | CHAIN-ATLAS §2.2、n-key-source |
| `+0x42B` | 选择子 B（`0` → 走 `0x427` 三分支；非 0 → n2/n3） | u8 | BLOCK B ← `src+0x14B` | `0x604B912C` | 铁证 | n-key-source |
| `+0x42E` | 选择子 C | u8 | BLOCK B ← `src+0x14C` | `0x604B88C6`、`0x604B9494` | 静态 | ctx-map、ctx-copymap |
| `+0x42F` | **次选择子（3D 类型）/ sub-selector** | u8 | 未定位 | `0x604B8320`、`0x604B8CC5`、`0x604B9028`、`0x604B91E4`、`0x604B9934`；色度选择器 `u8(a0+0x42F)==2` | 铁证(读)/未验(写) | ctx-map、CHAIN-ATLAS §2.4 |
| `+0x430` | **主选择子（MC 类型）/ main selector**（`1,2→A`；`4→B`；`5→C`） | u8 | 未定位 | 6 处（`0x604B8756/8790/8CA8/91B6/9436/98E5`） | 铁证(读)/未验(写) | ctx-map、n-key-source |
| `+0x436` | 标签字：`0x0101` = 直接失败；`0x101` = 走 g20（dir20） | u16 | 未定位 | `0x604B809E`、`0x604B8605`、`0x604B9883`、`0x604B98xx` | 铁证 | tone-dirs、semantics-holes §2 |
| `+0x438` | 尾部 u16（`src+0x140`） | u16 | `0x604836xx` ← `settings+0x140` | 未定位 | 静态 | ctx-map |
| `+0x242/0x245/0x246` | 矩阵入口 B 的 `m5` 补位/索引/选择子 | 3×u8? | 未定位 | `0x604B6BF6`（`ctx+0x0C==0xF001` 时） | 静态 | CHAIN-ATLAS §2.2 |

> 说明：`+0x0C` 在 BLOCK A/B 里是 `u16` 子标签，而 `0x604B9EAF` / `0x604B85AF` 里的 `mov (12,a0),a0` 取的是**另一个对象**的 `+0x0C`（指针）。两者不矛盾，见 §2。`+0x1C` 的 `0x304/0x3A4` 观测值出现在 `CtxR`，此处按"同布局不同实例"记录。

### 1.4 `CtxR = O+0x3770`（= `*(CtxC+4)`）—— 图像处理对象（21 字段）

本节字段由本轮对 `0x604837B1..0x6048385B` 的逐条反汇编直接读出（铁证），修正了 `semantics-holes §3` 把 `+0x30` 记在 "ctx" 上的归属。

| offset | 名字（中/英） | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x00` | 当前记录指针 / out ptr（= `*(O+0x3940)`） | u32 | `0x604837B5/BA` | 色度链 | 铁证 | chroma-consumers |
| `+0x04` | 父指针（`*(O+0x614)`） | u32 | `0x604837BF/C4` | 未定位 | 铁证(写) | 本轮反汇编 |
| `+0x08` | 常量 `0x50`（未名） | u16 | `0x604837C7` | 未定位 | 铁证(写)/未验 | 本轮反汇编 |
| `+0x0A` | 常量 `0x3C` | u16 | `0x604837CC` | 未定位 | 铁证(写)/未验 | 同上 |
| `+0x0C` | 常量 `0xC0` | u16 | `0x604837D2` | 未定位 | 铁证(写)/未验 | 同上 |
| `+0x0E` | **变体位**（← `settings+0x120`，与 `CtxC+0x0E` 同源） | u16 | `0x604837D8/DE` | 选择器/族分发 | 铁证 | mode-to-table §0 |
| `+0x10` | **族 / family**（← `settings+0x11E`） | u16 | `0x604837E5/E9` | `0x604B500E`（`movbu (16,a1)`） | 铁证 | open-channels §9、mode-to-table |
| `+0x12` | 14 B 子记录 / sub-record（7×u16，← `settings+0x126`，步长 `0xE`，只搬 1 条） | 0xEB | `0x604837F2..0x6048380F` 循环 | 未定位 | 铁证(写)/未验 | 本轮反汇编 |
| `+0x1C` | **记录类型 / record type**（`0x304`、`0x3A4`） | u16 | 随 `+0x12` 子记录一起搬 | `0x604B5079` 链（族=3 时比较） | 铁证 | open-channels §9 |
| `+0x1D` | 族内变体位 / variant hi-byte（`1,2,3,4`） | u8 | 同上（= `+0x1C` 高字节） | `0x604B5024`（`v==1` 标准链 / `v==4` / `v==3`） | 铁证 | open-channels §9 |
| `+0x20/0x22/0x24` | 三个 u16（← `settings+0x134/0x136/0x138`） | 6B | `0x60483811..2C` | 未定位 | 铁证(写)/未验 | 本轮反汇编 |
| `+0x28` | u32（← `settings+0x13C`） | u32 | `0x6048382C/32` | 未定位 | 铁证(写)/未验 | 同上 |
| `+0x2C` | u8（← `settings+0x144`） | u8 | `0x60483837/3B` | 未定位 | 铁证(写)/未验 | 同上 |
| `+0x2D` | u8（← `settings+0x14A`） | u8 | `0x60483840/44` | 未定位 | 铁证(写)/未验 | 同上 |
| `+0x2E` | **覆盖闸门源**（← `u8[O+0x160]`） | u8 | `0x60483847/4D` | `0x604830D9/FA` 处再抄进 `O+0x38EC` 与 `slot+0x44` | 铁证 | chroma-mode-diff §2.2 |
| `+0x30` | **变体位字 / variant bits**（`u16`，只用 bit0 与 bit2） | u16 | `0x60483852/56` ← `settings+0x142` | `0x604B80DD/E4`（取 bit0 或 bit2 作缓存标签） | 铁证 | semantics-holes §3（修正归属） |
| `+0x44` | **覆盖闸门 / overwrite gate**（1 = 沿用旧块；≠1 = 重采样） | u8 | `0x604830D9`、`0x604830FA`（值 = `u8[O+0x160]`） | `0x604803AD`（`cmp 1`） | 铁证 | chroma-mode-diff §2 |
| `+0x102` | 预览 Cb y[16] | 16B | `0x6047FEC6` | 取景/LCD | 铁证 | chroma-consumers |
| `+0x112` | 预览 Cr y[16] | 16B | `0x6047FECB` | 同上 | 铁证 | 同上 |
| `+0xA4` | 出口链色轴表（`0x604B4D25` 写，16 组 u32） | 64B | `0x604B4DCA..DE8` | 上传器 → ISP | 铁证(写)/推理(读) | chroma-mode-diff §1、CHAIN-ATLAS §2.4 |
| `+0xE8` | 出口链第二轴表 | ? | 未定位 | 同上 | 未验 | CHAIN-ATLAS §2.4 |

### 1.5 Settings = `O+0x10`（`CtxC` 的上游，12 字段）

| offset | 名字 | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x11E` | **族 / family**（`{0,3,0x0E}`） | u16 | `0x60536506` ← 旧布局 `+0xCA`（权威迁移，`0x605363FA`） | `0x60483347/369F/37E5` | 铁证(迁移)/未定位(旧布局写者) | mode-to-table §1.2 |
| `+0x120` | **变体位 / variant** | u16 | 迁移 `src+0xCC` | `0x604837D8` | 铁证 | 同上 |
| `+0x122/0x124/0x125` | 三个标量 | 2+1+1B | 迁移 `src+0xD0/0xCE/0xD2` | 未定位 | 静态 | mode-to-table §1.2 |
| `+0x126` | 7×u16 子记录 | 14B | 未定位 | `0x604837F2` | 静态 | 本轮反汇编 |
| `+0x134/0x136/0x138` | 三 u16 | 6B | 未定位 | `0x60483811..` | 静态 | 同上 |
| `+0x13C` | u32 | 4B | 未定位 | `0x6048382C` | 静态 | 同上 |
| `+0x140` | u16 | 2B | 未定位 | `0x604836xx` → `CtxC+0x438` | 静态 | ctx-map |
| `+0x142` | **变体位字** | u16 | 未定位 | `0x60483852` | 铁证(读)/未验(写) | semantics-holes §3 |
| `+0x144` | u8 | 1B | 未定位 | `0x60483837` | 静态 | 本轮反汇编 |
| `+0x148` | **colorTone 枚举**（`2` 有特殊含义） | u8 | 未定位 | `0x604834xx`（BLOCK 条件矩阵）、`0x604837xx` | 铁证(写进 CtxC) | n-key-source、ctx-map |
| `+0x14A/0x14B/0x14C/0x14D` | 四个 u8 → `CtxC+0x427/0x42B/0x42E`、`+0x14D` 未知 | 4B | 未定位 | 同上 | 静态 | ctx-map |
| `+0x482C` | 矩阵门源（0 = 关） | u8 | 未定位 | `0x60487114` | 静态 | CHAIN-ATLAS §2.2 |

> `S = O+0x10` 至少有 `0x14E` 字节（迁移函数写到 `+0x14D`）。`0x13C` 的 "316 B 快照" **不是** settings 本体。

### 1.6 `O` 上的管理槽（20 个，**不是** `CtxB` 的字段）

| offset | 名字 | 宽 | 谁写 | 谁读 | 等级 | 来源 |
|---|---|---|---|---|---|---|
| `+0x04` | `CtxC` 指针（本文取法） | u32 | 未定位 | 派发器 | 静态/真机未证 | hook-abi、B24 |
| `+0x08` | 请求结构 `R` 指针（`R+0` 上传位图、`R+4` 指针） | u32 | 未定位 | `0x60479960` | 静态 | hook-abi |
| `+0x0C` | `CtxA` 指针（tone/表束）；也被当 u32 模式键读 | u32 | 未定位 | `0x60479960`、`0x604B9EAF` | 铁证 | hook-abi |
| `+0x10` | settings 起点 | — | — | `0x60482FFE` 返回 `d0+0x10` | 铁证 | mode-to-table §0 |
| `+0x34` | per-channel 已编程 tag | u32 | 未定位 | 上传器去重 | 静态 | hook-abi |
| `+0x64` | **12 区/尾段门控位**（bit1/bit2/bit4） | u32 | `0x604B85AF`（`d3==0` 清低 2 位） | `0x60479960` | 铁证 | hook-abi、tone-chain |
| `+0xBD` | 脏标志（`!=0` 时重排 tag 索引） | u8 | 未定位 | `0x60479960` | 静态 | hook-abi |
| `+0x160` | **覆盖闸门分类字节**（0/1/2） | u8 | `0x60482F89`（分类器 `0x604BDC9E` 作用于 `u16[O+0xC]`） | `0x60483092..9C`（`∈{1,2}` 才继续）、`0x60483847` | 铁证 | chroma-mode-diff §2.2 |
| `+0x164` | `CtxC` 实例本体 | 0x45C+B | `0x6048327A` | 派发器 | 铁证 | ctx-map、本轮反汇编 |
| `+0x614` | 父指针（→ `CtxR+0x04`） | u32 | 未定位 | `0x604837BD` | 铁证(读) | 本轮反汇编 |
| `+0x668` | 3 槽环基址（`+idx*0x1058`） | 3×0x1058 | `0x604831B5` 分配 | 全链 | 铁证 | chroma-consumers |
| `+0x3770` | `CtxR` 本体 | 0x200+ | `0x604837B1..` | 族分发 | 铁证 | 同上 |
| `+0x37A4` | 成片取色度用的记录槽 | u32 | `0x6048302A`（= `*(O+0x393C)`） | `0x6047FD3D` | 铁证 | chroma-consumers |
| `+0x37A8` | 第三个槽（用途未定） | u32 | `0x60483080` | 未定位 | 铁证(写)/未验 | slot1-write-timing |
| `+0x38EC` | **覆盖闸门单元格**（`= *(O+0x3944)+0x44`） | u8 | `0x604830D9/FA` 写入 | `0x604803A5` | 铁证 | chroma-mode-diff §2 |
| `+0x3938` | 槽 0 | u32 | `0x60482FBF..C7` 清 | 分配器比对 | 铁证 | chroma-permode §5.2 |
| `+0x393C` | **slot1 单元格** | u32 | `0x604831E8`、`0x6048302F`、释放 `0x60483209`→0 | `0x604830FD` 等 | 铁证 | chroma-consumers |
| `+0x3940` | `CtxB` 当前记录 | u32 | `0x604830BF..D0` | `0x6048379B` | 铁证 | 同上 |
| `+0x3944` | 旧记录槽（→ `+0x44` 闸门） | u32 | 未定位 | `0x604803A3` | 铁证(读) | 同上 |
| `+0x3948` | 新鲜记录槽 | u32 | `0x604830D0` | `0x60480047` | 铁证 | 同上 |

---

## 2. 同名不同物清单（9 条）

| # | 名字 | 出现过的含义 | 当前最可信结论 | 我倾向哪个 + 为什么 |
|---|---|---|---|---|
| 1 | **`+0x30`** | ① `CtxR+0x30` = 变体位字（`u16`，bit0/bit2 作缓存标签，写者 `0x60483852`）② `CtxC+0x30` = 完整 filter id（`u32`，`0x604B86FA` 与 `0x0101006D…` 比较）③ `O+0x30` = 真机可用的 filter id（B13）④ "HSL 门 `*(ctx+0x30)==0x0101016C`"（`hsl-*`） | ③④ 与 ② 是同一个 32 位键（`0x0101xxxx` 形态）；①是**另一个对象**上的同名偏移 | **倾向 ②③④ 同源、① 不同物**。理由：`0x604B86FA` 用 `mov`（32 位）比较完整键，而 `0x60483856` 用 `movhu`（16 位）写 `CtxR+0x30`；两者指令宽度不同、基址不同（`(56,SP)` vs `(48,a2)`）。B20 真机"`u16(ctx+0x30)` 恒 0"正是把 16 位读用在了 32 位字段上 |
| 2 | **`+0x0E`** | ① `CtxC+0x0E` = 变体/槽位编码（高半=模式族 `0x00/0x30/0x40`，低半=`0/2/3/4`）② `CtxR+0x0E` = 同一变体位的另一份拷贝 ③ **`O+0x0E`** = "变体位"（B13/B14 实测恒 `0x6100`）| ③ 是误读：`O+0x0E` 是 `*(O+0x0C)` 这个 u32 指针的**高半字** | **倾向 ①②；③ 作废**。理由：B13/B14 两轮独立实测 `u16(O+0x0E)` 恒 `0x6100`（= `S` 指针高半），而 `u16(ctx+0x0E)` 才随档位变；`0x604B8049` 的选择器参数也来自 `(14,a2)` 而非 `O+0x0E` |
| 3 | **`+0x3C0`** | ① `CtxC+0x3C0` = tone 缓存条目指针（`+8` = LUT 指针，`+0x1C` = 标签）② `CtxA+0x3C0`？ ③ "六轴门 `0x604B7B0C` / `ctx+0x3C0`"（tone-chain 旧义） | 只有 ① 有据：`0x604B80CF`/`0x604B9EC7` 都用 `mov 0x3c0` + `add a2`，`a2` 就是 `CtxC`/`CtxR` 类对象 | **倾向 ①，且 "六轴门" 是同一字段的旧称**。理由：`0x604B9EC7` 前 `a2 = *(a0+4)`（= `CtxR`），故 `+0x3C0` 也存在于 `CtxR`；两条读点 `0x604B4B25`、`0x604970AA` 走的是同一缓存条目。写者仍未定位 |
| 4 | **`+0x1C`** | ① `CtxC+0x1C` = 记录类型（`u16 0x209`）② `CtxR+0x1C` = 记录类型（`0x304/0x3A4`）③ `CtxB+0x1C` = 变体位标签（`u8`） | ①② 同义（同一字段的两个实例），③ 是**输出对象上的派生标签** | **倾向 ①② 同义、③ 独立**。理由：`0x604AA31D` 读 `ctx+0x1C` 的 `u16` 判断 `==0x209`，再把 `ctx+0x30` 的 bit 写进 `out+0x1C`（`0x604AA32F`）——写的是"从别处派生的 1 字节" |
| 5 | **`+0x0C`** | ① `CtxC+0x0C` = `u16` 模式子标签（`0xF00C/0xF00D/0x0201/0xA200/0xA600/0xF001`）② 某参数对象 `+0x0C` = `u32` 指针 → `CtxA`（`0x604B9EAF mov (12,a0),a0`；`0x604B85AF` 存 `(28,SP)`）③ `CtxB+0x0C` = 恒 0 | ① 在 `CtxC`，② 在"持有 tone 束的那个参数对象" | **倾向 ① 与 ② 是不同基址、互不冲突**。理由：①的写指令是 `movhu d0,(12,a3)`（`a3 = O+0x164`，BLOCK A/B）；②的读指令是 `mov (12,a0),a0`，`a0` 是 `0x604B85AF`/`0x604B9EAF` 的入参（另有 `+4`/`+0x0C` 两个指针）。**但两者是否同一对象未能证明**（见 §5-C1） |
| 6 | **`+0x08`** | ① `CtxC+0x08` = `ucPictureGroup`（key 最高字节）② `CtxB+0x08` = 副曲线（bank2）指针；chroma-consumers 又记成 "zonal 表指针" | ①铁证；②是记录槽，语义两说 | **倾向 ② = bank2 副曲线**。理由：`0x604AA253 call 0x604B9E61` 紧接着 `0x604AA25A mov a0,(8,a2)`，而 `0x604B9E61` 的载荷就是 bank2 选择器（`0x605DEF4E+0x200*k`）；chroma-consumers 的 "zonal" 是沿用旧名 |
| 7 | **`S`** | ① `S = *(O+0x0C)`（hook-abi，tone 表束）② `S = O+0x10`（mode-to-table / chroma-permode §5.1，settings） | 两个不同对象，各自都成立 | **倾向保留两个名字，但改写**：`CtxA` 与 `Settings`。理由：hook-abi 的 `S+0x1230` 与 mode-to-table 的 `S+0x11E` 不可能在同一个 0x14E 字节结构里同时成立（`0x1230 > 0x14E`） |
| 8 | **`O`** | ① `0x6048327A` 的 arg0（大对象，`+0x3940` 环、`+0x3770`、`+0x160`）② 上传器 `0x60479960` 的 a1（`+0x04/+0x08/+0x0C/+0x34/+0x64/+0xBD`） | 两者偏移不冲突，**很可能是同一个大对象的两段** | **倾向同一个 `O`**。理由：`0x6048327A` 的 BLOCK A/B 把 `w[O+4]`、`w[O+8]` 抄进 `CtxC+0/+4`，正是上传器用到的两个指针；且 `+0x64`/`+0xBD` 与 `+0x3940` 都落在同一片 `0x6xxxxxxx` 上下文堆上。**未证**（没有一次 dump 同时读到两段） |
| 9 | **`ctx+0x37D8`** | ① 按 `CtxC` 相对 = `O+0x393C`（slot1 单元格）② 有人按 `CtxB` 相对理解 → 越界 | 只有 ① 成立 | **倾向 ①**。理由：`0x37D8 + 0x164 = 0x393C`，而 `0x393C` 的 imm16 引用全镜像只有 `0x60483005` 一处；`CtxB` 长 `0x1058`，`+0x37D8` 物理上不可能 |

---

## 3. 还不知道的字段（按 offset 排序，"有访问但无语义"）

> JSON 里的 `unknowns` 与这张表一一对应（24 条）。每条有 `namespace`/`offset`/`note`，其中两条不是字段而是范围：`CtxB+0x484` 标 `kind="region"`（整片未归属区），`Settings+0xCA` 标 `kind="legacy"`（旧布局，写者不在本镜像）；其余无 `kind` 键的都是真字段。

| offset（对象） | 有什么访问 | 缺什么 |
|---|---|---|
| `CtxA+0x04` / `+0x08` | `0x60479960` 读它们决定上传分支 | 谁写；`0x00100000`、bit0 的确切含义 |
| `CtxA+0x1434..+0x1458` | 上传器成对读，写进 `dest+0x1400..0x2600` | 10 个指针的 10 个写者全未定位；128 项数据的来源 |
| `CtxA+0x124..+0x1434` 之间 | 无任何读写命中 | 是否真是空洞（还是另有别名） |
| `CtxC+0x00` / `+0x04` | `0x6048340E`/`0x6048359E` 写入（来自 `w[O+4]`/`w[O+8]`） | 语义；为什么消息头要抄两个指针 |
| `CtxC+0x10` | BLOCK A 写 5、BLOCK B 写 0 | 语义（疑"单/双窗"或"预览/拍摄"） |
| `CtxC+0x14..+0x53` | 16×u32 ← `settings+0xA4` | 16 个 u32 的含义 |
| `CtxC+0x3FC` | `0x604B6ACD` 当矩阵源读 | 谁写这 12 B；`encode` 规则 |
| `CtxC+0x3C0` | 6 处读 | **写者全镜像未定位**（最重要） |
| `CtxC+0x3C4..+0x3CB` | BLOCK B 写 4×half ← `settings+228` | 语义；与 `CtxA+0x3C4` 掩码是什么关系 |
| `CtxC+0x242/0x245/0x246` | 矩阵入口 B 读 | 写者；三字节各自的含义 |
| `CtxC+0x42E` | `0x604B88C6`/`0x604B9494` 读 | 语义 |
| `CtxC+0x42F` | 5 处读（含色度 `==2`） | 写者；为什么 3D 类型会出现 `{1,2,3}` |
| `CtxC+0x430` | 6 处读 | 写者；`ucMCType` 只是推理命名 |
| `CtxC+0x436` | 4 处读（`0x0101` 拒绝 / `0x101` 走 g20） | 写者；两个值的来源 |
| `CtxB+0x18`/`+0x1A` | `0x604B8B8E` 输出 | 第二派发器的两个输出分别是什么表 |
| `CtxB+0x2A4` 起的 6×4B | `0x604B922D` 写 | 6 条记录的字段布局 |
| `CtxB+0x484..+0x1057` | 无 | 108 字节 × 记录，整片未归属（疑历史/预留） |
| `CtxR+0x08/0x0A/0x0C` | 写常量 `0x50/0x3C/0xC0` | 三个常量的语义（疑尺寸/档位/阈值） |
| `CtxR+0x12` 的 7×u16 | `0x604837F2` 循环搬入 | 7 个 u16 全部无语义（最重要） |
| `CtxR+0x20/0x22/0x24/0x28/0x2C/0x2D` | 逐个搬入 | 六个字段语义全空 |
| `CtxR+0xE8` | 出口链第二轴表 | 是否真被 JPEG 色度读 |
| `Settings+0x126`、`+0x134..+0x13C`、`+0x140..+0x14D` | 都被整块搬进 `CtxC`/`CtxR` | 谁写这些 settings 字段（迁移只搬旧布局） |
| `Settings+0xCA`（旧布局） | 迁移读出 | 出厂参数区里的写者不在本镜像 |
| `O+0x34` / `O+0x37A8` | 一处读/一处写 | 语义 |

---

## 4. 怎么用（3 个真实查询示例）

**Q1：`+0x30` 在不同结构体里分别是什么？**
```bash
python - <<'EOF'
import json
d = json.load(open('tools/ctx_fields.json', encoding='utf-8'))
for ns, v in d.items():
    if not isinstance(v, dict) or 'fields' not in v: continue
    for f in v['fields']:
        if f['offset'] == '0x30':
            print(ns, f['offset'], f['name_zh'], f['evidence'], sep='\t')
EOF
# → CtxC  0x30  filter id / 档位键       铁证
# → CtxR  0x30  变体位字 variant bits    铁证
```

**Q2：已知一条写指令 `0x60483856`，反查它写的是哪个字段？**
```bash
python - <<'EOF'
import json
d = json.load(open('tools/ctx_fields.json', encoding='utf-8'))
for ns, v in d.items():
    if not isinstance(v, dict) or 'fields' not in v: continue
    for f in v['fields']:
        if '0x60483856' in f.get('writers', []):
            print(ns, f['offset'], f['name_zh'], '<-', ','.join(f['sources']), sep='\t')
EOF
# → CtxR  0x30  变体位字 variant bits  <-  semantics-holes,disasm-2026-11-21
```

**Q3：哪些字段"有读点但没有写者"（下一步该去定位写者的清单）？**
```bash
python - <<'EOF'
import json
d = json.load(open('tools/ctx_fields.json', encoding='utf-8'))
rows = [(ns, f["offset"], f["name_zh"], ",".join(f["readers"]))
        for ns, v in d.items() if isinstance(v, dict) and 'fields' in v
        for f in v['fields'] if not f['writers'] or '未定位' in f['writers']]
for r in sorted(rows): print(*r, sep="\t")
print('共', len(rows), '条')
EOF
# → CtxA 3、CtxB 0、CtxC 8、CtxR 1、Settings 9、O 7，共 28 条
```

> 本机没有 `jq`（`jq: command not found`），所以上面三条是 **已实测通过** 的 python 等价写法（`tools/ctx_fields.json` 是纯 JSON，不需要额外依赖）。
> 有 `jq` 的环境可以用同义过滤，例如 Q1：`jq -r 'to_entries[] | select(.value|type=="object") | select(.value.fields) | .key as $ns | .value.fields[] | select(.offset=="0x30") | "\($ns)\t\(.offset)\t\(.name_zh)\t\(.evidence)"' tools/ctx_fields.json`（**未在本机实测**，因为无 jq）。
> 三个示例同时以 `queries` 数组存在 JSON 里，键名 `q1`/`q2`/`q3`。

---

## 5. 文档之间的冲突（不自行裁决，列出来 + 倾向）

| # | 冲突 | 双方说法 | 我倾向 + 为什么 |
|---|---|---|---|
| C1 | 派发 ctx 到底是 `*(O+0x04)` 还是 `*(O+0x0C)` 还是 `O+0x164` | hook-abi/B24：`ctx=*(O+0x04)`；PITFALLS #8 / chroma-permode §5.2：`ctx=*(O+0x0C)`；ctx-map/chroma-consumers：`ctx=O+0x164` | **倾向 `O+0x164`**（实例），`*(O+0x04)` 是它的库存取法。理由：`0x6048379A mov a3,a0` 紧接 `0x6048379B call 0x604AA228`，`a3` 在 BLOCK B 被设为 `O+0x164`；`0x604B8098` 的 `a2` 又直接等于该 `a0`。B24c/d/e 三轮真机全落空，正好否证 `*(O+4)` 说法。**但**`0x604B85C9` 第二个调用点传的是 `*(arg+4)`，所以"两个调用点的入参不是同一个对象"仍是可能 —— 这是本文最需要一次真机 dump 解决的点 |
| C2 | `+0x30` 的写者是不是 `0x6048327A` | semantics-holes §3：是，`ctx+0x30 ← src+0x142` | **倾向"写的是 `CtxR+0x30`，不是 `CtxC+0x30`"**。理由：该 store 的基址寄存器 `a2` 在同一段里被 `add 0x3770` 偏移过（`0x604837B6`），`a2` 明确是 `O+0x3770`。修正语义不变（变体位）、归属改 `CtxR` |
| C3 | `0x604B9E61` 是否写 `+0x1230` | hook-abi:179 说是；tone-chain:174 说它只返回指针，写者是 `0x604B9EBF` | **倾向 tone-chain**。理由：`0x604B9E61` 的出口是 `ret [d2,a2,a3]`（返回值），`+0x1230` 的三条 `mov ...,(4656,aX)` 分别在 `0x604B9ED6/9EFF/9F4E`，都在调用者一侧 |
| C4 | 色度记录 `+0x1D` 那块 100 B 的写者 | chroma-consumers：`0x604AA314..31D` 写新鲜记录；chroma-mode-diff：`0x604803B5..BD` 是"唯一一处整块回灌" | **两者都对，写的是两份不同记录**：前者写 `*(O+0x3940)`，后者写 `slot1→新鲜记录`。§2 里 `0x604803A5` 明确从 `O+0x3944` 取基址 |
| C5 | `CtxA+0x3C4` 与 `CtxC+0x3C4` | hook-abi：`S+0x3C4` 是尾段掩码（`u32`）；ctx-map：BLOCK B 写 `+0x3C4..+0x3CB` 四个 `u16` | **倾向两个都有**（不同对象同名偏移）。理由：BLOCK B 的写指令是 `movhu`，hook-abi 的读是 `mov`/非 0 判断，且 `0x604B934F` 那三处写 0 的"关闭路径"发生在别处。**但**没有一次 dump 同时读过两者，留待验证 |
| C6 | 族 `+0x40E` 是"族"还是"第二张 512 项表选择子" | chroma-permode §5.1：族；hook-abi：第二张表选择子 | **倾向"族"**，`0x604B4CC1` 用它选色度兜底段、`0x604B9E2D` 用它选 table2 ⇒ 一个字段被两条链当"类别"用。hook-abi 的命名是它那一链的局部视角 |
| C7 | `CtxB+0x08` 是 bank2 副曲线还是 zonal 表 | semantics-holes §4：bank2；chroma-consumers：zonal 表指针 | **倾向 bank2**，见 §2-6 |

---

## 6. 覆盖度与来源

- 字段数：**106**（`CtxA` 13 / `CtxB` 14 / `CtxC` 26 / `CtxR` 21 / `Settings` 12 / `O` 槽 20）。**MD 的 106 行表格与 JSON 的 106 条字段一一对应**（`Settings` 的 `+0x122/0x124/0x125`、`CtxR` 的 `+0x20/0x22/0x24`、`CtxA` 的 10 个尾段指针在两边都各自算一条）。`O` 槽计入总数但标注"非结构体字段"，用 `jq` 汇总时请按 `offset_translation` 换算，别和 `CtxB` 的同名 offset 混表。
- 证据分布（按 JSON 的 `evidence` 单值统计）：**铁证 70 / 静态 24 / 推理 0 / 未验 12**。表里出现的 "铁证(读)/未验(写)" 这类双标在 JSON 里只写主等级，副等级进 `note`（如 `CtxC+0x3C0`、`CtxC+0x42F`、`CtxC+0x430`）——所以"按表目测"会比 JSON 的 `未验` 多几条，差异是口径不是数据。
- 另有 `conflicts` 9 条（= §2 的 9 条同名不同物）、`unknowns` 24 条（= §3）、`queries` 3 条（= §4）。§5 的 **7 条文档级冲突**没有进 JSON：那是"两份文档说法不一致 + 我倾向哪边"，属于人工裁决记录，机器可读版只保留裁决后的单值（`evidence` + `note` 里注明另一种说法）。
- 已读来源：`docs/map/{tone-dirs, open-channels, semantics-holes, chroma-consumers, chroma-mode-diff, mode-to-table, exif-write, dead-zones, CHAIN-ATLAS-2026-11-17, tone-chain, chroma-permode, slot1-write-timing}.md`、`docs/analysis/{n-key-source, tone-second-stage}.md`、`docs/{hook-abi, ctx-map, ctx-copymap, AGENT-BRIEF-PITFALLS, EVIDENCE-RULES, READING-NOTES-S5}.md`、`docs/firmware/beta/{B24-modeprobe, B24c-modeprobe}.md`、`docs/firmware/failures/README.md`。
- 本轮新增反汇编复核（只读）：`0x604837B1..0x6048385B`（`CtxR` 填充）、`0x604B80CA..0x604B8107`（缓存短路）、`0x604B86FA..`（`+0x30` 的 32 位比较）、`0x604AA228..0x604AA2A0`（派发调用与 key 清零）、`0x604B9EAF..0x604B9F60`（tone 指针写者）。
- `exif-write.md` / `dead-zones.md` 通读后**没有新增 ctx 字段**：前者讲 `X=0x618943FC` 与 `UserComment 0x61894C88`（EXIF 侧），后者全是落点地址；已在 §3 的 "EXIF 侧" 之外未引用，特此说明避免"未读"误解。
- 不覆盖：ISP 寄存器块（`0x9E00xxxx`，见 `isp-cmd-regs.md`）、tone 目录内容表（`0x60600920`，见 `tone-dirs.md`）、EXIF 工作对象 `X`。

---

## 补充（2026-11-22 00:15）：CtxA 的 tone 指针链已解

| offset | 名字 | 语义 | 证据 |
| :-- | :-- | :-- | :-- |
| `CtxA+0x1230` | `tone_ptr` | 当前 tone 表指针；无记录时 = `0x605D8144`（恒等斜坡 `4*i`） | 铁证 `0x604B9EAF..0x604B9EBC` |
| `CtxC+0x3C0` | `color_record` | 色彩记录指针；**为空则整档无曲线** | 铁证 `0x604B9EC7..0x604B9ED1` |
| `记录+0x08` | `record_tone` | 记录里真正的 tone 表指针 | 铁证 `0x604B9ED3` |
| `CtxA+0x1234` | `tone_shadow` | 512 B 影子副本；与 `+0x1230` 不等时**逐项拷入**，之后用副本 | 铁证 `0x604B9F21..0x604B9F41` |

操作含义：想让某档换曲线，改 `CtxA+0x1230` **不够**——下一次 `0x604B9F21` 会把它拷进 `+0x1234`；真正被消费的是 `+0x1234`（至少在这个函数的下游）。
