# A1b：每档 52 B 块 slot0 指针验证

**日期**：2026-11-30  
**范围**：只读静态/模拟；不构建、不写卡、不刷机。  
**问题**：能否不改代码，只把 V/N/M/P 各自 52 B 描述符的 slot0 指向不同 3028 B 表，从而得到四档独立参数？

## 0. 裁决

| 项 | 结果 | 说明 |
|---|---|---|
| key → block 是否稳定 | **是** | 标准键 1/2/3/4 分别落到 V/N/M/P；iE 与 Natural 共用 block 0 |
| V/N/M/P 块是否可独立改 slot0 | **是（结构上）** | 块地址不同，slot0 是每块第一个 u32；改一块不影响另一块 |
| 标准 JPEG 是否消费预览写下的 slot0 | **部分证** | 预览写 `CtxB+0x10`；`0x6047FD65` 读它并送入 4104 B 记录队列；尚未证到 JPEG 编码器 |
| 4 张 3028 B 表副本放哪 | **未解决** | 镜像无 12,112 B 连续零区；0x605F/0x6067 也无 3028 B 零区 |
| 能否先做无副本测试 | **能** | 只把 Vivid 的 slot0 改指现有 n2（Muted 表），不复制表 |

**结论：A1b 没死，且 key 冲突已解决；卡在“JPEG 是否吃这条队列”和“表副本空间”。先做零副本的 Vivid→n2 测试即可判定第一条。**

## 1. key → block：t277 对，qa 的“V/N/iE/P 都 key1”错

`docs/archive/one-offs/mode-key-map.md` 的 64 项表与 `0x604B8F1A` 反汇编一致：

| 档 | key | block | slot0（stock） |
|---|---:|---|---|
| Vivid | 1 | `0x60600C90` | n0 `0x605ED848` |
| Natural | 2 | `0x60600BC0` | n0 |
| Muted | 3 | `0x60600CF8` | n2 `0x605EEFF0` |
| Portrait | 4 | `0x60600D60` | n0 |
| iE | 5 | `0x60600BC0` | n0（与 Natural 共用） |

- key1 handler `0x604B9119` → Vivid block；
- key2/5 handler `0x604B912C` → Natural block；
- key3 `0x604B915A` → Muted；
- key4/8 `0x604B9170` → Portrait。
- `ctx+0x427` 在块内做 n0↔n1 的 A/B 选择；它不改变“哪一块”，只改变 slot0 指向 n0 还是 n1。

因此 V/N/P 三块各自可改 slot0；Muted 也可。唯一不能独立的是 iE 与 Natural（共用 block 0）。

## 2. JPEG 消费：到“记录队列”已证，到“编码器”未证

预览路径：

```
0x604AA27C call 0x604B9223
0x604B9228 mov (a0),a0      ; 只取 slot0
0x604AA283 mov a0,(16,a2)   ; CtxB+0x10 = slot0
```

记录消费：

```
0x6047FD65 mov (16,a1),a1   ; 读 CtxB+0x10
0x6047FD68 cmp 0,a1
0x6047FD6E ...
0x6047FD7A mov 4104,d0
0x6047FD7D call 0x600233DF  ; 分配/复制 4104 B 记录
0x6047FDC3 call 0x6047B876  ; 后续入队/处理
```

- 已证：标准预览把 slot0 写进 `CtxB+0x10`；记录路径读它，并把它带进 4104 B 记录。
- 未证：这条记录最终是否被 JPEG 编码器读取。标准 F00D 的 H1 不调 selector；但 JPEG 可能从记录队列取表。需要模拟/真机 marker 证明。
- 这也是 A1b 的唯一“生死”项：如果 JPEG 不读，改 slot0 只影响预览。

## 3. 表副本空间：4×3028 B 无连续零区

- 需要 4 张 3028 B 表（12,112 B）才能给 V/N/M/P 各一张不同表。
- 扫描 stock 解码镜像：
  - `0x605F0000..0x60660000`：无 ≥3028 B 零区；
  - `0x60673000..0x60E10000`：无 ≥3028 B 零区；
  - 全镜像只有 16 段 ≥3028 B 零区，但都在 `0x600B..0x6010` 等低地址（BSS/工作区），不是可安全放常量表的位置。
- 可选方案（未定）：
  1. 复用现有 n4..n14 中当前标准档不用的 3028 B 表（会破坏对应 ART/其他模式）；
  2. 把 4 张表拆到 4 个 3028 B 岛，需找 4 个独立零区并过 `check_stub_region`；
  3. 只做 **一张** 表副本，先证“改 slot0 能同时影响预览/JPEG”，再解决四张空间。

## 4. 推荐的下一步：零副本的 Vivid→n2 测试

不需要 4 张表，也不需要复制：

- 只把 Vivid block `0x60600C90` 的 slot0 从 n0 `0x605ED848` 改成 n2 `0x605EEFF0`（Muted 表）。
- 其他块不动；不写表、不加 hook、不碰 CtxB。
- 拍 Vivid：
  - 如果**预览和 JPEG 都变成 Muted 风格** → 标准 JPEG 确实消费 CtxB slot0，A1b 成立，下一步只解决四张表空间；
  - 如果**只有预览变** → JPEG 不读，A1b 只能做预览，不能做直出；
  - 如果无变化/重启 → 改错块或 slot0 不是消费点。

这是最小、可逆、数据-only 的判定包；先离线构建，过门禁后再决定是否上卡。

## 5. 证据等级

- key→block：静态（64 项表 + 反汇编 + 既有 548 次模拟对拍）。
- 预览写 CtxB+0x10：静态铁证（`0x604AA283`）。
- 记录读 CtxB+0x10：静态铁证（`0x6047FD65`）。
- 记录→JPEG：**未证**（只有入队/复制，没有编码器读点）。
- 表空间：静态扫描，未做 `check_stub_region` 最终选址。

## 6. 2026-11-30 离线包与模拟结果

产物：`build/SLOT0_V2N.BIN`  
sha256：`17c4978e58cd82f45ece4e02a99478623f6a444dbc113c08d2f0abdccc6d6c6c`

补丁：只把 Vivid block `0x60600C90` 的 slot0 从 n0 `0x605ED848` 改为 n2 `0x605EEFF0`；4 B 中 2 B 改变，无代码/无表副本。

门禁：

- `audit_beta_pack`：OK；matrix 未改。
- `second_verify --base stock`：PASS，block=0，warn=1（`0x60600C90..0x60600C91` 2 B 不在已知白名单，属预期新数据点）。
- selector 模拟（`em10_run.py --image` 打补丁后的 decoded）：
  - key1 → block `0x60600C90`，slot0 `0x605EEFF0`（n2）；
  - key2 → block `0x60600BC0`，slot0 `0x605ED848`（n0）；
  - key3 → block `0x60600CF8`，slot0 `0x605EEFF0`（n2）；
  - key4 → block `0x60600D60`，slot0 `0x605ED848`（n0）。

这证明：补丁只改 Vivid，key→block 稳定，Vivid 的 slot0 在模拟选择器里已指向 n2。

仍未证明：标准 JPEG 编码器是否消费 `CtxB+0x10` 这条记录。这个包就是为零副本真机判定准备的；不进相机，A1b 不能结案。

