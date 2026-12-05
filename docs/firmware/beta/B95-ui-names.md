# B95 UI names —— 四档影像风格改成胶片名（Ektachrome 100 VS / Elite Color 200 / Classic Chrome / Pro Neg Hi）

> 目标：只把"影像风格 / Picture Mode"四行的**显示名**换成胶片名，英文表（rec8/enut）与简体中文表（rec2/chst）各一套；成像链路、图标、行为都不动。
> 产物：**补丁规格**，不是固件包 —— `.tmp/ui_names.patch` + `.tmp/ui_names2.patch`（ram 行，后者补 SCP 快速选择条）、`.tmp/ui_names.spec.json` / `.tmp/ui_names2.spec.json`、`tools/verify_ui_names.py` / `tools/verify_ui_scp.py`（读回校验）、本文。未出 BIN、未写卡、未碰 `stock/` `build/`。
> 基线：`stock/OLY_E_120_1400_0000_0000.BIN` sha256 `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`；block 1 解码后 sha256 `9060299579236c099ec3f318d186cddab004f27eb373b1e6da75e72c4e08179b`。
> 相关：长度上限与截断行为见 [ui-name-length.md](ui-name-length.md)（四档 11/13/11/14 码元、屏幕 22 大写/14 汉字、越界会吞下一条）。

## 1. 结论（先看这段）

| 档位 | 旧名 | 新名（可见文本） | 码元（含前缀+NUL） | 落在 |
|---|---|---|---|---|
| Vivid | `@A094@Vivid` | **Ektachrome 100 VS** | 24 | 旧槽起点（指针不变） |
| Natural | `@A095@Natural` | **Elite Color 200** | 22 | 记录尾空闲 |
| Muted | `@A024@Muted` | **Classic Chrome** | 21 | 记录尾空闲 |
| Portrait | `@A096@Portrait` | **Pro Neg Hi** | 17 | 旧 Portrait 槽 |

- **14 段改动**：8 条字符串（336 B）+ 6 个字指针（24 B）= 写入 360 B，其中**实际变化 164 B**（前缀 `@A0xx@` 与部分字母恰好相同）；block 1 内无越界、无杂散字节（校验器 `stray=0`），**block 0 与 block 2 零改动**。
- 图标前缀 `@A0xx@` 保留 → 四行的左侧图标、缩进与 stock 完全一样，只有文字变了（emu 截图 `b95_en.png`）。
- 指针：8 条里 **6 条**需要改；sid 1713（Vivid）的新串正好写回自己旧槽的起点，指针新旧值相同，故**不写**（少 2 段改动）。
- om-emu 三跑都通过（`--lang en`、`--lang zh-CN`、B90 look 包 + 本补丁）：14 段 / 164 B；合并跑 37 段 / 2506 B，**resource block 的 sha 与单跑完全相同**（`fb656200a9…`），菜单截图逐字节相同 → UI 补丁与 look 包互不影响（§6）。
- 与 look 包合并的唯一硬要求：**mkpatch 的 `--patch-file` 只能给一个**（给两次只有最后一个生效），先把两个文件拼起来（`cat .tmp/b90.patch .tmp/ui_names.patch > .tmp/b90_ui.patch`）。
- **第二处源**（真机反馈后补）：拍摄画面 SCP 弹出的"快速选择条"不读这四条，而读**裸名** sid 1657/1658/183/1661；`.tmp/ui_names2.patch` 只改 8 个指针字（32 B），把它们指到本补丁写好的 `@A0xx@名字` 的**第 6 码元之后**，两处共用同一份字符串（§5b）。它**依赖** `ui_names.patch` 先打。

## 2. 为什么不是"四条全塞记录尾"

四条名字共 60 码元 = **120 B**（含 4 个 NUL），而记录尾空闲只有 enu 96 B / chs 116 B —— 装不下，硬塞就会越界吞掉下一条（见 ui-name-length.md §Q4）。

所以用两块**本来就死/本来为零**的空间，且都在同一记录内（指针是记录内偏移，不能跨记录）：

| 区 | 位置（rec8 / rec2） | 大小 | 用途 | 为什么安全 |
|---|---|---|---|---|
| span | 0x80677E..0x8067D0 / 0x749B8C..0x749BDE | 82 B | 放 Ektachrome(48 B) + Pro Neg Hi(34 B) | 这是 Vivid/Natural/Portrait 三条旧槽首尾相接的 82 B；三者的 sid 全部改指向别处后，这段就没任何 sid 引用了（构建时逐个 sid 断言过） |
| tail | 0x816980..0x8169E0 / 0x75296C..0x7529E0 | 96 / 116 B | 放 Elite Color 200(44 B) + Classic Chrome(42 B) | 指针表之后的整段零，无 sid 指向（e8/e9 已实测可写可显示） |

预算：span 82/82（正好用满）、enu tail 86/96（余 10 B）、chs tail 86/116（余 30 B）。**没有**碰空串 sid 区（40/41 个空条目）、**没有**碰字体记录（74/70 B，`OlympusLanguage_*tft` 就在其后），**没有**动 block 1 的索引、指针表结构或任何别的字符串。

## 3. 偏移与指针表（block 1 解码偏移）

指针表起点：rec8 `0x813F44`（`0x813F44 + 4*sid`）、rec2 `0x74FF30`；指针值 = `0xA31A2C00 + 记录内偏移`。

| rec | sid | 指针字偏移 | 指针（旧 → 新） | 写? | 字符串偏移 | 字节 | 文本（含前缀） |
|---|---|---|---|---|---|---|---|
| 8 | 1713 | 0x815A08 | 0xA31B4F9E → 0xA31B4F9E | 否（不变） | 0x80677E | 48 | `@A094@Ektachrome 100 VS` |
| 8 | 1715 | 0x815A10 | 0xA31B4FD2 → 0xA31B4FCE | 是 | 0x8067AE | 34 | `@A096@Pro Neg Hi` |
| 8 | 1714 | 0x815A0C | 0xA31B4FB6 → 0xA31C51A0 | 是 | 0x816980 | 44 | `@A095@Elite Color 200` |
| 8 | 613 | 0x8148D8 | 0xA31A87B4 → 0xA31C51CC | 是 | 0x8169AC | 42 | `@A024@Classic Chrome` |
| 2 | 1713 | 0x7519F4 | 0xA31AB3AC → 0xA31AB3AC | 否（不变） | 0x749B8C | 48 | `@A094@Ektachrome 100 VS` |
| 2 | 1715 | 0x7519FC | 0xA31AB3E0 → 0xA31AB3DC | 是 | 0x749BBC | 34 | `@A096@Pro Neg Hi` |
| 2 | 1714 | 0x7519F8 | 0xA31AB3C4 → 0xA31B418C | 是 | 0x75296C | 44 | `@A095@Elite Color 200` |
| 2 | 613 | 0x7508C4 | 0xA31A55BC → 0xA31B41B8 | 是 | 0x752998 | 42 | `@A024@Classic Chrome` |

## 4. 改动前后 diff 区间清单（14 段，全部在 block 1）

| # | block1 偏移 | 长度 | 旧内容 | 新内容 |
|---|---|---|---|---|
| 1 | 0x80677E | 48 | `@A094@Vivid`(24 B) + `@A095@Natural` 前 24 B | `@A094@Ektachrome 100 VS` |
| 2 | 0x8067AE | 34 | `@A095@Natural` 后 4 B + `@A096@Portrait`(30 B) | `@A096@Pro Neg Hi` |
| 3 | 0x816980 | 44 | 全零（记录尾） | `@A095@Elite Color 200` |
| 4 | 0x8169AC | 42 | 全零（记录尾） | `@A024@Classic Chrome` |
| 5 | 0x749B8C | 48 | `@A094@Vivid` + `@A095@Natural` 前 24 B | `@A094@Ektachrome 100 VS` |
| 6 | 0x749BBC | 34 | `@A095@Natural` 后 4 B + `@A096@Portrait` | `@A096@Pro Neg Hi` |
| 7 | 0x75296C | 44 | 全零（记录尾） | `@A095@Elite Color 200` |
| 8 | 0x752998 | 42 | 全零（记录尾） | `@A024@Classic Chrome` |
| 9 | 0x815A10 | 4 | `d24f1ba3`（0xA31B4FD2） | `ce4f1ba3`（0xA31B4FCE） |
| 10 | 0x815A0C | 4 | `b64f1ba3`（0xA31B4FB6） | `a0511ca3`（0xA31C51A0） |
| 11 | 0x8148D8 | 4 | `b4871aa3`（0xA31A87B4） | `cc511ca3`（0xA31C51CC） |
| 12 | 0x7519FC | 4 | `e0b31aa3`（0xA31AB3E0） | `dcb31aa3`（0xA31AB3DC） |
| 13 | 0x7519F8 | 4 | `c4b31aa3`（0xA31AB3C4） | `8c411ba3`（0xA31B418C） |
| 14 | 0x7508C4 | 4 | `bc551aa3`（0xA31A55BC） | `b8411ba3`（0xA31B41B8） |

- 合计：写入 **360 B**、实际变化 **164 B**；block 1 其余字节、block 0/2 全部字节不变（`tools/verify_ui_names.py` 逐字节核对，`stray=0`）。
- 补丁文件两种等价写法，逐段一致（脚本核对 `ram==blk edits: True`）：
  - `.tmp/ui_names.patch` —— **ram 行**（要求的形式）。资源块没有自己的 RAM 映射，这里的地址是 mkpatch 的容器映射：`ram = 0x60021020 + (容器载荷偏移)`，block 1 载荷在容器 0x1460000 → **`ram = 0x61481020 + decoded_offset`**；每行注释里都写了 `blk1 0x…`。
  - `.tmp/ui_names.blk.patch` —— `blk 1:0xOFF=HEX`，直接写解码偏移（给只看解码块的工具/审计用）。
- sha256：`ui_names.patch` = `65708ad51ffda886…`、`ui_names.blk.patch` = `e9c22d8a2f82be4f…`、`ui_names.omemu.json` = `b98c583025d2b298…`。打完补丁后 block 1 = `5bb1fdc21d1b1daf…`，整包 = `e0193fbcac2c2b5d…`（mkpatch dry-run / 校验器在内存里各算一次，一致）。
- 规格文件：`.tmp/ui_names.spec.json`（每段的 old/new hex、指针表项、期望文本、两个 patch 的 sha）。

## 5. 读回校验：`tools/verify_ui_names.py`

```
python tools/verify_ui_names.py                    # stock + .tmp/ui_names.patch，全部检查
python tools/verify_ui_names.py --image build/x.BIN  # 已打好的镜像（可带 --allow-other-block-diff）
```

检查项（任一失败即 exit 1，全部列出）：

1. patch 与 spec 逐段一致（地址、新字节），spec 的 old 字节 == stock 实际字节（说明补丁是给这个 stock 的）；
2. 每条目标字符串：**指针**指向 spec 的偏移、落在记录内；**UTF-16LE strict 解码** == 期望文本；**恰好一个 0x0000 结尾**；不越记录；
3. 两个记录的全部 2667 个 sid：除 8 个目标外，**渲染字节与 stock 完全相同**（抓"改到别处"）；
4. 逐字节 diff：所有差异必须落在 14 段声明区间内（`stray` 必须为 0），block 0/2 与 stock 相同；
5. 在内存里重编容器、重解析（等价 mkpatch 的容器校验：签名、型号、头/尾、加和校验）；
6. 显示预算：去掉前缀后 ≤ 22 个 ASCII 大写（ui-name-length.md 实测的屏幕上限）。

本次输出（`--json .tmp/ui_names.verify.json`）：

```
declared ranges 14  written 360 B  differing 164 B  stray 0  blocks 1 only
note: container re-encode + re-parse OK (image sha256 e0193fbcac2c2b5d…)
PASS: pointers, UTF-16 text, NUL terminators, and 'nothing else changed' all hold
```

## 5b. 第二处源：SCP 快速选择条（`.tmp/ui_names2.patch`）

真机反馈：主菜单四行已经是新名，但**拍摄画面里 SCP 弹出的快速选择条**（底部 `1↗ 2↗ 3↗ 4↗ 5↗ M C` 图标、上方居中大字）仍是旧名 —— 说明这一屏读的是另一组 sid。

### 5b.1 怎么定位到的

- 先在 block 1 里把四档名的**同名家族**全部列出来：裸名 A（310/311/314/183）、`@A07A` 家族（595/596/612）、后缀图标家族（1278/1279）、裸名 B（1657/1658/1661）、菜单在用的 `@A09x` 家族（1713/1714/1715 + Muted 613）。block 0 与 block 2 里这四个名字一个都没有（0 命中），全在 block 1。
- 把这 12 条候选**分别**改成标记（`a1..a4 / b1..b3 / c1..c3 / d1,d2`），只动 chs 表 → SCP 网格（`3↗ Natural` 那一格）**一点没变**，但弹出条上的大字变了 ⇒ 条读的是这批裸名，网格读的是 `@A09x`。
- 再在条上逐档切换：mode1 = i-Enhance（另一条串，未标记）、mode2 = `b1`(**1657**)、mode3 = `b2`(**1658**)、mode4 = `a4`(**183**)、mode5 = `b3`(**1661**)。**Muted 属于裸名 A 家族（183），与其余三条不同组**，这也是容易漏的原因。
- 进条按键（zh-CN，从拍摄画面）：`ok` → `up`×4 → `right`×3（到右上"影像风格"格）→ `ok`；条内 `left/right` 换档、`ok` 确认。

### 5b.2 补丁策略：一个字符串字节都不写

`.tmp/ui_names2.patch` 只写 **8 个指针字**（8 段 × 4 B = 32 B），把条上四个 sid 指到 `ui_names.patch` 已经写好的 `@A0xx@名字` 的**第 6 码元之后**（+12 B）：

| rec | sid | 指针字偏移 | 旧指针 | 新指针 | 指向（= B95 串 +12 B） |
|---|---|---|---|---|---|
| 8 | 1657 | 0x815928 | 0xA31B4C80 | 0xA31B4FAA | `0x80677E`+12 `Ektachrome 100 VS` |
| 8 | 1658 | 0x81592C | 0xA31B4C8C | 0xA31C51AC | `0x816980`+12 `Elite Color 200` |
| 8 | 183 | 0x814220 | 0xA31A3AB8 | 0xA31C51D8 | `0x8169AC`+12 `Classic Chrome` |
| 8 | 1661 | 0x815938 | 0xA31B4CB8 | 0xA31B4FDA | `0x8067AE`+12 `Pro Neg Hi` |
| 2 | 1657 | 0x751914 | 0xA31AB08E | 0xA31AB3B8 | `0x749B8C`+12 `Ektachrome 100 VS` |
| 2 | 1658 | 0x751918 | 0xA31AB09A | 0xA31B4198 | `0x75296C`+12 `Elite Color 200` |
| 2 | 183 | 0x75020C | 0xA31A33F2 | 0xA31B41C4 | `0x752998`+12 `Classic Chrome` |
| 2 | 1661 | 0x751924 | 0xA31AB0C6 | 0xA31AB3E8 | `0x749BBC`+12 `Pro Neg Hi` |

- 条自己画左侧图标 ⇒ 跳过 `@A0xx@` 正好保留图标、只换文字。
- **硬依赖**：ui2 指向的是 ui_names 写进去的串。只打 ui2 会读到**旧串**（"Vivid" 从第 7 个字符起 → 空/`ivid` 之类），校验器专门断言"单独打 ui2 读回 0/8 个新名"。
- 与菜单补丁的字节区间**不相交**（校验器核对），可以任意顺序合并；ram 行同样用 `0x61481020 + decoded_offset` 的映射。
- sha256：`ui_names2.patch` = `c549ee9bcf9d1c33…`、`ui_names2.omemu.json` = `aa5d5d5ea582fd88…`；三份拼起来的 `.tmp/ui_names_all.patch` = `63a03ebc5e1c01cf…`，mkpatch 一次打穿（22 段、容器校验 passed），输出 `.tmp/ui-len/bin/all_merged.BIN` = `9a90eb73691c58ab…`，**与校验器内存重编码逐字节相同**。

### 5b.3 读回校验：`tools/verify_ui_scp.py`

```
python tools/verify_ui_scp.py            # stock + ui_names.patch + ui_names2.patch
```

除 `verify_ui_names.py` 那几类检查外，还断言：8 条恰好、指针 2 字节对齐且在记录内、读回严格等于四个新名、指针前 12 B 正好是 `@A0xx@`、**其余 2663 个 sid 文本不变**、四条菜单 sid 仍等于 B95 名、block 0/2 不变、单独打 ui2 不复现。本次 PASS 0 problems。

### 5b.4 om-emu 验收

| run | 语言 | 截图（相对 `.tmp/ui-len/`） | sha256 |
|---|---|---|---|
| bar（mode3 条） | zh-CN | `scp/bar.png` | `352a5d918b691677…` |
| mode1 i-Enhance | zh-CN | `scp/m1.png` | `a6893c9985d135b9…` |
| mode2 Ektachrome 100 VS | zh-CN | `scp/m2.png` | `06d4a4507a0e1ce0…` |
| mode4 Classic Chrome | zh-CN | `scp/m4.png` | `2805336aa917a9ed…` |
| mode5 Pro Neg Hi | zh-CN | `scp/m5.png` | `55cc63a8113f7b08…` |
| 同一条 en 跑 | en | `scp_en/*.png` | 与 zh-CN **逐字节相同**（条上没有语言差异） |
| SCP 网格 | zh-CN | `scp/r3.png` | `f2fd9c85f997bca7…`（右上格 `3↗ Elite Color 200`） |
| 菜单（两补丁一起） | zh-CN | `scp_menu/menu.png` | `fee684f9213f2497…`（与 B95 单跑逐字节相同） |

- 条上四档全部换成胶片名、mode1 i-Enhance 不动、底部图标齐全；SCP 网格与菜单同时正确 ⇒ 两处字符串源都覆盖到了，且互不干扰。
- 版式：条上大字约 20 px、居中；`Ektachrome 100 VS` 墨迹 x=238..482（244 px，屏宽 720）⇒ **不截断**。SCP 右上格文本墨迹 450..656（格宽约 200 px），已经贴边，**更长的名字在这一格有裁切风险**。

## 6. om-emu 验收（无浏览器、后台跑）

```
node emu/bin/play.mjs --model E120 --lang <en|zh-CN> --no-browser --nvram off \
  --start shooting --port <P> --patch <.tmp/ui_names.omemu.json> --out <.tmp/ui-len/b95_*>
# 按键 menu → right → down down → ok 进"拍摄菜单1 → 影像风格"
```

| run | 语言 | --patch | 应用 | 报告改动 | main block sha（stock 309682c0…） | resource sha（stock f12ebf25…） | 截图 / sha256 |
|---|---|---|---|---|---|---|---|
| b95_en | en | `ui_names.omemu.json` | 14 段 | 164 B | 未加载 | `fb656200a93f818b…` | `.tmp/ui-len/b95_en/b95_en.png` / `9ed329185094378d…` |
| b95_zh | zh-CN | `ui_names.omemu.json` | 14 段 | 164 B | 未加载 | `fb656200a93f818b…` | `.tmp/ui-len/b95_zh/b95_zh.png` / `fee684f9213f2497…` |
| b95_b90 | en | `ui_names.b90.omemu.json`（B90 23 段 + UI 14 段） | 37 段 | 2506 B | `f9b311d09903de2e…`（已打 B90） | `fb656200a93f818b…`（与 UI 独跑相同） | `.tmp/ui-len/b95_b90/b95_b90.png` / `9ed329185094378d…`（与 b95_en 逐字节相同） |

画面读到的四行（en 与 zh 相同，`zh` 的标题仍是"影像风格"、`黑白/自定义` 未受影响）：

```
i-Enhance / Ektachrome 100 VS / Elite Color 200 / Classic Chrome / Pro Neg Hi / Monotone / Custom
```

- 图标（`@A094@` 等）仍在行首，四行文字完整不截断（最长的 `Ektachrome 100 VS` 17 字符，屏幕上限 22）。
- `b95_b90` 截图与 `b95_en` 逐字节相同：look 参数包不改变这一屏，两个补丁在同一次启动里共存无相互作用。

## 7. 与 look 参数包（B90）合并时的注意点

1. **没有地址冲突**。UI 两份补丁 100% 在 block 1（ram 代理 `0x61BCABAC..0x61C979F6`，ui2 只在 `0x61C96A2C..0x61C96A33` 一类指针字上，与 ui1 的字符串/指针区间不相交），B90 的 23 段 100% 在 block 0（`0x601ADE04..0x605DEF28`）。因此"独立可上"：`stock + ui_names.patch + ui_names2.patch` 自洽（verify_ui_scp PASS），`stock + b90.patch + ui_names.patch` 也自洽（dry-run 37 段、容器校验全过，输出 `7aacf40e7df425c1…`）。
2. **mkpatch 的 `--patch-file` 只能给一次**（单值参数，第二次会覆盖第一次，且**不报错**）——合并必须先把两份文件拼起来：
   `cat .tmp/b90.patch .tmp/ui_names.patch .tmp/ui_names2.patch > .tmp/b90_ui.patch`，再 `--patch-file .tmp/b90_ui.patch`。已实测：`ui_names.patch` + `ui_names2.patch` = 22 段全过（输出 `9a90eb73691c58ab…`，与校验器内存结果逐字节相同）；B90 并入后 37+8=45 段。**ui2 必须排在 ui1 之后文件顺序不敏感（区间不相交），但它指向 ui1 写的串，两者不能拆开单独用 ui2。**
3. mkpatch **对 block≠0 不做"落点检查"**（它只对 main block 做 intended 位置核对），但对**所有**块做"重解析 payload 全等"检查；block 1 的落点由解码偏移决定，容器压缩率变化不影响。
4. 容器 trailer 校验每块重算：两个补丁一起打时只重算一次，互不干扰（块内 payload 的 trailer 各算各的）。
5. 用 emu 验证合并时：`--patch` 可以给多个文件（emu 会跨文件拒绝同块重叠），或者像这里把两份 overlay 并成一个 JSON（`ui_names.b90.omemu.json`，37 段）。注意 emu 会**逐字节核对 old 与 stock**，所以合并包必须在 stock 上一次性打，不能叠两个已改过的镜像。

## 8. 风险与未验证

1. **真机未上**：全部显示证据来自 om-emu（lab 实现的字符串渲染/加载）。真机字体度量若不同，最长名（17 字符）离 22 字符上限仍有 5 字符余量。
2. **记录尾 96 B 是否被真机 loader 全部拷入 RAM** 未验证（emu 整块可用；e8/e9 在 emu 里实测可写可显示）。若真机只拷到指针表末尾，Elite/Classic 两条会读不到。
3. 已验证两屏：拍摄菜单1 → 影像风格（§6）、拍摄画面 SCP 弹出的快速选择条（§5b）；**未测** EVF/取景器内构图、播放/信息页、EXIF `PictureMode` 字段、其它 32 种语言（只改了 enu/chs 两张表，其它语言仍是旧名）。
4. 名字里的空格渲染正常（实测）；未测的目标语言若字体缺字形会显示方块。
5. 保留了图标前缀 → 行外观与 stock 一致；若要纯文字行（缩进左移），需另出规格（见 ui-name-length.md e2）。
6. chs 表这四条 stock 里本来就是英文，所以中文界面同样显示英文胶片名 —— 设计选择，不是漏翻。
7. 未做：EXIF/RAW 里的风格标识、风格→成像的实际映射（本补丁只改显示名）。
8. **同族串未改**：`310/311/314`（裸名 A）、`595/596/612`（`@A07A@` 家族）、`1278/1279`（后缀图标家族）仍是旧名 —— 本轮只在 SCP 弹出条与 SCP 网格上看到名字，没有逐一排查这些 sid 是否出现在别的界面（例如 EVF、播放页、信息显示）。若真机上仍有某处显示旧名，按 §5b.1 的标记法再定位一次即可。

## 9. 复现

```
python tools/build_b95_ui_names.py                       # 生成 patch / blk.patch / omemu.json / spec.json
python tools/verify_ui_names.py --json .tmp/ui_names.verify.json
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN --out .tmp/_dry.bin --dry-run \
  --patch-file .tmp/ui_names.patch                       # 容器校验 + 落点（不写文件）
cat .tmp/b90.patch .tmp/ui_names.patch > .tmp/b90_ui.patch
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN --out .tmp/_dry2.bin --dry-run \
  --patch-file .tmp/b90_ui.patch                         # 与 look 包合并的 dry-run
python .tmp/ui-len/drive.py --patch .tmp/ui_names.omemu.json --lang en    --out .tmp/ui-len/b95_en --port 9581 --shot b95_en
python .tmp/ui-len/drive.py --patch .tmp/ui_names.omemu.json --lang zh-CN --out .tmp/ui-len/b95_zh --port 9582 --shot b95_zh

# 第二处源（SCP 快速选择条）
python tools/build_ui_names2.py                                    # 8 个指针字 + spec
python tools/verify_ui_scp.py                                      # 两份补丁一起校验
cat .tmp/ui_names.patch .tmp/ui_names2.patch > .tmp/ui_names_all.patch
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN --out .tmp/ui-len/bin/all_merged.BIN \
  --patch-file .tmp/ui_names_all.patch                             # 22 段，容器校验
python .tmp/ui-len/probe.py --patch .tmp/ui_names.omemu.json,.tmp/ui_names2.omemu.json \
  --out .tmp/ui-len/scp --port 9593 --lang zh-CN \
  --steps "a=ok;u1=up;u2=up;u3=up;u4=up;r1=right;r2=right;r3=right;bar=ok;m1=left,left;m2=right;m3=right;m4=right;m5=right"
```
