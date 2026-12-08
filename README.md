# E-M10 II 色彩风格实验（em10ii-look-lab）

> **声明**
>
> 本项目与 OM Digital Solutions、FUJIFILM、Eastman Kodak 无任何关联，
> 未获其授权或认可。文中提及的产品名仅作指代性描述。
>
> 本仓库不包含任何官方固件、官方 LUT 或受版权保护的素材。
> 使用者需自行从官方渠道获取固件，并自行承担全部风险。
>
> 刷写第三方固件可能导致设备损坏、失去保修、数据丢失。
> 本项目不提供任何形式的担保或技术支持。
> 仅适用于：Olympus E-M10 Mark II，固件 E120 1400 0000 0000。

> **2026-11-24 发行说明**
>
> 发行物没有变：仍是 `patches/RELEASE_v1.patch`（成品 sha `0b08a232…cafad`），本仓库不包含任何 `*.BIN`。
> P4.0 的 N `k=0` 实验、P4.1 的卡上 LOOKS loader 都**没有并入发行补丁**；loader 已冻结。
> 本仓库是 2026-11-24 结构整理后的快照；`tools/` 只保留 12 个正式入口，历史脚本不随发行版发布。工作区新增的模型门/刷卡账/桩位/能力回归脚本没有随发行版发布。
> 详细说明见 `docs/releases/2026-11-24.md`。

> **2026-11-26 研究快照**
>
> 发行物仍未变；本轮只更新研究结论，没有新 BIN。标准档 HSL 的瓶颈已收窄为“页选择 + 拍摄帧判别”，四槽对象 FAIL、A′ boot loop、B0-P1 的 H1 不是 ART 载体；B3 只做了设计。
> 参考过的公开项目与“没有拿什么”见 `ACKNOWLEDGEMENTS.md`（English: `ACKNOWLEDGEMENTS.en.md`）。
> 详细说明见 `docs/releases/2026-11-26.md`。

## ⚠️ 上机前先看这四条（别踩坑）

1. **只适用于 Olympus E-M10 II，固件必须是 `E120 1400 0000 0000`**，别的机型/版本刷了大概率变砖。
2. **包放在卡上是 `DCOLYMP/E1209999.BIN`，官方 `E1200001.BIN` 一个字节都别动**——那是恢复用的。
3. **本补丁改变的是成像**：V/N 已达到参考误差（灰阶 ≈4 码），**M/P 在高光段仍偏亮约 20 码、色度差 ΔE00 ≤6**，预览与成片有轻微差异。想要"完全等于参考胶片"的，现在还不是。
4. **刷机有风险，先学会恢复**：拔卡重刷官方固件即可回原厂；`SAFETY.md` 写了步骤，出问题别慌、别连着刷第二包。

## 这是什么

一个针对 **E-M10 Mark II** 机身 JPEG 色彩管线的实验项目。做法是：把官方固件按容器格式解析（逐字节取反 + 16 字节列置换），定位与影调曲线、色彩矩阵、色度参数、菜单字符串相关的数据区，然后用「补丁 + 校验」的方式做小范围参数替换，全部结论在真机上逐项核对。

产出的东西是**补丁定义**（`patches/*.patch`，纯文本，几 KB），不是固件本体：你需要自备官方固件，本地打完补丁自己拷卡。仓库里没有任何 `*.BIN`、没有任何官方或商业 LUT、没有实拍照片。

四档风格在包里统一写作 `look-01 … look-04`（风格参考），具体对应的参考对象见 `docs/STATUS.md` §2。固件里的菜单名、EXIF 标记、文件命名都不带第三方商标。

## 先读这几份

- `LOOKS.md` —— 四款外观**实际长什么样、适合什么场景**，以及为什么菜单里保留业界通用的风格名。
- `research/INDEX.md` —— **研究笔记**：失败与决策记录（M1/M1b、预览、HSL、loader、半按、门禁、N k 值、LOOKS、门 A、HSL 表）；不是教程。
- `AI-DISCLOSURE.md` —— 本项目哪些部分由 AI 辅助生成，证据等级如何读。
- `ACKNOWLEDGEMENTS.md` / `ACKNOWLEDGEMENTS.en.md` —— 参考过的公开项目、参考了什么、没有拿什么（含跨机型“不要搬”清单；中英文）。
- `SAFETY.md` —— 上机前必须读：适用机型、变砖风险、恢复步骤。
- `docs/firmware/PACKAGES.md` —— 每个包改了什么、成没成、为什么败。

> 工具集说明：本仓库是 **2026-11-24 结构整理后的快照**，`tools/` 只保留 **12 个正式入口**（写卡入口 `tools/flash_gate.py`）。2026-11-24 前的 357 个历史构建/探针脚本不随发行版发布，需要时从 git 历史或工作区取；`docs/WORK-LAW.md` 的五道门是开发工作区纪律，不是本快照的工具清单。

## 目录速览

| 路径 | 里面是什么 |
| :-- | :-- |
| `patches/` | 补丁定义（`RELEASE_v1.patch` + 产物 sha 记录）。几 KB，纯文本；应用到官方包上得到成品。 |
| `tools/` | 12 个正式入口 + `README.md`；先看 `tools/README.md`。 |
| `docs/README.md` | **唯一文档入口**；按「用户 / 发行 / 技术 / 历史」分层。 |
| `docs/STATUS.md` | **唯一真相源**：目标、真机已验证、已判死、当前数值、卡上现状、开放问题。 |
| `docs/WORK-LAW.md` | 方法红线：反汇编 → 代码地图 → 模拟器（带 `--patch`）→ 五道门 → 一包一问。 |
| `docs/release/` | 发布规则、验收清单、历史打包报告。 |
| `docs/releases/` | 按日期归档的发行说明；最新是 `2026-11-26.md`。 |
| `docs/analysis/` | 选留的分析（许可来源、先例对照、SD 文件 API、验收）。 |
| `docs/firmware/` | 包账本（`PACKAGES.md`）与刷机日志（`FLASH-LOG.md`）。 |
| `docs/refs/` | 两个先例项目的**摘要**（Caduceus / PEN-F 分析），不是原文。 |
| `docs/dev/` | 历史开发资料（不随发行流程更新）。 |
| `research/` | **研究笔记**：11 篇失败与决策记录（不是教程、不是固件）。入口 `research/INDEX.md`。 |
| `assets/` | 自制的色卡与灰阶 ramp 图，用于验收对比；不含任何实拍照片。 |
| 根目录 | `README`、`SAFETY`、`QUICKSTART`、`LOOKS`、`LICENSE`、`NOTICE`、`AI-DISCLOSURE`、`ACKNOWLEDGEMENTS`、`ACKNOWLEDGEMENTS.en.md`。 |

## 已知限制（三条）

先说结论：**四档里 V、N 两档在真机上达标；M、P 两档有已知偏差。**

1. **M/P 高光偏亮约 +20 码**。M（look-03）真机实测偏差 `+22/+16/+8/−2/−1/+1`，P（look-04）为 `+21/+12/+7/0/−8/−4`：暗部与中间调贴合，高光段系统性偏高约 20 个 8-bit 码值。原因是高光段曲线受机内另一条支路钳制，目前只压到这一步。
2. **预览与成片仍有偏差（机制已定位，不再为它单独刷机）**。CPU 里没有显示专用 gamma / 3D LUT / 环境光增益；差异来自 look 曲线块的两条装配路径，以及 LV 帧未清零的五拨盘弯曲。`PREVIEW_FIX2`（0x604B9ECF，`C8→CA`）已打进补丁；真机目视只剩细微差别，但仍不是像素级一致，预览只当作「接近」。
3. **色度误差 ΔE00 ≤ 6**。色彩矩阵取自公开参考数值再做拟合，逐点色差上限约 6 个 ΔE00 单位，肉眼在饱和色块上可辨，未做到逐点一致。

另外 V 档的色度退饱和（L62）在真机上会把整片拉绿，已回滚；V 的色度偏差 5.82 ΔE00 属于上面第 3 条的范围。

这些限制在 `docs/STATUS.md` §3、`docs/analysis/acceptance-22.md` 里有逐项的真机数值，`research/02-preview-flatten.md` 有预览成因分析。**不承诺「完美复刻」，也不支持 E-M10 系列的其它机型。**

## 怎么用

完整五步见 [`QUICKSTART.md`](QUICKSTART.md)。核心命令只有一条：

```bash
python tools/mkpatch.py OLY_E_120_1400_0000_0000.BIN \
  --out E1209999.BIN --patch-file patches/RELEASE_v1.patch
```

打完把 `E1209999.BIN` 拷到卡的 `DCOLYMP\` 目录（卡根下自建），插卡开机验证。打之前请先按 `SAFETY.md` 校验官方包的 sha256——补丁只对 `E120 1400 0000 0000` 这一版有效，字节不对必须停手。

工具里的路径都可以用环境变量覆盖：`EM10FW_ROOT`（工作区根，默认 `.`）、`EM10FW_CARD`（卡根，默认 `.`）。旧的盘符硬编码已经全部参数化，默认值不再指向任何具体盘。

## 目录说明

```
.
├── README.md            本文件
├── LICENSE              GPL-3.0 全文
├── LICENSES/            Apache-2.0 与 MIT 全文
├── NOTICE               第三方出处与许可
├── AI-DISCLOSURE.md     AI 参与方式、证据等级
├── ACKNOWLEDGEMENTS.md  参考项目、参考内容与“不要搬”清单
├── SAFETY.md            机型限定、变砖风险、恢复步骤
├── QUICKSTART.md        五步上手（自备官方包 → 校验 → 打补丁 → 拷卡 → 验证）
├── LOOKS.md             四款外观与适用场景
├── .gitignore           固件/照片/LUT 一律不入库
├── patches/             RELEASE_v1.patch（唯一发布补丁）+ 静态校验记录
├── assets/              自制测试图（色卡、ramp），无第三方素材
├── tools/               12 个正式入口 + README
├── research/            研究笔记 INDEX + 10 篇
└── docs/
    ├── README.md        唯一文档入口
    ├── INDEX.md         旧入口，只做跳转
    ├── STATUS.md        现行权威状态（真机验证表）
    ├── WORK-LAW.md      方法红线
    ├── ROADMAP-longterm.md    长期路线（不是已发布能力）
    ├── METHOD-efficiency.md   方法学：怎么用最少次数定位参数
    ├── release/         发布规则、验收清单、历史打包报告
    ├── releases/        按日期归档的发行说明
    ├── analysis/        选留的分析
    ├── color/           色彩校准记录
    ├── firmware/        PACKAGES.md / FLASH-LOG.md
    ├── map/             精选链路图
    ├── refs/            两份先例摘要（引用片段每份 ≤30 行）
    └── dev/             历史开发资料
```

## 许可

代码以 **GPL-3.0** 发布（`LICENSE` 为全文），文档内容以 **CC BY 4.0** 提供。第三方组件、参考项目与数值来源见 `NOTICE`。官方固件、商业 LUT 与实拍素材不在本仓库内，也不随本仓库分发。

## 不在包里的东西

`*.BIN` / `*.bin` / `*.ORF` / `*.JPG` / `*.cube` / `*.npy`、官方固件本体、商业 LUT 包、实拍照片、第三方仓库副本、解码镜像、临时构建目录——`.gitignore` 已逐条列出。如果你在别处看到「成品 BIN 下载」，那不是本项目发布的。
