# B95 — 四款胶片 look 数据包（tone LUT + 3×3 矩阵 + 色度块）

- 构建：`python tools/build_b95.py`（从 stock 起包；基线 = B90 的补丁集，脚本里重建并断言与 `.tmp/b90.patch` 逐行相同）
- 包：`build/B95_looks.BIN`，69,599,232 B，sha256 `5f288a24b2e9e0f1e5053e14a5190491258cd113c2d833a469b008ab2e6a33d0`
- 基线：`stock/OLY_E_120_1400_0000_0000.BIN`（sha `ff9d3023…`）；对照包 `build/B90_ie_stock.BIN`（sha `a8c40b90…`）
- 模拟记录：`build/B95_looks.BIN.sim.json`（`closed: true`）、`build/B95_looks.omemu.proof.json`
- 卡：**未写**。本包只落 `build/`，等审计。

## 一、改了什么

只换 **数据**，不动任何代码：四张 tone LUT、四套 3×3 矩阵、四张 100 B 色度块，按 k1..k4 落到 B59/B61 已经布好的四个槽里；B90 的钩子、桩、指针表、EXIF 写、i-e 的 SD 桩全部原样。

| k | 档位 | look | 数据来源 | tone 槽 | 矩阵 | 色度块 |
|---|---|---|---|---|---|---|
| 1 | Vivid | Ektachrome 100 VS | `build/looks_final/ektachrome_100_vs.json` | `0x605DAF44` | `0x605DEEE0` | `0x605DEB44` |
| 2 | Natural | Elite Color 200 | `build/looks_final/elite_color_200.json` | `0x605DB144` | `0x605DEEF2` | `0x605DEBA8` |
| 3 | Muted | Classic Chrome | `build/looks_final/classic_chrome.json` | `0x605DB344` | `0x605DEF04` | `0x605DEC0C` |
| 4 | Portrait | Pro Neg Hi | `build/looks_final/pro_neg_hi.json` | `0x605DB544` | `0x605DEF16` | `0x605DEC70` |

- **tone LUT**：每槽 `0x200 B`，`struct.pack('<256H', *tone256)`，即 256 点、每点 10 位有效（0..1023），与 B59 的布局/编码一致。四张都严格单调不减，min/max：k1 `13..1023`、k2 `29..1023`、k3 `4..1023`、k4 `1..1023`；中灰附近（tone[46]）= `108 / 130 / 52 / 19`，四个档的明暗关系一眼可分。
- **矩阵**：每套 18 B，`<9h` 行主序 Q8（行和 256）。存盘值：

```
k1 [257, 16, -17, 0, 256, 0, 1, 58, 197]
k2 [218, 24, 14, 4, 200, 52, 4, 0, 252]
k3 [228, 2, 26, 21, 220, 15, 0, 16, 240]
k4 [207, 0, 49, 18, 202, 36, 20, 0, 236]      # JSON 是 (…, 201, 37, …)，见 §二
```

- **色度块**：每张 100 B，两半区各 `x[16] @+0x00/+0x32`、`y[16] @+0x10/+0x42`、`z[17] @+0x20/+0x52`、pad `@+0x31/+0x63 = 0`。x 来自 JSON（恰好 `0,17,34,…,255`），y 来自 JSON，z 用 B61 的 `z_chain`（`round(dy*128/dx)&0xFF`，dx==0 沿用上斜率）现算。四张块互不相同，且每张的 Cb/Cr 各自 16 点、x 单调。

## 二、矩阵：为什么 k4 与 JSON 差 1 LSB

硬件编码器（`0x604B6A22`，见 `docs/color/matrix-reader.md` §1.6）只做三件事：把 `m01`、`m21` 强制偶化；`(m10+m12)` 为奇时把 `m10/m12` 一起偶化；然后**由行和派生三个对角** —— `m00 = 256−m01−m02`、`m11 = 256−m10−m12`、`m22 = 256−m21−m22`。所以一张表只有“写进去等于读出来”（编码器不动点）才不会被硬件改写。

- k1/k2/k3 本来就是不动点（行和 256、`m01/m21` 偶、`m10+m12` 偶），与 JSON 逐字节一致。
- k4 `pro_neg_hi` 第 2 行 `(18, 201, 37)`：`m10+m12 = 55` 奇 → 硬件必然改成 `(18, 36)`，`m11` 随之从 201 变 202。我们直接存这个不动点 `(18, 202, 36)`：**与 JSON 差 m11 +1、m12 −1（各 1/256，0.4%）**。若照 JSON 原样写，硬件会在运行时自己改，读回就与 JSON 不符且不可控；存不动点后“写=读”，可静态审计。

`tools/build_b95.py` 里对每套矩阵断言：行和恰好 256、`m01/m21/m10+m12` 全偶、是编码器不动点；`tools/verify_b95.py` 用独立实现复算一遍并断言与 JSON 的差不超过 1 LSB。

## 三、色度块：x 形状与库存不同（有意）

库存块 `0x605D4829` 的 x 是稀疏阶跃 `[0,0,0,0,64,128,192,255,…]`（identity 段），JSON 的 x 是均匀 `0,17,…,255`。B95 按 JSON 写，所以 **`check_block` 不传 `stock=`**（传了会要求 x 等于库存形状）。z 仍由 `z_chain` 从这对 (x,y) 现算，pad=0，`audit_beta_pack.py` 的块检查（长度/x 单调/z 自洽容差 1/pad）全过。

## 四、为什么

- 现有 B90 的四个档吃的是 B69 的“曲线”块和 B90 那套矩阵，观感上偏程序化；这一版换成四款真实胶片的反转/负片特性：Vivid 高饱和高对比（Ektachrome 100 VS）、Natural 接近中性（Elite Color 200）、Muted 低饱和（Classic Chrome）、Portrait 暖肤色（Pro Neg Hi）。
- 三类数据一起换（tone 曲线决定明暗响应，矩阵决定色相混合，色度块决定 Cb/Cr 的非线性），任何一类单独换都会出现“曲线对、颜色错”的半成品。
- 不用新代码、不占新地址：B59/B61 的槽位布局就是为这种替换设计的，风险面只有数据本身，所以这一版的重点是**逐字节自证**而不是新钩子。

## 五、预期

1. 四个档（Vivid/Natural/Muted/Portrait）各自的亮度曲线与色彩分离度按 JSON 设计走；四档之间差异明显大于 B90。
2. i-e（键 2）仍是 B90 的行为：SD 桩把 stash 清 0 → 色度回原厂块，tone 走原厂（B90 真机结论）。本包不改变 i-e。
3. 开机、切档、拍摄、回放不重启（代码路径与 B90 完全相同，只换了被读的数据）。
4. EXIF UserComment 仍写 `k=N`；B90 记录的“上一张残留”现象不变。

## 六、与预期不符时怎么查

| 现象 | 指向 |
|---|---|
| 四档看起来和 B90 一样 | 槽没写进去：`python tools/verify_b95.py` 的 §1 会直接报哪一档、哪个字段不符 |
| 某一档颜色明显偏、亮度正常 | 先看该档矩阵（`0x605DEEEx`）读回是否等于本文 §一 的表；再看块 |
| 某一档亮度对、颜色发灰/发绿 | 色度块：读 `0x605DEB44+0x64*(k-1)` 的 Cb/Cr 的 x/y，与 JSON 对照 |
| 拍出来是上一档的 look | 选择器没拿到 stash：跑 libsim 的 §5（`stash=1..4 → a0=BLK_TAB[k-1]`）；真机看 EXIF 的 `k=` |
| 开机/切档重启 | 与数据无关（本包不动代码）：对比 B90，`second_verify --base build/B90_ie_stock.BIN` 的差异必须只在 12 个数据区间 |
| 只有 i-e 变了 | 不应该发生：SD 桩关键字与字节必须与 B90 相同（`second_verify` 会把它列成 block） |

## 七、四道门

### 1. 静态体检

```
$ python tools/audit_beta_pack.py build/B95_looks.BIN
[OK ] B95_looks.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        matrix: 未改动（原厂 m0），跳过检查
rc=0
```

（这一版只写 `MX_DATA` 的四套矩阵，不碰原厂 m0 `0x605ECECA`，所以体检报“未改动”。）

### 2. 可达性（四个钩点）

```
$ python tools/patch_check.py --reach 0x604B80CA 0x604B811D   # SD 钩
[PASS] 0x604B80CA → 0x604B811D：线性路径上没有跳过的分支
$ python tools/patch_check.py --reach 0x60479A1D 0x60479A2B   # SU 钩
[PASS] 0x60479A1D → 0x60479A2B：线性路径上没有跳过的分支
$ python tools/patch_check.py --reach 0x604B6ACD 0x604B6AD6   # MX 钩
[PASS] 0x604B6ACD → 0x604B6AD6：线性路径上没有跳过的分支
$ python tools/patch_check.py --reach 0x604B4C8B 0x604B4CAD   # SEL 钩
[PASS] 0x604B4C8B → 0x604B4CAD：线性路径上没有跳过的分支
```

（`--reach 0x60479960 0x60479A2B` 仍会 FAIL：`0x60479A0A/0x60479A1B` 两条 `beq` 整段跳过上传器尾部——与 B63 起的口径相同，钩子按设计在局部入口 `0x60479A1D` 之后。`--reach` 不跟 `call`，跨函数可达性靠 libsim 断点证明。）

### 3. libsim（closed）

```
$ python tools/verify_b95.py
...
-> all closed
   sim record: build/B95_looks.BIN.sim.json  closed=True
```

明细见 §八。

### 4. 二次核验（对 B90）

```
$ python tools/second_verify.py build/B95_looks.BIN --base build/B90_ie_stock.BIN
  OK   [size   ] 69599232 字节（期望 69599232）
  OK   [blocks ] 三个块…
  OK   [checksum] 头+payload+尾 32 位字和 = 0x00000000
  OK   [anchor ] 池指针[0] @0x60600920 = 1616741188
  OK   [anchor ] 原厂 m0 行和 @0x605ECECA = (275, -27, 8, 9, 265, -18, 15, 29, 212)
  OK   [anchor ] 原厂锚 @0x604B6A98 = b'\xc8\x10\xa0\x02\xc8\x14'
  OK   [diff   ] 对基线过 802 段 / 1689 字节
  OK   [ctl    ] 18 处控制流扫描（0x605DB120…0x605DEF1E）全部 1 B
  WARN [tone   ] 槽 52 是非单调越界（max=65519, mono=False），槽 52/53 已被本包占用，属预期
  WARN [tone   ] 槽 53 …（同上）
  OK   [tone   ] 未改动的槽：[22, 23, 24, 25, 52, 53]
结论：PASS（block=0, warn=2）
rc=0
```

两条 WARN 是 B90 基线就有的（槽 52/53 是 SU/SEL 桩窗口），不是本包引入。

## 八、自证（tools/verify_b95.py）

静态：从镜像里读回 4×512 B tone、4×18 B 矩阵、4×100 B 块，与 `build/looks_final/*.json` 逐字节对应；三张指针表指向这四组地址；四个钩子的远跳目标、两桩字节、B90 的 19 B SD 桩与 B90 完全一致；库存块、原厂 m0、stash、B59 旧桩槽、bank2 保持原厂。

- 四档 tone/矩阵/块：`tone=True matrix=True rows=True legal=True block=True xy=True pad=True check=True`（k1–k4 全 True）。
- 与 stock 差异 2410 B，**全部落在 23 条 patch 行区间内**；与 B90 差异 1689 B，**全部落在 12 个数据区间内**（见 §九）。

动态（libsim，逐条 PASS）：

- SU 桩（`0x605DECD4 → 0x60479A32`）：`key=1..4` → EXIF `"k=N\0"+key`、`a0 = SU_PTRTAB+4(k−1)`、`d0=1`、`a1=DEST+0x400`、`d2=DEST+0x800`、`a3=0x61E1A000`；`key=0/5/7` → EXIF 不动、`a0=ctx+0x1230`。
- 完整上传路径（4 张表）：DEST 里的 tone 表 == JSON（T46 = 108/130/52/19），EXIF 同步。
- 色度选择器（`0x605DED1C → 0x604B4CFA`）：`stash=1..4` → `a0=BLK_TAB[k−1]`，且该地址 100 B == 该档 JSON 块；`stash=0/5/7` → `a0=0x605D4829`（库存块）；`ctx+0xC ∈ {0xA400,0xA800,0xA900}` 同路径。
- 消费段（`0x604B4E42`）：四张块都能跑到 `0x604B4ED6`，`obj+0xA4 = block[0x20]<<16`、`obj+0xE8 = block[0x52]<<16`，四块写 obj 的偏移集合一致。

## 九、差异区间清单

### 与 B90（`build/B90_ie_stock.BIN`）——共 1689 B，12 个区间

| 区间 | 长度 | 变化字节 | 内容 |
|---|---|---|---|
| `0x605DAF44..0x605DB143` | 512 | 350 | k1 tone（Vivid / Ektachrome 100 VS） |
| `0x605DB144..0x605DB343` | 512 | 329 | k2 tone（Natural / Elite Color 200） |
| `0x605DB344..0x605DB543` | 512 | 330 | k3 tone（Muted / Classic Chrome） |
| `0x605DB544..0x605DB743` | 512 | 276 | k4 tone（Portrait / Pro Neg Hi） |
| `0x605DEEE0..0x605DEEF1` | 18 | 11 | k1 矩阵 |
| `0x605DEEF2..0x605DEF03` | 18 | 13 | k2 矩阵 |
| `0x605DEF04..0x605DEF15` | 18 | 10 | k3 矩阵 |
| `0x605DEF16..0x605DEF27` | 18 | 8 | k4 矩阵 |
| `0x605DEB44..0x605DEBA7` | 100 | 88 | k1 色度块 |
| `0x605DEBA8..0x605DEC0B` | 100 | 92 | k2 色度块 |
| `0x605DEC0C..0x605DEC6F` | 100 | 91 | k3 色度块 |
| `0x605DEC70..0x605DECD3` | 100 | 91 | k4 色度块 |

区间之外 0 字节差异；代码区（钩/桩/指针表/EXIF/SD）与 B90 逐字节相同。

### 与 stock —— 共 2410 B，23 条 patch 行

= B90 的全部 23 条 `ram` 行（四个钩、两桩、MX 桩、三张指针表、四 tone、四矩阵、四块、SD 桩）。B95 的改动全部通过 `.tmp/b95.patch`（由 `.tmp/b90.patch` 逐行替换数据行生成，行数与顺序不变），`tools/mkpatch.py` 从 stock 一次成包。

## 十、om-emu（modelcheck，后台跑，不拉浏览器）

```
$ cd refs/om-emu-main
$ OM_EMU_PATCH=G:/em10fw/build/B95_looks.omemu.json \
  OM_EMU_PROOF=G:/em10fw/build/B95_looks.omemu.proof.json \
  node emu/bin/modelcheck.mjs E120 --no-port
E120 (E-M10 II) tft: ok — start 0x108 0 720x480, s1 0x108 0 720x480, s2 0x108 1 720x480,
  play 0x608 1, info 0x60b 1, play 0x108 1, menu 0x1102 1, down 0x1102 1, menu 0x108 1,
  count at 643,443,710,469 (redrawn by 4 x INFO); card 8 GiB SDHC: FAT32 'NO NAME'
  at sector 8192 (32 KiB clusters) formatted, 2116 shots, 1 file(s) read back
E120 (E-M10 II) evf: ok — start 0x108 0 1024x768, s1 …, s2 0x108 1, play 0x608 1, info 0x60b 1,
  play 0x108 1, menu 0x1102 1, down 0x1102 1, menu 0x108 1, count at 902,710,1010,753;
  card … 2116 shots, 1 file(s) read back
rc=0
```

开机（start）→ 半按（S1）→ 全按（S2 拍一张，`card_images` +1）→ 回放（play）→ INFO → MENU 全过；TFT 与 EVF 两条显示路径都过。proof：`applied 23 patches / 2410 bytes`，与 §九 的 stock 差异字节数**完全一致**——overlay 打的正是 patch 的 23 条，没有多打一个字节。

## 十一、证据等级

- 字节级对应（四 tone / 四矩阵 / 四块 / 指针表 / 钩桩）：**静态，已闭合**（`verify_b95.py`，独立复算矩阵与 z_chain）。
- 分派（k=1..4 → 对应表）：**模拟，已闭合**（libsim：SU 桩 + 完整上传路径 + 选择器 + 消费段）。
- 开机/拍摄/回放：**模拟，已闭合**（om-emu modelcheck，TFT+EVF，overlay 23 patches/2410 B）。
- 观感（四档颜色是否符合胶片意图）：**待真机**——这是本包唯一无法离线自证的部分。
- 未做：未写卡、未动 `I:\DCOLYMP`、未在上一版上叠改（每包从 stock 起）。

## 十二、复现

```
python tools/build_b95.py      # -> build/B95_looks.BIN + build/B95_looks.omemu.json + .tmp/b95.patch
python tools/verify_b95.py     # -> build/B95_looks.BIN.sim.json (closed=True)
python tools/audit_beta_pack.py build/B95_looks.BIN
python tools/patch_check.py --reach 0x60479A1D 0x60479A2B      # 另三条见 §七
python tools/second_verify.py build/B95_looks.BIN --base build/B90_ie_stock.BIN
cd refs/om-emu-main && OM_EMU_PATCH=G:/em10fw/build/B95_looks.omemu.json node emu/bin/modelcheck.mjs E120 --no-port
```

（中间产物：`.tmp/b95.patch`（23 条 `ram` 行）、`.tmp/b95_layout.json`（构建自检落盘，含每档矩阵调整记录与区间清单）。产物只写 `build/`、`tools/`、`docs/` 与 `.tmp/` 构建草稿，未写卡、未动 `I:\DCOLYMP`。）

构建脚本自带断言：基线补丁逐行等于 `.tmp/b90.patch`；写盘后 diff 只在 patch 区间内；与 B90 的差异只在 12 个数据区间；钩/桩/指针表与 B90 一致；bank2 与 stock 一致；数据逐字节读回等于 JSON。任何一条不成立都会在成包后直接 `SystemExit`，不会留下半成品。连跑两次得到同一 sha256（`5f288a24…`），成包可复现。
