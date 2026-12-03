# atx/fenykl（同机型 loader 与卡上插件）

- 仓库：<https://github.com/atx/fenykl>（commit `8c4052163aef8e23bbd625bba8a878eb1c0c311a`）
- 许可：MIT（Copyright (c) 2026 Josef Gajdusek）
- 我们实际用到的：
  - loader 的一次性加载与启动门控：卡根放 `FENYKL.BIN` 即加载，删文件即回到原厂；`FENYKL.TST` 可一次性执行；
  - `plugin.toml` 的 target/capability/body 组织方式，以及 CPU0 hook/slot 的权限边界；
  - 无 hook 改色彩矩阵的思路（CAS、关中断、uncached alias、owner 冲突回退）。
- 我们**没有**拿的：loader/插件源码或二进制不进仓库；loader 只在本机装过一次做验证；没有把它的实验设施接进来。
- 对我们的影响：这是"不刷机试一次"的前提。没有它，本项目只能走刷固件路线。
- 证据等级：真机（2026-12-01 安装 loader + hello 插件，`FENYKL.LOG` 落盘、可删除恢复）。
- 相关：`docs/plugins/filmkit.md`、`docs/map/MAP-UI.md`。
