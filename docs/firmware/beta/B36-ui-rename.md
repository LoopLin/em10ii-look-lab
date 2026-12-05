# B36 UI rename —— 把四个标准影像风格改成 PUNCH / REAL / SOFT / GLAMOUR（中文界面：浓艳 / 自然 / 柔和 / 人像）

> 目标：不动成像链路，只改**影像风格菜单里那 4 行名字**，并证明"改的确实是菜单读到的那几条字符串"。
> 手段：在资源块（block 1）里按 UTF-16 等长替换；用 om-emu 的 GUI 截图验收。
> 约束：不刷机、不碰 `I:`；`refs/`、`analysis/`、`stock/` 只读；本包只从 `stock/OLY_E_120_1400_0000_0000.BIN` 构建。

## 1. 结论（先看这段）

- **菜单里那 4 个名字不是"通用纯文本 sid"**（不是 310/311/183/242/314 那一批），而是**带 `@A0xx@` 图标占位前缀的 4 条字符串**：`@A094@Vivid`、`@A095@Natural`、`@A024@Muted`、`@A096@Portrait`。（实测，见 §2.4）
- 出包 `build/B36_ui_rename.BIN`：**8 处等长替换**（英文表 4 处 + 简体中文表 4 处），改 58 字节，容器校验全过。sha256 `7b1c122c…c7cfb2d0`，69,599,232 B。（实测）
- om-emu 两条语言路径都验过（`--patch` 都在命令行里，日志有 `patched firmware: 8 patches`）：
  - 英文 UI（`--lang en`）：`i-Enhance / PUNCH / REAL / SOFT / GLAMOUR / Monotone / Custom`
  - 中文 UI（`--lang zh-CN`）：`i-Enhance / 浓艳 / 自然 / 柔和 / 人像 / 黑白 / 自定义`
- **改动只落在名字上**：同一台 emu、同样按键序列下，打补丁包与 stock 包的"拍摄菜单 1 → 影像风格行"截图 **sha256 完全相同**（`c05f7000…`）；LV 屏本来就不显示风格名（只有图标）；SCP 在 emu 里全黑不渲染，**没法验证**（§5.4、§6.2）。
- 未验证 / 有风险：真机显示、Super Control Panel（emu 里全黑不渲染）、EXIF 字段、另外 32 种语言、以及另一组同义字符串（`@A07A@Vivid` 家族）是否在别的界面被用（§6）。

## 2. 定位依据（反汇编 + 实测）

### 2.1 资源块结构（`反汇编`，emu 源码 `emu/src/lab/resources.mjs` + 本机实测）

block 1 文件 `analysis/01_0101_41760020.decoded.bin`（27,262,912 B，sha256 `90602995…`）：

| 项 | 值 | 说明 |
|---|---|---|
| 索引区 | 偏移 0…0x800 | 每 16 B：`{u32 addr, u32 size, u32 z1, u32 z2}`，到 `addr=0` 停 |
| 索引条数 | 70 | ⇒ 语言数 `n=(70-2)/2 = 34`（strings 1…34，fonts 35…68，images 0 与 69） |
| `origin` | `0x41760020` | `= index[0].addr − (0x800 − 0x20)`；块内文件偏移 = `RAM − 0x41760020` |
| 每张字符串表 | 2667 个 sid | 记录头 `{u32 first, u32 end}`，`count=(end−first)/4`；指针数组与字符串地址都要减去 `STRING_SLOT` |
| `STRING_SLOT`(E120) | `0xA31A2C00` | 由"34 张表内嵌的 `OlympusLanguage_<tag>tft` 字体记录名"反推，2667×34 个指针 100% 落在记录范围内 |
| 语言表顺序 | rec1=bgrt … **rec8=enut（英文）**、rec2=chst（简中）、rec3=chtt（繁中）… rec34=ukrt | 英文表在记录内偏移 `0x7f43e0` |

### 2.2 第一轮：按"纯文本 sid"改 —— 无变化（实测，否决性）

emu 原文里没有硬编码风格名（`grep` 过 `emu/src`），所以名字只能来自资源块字符串表。先把英文表里**纯文本** sid 全打上标记：
`sid 310 'Vivid'`、`311 'Natural'`、`183 'Muted'`、`242/314 'Portrait'`，加上第二份 `1657/1658/1661`。

结果：**影像风格列表一个字都没变**（`.tmp/playout2/pm_probe.png` 与 stock `.tmp/playout/pm2.png` sha256 同为 `e200ece3…`）。
同一包里把 `'Picture Mode'(sid 203)`、`'Monotone'(176)`、`'Custom'(95)` 改成标记字母后，**标题变 `QQQQQQQQQQQQ`、`Monotone`→`TTTTTTTT`、`Custom`→`CCCCCC`**（`.tmp/playout3/pm_marker.png`）。

⇒ **结论一：菜单确实读 block 1 的字符串表、确实用 rec8（英文表）；但那 4 个名字不走这些纯文本 sid。**（实测）

### 2.3 第二轮：整张表里"按字节全匹配" —— 五行全变（实测）

`34 张表 × 全部精确匹配的 sid`（270 处）全打标记：仍然只有标题/Monotone/Custom 变（`.tmp/playout4/pm_all.png`，sha256 `1412b32a…`，与只改 enu 时**完全相同**）。
把 **enu 记录内所有 29 处字节匹配**（不只 sid 起点，含"更长字符串里的子串"）都改掉：**五行全变 `WWWWW`**（`.tmp/playout5/pm_occ.png`）。

⇒ 名字来源就在 rec8 内这些位置里，而且是"字符串的一段"而不是某个独立 sid 的整串。

### 2.4 第三轮：每处不同标记 —— 精确落点（实测，定案）

给 rec8 内 29 处各打**不同**标记（`V1…V9 / N1…N5 / M1…M3 / P1…P10`），一张截图读出对应关系（`.tmp/playout7/pm_marks.png`）：

| 菜单行 | 显示成 | 命中标记 | sid | 该 sid 的原文 |
|---|---|---|---|---|
| 第 2 行（原 Vivid） | `V9` | V9 | **1713** | `@A094@Vivid` |
| 第 3 行（原 Natural） | `N5` | N5 | **1714** | `@A095@Natural` |
| 第 4 行（原 Muted） | `M2` | M2 | **613** | `@A024@Muted` |
| 第 5 行（原 Portrait） | `P9` | P9 | **1715** | `@A096@Portrait` |

`@A0xx@` 是**行首图标码**（渲染时被替换成 "2↗/3↗…" 图标，不显示成文本）——这正是"改纯文本 sid 无效、改带前缀那条才有效"的原因。（实测 + 推理）

### 2.5 落点表（RAM 地址 → 原文 → 用途推测）

RAM = `0x41760020 + 文件偏移`。

| RAM | block1 偏移 | 表 | sid | 原文 | 用途（推理） |
|---|---|---|---|---|---|
| `0x41F6679E` | `0x80677E` | enu(rec8) | 1713 | `@A094@Vivid` | 影像风格第 2 行（实测确认） |
| `0x41F667B6` | `0x806796` | enu(rec8) | 1714 | `@A095@Natural` | 第 3 行（实测） |
| `0x41F59FB4` | `0x7F9F94` | enu(rec8) | 613 | `@A024@Muted` | 第 4 行（实测） |
| `0x41F667D2` | `0x8067B2` | enu(rec8) | 1715 | `@A096@Portrait` | 第 5 行（实测） |
| `0x41EA9BAC` | `0x749B8C` | chs(rec2) | 1713 | `@A094@Vivid` | 中文界面同一行（实测，`--lang zh-CN`） |
| `0x41EA9BC4` | `0x749BA4` | chs(rec2) | 1714 | `@A095@Natural` | 同上（实测） |
| `0x41EA3DBC` | `0x743D9C` | chs(rec2) | 613 | `@A024@Muted` | 同上（实测） |
| `0x41EA9BE0` | `0x749BC0` | chs(rec2) | 1715 | `@A096@Portrait` | 同上（实测） |
| （未改）`0x41F55CC6` | `0x7F5CA6` | enu | 310 | `Vivid` | 通用纯文本；影像风格菜单**不用**它（实测否决） |
| （未改）`0x41F59E10` | `0x7F9DF0` | enu | 595 | `@A07A@Vivid` | 另一组同义串，本次**未**命中菜单（实测：改了它菜单不变） |

## 3. 改动清单（8 处，全部等长）

码元数 = UTF-16 码元个数（中文一字算 1 码元）；字节数 = 码元 × 2。新名尾部空格用于补足长度，屏上不可见。

| # | 表 | sid | block1 偏移 | 原文 | 新文 | 码元 | 字节 |
|---|---|---|---|---|---|---|---|
| 1 | enu | 1713 | `0x80677E` | `@A094@Vivid` (11) | `@A094@PUNCH` (11) | 11 | 22 |
| 2 | enu | 1714 | `0x806796` | `@A095@Natural` (13) | `@A095@REAL␣␣␣` (13) | 13 | 26 |
| 3 | enu | 613 | `0x7F9F94` | `@A024@Muted` (11) | `@A024@SOFT␣` (11) | 11 | 22 |
| 4 | enu | 1715 | `0x8067B2` | `@A096@Portrait` (14) | `@A096@GLAMOUR␣` (14) | 14 | 28 |
| 5 | chs | 1713 | `0x749B8C` | `@A094@Vivid` (11) | `@A094@浓艳␣␣␣` (11) | 11 | 22 |
| 6 | chs | 1714 | `0x749BA4` | `@A095@Natural` (13) | `@A095@自然␣␣␣␣␣` (13) | 13 | 26 |
| 7 | chs | 613 | `0x743D9C` | `@A024@Muted` (11) | `@A024@柔和␣␣␣` (11) | 11 | 22 |
| 8 | chs | 1715 | `0x749BC0` | `@A096@Portrait` (14) | `@A096@人像␣␣␣␣␣␣` (14) | 14 | 28 |

改名对照（名字部分）：

| 原名 | 英文新名 | 长度 | 中文新名 | 长度 |
|---|---|---|---|---|
| Vivid | `PUNCH` | 5 码元 / 10 B | 浓艳 | 2 码元 / 4 B（+3 空格补足） |
| Natural | `REAL` | 7 码元 / 14 B（+3 空格） | 自然 | 2 码元 / 4 B（+5 空格） |
| Muted | `SOFT` | 5 码元 / 10 B（+1 空格） | 柔和 | 2 码元 / 4 B（+3 空格） |
| Portrait | `GLAMOUR` | 8 码元 / 16 B（+1 空格） | 人像 | 2 码元 / 4 B（+6 空格） |

> 为什么英文名不写中文：**enu 字体没有中文字形**。实测把英文表那几条改成 `鲜活/自然/人像` 后，Muted 行渲染成 `aa`（缺字回退字形），其余行干脆不变（改错位置）。中文名只能放进 chs/cht 表，那里有 CJK 字形。

**没有改的 175 处**：`Vivid` 在 block 1 里共 175 处 = 34 种语言 × 约 5 处（含帮助文本 `Clear & Vivid`、艺术滤镜 `Flat & Muted`、`@A07A@…` 另一组图标串等）。逐条验证过：影像风格菜单只用 §3 这 8 条；其余改了就只是误伤别的界面文案。同理**不跨语言按 sid 批量改**：同一 sid 在不同语言里含义不同（例：sid 613 在 bgrt 是 `@A024@Mute`、在 csy 是 `@A024@Pastelov??`、在 jpn 是 `@A024@Flat`），批量改会把别国语言的"柔和"改成错的东西。

## 4. 出包与离线校验

```bash
# 构建（tools/mkpatch.py 只接块内偏移，不接 RAM 地址；输出不许落在源目录）
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN \
  --out build/B36_ui_rename.BIN --omemu-patch build/B36_ui_rename.omemu.json \
  --patch-blk 1:0x80677E=400041003000390034004000500055004E0043004800 \
  --patch-blk 1:0x806796=4000410030003900350040005200450041004C00200020002000 \
  --patch-blk 1:0x7F9F94=40004100300032003400400053004F00460054002000 \
  --patch-blk 1:0x8067B2=40004100300039003600400047004C0041004D004F00550052002000 \
  --patch-blk 1:0x749B8C=400041003000390034004000536D7382200020002000 \
  --patch-blk 1:0x749BA4=400041003000390035004000EA81367120002000200020002000 \
  --patch-blk 1:0x743D9C=400041003000320034004000D4678C54200020002000 \
  --patch-blk 1:0x749BC0=400041003000390036004000BA4ECF50200020002000200020002000
```

| 项 | 值（实测） |
|---|---|
| 输出 | `build/B36_ui_rename.BIN`，69,599,232 B，sha256 `7b1c122c2b0f97c4d0e7f4e1bd2bed036fc2df60f84f3dca3367431ca7cfb2d0` |
| emu 补丁 | `build/B36_ui_rename.omemu.json`（8 条，`block 1` + 块内偏移 + base64 old/new），sha256 `6d8c0475…` |
| 改动量 | 8 处 / 58 字节差异（其余字节与 stock 完全一致） |
| 容器校验 | `passed (signature, model, size%16, header/trailer, additive checksum)` |
| 项目审计 | `python tools/audit_beta_pack.py build/B36_ui_rename.BIN` → `[OK ] … len=69,599,232 hook=8414 m0=[275, -27, 8, 9, 265, -18, 15, 29, 212] t18%=584 · matrix: 未改动（原厂 m0），跳过检查` |
| 边界 | 这只是**离线容器完整性**，不是可引导性/可恢复性测试 |

补丁只动 block 1（资源块）里的这 8 条 UTF-16 字符串，**没有动 block 0（代码块）一个字节**，也没动任何长度/索引字段（等长替换 ⇒ 索引、指针数组、压缩记录长度全不变）。

**整文件 diff（实测）**：`stock` 与 `build/B36_ui_rename.BIN` 逐字节比较，长度相同（69,599,232 B），差异 **62 字节 / 30 段** = 8 条字符串里的 58 字节 + 容器尾部 4 字节加法校验（`0x2E5FFFC…0x2E5FFFF`，mkpatch 自动重算）。没有第三处意外改动。

## 5. emu 验证（实测）

### 5.1 为什么用 `play.mjs` 而不是 `nav.mjs`

`nav.mjs` 在 E120 上起不来（缺 `emu/out/port/E120/port.json`）：

```
Error: H-TIMER: the E143 address 0xa32ca47c has no place in E120's build (emu/out/port/E120/port.json)
  at refuseUnmapped (emu/src/fw/model.mjs:49:9) ← NavLab.software_timer_init (emu/src/lab/display.mjs:738:5)
```

`play.mjs`（GUI 播放器 + HTTP 输入接口）在 E120 上能完整开机并进菜单，所以用它。`refs/` 未改一个字节（只是读它、用 `node` 跑它；`find refs -newermt "2026-11-16 00:00"` 为空，所有输出都写到 `.tmp/` 与 `docs/`）。

### 5.2 启动命令行（**带 `--patch`**）

```bash
# 英文 UI
cd refs/om-emu-main && node emu/bin/play.mjs --model E120 --lang en --no-browser --nvram off \
  --start shooting --port 9569 \
  --patch G:/em10fw/build/B36_ui_rename.omemu.json \
  --out G:/em10fw/.tmp/final_en

# 中文 UI
cd refs/om-emu-main && node emu/bin/play.mjs --model E120 --lang zh-CN --no-browser --nvram off \
  --start shooting --port 9570 \
  --patch G:/em10fw/build/B36_ui_rename.omemu.json \
  --out G:/em10fw/.tmp/final_zh
```

两次启动的首行日志（证明补丁确实进了执行镜像，且资源块 sha 变了）：

```
play: patched firmware: 8 patches (58 bytes changed) from G:/em10fw/build/B36_ui_rename.omemu.json; resource block sha256 23d9460310e315ce (stock f12ebf2598496f11)
play: http://127.0.0.1:9569/?t=<token>
```

`/api/session` 也回报 `patch.blocks[0] = {block:"resource", name:"blk01460000.OE.0101.bin", patches:8, sha256:"23d94603…", stock_sha256:"f12ebf25…"}`。
（`stock_sha256` 是 emu 对资源块算的哈希，不等于 block 文件整体 sha256 —— 它只覆盖资源记录部分。）

### 5.3 进菜单的按键序列（实测）

`MENU` 打开 Shooting Menu 1（焦点在左侧标签栏）→ `RIGHT` 进条目列表 → `DOWN DOWN` 到第 3 行 Picture Mode → `OK` 进列表。

> 踩坑：直接从标签栏按 `DOWN` 会切标签页（会误进 Playback Menu）；回相机 1 标签要先 `LEFT` 再 `UP UP`。

### 5.4 截图证据（`docs/firmware/beta/ui-rename/`）

| 文件 | 内容 | 大小 | sha256（前 8 位） |
|---|---|---|---|
| `B36_stock__picmode_en.png` | **原版**英文 UI：i-Enhance / Vivid / Natural / Muted / Portrait | 18,518 B | `e200ece3…` |
| `B36_ui_rename__picmode_en.png` | **B36** 英文 UI：i-Enhance / **PUNCH / REAL / SOFT / GLAMOUR** | 18,697 B | `0739057f…` |
| `B36_stock__picmode_zh-CN.png` | **原版**中文 UI（`--lang zh-CN`）：i-Enhance / Vivid / Natural / Muted / Portrait（中文固件里这几个词本来就是英文） | 18,651 B | `18fbba04…` |
| `B36_ui_rename__picmode_zh-CN.png` | **B36** 中文 UI：i-Enhance / **浓艳 / 自然 / 柔和 / 人像** | 18,578 B | `2a04cd72…` |
| `B36_ui_rename__lv_en.png` | B36 英文 UI 的 LV 拍摄屏（风格名不显示文字、只剩图标 ⇒ 无残留旧名） | 19,187 B | `692333b9…` |

对照：中文 UI 里 **原版就是英文名**（Vivid/Natural/Muted/Portrait），所以 B36 的中文包是"从英文变中文"，视觉差异一次就能看出来。

补充实测（"只改名字"的旁证）：同样按键序列下，B36 与 stock 的"拍摄菜单 1 / 影像风格行"截图 sha256 **完全相同**（`c05f7000…`）；选中第 4 项后该行显示的是一个**图标码**（`5↗`），与 stock 逐字节同图 ⇒ 改名没有影响设置项、图标与选中逻辑。

## 6. 风险与未验证项

1. **真机显示（未验证）**：emu 用固件自己的字形与排版，TFT 也是 720×480，理论上与真机一致；但真机若在某些界面用更窄的栏宽，`GLAMOUR`（7 字符）仍可能挤压/换行。风险低，但只能真机确认。
2. **Super Control Panel（SCP）未验证**：emu 里按 `INFO` 是**全黑 5,606 B**（SCP 不渲染），所以无法判断 SCP 上的风格名是否也显示、是否来自另一条字符串。§2.5 列出的 `@A07A@Vivid`（sid 595）那一组是最可疑的"第二处引用"，本包**没有改**。
3. **EXIF 未验证**：EXIF 的 PictureMode 一般是数字代码（不是这条字符串），但若某个字段存的是字符串副本，仍会显示旧名。要真机拍一张 RAW/JPEG 用 exiftool 看。
4. **只覆盖 2 种语言**：enu + chs 已改并验证；cht 与其余 32 种语言**未改**（切到别的语言会看到原名）。想全覆盖必须逐语言核对同 sid 的语义（见 §3 末尾的例子），不能批量。
5. **没改的其它同义串**：`@A07A@Vivid`(595)/`@A07B@Natural`(612)/`@A07C@Portrait`(596)/`@A094-96@…` 之外的其他副本、以及 `Vivid@A037@`、`Clear & Vivid` 等帮助文案仍是原名。这在本包验证到的界面里**不显示**，但别的界面（SCP / 帮助 / 艺术滤镜）可能用到。
6. **emu 的能力边界**：om-emu 只证明"这些字节进了执行镜像、界面按固件的字形画出来了"，**不证明** CMOS/ISP 成像、AF、存储等，也不是可引导性测试。
7. **"改了 8 处而不是 175 处"**是刻意的：见 §3 末尾，改全部会把帮助文本/别国语言/艺术滤镜名一起改坏。

## 7. 最小真机验证方案（只有真机能回答的部分）

1. 卡根目录保留官方 `E1200001.BIN`；把 `build/B36_ui_rename.BIN` 复制为 `I:\DCOLYMP\E1209999.BIN`，按住 `OK` 开机（橙灯常亮 = 擦写，2 Hz 闪 = 成功）。
2. `MENU` → 拍摄菜单 1 → 影像风格 → 看第 2…5 行是否为 `PUNCH / REAL / SOFT / GLAMOUR`。
3. 菜单语言切到"简体中文"再看一次 → 应为 `浓艳 / 自然 / 柔和 / 人像`。
4. 按 `INFO` 开 SCP → 确认风格名那一格显示什么（这一步专门查 §6.2 的"第二处引用"）。
5. 拍一张 RAW+JPEG，`exiftool -PictureMode -a` 看 EXIF 里是数字还是旧名（§6.3）。
6. 回滚：删掉卡上的 `E1209999.BIN` 即恢复出厂行为（不改任何持久设置）。

## 8. 复现物与文件清单

| 路径 | 说明 |
|---|---|
| `build/B36_ui_rename.BIN` | 本包（8 处等长替换） |
| `build/B36_ui_rename.omemu.json` | 给 om-emu 的同一批补丁（`--patch` 用） |
| `docs/firmware/beta/ui-rename/*.png` | §5.4 的 5 张截图 |
| `.tmp/uistr/probe_occ.py` | 探针：把 enu 记录内**所有**字节匹配处打等长标记 |
| `.tmp/uistr/probe_marks.py` | 探针：每处打**不同**标记（`V1…/N1…/M1…/P1…`），用于"哪一行用哪一条"定位 |
| `.tmp/uistr/build_final.py` | 出包脚本：读 spec JSON → 校验等长 → 调 `mkpatch` |
| `.tmp/uistr/final_spec.json` | 本包的 spec（8 条 sid → 新串） |
| `.tmp/uistr/probes/` | 各轮探针包（`B36p_*`、`B36p2_*`、`B36p3_occ`、`B36p4_marks`、`B36c_*`、`B36v1_*`）+ 同名 `.omemu.json`，仅作证据保留 |
| `.tmp/playout*/pm_*.png` | 各轮探针截图（`pm_marker`=标题/Monotone 变了、`pm_all`、`pm_occ`=全变 W、`pm_marks`=V9/N5/M2/P9） |
