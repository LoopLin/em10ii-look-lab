# HSL A11 T/G/F 三包判别（2026-11-27）

## 目的

A11D 在**有卡**按快门后写卡中重启，**无卡**正常。A11D 走 `0x604B9786` 的无 look 对象路径：
它写了 288 B 表、把 `out+0x3C4=0xFFF`、`out+8` bit16 打开，但 stock publisher A
（`0x604B922D`）没有跑，`out+0x1434..0x1458` 的十指针没有铺。

三包只差“写表 / 开闸 / 十指针”，用来把重启归因拆开：

| 包 | 写 288 B 表 | mask/bit16 | 十指针 | 要回答 |
|---|---|---|---|---|
| T | 是 | 否 | 否 | 只写表本身是否安全 |
| G | 否 | 是 | 否 | 只开闸是否就重启（开闸/并发） |
| F | 是 | 是 | 全指 `out+0x2A4` | 补十指针能否避免重启 |

## 判据

- T 炸 → 表写踩到 fileif/JPEG 专用缓冲；T 不炸 → 表写本身安全。
- G 炸 → 开闸本身/与 fileif 并发是主因；G 不炸 → 重启来自表或指针。
- F 不炸 → 缺十指针是主因；F 仍炸 → uploader 与 fileif 本质冲突，要换注入时机。
- 三包都正常但 V 档画面无变化 → consumer 不读这组表，问题转到“最终 consumer”。

## 产物

| 包 | sha256 | A 桩 | APP1 桩 | code |
|---|---|---|---|---|
| `build/HSL_A11T.BIN` | `c03f13c98ff379cff8c629592d712838113536b110cc8ad086ed41918bcc0334` | 95 B | `0x605F265F` | 156 B |
| `build/HSL_A11G.BIN` | `cb9b87a88ad16867760597ce8cae1aa452d373772248f931b262b81e9c0c5eb8` | 89 B | `0x605F2659` | 150 B |
| `build/HSL_A11F.BIN` | `d448e961bf19e26fad5cd5e4eaffaf662cea9293c19fed0a00a62c58ba506a68` | 159 B | `0x605F269F` | 220 B |

共同：A 钩 `0x604B9786` → `0x605F2600`；APP1 钩 `0x604F8F4E`；armed `0x605F2A80`；
表岛 `0x605D6D20`（72×`0x7FFF7FFF`）；EXIF marker 分别 `P02T`/`P02G`/`P02F`。

## 已验证 / 未验证

- 已过：`audit_beta_pack`、两个 `patch_check --jump`、`check_stub_region`、
  `second_verify --base stock`（block=0）。
- 未过：`patch_check --reach` 仍被 stock `0x604B9781 bne 0x604B97A3` 判“可绕过”，
  这是 A3 起已知的静态检查缺口，不是新插入缺陷。
- libsim：T 536 步 / G 33 步 / F 553 步，均 returned、无 fault；F 的十指针全为
  `out+0x2A4`。libsim 只证桩内取 out/写表/门位/指针/返回，不证真实每帧 a2 有效，
  也不证 ISP consumer 读取或最终 JPEG 变化。
- 三包均为**实验探针**，不是 release；不替代 RELEASE_v1，也不含四档 look。

## 上卡顺序

先写 T（#25）。T 的结果决定 G/F 是否值得写：T 炸则先查表写落点，G 不必上；
T 不炸再写 G，最后 F。每包写卡后用 `flash.py` 回读 sha，再交真机。

## 2026-11-27 真机结果

- T（只写表，不开闸）在**有卡按快门后仍重启**；卡上 T sha 回读一致。
- 结论：**表写本身就不安全**，不是 mask/bit16 开闸导致的。G（只开闸）和 F（表+十指针+开闸）
  暂不再上卡；它们不能回答“表写为什么炸”。
- 新的两种解释：
  1. **时序**：T 没有 A3 的 fileif 忙门；APP1 置 armed 后，下一帧在 fileif 仍写 JPEG 时写 288 B，
     与写卡事务并发。A2 无忙门也在这里重启，A3 有忙门才稳定——这条解释更强。
  2. **目标地址**：A 钩里的 `a1=*(a2+12)` 在真实拍摄帧不一定是可写 out；若它指向 JPEG/fileif
     缓冲或只读结构，288 B 写本身就是越界/踩缓冲。
- 下一步不是换颜色，也不是上 G/F；先做 **T2 = 只写表 + A3 忙门**：
  - T2 不炸 → 时序/并发是主因；
  - T2 仍炸 → 目标地址/上下文是主因，转做只读指针探针（记录 a2、a2+12、a2+4、ctx+0x3C0，
    不写表）。
- T2（`HSL_A11U`）已构建并上卡（不占额度）：
  - A 桩 112 B，APP1 61 B，code 173 B；sha `0b8b6511f3d6c253ef9aac9dd3d71be84423d475b1cbc7db43ecb3d33d5615de`。
  - 逻辑：只写 288 B 表；写表前读 `0xA1C1CECC`，`and 0xC0000000`，非 0 则整帧 pass；为 0 才写表并 arm。
  - 静态门：audit OK、两个 jump PASS、STUB_OK、second_verify PASS（block=0）。
  - libsim：free 541 步、returned、表写入；busy 30 步、returned、表未写。
- T2 判据：不重启 → 时序/并发是主因；仍重启 → 目标地址/上下文是主因，转只读指针探针。
- 卡账：T 已从 used 移除并记 exception；T/G/F 系列均不计额度（用户 m16192）。当前 24/36；T2 在卡 I:。
- 当前：相机/卡 T2；G/F 未写卡；原厂 `E1200001.BIN` 未动。

## 2026-11-27 T 无卡对照（关键修正）

- T 无卡连拍数张：**不重启**。
- 用户补充：此前所有重启都发生在**开机后的第一张**。
- 这意味着 T 的第一张理论上 `armed=0`，不应写表；若第一张仍重启，则：
  1. `armed` 初值可能不是 0（RAM 未清零/上一轮残留），第一张就写了表；或
  2. 重启不来自表写，而来自 APP1 钩/第一张 JPEG 路径本身。
- T2 的忙门能挡住“第一张 fileif 忙时写表”，但不能挡 APP1 钩；刷 T2 后先看第一张是否还重启，再读 `P02U`。
- 若 T2 第一张仍重启：停止表写路线，转查 APP1 钩/第一张路径；若 T2 第一张正常、第二张起异常：查表写目标/时序。

## 2026-11-27 T2 第一张仍重启 → T3（armed-first）

- T2（HSL_A11U）有卡开机第一张仍重启；T2 第一张 `armed=0`，忙门/写表都不该执行。
- 静态对比发现：T/T2/A11D 的 A 桩都在 armed 检查**之前**执行 `mov (12,a2),a1`；第一张 `a2` 尚未就绪时，这一句就是解引用风险。A3/A7N 先读 armed，第一张没有这个解引用。
- T3（`HSL_A11V`）：A 桩改为先读 `0x605F2A80` armed；为 0 直接 pass，绝不解引用 `a2+12`；armed=1 后才取 out、查 fileif busy、写表并 arm。
- T3 sha `ec3511482fb5ccf75737a05a1f6f0f4a852060dfca61d79ec5996f4d581dd524`；A 桩 112 B，APP1 61 B，code 173 B。
- 静态门：两个 jump PASS、STUB_OK、second_verify PASS（block=0）。libsim：armed=0 + a2=0 → 22 步 returned 无 fault；armed=1 free → 541 步写表；armed=1 busy → 30 步不写。
- T3 判据：第一张不重启 → 根因是“armed 前解引用 a2”；仍重启 → 下一站 APP1 钩/第一张 JPEG 路径。
- 卡账：T2/T3 均不计额度；当前 24/36；T3 在卡 I:。

## 2026-11-27 T3 第一张仍重启 → T4（busy 先于解引用）

- T3 第一张仍重启；T3 的顺序是 armed → 解引用 a2+12 → busy。APP1 在第一张置 armed 后，同一张后续 A 钩若 a2 未就绪，仍会在 busy 检查前踩 a2。
- T4（`HSL_A11W`）：armed → fileif busy 门 → 才解引用 a2+12 → 写表/arm。忙时整帧 pass，连 a2 都不碰。
- T4 sha `e647e082a0fa09644e15829846760d59500d5cac30764a85aaee50619279baab`；A 桩 112 B、APP1 61 B、code 173 B。
- 静态门：两个 jump PASS、STUB_OK、second_verify PASS（block=0）。
- libsim：
  - armed=0,a2=0 → 22 步 returned 无 fault；
  - armed=1,busy=0xC0000000,a2=0 → 27 步 returned 无 fault（证明忙门在解引用之前）；
  - armed=1,busy=0 → 541 步写表。
- T4 判据：第一张不重启 → 根因是“解引用早于忙门”；仍重启 → 下一站 APP1 钩/第一张 JPEG 路径。
- 当前：T4 在卡 I:，24/36；T/G/F/T2/T3/T4 均不计额度。
