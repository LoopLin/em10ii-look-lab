# P0.1B-rev2 复审：同进程两连 H-S（t199）

**结论：PASS_WITH_FINDINGS。**

两次 H-S **确实在同一个 `em10_run` 进程内连续执行**，不是两次 subprocess，也不是把第一段 data 拼到第二段；`S_CNT=S+2`、`ROT 0→1`、ring slot0 是第二遍、slot1/`+0x48`/`+0x100` 未动、S 记录属第二遍，20/20 断言全过。model 的 D8/F4 与实现一致，D9 也正确说明 trampoline 只改 sim 副本。

非阻塞问题：trampoline 落在 `0x605F2C00`，但该 36 B 在 stock 里**不是 0**（16/36 字节非零）；报告 §5 的「包里是 0」不成立。另有两处措辞/边界需要收紧。

---

## 1. 审计方法

- 读 `docs/color/HSL-P01B-TWO-PASS-TRAMPOLINE.md`（97 行）。
- 读 `.tmp/t198/tramp_two_hs.py`（184 行）、`.tmp/t198/results.json`。
- 读 `build/HSL_ARTP01B.model.json` 的 D8/D9/F4/verified_by。
- 独立重跑 `python .tmp/t198/tramp_two_hs.py` → 20/20；`model_gate --pkg build/HSL_ARTP01B.BIN` → MODEL_OK 14/6。
- 核对包字节：`build/HSL_ARTP01B.BIN` sha256 `54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c`；`0x605F26BD` 仍是 `dc 43 71 ec ff`（jmp RES_HS）；`0x605F2C00..2C23` 在 stock/包里非零（见 §4）。

---

## 2. 同进程证据成立

`tramp_two_hs.py` 只对 H-S 调用一次 `V.run_case(...)`：

```python
res = V.run_case('t198_two_hs', bld.STUB_HS, bld.RES_HS, regs, pokes,
                 image=Path(img_path(img)), extra_code=(TRAMP, 0x100))
```

`run_case` 内部只 `subprocess.run` 一个 `em10_run.py`（`tools/verify_hsl_artp01b_sim.py:109-133`）。trampoline 在同一个模拟进程里把 H-S 桩尾 jmp 改指 `0x605F2C00`：

1. 第一遍：A0=OBJ、filter=`0xDEADBEEF`（miss），H-S 写 S_CNT、不推进 ring，尾部 jmp 到 trampoline；
2. trampoline：读 `0x61E00700` 状态 0 → 写 1，A0 换成 OBJ2（filter=`0x01020068`）→ jmp 回 `0x605F2600`；
3. 第二遍：同一进程、同一 data 区；hit → 写 S、S_CNT、ring slot0、ROT=1；
4. 第二遍尾 jmp 再落 trampoline，状态 1 → 写 2 → jmp RES_HS，harness `--stop`。

**没有第二次 `run_case`，没有 `p2[bld.DATA]=...` 数据拼接。** 第二遍读到的 `0x110 B` data 区就是第一遍写出的那份。

独立重跑值：

- `S_CNT 0x10→0x12`；
- `ROT 0→1`；
- ring slot0 = `OBJ2 / CTX / OUT / 0x01020068 / R34 / R38`；
- slot1 24 B 全 0；
- `+0x48`（CC 计数）= 0，`+0x100`（CC_OUT）= 0；
- S 记录 `filter=0x01020068, obj=OBJ2`；
- trampoline 状态=2；
- 写手行 `AP1 n=01 S=1 D=0 O=61E03000 F=00000000 B=00000 M=0000 C=00000000 X=2 CC=0000 P=00000000`。

写手是**另一次** `V.run_case`，但它用的是本次两连运行自己的 data 区（不是拼接）；报告 §5 已明说。t199 只要求 H-S 同进程，这一点成立。

---

## 3. model 与实现一致

- `notes.deviations` D8 写「同一 em10_run 进程内连续两次 H-S（trampoline）」，并说明旧 verifier 的 `hs_miss_then_hit` 仍是数据级两段、强度较低；与 `tramp_two_hs.py` 实现一致。
- D9 写「trampoline 只改 sim payload copy；BIN 字节未变」；包 sha 未变，正确。
- `audit_response.F4` 按 t198 实测重写，含 20/20、S_CNT/ROT/ring/slot 保持、写手行；与结果一致。
- `verified_by.libsim.trampoline_two_hs` 记录 `.tmp/t198/results.json`、20 checks、0 fails；与文件一致。
- `model_gate --pkg build/HSL_ARTP01B.BIN` → MODEL_OK（14 预测 / 6 可读出）。

---

## 4. Findings

| id | severity | 问题 | requiredFix |
| --- | --- | --- | --- |
| F1 | medium | trampoline 放在 `0x605F2C00`，但 stock/包里该 36 B **不是 0**：`00 00 00 00 ff 03 00 00 80 0e ab 03 80 09 00 00 ...`，16/36 字节非零。报告 §5 说「`0x605F2C00` 在包里是 0」不成立；trampoline 覆盖的是 stock 数据，不是已验证空区。未找到精确 32 位指针（唯一疑似 `0x605F2C08` 在 `0x6096178C` 是指令中段伪命中），但也没有「该区未被 base+offset 使用」的证明。 | 换到经过 zero-run 扫描、且无引用的空区；或保留此地址但在报告里列出被覆盖的 16 个非零字节、证明该表未被本次路径/固件引用，并把「全 0」改成「非空 stock 数据，仅 sim 覆盖」。 |
| F2 | low | 「两次之间没有任何 harness 干预」措辞过强：trampoline 本身是测试装置，并且在两遍之间改了 A0（OBJ→OBJ2）和状态字节；虽然这是模拟代码而非 host 干预，但读者容易理解成「无任何测试装置动作」。 | 改为「两次 H-S 之间没有 host/subprocess 干预；trampoline 在模拟 CPU 内改 A0/状态，见 §2」。 |
| F3 | low | 写手是独立一次 `run_case`，不是与两连 H-S 同一进程；若报告/结论被读成「写手也在同一进程」，会高估证据。 | 报告已有一句说明；建议在结论/§3 断言表里再标一次「writer = separate run, data from the same two-pass run」。 |
| F4 | info | S 记录被第二遍覆盖，第一遍的 S 不可独立观测；这是设计使然，不是缺陷。 | 保持；在边界里写明「只验证第二遍 S + 计数/环」。 |
| F5 | info | `S_CNT` 初值 0x10 由 harness poke，不是自然累积基线；断言是 `+2`，不是绝对值语义。 | 保持；报告已用 `SCNT0+2` 表述。 |

**没有 blocking。** F1 不影响「同进程两连 H-S」这一核心结论，但影响「trampoline 位于空区/隔离干净」的表述；在把该台架作为后续包模板前应修。

---

## 5. 门禁/复现

```bash
python .tmp/t198/tramp_two_hs.py        # 20/20
python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN   # MODEL_OK 14/6
```

包 sha 未变；未写卡/刷机/改桩代码。trampoline 只在 `.tmp/t198/payload_tramp.bin`，`build/HSL_ARTP01B.BIN` 的 `0x605F26BD` 仍指 RES_HS、`0x605F2C00` 仍是 stock 数据。
