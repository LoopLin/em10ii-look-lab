# 插件：filmkit（胶片包装载器）

> 这是**卡上插件**（fenykl loader 加载），不是固件补丁：不刷机、不改 ROM，删掉卡根 `FENYKL.BIN` 就停。

## 1. 做什么

在相机自定义菜单第 12 页（`L. Film`）加**一行** `Film`，12 个值：

```
Original / Classic Chrome / Classic Neg / Eterna / Velvia /
Ektachrome / Ektar / Elite 200 / Kodachrome 64 / Kodachrome 200 /
Portra 800 / Portra 160
```

选中即把该卷的颜色写入相机 RAM，之后拍照直接用；`Original` 写回开机时快照的原厂表。

## 2. 写的是什么

| 目标 | 地址 | 说明 |
|---|---|---|
| 共享影调曲线 | `0x605DF34E` | i-Enhance / Vivid / Natural / Muted 共用，256×u16，0..1023 |
| Portrait 影调 | `0x605E074E + 0x200·i`（i=0..4） | 五种 Portrait 变体，同写 |
| 色彩矩阵 | 三张 wb base（经 `fenykl_wb_base_*` 注册表） | 写副本并重指，`N = R · B`，Q8 s16，行和 256 |
| 弯曲门 | `0x604B9F1F = 0xCA` | 跳过上传后整形，让曲线按原样生效（`Original` 恢复 `0xC8`） |

每 5 秒自检一次并在被覆盖时重写。

## 3. 风险与恢复

- **不改 ROM、不改固件**；所有写入都在 RAM，重启即失效。
- 停止：删卡根 `FENYKL.BIN` 后重启。
- 目录里不放任何 `*.BIN`：本仓库不发行插件二进制，只记录它做了什么。

## 4. 已知限制

1. 高饱和卷（Velvia / Classic Neg）比参考 LUT 淡，色相扭转靠 12 段色表补；
2. 选 Muted 档拍时暗部会比模型更暗（每档私有的一级曲线插件改不到）；
3. 相机自身的对比度/高光/阴影在 `0xCA` 下不再作用于该卷；
4. 菜单页在"自定义菜单"第 12 页，不在拍摄菜单里。

## 5. 验证方法（可复用）

用原厂拍一张 → 切卷再拍同一场景 → 用原厂图跑离线模型生成"模拟图" → 逐块 ΔE 比较，并做交叉匹配确认"真机 i 最像模拟 i"。方法细节与结果见 [`../color/EM102-LOOKS.md`](../color/EM102-LOOKS.md) 第 6 节。
