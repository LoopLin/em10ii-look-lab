# 预览取表指针补丁（preview fix）——一页说明

> 结论：预览偏亮发灰不是表的错，是**预览分派函数里那几条立即数仍指向原厂 bank2 表**。
> `RELEASE_v1` 只把 `d0==0` 那一条换成了我们的 `N`（`0x605DB144`），其余 5 条没动。
> 本页配套两个离线工具：`tools/build_preview_fix.py`（生成）、`tools/verify_preview_fix.py`（校验）。
> **当前状态**：工具已跑通（dummy 自测 `closed=true`）；正式 `build/PREVIEW_FIX.BIN` 未生成——
> 哪个分支对 V/N/M/P 由 `preview-dispatch` 的分析结论决定，工具不猜。

## 一、改的是哪几个立即数

分派函数在 RAM `0x604B9CC3`（payload 偏移 = 地址 − `0x60021020` = `0x498CA3`）。
函数里每条分支都是一条 `mov imm32,a0`，编码 `FC DC` + 4 字节小端 imm32，
所以**立即数字段 = 指令起始 + 2**，每处 4 字节。

| 分支键 | 分支含义（d0） | 函数内偏移 | 立即数 RAM | RELEASE_v1 现值 | 可改到 |
| :-- | :-- | --: | --: | --: | :-- |
| `-2` | `cmp 0xfe` → `d0 == -2` | `+0x1d` | `0x604B9CE2` | `0x605E034E` | V/N/M/P |
| `-1` | `cmp 0xff` → `d0 == -1` | `+0x25` | `0x604B9CEA` | `0x605DF74E` | V/N/M/P |
| `1` | `cmp 0x01` → `d0 == 1` | `+0x2d` | `0x604B9CF2` | `0x605DF54E` | V/N/M/P |
| `neg` | `cmp 0xfd` → `d0 == -3` **与 `d0 < 0` 兜底**（同一站点） | `+0x3b` | `0x604B9D00` | `0x605E014E` | V/N/M/P |
| `2` | `cmp 0x02` → `d0 == 2` **与 `d0 > 2` 兜底**（同一站点） | `+0x43` | `0x604B9D08` | `0x605E054E` | V/N/M/P |
| `0` | `d0 == 0` 且子调用返回非 0 | `+0x55` | `0x604B9D1A` | `0x605DB144`（已是 **N**） | V/N/M/P |

四张表（同样在 RAM、开机由别处填好）：**V `0x605DAF44` / N `0x605DB144` / M `0x605DB344` / P `0x605DB544`**。

**不碰的一处**：`+0x5d` 还有一条 `mov 0x605D8144,a0`（`d0 == 0` 且那个子调用返回 **0** 的路径）。
`0x605D8144` 是恒等斜坡（见 `docs/analysis/toolkit-2026-11-22.md` C1），不属于四张 tone 表，改它只会改变另一条语义，故本补丁的窗口里没有它。

为什么只有 5 条要改：`-2 / -1 / 1 / neg / 2` 这 5 条在 `RELEASE_v1` 里仍是原厂 bank2 表，
所以 **M/P 的预览**吃的是原厂曲线（偏亮发灰）；`0` 那条已经换过，通常不必再动
（`--map` 里写了也只会被识别成"已是该表，不动"）。

## 二、怎么生成、怎么校验

```bash
# 1) 生成（键是分支，值是 V/N/M/P；可以只给部分分支，没给的分支保持 base 原值）
python tools/build_preview_fix.py \
    --base build/RELEASE_v1.BIN --out build/PREVIEW_FIX.BIN \
    --map "-2=V,-1=N,1=M,2=P,neg=P,0=M"

# 2) 校验（写 <out>.sim.json，flash_gate 认它）
python tools/verify_preview_fix.py --base build/RELEASE_v1.BIN --out build/PREVIEW_FIX.BIN
```

* 生成器只写 `<out>` 与 `<out>.spec.json`（改了哪几个地址、旧→新、对应表、容器偏移）。
  容器重建全部交给现成的 `tools/mkpatch.py`（它内部走 `tools/oly_container.py` 的
  `replace_payload` 重算 block 校验和并做落点自检）；因为 mkpatch 不许输出到输入同目录，
  base 会先复制到 `.tmp/preview_fix/`。生成器自己再复查一遍：差异只在那 6 个 4 字节窗口里、
  每个点都落在目标表上、block 1/2（含 header/trailer）逐字节未变。
* `--dry-run` 只校验不写盘；`--force` 允许覆盖已有输出；`--allow-unknown-old` 用于
  旧值既不是已知原厂值也不是四张表的异常情况（默认拒绝）。
* 分支键可写 `-2 -1 0 1 2 neg`，`neg` 也接受 `-3 / <0 / lt0 / negative`。

校验器断言（14 条，任一不过即 `closed=false`、退出码 1）：

1. 工具内站点/表定义与内置金标一致（防两处定义漂移）；
2. 两包都能解析、同为 3 块、尺寸相同、sha 确实变了；
3. block0 的差异**只**落在 6 个立即数字段的 4 字节内；
4. 6 处仍是 `FC DC` 开头的 `mov imm32,a0`（没把代码改歪）；
5. 改过的立即数等于 V/N/M/P 之一，没给映射的保持 base 原值，且目标地址落在 block0 payload 内；
6. tone 表 ×4、矩阵 ×4、色度 ×4、钩子 ×4、桩 ×7、N 槽、弯曲门共 25 处逐字节相同；
7. UI 名（`Ektachrome 100 VS` / `Elite Color 200` / `Classic Chrome` / `Pro Neg Hi`）仍在，block1/2 连 header/trailer 逐字节相同；
8. block0 的 header 未变、trailer 只重算了校验和；
9. `<out>.spec.json` 与输出逐点对账（`out_sha256`/`base_sha256`、每个 changed 点真的变了、unchanged 点真的没变）。

产物 `<out>.sim.json`（UTF-8）含 `sha256` / `closed` / `scope` / `edits` / `checks`，`tools/flash_gate.py` 直接读。

## 三、回滚

**base 就是 `build/RELEASE_v1.BIN`（sha256 `0b08a232cee544c5724e8ed661fcad97d75d1e9f9886229c30ea01d2280cafad`，四门已过的那个）。**

* 想撤掉预览补丁：直接用 `build/RELEASE_v1.BIN` 重新走 `tools/flash_gate.py`，或删掉 `build/PREVIEW_FIX.BIN*` 三个文件即可——
  本流程**没有改过任何已有文件**，base 始终原样。
* 想改映射：重跑生成器（`--force`）再跑校验器，不需要回滚到中间态；每次 spec 都记着旧→新，可逐点对照。
* 生成器与校验器都只写 `build/`、`.tmp/preview_fix/`，不碰 `I:/J:`，不刷机。

## 四、这套东西能说什么、不能说什么

**能**：证明"预览分派函数里 5 条原厂立即数被换成了我们的表地址，其余字节一个没动，容器校验和重算正确"。

**不能**：证明预览**观感**变对（要真机拍同一场景对照，M/P 应当从"偏亮发灰"向 N 靠拢）；
不含 ISP/图像链仿真，也不构成 bootability 或可刷性证明。`scope` 字段里已写明这两条边界。

**dummy 自测（已删，未留在 build/）**：`--map "-2=V,-1=N,1=M,2=P,neg=P,0=M"` 生成 → 校验 `closed=true`（14/14）、
`sha256 00291be3547e6083925bb1c9e2a41a1d8c9768f7cb038ce98ccda4a57e407d4a`；
另测了部分映射（`1=M,2=P`）与故意在窗口外翻一个字节的坏包（校验器正确判 `closed=false`、退出码 1）。

## 五、下一步

1. `preview-dispatch` 给出"哪个分支对 V/N/M/P"后，用上面那条命令生成 `build/PREVIEW_FIX.BIN` 并跑校验；
2. 真机只拍**同一场景**的 MP 预览 + 成片各一张，对照 N 档看是否还偏亮发灰；
3. 若仍然偏亮，先怀疑分支覆盖反了（`neg` / `2` 是兜底站点，最容易被错认），用 `--map` 单独换一条重测，不要一次改五条。
