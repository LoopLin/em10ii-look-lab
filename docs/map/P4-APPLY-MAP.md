# P4-APPLY-MAP — T0b-Apply：当前 look 的读取点与三张目标表

| 项 | 值 |
|---|---|
| 任务 | t58（钉死「当前 look → LOOKS 槽」读取点 + 三张目标表地址） |
| 日期 | 2026-11-23 |
| 范围 | 只读静态分析 + 设计；**未构建、未刷机、未写卡、未改 `stock/`、未改任何 `build/*.BIN`** |
| 上游 | `docs/map/P4T0-WRITERS.md`（APP1 钩点写者普查）、`docs/map/P4-LOOKS-HOOK.md`（钩点审计）、`docs/map/P4-T0BL-DESIGN.md`（T0b-L 契约）、`docs/map/P4.1-MEMORY-MAP.md`（零区分区）、`docs/map/P4-LOOKS-FORMAT.md`（槽格式） |
| 下游 | T0b-Apply（把槽 640 B 分块读进 RAM 并提交 chroma→matrix→tone） |

**证据分级**（本仓库口径）：**[真机]** 已在相机上验证 · **[模拟]** libsim/om-emu · **[静态]** 反汇编或字节直读（本文每条都带 PC 与原始字节）· **[推理]** 有旁证未跑通 · **设计** 本文约定 · **[未证]** 还没有证据。

基线：`analysis/00_0100_40300020.decoded.bin`（= `stock/OLY_E_120_1400_0000_0000.BIN` 的 payload，`RAM = 0x60021020 + payload_index`）。
反汇编口径：`tools/mn10300_dis.py` 的 `Decoder.disasm(data, addr-BASE, nbytes, BASE)`。

---

## 0. 一页结论

| # | 结论 | 证据 |
| :-: | :-- | :-- |
| 1 | APP1 钩点 `0x604F8F4E` 的 `a0=R` 是 **EXIF 装配工作区**，不是相机 ctx：四个宿主函数里**没有任何一条把 R 的字段当指针加载**的指令（`mov (disp,aX),aY` 命中 0），`0x604F8F4E` 体内对 `X+0x894..0x908`（UserComment 文本区）的访问也是 **0**。⇒ **钩点现场读不到 k / colorTone / `CtxC+0x424`**。 | [静态] §2 |
| 2 | 能读到的是**全局 RAM**：`0x605DED70`（4 B，RELEASE_v1 里由 SD 桩每帧写完整 32 位 mode key）、`0xa1c18024/25/2c/30`（按键矩阵，电平）。⇒ 读当前 look 必须走 **stash** 或**显式选择**，不能走 ctx。 | [静态] §2.3、§2.4 |
| 3 | 三条可选读法：**S0 显式**（卡上 `SELECT.TXT` + 槽表，零新钩，v1 推荐）；**S1 stash key**（读 `0x605DED70`，RELEASE_v1 已存在，无需新钩）；**S2 stash 表指针**（需在 `0x604B9E6D` 加 5 B 钩，纯 stock 基线才需要）。 | [静态] §2.5 |
| 4 | tone 四表：`0x605DAF44`(V) / `0x605DB144`(N) / `0x605DB344`(M) / `0x605DB544`(P)，各 512 B。stock 里由 tone 目录 `0x60600920` 的 **g11/g12/g13** 直接引用（每张表 4 处 imm32），N 另有一条兜底补丁 `0x604B9D1A`。 | [静态] §3.1 |
| 5 | 矩阵四块：`0x605DEEE0/F2/04/16`，各 18 B（`0x12` 步长，连续 72 B）。**stock 里 0 处 imm32 引用、不进标准链**；只有 B54/B59 的 MX 桩（钩 `0x604B6AD6`，指针表 `0x605DEE3C`）能让它们进链。stock 自己的矩阵是 `0x605ECECA` 起 8×18 B，选择器 `0x604B6A95`，索引 `ctx+0x429`，标准档该字节恒 0 ⇒ 返回 NULL。 | [静态] §3.2 |
| 6 | 色度四块：`0x605DEB44/A8/C0C/C70`，各 100 B（`0x64` 步长，连续 400 B）。它们**写在 ART tone 槽 52 的 512 B 里**（stock 该处是 ART `0xB03` 的 tone 表），指针表 `0x605DEDE4`（B63/B67/B68 构建时写入，SU 桩按 k 取值）；**写这套会牺牲 ART `0xB03`**。 | [静态] §3.3 |
| 7 | `look_id ↔ k` 有三套同名不同义的 k（色度池 k、tone 池 k、P40b look k）。项目契约 **V=1 / N=0 / M=3 / P=4** 是 P40b 真机口径；固件侧 **N 走的是 k=2 的 `0x605DB144`**（`0x604B9D1A` 补丁 + `0x605E9CCC=02`）。⇒ 代码里不要用裸 `k` 做索引，用 **mode key（u32）** 或**表地址**做主键。 | [静态]+[真机 P40b] §4 |
| 8 | 判定不出 look 时的唯一合法动作：**不 apply、一张表都不改**，EXIF 记 `A=0 L=0`；**不允许**"默认回落 V"或"按 k=0 猜"。 | 设计 §4.4 |

---

## 1. 三套 k 与 look key（先把名字钉死）

| 名字 | 取值域 | 载体 | 谁在用 | 证据 |
| :-- | :-- | :-- | :-- | :-- |
| **chroma 池 k** | 0..64 | `0x605D4829 + k*0x64`（65×100 B） | 色度选择器 `0x604B4B24`；生产路径被硬写成 id=2 ⇒ **恒 k0** | [静态] `chroma-permode.md` §1.4、`0x604AA276 80 02` |
| **tone 池 k** | 0..43 | `0x605D8344 + k*0x200`（64×512 B） | tone 目录 `0x60600920` 的 dword；本文四张 = k22..k25 | [静态] `tone-chain.md` §2.1 |
| **P40b look k** | 1..4 | 无（是桩里的分支号） | SD/SU 桩：`k=((key>>24)&3)*8+(key&7)`，只有 k∈1..4 才换表 | [真机] `NOW.md`、`PACKAGES.md` #29 |

**look key**（本文主键）：相机每帧从 `obj+0x8..0xB` 组出的 32 位 mode key，组装点在 `0x604B8107..0x604B811B`：

```
604B8107  95 08            mov 0x8,a1
604B8109  F1 79            add a2,a1          ; a1 = obj+8
604B810B  F0 45            movbu (a1),d1
604B810D  F8 41 01         movbu (1,a1),d0
604B8110  F8 69 02         movhu (2,a1),d2    ; d2 = u16[obj+0x0A]
604B8113  F8 C1 18         asl 0x18,d1
604B8116  F8 C0 10         asl 0x10,d0
604B8119  F2 11            or DmDn
604B811B  F2 19            or DmDn            ; d1 = key（完整 32 位）
604B811D  86               mov d1,d2
604B811E  FC CA 66 00 01 01  cmp 0x1010066,d2   ; 范围检查（低于 → jmp 0x604B8320）
```

⇒ **key 的物理来源就是 `*(obj+8)` 四字节**，与色度选择器 `/docs/map/chroma-permode.md` 的 id 是同一个字段。

实测的 key → 色度块（`0x604B4B24` 单跑，见 `chroma-permode.md` §1.3）：

| key（u32） | 返回块 | chroma 池 k |
| :-- | :-- | :-: |
| `0x01010065` | `0x605D488D` | 1 |
| `0x01010064` | `0x605D48F1` | 2 |
| `0x01010066` | `0x605D4955` | 3 |
| `0x01020064` | `0x605D49B9` | 4 |

**这张表是本文 §4 映射的骨架**：四个标准档的 key 是 `0x01010065 / 0x01010064 / 0x01010066 / 0x01020064`（顺序对应的档名仍是项目口径，见 §4.1 的诚实标注）。

---

## 2. ① APP1 钩点能不能读当前 look

### 2.1 钩点现场（字节级）

钩点 `0x604F8F4E`（8 B）：`43 1C F1 D0 FA C0 BC 00`；恢复点 `0x604F8F56`。五个调用点见 `P4T0-WRITERS.md` §3（`0x604ED7C0` / `0x604ED847` / `0x604F0D96` / `0x604F8DF8` / `0x604FD5C4`），全部指向函数入口。

入口前 0x30 字节（已逐字节核对）：

```
604F8F4E  43 1C            mov a0,(28,SP)        ; R = a0
604F8F50  F1 D0            mov a0,d0
604F8F52  FA C0 BC 00      add 0xbc,d0           ; d0 = R+0xBC（R 字段里存着 X 的指针）
604F8F56  42 20            mov d0,(32,SP)
604F8F58  F1 E0            mov d0,a0
604F8F5A  70               mov (a0),d0           ; d0 = X
604F8F5B  04               clr d1
604F8F5C  42 0C            mov d0,(12,SP)        ; [SP+12] = X
604F8F5E  5C 1C            mov (28,SP),a0        ; a0 = R
604F8F60  FA 00 08 01      mov (264,a0),d0       ; d0 = R+0x108 = dest（每张输出游标）
604F8F64  42 24            mov d0,(36,SP)
604F8F66  5C 0C            mov (12,SP),a0        ; a0 = X
604F8F68  FA 60 1A 48      movhu (18458,a0),d0   ; X+0x481A
```

`R` 的已知字段（四宿主 + 装配器里出现过）：

| 偏移 | 宽度 | 用途 | 首次出现的 PC |
| :-- | :-: | :-- | :-- |
| `+0x0E` | u16 | 参与 EXIF 标签值（与 `+0x44` 一起 OR 成 `0x31010xxx`） | `0x604ED5ED 29 0E add 0xe,d1` |
| `+0x44` | u16 | `or 0x31010000` 的底值 | `0x604ED5EA F8 60 44 movhu (68,a0),d0` |
| `+0x4C` | u16 | 判 0（决定是否写 `+0xCC`） | `0x604F2667 F8 63 4C movhu (76,a3),d0` |
| `+0xB8` | ptr | 被当指针解引用一次 | `0x604F2672 FA D3 B8 00 add 0xb8,a3` / `0x604F2676 F0 03 mov (a3),a0` |
| `+0xBC` | ptr | **X**（EXIF 块基址） | `0x604ED5DB FA 00 BC 00 mov (188,a0),d0` |
| `+0xCC` | u16 | 判 0 | `0x604F265F FA 63 CC 00 movhu (204,a3),d0` |
| `+0xEC` | u32 | 写 | `0x604ED8A2 FA 10 EC 00 mov d0,(236,a0)` |
| `+0xF0` | u32 | 写 | `0x604ED8A9 FA 3C F0 00 mov a3,(240,a0)` |
| `+0x108` | u32 | **dest**（APP1 输出游标） | `0x604F8F60`、`0x604ED819 FA 18 08 01 mov d2,(264,a0)` |
| `+0x10C` | u32 | 写 | `0x604ED82E FA 00 0C 01 mov (268,a0),d0` |
| `+0x110` | u16 | 写 7 | `0x604ED89A FA 70 10 01 movhu d0,(272,a0)` |

### 2.2 证否一：R 里没有到 ctx 的指针

对四个宿主函数（`0x604ED5D9` 0x2D7、`0x604F0D23` 0x93、`0x604F8D3D` 0x16C、`0x604FD552` 0xED，共 1,475 B / 559 条指令）做全量筛选：

- 形如 `mov (disp,aX),aY` / `mov (aX),aY` 的**指针加载 = 0 条**；
- 形如 `mov 0x6xxxxxxx,aX` 的**全局地址加载 = 2 条**，都是字符串表：`0x604ED647 FC DC D4 08 61 60 mov 0x606108d4,a0`、`0x604F0D72 FC DC AC 17 61 60 mov 0x606117ac,a0`；
- 其余全是 `d0..d3` 目的地的数据读写。

⇒ R 是一个**纯数据 + 三个指针字段（`+0xB8/+0xBC/+0x108`）**的 EXIF 装配工作区；`+0xBC` 指向 EXIF 块、`+0x108` 指向本次输出、`+0xB8` 目标未定位，三者都不是相机 ctx。

### 2.3 证否二：装配器体内不碰文本区

`0x604F8F4E` 函数体（0x4CA）里对 X 的写只有一处：`0x604F8F96 FA D0 84 08 add 0x884,a0` 之后的 `F0 50` / `F8 50 01/02/03`（写 `X+0x884..0x887` 字符集头）。对 `X+0x894..0x908`（UserComment 117 B，T0 记录写在这里）的**位移引用 = 0**（`P4T0-WRITERS.md` §4 已复核）。

⇒ 钩点既读不到 ctx，也没有"当前 look"的副本可捡。

### 2.4 证否三：ctx 没有全局指针

`CtxC = O+0x164`、`CtxR = O+0x3770`、`CtxA = *(O+0x0C)`、`Settings = *(O+0x10)`，全部由帧作业 `O` 派生；`O` 是每次作业 `malloc 0x3950`（`0x60482F14`）拿到的堆块，**镜像里没有指向 `O` 的全局变量**，APP1 模块（`0x604Fxxxx`）也对 `0x6048xxxx` 的帧作业零引用。

### 2.5 三条可选读法

| 方案 | 读什么 | 需要什么 | 字节/证据 | 代价 |
| :-- | :-- | :-- | :-- | :-- |
| **S0 显式**（v1 推荐） | 卡上 `SELECT.TXT` + `LOOKS*.BIN` 槽表；`L=` 记录实际槽号 | 无（T0b-L 已有） | 设计；`P4-T0BL-DESIGN.md` §0-6 | 不跟随转盘；换 look 要改卡文件 |
| **S1 stash key** | `0x605DED70` 的 4 B | RELEASE_v1 的 SD 桩（`0x604B811D` → `0x605DED44`）每帧写 | [静态] `.tmp/b90.patch:2`、`tools/build_b63.py:70 STASH=0x605DED70`；读取指令 `mov 0x605ded70,d0`（6 B，就近桩内） | 依赖基线已带 SD 桩；纯 stock 基线**没有**这个 stash |
| **S2 stash 表指针** | 帧内选中的 tone 表地址 | 需在 `0x604B9E6D` 加 5 B 钩（纯 stock 基线才需要） | [静态] `0x604B9E61 47 04 mov a1,(4,SP)` … `0x604B9E6C 93 mov a0,a3`（a3=表指针）；钩 `DC disp32` 覆盖 `0x604B9E6D BF 00 cmp 0x0,a3`（2 B）+ 3 B 填充 | 每帧一次；桩需 3 条指令（cmp + 存 + 回跳） |

**S1 的完整字节链**（RELEASE_v1 基线）：

1. SD 桩每帧执行：`mov d1,d2`（重放 `0x604B811D 86`）→ 把 key 写 `0x605DED70` → 跳回 `0x604B8124`；
2. APP1 钩点的桩读 `0x605DED70`（`FC D0 70 ED 5D 60 mov 0x605ded70,d0`，6 B）；
3. 用 `d0` 与四张表地址/四个 key 比对（本文 §4.2），决定槽号。

**S2 的完整字节链**（纯 stock 基线）：

1. 帧内目录解析函数 `0x604B986B` 返回表指针到 `a0`，`0x604B9E6C 93 mov a0,a3` 把它固定到 `a3`；
2. 在 `0x604B9E6D` 打 5 B 钩 → 桩执行 `cmp 0x0,a3`、`mov a3,(stash)`、`jmp 0x604B9E6F`（回到 `bne` 那条继续原逻辑）；
3. APP1 钩点读 stash，与 §3 的四个表地址做**指针同一性**比对（比 k 更稳，见 §4.3）。

> 两条 stash 都要求"每帧写、照片时读"——与项目既有做法一致（SU/MX 桩本来就是逐帧）。**禁止**把 stash 写在 ctx 里（ctx 在 APP1 不可达）。

---

## 3. ② 三张目标表：逐地址核对

### 3.1 tone（四张 512 B）

| 档 | 地址 | 大小 | stock 内容（i=46 / 128 / 255） | 引用（imm32） | 写者 |
| :-: | :-- | :-: | :-- | :-- | :-- |
| V | `0x605DAF44` | 512 | 768 / 945 / 1023（单调） | 4 处，全在目录 g11：`0x60600A80/88/90/98` | stock 无；RELEASE 由 `build_release.py` 从 L55 覆盖 |
| N | `0x605DB144` | 512 | 776 / 966 / 1023 | 4 处，g12：`0x60600AA0/A8/B0/B8` + **兜底补丁 `0x604B9D1A`** | 同上 |
| M | `0x605DB344` | 512 | 641 / 855 / 954 | 4 处，g13：`0x60600AC0/C8/D0/D8` | 同上 |
| P | `0x605DB544` | 512 | 885 / 994 / 1023 | 4 处，g11 替代位：`0x60600A84/8C/94/9C` | 同上 |

- **目录结构**：`0x60600920` 起 21 组 × 8 dword（组步 `0x20`、槽步 8、`+0` 基准 / `+4` 替代）。g11 基准 = k22（V）、g11 替代 = k25（P）；g12 基准 = k23（N）、替代 = k26；g13 基准 = k24（M）、替代 = k27。[静态：本次逐组 dump]
- **N 的额外通路**：`0x604B9D18 FC DC 4E F3 5D 60 mov 0x605df34e,a0` 的立即数低两字节被 RELEASE 补丁改成 `0x604B9D1A 44 B1` ⇒ 地址变成 `0x605DB144`（N）。配合 `0x605E9CCC=02`（N 槽的族字节）与 `0x604B9F1F=C8→CA`（弯曲门）。[静态] `tools/build_release.py:26-27`
- **SU 指针对称四路**：`0x605DEDD4` 起 4×u32（stock 内容是数据 `0x011b/0x0120…`，**B54/B59 才写入 `[0x605DAF44,0x605DB144,0x605DB344,0x605DB544]`**）。桩按 `k-1` 索引。[静态] `tools/build_b54.py:67-68,278`

### 3.2 matrix（四块 18 B）

| 档 | 地址 | 大小 | stock 引用 | 进链方式 |
| :-: | :-- | :-: | :-: | :-- |
| V | `0x605DEEE0` | 18 | **0 处 imm32** | B54/B59 MX 桩：钩 `0x604B6AD6`（原 `CD BF FF 00 00 call 0x604b6a95`）+ 指针表 `0x605DEE3C` |
| N | `0x605DEEF2` | 18 | 0 | 同上（表项按 `k-1`） |
| M | `0x605DEF04` | 18 | 0 | 同上 |
| P | `0x605DEF16` | 18 | 0 | 同上 |

- 四块**连续**（`0xF2-0xE0 = 0x04-0xF2 = 0x16-0x04 = 0x12` = 18 B），整块 72 B，上界 `0x605DEF28`（< `0x605DEF44`）。[静态]
- `0x605DEE3C` 在 stock 里是**数据**（`0c 02 10 02 14 02 18 02 …`），不是指针；B54/B59 的桩把它重写成 `[0x605DEEE0, 0x605DEEF2, 0x605DEF04, 0x605DEF16]`。[静态] `tools/build_b54.py:279`
- **stock 自己的矩阵**：`0x605ECECA/CEDC/CEEE/CF00`（m0..m3，8×18 B 到 `0x605ECF48`），选择器 `0x604B6A95`（`cmp 1..4` → 四个地址，其余 `a0=0`），索引 `ctx+0x429`；标准档该字节恒 0 ⇒ 返回 NULL ⇒ **标准四档根本不读矩阵**。[静态] `art-tone-matrix.md` §0-7
- ⇒ 结论：`0x605DEEE0..` 四块是**我们自己的数据区**，不是 stock 活表；T0b-Apply 写它们之前必须确认 MX 桩已装（否则写了也没人读）。

### 3.3 chroma（四块 100 B）

| 档 | 地址 | 大小 | stock 该处内容 | 指针表 |
| :-: | :-- | :-: | :-- | :-- |
| V | `0x605DEB44` | 100 | ART tone 槽 52 的 `0xB03` 表（`256×u16`） | `0x605DEDE4`（4×u32，B63/B67/B68 写） |
| N | `0x605DEBA8` | 100 | 同上（槽 52 内偏移 +0x64） | 同上 |
| M | `0x605DEC0C` | 100 | 同上（+0xC8） | 同上 |
| P | `0x605DEC70` | 100 | 同上（+0x12C） | 同上 |

- 块内序（与 `chroma-permode.md` §1.4 一致）：`+0x00 Cb x[16] / +0x10 Cb y[16] / +0x20 Cb z[17] / +0x31 pad / +0x32 Cr x[16] / +0x42 Cr y[16] / +0x52 Cr z[17] / +0x63 pad`，共 100 B。
- **代价**：槽 52 是 ART `0xB03` 的 tone 表（`0x604B8B30 FC DF 44 EB 5D 60 mov 0x605deb44,a3` 在第二派发器里用），写四块色度 = 覆盖它 ⇒ ART `0xB03` 曲线异常（`HANDOFF-S6.md:60` 已记"不要在 `0x605DEB44` 上继续做实验"）。[静态 + 真机记录]
- **selector 桩**：`0x604B4CAD`（原 7 B）→ `0x605DED1C`；块选择走 `0x605DEDE4`。RELEASE_v1 的 `.tmp/b90.patch:5` 有这条。[静态]
- ⚠️ stock 的 chroma 池（`0x605D4829 + k*0x64`）与这四块**不是同一套**：池是 stock 65 块，四块是 B63 起的"每档独立块"，两者只在"生产路径恒 k0"这点上会碰面（`0x604AA276 80 02 mov 0x2,d0` 硬写 id=2）。

### 3.4 活性小结（写表前必须成立的前提）

| 表 | stock 是否被读 | RELEASE_v1 是否被读 | 写它的前提 |
| :-- | :-: | :-: | :-- |
| tone 四张 | 是（目录 g11/g12/g13；但标准档要走到 g11/12/13 的 key 才选中） | 是（SU 桩 + 目录） | 无（目录常驻） |
| 矩阵四块 | **否**（0 引用） | 是（MX 桩） | MX 桩必须已装 |
| 色度四块 | **否**（该处是 tone 0xB03） | 是（SU 桩 + selector 桩） | SU/selector 桩必须已装 |

---

## 4. ③ look_id ↔ k 映射与回退

### 4.1 项目契约（不是静态结论）

| 档 | 项目 k | 槽（T0b-L 契约） | 证据 |
| :-: | :-: | :-: | :-- |
| V（Vivid） | 1 | 1 | [真机] P40b：V k=1；`P4-T0BL-DESIGN.md` §0-6 |
| N（Natural） | 0 | 2 | [真机] P40b：N k=0（官方 k=2 不再追） |
| M（Muted） | 3 | 3 | [真机] P40b |
| P（Portrait） | 4 | 4 | [真机] P40b |

> 这张表是**项目约定 + 真机观察**，不是从固件静态推出来的；档名与 mode key 的绑定关系仍属 [推理]。

### 4.2 固件侧真实映射（本文实测骨架）

| mode key | 固件里命中的表 | 建议槽 | 证据 |
| :-- | :-- | :-: | :-- |
| `0x01010065` | chroma k1（`0x605D488D`）；tone 落 k22 当且仅当目录选 g11 基准 | 1（V） | [静态] `chroma-permode.md` §1.3 |
| `0x01010064` | chroma k2（`0x605D48F1`）；N 表 `0x605DB144` 另经 `0x604B9D1A` 补丁进兜底路径 [静态·补丁意图] | 2（N） | [静态] `build_release.py:26` |
| `0x01010066` | chroma k3（`0x605D4955`）；tone 落 k24 当且仅当 g13 | 3（M） | [静态] 同上 |
| `0x01020064` | chroma k4（`0x605D49B9`） | 4（P） | [静态] 同上 |

**为什么不用裸 k 索引**：同一份固件里三个 `k` 同时存在（§1），且 `0x01010064` 在色度侧是 k2、在 P40b 侧是 k0、在 tone 侧是 `0x605DB144`——三者没有一个共同编号。⇒ **loader 内部只认 mode key（u32）或表地址**，把 `k` 只用于 EXIF 展示。

### 4.3 三种"判不出"的情形与处理

| 情形 | 判据 | 处理 |
| :-- | :-- | :-- |
| 基线不带 stash（纯 stock） | `0x605DED70` 内容 == 该地址 stock 原值（`0x00150010`）或未初始化 | 不做 S1；退到 S0（显式 `SELECT.TXT`） |
| key 不在四个标准档里（ART 档、`0x0101006D` 一族、越界） | key 不在 §4.2 表内 | **不 apply**；EXIF `A=0 L=0 K=0` |
| S2 的指针不等于四张表地址（例如 `ctx+0x1234` 副本，见 `0x604B9EF4` 的 `mov 0x1234,a1`） | `stash ∉ {四张 tone 地址}` | 同上；**不得**按"最接近"猜 |

### 4.4 回退不变量

1. 判不出 look ⇒ 一张表都不写（不是"写默认 V"）。
2. 写表失败（fread/CRC/长度）⇒ 已写部分要能说明；推荐顺序仍是 chroma→matrix→tone（`P4-LOOKS-FORMAT.md` §4.2），保证不会出现"新 tone + 旧矩阵"。
3. 任何情况下不写 `ctx+0x1230`（会污染全档、重启才恢复；`docs/AGENT-BRIEF-PITFALLS.md:77`）。

---

## 5. T0b-Apply 契约（伪代码级，不构建）

```
on APP1 hook (0x604F8F4E → stub at 0x605F2610):
  slot = 0
  if SELECT.TXT readable and valid:      # S0
      family = F; slot = slot_of(family, key_or_explicit)
  else if stash_ok(0x605DED70):          # S1
      key = u32[0x605DED70]
      slot = SLOT_BY_KEY.get(key, 0)     # §4.2
  else:
      slot = 0                           # 判不出 → 不 apply
  if slot == 0: EXIF "A=0 L=0"; return
  # 只读：头 64 B → 槽表 32 B → 640 B 分 5×128 B
  # 提交：chroma(100) → matrix(18) → tone(512)
  EXIF "A=1 L=<slot>"
```

- 表落点：tone `0x605DAF44+0x200*i`、matrix `0x605DEEE0+0x12*i`、chroma `0x605DEB44+0x64*i`（`i = slot-1`）。
- **不要**顺手写 `0x605DEDD4/0x605DEE3C/0x605DEDE4` 三张指针表——它们属于既有桩，改了就影响别的包（见 §6-④）。

---

## 6. 仍未闭合（诚实清单）

1. **`0x605DED70` 在 RELEASE_v1 真机上是否每帧被写**：只有构建脚本与反汇编证据（`.tmp/b90.patch:2`），**没有真机读回**。
2. **key 与"V/N/M/P"档名的绑定**：`0x01010065/64/66` + `0x01020064` 与四档的一一对应来自 P40b 真机 + 色度表实测，**没有静态铁证**（`art-tone-matrix.md` §0-5 亦自述分组属推理）。
3. **S2 的 a3 是否一定是"表地址"**：`0x604B9E61` 返回 0 时走 `0x604B9E71 mov 0x605d8144,a0`（默认表），此时 stash 到的是默认表；桩必须处理该分支。
4. **三张指针表的所有权**：`0x605DEDD4`（SU）、`0x605DEE3C`（MX）、`0x605DEDE4`（chroma）都由既有补丁写；LOOKS 若另起一套，会与 RELEASE_v1 冲突 ⇒ 要么复用，要么换地址（`0x605F2A00` 起的 D 区还有 272 B）。
5. **矩阵四块与 stock 矩阵的关系**：标准档 stock 不读矩阵（`ctx+0x429` 恒 0），但 ART 档会走 `0x604B6A95`；写 `0x605DEEE0` 只影响装了 MX 桩的包。

---

## 7. 复现命令

```bash
# 目录 21 组 × 8 dword（本次逐组 dump）
python - <<'EOF'
import struct
BASE=0x60021020
d=open('analysis/00_0100_40300020.decoded.bin','rb').read()
u32=lambda a: struct.unpack('<I',d[a-BASE:a-BASE+4])[0]
for g in range(21):
    b=0x60600920+g*0x20
    print(g, [hex(u32(b+4*i)) for i in range(8)])
EOF

# 四张 tone 表的 imm32 交叉引用（只应出现在目录里）
python - <<'EOF'
import struct,re
BASE=0x60021020
d=open('analysis/00_0100_40300020.decoded.bin','rb').read()
for a in (0x605DAF44,0x605DB144,0x605DB344,0x605DB544,0x605DEEE0,0x605DEEF2,0x605DEF04,0x605DEF16):
    hits=[m.start()+BASE for m in re.finditer(re.escape(struct.pack('<I',a)),d)]
    print(hex(a), len(hits), [hex(h) for h in hits[:4]])
EOF

# APP1 钩点现场与四个宿主的指针加载筛选
python tools/mn10300_dis.py 0x604F8F4E 0x30      # 具体参数见 tools/mn10300_dis.py 用法
```

（`mn10300_dis.py` 的 Python 接口以 `Decoder.disasm(data, addr-BASE, nbytes, BASE)` 为准；本文所有字节均由此产出。）

---

## 7.5 2026-11-23 裁决：look_id 与 ctx 可达性

- **look_id 统一为参数表 k 1..4**：V=1、N=2、M=3、P=4；EXIF k=0 只是 N 的显示值，不参与槽选择。t62 的 `LOOKS1/2.BIN` 已按 1..4 写，格式/设计文档已同步。
- **APP1 钩点确实读不到 ctx**：t58 已逐指令证否；T0bA 不能假设能从 `0x604F8F4E` 拿 `CtxC`/`ctx+0x424`。look 选择只允许走 S0 `SELECT.TXT`、S1 stash `0x605DED70` 或 S2 额外钩 `0x604B9E6D`，由 t60 在 model 里明确选一条；未选定前不得构建。
- **T0bA v1 采用 S0**：`SELECT.TXT` 定家族 → `LOOKS<F>.BIN` 头 `default_slot` 选槽 → 只拷该槽 640 B；不读 ctx、不读 stash、不按拍摄模式选槽。按 V/N/M/P 自动选槽留到 T0bA2，不在本包偷偷假设 ctx。

## 8. 边界

- 本文**没有**构建任何补丁、没有刷机、没有写卡、没有改 `stock/`。
- 本文所有"stock 里 0 引用 / 无写者"都是**静态**结论；`scan_region_writers` 一类工具的提示仍然适用：**没找到写者不等于永远不会被写**。
- 三张表的地址摘自 `tools/build_b54.py`（`TONE_ADDRS` / `MX_DATA`）与 `tools/build_release.py`（`TONE` / `MATRIX` / `CHROMA`），并按 stock payload 逐地址复核了内容与交叉引用。
