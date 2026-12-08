# HSL uploader 门台架审计（t197）

**结论：FAIL / needs_revision。**

HSL 门本身的核心证据成立：17 例中 6 个门开用例的十块 **逐字节** 等于预期；10 个门关/负控用例 ISP 目标区 0 字节；`bit16_only` 确实 0 字节；null/OOR/unaligned 指针负控有效；报告对「force 是注入的 / ISP 是普通 RAM / 合成帧」的边界标注是诚实的。

但 **41C/420 的覆盖不成立**，且 **`results.json` 与当前 `bench.py` 的产物结构不一致**。这两点直接落在 t197 的验收项上，不能按 PASS 收。

---

## 1. 审计方法

- 读 `docs/color/HSL-UPLOADER-GATE-BENCH.md`（166 行）。
- 读 `.tmp/t196/bench.py`（194 行）与 `.tmp/t196/results.json`。
- 独立重跑 `python .tmp/t196/bench.py`，逐例核对 `status / fault / isp_written_bytes / dest_ok / dest_bad / tone_*`。
- 逐字节比较由台架 `case()` 完成：HSL `win = mem(ISP+0x1400, 5120)`，对 10 个 0x200 块分别构造期望（前四块 32 位拷贝，后六块 `movhu` 低 16 位 + 高 16 位 0）。

重跑结果与报告数值一致：

| 组 | 例数 | 结果 |
| --- | --- | --- |
| 门开（合法指针） | 6：bit16_force、bit16_ctx、force_only、ctx_only、ptr_legal_on、ctl_all_on | 每例 `dest_ok=10/10` |
| 门关/负控 | 10 | `isp_written_bytes=0`，`dest_ok=0/10` |
| 指针异常 | 3：null、unaligned、OOR | null/OOR `memory_fault` at `0x60479ABB`；unaligned 写 3584 个非零字节但 `dest_bad=[0..9]` |
| 41C/420 对照 | 5 | 只检查 `tone_c00/tone_400/tone_800` 的 **前 16 B** |

---

## 2. HSL 门：证据成立

关键点独立复核：

1. **门开十块**：6 例全部 `dest_ok=10/10`，比较范围 `0x9E001400..0x9E0027FF` 共 5120 B，覆盖 10 个目标块，不是只命中 PC。
2. **门关 0 字节**：10 例 `isp_written_bytes=0`；`mask0_all_bits`、`mask_on_all_off`、`bit16_only` 分别证明 mask 门、force/ctx 门、bit16 不单独开门。
3. **bit16_only**：`mask=0x7F, bit16=1, force=0, ctx bit2=0` → 0 B；报告对旧口径「bit16 ∨ ctx bit2」的修正是对的。
4. **指针负控**：
   - `ptr_null_on` / `ptr_oor_on`：`memory_fault`，`kind=1,size=4,pc=0x60479ABB`，地址分别为 0 / `0x90000000`；
   - `ptr_unaligned_on`：不 fault，但 10 块内容全错（`dest_bad=[0..9]`），说明无对齐检查。
5. **边界诚实**：§5 明确写了「绕过 prologue、force 注入、ISP 是普通 RAM、合成 out/ctx/指针、未上机、未写卡、未构建固件」。这些是本审计认可的边界，不应外推为真机 ISP 消费。

**HSL 部分判 PASS_WITH_FINDINGS（边界已知）。**

---

## 3. 41C/420：覆盖不足（blocking）

t197 明确要求「41C/420 指针合法/非法组合是否覆盖」。台架**没有**覆盖：

1. **没有 41C/420 的非法指针用例。**
   三个 `ptr_*` 用例只改 `out+0x1434+4*i` 十个 HSL 指针；`out+0x41C`/`out+0x420` 在 `ctl_*` 里始终是合法非空指针（`TONE41/TONE42`），没有 null、OOR、unaligned。

2. **没有 41C/420 的零指针跳过用例。**
   没有 `out+0x41C=0` 或 `out+0x420=0` 且 `force=1` 的用例，无法证明「指针为空则跳过」而不仅是「门关跳过」。

3. **没有 41C/420 的 0x400 B 全块比较。**
   `case()` 只把 `tone_c00/tone_400/tone_800` 各读 **16 B**（`mem(js, ISP+0xC00, 16)` 等）；报告和 results 里的 `a1.../b2...` 也只能证明前 16 B。41C/420 的真实拷贝是 0x400 B，若后半段目标偏移、长度或数据错，当前台架不会发现。

4. **41C/420 的源只有 64 B，不是 0x400 B 表。**
   `pokes.append((TONE41, bytes([0xA1]) * 64))`；代码读 0x400 B，后 0x3C0 B 来自周围零内存。只能证明「前 64 B 被复制到目标开头」，不能证明「合法 0x400 B 表完整复制」。

5. **420 的 `+0x800` 路径未验证。**
   `out+0x1230` 固定为 0；`ctl_420_hsl_off` 的 `tone_800` 全 0，无法证明 420 通过 `out+0x1230` 写 `+0x800` 的路径。

6. **没有 420 的独立负控。**
   只有 `ctl_41c_off_force0`；没有 `ctl_420_off_force0`（force=0 且 ctx bit1=0 且 420 非空 → 应不写 +0x400）。

因此，「41C/420 合法/非法组合覆盖」这一验收项是 **未通过**，而不是「部分通过」；需要补用例后才能支撑 t192 的 A/B 方案结论。

---

## 4. results.json 不可由当前 bench.py 复现（medium）

报告 §6 写：

```bash
python .tmp/t196/bench.py            # 17 例，输出 .tmp/t196/results.json
```

并称 `results.json` 里带 `model` 段与 `summary` 段（§166）。

但当前 `.tmp/t196/bench.py:190` 是：

```python
(ROOT/'.tmp'/'t196'/'results.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
```

`out` 是 17 个 case 的 **list**，没有 `bench/entry_points/model/summary`。独立重跑后，`results.json` 顶层变成 `[...]`，原有 `model`/`summary` 丢失。说明：

- 被审计的 `results.json` 不是当前 `bench.py` 的输出（或中间有未入库的 wrapper）；
- 报告 §6 的复现命令不能重建报告引用的 `model`/`summary`；
- 审计/复核者按报告命令重跑会得到不同结构，容易误判「model/summary 缺失」。

**修法**：让 `bench.py` 输出 `{bench, entry_points, model, cases, summary}`（与报告一致），或改报告/§6 为真实命令并删掉 model/summary 声明；并在 results.json 里保留 `case()` 的完整 0x400 回读（见下）。

---

## 5. Findings

| id | severity | 问题 | requiredFix |
| --- | --- | --- | --- |
| F1 | blocker | 41C/420 没有 null/OOR/unaligned 指针用例，也没有零指针跳过用例；无法回答 t197 的「合法/非法组合」 | 增加 `ctl_41c_null/oor/unaligned`、`ctl_420_null/oor/unaligned`、`ctl_41c_zero_force1`、`ctl_420_zero_force1`；断言不 fault/0 字节或明确 fault 地址 |
| F2 | blocker | 41C/420 只比较 16 B 头，源只有 64 B；0x400 B 全块与 `out+0x1230→+0x800` 未验证 | 用 0x400 B 源图案（每 16 B 不同）覆盖 41C/420；全块逐字节比较；420 设非零 `out+0x1230` 表，验证 `+0x800` |
| F3 | medium | `results.json` 是裸 list，缺 `model/summary`；报告 §6 的复现命令不能重建被审文件 | 统一 bench.py 输出结构；重跑并提交新的 results.json；报告 §6 写真实命令 |
| F4 | low | 报告说「门关 10 例 ISP 0 字节」，但 17 例中还有 1 个「门开 + 坏指针」写 3584 非零字节；表述易被读成所有非门开都 0 | 在 §3 表格/正文区分「gate-off 10」「pointer-bad 1」「gate-on legal 6」 |
| F5 | low | `isp_written_bytes` 是「非零字节数」不是「写入字节数」；HSL 十块实际写 5120 B，结果显示 3584（后六块高 16 位为 0） | 改名 `nonzero_bytes` 或同时给 `bytes_written=5120`；报告注明 |

---

## 6. 最小修复后的复验命令（建议）

```bash
python .tmp/t196/bench.py
python - <<'PY'
import json
d=json.load(open('.tmp/t196/results.json'))
assert isinstance(d,dict) and {'model','summary','cases'} <= d.keys()
assert d['summary']['cases']==17
# 新增 41C/420 用例必须在 cases 里，且 tone_c00/tone_400/tone_800 为完整 0x400 比较
PY
```

新增用例至少覆盖：

- 41C/420 `ptr=null`、`ptr=0x90000000`、`ptr=+1`；
- 41C/420 `ptr=0` 且 `force=1`、ctx bit0/1=0 → 不写；
- 41C/420 合法 0x400 B 表 → 全块逐字节；420 非零 `out+0x1230` → `+0x800` 全块；
- 41C/420 负控 `force=0`、ctx bit0/1=0。

---

## 7. 证据等级

- HSL 门：**libsim 动态 + stock 反汇编**；台架真实读回 ISP RAM 字节并逐字节比较；但 ISP 是 RAM，不是 MMIO。
- 41C/420：**部分 libsim 动态**（16 B 头），不构成 0x400 B 全块证据。
- 指针异常：libsim fault 记录；不改固件、不写卡。
