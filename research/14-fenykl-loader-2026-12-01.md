# 14 · fenykl loader、标准 Muted 表入口与 record 边界

**Status:** loader 已验证；Muted 指针入口已证；record 映射未闭环  
**Evidence:** 真机 + 静态；不含模拟器行为结论  
**适用:** E-M10 Mark II，E120 1.4，stock `ff9d3023…`

## 问题

标准 V/N/M/P 的 HSL per-mode 路线已冻结。能否换一条同机型先例：用 fenykl loader 常驻，在标准 Muted 的 28B record 上做 recipe？本次先验证 loader 和 Muted 表入口，不承诺 12 色可控。

## loader

- 同机型 `atx/fenykl` loader 安装后正常开机；卡根 `FENYKL.BIN` 被加载，hello 插件写出 `FENYKL.LOG`；`FENYKL.TST` 一次性执行后删除。
- 恢复边界：删 `FENYKL.BIN`/`FENYKL.TST`，重启即回 stock；loader 不写 flash/EEPROM/settings。
- 只支持 CPU0 hooks/slots；E-M10 II 暂无 CPU1 runtime。Jakob 的 Muted 改色属于 CPU0 数据指针，不需要 CPU1。

## 标准 Muted 表入口

静态：

- `0x604B913A` 是 Muted 分支：`u8[1063,a3] != 0` 时读 `0x60600D2C`，否则读 `0x60600CF8`；
- 读出的指针指向 3088B 表；`0x604B93D8` native builder 处理 12 个 28B record 的 `+12/+14/+16` H/S/L，写输出 `+18/+20/+22`；
- `0x60486340` 还有 boot-time 8 表拷贝，说明这些 word 可能只是 boot 时表源，是否每帧重读需另证。

真机：

- 只读插件读出 `0x60600CF8=0x605EEFF0`、`0x60600D2C=0x605EFBC4`；
- 复制 3088B 表、改 record 后把 `0x60600CF8` 指向副本，真机 JPEG 出现局部灰块，标准 Muted 会消费这个指针；
- `mutedswap2` 全 S −256 只让部分色块变灰，不是 12 色独立控制。

## record 边界（来自同机型项目 COLOR-AXES）

- 12 个 28B record；record 0/1 的 6 个 H/S/L 字段与相邻表 owner 的超长 LUT transfer 重叠，简单 patch 会产生额外字节变化，作者放弃直接改；
- record 11 几何全 0，写 H/S/L 不会生成新的有效色区；
- 其余 record 也不是 11 个独立可视色区；12 个 PEN-F 色名不能照搬；
- 需要 pixel consumer 或 Olympus 软件对应实现，才能把 record 映射到颜色/亮度。

## 结论

- loader 路线可用；标准 Muted 表入口是活的；
- “改表有效”不等于“12 色可控”；
- 下一步只做离线 record 映射（单 record/单轴，避开 0/1/11），不再刷机；
- 不把本轮结果写成正式 look 已交付。
