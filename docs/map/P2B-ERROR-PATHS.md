# P2B 门 B 剩余 4 条错误路径收口

日期：2026-11-22
任务：t22（P2B）。范围：只做门 B 剩余 4 条 `boot.seg_load_fail_print`、`menu_ui.menu_event_root`、`usb_ptp.ptp_error`、`half_press.af_fail`；每条二选一：①补成 `static_proven`（handling 必须 ∈ `returns_error_code|retry_then_callback|fallback|dead_loop`，过 `_verify_paths`）；②写清“不可静态定”的证据与缺什么。`report_only`/`unverified` 不算通过。

只读静态分析：未刷机、未构建、未推送；未改固件、未改 t6–t10 产物。

## 0. 结论

**4 条全部按 ② 收口：0 条升为 `static_proven`。门 B 维持 10/14、7/10 用例。**

| 条目 | 处理 | 结论 |
| --- | --- | --- |
| `boot.seg_load_fail_print` | ② | 静态已确定，但处理是 **fail-open（只打印后继续）**，handling=`report_only`，不在门 B 允许集合 → 不能算通过 |
| `menu_ui.menu_event_root` | ② | 任务创建/启动失败分支只打印（`Error. TaskCreateFail!.` / `!!ChangePriority Not Success!!`），无错误码返回 → 不能算通过；菜单事件入口本身仍未静态闭合 |
| `usb_ptp.ptp_error` | ② | PTP 任务创建调用**返回值完全不检查**（无 `cmp`/分支），静态上没有错误路径可取证 |
| `half_press.af_fail` | ② | S1 注册与 AE 初始化调用都不检查返回值；S1→AE/AF 因果链与 AF 失败回调未定位 → root 仍未定 |

因此 `coverage_scope.json` 未改（按任务要求“仅对真正证明的条目改 scope”），只新增本文件。重跑 `map_coverage.py` 仍为 10/14 proven、7/10 用例、verdict FAIL。

## 1. boot.seg_load_fail_print（fail-open，report_only）

静态事实（已逐字节复核，镜像 `analysis/00_0100_40300020.decoded.bin`，基址 0x60021020）：

```text
60042182  DD 0E 1A 03 00 F0 14   call 0x60073B90        ; 段装载
60042189  81                     mov d0,d1
6004218A  1D                     exthu d1
6004218B  A5 00                  cmp 0x0,d1
6004218D  C8 23                  beq 0x600421B0         ; 成功→合并点
6004218F  FC DC C8 2A 04 60      mov 0x60042ac8,a0      ; "UserSub_FlashReadErr:"
60042196  DD AA 11 FE FF A0 28   call 0x60023340         ; 打印
6004219D  FC DC DE 2A 04 60      mov 0x60042ade,a0      ; "LoadNo:"
600421A9  DD 97 11 FE FF A0 28   call 0x60023340         ; 打印
600421B0  FC A4 3C 80 C1 A1      mov (0xa1c1803c),d0    ; 失败也落到这里
600421B6  A0 06                  cmp 0x6,d0
...
```

- 失败分支**没有** `ret`、没有错误码上传、没有重试/备用段/清屏，打印后直接落到 0x600421B0 与成功路径汇合继续执行。
- 因此它是“静态可判定，但 handling 不在门 B 允许集合”：`report_only` 不是 `returns_error_code/retry_then_callback/fallback/dead_loop` 之一。
- 缺什么：要让它成为门 B 条目，必须有更高层调用方把该失败转成错误码/重试/回退；当前静态链上不存在。**保持 report_only，不强行升格。**

## 2. menu_ui.menu_event_root（失败只打印，入口仍未闭合）

静态事实（GUI_TASK 创建与启动）：

```text
6092D86C  DD 93 5F D8 FF F0 24   call 0x606B37FF         ; 创建 GUI_TASK
6092D873  A0 00                  cmp 0x0,d0
6092D875  C8 17                  beq 0x6092D88C         ; d0==0 → 成功分支
6092D877  00                     clr d0
6092D878  62                     mov d0,(a2)
6092D879  3C                     mov SP,a0
6092D87A  20 08                  add 0x8,a0
6092D87C  80 01                  mov 0x1,d0
6092D87E  60                     mov d0,(a0)
6092D87F  FC DD 45 37 BC 60      mov 0x60bc3745,a1      ; "Error. TaskCreateFail!."
6092D885  CD 7C F4 30 0C         call 0x6092CD01         ; 打印/记录（无错误码返回）
6092D88A  CA 05                  bra 0x6092D88F
6092D88C  58 04                  mov (4,SP),d0          ; 成功：取任务 id
6092D88E  62                     mov d0,(a2)
6092D88F  98                     mov a2,a0
6092D890  DF 30 24               ret [a2,a3],0x24       ; 返回结构体，无错误码
```

启动失败同样只打印：

```text
6092D8B7  DD 4C 6B D8 FF C0 1C   call 0x606B4403         ; 启动/改优先级
6092D8BE  A0 00                  cmp 0x0,d0
6092D8C0  C8 13                  beq 0x6092D8D3         ; 成功→ret
6092D8C2  3C                     mov SP,a0
6092D8C3  20 0C                  add 0xc,a0
6092D8C5  80 01                  mov 0x1,d0
6092D8C7  60                     mov d0,(a0)
6092D8C8  FC DD 82 37 BC 60      mov 0x60bc3782,a1      ; "!!ChangePriority Not Success!!"
6092D8CE  CD 33 F4 30 0C         call 0x6092CD01         ; 打印后返回
6092D8D3  DF A0 18               ret [d2,a2],0x18
```

- 0x6092CD01 是“按条件打印”的 helper（`call 0x6092CE06; cmp 0,d0; beq ret; call 0x6092CEB1`），只记录不返回错误码。
- 因此任务创建/启动失败 = **report_only**，不满足门 B handling；同时菜单事件入口（t8 模拟链 0x60180655→0x602C90ED→0x602E2EB2→0x6092B10F）仍无静态等价物，`menu_event_root` 保持 `unverified`。
- 缺什么：菜单事件分发处的“无效槽位/无菜单”失败分支，或 MENU 键→状态机消息的静态闭合；二者都未定位。

## 3. usb_ptp.ptp_error（任务创建返回值未检查）

静态事实（PTP 任务创建，两个创建点均无返回检查）：

```text
6018DECD  FC DC 8E DA 1A 60      mov 0x601ada8e,a0      ; "TSK_PTPCOM" 类名
6018DED3  DD 44 DF ED FF 80 08   call 0x6006BE17         ; 创建任务
6018DEDA  DD 8A A4 CC 00 00 04   call 0x60E58364         ; 直接继续，无 cmp/分支

6018DEEF  FC DC 99 DA 1A 60      mov 0x601ada99,a0      ; "TSK_PTPACY"
6018DEF5  DD 22 DF ED FF 80 08   call 0x6006BE17         ; 创建任务
6018DEFC  DD 1C 71 CC 00 00 04   call 0x60E55018         ; 直接继续，无 cmp/分支
```

- 调用后第一条指令就是下一个初始化调用：**没有任何 `cmp d0`/`bne`/`beq`**，任务创建失败不会被检查，也不会转成错误码/重试/回退。
- PTP 文件 API 入口（0x60E5FA6B 等）静态已证，但 USB 主机事件→PTP 命令→文件 API 的端到端链未闭合；om-emu 无 USB/PTP 设备模型（t7）。
- 缺什么：PTP 命令处理器的错误返回点（需要先闭合 PTP 命令分发入口），以及任务创建失败的消费者。**保持 unverified。**

## 4. half_press.af_fail（S1→AE/AF 因果链未闭合）

静态事实：

```text
60E19DB5  DD 16 E0 21 FF F0 28   call 0x60037DCB         ; 注册准备
60E19DBC  FC DC CA 00 F3 60      mov 0x60f300ca,a0      ; "SERV_S1"
60E19DC2  DD 55 20 25 FF 80 08   call 0x6006BE17         ; 注册服务
60E19DC9  FC AC EA 0F 04 60      movhu (0x60040fea),d0   ; 直接继续，无返回检查
```

```text
605978B7  DD FB 47 FF FF 00 04   call 0x6058C0B2         ; AE 初始化
605978BE  DD 5F 25 01 00 00 00   call 0x605A9E1D         ; 直接继续，无 cmp/分支

6058C0B2  FC DC 40 1D 8A 61      mov 0x618a1d40,a0
6058C0B8  00                     clr d0
6058C0B9  85 40                  mov 0x40,d1
6058C0BB  DD DC 5C A7 E6 A0 08   call 0x47001D97         ; 写表（外部目标）
...
6058C0E2  00                     clr d0
6058C0E3  DF 00 04               ret []                  ; 恒返回 0，无失败分支
```

- S1 服务注册与 AE 初始化调用后都**没有检查返回值**；AE 初始化函数本身恒返回 0，无失败分支。
- S1→AF/AE 的因果链、AF 失败回调仍未定位；index `root_status` 仍是“root 未定”（0x6017E21E UI_IN、0x60E19DBC SERV_S1、0x6058C0B2 AE 初始化只是静态定位点，不是闭合的失败路径）。
- 缺什么：AF 失败回调/超时分支的静态入口（或真机遮挡对焦的证据）。**保持 unverified。**

## 5. 门 B 现状与机检

重跑（未改 scope）：

```bash
python tools/map_coverage.py
python tools/map_coverage.py --gate
```

输出：

```text
use cases 0/10; decision 2/2398; indirect reachable 109/9079 (whole 437/35932); struct strict 64/147; error paths 10/14 proven
GATE_B_FAIL boot.seg_load_fail_print: handling=report_only not in [...]
GATE_B_FAIL menu_ui.menu_event_root: status=unverified; ...
GATE_B_FAIL usb_ptp.ptp_error: status=unverified; ...
GATE_B_FAIL half_press.af_fail: status=unverified; ...
VERDICT FAIL (A=False B=False C=True)
```

- 门 B 仍 **10/14 proven、7/10 用例**；4 条失败项与 P2 首轮一致，全部是“静态不可定/处理不合规”，不是机检字节错误。
- `coverage_scope.json` 未改：`static_proven` 仍 11（含 10 条 required 中 10 条 proven），4 条状态/理由保持原样。

## 6. 改动文件

- 新增 `docs/map/P2B-ERROR-PATHS.md`（本文件）。
- `docs/map/coverage-report.json` / `.md`：`map_coverage.py` 重跑生成（数字不变：10/14、2/2398、strict 64/147）。
- 未改 `docs/map/coverage_scope.json`、未改固件、未改 t6–t10 产物。
