# 先例项目台账（prior art notes）

> 目的：把我们读过、用过、借鉴过的外部项目集中记在一页，写清“能借什么 / 不能搬什么 / 现在要不要接”。
> 规则：**跨机型地址一律不可搬**；只搬方法、数据结构、纪律和测试思路。外部代码/固件不复制进本仓库。
> 证据等级：`真机` / `模拟` / `静态` / `推理` / `未证`。

---

## 一、同机型（E-M10 Mark II / E120 / fw 1.4）

### 1. `atx/fenykl` —— 同机型 loader + C 插件基础设施

- 仓库：<https://github.com/atx/fenykl>
- 目标：E-M10 Mark II，body firmware 1.4；要求的 stock sha 就是我们的 `ff9d3023…92052`。
- 结构：先刷一个很小的 loader 补丁；之后从卡根目录加载 `FENYKL.BIN`，测试包可放 `FENYKL.TST` 只跑一次；插件用 C 写，可 hook 固件函数。
- 已有功能（README）：预 capture、对焦距离/景深、对焦条、电池百分比、R/B swap、截图、设置页。
- 与色彩最相关的是 **R/B swap**：它不是 hook 函数，而是把三个“色彩矩阵基属性”的 registry word 重指到行交换后的副本；改 registry 用单次对齐 32-bit CAS、关中断；原对象只读；副本在 registry 指向它时绝不写；用 uncached alias；选项关闭时有完整 restore。代码入口：`sdk/projects/main/main_rbswap_base.c`、`plugin.toml` 的 `[capabilities.wb_base]`。

**可借：**

1. **无 hook 改色彩矩阵**：CAS + 关中断 + uncached + restore 的写法，适合我们做矩阵/色度表的安全重指，而不是每次改像素代码。
2. **一次性 loader + 卡上插件**：刷一次 loader，之后换插件不刷 BIN；`FENYKL.TST` 只跑一次、删掉即回退。这比我们“一包一刷”的测试循环省很多。
3. **capability/body 抽象**：`plugin.toml` 按机型能力挂源文件；我们以后若做多固件/多机型，可以借这个组织方式。
4. **恢复边界**：OK 键更新模式、卡上文件删除即回 stock、watchdog reset 不跑 payload；这套测试/恢复流程值得写进我们的操作规范。

**不能直接搬：**

- 它没有 HSL；R/B swap 只换矩阵行，不解决 12 区载体。
- 它是 early-stage / experimental，README 明说大量 LLM 辅助；不能当成熟基础设施。
- 它的 loader 本身也是一次固件补丁，接进来会和我们现有直改 BIN 体系并行，增加变量；现在不切。
- 许可需在使用前再核实（README 未明确写统一许可证）。

**结论：值得读、值得借模式；现在不接。**

### 2. `Meghnus/oly-truepic-harness` —— 跨机型 CPU 测试台

- 仓库：<https://github.com/Meghnus/oly-truepic-harness>
- 目标：MN10300/AM33 的 CPU 解释器 + 并行 lane + difftest + 负控方法；不是固件 mod。
- E-M10 Mark II 在兼容表里是 **confirmed（静态确认；公开模拟器端口跑过 Mark II）**，但**没有现成 E-M10 II profile**；每个 body 要自己填 base address、memory map、disassembler。

**可借：**

- 负控（检查必须能在旧包上失败）。
- lock-step 双跑对拍、内存 delta、随机指令 fuzz。
- 并行 stage lane、RAM gate、I/O audit。
- “真实路径模拟优先于手挑函数”的方法论。

**现在不接：**

- 为 HSL 一个悬念去 port 一套新 profile，成本高于收益。
- 我们已有 libsim/om-emu/五门；它不能直接替我们回答 HSL 载体问题。
- 如果以后走 fenykl 插件路线或长期多机型，再考虑借 `ofh.difftest` / lane 的做法。

### 3. 同机型非固件项目

- `LeeTroy/OlympusWiFiShutter`、`joseluu/serveur-olympus`：Wi-Fi 遥控/网页，不碰固件；与当前 HSL 无关。
- 结论：同机型固件向的项目，目前主要就是 `atx/fenykl`；测试方法向的是 `oly-truepic-harness`。

---

## 二、同代/其他机型（只作方法参考）

### 4. `Meghnus/om10mi-mods` —— E-M10 Mark I 的 HSL/色彩轮

- 仓库：<https://github.com/Meghnus/om10mi-mods>
- 目标：E-M10 Mark I / fw 1.4；14 个 film looks、12 区 HSL、PEN-F 风格 Color Wheel、per-look 色彩编辑、LUT 拟合。
- 关键事实：HSL 在 **Color Creator 模式**里，不在 PASM 标准档；README/指南明确“P/A/S/M 不受影响”。Color Wheel 放在 ART 拨盘位置只是 UI 入口，不是 ART 子模式。
- 它还证明：Color Creator 里可以补白平衡（v94），所以“Color Creator 不能改 WB”不是绝对限制。

**可借：**

- “HSL 只能挂在 Color Creator / 非标准模式”这个产品形态的旁证。
- LUT 拟合成“矩阵 + tone 曲线”的近似路线（相机无 3D LUT 阶段）。
- 全 lane / 负控 / 双审计 / 字段测试的方法。

**不能搬：**

- 任何地址、UI 菜单索引表、ART/Color Creator 的槽位布局。
- 不能拿它证明 E-M10 II 标准档有 HSL；它恰好证明没有。

### 5. `cmdada/em10-fw` —— E-M10 Mark I 深度逆向

- 仓库：<https://github.com/cmdada/em10-fw>
- 目标：E-M10 Mark I / fw 1.4；启动链、RTOS、USB/PTP、Wi-Fi、模拟器、SD 插件 loader、FreeRTOS port。
- 最值得记的两条：
  - **load-padding**：镜像里 `0xFF` 填充的区段不被 `c_start` 拷贝；写进去的代码运行时不在 RAM。这和我们 M1/M1b 的 `0x60672C58` 空档是同一类坑。
  - **MN103 非对齐 32-bit load 会 fault**；模拟器如果不管，离线看着能跑、真机不启动。

**可借：** 空档/装载边界意识、非对齐访问检查、插件 loader 的恢复思路、模拟器负控。
**不能搬：** 任何绝对地址；它是 Mark I，不是 E120。

### 6. `fishcu/oly_fw_analysis` / PEN-F 先例

- 仓库：<https://github.com/fishcu/oly_fw_analysis>
- 价值：PEN-F 的 HSL 落点、image job 结构、容器/校验、模拟器方法；我们最早的“HSL 是标准 job 字段”判断来自这里。
- **可借：** HSL 在标准 job 里长什么样的架构参考；patch 预检、证据分级。
- **不能搬：** PEN-F 的 `604f7506`/`604f747f` 地址、job 布局、HSL 实现本身。E-M10 II 没有同样的 COLOR job 货位。

### 7. `cakelesscoder/caduceus-ep7` —— E-P7 的 HSLFX/观感平台

- 仓库：<https://github.com/cakelesscoder/caduceus-ep7>
- 价值：HSLFX、look 编辑器、display-only 分支、grain 挂成片后、`edits.json` 式预检、崩溃记录到 RAM 后下次写卡。
- **可借：** “每条编辑带 expect 原厂字节”、死区登记、store 审计、四条路径（capture/preview/recording/compact）验收。
- **不能搬：** HSLFX 整平台、EP7MOD 协议、任何地址、grain 配方。

### 8. `meukmachine/em10_mk1` —— E-M10 Mark I 文档/工具

- 仓库：<https://github.com/meukmachine/em10_mk1>
- 内容：固件容器、内存图、RTOS 任务、USB/PTP、Wi-Fi API、myset、patch pipeline、符号表。
- 目前只作资料索引；没有直接用于当前 HSL 结论。

### 9. `flatpanda/om-emu` —— 多机型 JS 模拟器

- 我们已经在用（`om-emu` / `emu_pc_hits.mjs`）。
- 强项：能起 UI、模式盘、拍摄流程；弱项：E120 静态拍照走 HLE 的 lab JPEG，不执行 HSL 分发/上传链，不能验 EXIF/ISP。
- 结论：它适合“流程/UI/是否执行到某 PC”，不适合当 HSL 载体或 ISP 消费的证据。

---

## 三、当前结论（按优先级）

1. **同机型最值得读的是 `atx/fenykl`**：loader + 插件 + R/B swap 的矩阵重指模式；但它没有 HSL，不能替我们回答载体问题。
2. **测试方法最值得借的是 `oly-truepic-harness`**：负控、difftest、lane；但 port E-M10 II profile 的成本现在不划算。
3. **HSL 产品形态的旁证是 `om10mi-mods`**：HSL 在 Color Creator，不在标准档；这支持“ART/Color Creator 专用 HSL”作为 fallback，不支持“标准档 HSL”。
4. **标准档 HSL 仍然只能靠我们自己的 B0-P1 / B 方案回答**；外部项目没有现成答案。

## 四、不要搬的清单

- 任何跨机型绝对地址（PEN-F、E-P7、E-M10 I 的都不行）。
- E-P7 的 HSLFX 整平台、EP7MOD 协议、grain 配方。
- PEN-F 的 COLOR job 布局/HSL 实现。
- E-M10 I 的 UI 菜单索引表、ART/Color Creator 槽位布局。
- fenykl 的 loader 整体（现在不接；只借模式）。
- 任何外部仓库的固件/解码/大段字节。

## 五、下一步（不打断 B0-P1）

- B0-P1 仍是当前主线：补 `build/HSL_BP1.BIN.sim.json` 的 sha/cases，写第 13 张，拍 ART 14 组。
- 并行只做文档/设计对照：把 fenykl 的 R/B swap 模式写成“矩阵重指”候选，不构建、不写卡。
- 如果 HSL 阴性：优先评估“全局胶片风格 + fenykl 式卡上插件测试循环”，而不是继续 HSL 换钩点。
