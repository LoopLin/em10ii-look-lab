# HSL 在标准档为什么没接通：分发器与两道门

> `hsl-standard-gate` · `L2` · `draft` · revision 2 · updated 2026-11-22

标准拍照走 0x604BAB14 → 0x604BA774（简单 builder），永不调用 0x604BAB67 → 0x604BA83F → 0x604B97F8（HSL 完整 builder）；且 0x604B7AFF 的 *(ctx+0x3C0)!=0 与 0x604B97F8 的 ctx+0x24A!=0 两道门在标准档均为假。

**用例**：`still_write`、`live_view`

## 地址

`0x604B500E`、`0x604BAB14`、`0x604BA774`、`0x604BAB67`、`0x604BA83F`、`0x604B97F8`、`0x604B7AFF`、`0x604BAB27`、`0x605F5A64`、`0x605F0798`

## 函数

| 入口 | 名字 | 角色 | 证据 |
|---|---|---|---|
| 0x604B500E | color_builder_dispatch | 按 ctx+0x10 与 u16(ctx+0x1C) 选择色彩 builder | 静态已证 |
| 0x604BAB14 | standard_builder_entry | 标准档入口；内部 call 0x604BA774 | 静态已证 |
| 0x604BA774 | simple_builder_no_hsl | 简单 builder，只做矩阵/基础色彩，不调用 HSL 读取器 | 静态已证 |
| 0x604BAB67 | hsl_builder_entry | 完整 builder 入口；内部 call 0x604BA83F | 静态已证 |
| 0x604BA83F | full_builder | 完整色彩 builder，内含 0x604B97F8 | 静态已证 |
| 0x604B97F8 | hsl_reader_two_gates | HSL 读取与上传；第二道门 ctx+0x24A | 静态已证 |
| 0x604B7AFF | sixaxis_gate | 六轴入口门；标准档为 0 时直接走 0x604B7EC6 | 静态已证 |

## 数据

| 地址 | 大小 | 名字 | 语义 | 证据 |
|---|---|---|---|---|
| 0x605F5A64 | 0 | HSL 真集 | 10 槽；stock 全 0；槽 0..7 为 u32 曲线，8/9 为 u16（按 0x604B97F8 读取形态） | 静态推断 |
| 0x605F0798 | 0 | HSL 平表 | 8 张中性 + 2 条真曲线，mask 0x07DF；仅在 filter==0x0101006C 且 u16(ctx+0x0C)==0x0201 时使用 | 静态推断 |

## 门

| PC | 条件 | 默认 | 写者 | 证据 |
|---|---|---|---|---|
| 0x604B7AFF | *(ctx+0x3C0) != 0；ctx+0x3C0 = settings+0x3414 | 标准档为 0 → 0x604B7EC6，不读六轴/HSL 表 | 未定位 | 静态已证 |
| 0x604B97F8 | ctx+0x24A != 0；==0 时只有 filter==0x0101006C 且 u16(ctx+0x0C)==0x0201 才用平表 0x605F0798，否则 call 0x604B9738 关闭 | 标准档未证非 0；倾向关闭 | 未定位 | 静态已证 |

## 调用 / 分发

| PC | 目标 | 类型 | 证据 |
|---|---|---|---|
| 0x604B500E | 0x604BAB14 | dispatch | 静态已证 |
| 0x604B500E | 0x604BAB67 | dispatch | 静态已证 |
| 0x604BAB27 | 0x604BA774 | direct | 静态已证 |
| 0x604BAB67 | 0x604BA83F | direct | 静态已证 |
| 0x604BA83F | 0x604B97F8 | direct | 静态已证 |

## 时机

每次模式应用；LV 与成片共用 0x604B500E。HSL 完整 builder 当前只有 ART 路径可达，标准档不执行。

## 消费者

- out 镜像 → ISP 脏位 0x8 上传
- 矩阵/色度同一条模式应用链

## 证据

| 结论 | 等级 | 来源 |
|---|---|---|
| 标准档只走 0x604BAB14 → 0x604BA774，不调用 HSL builder | 静态已证 | docs/map/open-channels.md#L16 |
| 标准档 ctx+0x10=0、u16(ctx+0x1C)=0x0100 时停在 0x604BAB14 | 静态已证 | docs/map/open-channels.md#L119-L127 |
| 0x604B7AFF 门要求 *(ctx+0x3C0)!=0，标准档为 0 | 静态已证 | docs/map/open-channels.md#L15 |
| 0x604B97F8 第二闸 ctx+0x24A 与平表使用条件 | 静态已证 | docs/map/open-channels.md#L128 |
| P1 把 0x604BAB27 的 call 改到 0x604BAB67，并落空 0x604B983F/48 的 bne；编码已核对，未上机 | 静态已证 | docs/map/open-channels.md#L134-L136 |

## 未解决

- [ ] ctx+0x1C 高字节的写入者未定位；它决定 0x604BAB14 vs 0x604BAB42 → trace src+0xA4+8 的 16-word copy，并从 0x60487114 反向查
- [ ] HSL 端到端（分发→0x604BAB67→0x604BA83F→0x604B97F8→out）未跑完；libsim 在 59 条指令处 fault → 补代码/内存映射后用 libsim 再跑，先拿到 out 镜像
- [ ] P1 call 重定向的实际画面效果未验 → 先 libsim/strict，再一次单拍探针包；不直接刷
- [ ] 真集/平表的实际 size 与槽宽未证；data.size=0 表示未知，不是 0 字节 → 逐条读 0x604B97F8 的索引/步长，确认 10 槽的字节边界后再填 size

## 关联卡

`preview-fork`
