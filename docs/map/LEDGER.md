# 地址台账（LEDGER）

> 由 `docs/map/ledger.json` 生成，勿手改本文件；改 JSON 后跑 `python tools/ledger_check.py --md`。
> 镜像 `analysis/00_0100_40300020.decoded.bin`，基址 `0x60021020`。

条目 **22** · 状态 {'dead': 4, 'live': 16, 'partial': 2} · 证据 {'A': 8, 'C': 12, 'D': 1, 'X': 1} · 未证(D/X) **2**

证据等级沿用 `docs/map/exec-map.md`：A 镜像可复现 / B 模拟器 / C 真机 / D 推断 / X 已推翻。

| id | 地址 | 类型 | 归属 | 状态 | 证据 | 说明 |
|---|---|---|---|---|---|---|
| `curves.ten` | `0x605DDB44` | curve | 十条曲线族 | dead | C | 0x200 步长；全反相实验零效果 |
| `tone.enhance` | `0x605D8144` | curve | i-Enhance | partial | D | iE 私有；未做真机闭环 |
| `tone.portrait.five` | `0x605E074E` | curve | Portrait | live | C | 五张 0x200 步长 0x605E074E..0x605E0F4E |
| `tone.y.shared` | `0x605DF34E` | curve | iE·V·N·M | live | C | 每拍直读；上传前走 27 点重采样（0x60482199） |
| `color12.flag` | `0x605EFBC2` | format | 标准 Muted | live | C | 上传后的生效标志 |
| `color12.mask` | `0x605EFBC0` | format | 标准 Muted | live | C | 0x03C7 = record 0,1,2,6-9 有效 |
| `matrix.composite` | `0xA1C180F8` | format | wb_base | live | C | 相机合成 C=B×M，s16[9] Q7，可读 |
| `loader.hook` | `0x6018D73A` | function | fenykl | live | A | 7B hook + stub 0x6005E000（537B） |
| `loader.stub` | `0x6005E000` | function | fenykl | live | A | 插件装载 stub；FENYKL.BIN 卡根 |
| `tone.resample27` | `0x60482199` | function | all | live | A | 只读 0x605D47A4 的 0,10,..,250,255 共 27 点 |
| `gate.tone.bend` | `0x604B9F1F` | gate | all | live | C | 0xC8 揉 / 0xCA 跳过；只写 1 字节，勿碰 0x604B9F20 |
| `cfg.enum.nospace` | `` | rule | fenykl cfg | live | A | ENUM 名不能含空格（fcfg_name_ok 拒 <= ' '）；否则整份声明作废，表现为选卷不保存 |
| `color12.ptr` | `0x60600CF8` | slot | 标准 JPEG | live | C | 改内容无效，必须复制→改→重指→换一次图片模式 |
| `matrix.wb.registry` | `0xAA6A` | slot | wb_base | live | A | 注册表低 16 位；slot a1bed728/18/20 |
| `color12.table` | `0x605EEFF0` | table | Muted 12 色 | partial | C | 3088B：12×28 + LUT + mask@+0xBD0 + flag@+0xBD2 |
| `hsl.slots` | `0x605F0798` | table | HSL 10 槽 | dead | C | 标准档已被冻结，选择器关闭 |
| `matrix.mislead` | `0x605DEEE0` | table | 误判为矩阵 | dead | X | 实为曲线 0x605DED44 的中段 |
| `matrix.preset` | `0x605ECECA` | table | 预设矩阵 | dead | C | d0=1..4；不进标准成片（matswapall 真机无变化） |
| `mode.dispatch` | `0x60601C44` | table | 模式派发 | live | A | 8B×16 哈希查表，入口 0x604B8098 |
| `sixaxis.A` | `0x605ECF5A` | table | N/V/M/P | live | C | 四档各 24B；sat≈0.22%/单位，±150 安全，512 崩 |
| `tone.family` | `0x605D8344` | table | all | live | A | tone 表族 54/55 张，256×u16，0x200 步长 |
| `tone.group.table` | `0x60600920` | table | all | live | A | tone 组表 21 组，8 dword/项 |

## 复核命令

- `cfg.enum.nospace` → file:.tmp/fenykl-src/sdk/lib/cfg.c
- `color12.flag` → image:
- `color12.mask` → image:
- `color12.ptr` → image:；doc:docs/map/A1B-SLOT0-VERIFY.md
- `color12.table` → image:；doc:docs/map/A1B-SLOT0-VERIFY.md
- `curves.ten` → image:；doc:docs/map/mem-regions.md
- `gate.tone.bend` → image:；doc:docs/map/HSL-PREVIEW-AUDIT.md
- `hsl.slots` → image:；doc:docs/map/art-hsl.md
- `loader.hook` → image:
- `loader.stub` → image:
- `matrix.composite` → image:
- `matrix.mislead` → image:；doc:docs/map/art-tone-matrix.md
- `matrix.preset` → image:；doc:docs/map/art-slots.md
- `matrix.wb.registry` → image:
- `mode.dispatch` → image:；doc:docs/map/art-tone-matrix.md
- `sixaxis.A` → image:；doc:docs/map/ATLAS.md
- `tone.enhance` → image:；doc:docs/map/art-tone-matrix.md
- `tone.family` → image:；doc:docs/map/art-tone-matrix.md
- `tone.group.table` → image:；doc:docs/map/art-tone-matrix.md
- `tone.portrait.five` → image:
- `tone.resample27` → image:；doc:docs/map/art-tone-matrix.md
- `tone.y.shared` → image:；doc:docs/map/P4-APPLY-MAP.md
