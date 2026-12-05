# om-emu 动态颜色字段命中测试（t112）——负结果

**结论（一句话）**：om-emu（E120 模型 + stock 镜像）**不执行** per-look 颜色参数那条链——
`0x604B8107`（key 构造）、`0x604836B0..0x604836E1`（BLOCK B colorTone 拷贝）、
`0x60479A2B`（SU）、`0x60479A77`（tone 合并点）在四个动态场景里命中**全部为 0**，
它们所在的 64 KiB 窗口也全是 0。因此 **om-emu 不能用于"字段只在运行时出现"的取证**，
也**没有** `(12,sp)` 的 CtxC 可抓（不是抓取机制缺失，是指令从未执行）。

证据等级：**模拟（om-emu）**。只读/离线，不构建、不写卡、不刷机。

---

## 1. 做法

脚本：`.tmp/omemu-dynamic/probe_hits.mjs`（不改正式 tools）。

```
node .tmp/omemu-dynamic/probe_hits.mjs <scenario> <out.json> [bootMs] [shot=0|1] [keys]
```

* 镜像：`loadImage()`（项目 stock，**不带任何 patch**）、`loadBlock()`、`loadNand()`；
* 会话：`Player(PLAYER_PARSER, { machine: { coverage } })`，E120，`--start` 走 shooting 默认；
* 覆盖钩子：`machine.coverage.mark(pc)` 在每个指令边界记录，统计
  ① 四个目标**精确 PC**；② 目标窗口（含 BLOCK B 的 `0x604836B0..E1`）；
  ③ `0x604xxxxx` 全部执行过的 PC（去重，用于看"这一段到底跑没跑"）；④ 1 MiB 直方图（模型活性对照）；
* 四档"look"没法在模型里切：emu 源码里没有 picture-mode 的概念
  （`grep -i picture_mode` 于 `emu/src`、`emu/scenarios` 无结果），`seed` 只对设置存储/菜单实验起作用，
  没有 look 枚举可供选择。因此改用**四个覆盖面逐步扩大的动态场景**（见 §2）：
  它们覆盖的代码严格多于"在拍摄态切 look"（切 look 只会改变表内容的选取，
  不会让从未执行的函数开始执行）。这一点在 §3 有区域级证据支撑。

## 2. 四个场景的命中

| 场景 | 键序列 | 指令数 | KEY<br>`0x604B8107` | BLOCK B<br>`0x604836B0..E1` | SU<br>`0x60479A2B` | merge<br>`0x60479A77` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| base | 无（boot + 一张 S1） | 5,119,314 | 0 | 0 | 0 | 0 |
| menu1 | `menu,down×3,ok,down,right,ok,menu` + 一张 | 10,684,414 | 0 | 0 | 0 | 0 |
| scp | `ok,down,down,right,right,ok,down,ok,ok` + 一张 | 10,058,539 | 0 | 0 | 0 | 0 |
| multi | `info,down,up,left,right,ok,menu`（no shot） | 5,773,538 | 0 | 0 | 0 | 0 |

状态机确实走到了预期位置（`lab.state_name()`）：

* 拍摄态：`0x0108 SS_COMMON/ID_ST_CA_REQ_DISP`（相机应用请求出图，即取景/拍摄显示）；
* 主菜单：`0x1102 SS_MENU/ID_ST_MENU`；
* SCP：`0x0403 SS_MENU_LV/ID_ST_MENU_DTL_SCP`，其直接功能菜单 `0x0407 SS_MENU_LV/ID_ST_MENU_FUNC_DIRECT`；
* 按下 S1 后回到 `0x0108` 并在 `shoot-wait` 里继续跑了 1.0–1.1 M 条指令（拍摄流程有推进）。

窗口级命中（同样全 0，除 §3 说明的两处）：

| 窗口 | base | menu1 | scp | multi |
| --- | ---: | ---: | ---: | ---: |
| `0x60478000..0x6047A000` | 0 | 0 | 0 | 0 |
| `0x6047A000..0x6047B000` | 0 | 0 | 0 | 0 |
| `0x60479000..0x6047B000` | 0 | 0 | 0 | 0 |
| `0x60483000..0x60484000` | 0 | 0 | 0 | 0 |
| `0x604B8000..0x604B9000` | 0 | 0 | 0 | 0 |
| `0x605DAF44..0x605DB544`（tone 表池） | 0 | 0 | 0 | 0 |

## 3. 模型不是"死了"：它跑的是别的段

同一份 trace 的 1 MiB 直方图（base 场景）：

| 区间 | 指令数 | 说明 |
| --- | ---: | --- |
| `0x60000000` | 3,616,841 | 启动/控制代码（boot_code 就占 2,355,224） |
| `0x60100000` | 31,477 | — |
| `0x60200000` | 585,561 | 资源/参数区代码 |
| `0x60400000` | 5,348 | **只落在 0x6045/0x6046/0x604D/0x604F**，见下 |
| `0x60500000` | 101,561 | fileif / EXIF 等 |
| `0x60600000` | 230,769 | — |
| `0x60900000` | 411,107 | — |

`0x604xxxxx` 里执行过的不同 PC 共 **1,428** 个，聚成这些函数簇：
`0x60459F2D..0x6045B83D`、`0x6046583B..0x60465A6F`、`0x60468061..0x6046A9A3`、
`0x604D8B2C..0x604D9DE3`、`0x604FCFA6..0x604FD091`。
**`0x6047xxxx`、`0x6048xxxx`、`0x604Bxxxx` 一个都没有**——这正是四个目标所在的三段。
menu1 场景另外跑到 `0x604A0000..0x604C0000`（142 条指令，菜单绘制路径），
但仍然没有 `0x6047/0x6048/0x604B`。

也就是说：模型会执行 0x604 段的**其它**固件代码（不是全 HLE 的空壳），
偏偏**颜色参数构造/拷贝这一支从未进入**。这与 t74 的独立结论一致：
`docs/map/T0bA-CRASH-REPRO.md` §4 里 APP1 装配链 `0x604ED000..0x604FA000` 是 0 PC，
拍摄/写卡走 HLE——颜色流水线同样不在模型执行的那部分固件里。

## 4. CtxC / CtxA 抓取：无法进行

任务书要求"若有命中，在 `0x60479A2B` 抓 `(12,sp)` 的 CtxC、在 `0x604B8107` 抓 CtxA，各 dump 0x500 B"。
由于这两条指令**从未执行**，`(12,sp)` / 当时的 a0..a3 从未存在过，不存在"抓到了但解析失败"的情况——
是**根本没有可抓的停机点**。所以本报告不提供任何 CtxC/CtxA dump，也不提供四档字段差异表：
没有观测，就没有"运行时确实不同"的字段可报。

（顺带记录该函数的静态形态，便于后续判断它属于哪条流水线：
`0x60479A00` 起从 `(4,SP)` 取上下文指针 C，读 `C+0x420` 的字；读 `(12,SP)` 所指结构 `+0x64` 的 bit2；
再取 `C+0x1230` 处的**指针**作为源，以 `(8,SP)+0x400` 为目标做 4 字节 / 2 字节的指针表拷贝；
`0x60479A2B` 是这条拷贝的入口判定（`mov (a0),d0`，a0=C+0x1230），`0x60479A77` 是两段拷贝的汇合点。
这是**实打实的固件代码**，不是 HLE 桩——只是模型没跑到它。）

## 5. 边界与未证

1. **四档 look 没有各跑一次**：模型没有 picture-mode 模型，也没有可 seed 的 look 枚举
   （`seed` 只服务设置存储/菜单实验）。我用四个覆盖更广的动态场景代替，并给出区域级证据：
   目标三段在**任何**已试状态下都不执行，切 look 不可能改变这一点。
   若一定要"逐档"记录，需要先给 emu 加 look 模型（超出本任务边界）。
2. **不在真机上验证**：本结论只针对 om-emu 的 E120 模型；真机上这些函数是否在拍摄时执行，
   om-emu 不能回答（它的 HLE 覆盖面正是缺这一支）。
3. **不做图像结论**：没有从 HLE lab JPEG 推任何东西；也没有声称字段进了 ISP。本报告只回答
   "模型有没有执行这段代码"。
4. **不能反证字段的存在性**：本负结果说明"om-emu 不是取证工具"，不说明"字段不存在于运行时"。
   要回答后者需要能执行该段的执行环境（libsim + 驱动桩，或真机）或静态数据流分析。

## 6. 复现

```bash
node .tmp/omemu-dynamic/probe_hits.mjs base  .tmp/omemu-dynamic/hits_base.json  2500 1
node .tmp/omemu-dynamic/probe_hits.mjs menu1 .tmp/omemu-dynamic/hits_menu1.json 2500 1 "menu,down,down,down,ok,down,right,ok,menu"
node .tmp/omemu-dynamic/probe_hits.mjs scp   .tmp/omemu-dynamic/hits_scp.json   2500 1 "ok,down,down,right,right,ok,down,ok,ok"
node .tmp/omemu-dynamic/probe_hits.mjs multi .tmp/omemu-dynamic/hits_multi.json 3000 0 "info,down,up,left,right,ok,menu"
# 汇总：.tmp/omemu-dynamic/summary.json
```

每个 JSON 里有：`exact`（四个目标的命中与首中指令序号）、`range`（窗口命中）、
`seen604`（`0x604xxxxx` 执行过的 PC 与次数）、`hist`（1 MiB 直方图）、
`phases`（每段的指令数、GUI 状态码与状态名、lastStop）。
