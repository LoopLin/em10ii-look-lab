# HSL-P02B-rev 复审（t208）

**结论：FAIL。** 包本身是只读探针，静态布局与五门安全放行基本成立；但 t208 要求的两条核心证据不成立：

1. `s1–s6` **不是同一模拟器进程多枪**，而是同一 Python 校验器里逐钩、逐枪启动多个 `em10_run.py` 子进程，靠把上一枪的 data 区 poke 进下一枪来“续接”。这仍是拼接，不是单进程多枪。
2. `C` 元组不是 consumer 真证据：校验器在跑 CC 前先把 `dst+0x3F8/+0x34/+0x38` poke 成期望值，CC 只是把这些合成值读出来；它证明“CC 桩被调到、能读到 a0 指向的字段”，不证明 consumer 写了这些字段，更不证明 ISP 消费。
3. 此外，t207 的报告没有按 `docs/WORK-LAW.md §5.4.1` 给出“静态 / libsim / om-emu / 五门 / 真机”四工具证据表；只有 `BUILD-NOTES.md` 的散文条目。按 §5.4.1 的硬规则，这张表缺失本身就不能算完成。

审计对象：`build/HSL_P02B.BIN`（sha256 `84573a7f64195864f5b18d86957a366d5d35108db1800511f840156d6d74d90c`）、`.tmp/hsl_p02b/BUILD-NOTES.md`、`build/HSL_P02B.BIN.sim.json`、`tools/verify_hsl_p02b_sim.py`、`build/HSL_P02B.model.json`、`docs/color/HSL-P02B-CAPS.md`。只读复审，未写卡、未刷机、未改包。

---

## 1. 独立复算（静态）

用 `tools/build_hsl_p02b.py` 的 `BASE=0x60021020` 解析 BIN payload，实测：

| 项 | 结果 |
| --- | --- |
| `sha256(BIN)` | `84573a7f64195864f5b18d86957a366d5d35108db1800511f840156d6d74d90c`，与报告一致 |
| payload sha256 | `fa0da1a7030f8ca6230db77faeb8ec92395ab940b4c2399761a26152dff0a319`，与报告一致 |
| H1 0x604AB1C7 | `dc49741400cbcbcb` → 0x605F2610，OK |
| H2 0x604AB4AE | `dc00721400cb` → 0x605F26AE，OK |
| H3 0x604AB579 | `dcb4711400cbcb` → 0x605F272D，OK |
| H4 0x604789CF | `dcdf9d1700cbcbcb` → 0x605F27AE，OK |
| CC 0x604790A2 | `dc62971700cb` → 0x605F2804，OK |
| HW 0x604F8F4E | `dc0f990f00cbcbcb` → 0x605F285D，OK |
| 代码区 | 0x605F2610..0x605F29DC，972 B；0x605F29DC..0x605F2A00 全 0 |
| H3 全桩 sha256 | `136048dd4e45d6bda761324a05474ee72b8eabde3850e73d7a6bf01696f8bda8`，与 caps 断言一致 |
| H3 尾 7 B | `fa05ac03dff0d8`，与 caps 断言一致 |

复算命令：

```bash
python - <<'PY'
import sys, hashlib, struct
sys.path.insert(0,'tools')
import oly_container, build_hsl_p02b as bld
p=oly_container.parse(open('build/HSL_P02B.BIN','rb').read())[0].payload
print(hashlib.sha256(p).hexdigest())
for n,site,ln,dst in [('H1',0x604AB1C7,8,0x605F2610),('H2',0x604AB4AE,6,0x605F26AE),
                     ('H3',0x604AB579,7,0x605F272D),('H4',0x604789CF,8,0x605F27AE),
                     ('CC',0x604790A2,6,0x605F2804),('HW',0x604F8F4E,8,0x605F285D)]:
    o=site-bld.BASE; g=p[o:o+ln]
    print(n,g.hex(),hex(site+struct.unpack('<i',g[1:5])[0]),'OK' if site+struct.unpack('<i',g[1:5])[0]==dst else 'BAD')
print(hashlib.sha256(p[0x605F272D-bld.BASE:0x605F272D-bld.BASE+129]).hexdigest())
PY
```

结论：**静态布局通过**。hook 全落桩、H3 全桩 sha 与 caps 代码一致、空隙为 0；这些数字可复查。

五门复跑：

```bash
python tools/verify_caps.py --bin build/HSL_P02B.BIN --pkg hsl_p02b
# CAPS_OK 5/5
python tools/verify_caps.py --bin build/HSL_P02B.BIN
# CAPS_FAIL 9/11（默认 release 未放宽）
```

`hsl_p02b` 的 5 项均 PASS；默认 profile 9/11 FAIL，说明没有把默认门放宽。五门只作安全放行，这一点报告写得正确。

---

## 2. §5.4.1 四工具证据表逐项核对

| 栏 | §5.4.1 要求 | t207 实际 | 判定 |
| --- | --- | --- | --- |
| 静态 | 结论、地址/字节、候选钩点、falsifier；说不清写“未证” | hook 地址/长度、H3 字节、payload sha 都有；`model.json` 有 falsifier；但报告正文没有按表汇总，静态结论散在 `BUILD-NOTES.md` | 部分；数字真，表格缺 |
| libsim | 哪个桩/入口、造什么 ctx/out/ds、输入、期望、实际；必须有 miss 与 hit 区分 | 有 8 个 case 名称、代表行、sentinel/hit/miss 对比；但**不是单进程多枪**，且 sidecar `checks_passed:null`，没有逐 case 的输入/期望/实际 | **不成立**（见 F1/F4） |
| om-emu | 场景/模式/菜单、注入什么、期望哪个字段变；跑不到写“跑不到及原因”，不能拿 0 命中当反证 | 本包未跑；报告写“此前会话 4.78M 条指令 0 命中 APP1 写手”。已公开的 `docs/color/OMEMU-DYNAMIC-PROBE.md` 记录的是 5.12M/10.68M/10.06M/5.77M 四个场景，均 0 命中，且明确 HLE 不执行该段。边界方向诚实，但 4.78M 这个数字没有对应产物 | 部分；数字需订正 |
| 五门 | 只写安全放行（MODEL/STUB/audit/patch_check/second_verify/CAPS） | `MODEL_OK 5/2`、`STUB_OK×6`、`audit [OK] hook=8414`、`patch_check --run ALL PASS`、`--jump 6/6`、payload diff 1066 B 区外 0、`second_verify` PASS、`CAPS_OK 5/5`；默认 9/11 未放宽 | 通过；但 `hsl_p02b_check.json` 只存 inserts/reaches，不存 ALL PASS 原始输出 |
| 真机 | 只写“离线还剩哪个未知、这次确认什么” | 明确真机未验，H3 ret 字节等价、C 元组不证 ISP | 边界写得对；但 C 元组的“consumer”定性错（见 F2） |

**表本身缺失**：`BUILD-NOTES.md` 没有这张五栏表，只有“尺寸/门禁/残余风险”三段。按 §5.4.1 “没有这张表……不接、不审、不算完成”，这是独立于技术证据的流程性 FAIL。

---

## 3. `s1–s6` 是否同一进程多枪

**不是。** `tools/verify_hsl_p02b_sim.py` 的 `run_case()` 每次调用都执行：

```python
subprocess.run([sys.executable, str(ROOT / 'tools' / 'em10_run.py'),
                '--image', str(img), '--pc', hex(pc), '--stop', hex(stop), ...])
```

见 `tools/verify_hsl_p02b_sim.py:57-79`。`run_shot()` 里的每一步（H1、H2、H3、H4、CC、HW）都调用 `run_case()`，见 `:166-195`；每一步都是新的 `em10_run.py` 进程，重新加载同一 payload，并把上一枪的 data 区用 `--poke` 写进新进程：

```python
pokes = [(DATA, base if not steps else data_of(steps[-1]))] + extra
```

见 `:167`。`s3_hit_miss` 还是单独再跑一次 HW（`:269-283`），`s4` 再起一整组新进程（`:286-293`）。所以数据连续性来自“上一进程输出 → 下一进程 poke”，不是同一 CPU/模拟器会话里的多枪。

这正好是 t193 审过的 F7“libsim 不是一张图的连续序列”的同一个问题；t207 把“重置 D_CNT”改成了“自然序列”，但**没有把多枪放进同一进程**。`BUILD-NOTES.md` 说“libsim 因此改跑自然序列”，这句话只能说明数据接续，不能说明同进程。

因此：**t208 的“同一进程多枪”验收项不成立**。

---

## 4. `C` 元组是不是 consumer 真证据

**不是。** 校验器在跑 CC 前先设置：

```python
step('cc', ADDRS['CC'], bld.RES_CC, {'A0': dst, 'A1': out, 'D1': 0},
     [(dst + 0x3F8, f3f8.to_bytes(4, 'little')),
      (dst + 0x34, ph.to_bytes(4, 'little')),
      (dst + 0x38, pl.to_bytes(4, 'little'))])
```

见 `tools/verify_hsl_p02b_sim.py:187-191`（`newcases.py:32-36` 同）。CC 桩的汇编只做：

```asm
mov a0,(D_CCDST,a2)
mov (0x3f8,a0),d0
mov d0,(D_CC3F8,a2)
mov (0x34,a0),d0
mov d0,(D_CCPH,a2)
mov (0x38,a0),d0
mov d0,(D_CCPL,a2)
```

见 `tools/build_hsl_p02b.py:402-409`。它没有写 `dst`，只读 `a0=dst` 的三个字段并记录。`X=1` 只证明“CC 桩被调到”，`C1..C4` 只证明“读到了校验器预先放进去的合成值”。

所以 `BUILD-NOTES.md:27-28` 的“C 元组只证明 consumer 侧写入”仍然说重了：它连 consumer 侧写入都没有证明，只证明了 consumer 入口可以读到调用者给的字段。要证明 consumer 真写，至少需要让上游真实函数写 `dst`（而不是校验器 poke），或把 CC 的读与上游写用同一进程的调用链串起来。当前两者都没有。

---

## 5. `sim.json` 的可审计性

`build/HSL_P02B.BIN.sim.json`：

- `closed: true`
- `checks_passed: null`
- `cases: 8`
- `results` 只有 7 条代表行（`c1_line`、`c2_G`、`hit_line`、`hit2_line`、`miss_line`、`miss_then_hit_line`、`ctx_miss_line`、`nocc_line`）
- 没有每个 case 的输入、期望、逐项 check 名与 passed/failed

见 `build/HSL_P02B.BIN.sim.json:5,17,19-27`。`closed` 在 `verify_hsl_p02b_sim.py:314` 只是 `not errors`；它不是“8/8 项检查通过”的计数。仅凭 sidecar 不能复核 8 个 case，必须重跑 `verify_hsl_p02b_sim.py`；而重跑会覆写该 sidecar，且仍不是同进程多枪。这使“可复跑产物”这一项弱化。

---

## 6. om-emu 边界

报告说“本次重建未跑 om-emu；此前会话 4.78M 条指令 0 命中 APP1 写手路径”。已公开的 `docs/color/OMEMU-DYNAMIC-PROBE.md` 的记录是：

- base 5,119,314 条，0 命中
- menu1 10,684,414 条，0 命中
- scp 10,058,539 条，0 命中
- multi 5,773,538 条，0 命中
- 并明确 `0x6047/0x6048/0x604B` 三段从未执行，HLE 不执行该段

**边界方向是诚实的**：om-emu 不能证明/否定 HSL 段；不能拿 0 命中当反证。但“4.78M”没有对应产物或命令，和文档的 5.1M 不一致；应改成“历史 om-emu 会话（5.1M/10.6M 等）0 命中，且 HLE 不执行该段；本包未跑”。这是订正，不是把边界推翻。

---

## 7. 发现清单

| id | 严重度 | 问题 | 必须修复 |
| --- | --- | --- | --- |
| F1 | blocker | `s1–s6` 不是同一模拟器进程多枪；每步/每枪都是新的 `em10_run.py` 子进程，data 区靠 poke 接续，属于拼接 | 用同一模拟器进程连续跑 H1→H2→H3→H4→CC→HW（至少 hit→hit、hit→miss、miss→hit），保留同一进程的寄存器/内存；或明确降级任务要求，不能称“同进程多枪” |
| F2 | blocker | `C` 元组由校验器预先 poke `dst+0x3F8/+0x34/+0x38`，CC 只读；不证明 consumer 写，更不证明 ISP 消费 | 让真实上游写 `dst` 后再由 CC 读，或用同一进程调用链把“写→读”串起来；报告只能写“CC 入口可读合成字段” |
| F3 | high | t207 报告没有 §5.4.1 五栏证据表；按硬规则不能算完成 | 在报告顶部补“静态/libsim/om-emu/五门/真机”表，逐栏写结论、输入、期望、实际、边界 |
| F4 | medium | `sim.json` `checks_passed:null`，无逐 case 输入/期望/逐项结果；`closed=true` 仅 `not errors` | 让 sidecar 记录每个 case 的 checks 名称、expected、actual、passed；`checks_passed` 写真实 n/n |
| F5 | medium | om-emu 4.78M 数字与已公开 5.1M/10.6M 记录不一致，且本包未跑 | 改为“本包未跑；历史 om-emu 5.1M/10.6M 等 0 命中，HLE 不执行该段”，并给命令/产物 |
| F6 | low | `HSL-P02B-CAPS.md` 顶部仍写旧 sha `9d9e…`、H1 195/H2 125 等旧尺寸；t207 段在文末才订正 | 更新顶部表与 sha，或明确“顶部为 t202 历史，t207 见文末” |
| F7 | low | `WHITELIST0_HSL_P02B` 的注释目标仍是旧 0x605F26D3/0x605F2750/0x605F2827，值与实际 0x605F26AE/0x605F272D/0x605F2804 不一致 | 只改注释；不改断言值 |
| F8 | low | `newcases.py` 的 s5 仍期望 `S=0F`/C 哨兵，当前 verifier 是 `S=1E`/C 真值；该文件是临时补丁，易误导 | 删除或标注“历史草稿，以 verify_hsl_p02b_sim.py 为准” |

---

## 8. 判定

- 静态布局：**通过**（sha、hook、H3 全桩、空隙、caps 5/5 均可复算）。
- 五门：**仅安全放行通过**；默认 9/11 未放宽，正确。
- libsim 同进程多枪：**不通过**（F1）。
- consumer 真证据：**不通过**（F2）。
- §5.4.1 证据表：**缺失**（F3）。
- om-emu：边界方向对，数字需订正（F5）。
- 真机：未验，报告已写明；不作为本次失败理由。

**总判定：FAIL。** 本包不能在当前证据下称为“逐图有效性已证”；最多只能称为“静态布局通过、五门放行、libsim 合成序列的单点行为通过”。修复 F1/F2/F3 后重新提交复审。

---

## 9. 复现命令汇总

```bash
# 静态 sha / hook / H3
python - <<'PY'
import sys, hashlib, struct
sys.path.insert(0,'tools')
import oly_container, build_hsl_p02b as bld
b=open('build/HSL_P02B.BIN','rb').read()
p=oly_container.parse(b)[0].payload
print('bin', hashlib.sha256(b).hexdigest())
print('payload', hashlib.sha256(p).hexdigest())
for n,site,ln,dst in [('H1',0x604AB1C7,8,0x605F2610),('H2',0x604AB4AE,6,0x605F26AE),
                     ('H3',0x604AB579,7,0x605F272D),('H4',0x604789CF,8,0x605F27AE),
                     ('CC',0x604790A2,6,0x605F2804),('HW',0x604F8F4E,8,0x605F285D)]:
    o=site-bld.BASE; g=p[o:o+ln]
    d=struct.unpack('<i',g[1:5])[0]
    print(n,g.hex(),hex(site+d),'OK' if site+d==dst else 'BAD')
print('H3', hashlib.sha256(p[0x605F272D-bld.BASE:0x605F272D-bld.BASE+129]).hexdigest())
PY

# 五门
python tools/verify_caps.py --bin build/HSL_P02B.BIN --pkg hsl_p02b
python tools/verify_caps.py --bin build/HSL_P02B.BIN

# 同进程问题：直接看
grep -n "subprocess.run\|def run_case\|def run_shot\|run_case(" tools/verify_hsl_p02b_sim.py
```

未写卡、未刷机、未改 BIN；本报告只读复审。
