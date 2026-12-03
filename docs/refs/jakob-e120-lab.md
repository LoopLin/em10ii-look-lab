# Jakob-zett/olympus-film-recipes-lab（同机型 1.4 先例）

- 仓库：<https://github.com/Jakob-zett/olympus-film-recipes-lab>（`e120_lab/`）
- 许可：未声明单一大许可证的混合仓库；我们只参考文档结论与结构，不复制其代码或配方文件。
- 参考了什么：
  - `COLOR-AXES.md`：12 个 28B record 的字段拆解（native builder `0x604B93D8` 处理 `+12/+14/+16` 的 H/S/L，写 `+18/+20/+22`）；
  - record 0/1 与相邻表 owner 的超长 LUT transfer 重叠、record 11 几何全 0、12 个色名不可直接搬到 E120；
  - `FILM-RECIPES.md`：Grainy Film 宿主 / Muted 降级宿主、recipe 字段、"同一时刻只开一个"的产品形态；
  - `RIGHTS-AND-PROVENANCE.md`：明确"源码哈希不构成再分发许可"，与我们"不发 LUT/照片/BIN"的边界一致。
- 我们**没有**拿的：没有复制它的代码、配方 JSON、art 数据或 LUT；没有照搬它的 18 色名。
- 结论差异（重要）：它写"相机上还没测过"；我们在真机上把 12 色表、矩阵、tone 都测了，结论写在 `docs/map/MAP-COLOR.md`。
- 证据等级：静态（文档）+ 我们的真机复核。
