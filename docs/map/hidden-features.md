# E-M10 II (E120) 隐藏物考古报告

> 范围：`analysis/00_0100_40300020.decoded.bin`（block 0，base `0x60021020`，21,364,672 B）
> 证据等级：**真机** = 相机上复现过；**静态(铁证)** = 字节/指针/表结构在镜像里可复核；**模拟** = 在模拟/内存里验证过；**推理** = 由结构推断、未验证。
> 本报告只读：除本文件外未改动任何东西，未接触相机与卡。

## §0 一句话结论

**这版固件里整包留着一套活的串口调试系统**——`System Utility COM`(S_SHELL) + `sc`(堆/阶段计时) + `bc`(防抖模糊補正，日文帮助) + `sdk api`(194 条) + `olnet`(Wi-Fi)，外加厂内 45 项自调整清单、寿命试验、显示测试图；代码与表全是真身，但它们统一挂在一个叫 `NIKOLQ` 的串口设备上，量产 E-M10 II 这口子没引出来——**看得见，摸不到**。

## §1 高置信度发现（静态铁证为主）

| # | 发现 | 地址 / 证据 | 可达性 | 若启用会怎样 |
|---|---|---|---|---|
| 1 | **`System Utility COM` 调试 shell** | 字符串区 `0x6009C8D3..0x6009EEA8`；入口函数 `0x60071677`；提示符 `":-) "` @`0x6009D1D9`；名称 `"S_SHELL"` @`0x6009D1CD`（xref 2：`0x6007169E`、`0x6007172E`）；帮助表头 `"- System Utility COM -"` @`0x6009C933`（xref `0x600706B3`） | 静态(铁证)：字符串+指针+分派代码三证齐全 | 全套在线调试：`mdump4/mdump2/mdump1` 读内存，`mem_put1/2/4` **写内存**，`mem_get*` 读，`od tsk/stk/sem/flg/dtq/mbx/mbf` 看内核对象，`OlyTaskDelete/Start/Stop/Wakeup`、`OlyEvent*`、`OlySemaphore*` 直接操作任务，`initbuff` 清日志缓冲。等价于一个没有密码的 root shell |
| 2 | **`fmem` 闪存调试子命令** | `0x6009EAxx` 区：`prm fmem <mode> <adrs> <size(KB)>`；模式 `000 BML_NormalWrite / 002 AdwordWrite / 101 NormalRead / 102 AdwordRead / 200 Erase / 300 STL_Write / 400 STL_Read / 500 STL_Delete / 601 STL_Init / 602 STL_Format / 603 STL_Open / 604 STL_Close`；另有 `makebbm/showbbm/speed/trace/running` | 静态(铁证)：同上，挂在 #1 的 `prm` 命令下 | **直接擦/写用户区闪存**。`fmem 200` = 擦块，`fmem 602` = STL 格式化。一条命令即可让固件区/参数区报废或重写 |
| 3 | **`prmdbg` 参数库调试** | `"prmdbg"` @`0x6009EABD`（xref `0x60075D28`）；子命令 `getval/getstr/setval/setstr/psave/pload/chkload/erase`；`clear` 支持 `1:CSV 2:CPRAM 3:BKRAM 4:FLASH 6:EEROM 7:MODE` | 静态(铁证) | 按名字读写整机参数库（含 EEPROM/CPRAM/BKRAM 域），可 `clear` 把校准参数清掉——比改菜单危险一个数量级 |
| 4 | **`bc` 防抖(IBIS/模糊補正) 日文调试命令组** | USAGE 文本 `"USAGE: bc (Blurring Correction)"` @`0x601A7505`（xref `0x60176B2A`）；命令名表 `0x601A790B..0x601A797A`：`version / rst / trg / setprm / setprm2 / getprm / getprm2 / com / debug_mode / log / mask / exec / aexec / dbginfo / bps / test` | 静态(铁证)：帮助文本 + 名字表 + 处理函数三者互指 | 直接对防抖驱动 SPI 发原始命令：`bc com <com> <rx> <data..>`；`bc bps <hex>` 改通信速率、`bc test <bps>` 从指定速率每档 −1Kbps 扫到通；`bc debug_mode 1/3/0` 开/抑制/关通信日志；`bc setprm <tag> <v>` 改防抖内部参数（陀螺增益/中心）——**改坏了手抖补偿就是歪的** |
| 5 | **调试日志落 SD 卡（`dbgterm`）** | `"%c:\dbgterm"` @`0x601A6C2C`（xref `0x6017257A`）；`fileif_mkdir` @`0x601A6C38`；扩展名 `".txt"` @`0x601A6C58`；CSV 头 `BC_DATA` @`0x601A7CDE`、`TS_DATA_SELECT%c,` @`0x601A7C9C`、`INTERVAL,%d` @`0x601A7C48` | 静态(铁证)：格式化串 + 建目录调用；调用链未跑通 | 在卡上建 `dbgterm` 目录，按周期把陀螺/防抖原始数据写成 CSV（`X/Y/uX/uY/dX/dY/iY/iX1/iX2/rYa/rPi/EIS/PIPR/usf/wifi/x/y/z/temp` @`0x601A79D1..0x601A7AC9`）。等于一台免费的数据记录仪 |
| 6 | **厂内自调整/自检清单 45 项** | `0x60AE186D..0x60AE4FB8`：`0:ADJ_SLF_AFLED_CHK(0x10000E00)` … `44:ADJ_SLF_QC_PBH_DIAL(0x10009032)`；模式串 `ADJ_MODE_MP / ADJ_MODE_TEST1 / ADJ_MODE_TEST2 / ADJ_MODE_REPAIR / ADJ_MODE_UNKNOWN` @`0x60AE2096..0x60AE20DA`；状态 `ADJ_POWER_ON_STATE=0` / `OFF_STATE=1` @`0x60AE1810`/`0x60AE1828`；动作表 `ADJ_SLF_ACTION_WAIT/REMOTE_WAIT/ACCE1..9/RESULT1,2/COUNTINPUT/KEY_INPUT/DIAL_INPUT/LED/STROBE1,2/EVF_RESULT` @`0x60AE500A..0x60AE558A` | 静态(铁证)；入口 `sdk api` 的 `itemNumber` 参数 | 产线自调：BC 增益、CM 中心、ISO/光谱/BV、暗噪、坏点(1/2)、ACCE 系列、USF、音频、触摸屏、**PRMDOWNLOAD/PRMUPLOAD（参数下载/上传）**、QC_SELF/QC_PBH。有 `TEST1/TEST2/REPAIR` 三种模式可选 |
| 7 | **寿命/耐久试验 `OlyHfwOpeLifTst`** | `OlyHfwOpeLifTst.cpp` @`0x60AF39F4`；项目名 `ANTI SHAKE / FOCUS / MIRROR FRAME1 / MIRROR FRAME2 / FLASH STROBE / DURABLE CCD / AF LED` @`0x60AF3A08`；`">>> LIFETEST_END"` @`0x60AF3F46`；`">>> strobe_life_test ENTER"` @`0x60AF3FCE`；微秒统计 `" --%5d[usec] count[%d] (end:%d - start:%d)"` @`0x60AF3EC4` | 静态(铁证)：函数名+项目名+统计格式；触发入口未定位（`0x60AF3A08` 仅表内自引用 `0x60AF3A5C`） | 连续敲反光板/对焦/闪光/防抖 N 千次并统计切换时间。**这是设计来把机器跑坏的测试**，在活机上跑 = 自杀 |
| 8 | **厂内显示测试图** | `"  test pattern TFT    : 0"` / `HDMI : 1` / `NORMAL : 2` @`0x60AE7A8B/0x60AE7AA5/0x60AE7ABF`；`"  test pattern C : 9"` @`0x60AE75BA`、`NULL : 9` @`0x60AE763F`；xref 各 2 条（`0x606D93CD/0x606D952C` 等，落在 `sdk api` 帮助表里） | 静态(铁证)：字符串 + 帮助表引用；执行端是 #9 的 `sdk api` | 在 TFT/HDMI/NORMAL 三种输出上打测试图（色条/灰阶/棋盘）——比连电脑看图快，但要先进 shell |
| 9 | **`sdk api` 调试 API（194 条）** | `0x60AE7677..0x60AE9FDC`；`"usage: sdk api %s ..."` 共 **194** 处；覆盖 `SC_DEBUG_DEVICE_SERIAL/MEDIA`、OSD 平面 `API_OSD_PLANE_LAYER1..3/WORK`、`API_IMAGE_PLANE_NORMAL/WIDE`、FlashAir(`OlyShell_FlashAir__*` `0x60AE8AD9..`)、GPS(`GPS_STATE_*`、`GPS_LOG_INTERVAL_*`)、LED、sound、alarm、test pattern、`PIXELMAPPING_REQ`(0x10009020 同族) | 静态(铁证) | 一个把整机硬件抽象层摊开的 API 面：建任务/事件/队列/信号量、抓 OSD buffer、读 GPS、点灯、放音、打测试图 |
| 10 | **Wi-Fi 调试 shell `olnet`** | `"Usage:"` @`0x60F3EE7E`，命令 `olnet tcp / olnet wlan / olnet tp / tcpip / wlan / init / ping / getip / tsoc_rcv / tsoc_snd / usoc_rcv / usoc_snd / igmp_stop / dhcpd_start / ttcp / mcast / ctlog` @`0x60F3F2FA..0x60F3F511`；默认 AP `OLYMPUSAP` @`0x60F3F8BE` + 口令 `oimc12345` @`0x60F3F8C9`；`"1factory "/"2factory "` @`0x60F3EDF7/0x60F3EE18` | 静态(铁证)：命令表+未知命令回显 `"unknown command "` @`0x60F3F511` | 在机上开 TCP/UDP 自环测试、`ping`、`dhcpd`，还能改 AP 的 SSID/口令/速率（`set_prm / brate`）。`ttcp`、`WPS` 明确写着 `"is not implemented"` |
| 11 | **`sc` 系统命令组** | `" sc debug commands"` @`0x601A6C74`（xref `0x601727DE`）；`sc heapshow`、`sc heaplist [count|small|large|middle|custom|apim|napim]`、`sc phase`、`sc timing show/start/stop/clear` @`0x601A6C87..0x601A6D6F`；输出 `SCTIMING SHOW/START/STOP/CLEAR` @`0x601A6E01..0x601A6E53` | 静态(铁证) | 看堆分区使用、开/关阶段计时器（`ttmr_dd1..dd5`）。属于"开发者自己用的性能仪" |
| 12 | **构建横幅 / 开发者痕迹** | `"Build Version: %s, "` @`0x60AE9EF6` + `" Build Date: %s, Time: %s"` @`0x60AE9F0A` + `"S0059_Ref_0.1"` @`0x60AE9F24` + `"Dec 13 2018"` @`0x60AE9F32` + `"12:10:45"` @`0x60AE9F3E`（xref：`0x606E2A44` / `0x606E2A4C`）；`"AppVer: S0051kaizen"` @`0x60BC29EE` | 静态(铁证)：横幅串 + 常量表成对 | `S0059_Ref_0.1` = 这套 shell 是**SDK 参考实现**直接编进量产品的遗留；`kaizen`(改善) 是版本行里的日式命名习惯。2018-12-13 12:10:45 午休前那次构建 |
| 13 | **`filedbg` 文件调试** | `"filedbg_hidden"` @`0x6062A624`；`"  chmod [+h|-h] NAME  - change hidden attr"` @`0x60629DE3` | 静态(铁证)：字符串；调用者未定位 | 通过调试口改卡上文件的隐藏属性——量产权限里没有的操作 |
| 14 | **colorTone 调试名表（23 槽 × 26B）** | `0x60ADB129`：`NONE/VIVID/NATURAL/FLAT/PORTRAIT/MONOTONE/IFINISH/POPART/TOY_PHOTO/SOFT_FOCUS/DAYDREAM/GRAINY_FILM/LIGHT_TONE/DIORAMA/CROSS_PROCESS/GENTLE_SEPIA/DRAMATIC_TONE/LIGNE_CLAIR/PASTEL/E_PORTRAIT/COLOR_CREATOR/VINTAGE/PARTCOLOR`；xref 仅 2（`0x606C2716`、`0x606C97DB`） | 静态(铁证) | 这是日志/断点名，不是菜单名：`TOY_PHOTO`=机内 Pin Hole(针孔)，`DAYDREAM`=Pale & Light Color(淡雅)，`PASTEL`=Watercolor(水彩)，`LIGNE_CLAIR`=Key Line(线框)，`IFINISH`=i-Enhance。**代码 = 100+序号** |

### 1.1 补充：启动任务表（用途待定，见 §3 冲突项）

`0x600396D0` 起步长 `0x1C` 共 40 项，字段形如 `{入口, 优先级, 栈大小, arg, id, 0, 0}`：

```
 id 6  60071677  prio 0x41  stack 0x1000   <- 就是 S_SHELL
 id 5  60E534F3  prio 0x42  stack 0x400
 id 7  60E481B3  prio 0x37  stack 0x1000
 ...
```

证据等级：**静态(铁证)**（表结构+入口=shell 函数）。"开机即创建"只能算 **推理**，理由见 §3 第 5 条。

### 1.2 命令清单（全部静态(铁证)，逐条来自帮助文本/名字表）

**核心 `System Utility COM`（`0x6009C94B..0x6009D1A2`，分组标题就是开发者的目录）：**

| 分组 | 命令 |
|---|---|
| `:Xtal Memory` | `ps` |
| `:Memory Utility` | `mdump4 / mdump2 / mdump1`（`usage: mdump4 [<address>] (<size>)`）、`mem_get4(mem_get) / mem_get2 / mem_get1`、`mem_put4(mem_put) / mem_put2 / mem_put1`（`usage: %s <address> <value>`） |
| `:Os DebugCommand` | `od tsk/stk/sem/flg/dtq/mbx/mbf`（各带 `1/2` 后缀 = 第二核）、`oserr` |
| `:Oly Common API` | `OlyTaskDelete/Start/Stop/Wakeup`、`OlyEventDelete/Set/Clear`、`OlySemaphoreDelete/Wait/Signal` |
| `:Init Log Out` | `initbuff` |
| `:Etc` | `dqsdelay`、`busmes`、`arbit`、`cpulog`、`usrSample`、`nmiset`（`Err %s name = %d not existent name` @`0x6009CEBB`） |
| `prm` 子命令 | `fmem`（见 §1 #2）、`prmdbg`（见 §1 #3） |

**`bc`（防抖/模糊補正，日文，帮助在 `0x601A7505`）：** `version / dbg / rst / trg / rq / setprm / setprm2 / getprm / getprm2 / com / debug_mode / log / mask / exec / aexec / dbginfo / bps / test`，另有 `siotx/siorx` @`0x601A7921/0x601A7927`（收发原语）。帮助里明确写着语义：`dbg v=1:使う/0:やめた`、`rq v=1:許可/0:禁止`、`debug_mode v=1:通信ログ表示/3:周期通信ログ抑制/0:通信ログ非表示`、`mask` 位含义 `bit0:BC_COM_GET_THROUGH_DATA / bit2:BC_COM_GET_ACC_DATA / bit3:1秒周期インターバルチェック`。

**`sc`（系统/堆/计时）：** `debug commands / heapshow / heaplist [count|small|large|middle|custom|apim|napim] / phase / timing show|start|stop|clear`。

**`olnet`（Wi-Fi）：** `init / ping / getip / tsoc_rcv / tsoc_snd / usoc_rcv / usoc_snd / igmp_stop / dhcpd_start / ttcp / mcast / ctlog / open / close / start / stop / state / sta_limit / set_prm / brate`。

**`sdk api`（194 条，`0x60AE7677..0x60AE9FDC`）里最值钱的几条：** 内存分配/释放（`Allocate OK! pointer = %x` @`0x60AE7E80`、`free memory pointer(HEX)` @`0x60AE7EBC`）、任意 4/2/1 字节内存搬移（`usage: sdk api %s dst src size` @`0x60AE7EDA`）、任务/事件/队列/信号量全套创建（`task ID = %d` @`0x60AE8125` 起一整段）、OSD 三平面取 buffer（`OSD Buffer get OK! pointer = %x` @`0x60AE8823`）、`test mode` 切换（`usage: sdk api %s testmode` @`0x60AD5981`）。

> 三条命令组互相独立：核心 shell 用 `help` 列表，`bc/sc/olnet` **不在 `help` 输出里** —— 也就是说，即使只拿到 `help`，还有三组命令是"没写进说明书"的。

## §2 中等置信度（需真机/模拟验证）

| # | 发现 | 地址 / 证据 | 待验点 |
|---|---|---|---|
| 1 | **串口设备名 `NIKOLQ`** | `"cannot read from NIKOLQ."` @`0x6009D1DE`；单独串 `NIKOLQ` @`0x6009D1EF`（作为整串尾部，无独立 xref） | shell 的读字符来自 `0x6006d206`，最终落到哪个物理口（UART？USB CDC？测试点？）未定。**推理**：量产权没有该设备，shell 起来后卡在读 |
| 2 | **CPU1/CPU2 双核告警** | `[SYS WANA] CPU1 NMI De Reboot!` @`0x6009D42F`、`CPU2 NMI De Reboot!` @`0x6009D473`、`CPU1 ADDEC De Reboot!`、`TailCPU Yo-in De Reboot!` @`0x6009D4B7`；核名 `CPU1_TSTT/TSTP/Ddsp/Edsp` @`0x6009D3A8..`、`CPU2_TSTT/TSTP/Ddsp` @`0x6009D4E2..` | 双核架构在 `sc`/`od` 里有 `od tsk1/tsk2`、`sem1/sem2` 等成对命令（`0x6009CDDC..0x6009CE59`）→ 调试壳能同时看两个核。**推理**：第二核是图像/防抖协处理器 |
| 3 | **乱码日文残留** | `"!!!!!: CPU1 Ha all Nomi]"` @`0x6009CD8E` | 原文应是「CPU1 は all のみ」。Shift-JIS 被写坏成罗马字，说明这行是日本开发者手打的，且经手过编码转换。**静态(铁证)** 的字符串，含义 **推理** |
| 4 | **`alarm` 定时器命令组** | `alrm / aset / aclr / arem / astop / astart / atst / atst2` @`0x601A7272..0x601A72BC`；`"--bc_adj--"` @`0x601A72C4`；`stab.standby/detect/correct` @`0x601A72D0..0x601A72F6` | 属于 `bc` 同一处理函数；`stab.*` 是防抖状态机观测点 |
| 5 | **通信速率自搜** | `"bps: %d -> OK (count=%d)"` @`0x601A73E8`、`"bps: %d -> NG"` @`0x601A7402`、`"tx_size/rx_size/tx_data[%d]/rx_data[%d]"` @`0x601A742F..0x601A7484` | `bc test <bps>` 真的会逐档试探 SPI 时钟。真机上若跑，能测出防抖 SPI 的通信余量；也有概率把驱动挂死 |
| 6 | **PictBridge/DPOF 打印纸型表（60+ 项）** | `SIZE_A0..SIZE_A9`、`SIZE_B0..B9`、`SIZE_HIVISION`、`SIZE_11X17`、`SIZE_4X8PANORAMA`… @`0x60AE6ED0..0x60AE7410`；`PRINT_MODE_NORMAL/ALL/MULTI/ALL_INDEX/DPOF` @`0x60AE7524..0x60AE759C` | E-M10 II 的 UI 里没有打印尺寸菜单 → **推理**：这是 DPOF/PictBridge 库连带进来的死表（卡上 DPOF 打印才用得到，机内无入口） |
| 7 | **未实现桩** | `"WPS is not implemented."` @`0x60F3EF27`；`"ttcp is not implemented"` @`0x60F3F924` | 确认这两条命令在被调用时只回一句话；不算彩蛋，但说明 shell 是"照着参考实现抄、没抄完" |

## §3 否定项（查过但没有的）

1. **没有"恢复出厂隐藏页"或多余画面模式。** 三方对账：菜单顺序表 `0x6037F7C0`(23×u32)、值→名表 `0x60D717B8`(23×36B)、colorTone 名字表 `0x60ADB129`(23 槽) 全部 23 项，`colorTone` 代码 100..122 中 **1..22 每一个都能对上机内的一项**（i-Enhance 106 / Vivid 101 / Natural 102 / Muted 103 / Portrait 104 / Monotone 105 / e-Portrait 119 / ColorCreator 120 / 14 个艺术滤镜 107..118,121,122），`NONE(100)` 是占位，`Custom` 是菜单伪项、不占枚举槽。**结论：没有"编了但没入口"的画质模式。**
2. **没有 "Ciallo" 类彩蛋文本。** 对 ASCII 串做关键词扫（`ciallo/hello/foo/haha/neko/inu/kuma/usagi/sushi/ramen/samurai/ninja` 等）全部误报（命中都是 `Photograph`/`isAnimation`/`WatchDog` 这类子串）。真彩蛋是人类痕迹：#12 的构建横幅、#2-3 的日文吐槽与乱码、`kaizen` 版本行。
3. **没有 UART 字面量。** 全镜像 `UART` 0 处；串口被抽象成设备名 `NIKOLQ`，所以无法从字符串断定物理引脚/电平。
4. **没有 magic key。** `0xDEADBEEF`/`0x5A5A` 类立即数在 shell 分派里不存在；命令匹配置信是靠 `help`/命令名表 + 字符串比较（`0x600706xx` 区），不是后门常量。
5. **`0x600396D0` 任务表用途存疑（重要反证）。** 该表 40 项里有 **15 项入口落在 `0x60E0_0000` 以上**（如 `60E40E9B`、`60E534F3`、`60E84D02`），而既有结论 `docs/map/dead-zones.md` 说 `0x60E00000` 区**不进内存**。两者矛盾 → 可能是 (a) 该区其实是第二个 bank 被映射、dead-zones 的结论只对某一路径成立；或 (b) 这张表不是运行时任务表（比如是烧录/符号表）。在没有真机/模拟证据前，**shell "开机即创建" 只能记为推理**。
6. **未覆盖**：容器块表里的位图/音频资源没有逐块比对引用计数（`sound_addr` @`0x6009E256` 只见到名字，未见独立音频区载荷）；`docs/map/art-slots.md` 提到的 `n12/n13/n14`、`k14..k21` 零引用问题本次未复核。这两项留给下一轮，不算否定。

## §4 建议的下一步（≤3 条）

1. **（不必刷机）确认 shell 是否真的在跑。** 用现有模拟/内存探针读 `0x600396D0` 表末项之后的表项数、以及 shell 任务 TCB 的状态字（`0x41` 优先级、`0x1000` 栈）；若 TCB 处于等待读字符状态，就顺着 `0x6006d206` 往下找输入队列来源——**找到输入通道就等于拿到活 shell**，风险高、回报最高。判定标准：TCB 状态 ≠ 休眠，且 `":-) "` 能出现在某个环形缓冲里。
2. **（不必刷机）把调试命令面整理成第二份地图 `docs/map/debug-shell.md`。** 本轮已定位：核心 40+ 命令、`sc` 8 条、`bc` 16 条、`sdk api` 194 条、`olnet` 20 条；缺的是每条的处理函数地址（`0x600706xx..0x600717xx` / `0x60176000..0x6017xxxx` / `0x606D6xxx` 帮助表 / `0x60F3F2xx`）与参数格式。纯静态可做。
3. **（必须刷机/改机，且强烈不建议）** 把 `ADJ_MODE` 改成 `TEST1/TEST2`、或触发 `OlyHfwOpeLifTst` 的 `FLASH STROBE`/`MIRROR FRAME` 项，会真的连续敲快门与闪光。只在报废机上做，且要能改回去。**不要在有保修/在用的机器上试。**

## §5 方法与复核命令

```bash
cd /g/em10fw
# 0) 解码（把任一固件块解成裸镜像）；本轮全部基于已解码的 block 0
python tools/oly_container.py            # payload = oly_container.parse(open(p,'rb').read())[0].payload

# 1) 指针 xref 计数（本报告所有 "xref n" 都是这个口径：镜像里搜 4 字节 LE 地址）
python - <<'PY'
import struct
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
def xref(a):
    p=struct.pack('<I',a); o=[]; i=d.find(p)
    while i>=0: o.append(i+B); i=d.find(p,i+1)
    return o
for a in (0x6009D1CD,0x6009D1D9,0x6009C933,0x601A7505,0x60AF3A08,0x60AE9EF6,0x60ADB129):
    print(hex(a),[hex(x) for x in xref(a)])
PY
# 期望：S_SHELL 2 条(0x6007169E,0x6007172E)；":-) " 1 条(0x600716DF)；
#       帮助表头 1 条(0x600706B3)；bc USAGE 1 条(0x60176B2A)；
#       lifttest 项目名 1 条(0x60AF3A5C，表内)；构建横幅 1 条(0x606E2A44)；
#       colorTone 名字表 2 条(0x606C2716,0x606C97DB)

# 2) 反汇编 shell 主循环（提示符 → 读字符 → 分派）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin --base 0x60021020 \
  --off $((0x60071640-0x60021020)) --len 300
# 期望：0x6007169C 起打印 S_SHELL，0x600716B4 循环读(0x6006D206)、
#       0x600716DD 打印 ":-) "、0x600716EC 调分派 0x600715F7

# 3) 按 ':' 找命令名表 / 帮助文本布局
python - <<'PY'
import re,sys; sys.stdout.reconfigure(encoding='utf-8',errors='replace')
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
for m in re.finditer(rb'[\x20-\x7e]{3,}',d[0x6009C8D0-B:0x6009D230-B]):
    print("%08X %s"%(m.start()+0x6009C8D0,m.group().decode('latin1')))
PY

# 4) 日文调试帮助（Shift-JIS 区）——bc USAGE 全文
python - <<'PY'
import sys; sys.stdout.reconfigure(encoding='utf-8',errors='replace')
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
s=d[0x601A7500-B:0x601A7900-B].split(b'\0')
for x in s:
    if x: 
        try: print(x.decode('shift_jis'))
        except: pass
PY

# 5) 启动任务表
python - <<'PY'
import struct
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
for i in range(40):
    a=0x600396D0+i*0x1C
    print("%2d %08X prio %02X stack %5X"%((i+1,)+struct.unpack_from('<I',d,a-B)[:3]))
PY
# 期望：第 6 项 = 60071677 prio 41 stack 1000；且第 7 项起多为 60E4/60E5/60E8 开头（§3-5 的矛盾点）

# 6) 关键词反查（否定项复核）
python - <<'PY'
import re
d=open('analysis/00_0100_40300020.decoded.bin','rb').read()
for kw in (b'UART',b'ciallo',b'Ciallo',b'0xdeadbeef',b'SERVICE',b'FACTORY'):
    print(kw, len(re.findall(re.escape(kw),d)))
PY
# 期望：UART 0；ciallo 0；SERVICE/FACTORY 少量且均非 UI 文案（factory 命中是 wlan 调试打印 1factory/2factory）
```

**判读约定**：凡本报告标"静态(铁证)"的，用上面 1/3/4/5 号命令应能在原地址复现同样的字节；标"推理"的用反汇编或模拟才能定论，不要直接拿去做刷机决策。
