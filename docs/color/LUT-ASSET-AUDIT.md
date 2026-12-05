# LUT 资产与输入域审计（t95）

> 只读审计，2026-11-24。证据等级：**实测**＝本次数值/字节直读；**静态已证**＝代码/文件头直接可证；**推理**＝由上述推出、尚缺独立验证。未改任何资产、未写卡、未刷机。

## 0. 结论（TL;DR）

1. **官方 F-Log2 LUT 从未进入任何拟合**（静态已证）：`build/looks_final/*.json` 的 `meta.target_lut` 全部指向 `.tmp/fujilut/cube lut/*_sRGB.cube`（社区 32³）或 `.tmp/kodaklut/*.png`（Hald）；全仓工具代码里**没有任何一处**读取 `gfx-eterna-55-3d-lut-v110/` 或 `build/lut/`。
2. **`build/lut/*_Rec709.cube` 的“input Rec.709”标注是错的**（实测）：它是 `tools/lut_remap709.py` 用 `FLog2_to_FLog2-709` 当参照反解出来的，而那张参照 cube 在**中性轴上恒等**（只有色域变换），所以反解≈恒等 ⇒ 重映射表与官方原表逐值最大差 **4.3e-4**（仅文本/插值误差）。它的输入域**仍是 F-Log2 码值**，不是 Rec.709。
3. 官方 LUT 的输入轴是 **F-Log2（或 F-Log）编码码值**，输出轴是 **Rec.709 显示编码**（实测锚点：FLog2 表在 18% 显示处对应输入 **0.393**；FLog 表对应 **0.461**；两者与公开规格 0.391 / 0.459 吻合）。因此正确链路是 **场景线性 → F-Log2 编码 → cube → 显示码值**，**cube 之后不再做 OETF**；“sRGB 码值直接喂 cube”会整体抬亮中间调（18% 处 +44/255，见 §6）。
4. 仓库里对“cube 输入域”存在**三套互斥假设**（§5），其中 `tools/flog2_encode`（`lut_analyze.py` 与 `render_compare.py` 各一份）在 18% 处给 **0.533**，既不等于 F-Log 的 0.459 也不等于 F-Log2 的 0.393 ⇒ 这两份编码器**不能**用于官方表，待核规格。
5. Kodak Hald 与社区 Fuji cube 的域假设与 README/拟合代码一致（Hald＝sRGB 显示域，社区 cube＝线性进/线性出），这两类资产可以继续用。

## 1. 资产清单

### 1.1 官方包 `gfx-eterna-55-3d-lut-v110/`（62 文件）

| 项 | 值 |
|---|---|
| 来源 | Fujifilm 官方 LUT 下载包（`gfx-eterna-55-3d-lut-v110.zip`），见 `docs/color/fuji-lut-plan.md` §一 |
| 目录 | `33Grid/{F-Log,F-Log2,F-Log2C}/*.cube` = 28 个；`65Grid/...` = 28 个；6 个 `F-*_LUT_overview_Ver.2.1E.pdf` |
| 网格 | 33³（35,937 行）与 65³（274,625 行），全部实测行数吻合；`LUT_3D_SIZE 33/65`，**无 `DOMAIN_MIN/MAX`** |
| 头字段 | `#title` `#model:GFX ETERNA 55` `#Gamma:F-Log2 to <look>` `#Gamut:F-Gamut to ITU-R BT.709` `#Version:1.00` |
| 输入域 | **F-Log2 / F-Log 编码码值 0..1**（实测锚点见 §3） |
| 输出域 | **Rec.709 显示编码 0..1**（同一锚点；18% 场景 → 0.461 显示） |
| 是否被拟合用过 | **否**（§4） |
| 样例 sha256 | `FLog2_to_ETERNA_33grid` = `4fe74f18d88b8112…`（970,451 B） |

look 覆盖：ETERNA / ETERNA-BB / ACROS / ASTIA / CLASSIC-CHROME / CLASSIC-Neg. / PRO-Neg.Std / PROVIA / REALA-ACE / Velvia / WDR-709 / FLog2-709（F-Log 类只有 ETERNA、ETERNA-BB、FLog-709、WDR-709 四个）。

### 1.2 重映射产物 `build/lut/`（12 cube + 3 xmp + 5 jpg）

| 项 | 值 |
|---|---|
| 生成者 | `tools/lut_remap709.py`（唯一引用官方包的代码；mtime 2026-11-10 15:51） |
| 文件 | 12 × `FLog2_to_*_Rec709.cube`（33³ / 35,937 行；1,006,421–1,006,456 B，含 `PROVIA_33` 与 `WDR-709` 两个变体）+ `PROVIA_ACR.xmp`、`PROVIA_soft.xmp`、`ZZ_identity.xmp` + 5 张 jpg 预览（共 20 个文件） |
| 头字段 | `#remapped: input Rec.709 (approx.), derived from F-Log2 LUT` `#Gamma: Rec.709 to <look>` |
| 输入域（声称） | Rec.709 码值（近似） |
| 输入域（**实测**） | **仍是 F-Log2 码值**：与官方原表逐值 max diff 4.3e-4、mean 2.4e-5（ETERNA/ACROS/PROVIA 三对全部）（实测） |
| 原因 | 反解参照 `FLog2_to_FLog2-709` 在**中性轴上恒等**（`ref(x)=x`），`build_inverse()` 自然返回恒等 ⇒ `out = LUT(x)` = 原表重采样 |
| 是否被拟合用过 | **否**；文档里只为清单/说明：`docs/archive/UPLOAD-CHECKLIST-2026-11-15.md:92,242,383`（目录清单）、`docs/DEV-SCRIPTS.md:230`（只描述 `lut_remap709.py` 工具） |

### 1.3 社区 Fuji `.tmp/fujilut/`（github.com/abpy/FujifilmCameraProfiles）

| 项 | 值 |
|---|---|
| 文件 | `cube lut/` 22 个 32³（sRGB 11 + DisplayP3 11）；`provia conversion luts/` 6 个 32³；`png lut/` 11 张 216×216（Hald level 6）；`xml tables/`；`dcp examples/` |
| 输入域 | **线性光**（README：“The cube LUTs are intended to be applied to an image with linear contrast. A linear camera profile is required”） |
| 输出域 | 线性光；文件名 `_sRGB`＝**输出色域**（非传递函数） |
| 实测 | `provia_sRGB.cube` 中性轴 out(0.18)=0.179（近恒等）⇒ 线性进/线性出自洽 |
| 是否被拟合用过 | **是**：`lookfit.py` 的 `FUJI`；所有 `look_*.py` 工具；`build/looks_final/*.json` 的 `meta.target_lut` |

### 1.4 Kodak HaldCLUT `.tmp/kodaklut/`（9 PNG）

| 项 | 值 |
|---|---|
| 文件 | `Kodak Ektar 100.png` 4096×4096（Hald level 16）；其余 8 张 1728×1728（level 12）；均为 RGB 8-bit |
| 输入域/输出域 | **sRGB 显示域 8-bit 进/出**（Hald 语义；`lookfit.load_hald` 按 sRGB 域读） |
| 是否被拟合用过 | **是**：`build/looks_final/{ektachrome_100_vs,elite_color_200,kodachrome_64,portra_400}.json` 的 `meta.target_kind="kodak"` |

## 2. 拟合链实际读取路径

| 工具 | 目标资产 | 域换算 |
|---|---|---|
| `tools/lut_analyze.py` | 任意 `.cube` | `parse_cube`：跳过 `#`/`DOMAIN_*`/`LUT_3D_SIZE`，`reshape(N,N,N,3).transpose(2,1,0,3)`（修正 R-fastest） |
| `tools/lut_fit.py` | 任意 `.cube` | `apply_disp = oetf(apply_lut(lut, size, eotf(rgb_disp)))`，docstring 断言输入=线性光 |
| `tools/fuji_fit.py` | `--cube` / `.tmp/fuji_fit_cfg.json` | `lut_disp = oetf(apply_lut(lut,size,eotf(srgb_patches/255)))` |
| `build/looks_final/_tools/lookfit.py` | `FUJI=.tmp/fujilut/cube lut`、`KODAK=.tmp/kodaklut` | Fuji：`target_lin = cube(x_lin)`；Kodak：`target_lin = EOTF(hald_sRGB(OETF(x_lin)))` |
| `tools/render_compare.py` | `--cube`（人工给） | `render_fuji = apply_cube(cube, flog2_encode(lin))`，**无 OETF**，注释称“这批 cube 是 F-Log2 输入、显示输出” |
| `tools/lut_remap709.py` | **官方 `33Grid/F-Log2/*`**（唯一） | `build_inverse(ref)` 灰阶反解 + `LUT(x)`；注释自认“忽略通道间耦合” |

⇒ **读取路径不一致**：同一 `parse_cube` 之上，`lut_fit`/`lookfit` 把 cube 当“线性进/线性出”，`render_compare` 当“F-Log2 进/显示出”。两者只对各自的资产成立；混用就会错域。

## 3. 官方表的域锚点（实测）

对中性灰（R=G=B）求“输出等于 18% 显示码 `OETF(0.18)=0.461`”时的输入码：

| 表 | 输入码 @18% 显示 | 公开规格 18% 码值 | 结论 |
|---|---|---|---|
| `FLog2_to_ETERNA`（33³） | **0.393** | F-Log2 ≈ 0.391 | 输入＝F-Log2 编码 |
| `FLog_to_ETERNA`（33³） | **0.461** | F-Log ≈ 0.459 | 输入＝F-Log 编码 |
| `FLog2_to_WDR-709` | 0.415 | —（WDR 有抬亮） | 同族 |

同时 `FLog2_to_ETERNA` 输出在 18% 处恰为 0.461＝`OETF(0.18)`，说明输出是**显示编码**；若把输出当线性光再 OETF，18% 会变成 0.71，不符合任何胶片 look。

补充：`FLog2_to_FLog2-709` 在中性轴上严格恒等（`out=in`），但全立方体 max|out−in| 达 0.625 ⇒ 它是**纯色域变换**（F-Gamut→BT.709）的参照表，不是曲线表；这解释了 §1.2 的重映射为何退化为恒等。

## 4. “官方 LUT 是否从未进入拟合”的证据链

1. `build/looks_final/*.json` 的 `meta.target_lut`：全部为 `.tmp/fujilut/...` 或 `.tmp/kodaklut/...`（实测，逐文件扫描）。
2. 工具代码 grep：`gfx-eterna` / `33Grid` / `65Grid` 在 `tools/`、`build/looks_final/_tools/` 中 **0 命中**；`build/lut` 目录只在 `lut_remap709.py`（生成端）与 `docs/archive/UPLOAD-CHECKLIST-2026-11-15.md`（3 处清单）里被提到，`docs/DEV-SCRIPTS.md:230` 只描述该工具。
3. 时间线（mtime）：官方包 11-10 15:44 → `lut_remap709.py` 11-10 15:51 → `build/lut` 11-10 16:06 → 社区 clone 11-12 17:25 → `lut_fit.py` 11-12 17:29 → `fuji_fit.py` 11-12 20:55 → 拟合产物 11-19…11-21。⇒ 官方表只在 11-10 做过一次重映射实验，随后被社区表取代。
4. `fuji-lut-plan.md` §一/§三 也以社区表为拟合输入；`docs/color/look-fit-four.md:82-85` 明确记目标 LUT 为 kodaklut/fujilut。

⇒ 结论成立：**官方 F-Log2（含 65³）从未进入拟合，也从未被任何拟合产物引用。**

## 5. 三套互斥的“cube 输入域”假设

| 位置 | 假设 | 对谁成立 |
|---|---|---|
| `lut_fit.py` / `lookfit.py` / `fuji_fit.py` | 线性光进 / 线性光出，LUT 后 OETF | ✅ 社区 32³（README 明说；provia 中性轴近恒等） |
| `render_compare.py:171` | F-Log2 码值进 / 显示码值出，LUT 后不 OETF | ✅ 官方 F-Log2 表；❌ 社区表 |
| `lut_remap709.py` + `build/lut` 头注释 | 已重映射为 Rec.709 输入 | ❌ 实测未重映射（≈原表） |

风险：若把官方表喂给 `lut_fit`/`lookfit`（线性假设），中间调会被压暗、黑位被抬；若把社区表喂给 `render_compare`（F-Log2 假设），会先做一次错误的 F-Log2 编码再查线性表。

## 6. “sRGB 码值直接喂 cube”错在哪（实测数字）

以 `FLog2_to_ETERNA` 中性轴为例（显示码 → cube 输入）：

| 显示码 | 正确输入（F-Log2 码） | 正确输出 | 直接喂 sRGB 码 | 用仓库 `flog2_encode` |
|---:|---:|---:|---:|---:|
| 0.050 | 0.144 | 0.050 | 0.006（−11/255） | 0.018 |
| 0.180 | 0.256 | 0.180 | 0.089（−23/255） | 0.118 |
| 0.461 | 0.393 | 0.461 | **0.632（+44/255）** | **0.768（+78/255）** |
| 0.800 | 0.560 | 0.800 | 0.962（+41/255） | 0.835 |
| 0.950 | 0.772 | 0.950 | 1.000（溢出） | 0.856 |

原因：cube 的输入轴是 **log 编码**，不是显示码；直接喂显示码等于把“已经 OETF 过的值”再当 log 曲线自变量，中间调被大幅抬亮、高光提前截断。

仓库 `flog2_encode` 更偏：它在 18% 给 0.533（比正确 0.393 高 0.14），在 1.0 饱和于 0.630 ⇒ 用它喂官方表会把 18% 抬到 0.768（+78/255）。**该函数不能用于官方表**；是否也能用于社区表需另证（社区表按线性假设，本不需要它）。

## 7. 正确链路（给后续拟合）

```
场景线性 x  --F-Log2 编码-->  code ∈ [0,1]  --官方 cube-->  Rec.709 显示码  --> sRGB 显示
```

拟合到固件时的等价写法（与 `fuji_fit.lut_disp` 同构，但换编码器）：

```
target_display = LUT( flog2_true( eotf(srgb_patch/255) ) )     # 注意：cube 后不再 oetf
```

要点：
- `flog2_true` 必须按官方规格实现；用本审计的锚点自检：`flog2_true(0.18) ≈ 0.391…0.393`、`flog2_true(1.0) ≈ ?`（待查，需与 18% 同源）。
- 若要把官方表换成“sRGB 域目标”再与 Kodak/社区表混用，转换应在**目标侧**做（把 LUT 输出当显示码直接比 ΔE），**不要**改 cube 的输入轴。
- 65³ 表可以用于离线校验 33³ 的插值误差（同样输入/输出域）。

## 8. 待证 / 风险

| id | 问题 | 现状 | 建议 |
|---|---|---|---|
| U1 | `flog2_encode` 的常数（0.245281/0.384274/0.29/0.100686685370811/0.092864）出自哪份规格？为何 18% 给 0.533 | 实测不符 F-Log/F-Log2 锚点 | 对官方 PDF 或厂商 data sheet 复核；复核前不要用于官方表 |
| U2 | 官方 LUT 输出是否严格“显示码”（而非线性） | 强证据（18% 锚点 + 头 `#Gamut: …BT.709`），仍属推理 | 用一张已知灰阶实拍/官方样片比对，或查 PDF 的“output”说明 |
| U3 | `FLog2_to_FLog2-709` 是否全立方体都只做色域变换 | 中性轴恒等、全表 max 0.625（色域差异） | 需要时逐色验证；不要拿它当“曲线参照” |
| U4 | `build/lut/*_Rec709.cube` 是否已在别处被当 Rec.709 输入用过 | 代码 0 引用；仅文档提到 | 保留但改名/加注，避免误用 |
| U5 | 8 张 1728² Kodak 与 1 张 4096² 是否同源同域 | 都按 sRGB 8-bit 读，未见异常 | 无 |
| U6 | 社区 `png lut/`（Hald level 6）未被任何工具读取 | 仅 `cube lut/` 被用 | 若要用，需 Hald 读取路径（`lookfit.load_hald` 可复用） |

## 9. 复现

```bash
cd /g/em10fw
# 资产清点（网格/域/行数）
python - <<'PY'
import glob,sys; sys.path.insert(0,'tools')
from lut_analyze import parse_cube
for pat in ['gfx-eterna-55-3d-lut-v110/33Grid/*/*.cube','gfx-eterna-55-3d-lut-v110/65Grid/*/*.cube',
            'build/lut/*.cube','.tmp/fujilut/cube lut/*.cube']:
    fs=glob.glob(pat); print(pat,len(fs),{parse_cube(f)[1] for f in fs})
PY
# 重映射≈原表（max diff）
python - <<'PY'
import numpy as np,sys; sys.path.insert(0,'tools')
from lut_analyze import parse_cube
a,_=parse_cube('gfx-eterna-55-3d-lut-v110/33Grid/F-Log2/FLog2_to_ETERNA_33grid_V.1.00.cube')
b,_=parse_cube('build/lut/FLog2_to_ETERNA_33grid_V.1.00_Rec709.cube')
print('maxdiff',np.abs(a-b).max())
PY
# 18% 锚点
python - <<'PY'
import numpy as np,sys; sys.path.insert(0,'tools')
from lut_analyze import parse_cube,apply_lut
def oetf(x): x=np.clip(x,0,1); return np.where(x<=0.0031308,12.92*x,1.055*x**(1/2.4)-0.055)
for n in ['F-Log2/FLog2_to_ETERNA','F-Log/FLog_to_ETERNA']:
    l,s=parse_cube(f'gfx-eterna-55-3d-lut-v110/33Grid/{n}_33grid_V.1.00.cube'); t=float(oetf(0.18))
    lo,hi=0.,1.
    for _ in range(50):
        m=(lo+hi)/2
        if float(apply_lut(l,s,np.array([[m,m,m]]))[0,0])<t: lo=m
        else: hi=m
    print(n,'input code @18% =',round((lo+hi)/2,3))
PY
```

## 10. 与其它文档的关系

- 修正 `docs/color/fuji-lut-plan.md` §二 的“线性光进/线性光出”：**只对社区 32³ 成立**；官方 F-Log2 表是 F-Log2 码值进、显示码值出。
- 修正 `build/lut/*.cube` 的 `#remapped` 头注释（实际未重映射）。
- `docs/color/look-fit-four.md` 的拟合输入（fujilut/kodak）与本审计一致，无需改。
