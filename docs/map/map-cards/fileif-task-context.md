# SD 文件 API 的入口、调用面与任务上下文

> `fileif-task-context` · `L3` · `draft` · revision 2 · updated 2026-11-22

fileif_* 共 22 个，写文件最小充分集是 fopen 0x6056570C / fread 0x605649BB / fwrite 0x605648AF / fclose 0x60564832；每个入口先过 trace 闸门 0x6056FBDF，正常路径落到 0x60570DC0 / 0x60571FB1 / 0x60571917 / 0x60571318。设备侧路径是 %c:\...，无目录枚举入口；debug shell 0x60565A3C 静态不可达。能否从拍摄任务上下文调用仍未证，这是 M1c 单拍探针要回答的。

**用例**：`mount_fs`、`still_write`、`playback`

## 地址

`0x6056570C`、`0x605649BB`、`0x605648AF`、`0x60564832`、`0x6056FBDF`、`0x60570DC0`、`0x60571FB1`、`0x60571917`、`0x60571318`、`0x6056556D`、`0x6056561E`、`0x6062DA10`、`0x603A9CD1`、`0x606292A7`

## 函数

| 入口 | 名字 | 角色 | 证据 |
|---|---|---|---|
| 0x6056570C | fileif_fopen | 打开文件；path=a0, flag=d0, mode=a1 | 静态已证 |
| 0x605649BB | fileif_fread | 读文件；buf=a0, size=d0, n=d1, handle=a1 | 静态已证 |
| 0x605648AF | fileif_fwrite | 写文件；buf=a0, size=d0, n=d1, handle=a1 | 静态已证 |
| 0x60564832 | fileif_fclose | 关闭文件；handle=a0 | 静态已证 |
| 0x6056FBDF | fileif_trace_gate | 每个 fileif 入口先调的日志闸门；0=直接实现 | 静态已证 |
| 0x60570DC0 | dosfs_open_impl | fopen 正常路径实现 | 静态已证 |
| 0x60571FB1 | dosfs_read_impl | fread 正常路径实现 | 静态已证 |
| 0x60571917 | dosfs_write_impl | fwrite 正常路径实现 | 静态已证 |
| 0x60571318 | dosfs_close_impl | fclose 正常路径实现 | 静态已证 |
| 0x6056556D | get_media_status | 返回媒体状态 u16 | 静态已证 |
| 0x6056561E | fileif_exists | 路径存在性检查 | 静态已证 |

## 数据

| 地址 | 大小 | 名字 | 语义 | 证据 |
|---|---|---|---|---|
| 0x6062DA10 | 0 | %c:\DCIM 设备侧路径模板 | 盘符由运行时取；设备内部一律用 %c:\...，不要硬编码 A:/J: | 静态已证 |
| 0x603A9CD1 | 0 | DCOLYMP 8.3 升级目录 | 升级/出厂流程使用的 8.3 目录名；另一份常量在 0x60F6E868 | 静态已证 |
| 0x606292A7 | 0 | EXFAT 字符串 | FAT 层字符串存在；本机是否支持 exFAT 未证 | 静态推断 |

## 门

| PC | 条件 | 默认 | 写者 | 证据 |
|---|---|---|---|---|
| 0x6056FBDF | 返回 0/1/2；0=不记日志直接调实现，1/2=先分配 0x80 日志再 call 0x6006D2DA | 0 | 未定位 | 静态已证 |

## 调用 / 分发

| PC | 目标 | 类型 | 证据 |
|---|---|---|---|
| 0x6056572F | 0x60570DC0 | direct | 静态已证 |

## 时机

按调用者需要；不是逐帧。能否从拍摄任务上下文调用未证；M1c 单拍探针就是为回答这个问题。

## 消费者

- AVM 录像 [AVM_FILE_IF]
- 相册 [ALBM]
- HTTP/CGI 下载
- play_rom 加载
- GPS 日志
- SD 速度分级测试
- C:\dbgterm 调试终端

## 证据

| 结论 | 等级 | 来源 |
|---|---|---|
| fileif 家族 22 个函数，四个最小充分集已静态定位 | 静态已证 | docs/analysis/sd-file-api.md#L16-L21 |
| 每个 fileif 入口先 call 0x6056FBDF；0 时直接调实现 | 静态已证 | docs/analysis/sd-file-api.md#L48-L61 |
| 没有具名目录枚举入口；DCFSEARCH_* 只是日志标签 | 静态已证 | docs/analysis/sd-file-api.md#L27 |
| debug shell 0x60565A3C 静态不可达 | 静态已证 | docs/analysis/sd-file-api.md#L28 |
| 调用约定：fopen(a0=path,d0=flag,a1=mode)；fread/fwrite(a0=buf,d0=size,d1=n,a1=h)；fclose(a0=h) | 静态已证 | docs/analysis/sd-file-api.md#L52-L57 |
| 设备侧路径模板是 %c:\...，盘符运行时取 | 静态已证 | docs/analysis/sd-file-api.md#L90 |

## 未解决

- [ ] 盘符运行时值未证（A:/J: 不确定） → M1c 探针里试 DCOLYMP\E1200001.BIN、\DCOLYMP\...、A:\DCOLYMP\...、J:\DCOLYMP\... 四条路径
- [ ] fileif 能否从拍摄任务上下文调用未证 → M1c 单拍探针：APP1 装配入口触发，一次刷机回答
- [ ] exFAT 是否支持未证 → 读 FAT mount 分支；或探针里只带 FAT16/32 卡
- [ ] 路径模板的实际长度与字段布局未证；data.size=0 表示未知 → 读 0x6056BD34 / 0x6056CC4C 对 0x6062DA10 的引用，确认模板长度

## 关联卡

`preview-fork`
