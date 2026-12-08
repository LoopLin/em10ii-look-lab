# 术语表（2026-11-26 起）

> 本表用于消除“标准档 / 标准 PASM / 标准桶”这类混用。新文档一律按本表写。

## 影像风格（image style）

相机里决定成片色彩/影调的那一层，和拍摄模式正交。

- **V / N / M / P**：Vivid / Natural / Muted / Portrait，四档**影像风格**。
- **ART**：艺术滤镜风格，含 14 个子模式（Pop Art、Soft Focus、…、Partial Color）。
- **CC / Color Creator**：色彩创造风格，含 30 个颜色位置 × 8 档强度。
- **i-Auto / SCN 等**：拍摄模式，不是影像风格；它们可以自带场景自适应，但不能拿来证明 V/N/M/P 有某个消费者。

## 拍摄模式（shooting mode）

- **PASM**：P / A / S / M 四种拍摄模式。
- 影像风格（V/N/M/P、ART、CC）可以在这些拍摄模式下使用；不要再说“标准 PASM”，除非确实在说拍摄模式本身。

## 固件里的“族”

- **族 0（`ctx+0x10==0`）**：固件内的标准影像处理族；目前只证明它是 V/N/M/P 一侧的处理族，**没有证明它逐档对应 V/N/M/P 的哪一档**。
- **族 3（`ctx+0x10==3`）**：ART 处理族。
- CC 的族值另算，不要硬套 0/3。
- “标准桶”是旧叫法，容易和“标准挡”混淆；新文档写“族 0 / V/N/M/P 影像风格族”。

## HSL 链

- **selector `0x604B97F8`**：12 区 HSL 数据集选择器；ART 路径会调用它。
- **publisher A `0x604B922D`**：把记录/mask 发布到 `out`。
- **publisher B `0x604B93D8`**：只写记录、不写 mask 的发布者。
- **mask**：`out+0x3C4` 的 10 位/12 位使能；`dst+0x3F8` 是页落点，不是 mask 源。
- **dirty**：`out+8` 的 bit3/bit16，决定 refresh/upload 是否发生。
- **consumer `0x604790A2`**：把 `out` 记录/mask 拷进 `dst` 页。
- **uploader `0x60479960`**：把 `dst` 页送到 ISP 窗口。
- **d3**：consumer/uploader 用的页选择寄存器；bit3/bit16 是页位。

## 禁止写法

- ❌ “标准 PASM” → ✅ “V/N/M/P 影像风格”或“PASM 拍摄模式”
- ❌ “标准档”单独使用 → ✅ “V/N/M/P 中的某一档”或“V/N/M/P 影像风格族”
- ❌ 把 CC/ART 叫“模式”而与 V/N/M/P 对立 → ✅ 它们都是影像风格，和 PASM 正交
