# P4 LOOKS 数据包（LOOKS1/LOOKS2.BIN）— 从 RELEASE_v1 活动表抽四档真实 look

> **状态**：离线产物已生成并自校验通过（t62 重建）。**未写卡、未刷机、未改固件**；T0b-L 只读 64 B 头，不读本文件的 640 B 载荷 —— 载荷要到 T0b-Apply 才被使用。
> **数据来源**：`build/RELEASE_v1.BIN`（sha256 `0b08a232cee544c5724e8ed661fcad97d75d1e9f9886229c30ea01d2280cafad`），**不是**卡上那套 TEST 占位。
> **t62 订正（重要）**：上一版（t57）取错源 —— 用 `0x605D8344 + k×0x200`（tone 池 slot 0/1/3/4）和 `0x605D4829 + k×100`（stock 基表池）当四档 look，那几处是 stock 池里的基表，不是 RELEASE_v1 真正活动的四档成品。本版改用 RELEASE_v1 的**活动表**：tone 池 slot 22–25、`build_release.py` 写进 slot 52 口袋的四张 chroma 块、以及 `MX_PTRTAB` 指向的四个矩阵块。旧文件 sha256（`d189e965…a8b7` / `9051e32c…91b4`）作废。

---

## 1. 源：RELEASE_v1 的 payload 与活动表

`build/RELEASE_v1.BIN` 是容器（不是裸 payload），先解码：

```
python tools/oly_container.py build/RELEASE_v1.BIN --out .tmp/t57/rel
# -> .tmp/t57/rel/00_0100_40300020.decoded.bin
#    size 21,364,672 B，静态基址 0x60021020，末地址 0x61480FE0
#    sha256 5666caec18c928175d09244fe7f48f061fde3f118b113fe6d81e40afd2e6e64c
```

> 直接按 `0x60021020` 偏移读 `build/RELEASE_v1.BIN` 会读到容器头/压缩态 —— 曾经踩过：`0x605DEE3C` 被读成 `3337fefe`。**必须先解码**。

映射以 `tools/build_b54.py` 的常量表为准（`SLOTS=[22,23,24,25]`、`TONES=0x605DAF44`、`SU_PTRTAB=0x605DEDD4`、`MX_PTRTAB=0x605DEE3C`、`MX_DATA=0x605DEEE0`；两张指针表都按 **k−1** 索引）⇒ **k=1..4 → V / N / M / P**，`look_id` 写固件 k：

| 槽 | look | `look_id`=`k` | tone（512 B） | matrix（18 B） | chroma（100 B） |
|---:|---|---:|---|---|---|
| 1 | V（vivid） | 1 | `0x605DAF44`（池 slot 22） | `0x605DEEE0` | `0x605DEB44` |
| 2 | N（natural） | 2 | `0x605DB144`（slot 23） | `0x605DEEF2` | `0x605DEBA8` |
| 3 | M（muted） | 3 | `0x605DB344`（slot 24） | `0x605DEF04` | `0x605DEC0C` |
| 4 | P（portrait） | 4 | `0x605DB544`（slot 25） | `0x605DEF16` | `0x605DEC70` |

指针表取证（同一份解码 payload 逐字节读回）：

- `SU_PTRTAB @0x605DEDD4` = `605daf44 605db144 605db344 605db544` → 按 k−1 索引到上表的四条 tone。
- `MX_PTRTAB @0x605DEE3C` = `605deee0 605deef2 605def04 605def16` → 四个矩阵块。
- chroma 四块是 `build_release.py:24` 的 `CHROMA = [0x605DEB44, 0x605DEBA8, 0x605DEC0C, 0x605DEC70]`（0x64 步进，落在 tone 池 slot 52 的口袋），由 `build_release.py:63` 逐块写进 RELEASE_v1。

实测特征（`.tmp/t62/verify_looks2.py` 与本节脚本读同一份 payload）：

| 槽 | tone min / max / 中位 | tone head（前 6 个 u16） | matrix 行和 | chroma 首 16 B |
|---:|---|---|---|---|
| V | 0 / 753 / 454 | 0, 7, 14, 22, 29, 36 | 256, 256, 256 | `00112233445566778899aabbccddeeff` |
| N | 0 / 731 / 454 | 0, 7, 15, 22, 29, 36 | 256, 256, 256 | 同上 |
| M | 0 / 967 / 510 | 0, 6, 11, 17, 22, 28 | 256, 256, 256 | 同上 |
| P | 0 / 954 / 429 | 0, 4, 7, 11, 14, 18 | 256, 256, 256 | 同上 |

- 四条 tone 都单调不减、互不相同（旧版取错源时四条里有多条同值）。
- 四个矩阵块 9×int16：V `(257,14,-15,0,256,0,16,76,164)`、N `(248,24,-16,3,208,45,13,0,243)`、M `(246,-8,18,12,236,8,19,-8,245)`、P `(232,-22,46,1,224,31,21,16,219)`；行列和均为 256（Q8 约束成立）。
- **chroma 块的观察**（写在这里以免验收时被当成 bug）：四个块**首 16 B 完全相同**，是一条 `00 11 22 33 … ff` 的固定前缀，之后各档才分叉（尾部例如 V `…9e9e88885a3c3c00`、N `…78694b352d353500`）；且四块的基址正好是 tone 池 slot 52 的起点段。数据是 RELEASE_v1 里**实有**的字节（不是读错地址），但「16 B 公共前缀」是否符合色度块格式、这四块是否就是四档观感意义上的 chroma 曲线，**未证**（见 §8 第 4 条）。

---

## 2. 生成的产物

| 文件 | 大小 | sha256 | 说明 |
|---|---:|---|---|
| `build/LOOKS1.BIN` | 2,880 B | `81177652a71d4cabf0448ac6c939368430988a3ef1913a6d0f266ac15e5e21f7` | 家族 1，四槽；`build_time=0x65432100` |
| `build/LOOKS2.BIN` | 2,880 B | `fe3f798d3e0677c470a227db5aaeecd6ca98ad48ab8c8a5a1a158366f7ec03c5` | 家族 2，四槽**与家族 1 完全相同**，仅 `build_time=0x65432101`（于是 file/header CRC 不同） |

2,880 = 64（头）+ 4×32（槽表，实际占 0x40..0x13F）+ 4×0x280（载荷，从 0x140 起）。

---

## 3. 文件头（64 B）

| 偏移 | 值（两个文件相同，除 `build_time`） |
|---|---|
| `0x00` | `"EM10LK01"` |
| `0x08` | u16 `0x0001`（version） |
| `0x0A` | u16 `0x0040`（header_size） |
| `0x0C` | u8 `4`（slot_count） |
| `0x0D` | u8 `0`（default_slot = 槽 1 = V） |
| `0x0E` | u16 `0x0280`（slot_size） |
| `0x10` | u16 `0x0000`（flags：四档全覆盖；**不设** bit0 只覆盖 k22..k27） |
| `0x12` | u16 `0` |
| `0x14` | u32 `0x00000140`（payload_off） |
| `0x18` | u32 `0x00000B40` = 2880（file_size） |
| `0x1C` | u32 file_crc32：`LOOKS1=0x7D0A884B`、`LOOKS2=0x6EF03A61` |
| `0x20` | u32 build_time：`0x65432100` / `0x65432101` |
| `0x24` | u32 头 CRC-32：`LOOKS1=0x7B606F69`、`LOOKS2=0x8FC9FF36` |
| `0x28..0x3F` | 24 B 全 0 |

固件侧口径（T0b-L 实测代码）：`H=` 是 8 项结构位（magic 前 4 B `EM10`、后 4 B `LK01`、version=1、header_size=0x40、slot_count=4、slot_size=0x280、payload_off=0x140、file_size=0xB40），`C=` 是 `crc32(头[0x00..0x23])` 与 `u32@0x24` 比较。两文件都逐项通过（见 §6）。

---

## 4. 槽表（4 × 32 B，0x40 起）

| 槽 | 0x00 name(16 B) | 0x10 `look_id` | 0x11 `tier_mask` | 0x12 `payload_len` | 0x14 `payload_off` | 0x18 `payload_crc32` |
|---:|---|---:|---:|---:|---:|---|
| 1 | `V-VIVID` | `0x01` | `0x00`（四档全） | `0x0280` | `0x0140` | `0x2571D481` |
| 2 | `N-NATURAL` | `0x02` | `0x00` | `0x0280` | `0x03C0` | `0xB61959D4` |
| 3 | `M-MUTED` | `0x03` | `0x00` | `0x0280` | `0x0640` | `0xF31EDD91` |
| 4 | `P-PORTRAIT` | `0x04` | `0x00` | `0x0280` | `0x08C0` | `0x64C4C895` |

`tier_mask=0` 表示"这四档全部"，与 `P4-LOOKS-FORMAT.md` §3.3 的 v1 推荐值一致。`look_id` 写**固件 k（1/2/3/4，按 build_b54.py 的 k−1 索引表）**，不是槽序号。

> **`look_id` 口径（已定稿）**：写**参数表 k**（`1`=V、`2`=N、`3`=M、`4`=P），与 `SU_PTRTAB`/`MX_PTRTAB` 的 k−1 索引一致。这不是 EXIF k —— N 的 EXIF k=0 只是显示值，不参与槽选择。`P4-LOOKS-FORMAT.md:57` 与 `P4-T0BL-DESIGN.md:158` 已按此同步，t60 必须按 1..4 实现。
> 槽序按 k 递增（V、N、M、P），与 `docs/map/P4-T0BL-DESIGN.md` 的"V=槽 1 / N=槽 2"一致；固件靠 `look_id` 选档（T0bL 记录 `L=槽号`、`K=look_id`），槽序只影响 `L=` 与 `default_slot`。

---

## 5. 载荷逐字节对应（每槽 640 B）

| 槽内偏移 | 长度 | 内容 | 来源（RELEASE_v1 payload） |
|---|---:|---|---|
| `0x000` | 512 | tone 256×u16 LE | 上表该槽 tone 地址，整块 512 B |
| `0x200` | 18 | matrix 9×int16 LE | 上表该槽 matrix 地址，整块 18 B |
| `0x212` | 100 | chroma Cb x16/y16/z17/pad1 + Cr 同构 | 上表该槽 chroma 地址，整块 100 B |
| `0x276` | 10 | 对齐填充，**全 0** | — |

文件内绝对偏移 = `0x140 + slot×0x280 + 上表偏移`；tone 起点 `0x140/0x3C0/0x640/0x8C0` 都是 4 字节对齐。

---

## 6. 复核（独立读回，不是生成器自证）

`.tmp/t62/verify_looks2.py` 重新解析文件、重算两级 CRC、并与 RELEASE_v1 payload 的**新活动表地址**逐字节比对：

```
python .tmp/t62/verify_looks2.py build/LOOKS1.BIN build/LOOKS2.BIN
```

实际输出（两文件各 52 行 `ok`）：

```
== build/LOOKS1.BIN
  ok   size == 2880 / magic EM10LK01 / ver,hsize,slots,slotsize = 1,0x40,4,0x280 / flags == 0
  ok   payload_off=0x140 file_size=2880 / file_crc32 @0x1C / header crc32 @0x24
  ok   slot0..3：name / look_id / tier_mask / len,off / payload_crc32 / tone==源 / matrix==源 /
       chroma==源 / pad 全 0 / tone 单调 / matrix 行和 256
  ok   four tone blocks distinct
== build/LOOKS2.BIN  （同上）
  note chroma blocks distinct = True
  note chroma first 16 B = 00112233445566778899aabbccddeeff
FAILS: 0
```

固件口径（同一脚本内复算）：H 八项结构位 True×8、`C = crc32(头[0..0x23]) == u32@0x24` True（两文件）。

---

## 7. 生成命令（可复现）

```
python tools/oly_container.py build/RELEASE_v1.BIN --out .tmp/t57/rel
python .tmp/t62/mk_looks2.py           # 写 build/LOOKS1.BIN build/LOOKS2.BIN，源地址见脚本常量表
python .tmp/t62/verify_looks2.py build/LOOKS1.BIN build/LOOKS2.BIN
```

`mk_looks2.py` 只读 payload、只写两个文件；不碰 `stock/`、不碰 `build/*.BIN` 里的固件包。旧的 `.tmp/t57/mk_looks.py` / `verify_looks.py` 保留为「取错源」的现场记录，不再使用。

---

## 8. 与规格的偏差 / 风险（都写在这里，别在验收时当惊喜）

1. **头 CRC 放在 `0x24`**：`P4-LOOKS-FORMAT.md` 把 `0x24` 定义成 `reserved1`（"全 0、固件必须忽略"），但 T0b-L 实现从 `u32@0x24` 读 `C=`。本包按实现写（否则 `C=0`），`0x24` 之后 24 B 仍全 0。规格与实现需收敛到一处（改规格或改桩）。
2. **`file_crc32`（`0x1C`）的循环依赖**：头 CRC（`0x24`）覆盖 `0x00..0x23` 含 `0x1C`，全文件 CRC 又覆盖 `0x24`。本包定义：`file_crc32 = crc32(全文件，0x1C 与 0x24 均按 0 计)`。固件不校验 `file_crc32`，只有 PC 侧校验。
3. **`look_id` 口径（已于 2026-11-23 裁决）**：本包按 build_b54.py 活动表写 **1..4 连续**（V/N/M/P），**这是最终口径**，与 `P4-LOOKS-FORMAT.md`、`P4-T0BL-DESIGN.md` 已同步。理由：它对应 `SU_PTRTAB`/`MX_PTRTAB` 的 k−1 索引（真正的参数表 k）；N 的 EXIF k=0 只是显示值，不参与槽选择。T0bA/t60 必须按 1..4 实现，禁止再按 0/1/3/4 解释。
4. **chroma 块的语义未证**：四块首 16 B 是公共的 `00 11 22 33 … ff` 前缀、之后分叉，且基址与 tone 池 slot 52 重叠。字节本身是 RELEASE_v1 实有内容（`build_release.py` 就是这么写的），但"这 100 B 是否就是色度块格式（Cb/Cr 两轴曲线）"**没有独立验证**：本任务只搬运。若 T0b-Apply 提交后发现色度异常，先查这一条。
5. **槽序**：按 k 递增 V/N/M/P；不影响按 `look_id` 选档。

---

## 9. 未做 / 边界

- **未写卡、未刷机、未改固件**；两个文件只是离线产物。
- **未真机验证**：T0b-L 只读 64 B 头，`H=1 C=1` 只能证明头；640 B 载荷要到 T0b-Apply 才被读取并提交，本任务不覆盖。
- 未对"RELEASE_v1 的 look 与仓库 `stock/` 原厂值"做逐字节归因；如需"这些 look 相对原厂改了什么"，另开任务。
- 卡上现阶段仍是 P4T0（TEST 占位语义），本任务没有、也不会用卡上数据。
