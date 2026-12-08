# 竖拍取景框裁切修复（t103）

**一句话**：`tools/rawpipe.py` 旧版把 *未旋转的传感器坐标* 直接拿去切 *已按 EXIF 旋转的*
线性图，竖拍（libraw flip=5）因此得到 (3456, 3464) 而不是 4608×3456，并且 numpy 切片
静默截断、不报错；现在按 flip 把裁切框映射到输出坐标，并在越界/尺寸不符时抛错。
横拍（flip=0）结果**逐字节未变**。

证据等级：**离线代码 / 像素测试**（rawpy 0.28.0 + 项目内真实 ORF）。不涉及真机、不写卡、
不刷机，也不声称任何拟合/真机结论。

---

## 1. 问题

实测（`photos/EM102/P1014336.ORF`，竖拍）：

| 调用 | 旧输出 | 应有 |
| --- | --- | --- |
| `load_orfs` + `crop_to_jpg_frame`（full） | (3456, 3464) | (4608, 3456) |
| 同上（`half_size=True`） | (1728, 1732) | (2304, 1728) |

旧实现只有三行：

```python
crop = (s.crop_top_margin, s.crop_top_margin + s.crop_height,
        s.crop_left_margin, s.crop_left_margin + s.crop_width)   # 传感器坐标
...
t0, t1, l0, l1 = meta['crop']
return lin[t0:t1, l0:l1]                                         # lin 已被 postprocess 旋转
```

两个独立缺陷叠加：

1. **坐标口径错**：`rawpy` 的 `sizes.crop_*` 永远是**未旋转**的传感器坐标，而
   `raw.postprocess(...)` 的输出已经按 `sizes.flip` 旋转过（竖拍时行列互换）。
2. **越界不报错**：numpy 的基本切片对超出范围的索引是**静默截断**，所以 (3456, 3464)
   这种尺寸能一路传下去，直到下游比较 JPG 尺寸时才炸（或更糟：被当成正确结果用掉）。

### 为什么会得到 3456×3464

竖拍传感器 4640×3472，flip=5 后输出 3472×4640；取景框 rows `8:3464`、cols `8:4616`：

* rows：`3464 − 8 = 3456` 行（正确的一半，恰好等于 crop_height）；
* cols：`8:4616` 在只有 3472 列的数组上被截到 `8:3472` ⇒ `3472 − 8 = 3464` 列。

所以 (3456, 3464) 既不是传感器框、也不是输出框，而是"两者错位后的交集"——正是静默
截断留下的指纹。

## 2. 证据：flip 语义与数据分布

* `rawpy 0.28.0`；`sizes.flip = 5`（竖拍、`P1014336.ORF` 与 `P3275733.ORF`），其余样本 0。
* `sizes`：width 4640 / height 3472 / crop_width 4608 / crop_height 3456 /
  crop_top_margin 8 / crop_left_margin 8；`postprocess()` **不裁** crop 框，只旋转。
* flip=5 的方向用像素相关系数实测（half_size，8bit）：
  `corr(default, np.rot90(noflip, 1)) = 1.0000`，
  `corr(default, np.rot90(noflip, 3)) = −0.4178`
  ⇒ **flip=5 = 逆时针 90°**（与 libraw 文档一致）。
* 数据集普查（`photos/**` + `analysis/**`，808 个 ORF）：`Counter({0: 617, 5: 14})`。
  真实样本只覆盖 0 与 5；实现仍覆盖 0..7 并对未知值抛错（宁可炸，不要猜）。

## 3. 修复

`tools/rawpipe.py` 新增 `crop_box_oriented(crop, dims, flip)`，把传感器框映射到
postprocess 输出坐标（`dims=(H, W)` 是**未旋转**的输出行列数）：

| flip | 含义 | 输出框 (t0, t1, l0, l1) | 输出尺寸 |
| --- | --- | --- | --- |
| 0 | 不旋转 | `t0, t1, l0, l1` | H×W |
| 1 | 水平镜像 | `t0, t1, W-l1, W-l0` | H×W |
| 2 | 垂直镜像 | `H-t1, H-t0, l0, l1` | H×W |
| 3 | 旋转 180° | `H-t1, H-t0, W-l1, W-l0` | H×W |
| 4 | 转置 | `l0, l1, t0, t1` | W×H |
| 5 | 逆时针 90° | `W-l1, W-l0, t0, t1` | W×H |
| 6 | 顺时针 90° | `l0, l1, H-t1, H-t0` | W×H |
| 7 | 反转置 | `W-l1, W-l0, H-t1, H-t0` | W×H |

配套改动：

1. `load_orfs`：`meta['crop']` 现在存**输出坐标**（可直接切片）；新增
   `meta['crop_sensor']`（输出单位的传感器框，兼容旧读数）、`meta['flip']`、
   `meta['sizes']`。
2. `crop_to_jpg_frame`：缺 `crop` 抛 `KeyError`；旧 meta（有 `sizes` 但无 `crop_sensor`）
   按 flip 现算；切片前校验框在图内、切片后校验尺寸 = 框尺寸、且等于相机取景框
   （flip 4..7 时转置），任一不符抛 `ValueError`。
3. 一个容易踩的口径坑（本次调试实际踩到）：`half_size=True` 时 libraw 的
   `sizes.width/height` 会**减半**，而 `sizes.crop_*` 仍是**全尺寸传感器像素**。
   所以未旋转行列数不能从 `sizes` 推，必须取 `postprocess()` 的实际 `img.shape`。

## 4. 验证

回归脚本：`.tmp/rawpipe-crop/test_crop_regression.py`（不新增正式 tools）。

```bash
python -m py_compile tools/rawpipe.py
python .tmp/rawpipe-crop/test_crop_regression.py --quick   # 合成 + half
python .tmp/rawpipe-crop/test_crop_regression.py           # 含全尺寸
```

结果：**23 项 / 失败 0**（quick 17 项 / 0）。

* A 合成 8 个 flip：测试侧独立参考实现（`S`、`S[:,::-1]`、`S[::-1,:]`、`S[::-1,::-1]`、
  `S.T`、`np.rot90(S,1)`、`np.rot90(S,3)`、`S[::-1,::-1].T`），断言
  「整图变换后取框内区域」与「先取传感器框再变换」逐像素一致；另加越界框、未知 flip、
  尺寸与取景框不符三个抛错用例。
* B 真实横拍 `photos/EM102/P3215624.ORF`（flip=0）：
  full 3456×4608 / half 1728×2304，**与旧实现逐字节相同**，且与
  `user_flip=0` 的独立参考相同。
* C 真实竖拍 `photos/EM102/P1014336.ORF`（flip=5）：
  full 4608×3456 / half 2304×1728，与「`user_flip=0` 解码 → 传感器框裁 →
  `np.rot90(k=1)`」的参考逐像素相同；同时断言旧实现确实给出 (3456, 3464)/(1728, 1732)。
* CLI 烟雾：`python tools/rawpipe.py --orf photos/EM102/P1014336.ORF --half --out …`
  → `{"shape": [2304, 1728, 3], …}`。
* 导入烟雾：`rawpipe` / `rawpipe_check` / `read_keyprobe` / `which_table` 均可导入，
  两个 CLI 的 `--help` 正常。

横拍逐字节不变的实测意义：`photos/**` 里 617 个 flip=0 样本的既有产物（缓存、图、
拟合用的裁剪结果）口径没有变化。

## 5. 影响面

所有消费者都经由 `crop_to_jpg_frame`，改这一处即全链路生效：
`tools/rawpipe.py`（CLI）、`tools/rawpipe_check.py`、`tools/read_keyprobe.py`、
`tools/which_table.py`、`analysis/vivid-base/cache_pairs.py`、
`analysis/vivid-base/chart_and_modes.py`、`.tmp/audit_chroma.py`、
`.tmp/b01_via_rawpipe.py`。`meta['crop']` 没有别的直接读者。

`tools/rawpipe_check.py` 里原本就有 `if jpg.shape[:2] != lin.shape[:2]: raise RuntimeError`
——横拍不受影响；竖拍样本在修复前**必然**撞这条（或撞下游尺寸断言），修复后两侧都是
4608×3456。

## 6. 残留风险 / 未做

1. **flip 1/2/3/4/6/7 无真实样本**：只有合成用例覆盖，映射表按 libraw 语义写。
   若将来出现 flip=6/7 的机器，先跑 `test_crop_regression.py` 的合成项，再用一张
   该机器的实际 ORF 对照相机 JPG 尺寸。
2. **`meta['crop']` 语义变了**（传感器坐标 → 输出坐标）。仓库内读者已全部核对；
   仓库外（含 t100/t101 的中间 JSON）若有人缓存过 `meta`，旧值会被当成输出坐标——
   这类旧 meta 因为缺 `crop_sensor`，`crop_to_jpg_frame` 会按 flip 现算（横拍等价于
   原值，竖拍得到正确值），但**直接读 `meta['crop']` 的下游**不会有这层保护。
3. **t100/t101 产物未重算**：本次只改代码，不触碰 `analysis/vivid-base/**` 的缓存与
   报告。它们基于横拍（flip=0），口径未变；若其中有竖拍样本，结论不受本次修复影响
   （修复前那样裁出来的图本来就不该被用）。
4. **未跑全量色彩测试套件**：`rawpipe_check` 需要成对的 ORF+JPG 与较长耗时，本次只做
   `--help` 与导入烟雾；像素级验证走的是上面那份定向回归。
5. 裁剪框的**相机口径**（crop_top/left margin）来自 libraw 的 `sizes.crop_*`，未与
   相机 JPG 逐像素对齐核验（横拍的历史结论是 4608×3456 与 JPG 一致）。

## 7. 复现命令

```bash
python -m py_compile tools/rawpipe.py
python .tmp/rawpipe-crop/test_crop_regression.py            # 23 项
python tools/rawpipe.py --orf photos/EM102/P1014336.ORF --half --out /tmp/p.png
python tools/rawpipe.py --orf photos/EM102/P3215624.ORF --half --out /tmp/l.png
```
