# FILMSIM 是什么（证据与结论）

## 一、它是什么

`em10-fw` 项目（`refs` 之外的 `.research_tmp/em10/`，针对 **E-M10 一代**、固件 `OLY_E_113_1400_0000_0000.BIN`）的 README 原文：

> Taking apart the firmware of the Olympus OM-D E-M10 — the original Mark I … a loader that runs code off the SD card without reflashing, and a FreeRTOS port to the camera's own CPU.

它是**社区 homebrew**，不是 Olympus 功能。插件接口是 `plugins/sdk/em10.h`（homebrew plugin interface, API v7）：

- 插件是 `C:\PLUGINS\` 下的 `.EMP`，由 `C:\PLUGINS\LOAD.TXT` 点名；
- 固件里的 loader 在"打开 Homebrew 页"或"显影一张照片"时读入、重定位到插件竞技场、调一次 `em_main(api, self)`；
- 三个核不共享 cache：代码/rodata 走 cached 视图（`0x6xxxxxxx/0x7xxxxxxx`），`.data/.bss/alloc` 走 uncached（`0xAxxxxxxx/0xBxxxxxxx`）；
- 调固件函数的方式是 `em_fwcall`（`call fn,[regs],imm` 的等价物，`regs` = d2 0x80 / d3 0x40 / a2 0x20 / a3 0x10）。

## 二、FILMSIM 的算法（`plugins/filmsim/filmsim.c`）

每个 look = **9 个整数**：`sat, contrast, lift, wcb, wcr, scb, scr, hcb, hcr`。

- `sat`（Q8）→ 整体饱和度；`contrast` → 中调抛物线对比；`lift` → 抬黑；
- `wcb/wcr` → 整体冷暖；`scb/scr` → 阴影色偏；`hcb/hcr` → 高光色偏（= 分离调色）；
- 逐像素：`Cb<<8|Cr` 查 **64 Ki 表** → 新 (Cb,Cr) + 亮度修正；亮度走 **512 项 tone**；再用该像素的**平均亮度**查 **256 项分离调色表**；颗粒是确定性 hash，中间调最强。
- 七个 look：Off / Chrome(190, 冷暖微偏) / Gold(300, warm) / Bleach(110, 高对比、不染色) / Cross(青阴影黄高光) / Teal(青阴影橙高光) / Faded(lift 22, matte)。

## 三、对我们的三条结论

1. **"二代被阉割"不成立**：一代的这件事靠 SD 卡插件 + 社区 loader 实现，属于外挂，不是固件功能；二代只是没人移植。
2. **它证明了架构上"主 CPU 能算像素"**（在一代）：插件在显影路径上逐像素处理，JPEG 编码仍调固件函数完成——所以"没有 Huffman 表"不等于"不能出片"。
3. **待查（离线可做）**：我们的镜像里有没有 develop 钩子 / 插件竞技场 / `LOAD.TXT` 这类字符串。有 ⇒ 主 CPU 像素后处理这条路对二代也开着；没有 ⇒ 这条路关着，只能靠 ISP 的表。

## 四、对我们拟合目标的影响

FILMSIM 的 9 参数里，`sat / 冷暖` 我们能落矩阵，`contrast / lift` 能落 tone，**`阴影/高光 CbCr` 我们没有通道**——除非 12 区那十张表本身就是按亮度分段的（`docs/map/zonal-feed.md` 的未决项）。
所以色卡回来后第一件事是定 12 区结构，而不是调参数。
