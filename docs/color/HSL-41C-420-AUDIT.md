# t201 复审：41C / 420 全块与非法指针覆盖

**结论：PASS_WITH_FINDINGS。** t200 的核心覆盖是真的：41C 与 420 页/表都做了 0x400 B 全块逐字节比较，420 的 `*(out+0x1230)` 表路径确实落到 `ISP+0x000`（不是 t196 的 `+0x400/+0x800`），null / OOR / unaligned / 零指针+force 都有用例，`results.json` 有可重建的 schema/model/summary/cases。  
但 t200 报告有一处**事实性错误**（41C OOR 的 fault pc 被写成 `0x60479ABB`，实际 `0x604799FA`），且 OOR 断言只校验 `status+address`，没有校验 `kind/size/pc`；另有 `bytes_written` 命名、HSL 十块未重测、assertion 不可逐条追溯三个非阻塞问题。因此判 **PASS_WITH_FINDINGS**，不判 FAIL：覆盖本身没有被证伪。

审查对象（只读）：
- `docs/color/HSL-41C-420-COVERAGE.md`（118 行，t200 报告）
- `.tmp/t200/bench.py`（336 行，台架）
- `.tmp/t200/results.json`（23,007 B，17 例结果）

---

## 1. 逐项验收

| 验收项 | 结论 | 证据（实际读数） |
| --- | --- | --- |
| 41C 是否 0x400 B 全块逐字节 | **PASS** | `41c_legal_force1`：`isp_c00.full_block_equal=true`，`bytes_written=1024`，`nonzero_bytes=981`；`41c_ctxbit0_force0` 也全块相等；`41c_ptr_unal_force1` 对 `+1` 页全块相等。 |
| 420 页是否 0x400 B 全块 | **PASS** | `420_page_table`：`isp_400.full_block_equal=true`（`bytes_written=1023`，源中 1 B 恰为 0xA5）；`420_page_no_table` 同；`420_ptr_unal` 对 `+1` 页全块相等。 |
| 420 `*(out+0x1230)` 表路径 | **PASS** | `420_page_table`：`isp_000.full_block_equal=true`（`bytes_written=1024`，`nonzero_bytes=461`）；`420_zero_table_only`：只有表、仍落 `+0x000` 且全块相等；两种分支 `+0x800` 均 `bytes_written=0`。 |
| null / OOR / unaligned / 零指针+force | **PASS** | null/零：`41c_ptr0_force1_skip`、`420_ptr0_force1_skip` 均 0 字节、无 fault；OOR：三条路径都 `memory_fault`、`address=0x90000000`；unaligned：三条路径都无 fault 且逐字节等于 `+1` 起内容；`tbl_oor` 记录“页已写 4 B 后 fault”的部分写入。 |
| `results.json` 是否可重建 | **PASS（结构审查；未重跑）** | `bench.py` 末尾从 `rows/PASS/FAILS` 生成 `schema/tool/image/note/model/summary/cases` 并写 `results.json`；实际文件含 17 cases、`summary={cases:17,assertions:27,passed:27,failed:0,fails:[]}`、`model` 8 个键；每个 case 有 `isp_c00/400/800/000` 四区。重跑会覆盖 `.tmp/t200/results.json`，本次只读审查未执行。 |
| 是否区分 nonzero / bytes_written | **PASS（有命名保留）** | 报告 §2 明确 `bytes_written` = “≠0xA5 的字节数”、`nonzero_bytes` = “≠0 的字节数”，并有 `full_block_equal`；§3/§5 用了这两个数。但 `bytes_written` 不是“实际写入字节数”，见 F3。 |
| 报告声称的 fault pc/kind/size 是否准确 | **不通过（F1）** | 41C OOR 实际 `pc=0x604799FA`、`kind=1,size=4`；420 OOR 实际 `pc=0x60479A4F`；表 OOR 实际 `pc=0x60479A40,size=2`。报告第 57 行写 `pc=0x60479ABB`，第 73 行把三条都概括成 `kind=1,size=4`（表实际 size=2）。 |

---

## 2. Findings

### F1（medium）41C OOR fault pc 写错，表 OOR 的 size 被概括错

- 位置：`docs/color/HSL-41C-420-COVERAGE.md:57`（`pc=0x60479ABB`）、`:73`（`kind=1,size=4`）。
- 实际：`.tmp/t200/results.json` 的 `41c_ptr_oor_force1.fault` 是 `pc=0x604799FA, kind=1, size=4, address=0x90000000`；`420_ptr_oor` 是 `pc=0x60479A4F`；`tbl_oor` 是 `pc=0x60479A40, size=2`。
- 影响：读者会以为三条路径都在 `0x60479ABB` 同一指令 fault；表路径的 size=2 也被 41C/420 的 size=4 覆盖。不影响“越界会 fault 且地址正确”的结论，但报告事实层不准确。
- 修复：把第 57 行改成 `pc=0x604799FA`；第 73 行改成三条分列（41C/420 size=4，表 size=2），或删除具体 pc/kind/size、只保留 `results.json` 引用。

### F2（medium）OOR 断言只校验 status+address，没有锁住 kind/size/pc

- 位置：`.tmp/t200/bench.py:233-235`（41C）、`:280-282`（420）、`:291-293`（表）。
- 问题：三处 `check` 都只要求 `status == 'memory_fault'` 且 `fault.address == 0x90000000`；`fault.kind/size/pc` 虽然写进了 `results.json`，但没有断言。将来若 fault kind 变化、size 变成 2/8、pc 漂移，27/27 仍会通过。
- 影响：t200 声称“非法指针覆盖”时，实际只锁住了“会 fault + 地址对”，没有锁住 fault 形态；这是断言强度不足，不是覆盖缺失。
- 修复：三处各加 `kind==1`、`size==4/4/2`、`pc==0x604799FA/0x60479A4F/0x60479A40` 的断言；或在 `summary` 中明确“OOR 只验证地址”。

### F3（low）`bytes_written` 命名会误导为“实际写入字节数”

- 位置：`docs/color/HSL-41C-420-COVERAGE.md:42`；`.tmp/t200/bench.py:11`。
- 问题：`bytes_written` 的实现是“与预填 0xA5 不同的字节数”，不是“写操作覆盖的字节数”。`420_page_table` 的 `isp_400.bytes_written=1023` 但 `full_block_equal=true`（源中 1 B 正好是 0xA5）；`41c_legal_force1` 的 1024 也只是“全部不等于 0xA5”。报告 §2 已解释 `≠0xA5`，但字段名和 §3 的“写 1024 B”容易被读成写操作计数。
- 影响：不改变全块相等证据；但跨报告引用时可能把 1023 误读成“少写 1 B”。
- 修复：把字段改名为 `changed_bytes`，或在表头/§3 每处写“changed（≠0xA5）”；保留 `nonzero_bytes` 与 `full_block_equal`。

### F4（low）HSL 十块没有在 t200 重测，只做了门回归

- 位置：`docs/color/HSL-41C-420-COVERAGE.md:19-20`、`:104`；用例 `hsl_gate_still_on`。
- 问题：`hsl_gate_still_on` 只证明“仍走到门开路径、无 fault”，没有重测十块内容；报告明确说“十块逐字节仍以 t196 为准”。这是有边界的降级，不是虚假声明，但 t200 的 27 条断言里没有一条新增 HSL 内容证据。
- 影响：若只看 t200，会误以为 HSL 十块也被本轮复核；实际是 t196 的旧证据。
- 修复：在结论/摘要处加一句“HSL 十块内容未在本轮重测”，或把该用例改名为 `hsl_gate_reachable_only`。

### F5（low）`summary.assertions=27` 不能逐条追溯到用例

- 位置：`.tmp/t200/results.json` 的 `summary`；`bench.py` 的 `PASS/FAILS` 只存失败名，不存每条断言的 case/结果。
- 问题：27 是全局计数；`cases` 中没有 `checks` 数组，无法从 `results.json` 单独知道哪条断言属于哪个 case、是否通过。重建只能靠重跑 `bench.py`。
- 影响：报告可复现，但审计追溯性弱；不是覆盖错误。
- 修复：在 `summary` 增加 `checks: [{name, case, ok}]`，或每个 case 写 `checks`。

---

## 3. 未覆盖边界（与 t200 自述一致）

- 台架从 `0x604799D4` 绕过 prologue 进入，`force` 是注入的；只证明“门 → 拷贝”，不证明真机 `force` 何时为 1。
- ISP 在 libsim 是普通 RAM（`--rw-any 0x9E000000:0x4000`），只证明写入的字节，不证明硬件消费。
- 页源/表取自镜像代码区只读字节，内容真实但不是“真实 tone 页”；未覆盖跨 `0x4000` 边界的源。
- 合成 `out`/`ctx`；未上机、未写卡、未改固件、未改正式 `tools/`。

---

## 4. 复审结论

- **核心覆盖成立**：41C 0x400 B、420 页 0x400 B、420 表 `+0x000` 0x400 B 均有 `full_block_equal=true`；null/OOR/unaligned/零指针+force 均有对应用例；`results.json` 结构可重建。
- **不判 FAIL**：F1 是报告 pc/size 的事实错误，F2 是断言强度不足，F3/F4/F5 是命名/边界/可追溯性问题；没有证据表明 t200 的全块比较或落点结论是错的。
- **判 PASS_WITH_FINDINGS**：建议 t200 作者先修 F1/F2（报告事实 + 断言），F3/F4/F5 可随下次台架维护处理。
- 本审计只读；未写卡、未刷机、未改固件、未改 `tools/`；只新增本文件。

---

## 5. 复现/核对命令

```bash
python -c "import json; d=json.load(open('.tmp/t200/results.json', encoding='utf-8')); print(d['summary']); print([(c['case'], c.get('pc'), c.get('fault')) for c in d['cases'] if 'oor' in c['case']])"
python .tmp/t200/bench.py   # 重建 17 例 / 27 断言；会覆盖 .tmp/t200/results.json，复审时未执行
```
