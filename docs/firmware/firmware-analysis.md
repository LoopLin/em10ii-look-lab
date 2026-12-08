# E-M10 Mark II（E-M10 II）官方固件 v1.4 结构分析

- 分析对象：`stock/OLY_E_120_1400_0000_0000.BIN`
- 大小：69,599,232 B（0x4260000）
- SHA-256：`ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`
- 发布日期：2019-03-07；model_id 1200（0x04B0）；version 0x1400（v1.4）；CPU：MN10300 系列（松下），Olympus 自研固件平台
- 本文所有地址，除特别注明「容器地址 / 文件偏移」外，均为**分析地址**（= 运行期 SDRAM 地址，主块加载基址 `0x60021020`）
- 结论均可在本目录用 `tools/` 下脚本复现；文中标注「未验证」的条目未做真机验证（loader、section 结束表与可写空间已在 §4 用反汇编/实测确认）。

---

## 0. 一页结论

1. **容器格式已完整、逐字节验证**：三个组件、32 B 头 + payload + 32 B 尾，每字节取反 + 16 字节 lane 置换，`sum32(header)+sum32(payload)+sum32(trailer) == 0`，重新封装后 SHA-256 与原件完全一致。
2. **主代码块（kind 0x100）是 MN10300 代码镜像**，加载基址 **`0x60021020`**（与 PEN-F、E-M5 II、E-M1 II 同代同址），**不是**容器里的 0x40300000。映射规则：`RAM = 0x60021020 + (容器地址 − 0x40300020)`。
3. 主块 payload 21,364,672 B 中，**前 0x10E6FE0（17,723,360 B）是真实镜像**，其余 0x378FE0（3,641,312 B）是 **0xFF 空白填充**（不是数据、不是压缩流）。
4. **8 段 section 描述符表在 `0x60026cd0`**，12 B/条 `{dst, src, dst}`，源、目的地址严格链式连续，8 段合计 0xFD8000，覆盖 `0x60130000–0x61108000`；基区 `0x60021020–0x60130000`（0x10EFE0）由启动代码/首段隐式装载。
5. **固件更新流程就在主块里**：`DCOLYMP` 目录 + `E120????BIN` 文件名族（同族还有 S/G/H/W/A/M/V/D/T/I/K/N 等前缀，按 TYPE 区分），带 `[firmup]` 日志、`FIRMUP_CHECKSUM_ERROR`、`UPDATE SUCCESS/FAIL`、`REBOOT SYSTEM UPDATE / USER UPDATE` 等字符串。**更新 entry 只看 DCOLYMP 目录和文件名模式，不看 GitHub/CDN**。
6. **画质/色彩子系统完整存在且可识别**：`PictureMode` / `PictureGroup Default|Art|Scene` / `PictureType`、23 个 `COLORTONE_*`（含 `GRAINY_FILM`、`COLOR_CREATOR`、`PARTCOLOR`、`VINTAGE`）、`color_tone: ROUGH_MONOCHROME|PARTCOLOR`。但注意：这些是**定长 20 B 名字槽**，不是 UI 文本；画质模式的 UI 文案在 **block1**，行为入口在 block0 的**设置注册表**（表 A 93 条菜单项，表 B 646 条 `{values_ptr, alt_ptr, (elem<<16)|byte_len, flags, sid}`）。**静态的 id→label 绑定不存在**，绑定在 UI 代码运行时完成（见 §6.1.1）。
7. 历史 xdel.ru 补丁（v1.4 改 12 字节 @ 文件偏移 0x50d52b）落在 **`0x6052E52B`**，位于 section 3（`0x603F0000–0x60673000`）内 —— 说明该 section 是「可打补丁的应用层」，与我们的目标区域一致。
8. 三块组件的角色（按内容判断，非官方命名）：block0 = 主 CPU 代码（offset 0 就是复位/启动代码）；block1（kind 0x101，27.3 MB）= **OSD/语言/字体**，70 条目录里 34 份 UTF-16LE 菜单串表 + 34 个位图字库 + 2 个巨型字形体，尾部 8.8 MB 全零；block2（kind 0x106，21.0 MB）= **图片 + 参数表**，7 个子目录/370 叶、29 张真 JPEG（13 对白/黑面板遮罩 + 3 张纯白）、512 B–2 KB 数值表，尾部 2.0 MB 全零。
9. **离线验证台已建立**（§11）：flatpanda/om-emu 的 E120 适配与本机 stock 同一 sha256，原版与「打过补丁」的镜像都能跑完 TFT/EVF 两条 GUI 路径；补丁有 sha256 证据。改固件从此可以「模拟器先过，再谈真机」。

---

## 1. 文件与容器

### 1.1 顶层布局

| # | 容器偏移 | kind | 容器地址 | payload 大小 | 文件名（工具导出） | 判断 |
|---:|---:|---:|---:|---:|---|---|
| 0 | 0x0000000 | 0x0100 | 0x40300000 | 21,364,672 | `00_0100_40300020.decoded.bin` | 主 CPU 代码 |
| 1 | 0x1460000 | 0x0101 | 0x41760000 | 27,262,912 | `01_0101_41760020.decoded.bin` | OSD / 语言串表 / 位图字库 |
| 2 | 0x2E60000 | 0x0106 | 0x43160000 | 20,971,456 | `02_0106_43160020.decoded.bin` | 面板 JPEG + 数值参数表 |

- 文件到 block2 结束处正好收尾：0x2E60000 + 32 + 0x13FFC0 + 32 = 0x4260000 = 文件长度。最后 64 B 是「block2 payload 的最后 32 B（0xFF 填充）+ block2 自己的 trailer（32 B OE 记录 `4f4512000000000000001643c0ff3f01001000000601000000000000ffc4e9a6`，checksum 0xffc4e9a6）」，**不是额外的 footer**。
- 三个 block 的头/尾 28 B 相同，尾 +28 是 checksum word；header 中 +12 payload 大小、+20 kind、+2 model（0x04B0），+8 是容器地址。

### 1.2 混淆与校验（`tools/oly_container.py`）

- 解码：每字节 `^0xFF`，再按 16 字节一组做 lane 置换 `(1,3,0,2,6,4,7,5,11,10,9,8,13,14,12,15)`；编码为逆过程。
- 校验：`sum32(header) + sum32(payload) + sum32(trailer) & 0xFFFFFFFF == 0`，`sum32` 为 32 位小端字累加。
- 实测：`roundtrip_identical=true`，回封 SHA-256 与源文件一致（见 `analysis/manifest.json`）。
- 结论：**可以做「同长度 payload 修改 + 重算 trailer checksum」的包**；这正是 E-P7/PEN-F 文档描述的打补丁方式。改长度需要重排偏移，风险更高，暂不建议。

---

## 2. 地址空间与加载模型

### 2.1 两套地址

| 空间 | 范围 | 含义 |
|---|---|---|
| 容器/闪存逻辑地址 | 0x40xxxxxx | 文件里的「闪存地址」，payload 起点 0x40300020（block0） |
| 运行期 SDRAM（cached） | 0x60xxxxxx | 代码实际执行地址，主块基址 **0x60021020** |
| 运行期 SDRAM（uncached） | 0xA0xxxxxx | 同地址 + 0x40000000，供 DMA 使用（PEN-F/E-P7 文档） |
| On-chip RAM | 0x47000000–0x47001FFF | 启动辅助代码/栈（PEN-F 文档；E-M10 II 未验证） |

**映射规则（实测成立，误差 0）**：

```
RAM = 0x60021020 + (容器地址 − 0x40300020)
```

验证点：

| 容器地址 | payload 偏移 | 计算 RAM | 实测 RAM |
|---|---:|---|---|
| 0x4040F000 | 0x10EFE0 | 0x60130000 | 0x60130000（section 1 目标） |
| 0x413E3000 | 0x10E2FE0 | 0x61104000 | 0x61104000（section 8 目标） |
| 0x413E7000 | 0x10E6FE0 | 0x61108000 | 镜像末尾（其后全 0xFF） |

同一规则在 PEN-F 上也成立（section 3：src 0x407b1800、dest 0x60432800、base 0x60021020、payload 起点 0x403a0020 → 差值同为 0x4117E0）。

### 2.2 基址的独立佐证

- `refs/em10-fw__tools_findbase.py`（cmdada）在本块上得 **0x60021020，2284/3000** 命中（mov-imm32 立即数与字符串偏移之差的众数）。
- cmdada `entry-points.txt`：E-M1 = 0x6DAF1020；**E-M5 II / E-M1 II / PEN-F = 0x60021020**。E-M10 II 与后三者同代，吻合。
- 所有 `0x60xxxxxx` 指针、字符串、section 表都落在这个基址下且自洽（见 §2.3）。

> 注意：`analysis/manifest.json` 里的 `container_payload_address` 只是容器内偏移，**不能**当反汇编装载地址。

### 2.3 section 描述符表（本机型，新增定位）

位置 `0x60026cd0`（文件偏移 0x5CB0），**8 条 × 12 B**，小端：

```
{dst_u32, src_u32, dst_u32}     # 第 3 字段与第 1 字段相同（cached 别名；若为 uncached 应为 0xA0xxxxxx）
```

| # | dst (RAM) | src (容器地址) | 长度（=下一条 dst − 本条 dst） | 十进制 |
|---:|---|---|---:|---:|
| 1 | 0x60130000 | 0x4040F000 | 0x0E0000 | 917,504 |
| 2 | 0x60210000 | 0x404EF000 | 0x1E0000 | 1,966,080 |
| 3 | 0x603F0000 | 0x406CF000 | 0x283000 | 2,633,728 |
| 4 | 0x60673000 | 0x40952000 | 0x79D000 | 7,983,104 |
| 5 | 0x60E10000 | 0x410EF000 | 0x200000 | 2,097,152 |
| 6 | 0x61010000 | 0x412EF000 | 0x0F0000 | 983,040 |
| 7 | 0x61100000 | 0x413DF000 | 0x004000 | 16,384 |
| 8 | 0x61104000 | 0x413E3000 | 0x004000 | 16,384（推得） |
| 合计 | 0x60130000→0x61108000 | 0x4040F000→0x413E7000 | 0xFD8000 | 16,613,376 |

- 链条自洽：`src_i + len_i == src_{i+1}` 且 `dst_i + len_i == dst_{i+1}`，逐条精确成立 —— 这是判断「表从哪开始、到哪结束」最硬的证据。
- **换算常量：`RAM = flash 逻辑地址 + 0x1FD21000`**，等价于 `RAM = 0x60021020 + file_offset`，因为 `0x60021020 − 0x40300020 = 0x1FD21000`。之前「0x20 口径差」就是「容器地址 0x40300000 vs payload 起点 0x40300020」的差，两种写法一致。表格本身也出现在 file 0x5CB0（= RAM 0x60026cd0）。
- 表后紧跟（0x60026d30 起）一串模块/区段短名：`adj, adj_slf, alb, api, app, aud, bas, buf, cal, cam, dmg, demo, exif, exp, fcs, file, fot, img, imgdma, lens, mec, movp, osd, pc, per, pix, play, prm, ...`（按字母序）。它们像是 section/组件名表，但**表项与名字的对应关系尚未确认**（未验证）。
- 基区 `0x60021020–0x60130000`（0x10EFE0 = 1,109,984 B）没有对应描述符 —— 推测由 boot 代码/首段直接装载（PEN-F 也有类似「基区常驻」结构）。**这是打补丁最关心的空白：需要确认它是否被后续 section 覆盖或重载。**
- 与同代机型对照：PEN-F 的 section 3 描述符在 `0x60026d94`（本机该地址落在名字表里，说明两机布局相近但表位置不同）；E-P7 在 `0x60027068`。OM-3 的描述符表在 `0x60029b28`，十条 12 B 表项，长度来自独立的 end selector `0x60045e6c`。
- **本机 loader 已反汇编定位**：`0x60042082`（见 §4.2），配套「section 结束地址表」在 `0x6004200D`（§4.3）；E-P7 的 loader 是 0x600457e7（置位 0xa272e420 的 bit(id−1)），可作模式参照。仍未确认的是它调用的三个子函数、实际装载顺序与 loaded-bit 位置。

### 2.4 镜像覆盖范围

- 有效镜像：payload[0 : 0x10E6FE0]，即 17,723,360 B，映射到 `0x60021020–0x61108000`。
- 尾部：payload[0x10E6FE0 : 0x145FFC0] = 3,641,312 B，**全 0xFF**（逐 256 KiB 统计：zero=0%，熵≈0，单符号 0xFF）。这是擦除态填充，**不是**资源、也不是压缩数据。
- 结论：主块 = 「代码/数据镜像 17.7 MB + 0xFF 填充 3.6 MB」。镜像内部仍嵌有 JPEG/BMP/RIFF（见 §3），说明资源就在代码块里、按逻辑地址访问，而不是单独组件。

---

## 3. 三块组件内容画像

统计来自 `tools/fwscan.py`（只读）：

| 指标 | block0 主代码 | block1 (0x101) | block2 (0x106) |
|---|---:|---:|---:|
| 大小 | 21,364,672 | 27,262,912 | 20,971,456 |
| 熵均值 | 4.51 | 2.54 | 2.55 |
| 零字节占比 | 14.4% | 48.3% | 61.3% |
| 可打印 ASCII | 22.4% | — | — |
| 嵌入 JPEG（0xFFD8FF） | 4（JFIF 1） | 0 | **209 个 SOI，其中 29 个真 JPEG**（2026-12-05 复核：解扰后 `0xFFD8FF` 计数 209；旧值 229 计数口径有误）（baseline 4:2:2，其余 180 个是数值数据里的巧合字节） |
| 嵌入 BMP | 214 | 107 | 14 |
| RIFF/WAVE | 61 / 60 | — | — |
| 目录区 | 无（代码/数据镜像） | 0x0 起 70 条记录 | 0x400 起 7 条记录（**递归目录树**） |
| 数据止点 | — | 0x1190000（其后 8.8 MB 全零） | 0x1214000（其后 2.0 MB 全零） |

- **block1 = OSD / 语言 / 字体资源（确认）**，不含任何压缩图像（JPEG/BMP/PNG/TTF magic 全 0）：
  - 目录 0x0–0x460（70×16 B），数据从 0x800 起首尾相接，止于 0x1190000（绝对 0x428F0000）；其后到块尾 **8,847,296 B 全零**（熵 0、zero 1.000）—— 改字库/加字符串的现成空间。
  - 条目 1–34 = **34 份 UTF-16LE、NUL 分隔的菜单串表**，对应语言：保/简中/繁中/捷/丹/德/希/**英**/西/爱沙/芬/法/克/匈/印尼/意/**日**/韩/立/拉/马/荷/挪/波/葡/罗/俄/斯洛/斯文/塞/瑞典/泰/土/乌。英语表（条目 8）`0x7F4400`、140,800 B、**2632 条**；中文表（条目 2）`0x741400`、71,168 B、2631 条；34 张表逐条一一对应（同一 ID 的多语言翻译）。
  - 串表结构：`25@REC` → `MF` → `RAW@A01A@` → `Preview` → `@A02D@` → `@A000@ Home` → 语言自称 → 按字母序 UI 串；`@A0xx@` 是行内参数占位符。
  - 条目 35–68 = 34 个位图字库：其中 4 个是「每字 0x800 B」的大字模/图标集（带递增的 LE u32 RAM 指针表，指向 0xA2–0xA4 段），其余 29 个 18,944–32,768 B、128 B/字（32×32 1bpp，148–256 字位）= ASCII 字库。
  - 条目 0（0x800，7,453,696 B）与条目 69（0xD57A00，4,425,216 B）是两个巨型字形体；**CJK 字模只能在这里，但索引方式未破**（无 {w,h,ptr} 头表、无单调指针表；条目 69 是 6 字节记录流 `07 10 | 44 15 | 44 10`，首字恒 0x1007）。
  - 条目 0 尾部 0x71B8D6 起有 34 条 0x4E 步长的 UTF-16 字库名：`OlympusLanguage_{jpn,enu,fra,deu,esp,chs,cht,kor,ptg,ita,rus,csy,nld,sve,dan,nor,fin,hrv,slv,hun,plk,ell,sky,trk,lvi,eti,lth,ukr,srb,tha,rom,bgr,msl,ind}tft`。
  - `/////////%` 是假象：集中在条目 0 的 0x012040 一带，是 2bpp 字模里 0x2F 字节的连续巧合（0x2F run 最长 574 字节）。
  - 日语用 UTF-16（条目 17），不是 Shift-JIS。
- **block2 = 图片 + 参数表（确认）**：
  - 7 个顶层条目全是子目录 → 递归 8 个目录、370 个叶子；数据止于 0x1214000（绝对 0x44361400），尾部 2,015,232 B 全零。
  - **29 张真 JPEG**（全部 baseline 4:2:2、8 bit，12,566–588,708 B），尺寸 640×480 / 1024×576 / 1024×688 / 1024×768 / 1280×720 / 1920×1080 / 768×768 / 576×768 / 4096×256 / 2496×1536 / 2496×1920 / 3456×3456 / 4608×2592 / 4608×3072 / 4608×3456 —— **13 对同尺寸 + 3 张单张**。
  - 全分辨率解码后不是照片：每张是「白底 + 中间黑色圆角矩形面板」，其对偶是「黑底白面板」——成对＝正/反两版；`4096×256` 与 `2496×1920` 整幅纯白。结论：**面板/遮罩素材**，按 13 种分辨率各给一对。菜单背景/SCN/ART 示例图不在本块，推测在缺失的组件 0102（图片块）。
  - 0x800000 之后是 512 B–2 KB 的定点/浮点参数表（含 BE float、Q14 0x3F80=1.0、0x4000=0.5、−0.0785），以及 `dir[356]` 18 个以 `ff e1 f3 ff ff ff 44 07…` 开头但无 SOS 的私有容器（不是可用 JPEG）。
- **block1/2 的目录格式**（实测，LE）：16 B/条 = `{u32 addr(LE), u32 size, 8 B 0}`；`addr` 是「容器基址 + 文件偏移」，链条连续。block1 首条 `(0x41760800, 0x71BC00)`，block2 首条 `(0x43160400, 0x7FFC00)`。
- **组件基址交叉引用表**：主块 `0x532E0` 起是 19 字节定长记录表（0x53319/0x5332C/0x5333F… 步长 0x13），每条尾部 LE u32 是组件基址：0x40060000、0x400C0000、0x400E0000、0x40100000、0x40120000、0x40140000、**0x40300000（主块）**、0x46260000、**0x41760000（block1）**、**0x47560000（声音，本包缺失）**；同构第二处在 0x276800 一带。主代码按「组件基址」整体访问资源，**未发现对块内条目绝对地址的引用**。
- 浮点假阳性提醒：`00 00 00 40`(2.0)、`00 00 10 42`(36.0)、`00 00 c8 41`(25.0)、`00 00 24 40`(2.5625) 会伪装成逻辑地址（0x41xxxxxx），搜 0x41800000/0x40240000 一类地址时必须先排除。

---

## 4. 启动与 section 装载（现状与缺口）

### 4.1 已确认

- 主块基址 0x60021020、8 段 section 表（§2.3）、目的/源链、镜像末尾。
- **偏移 0 是复位/启动代码**（`fa fc ff f0 cb cb f8 fe …`），不是向量表：0x88 起即往 0x60030020/48/50/58/60/68/70 写初值；`0x600210E9` 装栈 `SP=0x47000FFC`（与 E-M10 I 同值）。
- **启动三段 flash→DRAM 复制**（目标写非缓存别名）：`0x4030F000→0xA0030000`(0x60030000)、`0x404AF000→0xA15DC540`、`0x404EB000→0xA1618540`。
- 小包在 `0x6002F020`（file 0xE000），长度 **0x648**（与 PEN-F 同字节数）：头两个函数指针 0x600243E0/0x600243E4、{u16 len,u16 id} 记录、0xE040 起升序地址表；**目标 DRAM 地址未定位**（PEN-F 是 0x61170FE0）。
- **section loader 已定位**：函数在 `0x60042082`，直接引用表基址 `0x60026cd0`（4.2）。
- **section 结束地址表已定位**：`0x6004200D` 的 8 路分支，返回每段的结束地址（4.3）。
- 更新服务、画质子系统等字符串都在镜像内（见 §5、§6）。

### 4.2 section loader（装载序列在 0x60042082 附近，反汇编证据）

> 2026-11-09 晚修正：这段代码在 `0x60042062` 起的一个**无 movm 开场**的函数体里，
> `0x60042082` 不是函数入口；全镜像已解析的 418,182 条 call/jmp 没有一条指向它，
> 所以它多半是表/函数指针调用的目标或某个入口 + 偏移。装载算法本身（下表）不受影响。
> 调用目标已用修正后的 `cia + signed(dN)` 解出（括号里为调用点）：

`tools/mn10300_dis.py`（已修正 32 位立即数与 d16 位移为小端）反汇编：

```
60042082  FC A4 3C 80 C1 A1   mov  (0xa1c1803c),d0    ; 装载请求号/计数
60042088  85 01               mov  0x1,d1
6004208A  F1 04               sub  d1,d0
6004208C  87                  mov  d1,d3
6004208D  F2 93               asl  d0,d3             ; d3 = (n-1)<<1
...
600420A8  F1 EA               mov  d2,a2
600420AA  BA 07               cmp  0x7,a2             ; id 0..7?
...
600420CD  CD 40 FF 00 00      call 0x6004200d,[],0x0 ; section 结束地址 getter（4.3）
600420D2  DD 6E D5 03 00 80 04 call 0x6007f640,[d2],0x4
600420DB  F9 16 0C            mulqu udfu01 0xc,d2    ; d2 = id*12
600420DE  FC C2 D0 6C 02 60   add  0x60026cd0,d2     ; ← 表地址是编译期常量
600420E4  F1 E8               mov  d2,a0
600420E6  F8 00 08            mov  (8,a0),d0         ; 读记录 +8（= 目的地址）
600420E9  DD 57 D5 03 00 80 04 call 0x6007f640,[d2],0x4
600420F0  42 18               mov  d0,(24,SP)
600420F2  80 01               mov  0x1,d0
600420F4  F8 92 1C            movbu d0,(28,SP)
600420F7  DD 5F EF 03 00 00 00 call 0x60081056,[],0x0
600420FE  3C                  mov  SP,a0
600420FF  20 0C               add  0xc,a0
60042101  DD 74 EA 03 00 F0 38 call 0x60080b75,[d2,d3,a2,a3],0x38
```

要点：

- `0x60026cd0` 以立即数形式写死在代码里，不经过重定位表 → 改表位置必须同时改这里的常量（目前不需要改）。
- 索引算法是 `id*12 + 0x60026cd0`；读记录的第 3 个字段（+8）作为目标地址，与 §2.3 的 `{dst, src, dst}` 解释一致。
- 随后三次调用（0x600420E9 / 0x600420F7 / 0x60042101）构成「准备参数 → 拷贝 → 登记」；
  目标分别是 `0x6007F640`（取目标字，出现两次）、`0x60081056`、`0x60080B75`（带 `[d2,d3,a2,a3]` 保存的 0x38 字节栈帧调用）。
- 它位于基区（0x60021020–0x60130000），是 boot 直接装载的代码，早于 section 1 运行。

### 4.3 section 结束地址表（0x6004200D）

```
6004200D  A0 01   cmp 0x1,d0
6004200F  C8 20   beq 0x6004202f
...
6004202F  FC CC 00 90 1C 60  mov 0x601c9000,d0   ; id=1
60042035  CA 38              bra 0x6004206d
...
6004206D  F0 FC              rets
```

| id | 结束地址 | 0x800 对齐 |
|---:|---|---|
| 1 | 0x601C9000 | ✓ |
| 2 | 0x603D8000 | ✓ |
| 3 | 0x60662000 | ✓ |
| 4 | 0x60DA5000 | ✓ |
| 5 | 0x60F8A800 | ✓ |
| 6 | 0x610F2000 | ✓ |
| 7 | 0x61100000 | ✓ |
| 8 | 0x61104000 | ✓ |

与实测内容终点对照（每段最后一个非 0xFF 字节）：

| id | 实测最后非 FF | 表值 | 说明 |
|---:|---|---|---|
| 1 | 0x6020836C | 0x601C9000 | **不符**：0x601C9000–0x601D0000 是 FF 洞，0x601D0000 起还有 0x3836C 内容；0x6020C000 处另有 `77 77 77 77` 标记。解释待定（section 1 内部可能再分块/二次装载）。 |
| 2 | 0x603D7B04 | 0x603D8000 | 表值 = 内容终点向上对齐 0x800 ✓ |
| 3 | 0x60661FCC | 0x60662000 | ✓ |
| 4 | 0x60DA4E08 | 0x60DA5000 | ✓ |
| 5 | 0x60F8A3D2 | 0x60F8A800 | ✓ |
| 6 | 0x610F1E80 | 0x610F2000 | ✓ |
| 7 | 整段 FF | 0x61100000 | ✓（= 段起点） |
| 8 | 整段 FF | 0x61104000 | ✓（= 段起点） |

id 2–8 的七个值与「内容终点向上取整到 0x800」逐字节吻合，这不是巧合 —— 该表就是装载器的「section 内容结束」getter（与 E-P7 的 end getter 0x60045786 同一设计）。

### 4.4 各段尾部可写空间（补丁落点，实测）

| section | 区间 | 尾部 0xFF 字节数 | 备注 |
|---:|---|---:|---|
| 1 | 0x60130000–0x60210000 | ~15.5 KB | 尾部还有 4 字节 `77 77 77 77` 标记 |
| 2 | 0x60210000–0x603F0000 | 99,580 | |
| 3 | 0x603F0000–0x60673000 | 69,684 | 历史 12 字节补丁在此段 |
| 4 | 0x60673000–0x60E10000 | **438,776** | 最大可写区 |
| 5 | 0x60E10000–0x61010000 | **547,886** | 最大可写区 |
| 6 | 0x61010000–0x61100000 | 57,728 | |
| 7 | 0x61100000–0x61104000 | 16,384 | 整段为空 |
| 8 | 0x61104000–0x61108000 | 16,384 | 整段为空 |

含义：section 4 + 5 合计约 986 KB 的擦除态空区，足够放一个小型 LUT 引擎（3D LUT 插值 + 读 SD 卡）或一张 33³ 的 LUT 表；section 6/7/8 适合放少量胶水代码。前提是这些空区不被运行期当作堆/栈使用（未验证）。

### 4.5 仍未确认

- 入口点与 reset 向量（MN10300 复位后从哪里取 PC）；
- 基区 0x60021020–0x60130000 的装载者（boot ROM / 首段拷贝）；
- section 实际装载顺序（PEN-F 是 1,7,2,3,4,5,6,8,9；本机未验证）；
- section 装载后的 loaded-bit 位置（PEN-F 用 0xa272e420 的 bit(id−1)）；
- loader 三次调用的具体目标（call 目标需要更完整的解码器）；
- section 1 结束值 0x601C9000 与实测内容终点 0x6020836C 的差异。

---

## 5. 固件更新机制（从字符串与同代文档还原）

主块内 `0x60F6E868` 起是 FIRMUP 服务的字符串簇（分析地址）：

```
0x60F6E868  DCOLYMP
0x60F6E874  [firmup]File Init Err.
0x60F6E88C  S120????BIN
0x60F6E898  E120????BIN      ← 主固件（本机）
0x60F6E8A4  G120????BIN
0x60F6E8B0  H120????BIN
0x60F6E8BC  W120????BIN
0x60F6E8C8  A120????BIN
0x60F6E8D4  M120????BIN
0x60F6E8E0  V120????BIN
0x60F6E8EC  D120????BIN
0x60F6E8F8  T120????BIN
0x60F6E904  I120????BIN
0x60F6E910  K120????BIN
0x60F6E91C  DATE????BIN
0x60F6E928  PICTURE1JPG
0x60F6E934  PICTURE2JPG
0x60F6E940  F???????BIN
0x60F6E94C  N120????BIN
```

配套日志/状态串：`[firmup]mount_ok`、`[firmup]...Binary file Hakken !!!!!`、`[firmup]...read file_size =`、`[firmup]SCPU Init Err.`、`[firmup]REBOOT SYSTEM UPDATE.`、`[firmup]REBOOT USER UPDATE.`、`[firmup]RebootFlag = 0x`、`UPDATE SUCCESS`、`UPDATE FAIL`、`[firmup]...FIRMUP_CHECKSUM_ERROR`、`[firmup] same result of the comparison.`、`[firmup]TYPE_FIRMUP_USR/SYS`、`TYPE_LENS/STB/LANG/SOUND/C3D/PIC/GPS/PSES/GPSMOD/FIRMUP_DATE/FIRMUP_CHECK/FIRMUP_USBUP/DEFAULT`、`...usr_checksum_error`、`OLY or O...`。

同代机型验证过的行为（PEN-F/E-P7 文档，**本机未实测**）：
- 开机按住 OK 进入更新；扫描 `DCOLYMP\E120????.BIN`，取十六进制后缀最大的文件（`E1209999.BIN` 优先于 `E1200000.BIN`）；
- 校验：header 形状、model（0x04B0）、每个组件 checksum；**不读版本号**，同版本/降级都接受；
- 写入顺序固定、主块最后；每块整块擦写并回读；无回滚；
- LED：常亮=读写中，约 2 Hz 闪=成功，快闪/无常亮=拒绝且未写。

**本机代码里的第二层校验证据（block0 结构地图）**：`[firmup]` 模块在 file `0xE97A00–0xE98B00`（代码 0x60EB8A00–0x60EB9B00）包含 `FIRMUP_CHECKSUM_ERROR`（引用 0x60EB8AD9）、`usr_checksum_error`（0x60EB8F28）、`checksum_error`（0x60EB9A6B）、`DeScramble`（0x60EB9A2E）、`write_flash_error`（0x60EB9AB7）；上层 `Execute_FirmwareUpdate`（引用 0x6084DDA4）、`Check_FirmwareUpdate`（0x6084DF2A），并有 "same result of the comparison." → 存在**同版本跳过**逻辑；usr/system 两条错误路径 → 分区各自校验。`md5` 有 13 处（0x60EAD3…、0x109FFCC…），未定位到函数；**未找到 RSA/ECDSA/SHA-256 常量**，但也未穷尽 ⇒ 目前只能说「没有显式非对称签名证据」。

对本项目的直接含义：
1. **更新入口不需要改**，只需生成 `E120????.BIN` 放进 `DCOLYMP/`。
2. 包可以是**全量三块**，也可以只含被改的组件（同代文档说子集可行、main 必须最先）；保守做法是全量。
3. 文件名后缀决定「谁优先被选中」，与版本号无关 —— 便于迭代。

---

## 6. 画质 / 色彩子系统（补丁落点）

### 6.1 已定位的字符串与枚举

| 地址 | 内容 | 说明 |
|---|---|---|
| 0x6061F7EB | `PictureMode` | 画质模式名 |
| 0x6061F7F7 / 0x6061F80D / 0x6061F81F | ` PictureGroup Default` / `...Art` / `...Scene` | 画质模式分组 |
| 0x6061F842 | `PictureType` | 类型字段 |
| 0x60620B41 | `color_tone:       ROUGH_MONOCHROME` | 色彩变换日志 |
| 0x60620CC3 | `color_tone:       PARTCOLOR` | 同上（局部色彩） |
| 0x60ADB116 起 | `colorTone` + **23 个 `COLORTONE_*`** | 核心枚举，见下 |
| 0x60ADCF6B 起 | 同一组 `COLORTONE_*`（无前缀） | 第二份（运行期/调试表） |
| 0x60ADB394 | `COLORSPACE_SRGB` / `COLORSPACE_ADOBE_RGB` | 色彩空间 |
| 0x60621F3F 起 | `--PictureGroup : %x`、`--PictureType : %x`、`--PictureMode : %x`、`-ColorTone : %x`、`-Tone : %x`、`-ToneRev : %x`、`-SaturationLevel : %x`、`-Saturation : %x`、`tryIndex`、`-NoisesprsIndex`、`MemImgType`、`NoiseEffectId`、`FadeinEffectTime` | 一组「转储画质参数结构体」的调试打印 |
| 0x606220A1 / 0x606220B9 / 0x606222E2 | `Contrast` / `Saturation` / `Saturation` | 参数名 |
| 0x60622D94 起 | 0x1E/0x18/0x0F/0x0C/0x0A 的系数表 | 疑似各画质模式的色彩矩阵/系数（结构未验证） |

`COLORTONE_*` 完整清单（23 项，按出现顺序）：
`NONE, VIVID, NATURAL, FLAT, PORTRAIT, MONOTONE, IFINISH, POPART, TOY_PHOTO, SOFT_FOCUS, DAYDREAM, GRAINY_FILM, LIGHT_TONE, DIORAMA, CROSS_PROCESS, GENTLE_SEPIA, DRAMATIC_TONE, LIGNE_CLAIR, PASTEL, E_PORTRAIT, COLOR_CREATOR, VINTAGE, PARTCOLOR`

对照 E-M10 II 实际 UI（i-Enhance / Vivid / Natural / Muted / Portrait / 单色 / 自定义），可以发现**固件里保留了一套比 UI 更大的色彩引擎**（含 Grainy Film、Cross Process、Vintage、Color Creator、Partial Color 等）。这与 PEN-F 的情况相同：PEN-F 的 HSL 补丁正是挂在原生 COLOR builder 上，把隐藏能力接出来。

**但要注意这些字符串的真实用途（block0 结构地图的更正）**：

- `ucColorCreatorHue`、`chColorCreatorSat`、`usBayerSaturation`、`Saturation` 等是**定长 20 字节的名字槽**（空格右填充、NUL 结尾），不是 UI 文本，也没有指针表；运行时靠 `base + id*20` 索引。三块：`0x5E4E00–0x5E5700`（113 槽，带 uc/ch/us 类型前缀）、`0x5E9D00–0x5EA100`（51 槽短名）、`0x5F1F00–0x5F2E00`（188 槽，IMGPRO 流水线名）。绝对引用只有 1 处（`chColorCreatorSat` @ file 0x4BAEFC → 代码 0x604DBF09）。
- `OLYMPUS CORPORATION` / `E-M10MarkII` 在 `0x84800–0x84D00` 的 **TLV 描述区**（{u16 tag, u16 len} + payload：tag 0x5DC2 UTF-16 "OLYMPUS"、0x5DE2 UTF-16 "E-M10MarkII"、0x6551 "S0059"、0x661A/0x662A 0x7FFF 与 1E 00 0D 00 表、0x6A19/0x6A29 两条 0x0F 曲线）—— 相机身份/出厂参数，不是菜单。
- **画质模式的 UI 文本不在 block0**：UTF-16 全 0 命中；文本在 **block1**（`i-Enhance` 64 处 / `Vivid` 175 / `Natural` 171 / `Muted` 51 / `Picture Mode` 4 / `ART` 1193 / `Pop Art` 30）。改文案动 block1，改行为动 block0。

### 6.1.1 设置注册表（block0 里真正的「行为」入口）

- file `0x36F000–0x36F744` 共 93 条、每条 20 B：`{功能掩码 0x0040xxxx, 恒 0x600, setting_id, 名字槽指针(步长 0x100), 菜单项数组指针}`；菜单数组共 800 个 u32，值域实测 0..87；93 条按 menu_ptr 递增排列 = 菜单顺序。名字槽内容在镜像里**全 0**（运行时从语言块填）。
- file `0x36F750–0x3729C8` 共 **646 条**、每条 20 B：`{values_ptr, alt_ptr, (elem<<16)|byte_len, flags, setting_id}` —— 与 E-M10 I 的 0x7DC49158 同构，但**第三字是字节长不是 count**：相邻 ptr 差逐条等于前条 low16（0x50/0x80/0x36/0x1C），`count = byte_len/elem`；elem=1 有 450 条、elem=2 有 196 条；flags 以 0x100(419)/0x401(98)/0x500(56)/0x301(21) 为主。值区 `0x6038EAD4–0x6038FF1E`，498 个不同地址、37 组共享（最多 30 条共用一个 ptr）。抽样全是数值区间/枚举斜坡（`0x00800003`=40×u16 0,85,170…3328 即 1/3 EV；`0x0080026A`=0..29），**没有「值→名字」表**。
- **标签索引：`label_id = block1 英语表的「非空串」0 基下标`**（原始 2763 串、非空 2631、空串 132）。判定实验：68 张像 label 列表的表，按原始编号有 59 张落空串，按非空编号 0 次。英语表 `EN[110]=i-Enhance`、`168=Picture Mode`、`275=Vivid`、`276=Natural`、`279=Portrait`、`148=Muted`、`141=Monotone`、`25..34` 是整块 ART 十名；`@A0xx@` 是同一串的参数化副本（`32 Pop Art ↔ 562 @A032@Pop Art`）。
- **负结果（都已复现）**：block1 没有 setting_id 索引（93 个 sid 作 u32 仅 7 处偶然命中、不成表，也无 ASCII `PictureMode`）；block0 也没有 id→label 静态表（93 与 646 的 id 空间 0 交集；554 段 `{id,ptr}` 表指向 VM 字节码；646 张表与画质 7 元集最大重合 2、与 ART 10 元集最大重合 6，都是数值巧合）。⇒ **绑定只在 UI 代码运行时做**：按 setting_id+value 选 label_id，再查 34 张语言表，`@A0xx@` 填参。
- **画质模式 setting_id 仍未锁定**：没有任何记录 low16=168；没有值表装得下画质名集合；`PictureGroup Default/Art/Scene` 只是调试字段取值名。`0x00800118` 的 25 个值是合法 label id，但与 ART 名集合只交 3 个（26 Diorama / 29 Grainy Film / 31 Pale&Light Color），加 i-Enhance 也只 4/25，其余是 AEL/AFL、Card Error、Bracketing 等互不相关项 —— 更像自定义/收藏菜单页，**不是 ART 白名单**。
- 下一步入口：解 mask（`0x00400100`/`0x00400080`…）的位定义，或反汇编 sid `0x00800118` 的 3 处引用（`0x910FE`/`0x9119A`/`0x91236`）找「取 label 再查表」的序列。
- 另一条线索：file `0x373000` 是 8 字节 `{名字指针, id}` 的命令名表（`bright_data_correction`、`STB_TTL_DIRECT_FLASH_ON/OFF`），相当于 E-M10 I 的 S_SHELL。

### 6.2 与 PEN-F 的对照（可迁移的挂点模型）

- PEN-F：COLOR 表 `0x60622d74`，3028 B = 12×28 B 记录 + 4×96 u32 LUT + 6×96 u16 LUT + 4 B；HSL 扩展挂在 **COLOR builder `0x604f7506` 之后、`0x604f750b` 之前**（即替换/包装一个函数调用）。
- 本机：`0x60622d74` 附近是 0x1E/0x18/0x0F/0x0C/0x0A 系数区与大量 `!` 开头的短串（疑似另一套表），**不能直接套用 PEN-F 的偏移**，但「同一地址带、同一结构族」的迹象明显。
- 下一步（打补丁前必须做）：
  1. **画质模式的静态 id→label 绑定已确认不存在**：不要再去 block0 找「id→名字」表。三条可行路径：
     (a) 反汇编 sid `0x00800118` 的 3 处引用（`0x910FE`/`0x9119A`/`0x91236`），看它怎么取 label；
     (b) 解 setting 表 A 的 mask（`0x00400100`/`0x00400080`…）位定义，按功能位筛出「画质/色彩」那一组；
     (c) 直接在 UI 代码里找「查 34 张语言表」的公共取串函数，反推调用者；
  2. 找到该路径里对 RGB 做矩阵/曲线的位置（PEN-F 的 3028 B 表结构可作模板比对）；
  3. 确认要挂的 section 的 loaded/可写状态（section 3 内含 0x6052E52B 历史补丁点，是应用层，优先考虑）。

### 6.3 注意：不要被 "LUT" 误导

搜索命中的 `0x606305e0` 一带 "LUT" 全部是 `RESOLUTION` 的子串（`albm getfs FRAME RESOLUTION` 调试命令），**不是** 3D LUT 相关内容。当前固件里没有现成的 LUT 数据结构。

---

## 7. 历史补丁点（外部来源，未在本机复现）

xdel.ru 的 `e_m10ii_v14.rar`（2022-09-18）内 `e1209999.bin`：与官方 v1.4 相比**只改 12 字节 @ 文件偏移 0x50D52B**（v1.3 为 0x50D50C），另两块零改动，checksums_valid / exact_roundtrip 均为 true，版本号不变。换算：

```
payload 偏移 = 0x50D52B − 0x20 = 0x50D50B
分析地址     = 0x60021020 + 0x50D50B = 0x6052E52B     （v1.3: 0x6052E50C）
section      = 3（0x603F0000–0x60673000）
```

含义：
- 该处是「可安全改动、且不破坏启动」的实证点（作者在真机上验证过）；
- 12 字节、版本间偏移漂移 0x1F —— 典型的常量/指令小改（如录像限时、型号字符串之类），不是大段代码；
- 我们的补丁若要「加逻辑」，应优先在同 section 找可扩展空间，而不是依赖这 12 字节。

---

## 8. 三块组件的角色（资源分析后定稿）

- block0：代码 + 常量 + 少量嵌入媒体（4 JPEG、214 BMP、61 RIFF）。BMP/RIFF 多集中在镜像前段，可能是图标/开关机音。
- block1：`0x101`，27.3 MB —— **OSD / 语言 / 字体资源**。70 条目录（1 层），1–34 是 34 份 UTF-16LE 菜单串表（英 2632 条、中 2631 条），35–68 是 34 个位图字库（ASCII 128 B/字 + 4 个 0x800 B/字的大字模），条目 0/69 是两个巨型字形体（CJK 索引未破）。**不含任何压缩图像**；尾部 8.8 MB 全零。
- block2：`0x106`，21.0 MB —— **图片 + 参数表**。7 个子目录 → 370 叶；29 张真 JPEG（baseline 4:2:2，13 对白/黑面板素材 + 3 张纯白），其余为 512 B–2 KB 的定点/浮点参数表、2.36 MB 无 magic 块、`ff e1 f3` 私有容器。菜单背景/SCN/ART 示例图推测在缺失的组件 0102。
- 访问方式：主代码按**组件基址**（0x532E0 的 19 B 记录表）整体访问，不引用块内条目地址。

---

## 9. 未决问题（按优先级）

1. ~~**反汇编器**~~ → 已有 `tools/mn10300_dis.py`（687 条规则，从 cmdada 的 igen 表自动生成，纯标准库）。可信度：指令长度 18/18 样本全对；分支基准是「指令地址 cia」而非下一条，256 KB 上同步性 92.4%（vs 54.1%），0x400000 起 4 KB 真代码窗口 8 位分支目标 94/94 落在解码边界；不再用「非法指令率」判别代码/数据（首字节覆盖率 256/256，无判别力），改用 `--profile` 的形状指标（平均长、1 字节指令占比、分支密度、`mov imm32` 立即数落回镜像比例 44–63%）。
   已解决（`analysis/notes_calls.md`）：**`call (d32,PC)` 目标 = `cia + 有符号 d32`，`call/jmp (d16,PC)` 目标 = `cia + 有符号 d16`，两者都是 LSB-first**。证据：d32 站点 5964/5989（99.6%）落镜像；d16 在 0x1DFEE0–0x21FEE0 顺序解码里 call 1892/1904（99.4%）、jmp 513/513（100%）落在指令边界，换成 MSB 只有 35.5% / 47.6%。仍缺：`movm` 压栈顺序、`(d8,SP)` 负偏移打印（只影响反汇编文本，不影响地址解析）。
2. **loader 细节**：装载序列已反汇编（4.2），调用目标已解出；但**函数入口与调用者仍未定**——`0x60042082` 不是任何 call/jmp 的目标，它所在函数从 `0x60042062` 起、无 movm 开场，可能是经函数指针/表进入。仍缺：section 实际装载顺序（PEN-F 是 1,7,2,3,4,5,6,8,9）、loaded-bit 位置（PEN-F 用 0xa272e420 的 bit(id−1)）、entry/reset 向量（偏移 0 是启动代码，复位向量表尚未找到）。基区由谁装载已有答案：就是 offset 0 的启动代码自己搬（4.1 的三段复制）。
3. **色彩分派函数**：`PictureMode` → `COLORTONE_*` 的分派点；RGB 矩阵/曲线所在；PEN-F 3028 B 表在本机是否有对应物。
4. ~~**校验细节**~~ → **已解**（`analysis/notes_firmup.md`）：机内校验就是**逐块 32 位字累加、总和必须为 0**（`0x60172719` 的 `add (a0),d2` 循环；`0x60EB83C1` 传入范围：flag=0 固定 0x60000，flag=1 用 `0x40+长度`），外加组件记录头 magic 检查（`0x601727AD` + 常量 `4F 00 00 00`，失败打印 `"OLY or O jya Nai"`）与头/尾副本比对。不是 MD5/CRC/SHA：MD5/SHA/CRC32 的常量与初值全镜像 0 命中；`md5` 那 13 处是 WiFi SDIO 驱动 `0x610C0Fxx` 的字符串。所谓「版本比较」也不存在——只打印上层给的 `info->version`（`*(u16*)(info+0x24)`）。唯一的「相同则跳过」是 SYS 块内容 memcmp（`0x600224FB`/`0x60023D37`），跳过 = 不写。
5. ~~**更新器命名规则**~~ → **已解**：`DCOLYMP` 下按 `0x601ECF58` 数组顺序试 pattern，`S120????BIN` 先于 `E120????BIN`；同 pattern 内 `0x60EB8848` 取 `name+4` 的 4 位十六进制，只在严格大于当前最大值时替换（`bcc` 平局跳过），所以是「后缀最大」；`E1200000` 无特判（初值 0，永不入选）。
6. ~~**可写空间审计**~~ → 已量化（4.4 表）：s4 438 KB、s5 548 KB、s2 100 KB、s3 70 KB、s6 58 KB、s1 15 KB、s7/s8 各 16 KB。仍缺：这些空区在运行期是否被堆/栈占用（需看启动后的内存初始化代码）。
7. **资源层遗留**：block1 条目 0/69 的 CJK 字模索引方式（需找把字模搬到 0xA2xxxxxx 的装载代码）；block2 `leaf[2]` 的 2.36 MB 无 magic 块格式；`dir[356]` 的 `ff e1 f3` 私有容器。详见 `analysis/notes_res.md` §9。

---

## 10. 复现方式

```bash
# 重新解包 + 校验（不生成 SD 卡样式文件名）
python tools/oly_container.py stock/OLY_E_120_1400_0000_0000.BIN \
    --out analysis --code-base 0x60021020 \
    --expect-sha256 ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052

# 统计 / 熵 / 字符串 / 结构扫描
python tools/fwscan.py stats
python tools/fwscan.py entropy --block 0
python tools/fwscan.py strings --block 0 --min 8
python tools/scan_le.py                 # section 描述符（LE）扫描
python tools/dump_win.py 0x60026c60 0x60026db0 hex   # 描述符表原始字节
python tools/dump_win.py 0x60f6e800 0x60f6f000        # FIRMUP 字符串

# 反汇编（分析地址 = 0x60021020 + payload 偏移）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin --base 0x60021020 --off 0x21060 --len 0x140
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin --off 0x20fe0 --len 0x120
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin --selftest

# 汇编 / 往返验证（写 hook 用）
python tools/mn10300_asm.py --test --n 2000 --seed 1            # 默认 short 偏好，93.3% 往返
python tools/mn10300_asm.py asm --addr 0x60027A1F "and 0xf,d1"  # 单条出字节
python tools/mn10300_asm.py asm --file patch.s -o build/hook.bin --dis
```

## 11. 离线验证：om-emu 上跑原版与补丁（2026-11-09 已跑通）

`flatpanda/om-emu` 是 JS 写的 MN10300/AM33 模拟器，仓库里 **E120（E-M10 II）已适配**
（`checked:true`，`rom_sha256` 与本文 block0 一致，`image_base 0x60021020`）。实测：

- 原版 `modelcheck E120 --no-port`：TFT 720×480 与 EVF 1024×768 两条路径全过
  （开机 → 拍摄待机 → 拍一张 → 回放 → 详细信息 → 菜单 → 移动 → 退出），
  卡初始化成 8 GiB SDHC / FAT32 / 2116 张剩余。
- 打补丁：`mkpatch --omemu-patch` 生成的覆盖文件经 `OM_EMU_PATCH` 注入，
  `patch_proof.json` 报 `applied:1 bytes:4`，主块 sha256 `309682c0…` → `9cc10870…`；
  **同样的两条路径仍然全过** —— 说明补丁进了执行镜像且未破坏启动。

安装与复现见 `docs/firmware/om-emu-setup.md`。要点：om-emu 走「校验原块 SHA-256 → 内存打补丁」，
不写盘；它不能替代真机的升级/写 flash 流程，也不模拟传感器成像。

> 所有脚本只读固件、不访问设备；会写盘的有：`oly_container.py --out`（拒绝写 stock 目录）、
> `mkpatch.py --out`（拒绝覆盖源文件）、`fwscan.py`/`scan_le.py`（写到临时目录）。

---

*本文档由 2026-11-09 的离线分析生成；字符串地址为分析地址，可用 `dump_win.py` 复核。凡标「未验证」处，均未做反汇编或真机验证。*
