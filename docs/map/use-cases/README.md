# L3 用例根入口卡（Phase 1）

本目录是 MAP-PROGRAM 的 **10 个核心用例**的根入口登记处，用于把覆盖率分母从"全镜像"收敛到"10 条用例可达面"。只读静态分析产物，不含补丁、不含刷机步骤。

- 用例清单与判定口径来自 `docs/map/coverage_scope.json`（`em10fw/coverage-scope/1`）。
- 每张卡一个 JSON，文件名 = 用例 id + `.json`。
- `index.json` 是机器可读索引，后续 coverage 工具应优先读它，再按 `file` 打开单卡。
- 证据等级沿用 MAP-PROGRAM §7.1：`真机` / `模拟` / `静态已证` / `静态推断` / `未证`。
- **地址不确定一律写 `未证`，不得编造。** 本目录所有地址都能追到来源文件。

## 文件

| 文件 | 用途 |
|---|---|
| `README.md` | 本说明：字段、状态、读法 |
| `index.json` | 10 卡索引（id / title / file / status / roots / covered） |
| `boot_segments.json` | 开机 / 段装载 |
| `live_view.json` | Live View |
| `half_press.json` | 半按（AE/AF） |
| `full_press.json` | 全按（曝光） |
| `still_write.json` | JPEG/ORF 写卡 |
| `playback.json` | 回放 |
| `menu_ui.json` | 菜单 / UI |
| `usb_ptp_file_access.json` | USB/PTP 文件访问 |
| `mount_fs.json` | 卡挂载 / 文件系统 |
| `scene_art_color_switch.json` | 场景 / ART / 色彩切换 |
| `EMU-ROOTS.md` | om-emu 事件根入口追踪（half_press / menu_ui，模拟证据与覆盖缺口） |

门 A 阻塞矩阵（每条用例的真机最小证据、离线替代验证、卡点与最小步骤）见 `docs/map/GATE-A-BLOCKERS.md`；每张卡的 `gate_a` 字段是机器可读摘要，`coverage.satisfied` 在无真机时保持 `false`。

P3 最终收口（每条的已证根/已证错误路径/仍缺什么/是否只能真机）见 `docs/map/P3-USE-CASES.md`；每张卡的 `p3_final` 字段是机器可读摘要。

## 单卡 schema：`em10fw/use-case/1`

```json
{
  "schema": "em10fw/use-case/1",
  "id": "live_view",
  "title": "Live View",
  "status": "partial",
  "summary": "一句话结论",
  "roots": [
    {"pc": "0x6046AAB6", "name": "LV 帧入口", "kind": "frame_entry",
     "evidence": "静态已证", "source": "docs/map/lv-chain.md"}
  ],
  "root_status": "已定位",
  "expected_chain": [
    {"from": "0x6046AAB6", "to": "0x60477F4C", "via": "call",
     "pc": "0x6046AB50", "evidence": "静态已证", "source": "docs/map/lv-chain.md"}
  ],
  "evidence": [
    {"claim": "...", "level": "静态已证", "source": "docs/map/lv-chain.md"}
  ],
  "unknowns": [
    {"question": "...", "next": "..."}
  ],
  "required_evidence": ["真机"],
  "related_cards": ["preview-fork"],
  "owner": "usecases",
  "revision": 1,
  "updated": "2026-11-22"
}
```

字段约束：

- `roots[].pc`：入口 PC（16 进制字符串）。没有可信入口时 `roots` 为空数组，且 `root_status` 必须写 `root 未定`。
- `roots[].kind`：`reset` / `init` / `frame_entry` / `task_entry` / `dispatcher` / `file_api` / `assembler` / `table_consumer` / `observer` / `event` / `unknown`。
- `expected_chain[]`：只写有来源的跳转；`via` ∈ `call` / `jmp` / `fallthrough` / `indirect` / `table` / `dispatch` / `data`。`pc` 是发生跳转的指令地址，未知写 `""`。
- `evidence[]`：每条结论必须带等级和来源；来源写到能复核的粒度（`docs/...#Lx` 或文档章节）。
- `unknowns[]`：未闭合问题 + 下一步取证方式（反汇编 / 模拟 / 真机探针）。
- `required_evidence`：沿 `coverage_scope.json`，10 条用例均为 `["真机"]`。

## 状态语义（`status`）

| 值 | 含义 |
|---|---|
| `static_proven` | 主链（入口到关键输出）已按指令/字节静态闭合；仍不等于真机验收 |
| `partial` | 有可信根入口，主链部分闭合，仍缺关键环节或某级消费者 |
| `root_undetermined` | 用例的根入口未定位（`roots` 为空，`root_status` = `root 未定`） |
| `unverified` | 只有入口级静态证据，端到端链路与真机均未证 |

`covered` 只认 `required_evidence` 满足（本阶段全部要求 `真机`）。因此 10 张卡当前 `coverage.satisfied` 都是 `false`；状态字段描述的是**静态地图完成度**，不是验收结论。

## 当前总览

| 用例 | status | 根入口 |
|---|---|---|
| `boot_segments` | `partial` | `0x60021020` 复位、`0x60021114` 主初始化、`0x6004212D` 加载器、`0x6018CEEB` / `0x6018D744` 任务入口 |
| `live_view` | `partial` | `0x6046AAB6` 取景帧、`0x6046DA6C` 上游调度、`0x60477F4C` ISP 装配、`0x60479D0C` 显示 |
| `half_press` | `root_undetermined` | **root 未定**（E-M10 II 快门/AE-AF 事件入口未定位） |
| `full_press` | `partial` | 逐帧路径有入口（`0x60477961` / `0x604B8107` / `0x604F8F4E`）；**单拍触发入口未定** |
| `still_write` | `partial` | `0x6056570C` fopen、`0x605648AF` fwrite、`0x604F8F4E` APP1 装配 |
| `playback` | `partial` | `0x60E8F8BB` size_check、`0x60E8F995` play_file_read |
| `menu_ui` | `partial` | `0x609A1B85` 名字消费、`0x60A5DBE1` 选项表消费、`0x6037F7C0` 顺序表 |
| `usb_ptp_file_access` | `unverified` | `0x60E5FA6B` 等 PTP 文件入口已定位；端到端未证 |
| `mount_fs` | `partial` | `0x60565346` fileif_mount、`0x60EB8778` firmup mount、`0x60B945AC/0x60B946EF` 观察者 |
| `scene_art_color_switch` | `partial` | `0x604B8098` 派发、`0x604B8107` 键组装、`0x604B8F1A` 模式键选择器 |

## 已知大缺口（按影响排序）

1. `half_press` 根入口未定：`docs/analysis/prior-art-mapping.md:31` 记「半按快门的可挂点 — 未开始」；E-P7 的 `0x602c805f` 是别机型，**不可搬**。候选一律标 `未证`，本卡不写假入口。
2. `full_press` 的**单拍触发**未定位；能证的是逐帧拍摄包与 APP1 单张装配，不能把"每帧路径"当"按下快门"。
3. `live_view` 的取景参数块 `buf`（`SP+0xE4`）消费点未定位；`ctx+8` 指向的 model 是否与成片共享未闭合（见 `docs/map/lv-chain.md` §7-3/§7-11）。
4. `menu_ui` 的"槽位 → 画质"映射未定案；真机只改顺序表的实验已证明会名字变、画质不变、黑屏。
5. `usb_ptp_file_access` 无一手真机证据，且 `tpc_ptp_utl_media_write` 的函数地址未定位（串 `0x60F513D8` 无 4 字节引用）。

## 使用约定

- 覆盖工具读取顺序：`docs/map/use-cases/index.json` → `use_cases[].file` → 单卡 `roots` / `expected_chain` / `status`。
- 单卡只登记"该用例可达"的入口与跳转；跨用例共享的函数（如 `0x60479960` tone 上传器）在各卡各自登记，但证据只写一次来源。
- 新增/修改地址必须补 `evidence` 条目；未证项不得写进 `roots`，只能写进 `unknowns`。
- 本目录不修改 `docs/map/coverage_scope.json`、`docs/map/map-cards/` 或任何工具。
