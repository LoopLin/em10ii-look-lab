# W3 v3 复审（t230）

- 任务：t230「复审 W3 v3：代码岛、模型矛盾与判据」；只审设计，不构建。
- 对象：`docs/color/HSL-W3.md`（127 行 / 9,594 B）、`build/HSL_W3.model.json`、`docs/color/HSL-W3-ISLAND-SCAN.md`、`tools/check_w3_island.py`。
- 结论：**FAIL**。岛四项检查和负向测试真实可跑，model #3/#4 的数值矛盾已消除；但 §8 仍没有 §5.4.1 要求的五栏证据表（硬规则直接打回），且主代码岛 240 B 小于设计自己估算的 0x110，`--len 0x110` 被 stock 非零字节拒绝——主岛与“240 B 足够”的说法不成立。

## 1. 四工具证据表（本次复审）

| 栏 | 本次结论 / 证据 |
| :-- | :-- |
| **静态** | 岛地址、stock 字节、allow 重叠、model #3/#4、n≥N 下界、U8/F7、HW/HX 窗口与门均已逐项核对；两处 blocker/高项见 §3。 |
| **libsim** | 未跑。t229 是设计，不构建 BIN；本任务不要求 libsim，不能把设计当模拟通过。 |
| **om-emu** | 未跑。设计阶段没有补丁镜像；om-emu 的 HLE 边界不能替代本设计验证。 |
| **五门** | `model_gate.py`：`MODEL_OK HSL_W3.model.json 预测 10 / 可观测 5`；`check_w3_island.py` 主岛/备选/数据岛均 exit 0，旧岛 exit 1。没有构建，故无 STUB/audit/patch_check/second_verify/CAPS 结果。 |
| **真机** | 无。未构建、未写卡、未刷机。 |

## 2. 通过的检查

- **主岛四项检查（240 B）**：`0x605F2360..0x605F2450`，`stock_all_zero=True`、`imm32_refs=0`、`func_starts_inside=0`、`allow_overlaps=0`（146 条区间 / 26 个 allow 文件），`in_code_segment 3=True`，exit 0。
- **备选岛（312 B）**：`0x605D6D20..0x605D6E58` 四项同样全过，exit 0。
- **负向测试真实拦截**：旧岛 `0x605F2600..0x605F2710` 返回 `allow_overlaps=28`、`RESULT=REJECT`、exit 1；不是口头声明。
- **model #3/#4**：`#3` 为“仅 Natural / 非 ART = 0.0”，`#4` 为“仅 ART = 1.0”；两集合互斥，原数值矛盾已消除。
- **n/N**：已删除“1.0±1.0”，改为“n 终值 ≥ N 的会话比例 = 1.0”；可被 n<N 的会话证伪，且保留 (n,N,n−N) 三元组。
- **U8**：首行哨兵已从硬预测移到 §9 未证假设，并给出 F7 判据（首行 I>0 或 X≠FFFFFFFF 即假设破）。
- **HW/HX**：HW 8 B（`43 1C F1 D0 FA C0 BC 00`，patch `DC rel32 CB CB CB`，重放 3 条，返回 `0x604F8F56`）；HX 9 B（`47 04 82 92 27 4C 39 F1 7B`，patch `DC rel32 CB 00 00 00`，重放 5 条，返回 `0x60483212`）；X/O 段内、对齐、末端门均在 §3 保留。

## 3. Findings

### F1 — blocker：§5.4.1 五栏证据表缺失

`docs/color/HSL-W3.md` §8（第 105–111 行）只有 5 条编号验证计划，没有“静态 / libsim / om-emu / 五门 / 真机”五栏表。`docs/color/HSL-W3-ISLAND-SCAN.md` 也没有这张表。  
`docs/WORK-LAW.md` §5.4.1：缺表或把门禁过写成语义过，复审直接打回。

**requiredFix**：在 `HSL-W3.md` 增加 §5.4.1 五栏表；libsim/om-emu 如实写“设计阶段未跑及原因”，不得写成已通过；真机栏写“无”。

### F2 — high：主代码岛 240 B 装不下设计自己的 0x110 估算

`docs/color/HSL-W3.md:53` 自己写：HX ≤0x38 + HW ≤0xA8 + 写手 35 B，合计 **≈0x110=272 B……超 240 B**；`:54` 因此说“若预算 >240 B 整体迁备选岛”。  
但 `docs/color/HSL-W3-ISLAND-SCAN.md:103` 又写“240 B 预算对 v3 足够”，同一句后面仍写“≈0x110；若超，迁”——自相矛盾，且算术也不一致（0x38+0xA8+0x23 = 0x103，不是 0x110）。

实测：  
`python tools/check_w3_island.py --island 0x605F2360 --len 0x110`  
→ `stock_all_zero=False`，首个非零偏移 `0x605F2450..0x605F2457`，`RESULT=REJECT`，exit 1。  
而 `--len 0xF0` 才 exit 0。即主岛只能容纳 240 B，按设计自己的估算必须迁备选岛；当前“主岛 240 B”只是条件性方案，不是已证可用的布局。

**requiredFix**：二选一并在文档中定稿——  
1. 直接把备选岛 `0x605D6D20..0x605D6E58`（312 B）定为主岛，重跑四项检查并更新 model/scan；或  
2. 给出精确到字节的代码布局（≤240 B）并用构建产物/`check_w3_island.py --len 0xF0` 证明；不能再用“≈0x110 但 240 足够”的表述。  
同时修正 scan 文档第 103 行的矛盾句。

### F3 — low：`check_w3_island.py` 的 `in_code_segment` 只是地址范围，不是装载证明

工具第 110 行只判 `CODE_LO <= island and island+length <= CODE_HI`，不调用 `check_stub_region.py` / 段装载表。当前 `0x605F2360` 在 `docs/map/exec-map.md` 的 seg3 `[0x603F0000,0x60662000)` 内，静态上是被拷贝的，因此不是本次 blocker；但工具输出容易被误读成“可执行已证”。建议在 BUILD-NOTES 明确：`in_code_segment` ≠ 装载/可执行证明，构建前另跑 `check_stub_region.py`。

## 4. 实际命令与结果

```text
python tools/check_w3_island.py --island 0x605F2360 --len 0xF0
  stock_all_zero=True; imm32_refs=0; func_starts_inside=0; allow_overlaps=0; RESULT=OK; exit=0

python tools/check_w3_island.py --island 0x605F2360 --len 0x110
  stock_all_zero=False (0x605F2450..2457 非零); RESULT=REJECT; exit=1

python tools/check_w3_island.py --island 0x605F2600 --len 0x110
  allow_overlaps=28; RESULT=REJECT; exit=1

python tools/check_w3_island.py --island 0x605D6D20 --len 0x138
  stock_all_zero=True; imm32_refs=0; func_starts_inside=0; allow_overlaps=0; RESULT=OK; exit=0

python tools/check_w3_island.py --island 0x605F2250 --len 0x110
  stock_all_zero=True; imm32_refs=0; func_starts_inside=0; allow_overlaps=0; RESULT=OK; exit=0

python tools/model_gate.py --model build/HSL_W3.model.json
  MODEL_OK HSL_W3.model.json 预测 10 / 可观测 5; exit=0
```

## 5. 结论与下一步

- **FAIL**：F1 是硬规则 blocker；F2 是主岛布局的高项。二者修完后可重审；岛工具本身和负向测试通过，不需要重做。
- 未构建 BIN、未写卡、未刷机；t230 不产生任何固件补丁。
