# 门 B 模拟证据卡（om-emu / E120）

本目录是 `docs/map/use-cases/*.json` 中 `evidence[]` 条目的原始证据（level = 模拟），每张卡对应一次可复现的模拟器实验。

| 文件 | 用例 | 结论摘要 |
| --- | --- | --- |
| `emu-device-control.json` | （装置对照） | settings 区 watchpoint 1350 次 / 19 PC；`0x6047/48/49` 三页 0 PC → 装置有效 |
| `emu-mount-fs-badcard.json` | mount_fs | 坏 FAT：固件 mount 返回 `0x0E08`，lab 自动 format 后 mount `0x0` |
| `emu-mount-fs-cardout.json` | mount_fs | 运行期拔卡→重插：`dcf card out`、`sdmem 0x0`、`drive 0x3700→0x3780` |
| `emu-mount-fs-nocard-boot.json` | mount_fs | 无卡开机被 lab 以 StorageError 拦截，固件路径不可观察 |
| `emu-still-write-nocard.json` | still_write | 无卡按 S2 无 fileif 请求、卡写数不变；拍摄为 HLE |
| `emu-playback-nocard.json` | playback | 无卡 PLAY → GUI `0x0605`，无文件读取 |
| `emu-menu-nocard.json` | menu_ui | 无卡 MENU → GUI `0x1102`，无存储错误请求 |
| `emu-half-press.json` | half_press | 按 S1 GUI `0x108` 不变，无 AE/AF 证据 |

口径与逐用例分类见 `docs/map/EMU-GATE-B.md`：**没有一条升为“模拟已证”的错误处理路径**；门 B 维持 4/10。
