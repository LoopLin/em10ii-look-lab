# W3 代码岛扫描记录（t229）

- 目的：t226 F1（blocker）——W3 原代码岛 `0x605F2600..0x605F2710` 与 20 个 allow 包重叠；必须换到**真正空闲**的代码岛，并把“拒绝共存”做成机器可执行检查。
- 工具：`tools/check_w3_island.py`（本次新建，退出码 0=可共存 / 1=拒绝）。
- 判据（四项全过才算空闲）：
  1. stock 镜像逐字节全 0；
  2. 全镜像 32 位小端值（4 种偏移）落入区间 = 0；
  3. `docs/map/functions-index.json` 无函数起点落在区间内；
  4. `build/*.allow.json` 全部 26 个文件（146 条区间，兼容 `[addr,len,name]` 与 `[start,end,name]` 两种格式）与区间 **0 重叠**。

## 1. 扫描范围与结果

`python tools/check_w3_island.py --scan --min-len 0x140 --top 12`（段 3 `0x603F0000..0x60662000`）：

```
零段 ≥0x140 且通过全部检查的候选：3 个
  0x605f2250  len=0x200  nearest_func_before=0x605b8a7e after=0x60672c20
  0x605f20ce  len=0x144  nearest_func_before=0x605b8a7e after=0x60672c20
  0x605d6d1d  len=0x141  nearest_func_before=0x605b8a7e after=0x60672c20
```

说明：
- `0x605F2250` 这 512 B 已被本设计用作**数据岛**（272 B），其余 240 B 可作代码岛；
- 其余段 3 中更大的零段都被 32 位引用或非零字节否掉（例：`0x605F2C00` 头 4 B 非零且 3 处 32 位引用 ⇒ REJECT；`0x605E394E` 有 1 处引用）；
- 段 1/2 里有更大的零段（如 `0x600A8300` 0xB40），但不在本仓库既有探针使用的段 3 内，运行期可执行性未证，**不采用**。

## 2. 选定岛（逐项核验输出）

### 2.1 主岛：代码 `0x605F2360..0x605F2450`（240 B）

```
$ python tools/check_w3_island.py --island 0x605F2360 --len 0xF0
island = 0x605f2360..0x605f2450  (240 B)
  stock_all_zero      = True
  imm32_refs          = 0
  func_starts_inside  = 0   (nearest before 0x605b8a7e, after 0x60672c20)
  allow_overlaps      = 0 (共 146 条区间, 26 个 allow 文件)
  in_code_segment 3   = True
  RESULT = OK（可共存：无包重叠）
```

### 2.2 备选岛：代码 `0x605D6D20..0x605D6E58`（312 B）

```
$ python tools/check_w3_island.py --island 0x605D6D20 --len 0x138
island = 0x605d6d20..0x605d6e58  (312 B)
  stock_all_zero      = True
  imm32_refs          = 0
  func_starts_inside  = 0   (nearest before 0x605b8a7e, after 0x60672c20)
  allow_overlaps      = 0 (共 146 条区间, 26 个 allow 文件)
  in_code_segment 3   = True
  RESULT = OK（可共存：无包重叠）
```

用途：若构建后代码 > 240 B，整体迁到备选岛（其余设计不变）；**不允许**回退到 `0x605F2600..`。

### 2.3 数据岛（不变，t225 已核）

`0x605F2250..0x605F2360`（272 B）：stock 该 512 B 零段全零、与 146 条区间 0 重叠、32 位引用 0 处。

### 2.4 反例（负向测试，证明检查真的会拒绝）

旧岛 `0x605F2600..0x605F2710`：

```
$ python tools/check_w3_island.py --island 0x605F2600 --len 0x110 ; echo exit=$?
[FAIL] 与 28 个包区间重叠：
    HSL_A.allow.json             0x605f2600..0x605f2806  stub
    HSL_ARTP01.allow.json        0x605f2600..0x605f2a00  stubs+writer+template
    HSL_ARTP01B.allow.json       0x605f2600..0x605f2a00  stubs+writer+template
    HSL_B3P0.allow.json          0x605f25c0..0x605f2611  stub H1 (read-only)
    HSL_B3P0.allow.json          0x605f2640..0x605f2695  stub selector (read-only)
    HSL_B3P0.allow.json          0x605f26c0..0x605f26fa  stub d3 (read-only)
    HSL_B3P0.allow.json          0x605f2700..0x605f273a  CLR (t175 F1)
    HSL_BP0.allow.json           0x605f2680..0x605f2700  stub H1 (read-only)
    HSL_BP1.allow.json           0x605f2680..0x605f272d  stub H1 (read-only)
    HSL_P02.allow.json           0x605f2610..0x605f29a3  stubs + HX helper
    HSL_P02B.allow.json          0x605f2610..0x605f29dc  stubs + HX + field table
    HSL_P02B_W.allow.json        0x605f2610..0x605f2969  code
  ...
  allow_overlaps      = 28 (共 146 条区间, 26 个 allow 文件)
  RESULT = REJECT（拒绝共存）
exit=1
```

- 这 28 条区间分布在 t226 审计列出的 20 个包文件里（审计按“包”数，工具按“区间”数）。
- 旧岛 stock 全 0、无引用、无函数起点，**只凭 allow 重叠就被拒绝** ⇒ 第 4 项检查确实拦得住“与其它包抢地址”。

## 3. “拒绝共存”的机器检查（构建期必须跑）

```bash
python tools/check_w3_island.py --island 0x605F2360 --len 0xF0        # 代码岛
python tools/check_w3_island.py --island 0x605F2250 --len 0x110       # 数据岛
```

- 两条都必须 `RESULT = OK` 且退出码 0；任一非 0 ⇒ **构建脚本必须中止**（不是警告）。
- 构建脚本还必须在写出 patch/allow **之前**重跑一次（防止扫描与构建之间新增了包），并把两次输出写入 `BUILD-NOTES`。
- 与 P02B/P02B_W 等包的关系不再是“口头互斥”：这四项检查里第 4 条（allow 重叠 = 0）就是共存拒绝判据——只要任何一个包占用该区间，检查直接失败。

## 4. 结论

- 代码岛 `0x605F2360..0x605F2450`（240 B）四项全过、与全部 26 个 allow 文件 0 重叠 ⇒ 可共存（不需要“互斥单用”的口头约定）。
- 240 B 预算对 v3 足够：模板不再放代码区（模板 = `D_BUF`/`D_SENT` 的初值，在数据岛），代码只剩 HX 桩（≈0x30）+ HW 桩（≈0xA0）+ 半字节写手（35 B）≈ 0x110；若超，迁备选岛 0x605D6D20（312 B）。
