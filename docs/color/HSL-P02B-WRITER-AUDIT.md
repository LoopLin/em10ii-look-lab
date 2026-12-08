# HSL-P02B-writer-only 复审（t210）

**结论：FAIL。** 这个包确实做到了“一个 `em10_run` 进程四枪”，也没有 consumer/dst 预 poke；但 libsim 跑的是**五段桩直接串起来**，不是 stock writer `0x604AB437` 的命中路径。`W/M/N` 都是桩自己产生或回显的，不能拿来证明“writer 命中 + mask + 12 条 bit15”。另外，`N=03` 不是矛盾，但它只证明 H3 能数 12 条里被预置的 3 条，不证明 writer 写了 12 条；`mask` 写入是“读同一个槽再写回同一个值”的回显，不能证明 writer 计算出 mask。

审计对象：`build/HSL_P02B_W.BIN`（sha256 `c2eb2f447eeeba8cf39d402076ae7833574fe4eb87605e0cfc58534994cca4d6`，69,599,232 B）、`docs/color/HSL-P02B-WRITER.md`、`.tmp/hsl_p02bw/BUILD-NOTES.md`、`tools/verify_hsl_p02bw_sim.py`、`tools/build_hsl_p02bw.py`、`build/HSL_P02B_W.BIN.sim.json`、`build/HSL_P02B_W.allow.json`、`docs/color/HSL-P02B-CAPS.md`。只读复审，未写卡、未刷机、未改 BIN。

---

## 1. 静态与 caps

`verify_caps --pkg hsl_p02bw` 独立复跑：

```text
CAPS_OK 5/5
  stub_integrity      PASS  4 个带 tail 的钩：jmp 落桩、tail 回恢复点
  stub_region_legal   PASS  6/6（5 桩 + data）在 seg3
  sd_api_intact       PASS  6/6 fileif_* 未变
  no_out_of_scope     PASS  block0 895B/81 runs 全在 7 段白名单
  hsl_p02bw_layout    PASS  5 钩 + 5 桩（193/95/118/74/246）+ 35B HX + 2×96B 模板
```

BIN sha 与报告一致；H1..HW 的钩字节、桩头、H3 的 `fa11ac03` + `dff0d8` 都能复算。allow 的 7 段是 5 个钩 + code 857 B（0x605F2610..0x605F2969）+ data 272 B（0x605F2A00..0x605F2B10）。

**caps 文档没有更新到 t209**：`docs/color/HSL-P02B-CAPS.md` 顶部仍是 t202 的 `9d9e1c89…` 与 H1 195/H2 125/H3 129 等旧尺寸；文末只有 t207 rebuild，没有 t209 的 `c2eb2f44…`、193/95/118/74/246、code 761+96=857 B。任务要求查“caps 顶部 sha/尺寸是否新包”，答案是否定的。caps **profile** 本身已加 `hsl_p02bw`，但文档表没同步；这会让后来者按旧钩表复核，属于可操作的验收缺口。

---

## 2. 同一进程四枪：成立；但跑的是桩链，不是 writer

### 2.1 进程连续性成立

`tools/verify_hsl_p02bw_sim.py` 只在 `:194` 调一次：

```python
r = subprocess.run(cmd, capture_output=True, text=True)
```

`cmd` 是 `tools/em10_run.py --image ... --pc 0x605F3800 --stop ...`。没有 `run_case()` 之类的逐枪 subprocess，也没有把上一枪 data 区 poke 进下一枪。`sim.json` 的 `shots=4`、`state=04000000` 与 `lines` 四行也支持这一点。**这一项通过。**

### 2.2 但 driver 直接跳桩，stock writer 从未执行

`driver_asm()` 的入口是：

```python
parts = ['\t.text', '\t.globl _start', '_start:',
         _imm32('a0', OBJ), _imm32('a2', OBJ), _imm32('a3', CTX),
         _jmp('H1')]
```

见 `tools/verify_hsl_p02bw_sim.py:81-83`。`_jmp('H1')` 的占位符在 `:145-148` 被回填到：

```python
tgt = ADDRS[tag] if tag in ADDRS else _label_addr(drv, tag)
```

`ADDRS['H1']` 是**桩地址 0x605F2610**，不是 stock 钩点 0x604AB1C7。随后：

- `t1`（`:85-86`）设 `a1=OUT`、`d1=*(OUT+0x3C4)`、`a3=OUT`，然后 `_jmp('H2')` 到桩 0x605F26D1；
- `t2`（`:88`）设 `a1=OUT`、`d0=0xd00`，`_jmp('H3')` 到桩 0x605F2730；
- `t3`（`:90`）设 `a0=LIST`，`_jmp('H4')` 到桩 0x605F27A6；
- `t4`（`:92`）设 `a0=OUT`，`_jmp('HW')` 到桩 0x605F27F0。

五个桩的尾部又被 `TAILS`（`:52-53`）和 `main`（`:152-158`）改写成 `jmp t1..t5`：

```python
TAILS = {n: ADDRS[n] + SIZES[n] - 5 for n in ('H1', 'H2', 'H4', 'HW')}
TAILS['H3'] = ADDRS['H3'] + SIZES['H3'] - 7
...
img[site - bld.BASE] = 0xDC
img[site + 1:site + 5] = (dest_addr - site).to_bytes(...)
```

所以每个桩原本的 `jmp RES_H1` / `jmp RES_H2` / H3 的 `ret` 都被改成 `jmp tN`，**没有任何一条路径回到 stock writer**。stock 的 0x604AB1C7 / 0x604AB4AE / 0x604AB579 在 libsim 中一次也没有执行；它们只在静态字节检查与 `patch_check --jump` 里出现。

### 2.3 因此 `W/M/N` 不是 writer 输出

- `W`：H2 桩在 `build_hsl_p02bw.py:176-177` 直接把 ASCII `'1'` 写进模板 W 位；H3 桩在 `:222-223` 也写。它标记“桩跑了”，不是“writer 命中了”。
- `M`：`t1` 先从 `OUT+0x3C4` 读 `d1`（`verify:85`），H2 桩再 `mov d1,(964,a1)` 写回同一个 `OUT+0x3C4`（`build:190`）。这是**读同一个槽再写回同一个值**；`M=07DF` 是 `:172` 预置的，`M=1234` 是 shot4 driver 在 `:113-114` 写入的，H2 只是把它抄回去。它不能证明 writer 计算了 mask，也不能区分“写对”与“根本没写”。
- `N`：H3 桩 `build:204-214` 做 `add 0x2a4,a1`，`mov 12,d0`，循环 `btst 0x8000` 并计数；它只**读**记录区，**不写** bit15。`N=03` 来自 harness `verify:177-179` 把前 3 条预置为 0x8000、其余 9 条为 0；不是 writer 写了 3 条，更不是写了 12 条。

所以：进程连续性通过，但“writer 命中 + mask + 12 条 bit15”这条主线不通过。

---

## 3. 关于 `N=03`：不是矛盾，但证据只到“数 3 条”

H3 的循环是明确的 12 次：

```asm
add 0x2a4,a1
clr d3
mov 12,d0
L3: mov (a1),d1
    btst 0x8000,d1
    beq 1f
    add 1,d3
1:  add 0x18,a1
    add -1,d0
    cmp 0,d0
    bne L3
```

见 `tools/build_hsl_p02bw.py:204-214`。所以 `N` 的语义是“12 条记录中 bit15 置位的条数”，不是“写 12 条”。`N=03` 与 harness 的 3 条预置完全一致，**不是文档矛盾**。

但证据边界要写清楚：

- 只测了 `3/12`；没有 `0/12`、`12/12`，无法区分“计数循环正确”与“边界/进位错误”。
- 记录是 harness 预置的；没有一条是 writer 写的。H3 只读，不能证明 writer 把 bit15 写进记录。
- 报告标题和 `BUILD-NOTES.md` 的“12 条 bit15”容易被读成“writer 写 12 条”；应改为“H3 对 12 条**已存在**记录做 bit15 计数；本包只布了 3 条”。

这不是“N=03 错了”，是“N=03 被用来证明的东西超过了它实际能证明的”。

---

## 4. `hit→hit / hit→miss / miss→hit` 与哨兵

四枪的行值本身成立：

| 枪 | 行 | 说明 |
| --- | --- | --- |
| shot1 | `W=1 M=07DF N=03 D=00010008 G=7 S=01` | 五桩链跑完，S=01 |
| shot2 | 同值，`S=02` | 同输入再跑，S 是差分（不是累积） |
| shot3 | `P=0 O=0 W=0 M=0000 N=00 D=00000000 G=0 S=00` | 纯哨兵 |
| shot4 | `W=1 M=1234 N=03 D=00020004 G=7 S=04` | driver 在 shot 内改输入，S=04 |

`sim.json` 的 `lines`、`checks_passed=7/7`、`shots=4` 与上表一致；`shot3` 的 `W=0/M=0/N=0/D=0/G=0` 说明哨兵没有被上一张污染，`D_CTX` 也在 HW 桩里清了（`build:300+` 的 `D_CTX` 清理段）。这部分作为“哨兵/差分/状态机”证据是成立的。

但“hit→miss”不是自然 miss 路径：`driver_asm` 的 `n3` 直接 `_jmp('HW')`（`verify:110-111`），只跑 HW 桩，不跑 H1..H4；它证明“HW 单独跑会打印哨兵”，不证明“标准 shot 在未命中时自然只走 HW”。同样，shot4 的“miss 后 hit”是 driver 重新从 H1 桩开始，不是 stock 路径从 miss 自然回到 hit。作为状态机测试可以，作为“自然重定向”不成立。

---

## 5. §5.4.1 五栏表与 om-emu

`docs/color/HSL-P02B-WRITER.md` 第 77-85 行确实有五栏：

| 栏 | 核对 |
| --- | --- |
| 静态 | 有钩字节、H2 writer 地址、H3 7 B 窗口、falsifier；通过 |
| libsim | 有桩、ctx/out/ds、输入、期望/actual；但“四枪”被写成 writer 证据，实际是桩链；需降级表述 |
| om-emu | 明确“本轮未跑”，并写 t208 已证会话进不到 HSL 链、不能拿 0 命中当反证；边界诚实 |
| 五门 | 只写安全放行（MODEL/STUB/audit/patch_check/second_verify/CAPS），没有写“语义已证”；正确 |
| 真机 | 明确未做，并写剩余未知；正确 |

表本身齐全，om-emu 边界也写了，这是本包相对 t207 的改进。问题不在“缺表”，在 libsim 栏把**桩链**写成了 writer 行为；按 §5.4.1 的“仪表必须能区分没执行/执行了但值不对/值对了但没消费”，本包的 `W/M/N` 不能区分“writer 没执行”与“writer 执行了但值不对”，因为 writer 根本没进路径。

---

## 6. `sim.json` 逐 case 证据

`build/HSL_P02B_W.BIN.sim.json` 有：

- `closed: true`
- `shots: 4`
- `case_names`: `shot1_hit`, `shot2_hit_hit`, `shot3_miss`, `shot4_hit_after_miss`
- `checks_passed: 7`, `checks_total: 7`
- `lines`: 四行完整值
- `state: "04000000"`

这比 t208 的 `checks_passed:null` 好；但 `checks_passed` 仍是聚合值，sidecar 没有每 case 的 expected/actual/check 名映射。7 条检查里，`sim.ring_captured`/`sim.state4` 是全局，`shot1.line`/`shot2.line`/`shot3.sentinel`/`shot3.W0`/`shot4.line` 分别对应行；没有“shot2 的 S 差分”独立 check 名，也没有“shot3 D_CTX 清”独立 check。作为最小 sidecar 可接受，但“逐 case 有证据”只能算部分。

---

## 7. 发现清单

| id | 严重度 | 问题 | 必须修复 |
| --- | --- | --- | --- |
| F1 | blocker | libsim 直接调用五段桩（`driver_asm` `_jmp('H1')`，`TAILS` 改写桩尾为 t1..t5），stock writer 0x604AB437/0x604AB4AE/0x604AB579 从未执行；`W/M/N` 是桩产生的，不能证明 writer 命中 | 从 stock 入口/调用者进入，让 0x604AB437 真正执行到 H2/H3；或明确把本包降级为“桩级单元测试”，不再声称 writer 命中。至少要有一个从 stock 到 hook 的路径用例 |
| F2 | blocker | `M` 是回显：`t1` 从 OUT+0x3C4 读 d1，H2 写回同一地址；shot1 的 07DF / shot4 的 1234 都是预置输入，不能证明 writer 计算或写入 mask | 用与输入不同的可区分值，或让 writer 从独立字段推导 mask；断言写入值 ≠ 预置值/输入值 |
| F3 | high | `N=03` 只证明 H3 数了 12 条中被 harness 预置的 3 条；H3 只读记录，不写 bit15；没有 0/12、12/12 边界；报告“writer 写 12 条 bit15”措辞过强 | 明确 N 是“已有记录的 bit15 计数”；增加 0/12、12/12、非 0x18 步长等边界；若要证 writer 写记录，需让 writer 真正写记录后再由 H3 读 |
| F4 | high | `docs/color/HSL-P02B-CAPS.md` 顶部仍是 t202 旧 sha `9d9e1c89…` 与旧尺寸，没有 t209 的 `c2eb2f44…`、193/95/118/74/246、857 B；caps 文档未随新包更新 | 更新顶部 sha/尺寸表，或明确“顶部为 t202 历史，t209 见新节”；在 caps 文档加 `hsl_p02bw` 的 5/5 记录 |
| F5 | medium | “hit→miss”不是自然 miss：driver 的 n3 直接 `_jmp('HW')`，只跑 HW 桩；哨兵是纯的，但未证明标准 shot 在未命中时自然只走 HW | 增加一个从 stock 路径自然未命中的 miss 用例，或把“仅 HW 桩”写成边界而非“自然 miss” |
| F6 | low | `docs/color/HSL-P02B-WRITER.md:18` 写 code 区 `0x605F2610..0x605F28C9`（761/1008 B），与实际 `0x605F2610..0x605F2969`（857 B，含 96 B 模板）不一致；`allow` 与 caps 都是 857 | 改为 0x605F2969 / 857 B，或拆成“桩 761 B + 模板 96 B” |
| F7 | low | `sim.json` 的 7 条 checks 是聚合值，没有 per-case expected/actual/check 名；`shot2` 差分、`shot3` D_CTX 清没有独立 check | 在 sidecar 增加 per-case `checks: [{name, expected, actual, passed}]` |
| F8 | low | 任务写 `s1–s6`，包只有 4 枪（hit/hit/miss/hit）；`case_names` 也只有 4 个 | 明确本包覆盖 4 枪；若任务确需 6 枪，补第 5/6 枪（例如 12/12、0/12 或两次 miss） |

---

## 8. 判定

- 单进程：**通过**（一次 `subprocess.run`，四枪，sidecar shots=4）。
- 无 consumer/dst 预 poke：**通过**（本包没有 consumer 钩；预置的是 out/ctx/list 输入，不是 dst）。
- writer 命中：**不通过**（F1：桩链绕过 stock writer）。
- mask 写入：**不通过**（F2：回显，不是独立写值）。
- 12 条 bit15：**部分/不通过**（F3：只数 3 条预置记录，H3 只读不写）。
- 哨兵/D_CTX：**通过**（shot3 纯哨兵，D_CTX 清理在 HW 桩内）。
- 五栏表：**齐全**；om-emu 边界诚实。
- 五门：**只作安全放行**，默认 release 9/11 未放宽，正确。
- caps 文档：**未更新到新包**（F4）。
- 真机：未验，报告已写明。

**总判定：FAIL。** 静态布局、caps profile、单进程状态机与哨兵是成立的；但 t210 的核心验收项“writer 命中 + mask + 12 条 bit15”没有被证明。修 F1/F2/F3 后重新提交；F4 必须随包更新文档。

---

## 9. 复现命令

```bash
python tools/verify_caps.py --bin build/HSL_P02B_W.BIN --pkg hsl_p02bw
# CAPS_OK 5/5；默认 profile 仍应 9/11 FAIL

# 看单进程四枪（会重写 .tmp/hsl_p02bw/sim_raw.json 与 build/HSL_P02B_W.BIN.sim.json）
python tools/verify_hsl_p02bw_sim.py

# 看“桩链”而非 stock：
sed -n '79,160p' tools/verify_hsl_p02bw_sim.py
sed -n '159,238p' tools/build_hsl_p02bw.py

# 看 caps 文档顶部仍是旧 sha
sed -n '18,31p' docs/color/HSL-P02B-CAPS.md
```

未写卡、未刷机、未改 BIN；本报告只读复审。
