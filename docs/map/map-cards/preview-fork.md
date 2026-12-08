# 预览与成片在 0x604B4B24 分岔：谁拷了什么

> `preview-fork` · `L2` · `draft` · revision 2 · updated 2026-11-22

0x604B4B24 是唯一 getter，外部只有两个调用者：预览侧 0x604AA297（0x9C B 原样拷到 out+0x1D）与成片侧 0x604B4E29（交织成 16×u32 到 obj+0xA4/obj+0xE8）。分岔前是同一份池块、零拷贝；LV 帧仍会走成片同款模式应用，所以四档 look 改动在预览路径上被读到。

**用例**：`live_view`、`still_write`

## 地址

`0x604B4B24`、`0x604AA297`、`0x604B4E29`、`0x6046AAB6`、`0x6046E9B5`、`0x6046EDC0`、`0x6046EAAF`、`0x604B500E`、`0x604AF0A9`、`0x605FFDC8`、`0x605FFE28`、`0x60600144`

## 函数

| 入口 | 名字 | 角色 | 证据 |
|---|---|---|---|
| 0x604B4B24 | color_block_getter | 唯一 getter，返回共享池块指针；分岔前零拷贝 | 静态已证 |
| 0x604AA228 | lv_color_copy | LV 侧调用 getter（0x604AA297），把 0x9C B 原样拷到 out+0x1D | 静态已证 |
| 0x604B4D25 | still_color_interleave | 成片侧调用 getter（0x604B4E29），交织到 obj+0xA4 与 obj+0xE8 | 静态已证 |
| 0x6046AAB6 | lv_frame_entry | LV 帧入口；向下进入 0x6046E9B5 / 0x6046EDC0 | 静态已证 |
| 0x6046EAAF | mode_apply_lv_fallback | LV 兜底走成片同款模式应用，调用矩阵链与色度链 | 静态已证 |

## 数据

| 地址 | 大小 | 名字 | 语义 | 证据 |
|---|---|---|---|---|
| 0x605FFDC8 | 0 | 共享块池 A | getter 按 key 查 0x60600144，返回池块指针 | 静态推断 |
| 0x605FFE28 | 0 | 共享块池 B | 第二块池；与 A 同一套 key 查询 | 静态推断 |
| 0x60600144 | 0 | 块池 key 表 | getter 查表用；表项指向池块 | 静态推断 |

## 门

| PC | 条件 | 默认 | 写者 | 证据 |
|---|---|---|---|---|
| 0x6046ED33 | class 3 快路：(8,a1)==0x702/0x703 + 一串 u16 相等 + (4,a2)==0 | 成立只置 mask 0x4（不含 tone 的 0x8/0x10000）；不成立走 0x6046EDC0 | 未定位 | 静态已证 |

## 调用 / 分发

| PC | 目标 | 类型 | 证据 |
|---|---|---|---|
| 0x604AA297 | 0x604B4B24 | direct | 静态已证 |
| 0x604B4E29 | 0x604B4B24 | direct | 静态已证 |
| 0x6046EDC0 | 0x6046EAAF | direct | 静态已证 |
| 0x6046EAAF | 0x604B500E | direct | 静态已证 |
| 0x6046EAAF | 0x604AF0A9 | direct | 静态已证 |

## 时机

LV 每帧；成片每张/每段一次；getter 本身无状态。

## 消费者

- 预览 out+0x1D
- 成片 obj+0xA4 / obj+0xE8
- ISP 脏位 0x8 上传

## 证据

| 结论 | 等级 | 来源 |
|---|---|---|
| 0x604B4B24 的外部调用者只有 0x604AA297 与 0x604B4E29 | 静态已证 | docs/map/preview-chain.md#L12 |
| 分岔前 getter 直接返回池块指针，不拷贝 | 静态已证 | docs/map/preview-chain.md#L13-L66 |
| LV 帧 0x6046AAB6 → 0x6046E9B5 → 0x6046EDC0 → 0x6046EAAF，走成片同款模式应用 | 静态已证 | docs/map/preview-chain.md#L14-L96 |
| 四档 look 的四个改动点都在预览路径上被读到 | 静态已证 | docs/map/preview-chain.md#L15 |
| 0x9C=156 B 与 16×3 + 16×3 + 16+16 的布局吻合 | 静态已证 | docs/map/preview-chain.md#L68 |

## 未解决

- [ ] 面板/EVF 像素侧（L5）未证；CPU 侧没有显示专用 gamma/3D LUT/环境光增益 → 面板 SPI / 硬件 trace；不靠刷机
- [ ] Portrait 偏灰的剩余候选在显示侧，与四档补丁无关 → 先做显示链对照，再决定是否值得碰
- [ ] 0x9C 每个字段的语义未全证 → 逐条读 0x604B4E29 的交织与 0x604AA30E 的循环
- [ ] 两个共享池块与 key 表的实际 size 未证；data.size=0 表示未知 → 读 0x604B4B24 的 key 查表与池块头，确认块长/字段布局

## 关联卡

`hsl-standard-gate`
