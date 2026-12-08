# 14 个 ART 的 recipe 宿主矩阵

日期：2026-11-30  
性质：只读静态 + 外部项目对照；不构建、不写卡、不刷机。  
目的：按 Jakob-zett 的宿主判据，判断 E-M10 II 的 14 个 ART 里，除 Grainy Film 外还有哪些能承载 film recipe。

## 0. 先纠正一处旧命名错误

`docs/color/HSL-ART-PATH.md` 早期把 P0 的 039 写成“ART6 针孔”，与真机键表冲突。

按 `docs/map/art-keys.md` 的真机 `ctx+8` 键：

- `0x01020068` = **颗粒效果 Grainy Film**
- `0x0101006C` = **柔和棕褐 Gentle Sepia**
- `0x01010077` = **线条 Key Line**

因此 P0 的 5 个 selector 命中对象是：

| P0 样本 | filter 字 | 实际效果 | 说明 |
|---|---|---|---|
| 039 | `0x01020068` | 颗粒效果 | Grainy Film 的一个子模式 |
| 043 | `0x0101006C` | 柔和棕褐 | Sepia 子模式 |
| 044 | `0x0101006C` | 柔和棕褐 | Sepia 另一对象/子模式 |
| 045 | `0x01010077` | 线条 | Key Line 子模式 |
| 046 | `0x01010077` | 线条 | Key Line 另一对象/子模式 |

即：**5 个对象只对应 3 个效果**；不是针孔/戏剧/水彩/复古。

## 1. Jakob 的宿主判据

Jakob 的 recipe = look 表 + tone + grain + grain size + tint + vignette。  
他的文档明确：

- **完整宿主只有 ART Grainy Film I/II**：颗粒只在这条 ART 管线里生成；插件把黑白打开成彩色，替换颜色表/tone/grain。
- **普通模式 Muted** 是降级宿主：look/tone 仍作用，但没有 grain。
- **ART Pin Hole** 只被提到暗角；所有 recipe 的 Vignette 留 Stock，Pin Hole 不是 recipe 宿主。
- 其他 ART 未被他用作宿主。

所以“宿主”至少分三档：

1. **完整 recipe 宿主**：look/tone/grain/tint 都能被插件控制；
2. **颜色/影调宿主**：能换 look/tone，但没有 grain；
3. **效果宿主**：只有该 ART 自己的 tone/effect 参数，不能换 look 表。

## 2. 14 个 ART 的矩阵

证据缩写：  
- **键** = `docs/map/art-keys.md` 真机键；  
- **selector** = `docs/color/HSL-ART-PATH.md` 的 `0x604B97F8` 命中；  
- **tone/effect** = `docs/map/art-tone-matrix.md` 的目录/效果参数；  
- **Jakob** = 外部项目文档/源码。

| # | ART（机内中文） | 键 | HSL selector | tone/effect | 颗粒 | 宿主判定 |
|---:|---|---|---|---|---|---|
| 1 | 浓郁色调 Pop Art | `0x01020064` | 否 | g7 tone | 无 | 效果宿主；不能换 look 表 |
| 2 | 柔焦 Soft Focus | `0x01010065` | 否 | 默认/结构 | 无 | 结构效果；不适合 |
| 3 | 淡雅色调 Pale & Light Color | `0x01020066` | 否 | g2 tone | 无 | 效果宿主；不能换 look 表 |
| 4 | 明亮色调 Light Tone | `0x01010067` | 否 | g3 tone | 无 | 效果宿主；不能换 look 表 |
| 5 | **颗粒效果 Grainy Film** | `0x01020068` | **是** | ART g0 / 自带黑白 | **有** | **完整 recipe 宿主**（Jakob 已证） |
| 6 | 针孔 Pin Hole | `0x01010069` | 否 | 结构/暗角 | 无 | 暗角宿主；不是 recipe 宿主 |
| 7 | 移轴 Diorama | `0x0101006A` | 否 | 结构/模糊 | 无 | 结构效果；不适合 |
| 8 | 负片冲印效果 Cross Process | `0x0102006B` | 否 | g4/g5/g6 或 g8/g9/g10 | 无 | 效果宿主；不能换 look 表 |
| 9 | **柔和棕褐 Gentle Sepia** | `0x0101006C` | **是** | 默认/单色 | 无 | **颜色候选**；单色底，需验证 |
| 10 | 戏剧化色调 Dramatic Tone | `0x0102006D` | 否 | effect 参数 | 无 | 效果宿主；不能换 look 表 |
| 11 | **线条 Key Line** | `0x01010077` | **是** | 结构线条 | 无 | **颜色候选**；输出线稿，不是 film |
| 12 | 水彩 Watercolor | `0x01010078` | 否 | 结构/笔触 | 无 | 结构效果；不适合 |
| 13 | 复古 Vintage | `0x01010079` | 否 | g11/g12/g13 tone | 无 | 效果宿主；不能换 look 表 |
| 14 | 部分颜色 Partial Color | `0x0103007A` | 否 | 独立 18 色轮 | 无 | 专用 UI；不是 recipe 宿主 |

另：**Muted（标准档）** 不在 14 ART 内，但按 Jakob 文档可作为“无颗粒”颜色/影调宿主。

## 3. 结论

1. **完整 recipe 宿主仍然只有 Grainy Film**；其他 ART 都没有 grain 生成器。
2. **颜色候选只有 3 个效果**：Grainy Film、Gentle Sepia、Key Line。  
   其中 Grainy Film 已是完整宿主；Sepia/Key Line 只是“有颜色表入口”，没有颗粒，且 Key Line 的输出是线稿，不适合作为 film 主宿主。
3. **Pin Hole 只能借暗角**；不是 recipe 宿主。
4. **Pop Art / Pale & Light / Light Tone / Cross Process / Dramatic Tone / Vintage** 有 tone/effect 参数，但没有 HSL selector，也没有插件可换的 look 表；要拿它们做宿主，需要另写 per-key hook，不是 Jakob 现成机制。
5. **Soft Focus / Diorama / Watercolor / Partial Color** 是结构/专用 UI，不适合。
6. 因此“多个 ART 宿主”的现实候选是：
   - 主宿主：Grainy Film I/II；
   - 无颗粒降级：Muted；
   - 实验性颜色候选：Gentle Sepia、Key Line（只验证颜色表，不承诺 film 观感）；
   - 暗角候选：Pin Hole（只借暗角）。

## 4. 下一步（只读/离线）

1. 对 Gentle Sepia 和 Key Line 各做一次 **静态/模拟** 的 selector→publisher→mask 链检查，确认它们的 look 表是否能像 Grainy Film 一样被替换；不要直接上机。
2. 在 Jakob 的 `main_look` 里确认 host 字段是否写死 Grainy Film；若要支持 Sepia/Key Line，需要新增 host 分支，不能只改 recipe 表。
3. 先做 Grainy Film 一档，跑通 loader + recipe + Fn + HUD；多宿主作为第二阶段。

## 5. 边界

- “HSL selector 命中”不等于“recipe 宿主”；本表不声称 Sepia/Key Line 已能承载 film recipe。
- 未构建、未写卡、未刷机；所有地址/键均来自现有静态文档与真机键表。
