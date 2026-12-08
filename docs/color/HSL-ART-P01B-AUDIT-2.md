# HSL-ART-P0.1B-rev 复审（t194 / miss→hit 与 model notes）

审计对象：`build/HSL_ARTP01B.BIN`，sha256 `54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c`（69,599,232 B）。
审计时间：2026-11-26。范围：仅只读静态 + libsim 复核；未写卡、未刷机、未改包。

## 0. 结论

**FAIL（证据层；包本身未发现运行时缺陷）。**

**唯一 blocking：F1 —— `hs_miss_then_hit` 不是“同一机器连续序列”，仍是两次 `em10_run` 的数据拼接。**

- `tools/verify_hsl_artp01b_sim.py:267-323` 里先 `r1 = run_case(..., p1)`，再 `p2[bld.DATA] = bytes(d1)`、`r2 = run_case(..., p2)`。
- `run_case`（同文件 `:106-133`）每次都启动一个独立的 `tools/em10_run.py` 子进程（`subprocess.run`，独立 `--pc/--stop/--poke`）。
- 因此第二次 H-S 是**新进程**、新 PC/SP/寄存器，只是把第一次写出的 0x110 B data 区搬过去；不是同一 CPU 上连续执行两次 H-S，也没有两次之间的 stock 代码。
- 这正是任务要求排除的“数据拼接”。`S_CNT=2` 只能证明两段数据状态可叠加，不能证明同一机器连续两次进入 H-S。

**F2 high（模型文字与 F1 同源）**：`build/HSL_ARTP01B.model.json` 的 `notes.deviations D8` 写“同一镜像上的两次 H-S，第二次以第一次留下的 data 为初始状态（**不是数据拼接**）”，`audit_response.F4` 写“**同一机器上的连续两次 H-S**”。这两句与 `run_case` 实现不符，必须改。

**已通过的部分**：

- `notes.status` 指 `build/HSL_ARTP01B.BIN` + 正确 sha；`notes.layout` 的 194/88/79/55/232、0x2600/0x26D0/0x2750/0x27D0/0x2830、DEC2 0x2918、HX 0x2931、TBL 0x2954、TPL 0x29A0 与实际一致；`verified_by.libsim` 12 cases/180 checks 与 sidecar 一致。
- H-CC 实际反汇编只写 `+0x48`（CC_CNT）、`+0xFC`（CC_DST）、`+0x100`（CC_OUT），**不写 +0x4C（S_CNT）/ +0x50（slot0）**；`hcc_hit` / `hs_then_hcc` 运行时断言 S_CNT 与 6 槽不被改。F1（t182）确实已修。
- H-S 白名单门与 S 记录/S_CNT“每次命中都写、miss 只写 S/S_CNT”成立；`hs_miss` 的 ring/ROT 不动。
- 门禁：MODEL_OK 14/6、audit [OK]、patch_check --run ALL PASS、CAPS hsl_artp01b 5/5、libsim 180/180；shadow 未变。

## 1. 关键代码证据

```text
# tools/verify_hsl_artp01b_sim.py:267-323（节选）
p1 = obj_pokes(filter_=FILTER_MISS)
p1[bld.D_ROT] = 0
p1[bld.D_SCNT] = SCNT0
p1[bld.D_TBL] = MARK
r1 = run_case('hs_miss_then_hit_a', bld.STUB_HS, bld.RES_HS, regs, p1)
...
p2 = obj_pokes(filter_=FILTER)
p2[bld.DATA] = bytes(d1)          # ← 只搬 data，不搬 CPU 状态
r2 = run_case('hs_miss_then_hit_b', bld.STUB_HS, bld.RES_HS, regs, p2)
```

`run_case` 每次 `subprocess.run([... em10_run.py ...])`；两次 `run_case` 之间没有共享模拟器进程。故：

- 不是“同一机器连续”；
- 第二次的 PC/SP/寄存器是重新初始化的；
- 两次之间没有 stock 代码，也没有真实中断/调度穿插；
- 只能证明“把第一次 data 交给第二次，第二次行为符合预期”。

## 2. Model 复核

`build/HSL_ARTP01B.model.json`：

- `notes.status`：`built (simulator-only); BIN=build/HSL_ARTP01B.BIN sha256 54b2...` ✅
- `notes.layout`：实际桩地址/大小 ✅
- `notes.sha256`：54b2… ✅
- `notes.exif_template`：`AP1 n=01 S=1 D=0 O=61E03000 ...`，是 `hs_miss_then_hit` 写手后的实际行 ✅
- `verified_by.libsim`：12 cases / 180 checks ✅
- `notes.deviations D8` 与 `audit_response.F4`：**“不是数据拼接 / 同一机器连续”不成立** ❌
- `notes.layout` 的 data 细分 `+0x48 计数 / +0x4C S_CNT / +0x50 对象表 / +0xFC/+0x100 / +0x104 filter 表` ✅

## 3. H-CC 计数槽复核

实际 H-CC stub（0x605F27D0..0x605F2806）反汇编：

```text
0x605F27DB mov 0x605F2A00,a2
0x605F27E1 mov (72,a2),d0
0x605F27E4 add 0x1,d0
0x605F27E6 mov d0,(72,a2)      ; +0x48 CC_CNT
0x605F27E9 mov a0,(252,a2)     ; +0xFC CC_DST
0x605F27ED mov a1,(256,a2)     ; +0x100 CC_OUT
```

没有 `+0x4C` / `+0x50` 写。运行时 `hcc_hit`、`hs_then_hcc` 断言：

- `S_CNT` 保持 `0x1234` / `SCNT0+1`；
- 6 个 slot 保持（`slot0=OBJ`，后 5 个 0）；
- `+0x48/+0xFC/+0x100` 分别等于 1/DST/OUT2。

t194 的“9 种编码全不命中”在 verifier 的 static 列表里实际只有 8 种（`f8724c/f8324c/f8124c/f87250/f83250/f81250/fa3a50/fa3650`），第 9 种未在代码里；不过实际 H-CC 反汇编已确认没有 +0x4C/+0x50 写，因此这不构成运行时缺陷，只是**文字不精确（F3 low）**。

## 4. 门禁复核

| 命令 | 结果 |
| :-- | :-- |
| `sha256sum build/HSL_ARTP01B.BIN` | `54b2069c...dc4cb4c` |
| `python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN` | MODEL_OK 14/6 |
| `python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN` | `[OK] len=69,599,232 hook=8414`，matrix unchanged |
| `python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json` | ALL PASS |
| `python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN` | CAPS_OK 5/5 |
| `python tools/verify_hsl_artp01b_sim.py` | 180/180，closed=true |

门禁均有效；它们不覆盖“同一机器连续”这一语义，因此不能抵消 F1。

## 5. 边界

- 全部为 libsim/静态；无真机。
- H-S 的 `S_CNT`/ring 行为、H-CC 槽隔离、H-D/H-C/HW 的 ABI 均有静态或模拟证据；但 miss→hit 的“连续”仍缺。
- 第二次 H-S 的初始 data 来自第一次，但 CPU 状态（PC/SP/寄存器/调度）是重新初始化的；真实相机两次 H-S 之间还有 stock 代码与中断。
- 包字节未变（t194 只改 verifier/model/docs），因此 sha 54b2 不变是预期的。

## 6. 需要的最小修复

1. **把两次 H-S 放进同一个 `em10_run` 进程**：在 payload 里加一段 trampoline（或利用现有空闲区）连续 `call H-S` 两次，第一次 `filter=0xDEADBEEF`、第二次 `filter=0x01020068`，中间不改 data；断言 `S_CNT` 从 N→N+1→N+2、`ROT` 0→1、slot0 第二次字段、slot1 未动、`+0x48/+0xFC/+0x100` 未动。
2. 若做不到同进程，任务验收必须降级为“数据级两段”，**不能**写“同机连续”；同时 model `D8`、`audit_response.F4` 改成“两次独立 run，data 搬运”，并把它列为未证。
3. 修 F3 文字：9 种编码 → 实际 8 种，或补第 9 种。

## 7. 复现

```bash
sha256sum build/HSL_ARTP01B.BIN
python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN
python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN
python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json
python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN
python tools/verify_hsl_artp01b_sim.py
# 查看 hs_miss_then_hit 的两段 run_case 与 p2[bld.DATA]=bytes(d1)
sed -n '267,323p' tools/verify_hsl_artp01b_sim.py
```

## 8. 证据等级

- 钩字节/桩地址/栈/ABI/槽隔离：静态已证 + libsim。
- `S_CNT=2`/slot0/ROT：两段独立 run 的数据级模拟，**不是同机连续**。
- 真机：零；未上卡、未刷机。
