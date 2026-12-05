# Vivid 基座修正复审（AUDIT-2）

- 复审对象：`docs/color/VIVID-BASE-FIT.md`（t104 修订，493 行/33,935 B，mtime 2026-11-24 23:06）
  与 `docs/color/VIVID-BASE-REPRO.md`（t105 修订，210 行/17,433 B，mtime 23:04）。
- 复审范围：t106 任务要求的 B1、B2、F3–F8；只读，不改报告、不写卡、不刷机。
- 复审依据：t102 首轮审计、captain m03545/m03561 的口径裁决、`analysis/vivid-base/` 原始产物。
- 结论：**PASS_WITH_FINDINGS**（无 blocking；发布前需修 4 处文字/标签，见 §11）。
  - B1：按 captain m03545 的用户口径（OM Workspace 导出视同机内 JPEG）**通过**；若严格按 t106 任务原文“不得再叫相机 JPEG”，则仍不通过——本复审采用 captain 的最新裁决，并把这一冲突显式记录（§2）。
  - B2：**已关闭**。`mine val 6.02` 已明确标为 in-sample/partial，真留出 5 张 7.55/12.51/10.91 单独报告（§3）。
  - F3：**已关闭**。§13.2 的真留出成员已改为 P1012779/P2133148/P3215624/P3275817/P6261169（§4）。
  - F4：**未完全关闭**。§5.3 表已改成 v1（−17.10），但紧随其后的 bullet 仍留着 fit3 的 −8.11/−16.43/−10.24/−8.08（§5）；这是本轮唯一的实质残留。
  - F5/F6/F7/F8：**已关闭**（F7 有一处旧文件引用的小 nit，见 §7）。
  - 新发现 F9（§13.2 `max` 标签是 max p90，不是 max mean）与 F10（§5.2 仍用 fit3 推“~1 ΔE 逐图项”，不是 v1 口径），均为 low/medium，非 blocking。

## 0. 结论先行

t104/t105 把 t102 的 blocking B2、以及 F3/F5/F6/F7/F8 的主要问题修掉了；B1 在 captain 的用户口径下不再是 blocking。剩余问题集中在文字层：

| 编号 | 严重度 | 位置 | 问题 | 最小修法 |
|---|---|---|---|---|
| F4 | medium | `VIVID-BASE-FIT.md:203–206` | 表（line 191）已是 v1 ΔC −17.10，bullet 仍写 fit3 的 −8.11、−16.43、−10.24、−8.08；自相矛盾，且与 t104 change log “F4 已修”不符 | 把 bullet 换成 v1：−17.10 / P3275818 −31.08 / P6261160 −20.78 / P3275817 −13.77（P4055311 −16.83），引用 `per_image_fit1.csv` |
| F9 | low | `VIVID-BASE-FIT.md:441–443` | 表头 `max` 下 19.37 是 P3275733 的 p90，不是 max mean；max mean 是 P3275818 10.527 | 表头改 `max p90`，或改填 max mean 10.53 并注明 P3275818 |
| F10 | low/medium | `VIVID-BASE-FIT.md:211–220` | §5.2 “~1 ΔE00 是逐图项”用的是 fit3（6.34→5.11）；v1 val 是 8.103→5.114（−2.99），“~1”不适用于 v1 val | 表格/正文标明 exploratory fit3；补一行 v1 val 的 2.99，或把结论限定为“all 23 的 ~1.15” |
| F7b | low | `VIVID-BASE-FIT.md:205` | 仍指向旧的 `per_image.csv` 取 `sat_scale`；该文件已在 §14 标 deprecated，split 后应指 `per_image_tuned.csv` | 改引用 `per_image_tuned.csv`（或明确“旧文件仅 t101 兼容保留”） |

这些都不改变“单一全局基座解释不了 23 张”的主结论，也不改变任何数据；修完即可发布。

## 1. 复审方法与证据等级

- 只读检查；没有重跑 t100 的拟合，没有改 `params*.json` / `per_image.json`（mtime 仍 22:49）。
- 复现抽样：用 `analysis/vivid-base/cache/*.npz` + `params.json`（v1）重算 P3275818、P1010047：
  - P3275818 `B0=4.338076`、`fit1=10.527445`；
  - P1010047 `B0=4.799304`、`fit1=5.036209`；
  - 与 `per_image_fit1.csv` / 原报告一致（差 <1e-6）。→ 数据未因 t104/t105 改动。
- 文件/产物：`inputs.json` 20,768 B；`per_image_fit1.csv` 2,043 B；`per_image_fit3.csv`、`per_image_tuned.csv`、`split_summary.json` 581 B。
- 证据等级：本复审的“已关闭/未关闭”是对文档与产物的静态核对；数值本身来自 t100/t101 的离线产物，不是真机证据。真机行为仍未验证。

## 2. B1：目标口径（captain 裁决 vs 任务原文）

**任务原文**（t106）：若报告仍把 23 张目标写成“相机 JPEG”，直接 FAIL；应明确改成“OM Workspace 导出基座”。

**报告现状**：
- `VIVID-BASE-FIT.md:1` 标题：“相机 Vivid 基座第一版（E-M10 II，目标：OM Workspace Vivid 导出）”。
- `:10–12` 来源注：“26/26 全部带 `Software=OM Workspace 2.5W`……**按用户口径，官方软件导出视同机内 JPEG**——它们就是本项目的**相机 Vivid 目标**。”
- `:68–70` 异常一同样写明来源是 OM Workspace，按用户规则视同机内 JPEG，仍以“相机 Vivid”为目标。
- `:94` 证据表把 A 行标成“相机 Vivid（OM Workspace 导出，按用户规则视同机内）”。
- `:356` Q1 明确“不声称与机内引擎逐字节一致；若要证明，仍需相机 JPG”。

**裁决**：captain m03545 明确“B1 不再是 blocking：按用户规则，OM Workspace 导出视同机内 JPEG；报告保留来源说明即可，23 张仍是相机 Vivid 目标”。按这一最新口径，**B1 通过**：报告没有把软件导出伪装成“未说明来源的相机 JPEG”，并且保留了来源注与“不证明逐字节一致”的边界。

**必须记录的冲突**：如果只看 t106 任务原文（“不得再叫相机 JPEG”），同一段文字仍会被判 FAIL。本复审采用 captain 的覆盖裁决；若用户之后撤回“视同机内”的口径，B1 会立即重新变成 blocking，报告需要整体改名为“OM Workspace Vivid 导出基座”。这不是文字游戏，而是目标定义问题，建议在最终发布时把“用户规则”四个字保留在标题下方。

## 3. B2：6.02 的 in-sample/partial 标注与真留出

`VIVID-BASE-REPRO.md` 已把 t102 的核心问题修掉：

- `:12`：“同一组上‘我的基座 6.02’是 **in-sample/partial**——t100 的 val 5 张里有 4 张（P3275733/P3275818/P4055311/P6261160）在我的 18 张训练集内，只有 P3275817 是我的留出；因此 **6.02 不能与 8.10 相减**。”
- `:79` 表内 `6.02（⚠️ in-sample/partial）`。
- `:83–85`：明确“不要横向相减”；`mine` 的 train 6.33 也不是同一训练集；真留出只有 §5 的 5 张。
- `:92`：两组 val 交集只有 P3275817，6.02 vs 8.10 不是同一组分数。
- `:105`：`mine` 行同样 in-sample/partial，只有 `all 6.42` 与三个 checkpoint 可比。
- `:132–133`：真留出 5 张 **mean 7.55 / p90 12.51 / max 10.91**；并解释 p90 是“逐图 p90 的均值”（20.36/9.48/11.50/13.02/8.19），不是 pooled。
- `:157–159`：qual 7.51 也标 in-sample（2/3 在训练集内），不能当留出。

**判定：B2 已关闭**。6.02 不再被当作独立留出成绩；真留出数字单独给出，且没有与 8.10 相减。唯一的残余是 §13.2 的 `max` 标签（F9），不影响 B2 的结论。

## 4. F3：§13.2 留出成员

`VIVID-BASE-FIT.md:443–448`：

- 表行已改为“本报告 §4（v1，val 组）| P3275733、P3275817、P3275818、P4055311、P6261160 | **8.11** | 14.95 | 19.37（P3275733）”。
- 下一行“t101（真 holdout 组）| P1012779、P2133148、P3215624、P3275817、P6261169 | **7.55** | 12.51 | 10.91”。
- `:447–448` 明确“此前误写成 P1014336/PB045220/P3275733……已删除”。

**判定：F3 已关闭**。两组 5 张的成员、交集 P3275817、真 holdout 7.55 均与 `per_image_fit1.csv`/t101 原文一致。

## 5. F4：§5.3 的 ΔC bullet 仍是 fit3（未关闭）

- `:191` 表已改为 **v1**：留出 ΔC **−17.10**、训练 −2.06、定性 −3.15、全部 −5.47。
- 但 `:203–206` 紧接着仍写：
  > “**留出集的 ΔC\* = −8.11**：不是整体欠饱和，而是被 3 张图主导（P3275818 −16.43、P6261160 −10.24、P3275817 −8.08）……（`per_image.csv` 的 `sat_scale` 列）。”

  这是 **fit3** 的数字；v1 的实际值是：
  - 留出 ΔC **−17.102**；
  - P3275818 **−31.084**、P6261160 **−20.784**、P3275817 **−13.770**、P4055311 **−16.826**；
  - 来源：`analysis/vivid-base/per_image_fit1.csv` 与 `split_summary.json`。

**判定：F4 未关闭**。t104 的 change log（`:486`）称“F4：§5.3 ΔC 已改为 v1 −17.10”，但只改了表，没有改表下 bullet；读者会同时看到两个互相矛盾的“留出 ΔC”。严重度 **medium**：不影响主结论（表是对的），但属于“报告自我矛盾”，发布前必须修。

最小修法：把 `:203–206` 整段替换成 v1 数字，并把 `per_image.csv` 改成 `per_image_fit1.csv`（`sat_scale` 若要保留，指 `per_image_tuned.csv`）。

## 6. F5：JPG sha256

`analysis/vivid-base/inputs.json`：

- `rows` 26 条；26 条全部有 `jpg_sha256`，26 个唯一值；`summary.jpg_sha_recorded=26`、`summary.scene_jpg_sha_unique=23`（23 张场景 + 3 张色卡，场景 23 个唯一；与 `n_scene=23` 一致）。
- 其他摘要：`root_same_bytes=26`、`same_file_id=26`、`all_have_orf=true`、`software_set=["OM Workspace 2.5W"]`、`dto_zero=7`、`portrait=7`。
- `jpg_sha256` 字段在 26 行都存在，不是只写摘要。

**判定：F5 已关闭**。

## 7. F6/F7/F8：中性、split、p90

**F6（中性）**：`VIVID-BASE-FIT.md:245–247` 的 v1 中性表为 **5.79 / +0.78**（22 张），并注明 fit3 的 6.90/+1.12 只作 exploratory。与 `split_summary.json` 的 `neutral_v1.de=5.79`、`dL=0.784` 一致。**已关闭**。

**F7（per_image 分组）**：
- `per_image_fit1.csv` / `per_image_fit3.csv` / `per_image_tuned.csv` 均 23 行，split 计数 **15/5/3**；`split_summary.json` 的 `train/val/qual/all` 与之一致。
- 旧 `per_image.csv` 保留，`VIVID-BASE-FIT.md:429–430` 与 §14（`:490`）标为 deprecated / 仅 t101 兼容。
- 小 nit（F7b）：`:205` 仍说“`per_image.csv` 的 `sat_scale` 列”，虽然旧文件确实有该列，但 split 后应指 `per_image_tuned.csv`；否则读者会继续用混合 fit1/fit3/tuned 的旧表。

**F8（p90 口径）**：`VIVID-BASE-REPRO.md:133` 明确 p90 = 逐图 p90 再平均（20.36/9.48/11.50/13.02/8.19），不是 pooled；`VIVID-BASE-FIT.md:443` 的 14.95 也正是这 5 个 p90 的均值（74.729/5）。**已关闭**。

## 8. F9：§13.2 的 `max` 是 max p90，不是 max mean

`VIVID-BASE-FIT.md:441–443` 表头为 `mean ΔE00 | p90 | max`，行填 `8.11 | 14.95 | 19.37（P3275733）`。

- 19.37 是 P3275733 的 **p90**（`per_image_fit1.csv: de_fit_p90=19.368`），不是它的 mean（mean 7.777）。
- 5 张 val 的 **max mean** 是 P3275818 **10.527**（不是 P3275733）。
- 14.95 = 5 张 p90 的均值（74.729/5），正确。
- 因此 `max` 列现在实际上是“max p90”，表头/失败图会误导读者以为 19.37 是最大平均色差。

**判定：新发现 F9，low**。最小修法：表头改 `max p90`，或把 19.37 改成 10.53 并改失败图为 P3275818；二选一，不能既叫 max 又填 p90。

## 9. F10：§5.2 仍用 fit3 推“~1 ΔE 逐图项”

`VIVID-BASE-FIT.md:211–220` 的 §5.2 表：

| 分档 | fit3 | 逐图微调 | 提升 |
|---|---:|---:|---:|
| 训练 15 | 6.53 | 5.42 | −1.11 |
| 留出 5 | 6.34 | 5.11 | −1.23 |
| 定性 3 | 7.12 | 6.80 | −0.32 |
| 全部 23 | 6.56 | 5.53 | −1.03 |

正文结论：“**~1 ΔE00 是逐图项**”。

这正是 t102 要求区分的“fit3 exploratory”口径，而不是 v1：
- v1 val 是 **8.103 → 5.114（−2.99）**，不是 −1.23；
- v1 all 是 **6.681 → 5.530（−1.15）**，“~1”只在 all 行成立；
- v1 train 是 **6.132 → 5.416（−0.72）**。

如果报告以 v1 为审计基线（§5.3/§6 都这么说），§5.2 的“~1”结论至少应限定为“all 23 口径”，并补 v1 val 的 2.99；否则读者会低估 val 的逐图差异，进而高估全局基座的可迁移性。

**判定：新发现 F10，low/medium（非 blocking）**。最小修法：在表题/正文写明“fit3 exploratory”；补一句“v1 val 的逐图项约 3.0”。

## 10. 可复现性与数据一致性

本轮只读重算（未写任何产品文件）：

```text
P3275818  B0 4.338076  fit1 10.527445
P1010047  B0 4.799304  fit1 5.036209
```

与 `per_image_fit1.csv` 对应行一致；`params.json`、`per_image.json` 的 mtime 仍为 22:49，确认 t104/t105 未改数据。`inputs.json` 的 26 个 JPG sha 与 `summary.jpg_sha_recorded=26` 一致；split CSV 的 15/5/3 与 `split_summary.json` 一致。

## 11. 发现汇总与最小修法

| 编号 | 严重度 | 位置 | 结论 | 最小修法 |
|---|---|---|---|---|
| B1 | closed（按 m03545） | FIT:1,10–12,68–70,356 | 来源注 + 用户规则；不再 blocking | 无需改；发布时保留“用户规则”注 |
| B2 | closed | REPRO:12,79,83–85,92,105,132–133,157–159 | 6.02 标 in-sample/partial；真留出 7.55/12.51/10.91 | 无需改 |
| F3 | closed | FIT:443–448 | 真 holdout 成员已更正 | 无需改 |
| F4 | **medium（未关闭）** | FIT:203–206 | bullet 仍是 fit3 的 −8.11/−16.43/−10.24/−8.08；v1 是 −17.10/−31.08/−20.78/−13.77 | 替换为 v1 数字，引用 `per_image_fit1.csv` |
| F5 | closed | inputs.json | 26 行全部有 jpg_sha256，26 唯一 | 无需改 |
| F6 | closed | FIT:245–247 | 中性 v1 5.79/+0.78 | 无需改 |
| F7 | closed + nit | FIT:429–430,490；per_image_*.csv | 15/5/3 分组正确；旧 per_image.csv 已标 deprecated | F7b：`:205` 改指 `per_image_tuned.csv` |
| F8 | closed | REPRO:133 | p90 = 逐图 p90 均值，已说明 | 无需改 |
| F9 | low（新） | FIT:441–443 | `max` 填的是 max p90 19.37，不是 max mean 10.53 | 改表头或改数值 |
| F10 | low/medium（新） | FIT:211–220 | “~1 ΔE 逐图项”用 fit3；v1 val 是 2.99 | 标明 exploratory，补 v1 val |

**Verdict：PASS_WITH_FINDINGS**。没有 blocking：B1 在用户规则下通过，B2/F3/F5/F6/F7/F8 的实质问题已修；F4 是报告内自相矛盾（表对、bullet 旧），F9/F10 是标签/口径问题，均不影响数据与主结论。发布前修完 F4/F9/F10/F7b 即可。

## 12. 边界

- 本轮没有重跑拟合，没有改 t100/t101 的任何产物；只读复核了两个样本的数值。
- 没有真机证据；所有 ΔE00 仍是离线像素域。B1 的“视同机内 JPEG”是用户口径，不是引擎级证明。
- 没有写卡、没有刷机、没有推送；唯一新增文件是本审计。
- 证据等级：文档/产物核对=静态已证；两个样本重算=离线可复现；真机=未证。

## 13. 复审后状态（2026-11-24）

t107 已关闭本审计的残余项，`docs/color/VIVID-BASE-FIT.md` 更新到 506 行：

- **F4 closed**：§5.3 已改为 v1 的 ΔC* −17.10（P3275818 −31.08、P6261160 −20.78、P4055311 −16.83、P3275817 −13.77），fit3 只作 exploratory。
- **F9 closed**：§13.2 `max` 改为 10.53（P3275818）；19.37 改标“单图 p90 最大（P3275733）”。
- **F10 closed**：§5.2 分开写 v1 的 −2.99 合计与 fit3→tuned 的 −1.23 逐图项，不再把基座差记到逐图项。
- **F7b closed**：§5.3 引用改为 `per_image_fit1.csv`；`per_image.csv` 只在 §14 作为旧名出现。
- t107 验收：合并断言 16/16 PASS；数字与 `per_image_fit1.csv`、`split_summary.json` 一致；未重跑拟合、未改 `analysis/vivid-base/**`。
- 本审计的 §11 表是 t106 当时的快照；以本节和 `VIVID-BASE-FIT.md §14` 为最新状态。
