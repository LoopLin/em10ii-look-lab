# 决策面：10 条用例的可达集与 top-50 热点（Phase 2 P1）

> 生成：`python tools/decision_surface.py`（2026-11-22T23:54:57）｜schema `em10fw/decision-surface/1`｜证据等级：**静态可达（下界）**

## 1. 一句话结论

- 10 条用例的根地址共 **65 个**，落在 **54 个根函数**上；并集可达 **7,131 个函数**，其中 **2,398 个含 `calls (An)` / `jmp (An)`** —— 这就是决策面分母（与 `coverage-report.json` 的 `2,398` 一致）。
- 决策面里共有 **9,079 个间接站点**，其中确定/有界 **109**（1.2%），整表上近似 **208**；其余未解析（下界，不展开）。
- 单条用例最大决策面：**boot_segments**（2345 个函数 / 8851 站点）；最小：**full_press**（24 个函数）。
- 卡片覆盖分子仍为 **2/2,398**（`0x6046AAB6`, `0x60570DC0`），来自 `docs/map/map-cards`；本任务新增的用例卡函数清单**不进入**这个分子。
- **本表不提升任何门槛**：覆盖率分子（用例卡覆盖到的决策面函数）由卡片证据决定，这里只是把分母拆开、把 2,398 个函数和每条用例的可达集列出来。

## 2. 口径与为什么是下界

| 项 | 取值 | 说明 |
|---|---|---|
| 函数边界 | `docs/map/functions-index.json` | 76,624 条 (addr,size) |
| 直接边 | `.tmp/callgraph.json` 的 `funcs` | 402,895 条 callsite |
| 间接边 | `docs/map/indirect-calls.json` | 只展开 `deterministic`（64 站）+ `bounded`（45 站） |
| 不展开 | unresolved / over_approx | 21,600+ 站点未展开 ⇒ 可达集是**下界** |
| 用例根 | `docs/map/use-cases/index.json` | 65 地址 → 54 函数（enclosing 归属） |

间接边只认「目标落在函数边界内且 exactness=deterministic/bounded」；`over_approx`（整表上近似）也**不**用来扩可达集，避免把猜测当证据。

## 3. 总数与交叉核对


| 指标 | 本表 | coverage-report | 一致 |
|---|---:|---:|---|
| 根函数 | 54 | 54 | ✅ |
| 可达函数 | 7,131 | 7,131 | ✅ |
| 决策面函数 | 2,398 | 2,398 | ✅ |
| 间接站点（可达） | 9,079 | 9,079 | ✅ |
| 确定/有界（可达） | 109 | 109 | ✅ |

## 4. 每条用例的可达集

| 用例 | 根地址 | 根函数 | 可达函数 | 决策面函数 | 间接站点 | 确定/有界 | 上近似 | 解析率 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `boot_segments` | 5 | 5 | 6,993 | 2,345 | 8,851 | 107 | 206 | 1.2% |
| `half_press` | 6 | 6 | 1,917 | 610 | 2,809 | 40 | 70 | 1.4% |
| `menu_ui` | 11 | 11 | 1,737 | 560 | 2,409 | 41 | 60 | 1.7% |
| `usb_ptp_file_access` | 9 | 7 | 1,685 | 560 | 2,346 | 39 | 64 | 1.7% |
| `mount_fs` | 8 | 6 | 360 | 103 | 269 | 9 | 17 | 3.3% |
| `still_write` | 6 | 5 | 242 | 90 | 220 | 4 | 13 | 1.8% |
| `playback` | 5 | 4 | 182 | 44 | 417 | 3 | 2 | 0.7% |
| `live_view` | 4 | 4 | 96 | 43 | 244 | 0 | 0 | 0.0% |
| `scene_art_color_switch` | 7 | 6 | 42 | 26 | 79 | 1 | 0 | 1.3% |
| `full_press` | 4 | 3 | 51 | 24 | 135 | 1 | 2 | 0.7% |

注：10 条用例的可达集互相重叠（同一根函数被多条用例共享），所以各行的可达函数/函数数之和大于并集 7,131。

## 5. top-50 决策面热点

排序权 `cases*(1+sites) + min(inbound,200)/10`：先乘出「覆盖广度 × 站点密度」，再按全镜像入度小幅加权（入度按被调方所在函数归并）。「用例」列给出覆盖它的用例 id（最多 6 条，全量见 json 的 `functions[].use_cases`）。

| # | 函数 | 站点 | 确定/有界 | 上近似 | 主类型 | 用例数 | 用例 | 入度 |
|---:|---|---:|---:|---:|---|---:|---|---:|
| 1 | `0x607A383E` | 282 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, playback, menu_ui | 7 |
| 2 | `0x607C3E43` | 399 | 0 | 0 | unresolved(unsampled) | 1 | boot_segments | 24 |
| 3 | `0x608E2A55` | 126 | 0 | 0 | unresolved(unsampled) | 3 | boot_segments, half_press, usb_ptp_file_access | 40 |
| 4 | `0x608AFB77` | 70 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 16 |
| 5 | `0x608112E0` | 66 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 29 |
| 6 | `0x607F57B8` | 47 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 13 |
| 7 | `0x608A5612` | 46 | 0 | 1 | over_approx | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 46 |
| 8 | `0x608A64A6` | 46 | 0 | 1 | over_approx | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 38 |
| 9 | `0x6080B8EB` | 46 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 30 |
| 10 | `0x60EBA280` | 28 | 0 | 1 | over_approx | 5 | boot_segments, half_press, menu_ui, usb_ptp_file_access, mount_fs | 40 |
| 11 | `0x608133B0` | 35 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 20 |
| 12 | `0x6082EE57` | 29 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 11 |
| 13 | `0x610259DC` | 22 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, live_view, half_press, menu_ui, usb_ptp_file_access | 52 |
| 14 | `0x606A7DFE` | 117 | 0 | 0 | unresolved(unsampled) | 1 | boot_segments | 3 |
| 15 | `0x6080A625` | 26 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 21 |
| 16 | `0x608161B9` | 26 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 17 |
| 17 | `0x608AB673` | 26 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 2 |
| 18 | `0x608125CC` | 25 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 17 |
| 19 | `0x60A66B59` | 25 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 4 |
| 20 | `0x6080CB9A` | 24 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 7 |
| 21 | `0x60A911E3` | 17 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, half_press, menu_ui, usb_ptp_file_access, mount_fs | 11 |
| 22 | `0x61013F06` | 21 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 11 |
| 23 | `0x607E646C` | 20 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 8 |
| 24 | `0x6080DE38` | 19 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 15 |
| 25 | `0x610166C5` | 12 | 0 | 0 | unresolved(unsampled) | 6 | boot_segments, half_press, still_write, menu_ui, usb_ptp_file_access, mount_fs | 18 |
| 26 | `0x60A2E6A3` | 18 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 22 |
| 27 | `0x608CFE37` | 37 | 0 | 0 | unresolved(unsampled) | 2 | boot_segments, live_view | 14 |
| 28 | `0x610181C6` | 17 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 16 |
| 29 | `0x608146D0` | 17 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 9 |
| 30 | `0x61035101` | 13 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, half_press, still_write, menu_ui, usb_ptp_file_access | 25 |
| 31 | `0x6101B1F2` | 13 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, half_press, playback, menu_ui, usb_ptp_file_access | 12 |
| 32 | `0x6101A3B7` | 16 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 4 |
| 33 | `0x6101DE06` | 12 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, live_view, half_press, menu_ui, usb_ptp_file_access | 26 |
| 34 | `0x60954D89` | 11 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, full_press, still_write, mount_fs, scene_art_color_switch | 32 |
| 35 | `0x610979B7` | 14 | 0 | 1 | over_approx | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 14 |
| 36 | `0x60A7494C` | 13 | 0 | 1 | over_approx | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 53 |
| 37 | `0x6088E4DB` | 56 | 0 | 0 | unresolved(unsampled) | 1 | boot_segments | 39 |
| 38 | `0x61016B3D` | 14 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 4 |
| 39 | `0x6080E49B` | 14 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 2 |
| 40 | `0x60A8D417` | 13 | 0 | 1 | over_approx | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 12 |
| 41 | `0x6102817F` | 10 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, live_view, half_press, menu_ui, usb_ptp_file_access | 15 |
| 42 | `0x6080AD8E` | 11 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 39 |
| 43 | `0x61027C9F` | 9 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, live_view, half_press, menu_ui, usb_ptp_file_access | 16 |
| 44 | `0x6094D106` | 9 | 1 | 0 | deterministic | 5 | boot_segments, half_press, playback, menu_ui, usb_ptp_file_access | 8 |
| 45 | `0x610359B4` | 8 | 0 | 0 | unresolved(unsampled) | 5 | boot_segments, half_press, still_write, menu_ui, usb_ptp_file_access | 53 |
| 46 | `0x60A3E260` | 15 | 0 | 0 | unresolved(unsampled) | 3 | boot_segments, half_press, usb_ptp_file_access | 15 |
| 47 | `0x610390F7` | 11 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 10 |
| 48 | `0x608CE423` | 22 | 0 | 1 | over_approx | 2 | boot_segments, full_press | 29 |
| 49 | `0x610301A0` | 9 | 0 | 0 | unresolved(unsampled) | 4 | boot_segments, half_press, menu_ui, usb_ptp_file_access | 80 |
| 50 | `0x6094D687` | 8 | 1 | 0 | deterministic | 5 | boot_segments, half_press, playback, menu_ui, usb_ptp_file_access | 17 |

## 6. 每条用例的前 8 个函数（按站点数）

### `boot_segments` —— 开机 / 段装载

可达 6,993 函数 / 决策面 2,345 函数 / 8,851 站点（确定 107，上近似 206）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x607C3E43` | 399 | 0 | unresolved(unsampled) | 24 |
| `0x607A383E` | 282 | 0 | unresolved(unsampled) | 7 |
| `0x608E2A55` | 126 | 0 | unresolved(unsampled) | 40 |
| `0x606A7DFE` | 117 | 0 | unresolved(unsampled) | 3 |
| `0x608AFB77` | 70 | 0 | unresolved(unsampled) | 16 |
| `0x608112E0` | 66 | 0 | unresolved(unsampled) | 29 |
| `0x6088E4DB` | 56 | 0 | unresolved(unsampled) | 39 |
| `0x607F57B8` | 47 | 0 | unresolved(unsampled) | 13 |

### `half_press` —— 半按（AE/AF）

可达 1,917 函数 / 决策面 610 函数 / 2,809 站点（确定 40，上近似 70）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x607A383E` | 282 | 0 | unresolved(unsampled) | 7 |
| `0x608E2A55` | 126 | 0 | unresolved(unsampled) | 40 |
| `0x608AFB77` | 70 | 0 | unresolved(unsampled) | 16 |
| `0x608112E0` | 66 | 0 | unresolved(unsampled) | 29 |
| `0x607F57B8` | 47 | 0 | unresolved(unsampled) | 13 |
| `0x608A5612` | 46 | 0 | over_approx | 46 |
| `0x608A64A6` | 46 | 0 | over_approx | 38 |
| `0x6080B8EB` | 46 | 0 | unresolved(unsampled) | 30 |

### `menu_ui` —— 菜单 / UI

可达 1,737 函数 / 决策面 560 函数 / 2,409 站点（确定 41，上近似 60）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x607A383E` | 282 | 0 | unresolved(unsampled) | 7 |
| `0x608AFB77` | 70 | 0 | unresolved(unsampled) | 16 |
| `0x608112E0` | 66 | 0 | unresolved(unsampled) | 29 |
| `0x607F57B8` | 47 | 0 | unresolved(unsampled) | 13 |
| `0x608A5612` | 46 | 0 | over_approx | 46 |
| `0x608A64A6` | 46 | 0 | over_approx | 38 |
| `0x6080B8EB` | 46 | 0 | unresolved(unsampled) | 30 |
| `0x608133B0` | 35 | 0 | unresolved(unsampled) | 20 |

### `usb_ptp_file_access` —— USB/PTP 文件访问

可达 1,685 函数 / 决策面 560 函数 / 2,346 站点（确定 39，上近似 64）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x608E2A55` | 126 | 0 | unresolved(unsampled) | 40 |
| `0x608AFB77` | 70 | 0 | unresolved(unsampled) | 16 |
| `0x608112E0` | 66 | 0 | unresolved(unsampled) | 29 |
| `0x607F57B8` | 47 | 0 | unresolved(unsampled) | 13 |
| `0x608A5612` | 46 | 0 | over_approx | 46 |
| `0x608A64A6` | 46 | 0 | over_approx | 38 |
| `0x6080B8EB` | 46 | 0 | unresolved(unsampled) | 30 |
| `0x608133B0` | 35 | 0 | unresolved(unsampled) | 20 |

### `mount_fs` —— 卡挂载 / 文件系统

可达 360 函数 / 决策面 103 函数 / 269 站点（确定 9，上近似 17）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x60EBA280` | 28 | 0 | over_approx | 40 |
| `0x607D1AB8` | 18 | 0 | unresolved(unsampled) | 9 |
| `0x60A911E3` | 17 | 0 | unresolved(unsampled) | 11 |
| `0x610166C5` | 12 | 0 | unresolved(unsampled) | 18 |
| `0x60954D89` | 11 | 0 | unresolved(unsampled) | 32 |
| `0x60A8DF63` | 9 | 0 | over_approx | 9 |
| `0x60A92E43` | 8 | 0 | unresolved(unsampled) | 10 |
| `0x60E38172` | 6 | 0 | unresolved(unsampled) | 61 |

### `still_write` —— JPEG/ORF 写卡

可达 242 函数 / 决策面 90 函数 / 220 站点（确定 4，上近似 13）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x61035101` | 13 | 0 | unresolved(unsampled) | 25 |
| `0x610166C5` | 12 | 0 | unresolved(unsampled) | 18 |
| `0x60954D89` | 11 | 0 | unresolved(unsampled) | 32 |
| `0x60A8DF63` | 9 | 0 | over_approx | 9 |
| `0x610359B4` | 8 | 0 | unresolved(unsampled) | 53 |
| `0x60A92E43` | 8 | 0 | unresolved(unsampled) | 10 |
| `0x609E6325` | 6 | 0 | unresolved(unsampled) | 20 |
| `0x6084943A` | 6 | 0 | unresolved(unsampled) | 9 |

### `playback` —— 回放

可达 182 函数 / 决策面 44 函数 / 417 站点（确定 3，上近似 2）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x607A383E` | 282 | 0 | unresolved(unsampled) | 7 |
| `0x6101B1F2` | 13 | 0 | unresolved(unsampled) | 12 |
| `0x6095C344` | 10 | 0 | unresolved(unsampled) | 8 |
| `0x6094D106` | 9 | 1 | deterministic | 8 |
| `0x6094D687` | 8 | 1 | deterministic | 17 |
| `0x6101D195` | 7 | 0 | unresolved(unsampled) | 3 |
| `0x6094A05B` | 6 | 0 | over_approx | 8 |
| `0x6101CDFA` | 6 | 0 | unresolved(unsampled) | 3 |

### `live_view` —— Live View

可达 96 函数 / 决策面 43 函数 / 244 站点（确定 0，上近似 0）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x608CFE37` | 37 | 0 | unresolved(unsampled) | 14 |
| `0x610259DC` | 22 | 0 | unresolved(unsampled) | 52 |
| `0x61013622` | 18 | 0 | unresolved(unsampled) | 1 |
| `0x608B7FE8` | 16 | 0 | unresolved(unsampled) | 1 |
| `0x608C31CC` | 16 | 0 | unresolved(unsampled) | 1 |
| `0x6101DE06` | 12 | 0 | unresolved(unsampled) | 26 |
| `0x608B4535` | 11 | 0 | unresolved(unsampled) | 4 |
| `0x608C0C95` | 11 | 0 | unresolved(unsampled) | 3 |

### `scene_art_color_switch` —— 场景 / ART / 色彩切换

可达 42 函数 / 决策面 26 函数 / 79 站点（确定 1，上近似 0）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x60954D89` | 11 | 0 | unresolved(unsampled) | 32 |
| `0x6101D594` | 8 | 0 | unresolved(unsampled) | 2 |
| `0x6101CDFA` | 6 | 0 | unresolved(unsampled) | 3 |
| `0x609563AB` | 4 | 0 | unresolved(unsampled) | 9 |
| `0x60951029` | 4 | 0 | unresolved(unsampled) | 6 |
| `0x6101DA35` | 4 | 0 | unresolved(unsampled) | 3 |
| `0x61020474` | 4 | 0 | unresolved(unsampled) | 2 |
| `0x6095645A` | 3 | 0 | unresolved(unsampled) | 16 |

### `full_press` —— 全按（曝光）

可达 51 函数 / 决策面 24 函数 / 135 站点（确定 1，上近似 2）。

| 函数 | 站点 | 确定/有界 | 主类型 | 入度 |
|---|---:|---:|---|---:|
| `0x608EDC52` | 30 | 0 | unresolved(unsampled) | 4 |
| `0x608D8270` | 24 | 0 | unresolved(unsampled) | 4 |
| `0x608CE423` | 22 | 0 | over_approx | 29 |
| `0x60954D89` | 11 | 0 | unresolved(unsampled) | 32 |
| `0x608EE541` | 11 | 0 | unresolved(unsampled) | 3 |
| `0x609E6325` | 6 | 0 | unresolved(unsampled) | 20 |
| `0x609D11A8` | 4 | 0 | unresolved(unsampled) | 4 |
| `0x609942F5` | 4 | 0 | unresolved(unsampled) | 3 |

## 7. 用例卡函数清单（--update-cards 后）

| 用例 | 可达函数 | 决策面函数 | 卡内 functions | 卡内 related | 说明 |
|---|---:|---:|---:|---:|---|
| `boot_segments` | 6,993 | 2,345 | 30 | 0 | ✅ ≥25 |
| `half_press` | 1,917 | 610 | 30 | 0 | ✅ ≥25 |
| `menu_ui` | 1,737 | 560 | 30 | 0 | ✅ ≥25 |
| `usb_ptp_file_access` | 1,685 | 560 | 30 | 0 | ✅ ≥25 |
| `mount_fs` | 360 | 103 | 30 | 0 | ✅ ≥25 |
| `still_write` | 242 | 90 | 30 | 0 | ✅ ≥25 |
| `playback` | 182 | 44 | 30 | 0 | ✅ ≥25 |
| `live_view` | 96 | 43 | 30 | 0 | ✅ ≥25 |
| `scene_art_color_switch` | 42 | 26 | 26 | 0 | ✅ ≥25 |
| `full_press` | 51 | 24 | 25 | 0 | ✅ ≥25 |

卡里的 `functions[]` 是函数起点（决策面函数优先，按站点数/入度排序），`related_functions[]` 只在可达函数不足 25 时出现，来自 `table_dispatch` 的多目标，**不进入覆盖率分子**（`map_coverage.py` 只认函数起点与卡片 addresses 落在函数体内的情况）。

## 8. 不能证明什么

- 可达集是下界：21,600+ 未解析间接站点未展开，真实可达只会更大，本表分母不会因未展开而虚高。
- 动态模拟（docs/map/emu-dynamic-calls.json）只覆盖 4 场景 837 站，且 0x6047/48/49 三页零执行；不要把本表读成「运行时实际调用集」。
- 用例根来自 t8 的 roots 列表；根不在函数边界内的地址按「所在函数」归属（enclosing）。
- dominant_class 只统计 entries 里的样本（437 resolved + 731 over_approx + 1,000 unresolved 样本），不是全部未解析站点。

具体的「某个用例实际会调到哪些函数」还需要动态证据（t6 已给 4 场景 837 站）；本表只回答「从根出发，静态能证明到达哪些函数」。

<!-- P3-NOTES:BEGIN -->

## 9. P3 注释：CtxR 双缓冲与三页未执行（只注释，不改数）

> 由 `.tmp/p3_apply.py` 在 `python tools/decision_surface.py` 之后写入；完整核对见
> [P3-CONSISTENCY.md](P3-CONSISTENCY.md)。本节**不改变**本表任何计数或根集合。

### 9.1 CtxR 双缓冲（t23）在决策面上的位置：不在

CtxR 是双缓冲快照（`+0x00 = *(O+0x3940)` 的 CtxB 记录；`+0x04 = *(O+0x614)` 的第二种“请求记录”，两者不同型）。它的写点、成形点、消费点与 CtxB 读点逐条查下来：

| 点 | 所在函数 | 在可达集 | 在决策面 |
|---|---|---|---|
| 写 `CtxR+0x00` `0x604837B5` / 写 `CtxR+0x04` `0x604837BF` | `0x6048327A` | ❌ | ❌ |
| CtxR 另一处成形 `0x6048303D` | `0x60483005` | ❌ | ❌ |
| 消费者 `0x6047FD3D`、CtxB 读点 `0x6047FEC6/FECB` | `0x6047F3FF` | ❌ | ❌ |
| 消费者（族）`0x604B500E` | `0x604B500E` | ❌ | ❌ |

⇒ **CtxR/CtxB 整条链不在 10 用例可达集，也不在 2,398 个决策面函数里**。这与 t24 的独立结论吻合（CtxR 的构造/消费都在三页，而三页在 6 个模拟场景里 0 指令）。**不扩根**：要扩需要用例 owner 先给出从 10 个根到 `0x60483005`/`0x6048327A`/`0x6047F3FF` 的路径证据。

### 9.2 三页 0x60470000/48/49（t24）：在静态分母里，动态为零

- 三页 838 个函数，其中含间接站点的 46 个、共 53 个站点（页内 5 / 29 / 19）。
- 落到决策面的只有 **`0x604761F8`** 一个（也是三页里唯一可达的）；其余 45 个含站点函数不在可达集。
- 动态（模拟）：6 场景 112,491,755 条指令、三页 0 指令 0 函数入口；定点探测 19 次全部停在
  `0x6007F104` 的 SCPU 命令 `0x20041001`（fault=7，缺 SCPU/M4 响应模型）。

⇒ 本表的 2,398 是**静态**分母；不要读成“运行期都会调到”。

<!-- P3-NOTES:END -->

## 10. 复现

输入快照（本表所有数字对应这一份；`index.json` 仍会被用例 owner 改）：

| 文件 | 字节 | mtime | md5 |
|---|---:|---|---|
| `.tmp/callgraph.json` | 22,001,908 | 2026-11-22T15:15:30 | `4a383c4da14b030c52122b0068fd8249` |
| `docs/map/functions-index.json` | 1,851,163 | 2026-11-15T01:30:41 | `b92c0ee2342cb8c254d47ccd4fb69fe5` |
| `docs/map/indirect-calls.json` | 3,191,491 | 2026-11-22T21:33:24 | `38aac67782ed3fae6a9618b35073be50` |
| `docs/map/use-cases/index.json` | 13,326 | 2026-11-22T23:54:15 | `19f7230ebe5385dd8bc240cd530c791e` |

```bash
python tools/decision_surface.py                  # 写 json + md
python tools/decision_surface.py --update-cards   # 追加 functions 清单到 10 张用例卡
python tools/map_coverage.py                      # 交叉核对（决策面应为 2/2,398）
```
