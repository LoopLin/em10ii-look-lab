# 插件：filmkit（胶片包装载器）

> **卡上插件**，不是固件补丁：不刷机、不改 ROM；删掉卡根 `FENYKL.BIN` 就停，重启即回原厂。
> 前提是机器已装 **fenykl loader**（一次性，之后所有插件都靠它加载）。

## 1. 现在能做什么（2026-12-09）

| 能力 | 状态 | 说明 |
|---|---|---|
| A1 换卷（11 卷） | ✅ 真机 | 选中即写 RAM，之后拍照直接用 |
| A2 持久化 | ✅ 真机 | 配置写卡（CF0/CF1），重启自动恢复上次的卷 |
| A3 EXIF 卷名 | ⏸ 暂停 | 通道已探明；固件侧钩子与插件写入时序错开，暂不做 |
| A4 卷信息卡 | ✅ 真机 | 实景 INFO 屏上显示当前卷名（32 px，左下） |
| A5 品牌图 | ✅ 真机 | 88×44 品牌位图 + 23 px 卷名，随换卷刷新 |
| A12 自绘页面 | ◐ 实验 | 见 [`../dev/page-design.md`](../dev/page-design.md)（未并入本插件） |

菜单入口：相机自定义菜单**第 12 页 `L.`** 里的 `Film` 一行，12 个值：

```
Original / Classic Chrome / Classic Neg / Eterna / Velvia /
Ektachrome / Ektar / Elite 200 / Kodachrome 64 / Kodachrome 200 /
Portra 800 / Portra 160
```

`Original` = 写回开机时抓的原厂快照。

## 2. 写的是什么

| 目标 | 地址 | 说明 |
|---|---|---|
| 共享影调曲线 | `0x605DF34E` | i-Enhance / Vivid / Natural / Muted 共用，256×u16，0..1023 |
| Portrait 影调 | `0x605E074E + 0x200·i`（i=0..4） | 五种 Portrait 变体 |
| 色彩矩阵 | 三张 wb base（`fenykl_wb_base_*` 注册表） | 写副本并重指，`N = R · B`，Q8 s16，行和 256 |
| 弯曲门 | `0x604B9F1F = 0xCA` | 跳过上传后整形，让曲线按原样生效（`Original` 恢复 `0xC8`） |

- 全部只写 **RAM**，不动 flash；每 5 秒自检，被机身覆盖就重写。
- 选卷后需要**切一次图片模式**（或重进菜单）让 12 色表指针重新装载，HUD 才会跟着变。

## 3. 卡上长什么样

```
I:\FENYKL.BIN       ← 插件本体（loader 每次开机读它）
I:\FENYKL.CF0/.CF1  ← 插件自己写的配置（选卷持久化），可删
I:\FENYKL.LOG       ← 插件日志（每次开机覆盖），排查用
I:\DCOLYMP\E1200001.BIN  ← 原厂固件，永不删
```

- 卡是 exFAT / FAT32 都行；**盘符不固定**（可能 I:/J:/K:），以卡根有 `DCIM/` + `DCOLYMP/` 为准。
- **不要**把插件改名成 `E1209999.BIN` 当固件包刷；卡根也不要同时放 `FENYKL.BIN` 与 `E1209999.BIN`。

## 4. 安装 / 卸载

| 动作 | 做法 |
|---|---|
| 安装 | 把 `FENYKL.BIN` 拷到卡根 → 插卡开机（loader 自动加载） |
| 升级 | 直接覆盖 `FENYKL.BIN`；建议删掉 `FENYKL.LOG` 便于看新日志 |
| 暂停插件 | 删卡根 `FENYKL.BIN` → 重启（loader 仍在，但不再加载插件） |
| 完全恢复原厂 | 插件模式下**不需要**刷机；删 BIN 即回原厂行为 |

## 5. 构建

```bash
wsl bash -lc 'cd /root/fenykl && .venv/bin/fenykl plugin build /mnt/g/em10fw/plugins/filmkit -o /mnt/g/em10fw/plugins/filmkit/build'
```

产物 `build/em10ii/FENYKL.BIN`；上机前记下 **size + sum + sha256**，用日志首行 `build <sum>` 对账。

## 6. 已知限制

1. 必须已装 fenykl loader；没有 loader 时插件不会被加载（本仓库不随发 loader）。
2. 12 色块指针只在切模式时重装，所以"选卷后立刻按快门"可能还是上一卷。
3. A3（EXIF 卷名）未实现，照片里没有胶片名。
4. 卷库 11 卷，加卷需要新的 tone/矩阵数据与再次拟合。

## 7. 排查

| 现象 | 先看 |
|---|---|
| 菜单里没有 `Film` 行 | 卡根有没有 `FENYKL.BIN`；日志首行 `build` 是否有 |
| 选了不保存 | `FENYKL.LOG` 里 `cfg saved` / `cfg applied`；配置枚举名不能含空格 |
| 颜色变了但 HUD 没变 | 切一次图片模式，让指针重装 |
| 开机重启循环 | 撤掉 `FENYKL.BIN`，看是否恢复；再核 BIN 是否是本机型构建 |
