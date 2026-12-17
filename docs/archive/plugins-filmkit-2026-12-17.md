# 插件：filmkit（FOS 胶片盒 · 2026-12-17 当前进度）

> **卡上插件，不是固件补丁**：删卡根 `FENYKL.BIN` 就停，重启回原厂。前提是相机已装 **fenykl loader**（本仓不随发 loader）。配套固件跳板只为在插件驻留时消除重绘闪烁；插件可单独工作、单独卸载。

## 1. 当前版本（截至 2026-12-17）

| 项 | 值 |
|---|---|
| 产品源 | `plugins/filmkit-a15/`（A15 v0.3.1） |
| 产物 | `FENYKL.BIN`，307,228 B |
| SHA-256 | `88df0704ff7e077cf96055f1aa03bc9b1c78c07ae26a0e933529e15388dd5832` |
| 校验和（日志 `build <sum>` 对账用） | `0x7c715b7a` |
| FOS v2 页 | 自绘 OSD L1；单罐、分类、档位点、推荐信息三行 |
| 外观库 | 11 卷：富士 6 + 柯达 5（另 Original） |
| 实测状态 | 界面字模/行距与“选卷写推荐 ISO、不写 WB”由真机日志/用户确认；11 卷外观只经离线模拟，逐卷真机验收未完成（A8） |

> 发行仓**不包含** `FENYKL.BIN`、官方固件/镜像、fenykl loader、商业 LUT 或相机照片。源码在本仓 `plugins/filmkit-a15/`，BIN 须自行由源码构建并自担风险；指纹用于核对自行构建的产物。

### 版本线

- 旧正式版 filmkit（B9 v2，`4432267d…`，sum `0xd8090a95`）：2026-12-16 里程碑，已被 A15 取代。
- `filmkit-a14` 过渡测试包（`9030e26d…`）：固定写 WB6 + 每 2 秒 hold/drift；规则已废止，仅作工装证据。
- A15 v0.3.0（`9d7f4e76…ee4e91`，sum `0x4123b8f6`）：11 卷最终外观与“只写 ISO”规则首版；曾出现中文缺字与三行重叠。
- **A15 v0.3.1（当前）**：重生成 20px/16px CJK 字模覆盖全部 80 个非 ASCII 字符；缺字兜底只画单个 `?`；三行基线 352/380/408；`plugin.toml` 无 BOM。仍为 307,228 B，sum `0x7c715b7a`。

## 2. FOS 当前能做什么（真机）

- **Fn1 单击**：开/关全屏 O-Film 页面（按下与抬起都不转发原厂快捷键）。半按快门只退出不应用。
- **页面**：顶栏 O-Film 橙 + 分类“全部/富士/柯达” + `卷 n/m`；单罐居中；左侧 11 个档位点（当前橙）；卷名/中文描述；下方三行推荐信息；底栏 `左右分类 上下切换 OK应用 Fn1退出`。
- **左右**：切分类；**上下**：换卷；**OK**：应用当前卷到相机 RAM 并退出；**关闭/Fn1**：退出不应用。
- **应用行为**：写入该卷共享 tone、3×3 色彩矩阵、B9 每卷 12 扇区 HSL 表；按 A14 只一次性写推荐 ISO（有推荐且与当前不同时）。**不改 WB、不写 Kelvin、无周期 hold、不抢用户手改**。
- **Original**：恢复开机抓取的原厂快照并标原厂态，不写推荐 ISO。
- **配置**：沿用 FENYKL.CF0/CF1 持久化上次选卷（重启恢复）；日志 FENYKL.LOG 每次开机覆盖，用于排查，读后应备份电脑并清掉卡上的旧日志。

### 页面顺序、推荐 ISO 与色温提示

| # | 卷 | 写 ISO（setting id6） | K 提示（只显示） |
|---:|---|---:|---:|
| 1 | Reala Ace | LOW（≈ISO100） | 5500 |
| 2 | Provia | LOW | 5500 |
| 3 | Eterna | 500 | 3200 |
| 4 | Classic Neg | LOW | 5500 |
| 5 | Classic Chrome | 不写 | — |
| 6 | Pro Neg Hi | 不写 | — |
| 7 | Ektar 100 | LOW | 5500 |
| 8 | Elite Color 200 | 200 | 5500 |
| 9 | Ektachrome 100 VS | LOW | 5500 |
| 10 | Kodachrome 64 | 200（用户指定，非名义EI64） | 5500 |
| 11 | Kodachrome 200 | 200 | 5500 |

LOW 写入值 2，机内 EXIF 显示 ISO100；日光型目标 5500K、Eterna 钨丝灯 3200K 只是手动提示，数值 Kelvin 自动写入未证。细节见 [A14 最终口径](../color/A14-GEAR-ISO-WB-FINAL-2026-12-17.md)。

## 3. 写的是什么（全部 RAM，不动 flash）

| 目标 | 机制/地址 | 说明 |
|---|---|---|
| 共享影调曲线 | 共享 tone 表；按卷写 256 点 tone | 11 卷各自 tone，拟合模型给出 |
| 色彩矩阵 | 三张 wb base 的副本并重指 | Q8 s16，行和归一；11 卷各自 3×3 |
| B9 HSL 表 | Muted 槽表 `0x605EEFF0`（3028 B），副本重指 `0x60600CF8`；`fk_hsl_apply` | 12 条×28B 记录，只 Muted 槽生效；11 卷各自 12×3 字段 |
| 影调门 | `0x604B9F1F`：有效=0xCA，Original 恢复 0xC8 | 让写曲线原样生效 |

- 周期自检：如果机身重载覆盖，插件按自己持有的快照重写（这是外观保持，不是 WB hold）。
- 选择与确认：FOS v2 中 OK 调 `fk_apply_now()` 后立即进入直出；旧版“选后须切图片模式”的限制在固件跳板配套下已由真机确认消除（单插件模式下按实际需要半按/重绘）。
- B9 真机事实与未解见 [B9 归档](../color/B9-ARCHIVE-2026-12-16.md)；当前表来源见 [A15 发布记录](../color/A15-RELEASE-2026-12-17.md)。

## 4. 安装 / 卸载 / 恢复

| 动作 | 做法 |
|---|---|
| 安装 | 核对相机为 E-M10 II（E120 1.4）且已装 fenykl loader；将自建 `FENYKL.BIN` 放卡根 → 插卡开机（loader 自动加载） |
| 升级 | 用配套副本覆盖卡根 `FENYKL.BIN`，回读 SHA-256；建议先清旧 `FENYKL.LOG` |
| 暂停插件 | 删卡根 `FENYKL.BIN` → 重启（loader 仍在但不加载插件） |
| 回纯原厂固件 | 若是官方原厂固件+loader：删插件即可；若曾改写 `DCOLYMP\E1209999.BIN`，将官方 stock 写到该路径，在 **FAT32** 卡上走 OK+电源官方更新流程。**永远不要删 `DCOLYMP\E1200001.BIN`** |
| 绝不 | 不格式化卡；不把插件改名 `E1209999.BIN` 当固件包；不混放固件包与插件；不持有官方固件的用户请先从官方渠道获取 |

> 配套固件 `flush_hook`（`build/fw/E1209999_flush_hook.BIN`，69,599,232 B，SHA-256 `d44fa94c…`）不随发行仓分发。固件更新只在 FAT32 生效；exFAT 卡不要为了刷固件而格式化。机制与验收见 [A15 发布记录](../color/A15-RELEASE-2026-12-17.md) 与 [70-FILMKIT](../notes/70-FILMKIT.md)；安全操作见 [SAFETY](../../SAFETY.md)。

## 5. 构建

```bash
wsl bash -lc 'cd /root/fenykl && .venv/bin/fenykl plugin build /mnt/g/em10fw/plugins/filmkit-a15 -o /mnt/g/em10fw/plugins/filmkit-a15/build'
```

- 产物 `build/em10ii/FENYKL.BIN`；上机前记 size/sum/SHA-256，用日志首行 `build <sum>` 对账。
- `plugin.toml` 必须无 BOM；改页面文案先跑字形覆盖校验；构建先归档到 `build/plugins/` 再写卡（档案留作回滚）。工具脚本位于工作区，本轮公开仓不含全部研究工具。
- 依赖：fenykl 插件 SDK 与已装 loader；生成的头文件（`looks.h/hsl12.h/specs.h/cjk*.h` 等）在源目录随插件附带。

## 6. 已知限制与排查

1. 本仓不随发 loader/插件 BIN/官方固件；没有 loader 插件不加载。
2. 11 卷外观离线 ΔE00 小不等于真机准；B9 名义幅度是推理近似，Classic Neg 等多带顶边界，观感偏强/偏弱优先调名义系数。
3. EXIF 卷名（A3）暂停，照片里没有胶片名；A8 22 场景验收尚未系统做；A16 新罐体暂缓。
4. 首次开机曾出现一次 FOS 配色蓝绿异常，重启恢复，未定位；再遇先抓屏与日志。
5. 色温不自动写；用户手动改 ISO/WB 后插件不抢回，同卷再按 OK 才会重写推荐 ISO。

| 现象 | 先看 |
|---|---|
| 开机没页面 | 卡根有 FENYKL.BIN？日志首行 build 与本机指纹一致？loader 在？ |
| 文字缺字/挤行 | 是否旧 v0.3.0；看页面源码字符覆盖与三行基线 352/380/408 两处重绘是否同步 |
| 换卷后色未变 | 日志加载对应 film 编号与 B9/spec apply 行；是否只支持 Muted 基座；配套固件钩子是否在 |
| 重启循环 | 先撤 FENYKL.BIN 确认回到基线；检查 BIN 是否误放/误构建；不要格式化卡 |
| 颜色怪 | 先确认当前卷号、ISO/WB 是否手动改过；用同场景原厂对照；见 A15 试拍记录 |

相关笔记：[70-FILMKIT](../notes/70-FILMKIT.md)（OSD/字模/跳板/性能经验）、[80-SETTINGS](../notes/80-SETTINGS.md)（ISO/WB 接口）、[A15-RELEASE](../color/A15-RELEASE-2026-12-17.md)。
