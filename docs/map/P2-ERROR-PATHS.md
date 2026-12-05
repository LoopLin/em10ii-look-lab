# P2 门 B：静态错误路径补证（mount_fs / still_write / playback）

日期：2026-11-22
范围：只读静态分析，不刷机、不构建、不推送。本文件记录 P2 首轮为门 B 补的三条**静态**错误路径（candidates → 逐字节反汇编 → `tools/map_coverage.py::_verify_paths` 机检），以及仍未证的条目。
写入位置：`docs/map/coverage_scope.json` 的 `error_paths`（三条 `status: static_proven`），并更新 `docs/map/use-cases/{mount_fs,still_write,playback}.json` 的 `unknowns`/`evidence`。

## 0. 结论

- 新增 **3 条 `static_proven`**：`mount_fs.mount_fail_path`、`still_write.close_fail_path`、`playback.albm_init_fail_path`，handling 均为 `returns_error_code`。
- 门 B 机检：`error paths 10/14 proven`（原 7/14）；有已证错误路径的用例由 4/10 升到 **7/10**（新增 mount_fs、still_write、playback）。
- 门 B 仍未通过：`boot.seg_load_fail_print` 是 `report_only`；`menu_ui.menu_event_root`、`usb_ptp.ptp_error`、`half_press.af_fail` 仍 `unverified`。门 A 仍 0/10，整体 verdict 仍 FAIL。
- 所有结论均为静态证据 + 机检重解，**没有**把 t6/t7 的模拟命中当作 `static_proven`。

## 1. 口径

一条错误路径要算 `static_proven`，必须同时满足：

1. 触发条件能从反汇编读出（哪个 `cmp`/`bne`、哪个调用返回值）；
2. 失败后的处理可判定，且落在 `error_path_gate.allowed_handling`（`returns_error_code` / `retry_then_callback` / `fallback` / `dead_loop`）；
3. 每个 step 的 `pc` 处字节、助记符、操作数、分支目标与镜像逐字节一致；
4. `tools/map_coverage.py --gate` 的 `_verify_paths` 重解全部通过（`verified=true`），且 `report_only` / `unverified` 不计。

## 2. 候选与取舍

| 候选 | 入口/分支 | 失败处理 | 判定 |
| --- | --- | --- | --- |
| fileif_mount 挂载请求失败 | `0x60565398 cmp 0,d0` → `0x6056539A bne 0x605653A8` | d0=0x9417 → `0x6056480E` 记录 fileif.c:0x46D → `0x60564824 mov 0xFF` → ret | **采用**（mount_fs） |
| fclose 关闭/落盘请求失败 | `0x60564876 cmp 0,d0` → `0x60564878 bne 0x60564886` | d0=0x9417 → 记录 fileif.c:0x4AD → `0x605648AA mov 0xFF` → ret | **采用**（still_write，写链关闭层） |
| fwrite 写请求失败 | `0x60564906 cmp 0,d0` → `0x60564908 bne 0x60564916` | d0=0x9417 → 记录 fileif.c:0x4DD → `0x60564933 call 0x60572686`（保存错误码到 0x618A19E0，`retf`）→ `0x6056493A clr d0` → ret 0 | **不采用**：失败分支最终 `clr d0`，返回值是 0；若 `0x60572686` 不返回则是致命记录，不是可判定的错误码返回 |
| play_file 回放初始化/单帧失败 | `0x60580272 cmp 0,d2` → `0x60580274 bne 0x60580283` | 打印 `[ALBM][INIT]error end`（0x6063153E）→ 状态置 2（0x615E05EC）→ `0x6058029B mov d2,d0` → ret | **采用**（playback） |
| play_file 短读失败（备份） | `0x6058016D cmp 0x442D0,d0` → `0x60580173 beq`，否则 `0x60580180 mov 0xFF,d2` | d2=0xFF → 关闭 → `0x6058029C ret` | 备份证据，未单独建路径 |

取舍理由：门 B 要的是“失败后调用方能拿到错误码/重试/回退/死循环”。fwrite 层的纯写失败走的是致命记录（`0x60572686` 后 `clr d0`），语义模糊；同一写链的关闭/落盘点明确返回 `0xFF`，因此 still_write 取关闭层。playback 取 `0x605814FB`（单帧回放/ALBM 初始化）失败分支，而不是尚未定位的解码器内部。

## 3. 三条新路径的静态证据

### 3.1 mount_fs.mount_fail_path

- 触发：`fileif_mount`（0x60565346）发出挂载请求（ID `0x2000B`，经 `0x6006D2DA`），`0x60565397 exthu d0` 后 `0x60565398 cmp 0x0,d0`，非 0 即失败。
- 失败链：`0x6056539A bne 0x605653A8` → `0x605653A9 call 0x600234BA`（释放请求块）→ `0x605653B0 mov 0x9417,d0`（错误码）→ `0x605653B6 call 0x6056480E`（记录 `fileif.c:0x46D`，并调 `0x60572686` 把错误码存到 `0x618A19E0`）→ `0x60564824 mov 0xFF,d0` → `0x60564826 ret`。
- handling：`returns_error_code`（返回 0xFF）；函数内无重试、无备用卡切换。
- 注意：`0x60572686` 是错误记录 helper（`mov d0,(0x618A19E0); retf`），若其不返回则该路径退化为致命错误；静态上按“记录后返回 0xFF”取证，真机需确认该分支的实际返回。

### 3.2 still_write.close_fail_path

- 触发：写链的关闭请求（ID `0x10002`，经 `0x6006D2DA`），`0x60564875 exthu d0` 后 `0x60564876 cmp 0,d0`，非 0 即失败。
- 失败链：`0x60564878 bne 0x60564886` → `0x60564887 call 0x600234BA` → `0x6056488E mov 0x9417,d0` → `0x6056489A mov 0x6062B1E8`（"fileif.c"）→ `0x6056489A mov 0x4AD,d1` → `0x6056489D call 0x60569E38`（记录）→ `0x605648A3 call 0x60572686` → `0x605648AA mov 0xFF,d0` → `0x605648AC ret`。
- handling：`returns_error_code`（0xFF）。调用方据此判定写卡失败；卡满/写保护在该层都表现为关闭请求非 0。
- 边界：纯 `fwrite` 失败（§2）是致命记录且返回 0，不能当作“写失败已返回错误码”；本路径只证关闭/落盘点。

### 3.3 playback.albm_init_fail_path

- 触发：`play_file`（0x6057FF6E）先调 `0x605814FB`（单帧回放/ALBM 初始化），返回值存入 d2；随后 `0x6058012B bne 0x60580130` 或 `0x6058012D jmp 0x60580271` 汇合到 `0x60580271 exthu d2` / `0x60580272 cmp 0,d2`。
- 失败链：`0x60580274 bne 0x60580283` → `0x60580283 mov 0x6063153E,a0`（`[ALBM][INIT]error end\n`）→ `0x60580293 mov 0x2,d0` / `0x60580295 movbu d0,(0x615E05EC)`（GUI 状态 2）→ `0x6058029B mov d2,d0` → `0x6058029C ret`（把错误码返回）。
- 成功对照：字符串 `0x6063152D` = `[ALBM][INIT]end\n`；`d2==0` 时不进错误分支。
- 边界：这条证的是 ALBM 初始化/单帧调用失败的返回与状态迁移；解码器本体（0x605814FB 内部）尚未展开，需 P2 后续补。

## 4. 机检结果

命令：

```bash
python tools/map_coverage.py --gate
```

输出（2026-11-22 22:47）：

```text
use cases 0/10; decision 2/2387; indirect reachable 109/9054 (whole 437/35932); struct strict 52/147; error paths 10/14 proven
simulated (informational): dynamic sites 837, edges 1,338, targets 802; simulated cards 5, real cards 3
GATE_B_FAIL boot.seg_load_fail_print: handling=report_only not in [...]
GATE_B_FAIL menu_ui.menu_event_root: status=unverified; ...
GATE_B_FAIL usb_ptp.ptp_error: status=unverified; ...
GATE_B_FAIL half_press.af_fail: status=unverified; ...
VERDICT FAIL (A=False B=False C=True)
```

- 三条新路径均未出现在 `GATE_B_FAIL` 中，即 `_verify_paths` 对每个 step 的字节/助记符/操作数/分支目标全部重解通过，`data_checks` 两个字符串（`fileif.c`、`[ALBM][INIT]error end`）匹配。
- 失败清单从 7 条降到 4 条：`boot.seg_load_fail_print`（report_only）、`menu_ui.menu_event_root`、`usb_ptp.ptp_error`、`half_press.af_fail`。

## 5. 仍未证 / 下一步

| 条目 | 现状 | 下一步 |
| --- | --- | --- |
| `menu_ui.menu_event_root` | 菜单事件入口仅模拟定位（0x60180655→0x602C90ED→0x602E2EB2→0x6092B10F），错误路径未证 | 静态反查菜单事件错误返回；真机拔卡弹菜单 |
| `usb_ptp.ptp_error` | 无 USB/PTP 设备模型；PTP 文件入口静态已证，端到端未证 | 静态读 PTP 命令错误码返回；真机连 PC 断链 |
| `half_press.af_fail` | AE/AF 入口未定（0x5056B092 未执行，录制/对焦链未展开） | 反查 AF 失败回调；真机遮挡对焦 |
| `boot.seg_load_fail_print` | 失败只打印（fail-open），handling=report_only | 保持 report_only，不强行升格 |
| playback 解码器本体 | 只到 ALBM 初始化/单帧调用（0x605814FB）失败 | P2 后续进 0x605814FB 找解码失败返回 |
| still_write 纯 fwrite | 致命记录 + `clr d0`，无可判定返回 | 真机写保护/卡满验证 fwrite 层行为 |

## 6. 复现与改动文件

```bash
cd /g/em10fw
python tools/map_coverage.py           # 生成 coverage-report.json/.md（10/14）
python tools/map_coverage.py --gate    # 退出码 1，打印 4 条 GATE_B_FAIL
```

改动：

- `docs/map/coverage_scope.json`：三条 `error_paths` 由 `unverified` 换为 `static_proven`（`static_proven` 8→11）。
- `docs/map/use-cases/mount_fs.json`、`still_write.json`、`playback.json`：追加“静态”证据，更新对应 unknown（revision+1）。
- `docs/map/coverage-report.json` / `.md`：`map_coverage.py` 运行时重新生成（10/14）。
- 本文件。
