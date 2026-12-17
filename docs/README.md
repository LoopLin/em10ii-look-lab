# docs/ 目录说明（2026-12-18）

> 这里是公开发行仓的文档入口，只列本仓真实存在的主要路径。旧入口已归档为 [`archive/docs-README-2026-12-17.md`](archive/docs-README-2026-12-17.md)。先看根 [`README.md`](../README.md) 的进度首屏与 [`HOW-TO-USE.md`](../HOW-TO-USE.md) 的使用边界。当前公开快照以 2026-12-18 为准；带日期的旧发布/研究文档保留原文作沿革。

## 按目的找

### 第一次来 / 判断自己能不能用

- [`../HOW-TO-USE.md`](../HOW-TO-USE.md) —— **其他用户如何使用？** 当前只能读研究档案/看离线图，不能直装插件；原因、权利边界与未来可能路径
- [`../README.md`](../README.md) —— 是什么、四态进度、产物指纹、已知限制
- [`../QUICKSTART.md`](../QUICKSTART.md) —— 仅已有 loader 与作者归档包环境的操作/恢复卡（不是公开安装教程）
- [`../SAFETY.md`](../SAFETY.md) —— 适用边界、风险、恢复、本仓不提供什么
- [`../LOOKS.md`](../LOOKS.md) —— 11 套外观：目标 LUT 来源、离线误差、推荐 ISO 与 K 提示（A16 未改参数）
- [`color/MUTED-FIT-GALLERY-2026-12-17.md`](color/MUTED-FIT-GALLERY-2026-12-17.md) —— 11 卷精选离线模拟对比板图集
- [`plans/a16-v014-preview.png`](plans/a16-v014-preview.png) —— A16 十二款自绘罐体实际槽色离线预览

### 现行状态、计划与最新变更（2026-12-18）

- [`STATUS.md`](STATUS.md) —— 顶部现行公开四态快照；下方 2026-11 旧工作记录为历史
- [`PLAN-MAP.md`](PLAN-MAP.md) —— 公开计划全景：已完成、未证收尾项、暂停项、依赖
- [`releases/2026-12-18.md`](releases/2026-12-18.md) —— 最新快照：A16 完成归档、filmkit A16 v0.4.0 构建/写卡指纹、alpha 更正与使用边界
- [`START-HERE.md`](START-HERE.md) —— 15 分钟理解项目、方法与证据口径
- [`releases/README.md`](releases/README.md) —— 全部按日期快照索引

### A16 与插件工程（2026-12-18 新增/更新）

- [`color/A16-CLOSURE-2026-12-18.md`](color/A16-CLOSURE-2026-12-18.md) —— A16 完成归档：12 罐规格、真机验收、L1 调色板 alpha 真相、86 不透明槽/79 RGB、流式 RLE 经验、正式包指纹
- [`plugins/filmkit.md`](plugins/filmkit.md) —— 当前 filmkit A16 v0.4.0：改了什么/没改什么、机制、验证状态与回退
- [`notes/70-FILMKIT.md`](notes/70-FILMKIT.md) —— 插件页面/硬件调色板/字体/构建经验（顶部有 12-18 更正与 A16 工程节）
- [`notes/50-OSD-L1.md`](notes/50-OSD-L1.md) —— OSD L1 层与调色板；末尾 12-18 更正早期“第四字节不是 alpha”说法
- [`notes/80-SETTINGS.md`](notes/80-SETTINGS.md) —— 设置 API id6/id9 真机经验与未证清单

### 2026-12-17 历史技术文档（继续有效；外观 A15 未被 A16 改动）

- [`color/A15-RELEASE-2026-12-17.md`](color/A15-RELEASE-2026-12-17.md) —— A15 v0.3.1 发布记录、11卷最终表、真机验收/限制；[`archive/plugins-filmkit-2026-12-17.md`](archive/plugins-filmkit-2026-12-17.md) 旧插件说明
- [`color/MUTED-FIT-20-2026-12-17.md`](color/MUTED-FIT-20-2026-12-17.md) —— Muted 源 20卷→11卷 L3c 离线拟合方法与数据
- [`color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md`](color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md) · [`color/C11-A14-CLOSEOUT-2026-12-17.md`](color/C11-A14-CLOSEOUT-2026-12-17.md) —— 卷规格、ISO/WB 接口、收尾与重启清单
- [`color/B9-ARCHIVE-2026-12-16.md`](color/B9-ARCHIVE-2026-12-16.md) · [`color/win-native-probe.md`](color/win-native-probe.md) —— B9 归档/六项未解、桌面原生探针

### 更早资料与归档（按需查，先看是否被取代）

- [`INDEX.md`](INDEX.md) —— 入口 + 目录地图 + 按问题找法
- `notes/`、`map/`、`color/`、`refs/`、`legal/`、`analysis/`、`archive/` 等 —— 早期逆向笔记、固件地址图、旧路线色彩研究、来源/合规、被取代快照。旧 `look-spec-*`/四档固件补丁路线已冻结/判死，只作史料；跨代地址不可照搬
- [`legal/LUT-PROVENANCE.md`](legal/LUT-PROVENANCE.md) —— 第三方参考 LUT 许可状态与本仓分发立场

## 不放进来的东西

- **任何**官方固件/改写镜像、loader BIN、插件 BIN（`FENYKL.BIN`）、`DCOLYMP` 内容、`FENYKL.CFG/LOG`；
- 当前插件源码/完整构建树/生成器/拟合参数表；商业 LUT/上游 Hald/受版权保护原始素材；相机原始照片/RAW、未选样片、个人盘符/卡符/设备序列号、私有调试日志与全量构建产物；
- 例外仅历史/精选：`color/muted-fit-2026-12-17/` 是经挑选的派生对比合成图（含原厂与模拟，但不含原图文件/商业 LUT）；`plans/a16-v014-preview.png` 是作者全自绘罐体预览；历史旧路线图/旧研究补丁保留原文，不加新内容到其中。

## 更新规则

1. 旧入口先归档到 `archive/` 加日期后缀，再加横幅/新入口；不删除历史。
2. 状态只用四态词并标证据等级；离线预览不写成真机成片；模拟拟合不写成真机色准。
3. 同步受影响入口：根 README、docs README/INDEX、STATUS/PLAN-MAP、releases/README；新增文档前检查相对链接、敏感本地路径与是否有二进制误入。
4. 本仓没有可安装包；不要把 `QUICKSTART` 写成公开安装教程，不要在 docs 里引用不存在的仓内源码路径。
