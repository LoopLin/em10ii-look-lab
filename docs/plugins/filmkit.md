# filmkit（FocusOS）插件公开说明 · current A16 v0.4.0

> 最后更新：**2026-12-18**。上一版公开说明 [`archive/plugins-filmkit-2026-12-17.md`](../archive/plugins-filmkit-2026-12-17.md) 保留作 A15 历史。**本仓不分发插件 BIN、完整源码、生成器或改写固件**；本页是机制与结果记录，不是下载/自行编译教程。其他用户如何使用见 [`HOW-TO-USE.md`](../../HOW-TO-USE.md)。

## 1. 当前指纹与交付状态

| 项 | 值 |
|---|---|
| 正式版 | **filmkit A16 v0.4.0**（2026-12-18） |
| 大小 | 307,228 B |
| SHA-256 | `c1fe3ec79fa35dc18aaf8c9648391e81e924f59498ddc15bed4722dc41d7702e` |
| 构建 sum | `0x1d5bb1cf`；目标 E-M10II；工具输出 `loader accepts` |
| 归档核对 | 已记入作者构建档案 `build/plugins/2026-12-18_c1fe3ec7_filmkit-a16-v0-4-0-official-a15-looks-is/`（**不随仓**） |
| 写卡 | 已写入作者相机卡根 `FENYKL.BIN`（从试测 v0.1.4 替换），读回哈希一致 |
| 证据状态 | **公开状态：未证**＝合并正式包整机一轮未做。其素材（A16 真机测试包验收）与继承的 A15 逻辑、UI 有各自真机证据；静态链接/槽位/像素回归通过。 |
| 回退 | A15 v0.3.1：307,228 B，SHA-256 `88df0704ff7e077cf96055f1aa03bc9b1c78c07ae26a0e933529e15388dd5832`，sum `0x7c715b7a`；历史归档不随仓 |

> 源码在哪？**不在本公开发行仓**。工作区私有开发树/工具链不随本仓，本页不再给出误导性的仓内源码路径。没有 BIN 或源码下载。

## 2. A16 改了什么、没改什么

**新增（A16，2026-12-18）**：FocusOS 自绘罐体从旧演示图升级为 **12 款全自绘大字版**（Original + 11 卷），144×216 @ x=288,y=100；每罐 7–9 个实色（≤10），总 RLE 65,722 B；只使用实机不透明硬件槽并直接写槽号（离线量化槽号，不在运行时查最近色）。设计、颜色验证、工程经验与指纹见 [`color/A16-CLOSURE-2026-12-18.md`](../color/A16-CLOSURE-2026-12-18.md)，预览见 [`plans/a16-v014-preview.png`](../plans/a16-v014-preview.png)。

**未改（继承 A15 v0.3.1 已验收部分）**：
- 11 卷最终外观：共享 256 点 tone + 3×3 矩阵 + 每卷 B9 12 扇区 H/S/L 字段（表结构/幅度见 B9 归档）。来源是原厂 Muted 源图离线拟合，写入机内 RAM，不改卡/不改 flash 表内容本身。
- Fn1 单击开关 FOS 页面；全部/富士/柯达三栏、左右切分类、上下换卷、OK 应用并退出、半按只退出。
- 选卷 OK 一次性写推荐 ISO（设置 id6；仅当有推荐且与当前不同）；**不自动写 WB/Kelvin、不周期 hold/drift、不抢回手改**。Original/Classic Chrome/Pro Neg Hi 不写 ISO。数值 Kelvin 与 WB 捕获写入未证。
- 中文自绘字模完整、推荐信息三行不重叠；完整页面需要配套固件的每帧跳板才能低闪重绘。

**重要澄清（12-18 更正）**：OSD L1 调色板每项第 4 字节确为不透明度 A；仅 86 个不透明槽（79 个不同 RGB）可画固定实色。旧研究笔记“第四字节不是 alpha”作废；详见 [`notes/50-OSD-L1.md`](../notes/50-OSD-L1.md) 与 [`notes/70-FILMKIT.md`](../notes/70-FILMKIT.md)。

## 3. 运行机制（为什么需要 loader/跳板）

1. fenykl loader 开机从卡根读 `FENYKL.BIN` 入 RAM 执行插件入口。它加载插件并钩住部分 UI 路径。
2. 插件直接写 OSD layer1 像素（8bpp 索引色）来画 FocusOS，因此需要自己处理局部重绘、清屏、原厂 HUD 恢复；字模为自绘点阵。
3. 官方机身会周期性刷新 L1，把我们的画擦掉；配套固件在 `gpi_flush` 放 5 字节跳板，每帧回调插件入口重绘，插件不存在时 no-op。它是在官方镜像上做的修改，**不发布**。
4. 选卷时写 tone/矩阵/B9 表与设置 API；B9 只写 Muted 槽等限制见 B9 归档。
5. 写日志到卡根 `FENYKL.LOG`（读完归档到电脑后删，避免混合多轮信息）。

## 4. 验证历史与限制（别把不同状态混起来）

- **真机已成立**：loader 加载/删除停用；FOS v2 交互与 Fn1；跳板低闪；B9 结构/mask/逐记录响应与 rec0 校准；C11 ISO id6/WB 预设 id9 读写与恢复；A15 中文/行距修复后的界面；**A16 v0.1.2 槽色确认、v0.1.4 大字版「完美」**。
- **验证过（分项）**：A15 的 11 卷参数写入与 Classic Neg 实拍方向对照；ISO 设置规则；离线 L3c 拟合误差（模拟）；A16 槽色预览是离线按实际调色板槽定量，非真机照片。
- **未证**：**A16 v0.4.0 合并包整机一轮**；11 卷逐卷系统外观验收（A8）；B9 名义幅度在所有卷/场景的准确度；数值 Kelvin/WB捕获；A10 任意 LUT→补丁未开工。
- **暂停/归档**：B9 深水细节不再补测；A11 触屏冻结；A3 EXIF 卷名暂停；A16 旧“暂缓”已解除并完成。
- **不要写反**：首次开机 v0.3.0 一次橙→蓝绿错色未复现未定位，不叫已修复；A16 的 v0.1.0/v0.1.1 透明/偏色是旧测试包错误，已由 v0.1.2 起固定槽路线解决并用 v0.1.4 真机验收。

## 5. 相关文档

- [`color/A16-CLOSURE-2026-12-18.md`](../color/A16-CLOSURE-2026-12-18.md)｜[`releases/2026-12-18.md`](../releases/2026-12-18.md)
- [`color/A15-RELEASE-2026-12-17.md`](../color/A15-RELEASE-2026-12-17.md)（历史发布记录）｜[`color/B9-ARCHIVE-2026-12-16.md`](../color/B9-ARCHIVE-2026-12-16.md)｜[`color/C11-A14-CLOSEOUT-2026-12-17.md`](../color/C11-A14-CLOSEOUT-2026-12-17.md)
- [`notes/70-FILMKIT.md`](../notes/70-FILMKIT.md)｜[`notes/80-SETTINGS.md`](../notes/80-SETTINGS.md)｜[`notes/50-OSD-L1.md`](../notes/50-OSD-L1.md)
- 操作/安全：[`QUICKSTART.md`](../../QUICKSTART.md)、[`SAFETY.md`](../../SAFETY.md)、[`HOW-TO-USE.md`](../../HOW-TO-USE.md)
