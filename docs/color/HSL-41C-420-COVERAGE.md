# 41C / 420 tone 页上传：全块与非法指针覆盖（t200，libsim）

**结论**：41C 与 420 两条 tone 页上传路径的**目标区实际落点**与 t196 的描述不一致，本台架用
0x400 B 全块逐字节比较 + 预填 0xA5 重测，17 例 **27/27 断言通过**：

| 路径 | 落点（实测） | 触发门 |
| --- | --- | --- |
| 41C | `ISP+0xC00`，0x400 B 字拷贝 | `*(out+0x41C)!=0 && (force \|\| ctx[0x64] & 0x1)` |
| 420 页 | `ISP+0x400`，0x400 B 字拷贝 | `*(out+0x420)!=0 && (force \|\| ctx[0x64] & 0x2)` |
| 420 表 `*(out+0x1230)` | **`ISP+0x000`**，256×u16→u32 | 表指针非 0（**两条分支都写 +0x000**） |

**t196 的两处口径要改**：
1. t196 写「420 → +0x400/+0x800」，实测**没有 +0x800**：表展开落在 `ISP+0x000`（循环里
   `d1 = (8,SP)` 就是 ISP 基址，不是 +0x400）；`+0x800` 全程未被写（预填 0xA5 保持）。
2. t196 把 41C 归到 `ctx[0x64]` bit1、420 归到 bit2；反汇编里 `btst 0x1,d0` / `btst 0x2,d0`
   的立即数是**掩码**，所以 41C = bit0（掩码 0x1）、420 = bit1（掩码 0x2）、HSL = bit2（掩码 0x4）。
   本台架用 `ctx_bit=0x1` 单独打开 41C、`ctx_bit=0x2` 单独打开 420，均成功写入，证实掩码语义。

**HSL 十块结论不改**：本台架只留一个 `hsl_gate_still_on` 回归用例（mask=0x7F、force=1 → 仍走到
门开路径、无 fault），不重测十块内容；十块逐字节证据仍以 t196 为准。

---

## 1. 为什么 t196 不够（t197 的 F1）

- 41C/420 只用合法 64 B 源，且只比较目标区前 16 B（`head`），0x400 B 其余部分从未校验；
- 没有 41C/420 的 null / 越界 / 未对齐指针用例，也没有「指针=0 且 force=1 应当跳过」的用例；
- 420 的 `*(out+0x1230)` 表路径只跑了「表非 0」一种情形，落点也没核对到 0x400 B；
- `results.json` 只有裸 list，缺 t196 报告里说的 `model` / `summary`，复现命令重建不出被审结构；
- 「门关 10 例」的说法把不同门的用例混成一个数，且没区分 *写了多少字节* 与 *非零字节*。

## 2. 方法

从 **`0x604799D4`**（41C 比较块，HSL 门之前）进入，帧槽由 harness 构造：

```
(4,SP)=out   (8,SP)=ISP base(0x9E000000)   (12,SP)=ctx   (16,SP)=force(1B)
A0 = out+0x41C ；--stop 0x60479AFC（门否决的早退 ret，两段都已执行完）
```

- 三个目标区（`+0x000/+0x400/+0xC00`）预填 **0xA5**，因此能区分三种状态：
  `bytes_written`（≠0xA5 的字节数）、`nonzero_bytes`（≠0 的字节数）、`full_block_equal`（与期望 0x400 B 逐字节相同）。
  例：`41c_legal_force1` 写 1024 B 而其中只有 981 B 非零（源含 0x00），
  `420_page_table` 的表展开写 1024 B 非零仅 461 B（u16→u32 高 16 位补 0）——只看「非零」会低估。
- 页源/表直接取解码镜像里的只读字节（`0x60479300` / `0x60479700` / `0x60479B00`），
  避免超长 `--poke` 命令行（Windows 命令行上限），期望值也从同一镜像读，天然可比。
- 指针用例：`0`（跳过）、`0x90000000`（越界）、`+1`（未对齐）。

## 3. 用例与结果（17 例 / 27 断言，全过）

| 用例 | 门 | 结果 |
| --- | --- | --- |
| `41c_legal_force1` | 41C 非空 + force=1 | +0xC00 全 0x400 B 相等；+0x000/+0x400/+0x800 全未动 |
| `41c_ctxbit0_force0` | force=0、`ctx[0x64]&0x1` | 全块相等（掩码语义：bit0 开 41C） |
| `41c_gate_off_bits0` | force=0、ctx 位全 0 | +0xC00 0 字节（门否决） |
| `41c_ptr0_force1_skip` | 指针=0 + force=1 | 0 字节、无 fault（**跳过，不是解引用 0**） |
| `41c_ptr_oor_force1` | 指针=0x90000000 | `memory_fault`，`address=0x90000000`（`pc=0x60479ABB`） |
| `41c_ptr_unal_force1` | 指针=+1 | 无 fault；与「+1 起的 0x400 B」**逐字节相同**（AM33 允许非对齐 32 位读） |
| `420_page_table` | 420 非空 + 表非空 + force=1 | 页→+0x400 全块相等；表→+0x000 全块相等；+0x800 未动 |
| `420_page_no_table` | 420 非空、表=0 | 页→+0x400；+0x000 未动 |
| `420_zero_table_only` | 420=0、表非空 | 表→+0x000 全块相等；+0x400 未动 |
| `420_ctxbit1_force0` | force=0、`ctx[0x64]&0x2` | 页→+0x400 全块相等（bit1 开 420） |
| `420_gate_off` | force=0、ctx 位全 0 | +0x400 0 字节 |
| `420_ptr0_force1_skip` | 420=0、表=0 | 两区都不写 |
| `420_ptr_oor` | 420 指针=0x90000000 | `memory_fault`，`address=0x90000000` |
| `420_ptr_unal` | 420 指针=+1 | 无 fault；与 +1 页逐字节相同 |
| `tbl_oor` | 表指针=0x90000000 | `memory_fault`（页已写 4 B 后 fault，属部分写入） |
| `tbl_unal` | 表指针=+1 | 无 fault；展开内容与「+1 起 u16 序列」逐字节相同 |
| `hsl_gate_still_on` | HSL mask=0x7F + force=1 | 走到门开路径、无 fault（只做回归） |

**指针校验结论**：三条路径（41C、420、表）都**没有指针校验**：
- 指针 `0` 是「这一页不存在」的合法取值，代码直接跳过；
- 非 0 的坏指针（越界）会走到 `0x60479ABB` 的 `mov (a2),d0` 直接 data fault（kind=1, size=4）；
- 未对齐指针不 fault，按字节地址正确读取（AM33 `mov/movhu` 允许非对齐）。

## 4. `results.json` 结构（t197 的 F4）

`.tmp/t200/results.json`（schema `em10fw/t200/41c420-coverage/1`）：

```
schema / tool / image / note
model { entry, gated_stop, isp, frame{...}, gates{41c,420,hsl}, destinations{...}, btst_note, prefill }
summary { cases:17, assertions:27, passed:27, failed:0, fails:[] }
cases [ { case, note, mask, bit16, ctx_bit, force, src41, src420, table, hsl,
          status, fault, pc,
          isp_c00{bytes_written,nonzero_bytes,full_block_equal,first_diff,head,tail},
          isp_400{...}, isp_800{...}, isp_000{...} } ]
```

`python .tmp/t200/bench.py` 从零重建该文件与 17 个 `.tmp/t200/sim_*.json`（每个用例一份引擎输出），
复现不依赖任何手工中间产物。

## 5. 与 t196 的差异与更正

| 项 | t196 | t200（实测） |
| --- | --- | --- |
| 420 表落点 | 「+0x400/+0x800」 | 恒 `+0x000`；`+0x800` 从未被写 |
| 41C 门位 | `ctx[0x64]` bit1 | bit0（`btst 0x1` = 掩码 0x1） |
| 420 门位 | bit2 | bit1（`btst 0x2` = 掩码 0x2） |
| 比较范围 | 目标区前 16 B | 0x400 B 全块 |
| 「门关」计数 | 「门关 10 例」 | 按用例分列（41C 门否决 1、420 门否决 1、指针 0 跳过 2、越界 2、未对齐 3） |
| 字节口径 | 仅 `isp_written_bytes` | `bytes_written` / `nonzero_bytes` / `full_block_equal` 三列 |

HSL 门与十块：t196 的十块逐字节证据不受影响（本台架不重测，只用 `hsl_gate_still_on` 证明门仍开）。

## 6. 边界

- 台架**绕过 prologue**从 `0x604799D4` 进入，`force` 是注入的（真机由 prologue 由 `out+8` bit16 /
  前后页比较计算），因此只证明「门 → 拷贝」这一段，不证明真机 `force` 何时为 1。
- ISP 在 libsim 里是普通 RAM（`--rw-any 0x9E000000:0x4000`），只证明「写入的字节」，不证明硬件消费。
- 页源/表取自镜像代码区的只读字节，内容真实但不是「真实 tone 页」；未覆盖跨 0x4000 边界的源。
- 合成 `out`/`ctx`；未上机、未写卡、未改固件、未改正式 `tools/`。

## 7. 复现

```bash
python .tmp/t200/bench.py        # 17 例 / 27 断言，输出 .tmp/t200/results.json + sim_*.json
```
