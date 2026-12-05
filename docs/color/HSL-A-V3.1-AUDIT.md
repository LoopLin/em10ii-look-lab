# HSL-A′ v3.1 审计：FAIL（d2 仍未修）

> 日期：2026-11-25
> 对象：`build/HSL_A.BIN`（v3.1）  
> sha256：`e715cab06ed6bdbbff03901b09911c5444baed5dd27a0fd7e0249562bafc55e3`  
> 大小：69,599,232 B；代码 491 B / 预算 1024 B（`0x605F2600..0x605F274D`）  
> 方法：独立解码 payload、逐条反汇编、读 verifier 断言、与 stock 对照；未修改任何包，不写卡/不刷机。

## 0. 结论

**FAIL，不可申请上卡。**

v3.1 修掉了 MMIO 页读、把 `ds` 换成 REAL `0x605F5A64`、补了 `ctx+0x0C/0x42F` 记录，但 **t152 的 blocking F1（`d2` 未按 stock 设为 `a3+0xC`）原样保留**：

- stock `0x604B9786` 是 `8A 0C`（`mov 0xC,d2`）+ `F1 5E`（`add a3,d2`）+ `F1 E8`（`mov d2,a0`），**同时给 d2 和 a0 赋值**；
- v3.1 桩尾 `0x605F273D` 仍 `5A 08`（`mov (8,SP),d2`）恢复旧 d2，`0x605F2747` 才 `mov a3,a0; add 0xC,a0`；
- stock 在 `0x604B97DC` 执行 `F1 E9`（`mov d2,a1`）后 `movhu (a1),d0`，并把 d2 传给 publisher B。d2 错 ⇒ 取到旧指针，publisher B 路径错误。

v3.1 自己的文档 `docs/color/HSL-A-V3.1.md:43` 写「后续只 movhu/cmp，不读 d2」，**这是错的**；`tools/verify_hsl_a_sim.py:181` 还断言 `got['d2']==0x33330001`（旧哨兵），等于把 bug 写进了测试。19/19 PASS 只证明桩恢复旧 d2，不证明 stock 语义。

## 1. 产物与证据

| 项 | 值 |
|---|---|
| BIN sha256 | `e715cab06ed6bdbbff03901b09911c5444baed5dd27a0fd7e0249562bafc55e3`（23:07，491 B） |
| hook A | `0x604B9786` stock `8a 0c f1 5e f1 e8` → `dc 7a 8e 13 00 cb` → `0x605F2600`，返回 `0x604B978C` |
| hook APP1 | `0x604F8F4E` stock `43 1c f1 d0 fa c0 bc 00` → `dc 04 98 0f 00 cb cb cb` → `0x605F2752`，返回 `0x604F8F56` |
| REAL `ds` | `0x605F5A64`；`+0xBD0 = 0`；12 记录区 `+0x2A4..+0x3C3` 的 72 个 u32 全非 0/非 `0x3F003F00` |
| 写面 | `out+0x3C4` mask、`out+8` bit16、`out+0x1434/143C/1440`（verifier 侧）；`out+0x1438/144C/1454` 未断言 |
| libsim | `python tools/verify_hsl_a_sim.py`：19/19 PASS，`closed=True`，exit 0 |
| 门禁 | 文档称 model/audit/stub/run/jump/second_verify/refs 过；`patch_check --run` reaches 1/2 是线性窗口假阴性（§9.2.1 替代证据） |

## 2. 对五个指定问题的回答

### ① `out+0x00/+0x04` 当 page enable：只是推断，不是静态已证

- v3.1 A 桩读 `out+0x00`/`out+0x04`（`0x605F263F`、`0x605F2643` 附近），二者全 0 → RC3。
- 这两个值只是**页头源**：t124 的 `+0x34/+0x38` 由 `out+0x00..0xB7` 拷贝；「ISP 侧这两个字就是 enable」是推断。
- 文档自己承认：`docs/color/HSL-A-V3.1.md` §7.1 第 1 条「页源语义仍是推断」，依据只是 `0x604790B3` 起的静态拷贝。
- 更关键：页选择由 dispatcher `0x60478A40` 的 **d3 bit 0x8/0x10000** 决定，不是由 `out+0x00/+0x04` 决定；A′ 在 `0x604B9786` 时尚未到 dispatcher，拿页头源当 enable 是**代理判据**。
- 结论：RC3 只能读作「页源为 0」，不能读作「页关」；真机若页头源非 0 但页未选，A′ 会误调 publisher A；反之亦然。应记录 d3，或把 RC3 降为 advisory。

### ② 12 记录区只当非空判据：有条件可接受，但不能当“表有效”

- 桩扫 `ds+0x2A4..0x3C3` 72 个 u32，统计非 `0`、非 `0x3F003F00` 的 word 数 `rec_cnt`；`rec_cnt==0 → RC1`。REAL 是 72、FLAT 是 0，两极很干净。
- 但 72 个 word 是「12 条 × 6 word」的非空计数，不是 12 条记录的结构/语义验证；布局非权威。
- 作为「有东西可发布」的前置 guard 可以接受，**前提是文档/模型明确写“nonempty only, not validity”**；不能由 `rec_cnt=72` 推出 REAL 表可用，也不能用它替代 mask/指针/画面判据。
- 现有文档 §3 已写「不代表语义」，但仍把 `rec_cnt` 当「表有效」判据；建议改名为 `rec_nonempty`，并保留真实失败码（RC1）只作诊断。

### ③ REAL 在 stock 惰性、A′ 主动给 mask：是注入，不是 stock 等价

- REAL `0x605F5A64` 的 `+0xBD0=0`；stock 标准档不调用 selector `0x604B97F8`，因此 stock 不会主动发布 REAL。
- A′ 直接 `call 0x604B922D`（publisher A），a0=REAL、d0=`0x7DF`；这是**主动注入** mask/记录，不是 stock 路径。
- 这项可以回答「ISP 是否消费 REAL + mask」，但不能回答「stock 标准档会不会选 REAL」；报告必须写「A′ 主动给 mask」，不能写「stock 标准档 HSL 已打开」。
- 若测试目标是 stock 等价，需要先接 selector 或 ART 路径；当前包只能作为下游消费实验。

### ④ `out+0x1438/144C/1454` 三条指针：确实未断言

- 代码只检查 mask==`0x7DF` 与 bit16；没有读/比较 `out+0x1438/144C/1454`。
- verifier 只在外部检查 `out+0x1434/143C/1440`（`rc8_p1434/143C/1440`），**没有** 1438/144C/1454；模型预测也只有 1434/143C/1440。
- publisher A 写十条 bank；成功判据不覆盖其中三条，可能“mask 对、bit16 对，但 bank 缺/错”仍 RC8。应至少断言这三条（同 1434 写法），或在 EXIF 记录它们的值供真机判读；不能声称「全部 HSL bank 已发布」。

### ⑤ bit16 仍被当充分条件：是自证，不是消费证明

- 桩在 `0x605F26E9..26F2` 自己 `or 0x10000` 写 `out+8`，随后 `0x605F2702..270A` 读回 bit16；RC8 = mask+bit16。
- bit16 是桩自己置的，不是 uploader/ISP 的确认；`0x60479A8A` 读 `obj+0x64` 是后续 uploader 的门，本包执行不到（libsim 也只到 RET_A）。
- 结论：RC8 只能说明「桩认为发布完成」，不能说明「ISP 消费」；成功判据应加独立指针/bank 或真机画面，不能只用 bit16。
- 这是语义层的**自证循环**；与 F1 并列，属于不阻塞编译但阻塞“上卡证据”。

## 3. Findings

| id | 严重度 | 问题 | 最小修复 |
|---|---|---|---|
| F1 | **blocker** | v3.1 仍恢复旧 d2；stock 需要 `d2=a3+0xC`；`0x604B97DC` 用 d2 取指针并传 publisher B | 桩尾不恢复旧 d2，改为 `d2=a3+0xC` 后再 `a0=a3+0xC`；verifier 期望 d2=`a3+0xC`；增加执行到 `0x604B97DC` 的用例 |
| F2 | high | `out+0x00/+0x04` 当 page enable 只是推断；页选择实际是 d3 bit 0x8/0x10000 | 记录 d3；RC3 降为 advisory；不要由 RC3 判“页关” |
| F3 | medium | 12 记录区 nonempty 被当“表有效”；布局非权威 | 改名 rec_nonempty；文档写“nonempty only, not validity”；不替代 mask/指针判据 |
| F4 | medium | REAL stock 惰性，A′ 主动给 mask；不是 stock 等价 | 报告/模型标“A′ injection”；若要 stock 等价，接 selector/ART |
| F5 | medium | 1438/144C/1454 未断言；成功不覆盖全部 bank | 加三条指针检查，或记录进 EXIF；不要声称全部 bank 已发布 |
| F6 | medium | bit16 自置、自检，RC8 循环 | 标“self-set”；成功加独立 bank/真机消费证据 |
| F7 | low | `HSL-A-V3.1.md:43` 说“后续不读 d2”与 stock 反汇编矛盾 | 改成“0x604B97DC 仍读 d2，必须保留 d2=a3+0xC” |
| F8 | low | BUILD-NOTES:110 仍写“本包读 MMIO”，v3.1 已无 MMIO（§7.1 已写） | 清理 stale note |
| F9 | info | `patch_check --run` reaches 1/2 是线性窗口假阴性，按 §9.2.1 替代证据可接受；libsim 19/19 但测试断言 d2 旧值 | 保留声明，不据此判过 |

## 4. 门禁/仿真诚实性

- `model_gate` 9 预测/4 可读、`audit_beta_pack [OK]`、`check_stub_region STUB_OK`、`patch_check --run` inserts 2/2、`--jump` 2/2、refs 0/0、`second_verify` PASS（warn 需 allow 清零）——这些是**构建/结构**证据，不覆盖 F1 语义。
- `verify_hsl_a_sim.py` 19/19 是**桩内行为**证据；其 `d2` 断言（第 181 行）把旧 d2 当期望，**不能**证明 stock 兼容。
- reaches 1/2：`0x604B9781 bne 0x604B97A3` 在插入点之前、另一支，`check_reach` 线性窗口假阴性；按 WORK-LAW §9.2.1 可接受，但必须写明。

## 5. 复现

```bash
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import oly_container as oc
from mn10300_dis import Decoder
b=oc.parse(open('build/HSL_A.BIN','rb').read())[0].payload; B=0x60021020
for pc,nb,r,mn,ops,rule in Decoder().disasm(b,0x605F2600-B,0x150,B): print(hex(pc),r.hex(),mn,ops)
PY
python tools/verify_hsl_a_sim.py   # 19/19 PASS（但 d2 断言是旧值）
grep -n "后续只 movhu\|d2" docs/color/HSL-A-V3.1.md tools/verify_hsl_a_sim.py
```

## 6. 边界

- 本审计只读：未改包、未写卡、未刷机、未推送。
- 页面 enable 的 ISP 语义、publisher A 的 bank 落点、bit16 的 uploader 消费，均需真机/动态证据；模拟器只能证明桩内行为。
- 本结论不依赖 `HSL-A-AUDIT.md`（v2）的旧结论；v3.1 的 F1 是新包上重新确认的。
