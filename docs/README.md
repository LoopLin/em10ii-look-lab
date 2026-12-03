# docs/ 目录说明

> 这是发行版的**文档入口**。只列真实存在的文件；旧的长索引已停用。

## 按目的找

### 用户先读

- [`../README.md`](../README.md) —— 项目入口、四条上机提醒、已知限制
- [`../ACKNOWLEDGEMENTS.md`](../ACKNOWLEDGEMENTS.md) / [`../ACKNOWLEDGEMENTS.en.md`](../ACKNOWLEDGEMENTS.en.md) —— 鸣谢与方法参考（中/英）
- [`../SAFETY.md`](../SAFETY.md) —— 适用机型、变砖风险、恢复步骤
- [`../QUICKSTART.md`](../QUICKSTART.md) —— 两条路线（卡上插件 / 固件补丁）
- [`../LOOKS.md`](../LOOKS.md) —— **旧固件路线**的四款外观与适用场景（插件路线的 11 卷见 `color/EM102-LOOKS.md`）
- [`../research/INDEX.md`](../research/INDEX.md) —— 研究笔记：失败与决策记录，不是教程

### 现行状态与纪律

- [`STATUS.md`](STATUS.md) —— 当前发行快照的状态、真机已验证、已判死、限制
- [`WORK-LAW.md`](WORK-LAW.md) —— 方法红线：反汇编 → 代码地图 → 模拟器 → 五道门 → 一包一问
- [`ROADMAP-longterm.md`](ROADMAP-longterm.md) —— 长期 backlog（不是已发布能力）
- [`METHOD-efficiency.md`](METHOD-efficiency.md) —— 效率方法

### 技术地图（本次新增）

- [`map/README.md`](map/README.md) —— **固件地图索引**：色彩通道、成像链路、风格数据面、菜单与字符串、定位与验证方法
- [`map/MAP-COLOR.md`](map/MAP-COLOR.md) —— 影调曲线 / 十二色表 / 六轴 / 矩阵：地址、语义、生效条件
- [`map/MAP-PIPELINE.md`](map/MAP-PIPELINE.md) —— 每张照片的参数块、曲线消费链、何时重建、ART 数据集
- [`map/MAP-STYLING.md`](map/MAP-STYLING.md) —— 影调表家族、色度池、风格表结构
- [`map/MAP-UI.md`](map/MAP-UI.md) —— 菜单记录表、字符串表、插件能做的 UI 边界
- [`map/MAP-METHOD.md`](map/MAP-METHOD.md) —— 定位三步、验证四件套、常见坑

### 插件路线（2026-12-04 新增）

- [`plugins/filmkit.md`](plugins/filmkit.md) —— 卡上成品包：菜单结构、写入哪些地址、风险与恢复、局限
- [`color/EM102-LOOKS.md`](color/EM102-LOOKS.md) —— 18 卷重拟合方法、逐卷误差、四联对比图说明
- [`color/em102-compare/`](color/em102-compare/) —— 原图 / LUT / 模拟 / 真机 四联图（11 张）

### 第三方来源与合规

- [`refs/PROVENANCE-AUDIT.md`](refs/PROVENANCE-AUDIT.md) —— **引用量核查**：每个来源的引文行数、许可、残余风险与处置
- [`refs/`](refs/) —— 逐项目摘要（fenykl / Jakob / Meghnus / em10-fw / om-emu / fishcu / caduceus / LibRaw / LUT 来源）

### 发行与维护

- [`release/UPLOAD-CHECKLIST.md`](release/UPLOAD-CHECKLIST.md) —— **仓库结构与发布规则（现行）**
- [`release/RELEASE-CHECKLIST.md`](release/RELEASE-CHECKLIST.md) —— 正式包验收判据
- [`release/PACKAGING-REPORT-2026-11-22.md`](release/PACKAGING-REPORT-2026-11-22.md) —— 2026-11-22 打包记录（历史；路径以本文为准）
- [`releases/2026-12-04.md`](releases/2026-12-04.md) —— 最新研究快照（插件路线 / 胶片包）
- [`releases/2026-12-01.md`](releases/2026-12-01.md) —— 最新研究快照（发行物未变）
- [`releases/2026-11-29.md`](releases/2026-11-29.md) —— 上一版研究快照
- [`releases/2026-11-27.md`](releases/2026-11-27.md) —— 上一版研究快照
- [`releases/2026-11-26.md`](releases/2026-11-26.md) —— 上一版研究快照
- [`releases/2026-11-24.md`](releases/2026-11-24.md) —— 上一版发行说明
- [`releases/README.md`](releases/README.md) —— 发行历史索引
- [`dev/DEV-SCRIPTS-2026-11-22.md`](dev/DEV-SCRIPTS-2026-11-22.md) —— 2026-11-22 的历史脚本清单（历史；脚本已移出发行树）

### 技术分析

- [`analysis/`](analysis/) —— 选留的分析：合法来源、先例、SD API、M1 探针、验收
- [`map/`](map/) —— 选留的链路图（当前只有 `preview-chain.md`）
- [`color/`](color/) —— 选留的色彩校准记录（含 [`color/EM102-LOOKS.md`](color/EM102-LOOKS.md)：风格拟合方法、中性编号与误差）
- [`legal/`](legal/) —— 合规说明（含 [`legal/LUT-PROVENANCE.md`](legal/LUT-PROVENANCE.md)：参考 LUT 的来源与“不分发”立场，另有英文版）
- [`color/HSL-PERMODE-DESIGN.md`](color/HSL-PERMODE-DESIGN.md) —— 2026-11-29 四档常驻 HSL 设计（设计，未构建）
- [`firmware/`](firmware/) —— `PACKAGES.md`（包台账）与 `FLASH-LOG.md`（刷机日志）
- [`refs/`](refs/) —— Caduceus / PEN-F 的先例摘要（不是原文）

## 目录约定

```text
docs/
  README.md             本文件，唯一文档入口
  INDEX.md              旧入口，只做跳转
  STATUS.md             现行状态
  WORK-LAW.md           方法红线
  ROADMAP-longterm.md   长期 backlog
  METHOD-efficiency.md  效率方法
  release/              发布规则、验收清单、历史打包报告
  releases/             按日期归档的发行说明
  dev/                  历史开发资料（不随发行流程更新）
  analysis/             精选分析
  color/                精选色彩记录
  firmware/             包台账 / 刷机日志
  map/                  精选链路图
  refs/                 先例摘要
```

## 不放进来的东西

- 固件、成品 BIN、照片、商业 LUT、第三方全文；
- 个人路径、卡符、设备序列号；
- 未验证的推断冒充结论；
- 369 个历史脚本的清单式镜像（历史脚本在工作区/git 历史，不随发行版）。

## 新增文档的规则

1. 先判断它是“用户文档 / 发行规则 / 技术分析 / 研究笔记”；
2. 放进对应目录，不要堆在 `docs/` 根；
3. 更新本文件与 `docs/releases/README.md`（如果是发行相关）；
4. 检查没有个人路径、照片、固件片段、第三方长引用；
5. 结论必须与 `STATUS.md` 或 `research/` 的证据等级一致。
