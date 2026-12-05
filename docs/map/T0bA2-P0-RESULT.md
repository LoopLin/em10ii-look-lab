# T0bA2-P0 真机结果（2026-11-23 22:35）

> 结论：**P0 未通过，但不是重启失败，而是挂载钩点没有执行。**
> APP1 轻钩执行了（`G=1`），挂载读卡没有发生（记录仍是模板 `F=. H=. C=.`）。
> 相机正常，5 张全部可解码；没有写 tone/矩阵/色度。

## 1. 证据

- 卡：第 6 张，`E1209999.BIN` = P0 sha `72c6eb9c49715d954689c885aec7f285a1002353af13b339073bfb0310fde62a`；`E1200001.BIN` 仍原厂。
- 5 张 JPG/ORF：`PB230025..029`，时间 `22:34:55..22:35:13`，已复制到 `analysis/real-evidence-2026-11-23/p4r/`。
- 5 张 JPEG 全部 `Pillow.load()` 成功；APP1 长度均为 **41982 = 0xA3FE**。
- `UserComment`：
  - `PB230025`：8 个 NUL + 109 个空格（第一张没有 APP1 记录，和 T0 的“第一张空白”一致）。
  - `PB230026..029`：8 个 NUL + 20 个空格 + 模板
    `T0bA2 F=. H=. C=. X=........ L=. K=.. P=. S=.... G=1 E=.. U=.... R=000 A=0 N=0 T=0 M=0 Q=0 D=P4R`
- 关键判读：
  1. `D=P4R` 出现 → **APP1 轻钩确实执行**；
  2. `G=1` 出现 → APP1 阶段把模板拷进了 EXIF；
  3. `F/H/C/X/L/K/P/S/E/U` 全是模板占位符 → **挂载钩 `0x60EB8592` 没有写记录**；
  4. 没有 `E=` 错误码，也没有重启 → 不是 fileif 读失败，而是根本没走到挂载桩。
- 结论：**P0 没有测到读卡**。不能记成“读卡失败”，也不能记成“读卡成功”。

## 2. 根因

`0x60EB8592` 位于 `0x60EB8522` 的 `[firmup]` 挂载任务里，不是正常开机的卡挂载路径。

证据：

- `docs/analysis/sd-file-api.md:110-120`：`0x60EB8522` 是 `[firmup]` 主流程，`0x60EB8778` 是 `firmup file_mount`，字符串 `[firmup]Mount Err:` / `[firmup]mount_ok`。
- `docs/analysis/sd-file-api.md:348`：T4 升级流程 `firmup 0x60EB8522 → file_mount 0x60EB8778`，只在“开机 + 卡上 `DCOLYMP/E120????.BIN` 命名”时进入。
- 正常卡挂载是 `fileif_mount 0x60565346`，调用点 `0x6056A10B` / `0x6056BD34` 等（`docs/analysis/sd-file-api.md:240`）。
- P0 真机正好符合：APP1 轻钩跑、firmup 挂载钩不跑。

## 3. 下一步

**P0b（第 7 张卡，未构建）**：把只读记录钩从 `[firmup]` 路径移到正常挂载路径。

候选：

- A：钩 `0x6056A10B` 的 `call fileif_mount 0x60565346`（5 B call 改 5 B jmp；桩内按原帧 `[d2,d3,a2],16` 重发，成功后再读）；这是正常 `fileif_mount` 调用点，和 P0 的“先挂载、再读”语义一致。
- B：钩 `0x6056A0E8` 的某个 5 B 窗口（风险是入口有多条路径，需先确认帧）。
- C：`MountMediaObserver notify success` 回调（`0x60B946EF` 一带）；需要先找回调槽位，可能拖慢开机。

建议先 A；A 仍需 model/allow/五门/模拟，且要先证 `0x6056A10B` 在正常开机执行。P0b 只读、不写表；P0 的结构（96 B 记录、APP1 轻钩、零区布局）可复用。

## 4. 回滚

P0 只读，未写 tone/矩阵/色度；相机可继续用。若不想保留 P0，用工作卡或把卡根 `LOOKS*`、`SELECT.TXT` 移走即可；原厂 `E1200001.BIN` 未动。
