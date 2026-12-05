# 通读笔记：fishcu/oly_fw_analysis（PEN-F 定制固件 + OM 系统固件分析）

> 只读研究。对象是克隆在 `.tmp/ofw/` 的 `fishcu/oly_fw_analysis`，
> 修订 `d565cb664d3bc37f883f844a3a0c9620efe018e4`（2026-11-14，提交信息
> "Require hardware confirmation for flashable firmware patches"），301 个文件，
> **不含厂商固件本体**（`provenance/` 只存身份、哈希与来源）。
>
> 本文只回答：它做了什么、怎么做、哪些对我们 E-M10 II 有用。所有引用写成
> `文件:行号`；不确定的地方标 **未证**。地址**只对 PEN-F 3.1 build 3101** 成立
> （`docs/boot/pen-f/FUNCTION_MAP.md:3`），不要跨机型套用。

---

## 0. 一句话结论

这个仓库的价值不在"一个 HSL 补丁"，而在**一条可复现的取证链**：
容器解码 → 用模拟器把 CPU 侧参数构建跑起来 → 找到"每张照片的参数快照" → 在
系数构建处插桩 → 用原厂设置/备份/导出机制承载新数据 → 用哈希锁死每个改动。
PEN-F 的 HSL 之所以成立，是因为它的成像 job 把 12 区色彩当成**普通参数**收进
一个每张照片冻结的参数块，CPU 侧算完系数再上传 ISP（`patches/hsl/pen-f/README.md:64`，
`docs/color/pen-f/CREATIVE_PROCESSING_JOBS.md:52-74`）。

三条最有用的东西：

1. **"参数快照 + 系数构建"这两层**是补色彩的正确落点；直接改 UI 或改像素都不行
   （§3.1）。
2. **容器/打包链**比我们现有的单文件解析器多出的是"可复现构建 + 逐段哈希 +
   部分组件打包"，解析算法本身与我们**逐字节相同**（§2.2）。
3. **证据分级（N/C/S）+ 对齐/元数据/FF 尾巴三类坑**，是我们 E-M10 II 最该抄的
   方法论（§4、§5）。

---

## 1. 仓库构成

| 路径 | 解决什么问题 | 关键证据 |
| :-- | :-- | :-- |
| `README.md` | 总入口；硬件测试政策、发布物、工具范围 | `README.md:7-14`（模拟器/静态检查不算数，必须有真机安装报告）、`:16-18`（PEN-F 覆盖最深，另有 E-M1/E-M5/E-M10/E-P7/OM-3/OM-5 对照，但"相似代码 ≠ 可互换补丁"）、`:28-31`（工具有解码器、校验、反汇编、MN103 模拟器；**ISP 不模拟**）、`:36-38`（版本号不够，必须核哈希）、`:40-44`（两个 release：alpha-20261017、alpha-20261013） |
| `docs/` | 40 篇按主题的分析文档（boot/color/features/format/protocols/safety/tooling） | `docs/README.md`（索引；"native execution" 只指原厂指令在有界模拟器里跑，不是真机） |
| `patches/hsl/pen-f/` | **唯一可复现构建的固件补丁**：PEN-F HSL（H/S/L for COLOR1–3） | `patches/hsl/pen-f/README.md:3-9`；产物 `install/DCOLYMP/E1229999.BIN` 44,433,408 B（`:45-50`） |
| `tools/` | 150+ 个 Python 探针：容器、反汇编、模拟器引导、跨机型对照、OM-3/OM-5/E-M10 专用探针 | `tools/README.md:25-70`；注意 `:63-66`（探针都钉死 SHA-256/CPU 映射，"地址或版本相同"不能证明另一份固件有效） |
| `camera_client/` | PEN-F Wi-Fi 客户端（HTTP 协议、配方、存储、传输） | `docs/protocols/pen-f/WIFI.md`、`docs/protocols/pen-f/WIFI_DEBUG.md` |
| `analysis/` | 小型**事实性 JSON 夹具**（code space 复核、色彩颗粒测量、profile 表、update entry 审计） | 目录内 `README.md`；不放固件 |
| `provenance/` | 固件身份/历史补丁/社区报告/知识来源/反汇编窗口清单 | `provenance/README.md`；`docs/tooling/ida/README.md:13-30` 给出镜像哈希 |
| `research/` | 单项专题的"源码钉住"记录（如 OM-5 burst） | `research/om5_burst/source-pins.json` |
| `tests/` | ~60 个 pytest，含 `test_oly_container.py`、`test_penf_*.py` | `REPRODUCING.md:15`（`tools/run_checks.py` 默认不用专有输入） |

**读法建议**：先 `README.md` → `docs/README.md` → `docs/format/CONTAINERS.md`，
再按主题进 `docs/boot/`、`docs/color/`、`docs/safety/`。`docs/tooling/*` 里
"每个结论的证据边界"写得比结论本身更重要。

---

## 2. 容器与构建

### 2.1 更新文件格式（`docs/format/CONTAINERS.md`）

一个 `OE` 更新文件是**若干独立打包的 component 串接**，不是 flash 扇区
（`docs/format/CONTAINERS.md:3-5`）。每个 component：

| 部分 | 长度 | 含义 |
| :-- | --: | :-- |
| Header | 32 B | model、地址、payload 长度、build、kind |
| Encoded payload | header 指定，16 的倍数 | 打乱后的内容 |
| Trailer | 32 B | 重复元数据 + 加法校验和 |

Header 偏移：`0` = `"OE"`，`2` = model 两字节，`8` = LE u32 容器地址，
`12` = LE u32 payload 长度，`16` = LE u16 内部 build，`20` = LE u16 kind，
`28` = 4 字节 0（`docs/format/CONTAINERS.md:17-25`）。header 与 trailer 的
**前 28 字节必须一致**；解析器拒绝混合 model、非法长度、残缺 component、
非预期 header 形态（`:27-29`）。

Payload 变换（`:33-36`）：

```text
对每个 16 字节组，按位置 1,3,0,2,6,4,7,5,11,10,9,8,13,14,12,15 取字节，
再逐字节 XOR 0xff；编码反向。
```

校验：把 header、**解码后** payload、trailer 都当 LE u32 字，和必须
`≡ 0 (mod 2^32)`，trailer 最后一个字负责补零（`:38-39`）。原文明确警告：
**只修校验和可能留下畸形 header 或错的 model/build**（`:40-41`）。

我们 `tools/oly_container.py` 的实现与之对应：解码顺序 `:20`，`sum32` `:46`，
`parse` `:99`，header/trailer 一致性检查 `:124-130`，`reconstruct` `:136`，
`replace_payload` `:141`，`main` `:173`，整包 round-trip 自检 `:184-186`。

### 2.2 与我们的 `tools/oly_container.py` 的差异（实测）

两边都是 226 行。`diff -u` 的结果：**上游只在文件头多 4 行
copyright/SPDX/scope 注释（第 2-4 行），其余代码逐字节相同**——同样的
`DECODE_ORDER`（上游 `:23`）、同样的 `parse/reconstruct/replace_payload`。

所以"谁更完整"要分开说：

| 维度 | 我们 | 上游 | 结论 |
| :-- | :-- | :-- | :-- |
| 容器解析/重打包算法 | 有 | 同一份 | 打平 |
| 多 component 选择性打包 | 有基础能力但未做成流程 | `patches/hsl/pen-f/build.py:151` 一次重建 main+OSD，并断言 header/trailer 前 28 字节不变（`:157`） | 上游更完整 |
| 逐段旧字节/大小/哈希预检 | 无 | `patch.json` 里每个 section 记录 `address/size/hash/old bytes`；`build.py` 逐段核对 | 上游更完整 |
| 打包后自检 | round-trip + 校验和 | round-trip + 校验和 + 重新 `parse` + **必须等于发布哈希**（`patches/hsl/pen-f/README.md:80-86`） | 上游更完整 |
| 补丁落点冲突/越界预检 | 无 | `tools/penf_repack_preflight.py`（`tools/README.md:35`） | 上游更完整 |

**可直接借鉴**：把"每段期望大小 + 旧字节 + 新字节哈希"写进一个 JSON
（`patch.json`），构建器只做"验证并放置"，人不再手工算偏移。这正好补上我们
"出包必须做落点自检"那条铁律的自动化缺口。

### 2.3 构建流程（`patches/hsl/pen-f/build.py`）

1. `from oly_container import parse, replace_payload, reconstruct`（`:21`）。
2. `def build(args)`（`:81`）按 `patch.json` 把汇编产物按 section 放置；
   用 `mn10300-elf-objcopy --only-section=.NAME` 抽段（`:127-129`）。
3. 汇编源用 `.section` + `layout.ld` 固定每段地址/大小；每个 hook 段只放
   一条跳转或一条 `call`，主体放在新增代码段里。
4. OSD 位图用 format-3 编码：4 字节 slot header + 每 8 字节组 6 个 10-bit
   token（`:33-69`），"Value" 字样来自冻结的 `value-pixels.txt`。
5. `package = reconstruct([replace_payload(blocks[0], main), replace_payload(blocks[1], osd)])`
   （`:151`），并断言所有 component 的 header 与 trailer[:28] 不变（`:157`）。
6. 最后要求整包 SHA-256 等于 `4f9a36e6…`（`patches/hsl/pen-f/README.md:52-55`）。
   改动源码应让参考检查失败，而不是"删检查让它过"（`:87-92`）。

工具链：`mn10300-elf` binutils，验证用 2.45（`patches/hsl/pen-f/README.md:13-14,29-43`）。
没有 Workspace、DLL、照片或旧 hack BIN 依赖（`:15-16`），这是它可复现的关键。

### 2.4 trailer/校验和的两个坑

- **元数据畸形但校验和照样通过**：E-M1 III 1.2 的第五 component 把
  `kind` 从 `0107` 改成 `ccd8`，payload 未改，校验和仍成立；打包器还把 6 个
  `unknown3` 字节写进 `zeroPadding2` 而不是 `zeroPadding3`
  （`docs/features/HISTORICAL_HACKS.md:52-62`）。说明"校验和过"不等于
  "文件结构对"。
- **部分组件包**：PEN-F 3101 有 4 个 component；只装 main 是 21,364,736 B，
  main+OSD 是 44,433,408 B，整包 87,031,808 B（`docs/format/CONTAINERS.md:61-65`）。
  updater 写的是**该 component 的完整范围**，不是 diff（`:69`）。含 OSD 位图
  改动时必须带资源 component（`:68`）。

---

## 3. PEN-F HSL 实现（重点）

### 3.1 加在哪一层？

一句话：**加在"CPU 侧为 12 区色彩构建 ISP 系数"的那一步之后**，不在 tone
之后，不在 ISP 像素域，也不只是 UI 数据。

证据链：

- 12 区 HSL 的构建器是 `604f747f`，输出到参数块 `+0x2a4`
  （`docs/color/pen-f/CREATIVE_PROCESSING_JOBS.md:63`）；同一张表里 tone 是
  另一个 unit `604f7c76 → 604f75e5`（`:64`），六轴是 `604f55de`
  （`:60`），矩阵是 `604f45a6`（`:59`）。所以 H/L **不是**"tone 之后"的
  二次曲线，而是与饱和度同一个 HSL 系数级。
- 补丁的 hook 就在 stock COLOR builder 的第一条指令 `604f7506`，先
  `call color_builder` 把原厂结果算完，再读"图像自有"的 H/L、写 12 条系数
  记录，然后跳回 `604f750b`（`docs/color/pen-f/HSL_TABLES.md:58-60`；
  `patches/hsl/pen-f/src/image_parameters/image_parameters.s:10-15,94-102`）。
- 写进去的 12 条记录 = 每区 24 B（H 在 `+0`、L 在 `+4`，u16 系数）
  （`image_parameters.s:73,84,86`）；上传的系数 bank 是 **292 B**（含控制/
  trailer），而整张源表是 3,028 B——补丁只换每区 H/L 行，公共 LUT 与
  饱和度全部沿用原厂（`docs/color/pen-f/STRUCTURES.md:215`、
  `docs/color/pen-f/HSL_TABLES.md:3-10,58-60`）。
- 参数是**每张照片的快照**：committed settings → capture/compact owner →
  conversion → job（`docs/color/pen-f/CAPTURE_PARAMETERS.md:8-17`）。job 从
  14,920 B 扩到 14,944 B，新增成员就是"12 个 signed H 字节 + 12 个 signed L
  字节"，仍属 16 KiB 分配类（`:38-42`）。所以后期改设置不会重染已拍照片
  （`docs/color/pen-f/SETTINGS_STORAGE.md:66-69`）。
- 像素运算在 ISP，CPU 只算系数，模拟器**不执行**像素
  （`docs/color/pen-f/HSL_TABLES.md:12-15`；`README.md:28-31`）。

层级对照表：

| 层 | 补丁是否在此改动 | 说明 |
| :-- | :-- | :-- |
| UI 显示/光标 | 是（仅配套） | 加第三轴、±7 列表、15 位转盘、`Value` 标题；不改图像 |
| 设置存储 | 是 | 复用 931–966 的 **part 1** 备用单元，9 个 bank |
| 每图参数快照 | 是 | capture/compact/recording/RAW 四条路都要带上 H/L |
| **HSL 系数构建** | **是（核心）** | `604f7506` 后追加，写 `+0x2a4` 12 条记录，292 B bank 上传 |
| tone / 矩阵 / 六轴 | 否 | 各自独立 unit，不受影响（`CREATIVE_PROCESSING_JOBS.md:56-70`） |
| ISP 像素 | 否 | 原厂硬件完成，不可在 CPU 侧验证 |

### 3.2 hook 点与桩

补丁统一用"**原位跳转 + 新增段**"的蹦床结构，而不是覆盖整函数：

```asm
/* patches/hsl/pen-f/src/image_parameters/image_parameters.s:10-15 */
.section .color_hook,"ax"
 jmp hl_override

.section .extension,"ax"
hl_override:
 call color_builder,[d2,d3,a2,a3],96
```

要点（同一文件）：

- **保返回现场**：`call` 用 `[d2,d3,a2,a3]` 掩码，builder 返回后再自己
  `add -24,sp` 存 `d0/a0-a3/d2`（`:16-26`）。作者特别注明：**不能再发一次
  CALL**，因为第二个 CALL 会覆盖 MDR（乘除余数寄存器）；用内联栈帧才保得住。
- **先验证再解引用**：`(4,a2)` 取 request，`(a1)` 比对回调地址，`+1848`
  进入 16 条 52 B 记录表逐一比对，再核 `record+0 == job`（`:27-53`）。
- **接受任意一条 record**，不假设第 0 条（`:34-47`）；`CAPTURE_PARAMETERS.md:63-67`
  明确说"只认 record 0 会静默丢掉有效 H/L"。
- **越界钳位**：H/L 字节 `extb` 后 `+7`，与 14 比较，超出按中性 7 处理
  （`:63-69,74-80`），然后查 15 项 LUT。
- **顺序陷阱**：12 区在内存里的顺序是"偶 OES 先、奇 OES 后"，所以循环
  6 次后 `add -11,a2` 回绕（`:85-93`）。这对应转盘 1..12 与表记录
  `0,6,1,7,2,8,3,9,4,10,5,11` 的映射（`HSL_TABLES.md:22-35`）。
- **尾声**：恢复 6 个寄存器、`add 24,sp`、`jmp color_resume` 回 `604f750b`
  （`:94-102`）。

其它 hook 形态（`patch.json` 里的 groups）：

| 形态 | 例子 | 说明 |
| :-- | :-- | :-- |
| 3 字节近跳 `0xcc + .short` | `.hsl_wheel1_hook` / `.hsl_wheel3_hook`（`editor.s:128-133`） | 替换原函数第一条 MOV，跳到新增 wheel 代码 |
| 指针替换 | `.hsl_get_pointer` / `.hsl_default_pointer`（`editor.s:15-18`） | 数据段里放 `.long hsl_get`，原代码仍走 vtable 调用 |
| 整段等长替换 | COLOR2 的 149 B 槽、`extended_range` 的 27/38 B 槽（`editor.s:125-127`；`extended_range.s:10-46`） | 用 `.fill` 补齐到原大小，**不能改变 span 长度** |
| 共享 RAM 轴变量 | `.hsl_axis`（`editor.s:19-20`） | 一个字节记当前轴（0=S，1=H，2=L），显示与执行共用 |

对齐要求是硬性的：MN103 自然对齐，含 u32 的结构必须 4 字节对齐，字符串 2 字节；
CALL 帧、寄存器保存掩码、PSW、MDR、循环寄存器都要保（`docs/safety/VALIDATION.md:30-35`）。
他们真的踩过一次：UI 结构按 u32 写、汇编只按 2 字节对齐，重定位后落在非字边界，
**模拟器读得动、真机一进 COLOR 就重启**，改成 4 字节对齐才修好（`:23-29`）。

### 3.3 怎么和原厂参数表共存

- **不新建表**：H/L 用"每区 24 B 的追加行"，tone/matrix/六轴/公共 LUT 原样
  保留（`HSL_TABLES.md:58-60`）。饱和度结果由 builder 返回、补丁不碰。
- **不新增字段、只扩展现有枚举**：15 位（−7..+7）是通过扩展值列表、ALL 边界、数字
  控件和转盘缓冲**一起**改实现的（`docs/color/pen-f/EDITOR.md:90-93`），
  旧 −5..+5 的增益不被重标定（`HSL_TABLES.md:52-56`）。
- **设置层用"备用单元"而不是抢原字段**：931–966 每个设置有两 part，COLOR
  只用 part 0；补丁用 part 1 的 36 个 u32 单元（144 B/bank），格式
  `0x4831CCVV`（VV：低半字节 signed H、高半字节 signed L；CC = VV^0xff），
  非法值读成中性（`docs/color/pen-f/SETTINGS_STORAGE.md:30-53`）。
- **公开形态沿用原厂**：ORF 里写进既有 CMIO 块（`docs/color/pen-f/ORF_METADATA.md:9-26`），
  设置备份沿用命名记录（§3.4），Wi-Fi 沿用 `get_mcon/set_mcon` 机制
  （`docs/protocols/pen-f/WIFI.md:26-50`）。
- **RAW 编辑走"选中 profile"而不是通用 ORF loader**：hook 在
  `play_edit_raw_set_exif_default`（`raw_development.s:5-12`），只快照当前
  选中 profile 的 H/L；它**不**从 CMIO 恢复滑块位置（`ORF_METADATA.md:55-63`）。

### 3.4 UI 上怎么进入编辑

- 入口就是原厂的 **front command dial 的 COLOR 档**：进 COLOR1/2/3 三套
  profile 的属性编辑器（`docs/color/pen-f/EDITOR.md:9-12`）。3.x 固件允许在
  color/tone/shading 编辑器之间横移；**单看 SCP 里选中某个 profile 不能证明
  这条转盘路径**（`:9-12`，属"未证"边界）。
- 编辑操作（`docs/color/pen-f/EDITOR.md:24-27`）：前转盘选区（12 区），
  后转盘改值，`INFO` = ALL，短按 `OK` 退出，长按 `OK` 复位；
  **扩展用 `Delete` 在 S/L/H 三轴之间切换**，其余控制不变。
- 一个共享的区光标必须同时喂给显示和执行器：只恢复"轴相关的可见光标"会让
  下一次转盘从过期内部状态跳变（`EDITOR.md:26-28`）。
- `ALL` 有两种原厂表示：INFO 标志 + 公共光标 255 + 记住的区，或
  "光标子项 0 + 记住的区 0"；任一区到边界时组增量停止（`EDITOR.md:77-81`）。
- 长按 OK 的复位不是"逐项写默认"：它起 1000 ms 定时器 537，回调投
  `0xf802`，再派发 `0x903e`，父对象遍历 13 个子项（光标 + 12 值）逐个提交
  默认（`docs/color/pen-f/EDIT_AND_CAPTURE_MAP.md` 中 held-OK 段；
  `EDITOR.md:83-88`）。
- OSD 上把 `Vivid` 位置换成 `Value`（`patches/hsl/pen-f/README.md:3-6,74-76`）。
  om-emu 里能看到 `Value` 正确显示，但**转盘/标题/HSL 行在模拟器里没画出来**
  （`docs/tooling/pen-f/OM_EMU.md:40-42,96-99`）。
- 模拟器进入编辑器要补两个原厂输入项：`122b`/`122c`（group1/byte1/bit2、bit3，
  类型 2、低有效），对应 `EV_PRESS_PICFUNCTION_LEFT/RIGHT`；补上之后
  "松左键"进入 `0x0202 SS_REC/ID_ST_SETVAL`，主转盘 +1 直接写属性 931，
  副转盘写光标属性 1095/1102（`docs/tooling/pen-f/OM_EMU.md:49-65`）。
- 配套公开接口：Wi-Fi 用 `get_mcon.cgi?mode=FFFF → 48534C31`（"HSL1"）探能力，
  H 读 `mode=8000|ID`、L 读 `mode=C000|ID`，写值高半字 `4851`/`4852`
  （`docs/protocols/pen-f/WIFI.md:32-50`）。设置备份每 bank 一行
  `2,PENF_HSL_V1,<72 hex>`，88 字节（`docs/protocols/pen-f/SETTINGS_BACKUP.md:16-26`）。

### 3.5 公开的地址/数据结构（**只适用 PEN-F 3.1 build 3101**）

> 这些不是"接口"，是作者用 N/C/S 三级证据标出来的观察值；换机型/换 build
> 全部作废（`docs/boot/pen-f/FUNCTION_MAP.md:3`、`README.md:16-18`）。

**设置与存储**

| 对象 | 地址/偏移 | 说明 | 出处 |
| :-- | :-- | :-- | :-- |
| ACTIVE alt 设置读/写 | `602f06e7` / `602f0710` | 备用单元读写 | `SETTINGS_STORAGE.md:16-24` |
| paired bank save | `6075fb08` | C1–C4 成对保存 | 同上 |
| 注册 recall | `602ba07b` | | 同上 |
| 保存/校验准备 | `600733d8` | | 同上 |
| reload | `6007333e` | | 同上 |
| profile refresh | `602c50be` | 提交后刷新 | 同上 |
| 设置记录 0x85d4 | `0x61b7bdc8`，22950 u32 | 9 个已存 bank | `STRUCTURES.md:19-27` |
| LIVE 0x8b54 / ACTIVE 0x8b64 | `0x61b924cc` 1275 / `0x61b938b8` 2550 | 2 part | 同上 |
| Mode store | `0x61b7bac0` size 0x20000 | 类型 0x54 | 同上 |
| 备份 hook | export `602c1829`，header `602c1e8f`，type-2 `602c1ed2`，terminator `602c1f73` | | `SETTINGS_BACKUP.md:54-57` |

**色彩设置 ID**

| ID | 含义 |
| --: | :-- |
| 111 | 复合 picture mode |
| 910 / 906 / 1083 / 1086 | COLOR 源（复合/请求/生效/内部） |
| 912 | 生效 profile 1/2/3 |
| 919–930 | 12 区生效饱和度（类型 `0xf6ea`） |
| 931–942 / 943–954 / 955–966 | COLOR1/2/3 存储数组（part 0 原厂，part 1 扩展） |
| 1095 / 1100 / 1101 | 三个 profile 的光标 |
| 54 / 55 / 56 | 公开 mode（raw mode 11 + selector） |

出处：`docs/color/pen-f/STRUCTURES.md:35-52`。

**每图参数与 job**

| 对象 | 地址/偏移 | 说明 | 出处 |
| :-- | :-- | :-- | :-- |
| capture pool | `0xadafa3c0`，40×41,984 B | 描述符 `0xa1c69c38` | `STRUCTURES.md:151-160` |
| capture 参数 | `+18595`/`+18600`/`+18625`/`+21840`/`+21942` | mode/sat/profile/handle/geometry | `:162-169` |
| compact 环 | `0xa1c6cab8`，5×632 B | `+382` 饱和度、`+612` 状态 | `:175-189` |
| 共享 job 构造 | `604c1c0a`，14,920 B + 5,624 B companion | 16 KiB 类 | `:197-213` |
| job request | `+12228`，1,132 B | kind 0 | 同上 |
| 16 条操作记录 | `+14076 + i*52` | `+0` 父 job | 同上 |
| **H/L 扩展成员** | **`+14920`：12×signed H，随后 12×signed L** | 新增 24 B | 同上 |
| 最终选择器消费 | 写 companion `+0x2a4` 12 条记录 | 292 B bank | `:215` |
| 12 区记录 | `+0x2a4`，stride 24 | H `+0`，L `+4` | `:219-228` |

**色彩构建/上传**

| 对象 | 地址 | 说明 | 出处 |
| :-- | :-- | :-- | :-- |
| stock COLOR builder hook | `604f7506` → 回 `604f750b` | 本补丁唯一图像入口 | `HSL_TABLES.md:58-60` |
| 12 区 HSL builder | `604f747f` | 输出 `+0x2a4` | `CREATIVE_PROCESSING_JOBS.md:63` |
| tone | `604f7c76` | 独立 unit | 同上 `:64` |
| 六轴 | `604f55de` | 独立 unit | 同上 `:60` |
| 系数 bank 上传 | 292 B（含 control/trailer） | 源表 3,028 B | `STRUCTURES.md:215` |
| 源 COLOR 表 | `60622d74`，3,028 B | 12×28 + 4×96 u32 + 6×96 u16 + 4 | `HSL_TABLES.md:3-10` |
| 饱和度增益指针 | `6062fef8` | | `ORF_METADATA.md:28-30` |
| ORF CMIO P/T | IFD 2040：`0635`(5,764 B) / `0636`(119,360 B)；P `398`/`3e0`(72 B)，T `2498`/`306c`(3,028 B) | sRGB/AdobeRGB | `ORF_METADATA.md:9-26` |

**编辑链（要重定位时按这条链找）**

```text
GUI 0x60c72e76 → 0x60bb914e → receive 0x60bb9321 → prefilter 0x60d12112
→ FSM 0x6160c04c → 0x60bcba52/0x60bcba4d → local 0x60cefd3d
→ controller 0x60cd03cc → actuator 0x60c73065 → COLOR Up/Down 0x60cb0684/0x60cb08e5
→ 0x9004/0x9006 step + 0x900c commit → 0x60c836cd → 0x60c80913
→ setter 0x607363b3 → 0x6075fbed → 0x602b9dac → 0x602badc5
→ profile callback 0x602c50be
```
（`docs/color/pen-f/EDITOR.md:32-41`、`EDIT_AND_CAPTURE_MAP.md` 前 60 行）

---

## 4. OM-1/OM-3 分析里对我们有用的方法论

### 4.1 证据分级（最该抄的一条）

文档统一用三个记号（`docs/boot/pen-f/FUNCTION_MAP.md:5`）：

| 记号 | 含义 |
| :-- | :-- |
| **N** | 原厂指令在**有界原生模拟器**里执行（内存/外设都是显式模型） |
| **C** | 从 main 起"连着跑到某处"的 replay |
| **S** | 纯静态：指令/调用者关系 |

并且 `README.md:7-14` 规定：**任何可刷写的改动，发布前必须有真机安装 + 功能
可用的第一手报告；模拟器与静态检查不算**。这条政策直接解释了它为什么只发布
了 PEN-F HSL 一个补丁。

### 4.2 NPU 模型打包

**仓库里没有**。全文检索无 "NPU" 字样；OM-1 相关的只有 om-emu 的机型地址映射
与 OM-3 的 USB/预览补丁（`docs/tooling/OM_EMU.md:3-30`、
`docs/protocols/om-3/TETHERING.md`）。谁要写"NPU 打包"这一节，只能标
**未证/本仓库无内容**，不要凭印象编。

### 4.3 多核 AM33

仓库把它当 **MN10300/AM33 指令解释器**（om-emu 的 JS 实现，
`docs/tooling/OM_EMU.md:5-18`），PEN-F 这边则是自建 GNU 模拟器
（`docs/tooling/EMULATOR.md:3-7`）。真正有用的多核材料是 PEN-F 的三核启动：

- CPU0 在 `60027035`/`60027511` 发布 CPU1/CPU2 入口；三核各自 init
  （`6003008c`/`60032a11`/`60032a1f`），在 `0x8ff00000` 用 bit 掩码 7 会合
  （`FUNCTION_MAP.md:15-17`）。
- 静态描述符有 140/49/21 个任务（CPU0/1/2），但**只有第一个初始任务自动
  激活**；CPU1/2 的任务 ID 编码了 CPU（`0x1001`、`0x2001`），不能剥掉高位
  （`FUNCTION_MAP.md:26`）。
- 跨核请求记录 52 B，普通池 `0xa1bed36c + cpu*0x64c`（31 槽），IRQ 池
  `0xa1bee650 + cpu*0x340`（16 槽）；字段 +0 op、+12 源 CPU、+16 完成 bit、
  +20 目标 ID、+24 参数、+40 路由对象、+44 源任务、+48 发布状态
  （`FUNCTION_MAP.md:93-104`）。
- section 3（含 COLOR builder）的加载链：`USTART1 → 60042063(3) →
  600700a8(CPU1) → 6006fcd2 + 写 0x99300308 → CPU1 IRQ120 6006c840 →
  ring 6006feb0 → 600701ff 投 4105 → CPU1 dispatch 4124 600702de →
  600421e1 loader → 600720e1 flash wrapper`（`FUNCTION_MAP.md:62-73`）。
- 门铃 `0x99200308/0x99300308`、清 `...30c`；信号量 116、flag 182 的
  "完成"只表示字节到了、worker 通知了调用者，**不表示 section 初始化完成**
  （`FUNCTION_MAP.md:79-89`）。这类"完成语义"区分，是移植时最容易错的。

### 4.4 固件差异对比方法

1. **同 build 两文件求差**：`tools/om_emu_overlay.py` 把两个同 build OE 的
   diff 转成 om-emu overlay JSON；校验容器校验和、header 一致，拒绝越出
   main/resources（`docs/tooling/OM_EMU.md:57-60`）。发布 overlay 是 395 段
   最大差异 run，但作者强调"395 段 ≠ 395 个代码分配/ hook"（`OM_EMU.md:87-90`）。
2. **历史 stock/hack 对**：`docs/features/HISTORICAL_HACKS.md:9-13` 把每个
   已知 hack 的"解码字节数/文件字节数 + 偏移 + 原值/新值"记成表；用来验证
   容器解码、也用来判断某个 hack 在新 build 是否还成立。
3. **跨机型结构对齐**：例如外闪解析器四机型对照，归一化地址后比对指令，
   指出新机型多映射 reply byte5 bit0x20 → capability bit0x80
   （`docs/features/FLASH.md:15-33`）。结论只到"解析器同源"，不推出"电气兼容"。
4. **代码空间（FF 尾巴）资格认定**：5 步流程（`docs/safety/CODE_SPACE.md:9-22`）：
   确认加载范围 → 确认初始化器不碰 → 确认尾部从没被执行 → 放置后仍要
   真机 → 记录 build/哈希。PEN-F section 3 的 FF 尾巴从 `6069b26c` 起在
   加载范围内（`:23-28`）。OM-3 V22 是"三段尾巴"的完整先例：
   section 1/4/9 各加 1,776 / 1,912 / 404 B，段末 2 KiB 对齐，末尾 exclusive
   （`:30-43`）。另一条路是"改描述符拉长段末"（cmdada 在 E-M10 I 上只改 2
   字节，`:63-68`）——这正是我们 E-M10 II 可以考虑的方向，但**必须先证
   加载器读的是这个描述符**。
5. **地址约定必须写清**：运行时地址 = `0x60021020 + 文件偏移`；om-emu 反汇编
   记号 = `0x50000000 + 偏移`；overlay 偏移就是裸偏移。差值 `0x10021020`
   只适用于 main 代码映射，**不适用于任意 RAM/外设**（`docs/tooling/pen-f/OM_EMU.md:101-112`）。

### 4.5 Ghidra / 函数识别 / issue 技巧

- **Ghidra：没有**。全文无 "Ghidra"；反汇编流程给的是 GNU `objdump` +
  `penf_disasm.py`，外加可选的 IDA 4.9 Free + 历史 MN103 模块
  (`mn103.w32`)，且明确"没有 C 反编译器"（`docs/tooling/ida/README.md:3-11`）。
- **函数识别**：靠"入口 + 调用者 + 返回约定 + 数据引用"四件事，而不是猜名字。
  例：`penf_disasm.py --start/--stop` 必须选在已复核的指令边界
  （`REPRODUCING.md:71-75`）；IDA 导出要 `COMPLETE` 且包含
  `XREF 60021029 -> 600210E9` 才算成功（`docs/tooling/ida/README.md:88-98`）。
- **issue 讨论**：克隆里**没有 issue 正文**，只有两处外链到
  azqeurio/om-c-firmware 的 #7（PEN-F + DG Nocticron 42.5/1.2 实测可用；
  MMF-3 转接的 D 25/1.4、14–150 光圈环不工作）和 #4（E-M5 II 光圈动、
  但曝光/景深预览不更新）（`docs/features/pen-f/APERTURE_RING.md:78-84`）。
  这提醒：**镜头动 ≠ 集成完成**；硬件报告不带 payload 哈希时，结论范围要写窄。

---

## 5. 它踩过的坑

### 5.1 安装方式

- SD 卡路径：`DCOLYMP/E122????BIN`；常用 `E1229999.BIN`。`9999` 只是
  SD 文件选择数据，与内部 build 字段无关；**同版本安装在这条真机路径上被接受**
  （`docs/format/CONTAINERS.md:71-73`）。Workspace 的下载资格是另一层。
- 可只装 main，也可 main+OSD；updater 写整个 component 范围（`:55-69`）。
- 构建器**不连接、不刷写相机**（`patches/hsl/pen-f/README.md:56-58`）。

### 5.2 变砖风险与恢复

- **没有自动回滚**：某些上层 flash 封装会丢弃下层错误返回；设置区的小冗余
  bank **不是** main 的备份；没有独立的 USB 救援或不可变 boot ROM
  （`docs/boot/pen-f/RECOVERY.md:48-58`）。
- 错误码 **0x3211** = 旧 main 校验失败，发生在 backend 之前；若 main 有效但
  后续 component 损坏，会在写任何一个之前拒绝（`:39-42`）。
- 真机实测：部分组件 HSL 安装、恢复 stock、再装都成功；一次 **UI 相关重启**
  靠恢复旧 main 救回（`:80-83`）。OM-3 的"加代码后恢复"只是贡献者报告
  （`:85-86`），不能当保证。
- 备份恢复会让相机**自动重启**（`docs/protocols/pen-f/SETTINGS_BACKUP.md:8-12`）。

### 5.3 哪些改动会导致重启/花屏

| 现象 | 根因 | 出处 |
| :-- | :-- | :-- |
| 一进 COLOR 就重启 | UI 结构声明 u32、汇编只 2 字节对齐；重定位到非字边界；模拟器不报错 | `docs/safety/VALIDATION.md:23-29`、`docs/tooling/EMULATOR.md:109-114` |
| 模拟器过、真机不过 | GNU 半字/字 helper 接受非对齐访问，模拟器缺一般性对齐检查 | 同上 |
| 屏幕/菜单花 | 模拟器图形不完整：OM-3 色彩轮是 GPU/C3D/OpenVG 路径，PEN-F 补丁的标题/转盘不画 | `docs/tooling/OM_EMU.md:84-100`、`docs/tooling/pen-f/OM_EMU.md:40-42` |
| 预览有 H/L、存下的 JPEG 却是中性 | recording converter 有自己的饱和度拷贝；只 hook capture copy 不够 | `docs/color/pen-f/CAPTURE_PARAMETERS.md:44-49` |
| 转盘跳变 | 只恢复轴相关可见光标，未恢复共享区光标 | `docs/color/pen-f/EDITOR.md:26-28` |
| 拍到一半写设置/状态错 | 编辑中的 capture 状态是 4 个 word、按资源 5 逐次读加锁；`0x61600980` 只是"编辑中"标志，不是全局锁 | `docs/color/pen-f/STRUCTURES.md:91`、`EDIT_AND_CAPTURE_MAP.md` 守卫段 |
| 备份恢复后 H/L 错位 | 备份按 bank 应用，不是整文件原子事务；后一个 bank 失败不回滚前一个 | `docs/protocols/pen-f/SETTINGS_BACKUP.md:41-52` |

### 5.4 证据/资格类坑

- **FF 尾巴不等于可用空间**：PEN-F section 3 加载范围 `60432800..6069b800`，
  FF 从 `6069b26c` 起在范围内，但仍要证 11 个初始化器不碰
  （`docs/safety/CODE_SPACE.md:23-28`）。
- **探针钉死输入**：大多数原生探针校验 SHA-256/CPU 映射/工作区路径；
  地址或版本"看起来一样"不能证明另一份固件成立
  （`tools/README.md:63-66`）。
- **checkpoint 会失效**：`state.json.gz` 含固件/RAM 字节、不入库；新
  checkpoint 可能过不了旧 seal（`tools/README.md:68-73`）。
- **Wi-Fi setter 的 HTTP 200 不等于生效**：原厂 raw setter 能改存储记录，
  但不刷新 live/图像参数副本（`docs/protocols/pen-f/WIFI.md:21-24`）。
- **只改 `912`（profile）可能改了可读选择器却不刷新源/处理**
  （`docs/color/pen-f/STRUCTURES.md:52`）。

---

## 6. 对 E-M10 II 的可移植性

前提（本仓库已有结论，见 `README.md:19-20`、`docs/archive/one-offs/PENF-CHECKLIST.md`）：
E-M10 II v1.4 的标准拍照路径只吃 **44 张全局影调表 + 65 块全局色度池
+ 代码 hook（入口 `0x60479960`）**；HSL、六轴、3×3 矩阵、"每档独立影调"
在本机**已被证伪**。因此下面的"可搬"指**思路/工程方法**，不是功能照抄。
另：即便同为 MN103 系，两边 DRAM 落点（PEN-F `0x61170fe0` vs 本机
`0x61150FE0`）、6 KiB 帮助区（本机被引导栈和 4 KiB 载入块占满）、段布局
都不一样（`docs/archive/one-offs/PENF-CHECKLIST.md:18,47-59`）。

### 6.1 可直接搬思路

| 条目 | 为什么 | 怎么用 |
| :-- | :-- | :-- |
| 证据分级 N/C/S + 真机确认政策 | 与工具/固件无关，纯方法 | 我们的 `docs/EVIDENCE-RULES.md` 可对齐这三档，并在发布清单里加"真机安装报告"一项 |
| 容器解码/校验/round-trip | 算法一致（§2.2） | 已有；补"每段旧字节+哈希"预检 |
| "参数快照 → 系数构建"两层模型 | 任何 Olympus 成像 job 都该先找"每图冻结的参数块"，再找算系数的地方 | 先用本机 libsim 找 job 参数块与 H/L 类字段，再谈插桩 |
| 蹦床式 hook + 独立代码段 + 等长 `.fill` | 与机型无关的工程约束 | `docs/archive/one-offs/hook-scaffold.md` 可直接吸收"不覆盖整函数、保 MDR/PSW/栈" |
| 先验证指针再解引用 | 防崩溃 | 照 `image_parameters.s:27-53` 的三段校验写模板 |
| 用原厂备用单元/命名记录承载新数据 | 避免自造 flash 写例程 | 先在本机设置系统里找"两 part"的数组，而不是抢字段 |
| 5 步 FF 尾巴资格认定 | 与机型无关 | 本机已用 `0x6066159E`（66 B）；`0x60DA4E08` 起 438,776 B 仍待确认加载范围（`docs/archive/one-offs/PENF-CHECKLIST.md:59,121`） |
| 同 build 两文件 diff → overlay | 与机型无关 | 出包自检可加"与 stock 逐字节 diff，输出 run 清单" |
| 负对照（毒字节/畸形设置/错误 request 大小） | 与机型无关 | 我们的 libsim 用例可照抄这三类 |
| 地址约定写清（runtime / disasm / 偏移） | 与机型无关 | 文档里固定一行换算规则 |

### 6.2 需重定位（结构与逻辑可借，地址全部重找）

| 条目 | 需重找什么 | 判定依据 |
| :-- | :-- | :-- |
| COLOR builder hook | 本机"12 区 HSL"是否存在；若没有，以已知 hook 入口 `0x60479960` 为锚点反推调用者/被调用者，再找最接近的色度构建器 | 本机 HSL 已证伪，不能假设有 `604f7506` 对应物 |
| 编辑链（FSM→handler→controller→actuator→setter） | 本机属性编辑器/设置管理器的对应函数 | PEN-F 链只是"按角色找"的样板 |
| 设置 ID 与 part 布局 | 本机饱和度/色彩数组的 ID、是否两 part、校验格式 | 931–966 只对 PEN-F |
| job 参数块偏移（+12228/+14076/+14920/+0x2a4） | 本机 job 结构（大小、request 偏移、record 数、companion） | 结构体偏移随编译器/版本变 |
| capture/compact/recording 三条转换路 | 本机各自的 converter 与快照点 | 少 hook 一条就会"预览有、JPEG 无" |
| OSD 字模/位图编码 | 本机 OSD 资源格式与槽头 | format-3 编码只对 PEN-F 资源 |
| 备份/导出记录名与 hook | 本机 exporter/importer 的插入点 | `PENF_HSL_V1` 只是命名 |
| 代码放置点 | 本机段加载范围、描述符表、FF 尾巴 | §5.4 |

### 6.3 不可搬

| 条目 | 原因 |
| :-- | :-- |
| 任何绝对地址（§3.5 全表） | 作者自己反复声明只对 3101；本机连 DRAM 落点都不同（`docs/archive/one-offs/PENF-CHECKLIST.md:18`） |
| PEN-F 的 12 区 HSL 功能本身 | 本机标准拍照路径只有全局影调表/色度池，HSL 已证伪（`README.md:19-20`） |
| 前置 COLOR 转盘入口 | E-M10 II 机身上没有 PEN-F 的前置创作转盘（按机身规格；本仓库未做按键路径实测，**未证**）；`Delete` 切轴也依赖该编辑器 |
| `0x47000800..0x47002000` 6 KiB 帮助区 | 本机这段是引导栈 + 4 KiB 载入块，放了就炸（`docs/archive/one-offs/PENF-CHECKLIST.md:47-59`） |
| PEN-F 三核启动 replay / 任务表 | 核数、任务描述符、门铃地址都不同；`STARTUP.md` 只是本机启动分析的参照 |
| om-emu 的 PEN-F 机型模型与 overlay | 模型是 E143/地址映射专用；PEN-F 自身"NVRAM 不支持"（`docs/tooling/OM_EMU.md:84-100`） |
| Workspace 备份/ORF 具体字段 | 依赖 PEN-F 的 CMIO 块与 Workspace 行为；本机未验 |
| `Value` 位图/DejaVu 字模 | 与机型 UI 无关的资源，且许可只覆盖该仓库产物 |

### 6.4 给本机的落地顺序（建议）

1. 用 libsim 在本机镜像里找"每图参数块"：`0x60479960` 只是本机已知的 hook
   入口，先确认它属于哪一层（UI/设置/参数），再从它反推谁分配/冻结参数，
   确认是否有可复用的 12 区数组（没有就停，不硬造）。
2. 若只有全局表：按我们现有路线做"表级 look"（S77），把 HSL 当未来项；
   同时把"系数构建层"作为下一个研究目标（而不是 UI）。
3. 工程侧先抄**预检 JSON + 逐段哈希 + 出包 diff**，这三样与机型无关，
   能立刻降低我们出包风险。
4. 代码放置先用已确认的 `0x6066159E`（66 B）做小蹦床，验证"加载范围内、
   初始化器不碰"的资格流程，再考虑 `0x60DA4E08` 大块。

---

## 7. 未证 / 本仓库没有的东西

- **NPU 模型打包**：无（全文无 "NPU"）。
- **Ghidra 用法/脚本**：无；只有 GNU objdump + 可选 IDA 4.9。
- **issue 里的技巧**：克隆不含 issue 正文，只有两条外链（§4.5）。
- **PEN-F 的 reset→updater 连续 trace**：没有；`STARTUP.md:3-5,31-33`
  明确说不是一次不中断的 replay。
- **ISP 像素正确性**：模拟器不执行 ISP；桌面渲染也不能证明
  （`docs/README.md:20-26,33-37`）。
- **任意改动的通用安全性**：作者只对"逐字节等于发布哈希"的那个构建负责
  （`patches/hsl/pen-f/README.md:87-92`）。
- **E-M10 II 的任何地址**：本仓库没有 E-M10 II 的补丁或地址表；E-M10 相关
  文档只覆盖 Mark I（E113/1400）的启动/恢复/插件（§4、`docs/boot/e-m10/`）。

---

## 8. 读过的关键文件索引

容器/构建：`docs/format/CONTAINERS.md`、`patches/hsl/pen-f/README.md`、
`patches/hsl/pen-f/build.py`、`patches/hsl/pen-f/patch.json`、
`tools/oly_container.py`、`REPRODUCING.md`。

PEN-F 色彩/HSL：`docs/color/pen-f/{HSL_TABLES,EDITOR,STRUCTURES,CAPTURE_PARAMETERS,CREATIVE_PROCESSING_JOBS,SETTINGS_STORAGE,ORF_METADATA,EDIT_AND_CAPTURE_MAP}.md`、
`patches/hsl/pen-f/src/image_parameters/image_parameters.s`、
`src/editor_storage/editor.s`、`src/extended_range/extended_range.s`、
`src/raw_development/raw_development.s`。

启动/输入/恢复：`docs/boot/pen-f/{FUNCTION_MAP,STARTUP,RECOVERY,INPUTS}.md`、
`docs/protocols/pen-f/{USB_UPDATE,SETTINGS_BACKUP,WIFI}.md`、
`docs/boot/e-m10/RECOVERY.md`。

安全/工具：`docs/safety/{CODE_SPACE,VALIDATION}.md`、
`docs/tooling/{EMULATOR,OM_EMU}.md`、`docs/tooling/ida/README.md`、
`docs/tooling/pen-f/OM_EMU.md`。

跨机型/历史：`docs/features/HISTORICAL_HACKS.md`、
`docs/features/om-5/BURST.md`、`docs/protocols/om-3/TETHERING.md`、
`docs/features/FLASH.md`、`docs/features/pen-f/APERTURE_RING.md`、
`docs/color/MODES.md`、`docs/color/e-m10/PROCESSING.md`、
`docs/tooling/e-m10/PLUGINS.md`。
