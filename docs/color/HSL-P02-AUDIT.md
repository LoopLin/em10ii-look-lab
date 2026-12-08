# HSL P0.2（V/N/M/P 族 writer 只读探针）独立审计

审计对象：`build/HSL_P02.BIN`（sha256 `d41c359801baf3cca4d3e6e01dbaf848f3fc0996269bb7ff77085612921455a2`，69,599,232 B，payload sha256 `4a77daf816bc82bfe01e26988392948eac8c36ca89f8407ca94213e031adc72a`）。
审计范围：仅静态、libsim 与门禁复核；未写卡、未刷机、未改包。
审计时间：2026-11-26。

## 0. 结论

**FAIL。存在 2 个 blocking：**

- **B1（判定表答不了“缺 consumer / ISP 不消费”）**：本包没有 consumer/uploader 钩子，`C` 字段读取的 `DATA+0x6C` 从示波器初始化后没有任何写者，恒为 0；判定表里的 `C>0` 行不可达，`C=0` 也无法区分“consumer 没跑”和“consumer 没被观测”。
- **B2（未命中哨兵行没有实现，且 S 是累计值）**：设计 §5 声称未命中时 `M=FFFF / N=FF / b=FFF / H=FF / D=FFFFFFFF / C=FFFF`，但各 stub 未命中时根本不写这些字段；实际保留上一次命中的旧值（L1 自己就期望 `M=0005 / N=02 / b=801 / S=7`）。`S` 只做 OR、从不清零，因此无法用 `S=0` 判断“本张没命中”，也无法把旧行与本张区分开。

其余为 high/medium 风险，不单独作为 blocking，但会限制本包能否上卡：

- **F3 high（节流使 hit→miss 非自然）**：HW 只在 `(CNT&1)==1` 时写行。L1 的 `l1_miss_hw` 在测试里显式把 `D_CNT` 置 0 才逼出第二行（`tools/verify_hsl_p02_sim.py:279`），BUILD-NOTES 没有披露这个 reset；若 APP1 每张只调一次，隔张没有行，若每张调两次才可能每张一行。APP1 每张的调用次数未证。
- **F4 high（HW 未保存 d3）**：HW 保存 d0/d1/d2/a0/a1/a2，未保存 d3；它把 d3 改成 S、再改成 C 传给 HX，HX 不写 d3，但也不恢复。`0x604F8F56` 之后 `0x604F8F84` 的 `call 0x604EFBB5,[d2,d3,a2,a3],0xac` 使用了 d3；d3 在 APP1 入口是否 live 未证，若是 live 则为寄存器破坏。上卡前必须补证或保存/恢复 d3。
- **F5 medium（H3 返回路径仅字节等价）**：H3 7 B 窗口包含 stock 的 `ret [d2,d3,a2,a3],0xd8`；libsim 在 `0x605F2818` 的 ret 指令处 stop，只断言寄存器/SP/字段/写入，不执行 ret。真实返回路径仍只有静态等价。
- **F6 medium（测试是分段拼出来的）**：L1 的 H1→H2→H3→HW 是多次独立 emulator run 之间搬数据，不是一次连续 shot；加上 H3 的 ret stop，“hit→miss 两行”不是自然执行证据。
- **F7 low（模型没有节流/哨兵字段）**：`build/HSL_P02.model.json` 12 条预测没有描述 `CNT` 节流、未命中哨兵、`C` 恒 0，也没有要求 `S` 的 per-shot 语义；模型通过不等于判定表可用。

## 1. 钩子、窗口与恢复点

| 钩 | 原字节 | 新字节 | stub | 恢复点 | 窗口 |
| :-- | :-- | :-- | :-- | :-- | :-- |
| H1 | `43 04 f8 20 04 f8 40 10` | `dc 49 74 14 00 cb cb cb` | `0x605F2610`（193 B） | `0x604AB1CF` | 8 B 完整 |
| H2 | `fa 15 c4 03 f0 03` | `dc 32 72 14 00 cb` | `0x605F26E0`（129 B） | `0x604AB4B4` | 6 B 完整 |
| H3 | `fa 11 ac 03 df f0 d8` | `dc 17 72 14 00 cb cb` | `0x605F2790`（139 B） | `0x604AB580`（stub 内重放 ret） | 7 B 全窗 |
| H4 | `93 f8 2b 08 7e f8 02 04` | `dc 91 9e 17 00 cb cb cb` | `0x605F2860`（79 B） | `0x604789D7` | 8 B 完整 |
| HW | `43 1c f1 d0 fa c0 bc 00` | `dc a2 99 0f 00 cb cb cb` | `0x605F28F0`（142 B） | `0x604F8F56` | 8 B 完整 |

H1 的 193 B 里用 `(44,sp)` 写回调用者 `SP+4`，复刻 stock 的 `mov a0,(4,SP)`；H2 尾部复刻 `mov d1,(964,a1); mov (a3),a0`；H3 尾部复刻 `mov d0,(940,a1); ret [],0xd8`；H4 保留 stock 的 a2/a3/d3 值；HW 复刻 stock 前 3 条后跳回 `0x604F8F56`。五个窗口均整指令边界，无 32 位地址引用落入窗口（构建器/独立扫描均为 0）。

## 2. 栈与 ABI

- H1：`add -40,sp`，保存 d0–d3/a0–a3；恢复后 `d0=ctx+0x10`，跳 `0x604AB1CF`。
- H2：`add -36,sp`，保存 d0–d3/a0–a3；恢复后重放 stock 尾部，`d1` 为 mask，`a0=*(a3)`。
- H3：`add -36,sp`，保存 d0–d3/a0–a3；恢复后重放 `mov d0,(940,a1)` 与 `ret ...,0xd8`；静态栈平衡。
- H4：`add -40,sp`，保存 d0–d3/a0–a3；恢复 d0/d1/d2/a0/a1，保留 stock 的 d3/a2/a3；跳 `0x604789D7`。
- HW：`add -36,sp`，保存 d0/d1/d2/a0/a1/a2；**未保存 d3**；恢复后 `d0=a0+0xbc`，跳 `0x604F8F56`。

H1/H2/H3/H4 的保存/恢复与 stock 语义一致；HW 的 d3 是唯一未覆盖的寄存器（见 F4）。

## 3. EXIF 96 B 字段

模板（78 字符 + NUL，复制 96 B，避免 `0x61894C90..97` 的 k/key/B73）：

```text
P02 m=0 W=0 P=00000000 M=0000 N=00 b=000 H=00 D=00000000 C=0000 S=0 O=00000000
```

字段偏移：`m=6, W=10, P=14, M=25, N=32, b=37, H=43, D=48, C=59, S=66, O=70`。各字段跨度互不重叠；`N` 2 hex、`b` 3 hex、`D` 8 hex、`P/O` 8 hex、`C` 4 hex、`S` 1 hex。`N` 最大值 12，2 位足够；`b` 12 位，3 位足够。

## 4. H3 / H3′ 语义

本包实现的是 **H3**（不是 H3′）：

- `H3` 扫描 `out+0x2A4+0x18*i`（i=0..11）的 bit15，`N=计数`、`b=12 位 mask`，没有 `+` 标记。
- H3′ 的 `N+`/`+` 约定未实现，报告中不得引用 H3′ 的语义。
- 12 条全中时 `N=12`、`b=FFF`；全 0 时 `N=00`、`b=000`。若 H3 钩未命中，`N/b` 保留旧值（不写 FFFF/FFF）。

## 5. libsim 与门禁

独立复核（均 rc=0）：

- `model_gate --pkg build/HSL_P02.BIN`：MODEL_OK（12 预测 / 4 可读出）。
- `audit_beta_pack`：[OK]，`hook=8414`，matrix 未改。
- `patch_check --run`：5/5 insert + 5/5 reach ALL PASS；`--jump` 5/5 PASS。
- `check_stub_region`：5/5 STUB_OK（余量 457200 / 456992 / 456816 / 456608 / 456464 B）。
- `second_verify --base stock --allow`：PASS（block=0，warn=0；56 段 / 763 B）。
- `verify_caps --pkg hsl_p02`：CAPS_OK 5/5；默认 release profile 仍 CAPS_FAIL 9/11（未放宽）；`hsl_artp01` 回归 5/5。
- libsim `verify_hsl_p02_sim.py`：167/167，`closed=true`；sidecar sha 未变（`80227e05…`）。

**限制**：H3 的 `ret` 用例 stop 在 `0x605F2818`，不执行 ret；H1→H2→H3→HW 是分段拼数据，不是一次连续 shot；L1 的 miss 行依赖显式 `D_CNT=0`。

## 6. 判定表为什么不够

设计的判定表（`docs/color/HSL-P02-PROBE.md` §4）依赖：

1. `W/M/N/b/D/C/S` 组合判断缺哪一环；
2. 未命中时读哨兵值；
3. `C>0` 判 consumer 已跑。

实际：

- `C` 无写者（无 H-CC），恒 0；`C>0` 不可达，`C=0` 既可能是 consumer 没跑，也可能只是没观测。
- 未命中不写哨兵，读到的是旧值；`M=FFFF / N=FF / b=FFF / H=FF / D=FFFFFFFF / C=FFFF` 不会出现。
- `S` 是开机以来累计 OR，不是本张值；`S=0` 只在从未命中时成立。
- HW 每隔一次 APP1 调用才写一行；自然拍摄下可能隔张无行，无法用“这张没有行”判断没命中。

因此本包**能证明 writer/H1–H4 是否跑到、mask 与记录是否有**，但**不能证明 consumer/ISP 环节**，也不适合把 `C=0` 直接写成“缺 consumer”。

## 7. 上卡建议

**不建议以当前包上卡。** 若必须上卡，至少先修：

1. 增加 consumer/uploader 观测（或明确把 `C` 标成“未观测”，删掉 `C>0` 判定）；
2. 实现未命中哨兵，或把判定表改成只用 `S` 位 + 明确的 per-shot 序号；
3. 证明 APP1 每张调用次数，或去掉 `(CNT&1)` 节流；
4. 保存/恢复 d3，或在报告里证明 APP1 入口 d3 不 live；
5. 增加一次连续 shot 的 hit→miss 证据（含 H3 ret 的真实执行，或明确标注静态边界）；
6. 修正模型/文档的“两行、哨兵、C 字段”描述。

## 8. 复现

```bash
sha256sum build/HSL_P02.BIN
python tools/model_gate.py --pkg build/HSL_P02.BIN
python tools/audit_beta_pack.py build/HSL_P02.BIN
python tools/patch_check.py --run build/HSL_P02.BIN .tmp/hsl_p02/p0s2_check.json
python tools/check_stub_region.py --target 0x605F2610 --caller 0x604AB1C7 --need 193
python tools/check_stub_region.py --target 0x605F26E0 --caller 0x604AB4AE --need 129
python tools/check_stub_region.py --target 0x605F2790 --caller 0x604AB579 --need 139
python tools/check_stub_region.py --target 0x605F2860 --caller 0x604789CF --need 79
python tools/check_stub_region.py --target 0x605F28F0 --caller 0x604F8F4E --need 142
python tools/second_verify.py build/HSL_P02.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_P02.allow.json
python tools/verify_caps.py --pkg hsl_p02 --bin build/HSL_P02.BIN
python tools/verify_hsl_p02_sim.py
```

以上命令在 2026-11-26 审计时均 rc=0；报告中的 FAIL 是**证据语义/判定表**问题，不是门禁造假。

## 9. 证据等级

- 固件字节/地址/栈/字段：静态已证（本报告独立反汇编 + 门禁复核）。
- H1–H4/W/M/N/b/D 行为：libsim 模拟（分段，非连续 shot）。
- consumer/ISP：**未证**（本包没有观测点）。
- 真机：**零**；未上卡、未刷机。
