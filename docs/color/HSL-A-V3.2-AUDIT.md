# HSL-A′ v3.2 审计：PASS_WITH_FINDINGS（F1 已修）

> 日期：2026-11-25
> 对象：`build/HSL_A.BIN`（v3.2）  
> sha256：`70857c24eccdd3ece4ff16129f0f59bbf1defe0cfb3009b6e5947fa12c081124`  
> 大小：69,599,232 B；代码 **518 B**（`0x605F2600..0x605F2806`）  
> 方法：独立解码 payload、逐条反汇编、读 verifier 断言、与 stock 对照；不改包、不写卡/刷机。

## 0. 结论

**PASS_WITH_FINDINGS；无 blocking。**

v3.1 的 blocking F1（桩尾恢复旧 d2）已真正修好：桩不再保存/恢复 d2，退出时按 stock
`0x604B9786` 的语义置 `d2 = a3 + 0xC`，再 `a0 = a3 + 0xC`，跳 `0x604B978C`。下游
`0x604B97DC` 的 `mov d2,a1` / `movhu (a1),d0` 因此读到 `ctx+0x0C`。

仍有证据/标签类 findings（模型 target 陈旧、RC3“advisory 但仍是硬门”、bit16 仍计入 RC8、
1438/144C/1454 只做范围断言、BUILD-NOTES 旧段未清），均不改变“本包 d2 修复成立”的结论；
但本包仍是模拟器 only，不能当作 uploader/ISP 消费证据。

## 1. 独立核验的产物事实

| 项 | 值 |
|---|---|
| BIN sha256 | `70857c24eccdd3ece4ff16129f0f59bbf1defe0cfb3009b6e5947fa12c081124`（mtime 23:18，518 B） |
| hook A | `0x604B9786` stock `8a 0c f1 5e f1 e8` → `dc 7a 8e 13 00 cb` → `0x605F2600`，返回 `0x604B978C` |
| hook APP1 | `0x604F8F4E` stock `43 1c f1 d0 fa c0 bc 00` → `dc 1f 98 0f 00 cb cb cb` → `0x605F276D`；APP1 桩 57 B |
| A 桩 | `0x605F2600..0x605F2768`；帧 `0x1C`，保存 d1@4、d3@12、a1@16、a2@20、a3@24（**不保存 d2**） |
| template | `0x605F27A6`；BUF `0x605F2A00` 96 B；代码尾 `0x605F2806` |
| ds | REAL `0x605F5A64`；`+0xBD0=0`；72 个 u32 非空（FLAT 为 0） |
| allow | 3 段：hook A / hook APP1 / stub `0x605F2600..0x605F2806`；`second_verify` PASS 28 段/448 B，越界 0 |

## 2. F1：d2 修复核验

桩尾（独立反汇编）：

```
0x605F2754  mov (4,SP),d1
0x605F2756  mov (12,SP),d3
0x605F2758  mov (16,SP),a1
0x605F275A  mov (20,SP),a2
0x605F275C  mov (24,SP),a3
0x605F275E  mov a3,d2
0x605F2760  add 0xc,d2        ; d2 = a3 + 0xC（stock 语义）
0x605F2762  mov a3,a0
0x605F2763  add 0xc,a0        ; a0 = a3 + 0xC
0x605F2765  add 0x1c,SP
0x605F2768  jmp 0x604B978C
```

- 不再有 `mov (8,SP),d2` 恢复旧值；`0x605F273D` 这条旧恢复已不存在。
- 桩内 d2 只用于计数（`0x605F267C mov 0x48,d2`），退出前被 `mov a3,d2` 覆盖，符合 stock。
- **b1/b2 是否足够**：b2 直接在 `0x604B97DC` 起跑，喂 `d2=CTX+0xC`，读到 `A1=CTX+0xC`、`D0=0x0DF0`；它不执行中间的 `0x604B97B8 call 0x604B8F1A`。静态补证：该调用帧为 `[d2,a2,a3],0xc`，被调函数 `0x604B8F1A` 的返回是 `0x604B9220 retf [d2,a2,a3],0xc`，**d2 被帧恢复**；且 `0x604B978C..0x604B97B8` 之间没有 d2 写。三步合起来覆盖“桩尾 → sink”的 d2 契约。
- 仍需诚实标注：这不是“整条 `0x604B978C..0x604B97DC` 连续执行”；b2 是分段证明（文档 §6 已写）。

## 3. 七项指定检查

| # | 检查 | 结果 | 证据 |
|---|---|---|---|
| 1 | F1 桩尾 `d2=a3+0xC` | **PASS** | 0x605F275E/2760；verifier b1 `d2==CTX+0xC` |
| 2 | verifier 旧 d2 断言/停 RET_A | **PASS** | 旧 `d2==0x33330001` 已改为 `d2==CTX+0xC`；新增 `b1_d2_contract` 与 `b2_sink_reads_ctx0c`（26/26 PASS） |
| 3 | d3 记录、RC3 advisory | **PASS（带 caveat）** | `0x605F2630 mov d3,(50,a0)`；文档 §4 明确 RC3 advisory；但代码仍把 RC3 当硬门（见 F3） |
| 4 | rec_cnt→nonempty_words、停止称“表有效” | **PASS** | 模板 +47；model 预测与文档用 `nonempty_words`；§7 限定“只证明非空，不证明 12 条有效” |
| 5 | 1438/144C/1454 记录/断言 | **PASS（记录+范围断言）** | 0x605F26E0/E7/EE 读 out+0x1438/144C/1454 → BUF+54/58/62；verifier 断言落在 `ds..ds+0xBD4`；未做具体语义定性（文档 §7.3 已写） |
| 6 | bit16 标 self-set、不当消费证据 | **PASS（带 caveat）** | model/文档标 self-set；但 RC8 仍包含 bit16（见 F5） |
| 7 | 结构门/reaches 替代证据 | **PASS（除模型 target 陈旧，见 F2）** | model_gate MODEL_OK 12/5；STUB_OK 518；second_verify PASS（allow）；`--jump` 2/2；`patch_check --run` reaches 1/2 为 §9.2.1 已接受的线性窗口假阴性 |

## 4. Findings

| id | 严重度 | 问题 | 最小修复 |
|---|---|---|---|
| F1 | — | 已修：d2=a3+0xC；b1/b2 + 静态 retf 覆盖 sink | 保持；新增连续路径测试可选 |
| F2 | medium | `build/HSL_A.model.json` 仍写 `stub_app1=0x605F2752`、`template=0x605F278B`、`code_len=491`；实际 v3.2 是 `0x605F276D`、`0x605F27A6`、518 B。`model_gate` 仍 MODEL_OK，说明该工具不校验 target 布局 | 更新 model targets/code_len；或让 gate 校验 target |
| F3 | medium | RC3 文档标 advisory，但代码仍是硬门（`out+0x00|0x04==0` 直接 RC3，不继续）；页源非 0 不等于 page enable，反之亦然 | 要么标“硬门，语义推断”，要么记录 d3 并把 RC3 降为不影响继续的 advisory |
| F4 | medium | 1438/144C/1454 只断言“落在 REAL 表范围”，未区分具体偏移/值；不能据此声称全部 bank 发布 | 记录值并在报告标“未定性”；不要写“全部 bank 已发布” |
| F5 | medium | bit16 标 self-set，但 RC8 仍把它作为成功条件；RC8 不是 uploader/ISP 消费证据 | 标“self-set success”；上卡证据需看画面/上传器，不靠 RC8 |
| F6 | low | `.tmp/hsl_a/BUILD-NOTES.md` 前半仍是 v3.1 旧值（d2@8、491 B、旧 sha、MMIO 段），后半才是 v3.2；模型与文档 target 不一致 | 清理旧段或标“历史”；统一到 v3.2 |
| F7 | low | b1/b2 是分段证明，b2 不含 `0x604B8F1A` 调用；依赖静态 `retf [d2,a2,a3],0xc` | 文档已诚实标注；若后续 ABI 变更需重验 |

## 5. 结构门实际结果

- `python tools/model_gate.py --pkg build/HSL_A.BIN` → `MODEL_OK` 12 预测/5 可读，exit 0。
- `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 518` → `STUB_OK`，段 3 余量 457,216 B，exit 0。
- `python tools/second_verify.py build/HSL_A.BIN --base stock/...BIN --allow build/HSL_A.allow.json` → PASS，block=0/warn=0，28 段/448 B，exit 0。
- `python tools/verify_hsl_a_sim.py` → 26/26 PASS，`closed=True`，exit 0；含 b1/b2。
- `patch_check --run` 的 reaches 1/2 是 `0x604B9781 bne 0x604B97A3` 线性窗口假阴性；按 `docs/WORK-LAW.md` §9.2.1 用 `--jump 2/2 + 2 个钩窗口 0 引用 + libsim` 替代，未放宽生产门。

## 6. 边界

- 本审计只读：未改包、未写卡、未刷机、未推送。
- 页面 enable 的 ISP 语义、bit16 的 uploader/ISP 消费、1438/144C/1454 的具体含义仍需真机/动态证据。
- REAL 表在 stock 标准档是惰性（`+0xBD0=0`），A′ 主动给 mask=`0x7DF` 属注入；不能写成“stock 标准档已打开 HSL”。

## 7. 复现

```bash
sha256sum build/HSL_A.BIN
python tools/model_gate.py --pkg build/HSL_A.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 518
python tools/second_verify.py build/HSL_A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_A.allow.json
python tools/verify_hsl_a_sim.py

python - <<'PY'
import sys; sys.path.insert(0,'tools'); import oly_container as oc
from mn10300_dis import Decoder
b=oc.parse(open('build/HSL_A.BIN','rb').read())[0].payload; B=0x60021020
for pc,nb,r,mn,ops,rule in Decoder().disasm(b,0x605F2600-B,0x210,B):
    print(hex(pc), r.hex(), mn, ops)
PY
```

---

## 复审后修正（2026-11-25）

- F2 已关闭：`build/HSL_A.model.json` 的 `stub_app1`、`template`、`code_len` 改为实际 `0x605F276D`、`0x605F27A6`、`518`；`model_gate --pkg build/HSL_A.BIN` → MODEL_OK（12/5）。
- F5 已记录：bit16 是桩 `self-set`，只证明桩写路径通，**不计入成功判据**；A′ 成功仍需 uploader 门/画面证据。
- F3/F4 保留为 advisory：RC3 硬门、`1438/144C/1454` 只做范围断言；不因 t160 PASS 就宣称全路径已证。
