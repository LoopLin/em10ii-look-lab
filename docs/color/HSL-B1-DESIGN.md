# HSL B1 设计：APP1 发布、APP1 清除（无拍摄帧 token）

状态：设计，未构建、未写卡、未刷机。A（H1 拍摄帧 token）已按用户 2026-11-28 指示冻结。

## 1. 为什么是 B

- H1 每帧都跑，APP1 后下一次 H1 大概率是 LV；timing v2 真机 193→194=296、194→195=333 个 H1，没有“下一帧就是照片”的证据。
- APP1 在 JPEG 流产出之后（`docs/color/HSL-A3-TIMING.md`），所以 APP1 里清门不会回头破坏当前张。
- 因此不再找“拍摄帧 token”，改为 **APP1 N 发布，APP1 N+1 清除**。

## 2. 钩与数据

| 钩 | 地址 | 作用 |
|---|---|---|
| H1 只读 | `0x604B974D` | 每帧缓存 `obj`、`ctx=*(obj+4)`、`out=*(obj+0xC)` 到数据区；不写 out/表/门 |
| APP1 | `0x604F8F4E` | 重放 stock 三条；第一次 APP1 发布，第二次 APP1 清除并写 marker |

数据区：复用 `0x605F2A80` 一带，至少：
`MAGIC`、`STAGE`、`CACHED_OBJ`、`CACHED_CTX`、`CACHED_OUT`、`TABLE_SRC`、`COUNT`。

## 3. 时序

1. 开机后 H1 每帧只缓存；`STAGE=0`。
2. 第 1 张 APP1（N）：
   - 若 `STAGE=0` 且 cached out 有效：把测试表（先 1 区 `0x3F003F00` 或 288 B 真表）写到 `out+0x2A4`，置 `out+0x3C4=1`、`out+8` bit16；
   - 写 `P02B1` + `N=1` + `OUT` 到 UserComment；
   - `STAGE=1`。
   - 当前 JPEG 已编码，按“下一张生效”。
3. 第 2 张 APP1（N+1）：
   - 先写 `P02B1` + `N=2` + `OUT`（记录本张编码前门还开着）；
   - 再清 `out+0x3C4=0`、清 `out+8` bit16；
   - `STAGE=0`。
   - 第 2 张 JPEG 编码时门还开着，所以第 2 张应有效果；清门只影响之后的 LV/第 3 张。

## 4. 预期

- 第 2 张 JPEG 出现测试效果（1 区强色偏或真表效果）。
- 第 2 张之后 LV 恢复，不再绿屏/连续快门。
- 第 1 张不受影响。
- marker：第 1 张 `N=1`，第 2 张 `N=2`；若第 1 张无 marker，说明 APP1 钩没跑到。

## 5. Falsifier

- 第 2 张 JPEG 无效果：表在 APP1 后被 stock 覆盖，或 cached out 不是 consumer 读的那块。
- 第 2 张后 LV 仍绿/重启：清门没清对块，或 bit16 粘滞。
- 第 1 张就变色：APP1 在编码前，时序假设错。
- cached out 为空/非法：H1 只读缓存没拿到；先修缓存，不发布。

## 6. 风险

- 预览会偏色（门从 APP1 N 开到 APP1 N+1），这是 B 的代价。
- `obj+4` 与 `obj+0xC` 可能指向不同 out（t246）；B1 只用 `obj+0xC`，与 consumer 的 `out` 对齐，不再用 `obj+4` 发布。
- APP1 里调用/写 288 B 的耗时未测；先用 1 区 24 B，降低风险。
