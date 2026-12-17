# START HERE（15 分钟看懂这个项目）

> 最后更新：**2026-12-17**。本页是给新读者的地图；**现行进度只看 [根 README](../README.md) 的进度首屏、[2026-12-17 研究快照](releases/2026-12-17.md) 和 [PLAN-MAP](PLAN-MAP.md)**。旧版入口已归档到 [`archive/START-HERE-pre-2026-12-17.md`](archive/START-HERE-pre-2026-12-17.md)。

## 1. 这是什么

把奥林巴斯 **E-M10 II（E120 1.4）**做成一台“胶片盒”：卡根放一个插件，开机后出现我们自己的胶片菜单 **FocusOS（FOS）**，选定胶卷后机内直出该卷风格；同时把固件怎么工作写成可复算的公开档案。**不商业化**。发行仓只放文档、脚本与我们自有的研究数据，**不含官方固件、loader/插件 BIN、商业 LUT、相机照片**。

两层：

| 层 | 做什么 | 在哪看 |
|---|---|---|
| 逆向/固件知识 | 找安全可改的 RAM 表、指针、门与回调点 | [notes/README](notes/README.md)、[map/README](map/README.md) |
| 应用/产品 | filmkit 插件：FOS 页面 + 卷参数 + 卷规格（ISO/WB） | [plugins/filmkit](plugins/filmkit.md)、根 [LOOKS](../LOOKS.md)、[QUICKSTART](../QUICKSTART.md) |

## 2. 现在走到哪了（四态）

- **已成立**：卡根 `FENYKL.BIN` 由 fenykl loader 加载；FOS v2 页面（Fn1 单击开/关、左右分类、上下换卷、OK 应用）；配套固件每帧跳板让开页/切卷不闪、关页恢复原厂 HUD；B9 每卷 HSL 门控表真机验证并归档。
- **验证过**：A15 v0.3.1 界面（字模/行距修复）经用户真机确认；C11 ISO/WB 预设写入→落盘→读回→恢复真机闭环；A14 规格规则落地为“选卷 OK 一次性只写推荐 ISO，不抢手改 WB”；11 卷最终外观来自 Muted 源离线拟合（外观真机验收仍待做）。
- **未证**：数值 Kelvin / WB 捕获写入；A15 各卷逐张真机外观准确度；A8 22 场景验收；首次一次开机蓝绿错色原因。
- **暂停**：A16 罐体素材、A11 触屏、A3 EXIF 卷名、A10 任意 LUT→补丁未开工。

## 3. 相机 = 小电脑 + 一条成像流水线

```
启动层   bootloader → 校验固件 → 载入主程序 → 起任务/中断
相机层   模式盘、按键、菜单、对焦/测光、拍一张的流程
成像层   传感器 → 去马赛克/降噪 → 白平衡 → 色彩校正 → tone → 局部色彩(HSL/色表) → 锐化 → JPEG → 写卡
插件     启动层结束后，loader 从卡根读 FENYKL.BIN，装入内存运行 plugin_main()
```

- 插件能改**机内 JPEG 的成像参数与 RAM 表**；不影响 RAW/ORF。
- 当前 filmkit 每条胶卷写三类参数：**共享 256 点 tone** + **3×3 行和归一的色彩矩阵** + **B9 每卷 12 扇区 HSL 字段**（只有有效 7 条被相机消费）。
- 配套固件只为“别擦插件画的页面”加了一个 5 字节 `gpi_flush` 跳板，每帧调用插件注册的回调；**插件不在时原样 no-op**，原厂行为不变。
- 设置走机身自己的 API：`fw_api_setting_get/set`；**ISO 是设置 id 6**（LOW 写 2≈ISO100），**WB 预设是设置 id 9**（实测 1 钨丝灯 3000K、3 荧光灯 4000K、6 日光 5300K、8 阴影 7500K）。写后要等约 0.4–0.6 s 落盘再读。

## 4. 已验证的通道（细节见 notes / plugins）

| 通道 | 关键事实 | 证据 |
|---|---|---|
| 每帧跳板 | `gpi_flush 0x6093012B`→cave→`FKFR` 检查→插件入口；no-op 安全 | 真机 |
| tone / 矩阵 | 早期四档固件补丁与当前 filmkit 都用到；当前 11 卷标定写在插件里 | 真机 + 离线拟合 |
| B9 HSL 门控 | 3028 B 表@Muted 槽 `0x605EEFF0`；12×28B 记录+ LUT；有效 mask `0x03c7`；H/S/L 字段与 rec0 幅度真机校准；幅度公式含推理 | 真机为主；桌面原生探针只作对照 |
| C11 设置 | id6 ISO / id9 WB 预设；数值 Kelvin、捕获、全枚举未证 | 真机 + 模拟 |
| FOS 页面 | OSD 自绘、层栈、INFO/Fn 键码；原厂 HUD 回收见 notes/70 | 真机 |

**早期路线已冻结/判死的内容**（四档常驻 HSL 固件补丁、APP1 一次性、触屏等）只在 notes/archive 作史料，不是现行产品能力。

## 5. 证据怎么说

公开统一用四个状态词：**已成立 / 验证过 / 未证 / 暂停**，每条结论标证据等级：**真机、桌面原生模拟、模拟、静态、推理**。规则：

- 模拟通过 ≠ 真机闭环；用 om-emu 验证补丁必须带 `--patch`，否则跑的是原版。
- 桌面原生探针（Windows 调官方 DLL）帮我们提假设、对齐字段，不等于真机 ISP。
- ΔE 小只说明离线接近参考 LUT，不证明真机好看/准确；B9 幅度换算是推理，可能要按真机逐卷微调。
- 跨机型地址不可照搬；原厂表“原地写无效”还是“复制重指”要看具体表。
- 日志读后归档并从卡上删除；绝不格式化卡；构建先归档再写卡。

## 6. 上机安全一页纸

完整见 [SAFETY](../SAFETY.md) 与 [QUICKSTART](../QUICKSTART.md)。

- 只适用 E-M10 II + 固件 `E120 1400 0000 0000`。
- 插件放卡根 `FENYKL.BIN`；固件包放 `DCOLYMP/E1209999.BIN`；`E1200001.BIN` 不要动。**固件更新只在 FAT32 卡进流程**。
- 停插件：删卡根 `FENYKL.BIN` 重启（loader 仍在）。
- 回纯原厂：用原厂包恢复；不要格式化卡。**发行仓不提供固件/插件 BIN 下载**，请只从可信本地档案取并核对 SHA-256。
- 固件 BIN 不在仓内；`tools/flash.py` 是固件写入工具，exFAT 测试卡只用于插件拷贝。

## 7. 推荐阅读顺序

1. [根 README](../README.md)（进度与产物首屏）→ [QUICKSTART](../QUICKSTART.md)（装/操作/恢复）→ [LOOKS](../LOOKS.md)（11 卷是什么）
2. [2026-12-17 研究快照](releases/2026-12-17.md)（这一轮改了什么）
3. [A15 发布记录](color/A15-RELEASE-2026-12-17.md)（11 卷表、证据口径）→ [MUTED-FIT-20](color/MUTED-FIT-20-2026-12-17.md)（离线拟合方法）→ [公开对比板图集](color/MUTED-FIT-GALLERY-2026-12-17.md)（离线模拟展示，非真机成片）→ [C11+A14 收尾](color/C11-A14-CLOSEOUT-2026-12-17.md)（卷规格与 ISO/WB）
4. [B9 归档](color/B9-ARCHIVE-2026-12-16.md)（HSL 表逆向与六项未解）
5. [插件 filmkit](plugins/filmkit.md) → [70-FILMKIT](notes/70-FILMKIT.md)（工程/踩坑）→ [80-SETTINGS](notes/80-SETTINGS.md)（设置 API）
6. 想动固件再读 [WORK-LAW](WORK-LAW.md)、[notes/README](notes/README.md)、[map/README](map/README.md)。

## 8. 术语小抄

| 词 | 一句话 |
|---|---|
| tone | 每个颜色通道一张输入→输出曲线 |
| 矩阵 / 3×3 | 9 个数把 RGB 线性混合（白平衡/色彩）；本插件按行和归一保存 |
| B9 / HSL 门控 | 相机内按色相扇区调 H/S/L 的 12 条记录表；当前只 Muted 槽可被我们整表重指 |
| FOS / O-Film | FocusOS，自绘的胶片菜单页面 |
| filmkit | 卡根插件程序 FENYKL.BIN；分 A 系列版本（当前 A15 v0.3.1） |
| Muted 源拟合 | 用原厂 Muted 直出照片作源、目标 LUT 作监督，拟合 tone/矩阵/HSL 参数；不是直接拷 LUT |
| ΔE00 | CIEDE2000 色差，约 1 肉眼难辨；当前只在离线模拟口径 |
| Evidence | 已成立/验证过/未证/暂停 + 真机/桌面原生模拟/模拟/静态/推理 |

## 9. 下一步

**A8 22 场景验收**（每场景四档各一张、人工过一遍产失败清单）是当前主线；A16 暂缓、A10 未开工。任务表见 [PLAN-MAP](PLAN-MAP.md)。
