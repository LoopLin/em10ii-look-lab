# FENYKL loader：已上机验证（2026-11-30）

## 结论

E-M10 Mark II v1.4 的 fenykl loader 已安装并跑通。

- loader 包：`build/FENYKL_LOADER_REPRO.BIN`
- sha256：`0c42be0e6d151e2d28c5a377574ccd182e3de4178d6e5cd8229a2f4d43859b02`
- 与 `atx/fenykl` 上游 README 给定 sha 一致；两处 patch：
  - `0x6018D73A` 7 B hook
  - `0x6005E000` 537 B stub
- 上卡时用 `--skip-sim`（用户 2026-11-30 明确允许：上游字节一致包可跳过本地 `.sim.json` 硬门），仍过尺寸/容器/audit/回读。
- 卡上 `DCOLYMP/E1209999.BIN` 写的是 loader；相机 OK+电源更新后，正常开机。

## 验证证据

- 卡根放了 `FENYKL.TST`（32 B，sha `220d7b4b…`，FNL2 + `ret` 最小载荷）。
- 正常开机后 `J:\FENYKL.TST` **消失**；`E1209999.BIN` 已被更新流程移除；`E1200001.BIN` 仍是原厂 `ff9d3023…`。
- `FENYKL.TST` 的删除发生在 header 校验之前，所以“消失”证明 loader 已执行，不证明载荷业务逻辑。

## 当前卡

- `DCOLYMP/E1200001.BIN`：原厂 `ff9d3023…`
- 没有 `E1209999.BIN`
- 没有 `FENYKL.TST/BIN`；loader 每次开机 no-op

## 下一步

1. 真正的插件（Jakob 式 recipe）需要 MN10300 交叉工具链，本地当前没有 `mn10300-elf-gcc`/gcc/make/uv；上游也没有预编译 release。
2. 先决定是否安装工具链（约 3.5 GB、15 分钟；需要宿主编译器/WSL 或预编译工具链）。
3. 工具链就绪后，先构建 upstream `sdk/projects/main` 的最小插件，放 `C:\FENYKL.BIN`，正常开机确认 Fenykl 菜单/HUD；再仿 Jakob。
4. 不写 flash、不碰 EEPROM；payload 崩溃可拔卡/删文件恢复。

## 2026-12-01 exFAT 更正

- 同一 hello 插件、同一 loader、同一 `FENYKL.BIN`（sha `b780f1fd…`）放到 **exFAT 128GB** 卡根，正常开机后生成 `J:\FENYKL.LOG`：
  - `fenykl log boot: build e2df92a4, boot cause 0c`
  - `hello E-M10II: load base 60da5000, image size 8064, core 0`
  - `flushes 1, bytes 325, open fails 0, gate skipped 0`
  - `stack untouched 15664 of 16384`
- 结论：fenykl loader 的 `fileif_get_media_status & 0x4100 == 0x100` 不是“FAT 专属”，exFAT 卡也能通过；fileif 对**卡根单文件**的 open/read 支持 exFAT。
- 旧文档“exFAT 不支持 / 升级检测静默不启动”作废；但“所有 fileif 路径/LOOKS.BIN/P4TEST.BIN 都支持 exFAT”仍未证，不能外推。
