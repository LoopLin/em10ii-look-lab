# HSL-A′ 与 B0 对象证据交叉审核

- 任务：t152（只读交叉审核；不写卡、不刷机、不构建）
- 审核对象：t150 的 HSL-A′ v3 包、t151 的 B0 对象侦察
- 结论：**FAIL**。A′ 有一个阻塞性寄存器语义错误（`d2`），另有页面 MMIO 读风险、模型地址表陈旧、verifier 盲区与审计期间产物被重建；B0 的字段证据基本成立，但 B1 克隆仍被 P0 闸门阻塞，不能开工。
- 本文件只新增审计结论；不修改 A′/B0 原始产物。

---

## 0. 结论与阻塞项

| 编号 | 严重度 | 位置 | 问题 | 修法 |
|---|---|---|---|---|
| **F1** | **blocking** | A 桩 `0x605F2731`（旧版）/ `0x605F273D`（当前版）→ `0x605F273B`/`0x605F2747` | stock 在 `0x604B9786` 同时设置 `d2=a3+0xC` 与 `a0=a3+0xC`；桩只设 `a0`，却从栈恢复 `d2`。后面 `0x604B97DC` 的 `mov d2,a1` 会用错指针，publisher B 路径读到错误 `ctx+0x0C`，正常 HSL 返回路径被破坏。 | 在 `a3` 恢复后设置 `d2=a3+0xC`（不要再恢复旧 `d2`），再设 `a0=a3+0xC`；同步改 verifier 的 `d2` 断言与 libsim 继续执行到 `0x604B97DC`。 |
| **F2** | high | A 桩 `0x605F2659/2663/266D/2677` | 为判“页关”读了 4 个页寄存器 `0x9E001834/838`、`0x9E005834/838`。BUILD-NOTES §7 也承认设计原为“零 MMIO”；读副作用未证，真实机不可直接上。 | 删除或改成非 MMIO 的页状态来源；在真机验证前只允许 simulator-only，不得进入刷卡流程。 |
| **F3** | high（流程） | 审计期间 `build/HSL_A.BIN` | 任务给定 sha `14e27cda…`；审计中文件变为 `e715cab0…`（23:07），hook/APP1 目标也随之改变（旧 APP1 `0x605F2746`，当前 `0x605F2752`）。审计对象不稳定，必须重新钉住 sha 后才能判“通过”。 | 用 t150 原始包重放并冻结 sha；或在任务中明确以哪一版为准；报告结论只对冻结版本有效。 |
| **F4** | medium | `build/HSL_A.model.json` `targets` | `stub_app1` 写 `0x605F2669`、`template` 写 `0x605F2AB0`；与旧包实际 `0x605F2746`/`0x605F277F`（运行期缓冲 `0x605F2A00`）及当前包 `0x605F2752` 均不符。 | 更新 model 的 `targets` 与说明；否则后续 verifier/审计会按错地址解码。 |
| **F5** | medium | `tools/verify_hsl_a_sim.py:166` | verifier 把 `d2` 断言为**恢复原值** `0x33330001`，且 `case_rc` 在 `RET_A` 停止；它不会执行返回后的 `0x604B97DC`。14/14 PASS 正是 F1 的盲区。 | 断言 `D2==CTX+0xC`；增加“从 `0x604B978C` 继续到 `0x604B97DC`”的用例（或直接补 publisher B 路径）。 |
| **F6** | low | A 桩 `0x605F2620` 模板拷贝 + `0x605F2727` count++ | 每次进入都从常量重拷模板，`count` 每次从 0 置 1，无法累计；若字段名/文档暗示累计计数，语义不符。 | 明确 `count` 是“本次记录序号”还是“累计次数”；累计则不要重拷模板的 count 单元。 |
| **F7** | low | `docs/color/HSL-B-OBJECT.md` 字段表 `+0x81..+0x84` | 行写宽度 3，`0x81..0x84` 实为 4 B；“0x84 B 头”也需与 `0x00..0x83` 对齐。 | 改成 `+0x81..+0x83`（3 B）或 `+0x84` 并写 4 B；顺手把“head 0x84/0x85”口径统一。 |

**B0/B1**：B0 的字段证据（`+0x10`、`+0x1D..+0x80`、refcount `X+0x394C`、槽步长 `0x1058`）基本成立；但 `ART/Color Creator` 下 `O=*(ctx+0x3C0)` 是否非 0 **静态未证**，B0 自己已写“P0 未过不做 B1”。因此 **B1 克隆被 P0 blocking，不能开始**；这不是 B0 文档的缺陷，是当前证据边界。

---

## 1. 审核对象与快照

| 项 | 值 |
|---|---|
| 任务给定 A′ BIN sha256 | `14e27cda8b835da87a168fd01657ed59b0766034a7a060713d13c6a168555da7` |
| 审计时 `build/HSL_A.BIN` | `e715cab06ed6bdbbff03901b09911c5444baed5dd27a0fd7e0249562bafc55e3`（23:07，非任务 sha） |
| 旧包 decoded | `.tmp/hsl_a/HSL_A.decoded.bin`（23:01；hook/桩布局与 BUILD-NOTES 一致） |
| B0 文档 | `docs/color/HSL-B-OBJECT.md`，sha `a0d30669…`，154 行 / 10,289 B |
| BUILD-NOTES | `.tmp/hsl_a/BUILD-NOTES.md`，8,774 B |
| 本报告性质 | 只读审计；未改 A′/B0 产物，未写卡/刷机 |

> F3 说明：以下字节级证据优先用旧 task 包（APP1 `0x2746`、A 桩到 `0x2741`）；当前重建包的 A 桩更长（APP1 `0x2752`），但 **F1 的 `d2` 恢复错误在两版都存在**（旧 `0x2731` / 当前 `0x273D`），F2/F4/F5/F6 同样适用。

---

## 2. A′ 钩点与桩布局

### 2.1 钩点

- `0x604B9786` stock：`8A 0C F1 5E F1 E8` = `mov 0xC,d2; add a3,d2; mov d2,a0`。
- 旧包：`DC 7A 8E 13 00 CB`（6 B，jmp `0x605F2600`，返回 `0x604B978C`）。
- `0x604F8F4E` stock：`43 1C F1 D0 FA C0 BC 00`。
- 旧包：`DC F8 97 0F 00 CB CB CB`（8 B，jmp `0x605F2746`，返回 `0x604F8F56`）。
- 当前重建包：`0x604F8F4E` 为 `DC 04 98 0F 00`，目标 `0x605F2752`；A 钩仍 `0x605F2600`。
- 两版钩长、返回点、`CB` nop 填充正确（F3 的漂移除外）。

### 2.2 A 桩（旧包 `0x605F2600..0x605F2746`，326 B）

- `add -0x1C,SP`；保存 `d1@4 d2@8 d3@12 a1@16 a2@20 a3@24`；未保存 `a0`（由 `a3` 重算）。
- `a1=*(12,a2)`；`a0=0x605F2A00`（BUF）；从 `0x605F277F` 拷 96 B 模板到 BUF。
- 记录：`out+8`→BUF+8（u32）、`out+0x3C4`→+12（u16）、`ds+0xBD0`→+14（u16）、`out+0x41C`→+16（u32）、`ctx+0x64`→+20（u32）、页寄存器→+24..+36。
- 4 道门：`ds+0xBD0==0x7DF`；`ds+0x300|ds+0x3C0==0`；页值 OR==0；`out+0x3C4==0`。
- `a0=ds=0x605F0798`、`d0=0x7DF`，`call 0x604B922D,[d2,d3,a2,a3],0x50`（raw `DD 65 6B EC FF F0 50`，PC 相对）。
- 调用后重装 `a2=(20,SP)`、`a1=*(12,a2)`、`a0=BUF`；mask 必须为 `0x7DF`（否则 RC6）；`out+8 |= 0x10000`，BUF+8=out+8，BUF+16=out+0x41C；bit16 未置则 RC7；全到位 RC8。
- 尾部：恢复 `d1/d2/d3/a1/a2/a3`，`a0=a3+0xC`，`add 0x1C,SP`，`jmp 0x604B978C`。
- 栈帧 0x1C、调用帧 0x50、保存槽从 +4 起，互不覆盖；栈/寄存器除 **d2** 外配平。

### 2.3 APP1 桩（旧包 `0x605F2746..0x605F277F`，57 B）

- `mov a0,(28,SP)`；`add -0x10,SP`；保存 `a0@4 a1@8 d1@12`；从 BUF 拷 96 B 到 `0x61894CA4`；恢复；`d0=a0+0xBC`；`jmp 0x604F8F56`。
- 无 fileif/无锁；96 B 窗口 `0x61894CA4..0x61894D04` 避开 k/key 与 B73。
- 当前版本 APP1 在 `0x2752`，代码形状同类；F1 不影响 APP1。

---

## 3. F1：d2 的阻塞性语义错误（核心）

### 3.1 stock 语义

```
0x604B9786  8A 0C        mov 0xC,d2
0x604B9788  F1 5E        add a3,d2
0x604B978A  F1 E8        mov d2,a0
0x604B978C  F0 60        movhu (a0),d0
...
0x604B97B8  CD 62 F7 B0 0C  call 0x604B8F1A,[d2,a2,a3],0xC
...
0x604B97DC  F1 E9        mov d2,a1      ; 这里仍需要 d2=a3+0xC
0x604B97DE  F0 61        movhu (a1),d0
0x604B97E0  F8 06 0C     mov (12,a2),d1
0x604B97E3  9D           mov a3,a1
0x604B97E4  CD F4 FB F0 78  call 0x604B93D8,[d2,d3,a2,a3],0x78
```

`0x604B8F1A` 的调用帧保存 `d2`，所以 `d2` 在 `0x604B97DC` 仍是 `a3+0xC`；stock 的 `d2` 是跨调用存活的状态，不只是 `a0` 的中间值。

### 3.2 桩的行为

旧包尾部：

```
0x605F272F  59 04        mov (4,SP),d1
0x605F2731  5A 08        mov (8,SP),d2     ; <-- 恢复入口 d2（错误）
0x605F2733  5B 0C        mov (12,SP),d3
0x605F2735  5D 10        mov (16,SP),a1
0x605F2737  5E 14        mov (20,SP),a2
0x605F2739  5F 18        mov (24,SP),a3
0x605F273B  9C           mov a3,a0
0x605F273C  20 0C        add 0xC,a0
0x605F273E  F8 FE 1C     add 0x1C,SP
0x605F2741  DC 4B 70 EC FF  jmp 0x604B978C
```

只设置 `a0`，`d2` 回到入口值（verifier 用 `0x33330001` 作为入口）。在 `0x604B97DC`，`mov d2,a1` 得到 `0x33330001` 而不是 `ctx+0xC`；`movhu (a1)` 读错地址，publisher B 的 `[d2,d3,a2,a3]` 也带错 `d2`。**这不是寄存器“恢复不配平”，而是把 stock 的写入值恢复成了旧值。**

### 3.3 为什么 14/14 没抓到

`tools/verify_hsl_a_sim.py:166`：

```python
and got['d1'] == 0x22220001 and got['d2'] == 0x33330001
```

它把 `d2` 的恢复值当作正确断言；`case_rc` 的 `resume` 只要求 PC 回到 `RET_A`，不继续执行返回后的 publisher B 路径。因此 libsim 全绿只证明“桩本身按当前错误契约跑完”，不能证明“stock 后续路径等价”。

### 3.4 修法

1. 在 `a3` 从 `(24,SP)` 恢复后，设置 `d2=a3+0xC`，再设 `a0=a3+0xC`；不要再从 `(8,SP)` 恢复 `d2`（或恢复后立即覆盖）。
2. 更新 verifier：`D2==CTX+0xC`；增加从 `0x604B978C` 继续到 `0x604B97DC`、并检查 `a1==CTX+0xC`、`(a1)==0xF00D` 路径的用例。
3. 更新 model 的“stub 只负责 a0”说明（当前 `build/HSL_A.model.json` 的 notes 明确写“桩只负责 a0=ctx+0x0C”，这是根因描述错误）。

---

## 4. 其他 A′ 发现

### 4.1 F2：页 MMIO 读

旧/当前 A 桩都读：

```
0x605F2659  mov 0x9E001834,a2; mov (a2),d0
0x605F2663  mov 0x9E001838,a2; mov (a2),d0
0x605F266D  mov 0x9E005834,a2; mov (a2),d0
0x605F2677  mov 0x9E005838,a2; mov (a2),d0
```

BUILD-NOTES §7 已将其列为“零 MMIO”设计偏离和真机风险。静态无法证明这些读无副作用、无 bus fault；**在 simulator-only 之外不得使用**。若必须保留页判断，应改为非 MMIO 的状态来源，或在真机上先单独验证这 4 个读。

### 4.2 F4：model 地址表陈旧

`build/HSL_A.model.json`：

```json
"targets": {
  "stub_a": "0x605F2600",
  "stub_app1": "0x605F2669",
  "template": "0x605F2AB0"
}
```

旧包实际 APP1 桩 `0x605F2746`，模板常量 `0x605F277F`，运行期 BUF `0x605F2A00`；当前包 APP1 `0x605F2752`。`0x605F2669` 落在 A 桩内部，按该地址解码会得到伪指令（本审计第一次就踩到，后来改用 `0x2746`/`0x2742` 才对）。`template 0x605F2AB0` 也不是实际模板常量。该表必须修，否则 model/verifier/审计会系统性错位。

### 4.3 F5：verifier 盲区

除 d2 外，verifier 的 `case_rc` 只用 `RET_A` 作为 `resume`，不覆盖：

- 返回后 `0x604B97DC` 的 `d2` 使用；
- `0xC==0xF00D` 与非 `0xF00D` 两条后续分支；
- publisher B 的 `[d2,d3,a2,a3]` 帧。

所以“14/14”不能作为“stock 等价”证据，只能作为“桩内分支”证据。

### 4.4 F6：count 语义

A 桩每次进入先从常量重拷 96 B 模板（`0x605F2620..262A`），随后在 `0x605F2727..272C` 对 +40 的 `count` 做 +1。因此每次记录 `count` 都是 1；若文档/模型把它解释为“累计进入次数”，则不符。需明确语义；若累计，勿重拷模板的 count 单元。

### 4.5 门禁诚实性

- `model_gate --pkg`：MODEL_OK（7 预测/4 可读出），rc0。
- `check_stub_region 0x605F2600 caller 0x604B9786 need 479`：STUB_OK，段3 余 457,216 B，rc0。
- `audit_beta_pack`：[OK]，hook=8414，matrix 未改，rc0。
- `patch_check --run`：2 个 insert PASS；reaches 1/2，`0x604B9781 bne 0x604B97A3` 是条件钩点的线性窗口假阴性，rc1。按 `docs/WORK-LAW.md §9.2.1`，模拟器专用探针允许“`--jump` + 6 B 窗口引用扫描 + libsim”替代；**生产五门不放宽**。本报告不把该 rc1 当作 package 缺陷，但要求文档明确“reaches 1/2”。
- `verify_hsl_a_sim.py`：14/14 PASS，closed=True（当前 e715 包；旧包 t150 也自报 14/14，但同样有 F1 盲区）。

---

## 5. B0 对象布局审核

### 5.1 证据成立的部分

独立抽查（`analysis/00_0100_40300020.decoded.bin`，base `0x60021020`）与 B0 一致：

- `0x60483227  FA 12 38 39  mov d0,(14648,a2)`：安装器写 `X+0x3938`；`0x60483209` 是安装器入口。
- `0x60482FDF  FA 13 38 39  mov d0,(14648,a3)`：init 清三个当前指针。
- `0x604831C4  mov 0x668,a1` / `0x604831CF  mulqu 0x1058,d2`：槽基址 `X+0x668+idx*0x1058`。
- `0x6048312F` getter；`0x604B4B24` 读 `ctx+0x3C0` 并返回 `O+0x1D`。
- `0x6048325C` / `0x6048326D` 对 `u16[X+0x394C]` 做 retain/release；release 内未见 free。
- `+0x10` 的 ds 读取在 `0x604B9766/68`（`mov (16,a0),a0` / `(16,a1),a1`）。
- `+0x1D..+0x80` 100 B look 块由 getter 返回；B0 的“不是纯 HSL 子对象”判断成立。

### 5.2 B0 的边界

- `+0x18/+0x1A` 仍是未证：B0 的全镜像 `(24,aN)/(26,aN)` 扫描没有连到 `O` 的数据流；这只能说明“本扫描未发现”，不能证明“无读者”。B0 已如实写“未证”，可接受。
- `+0x00..+0x0F`、`+0x14`、`+0x1C`、`+0x81..` 未知；克隆会带上未定义语义。
- refcount 在 `X+0x394C`，克隆件不在计数体系内；release 只减不 free（未证释放钩）。
- **B1 的闸门**：ART/Color Creator 下 `O!=0` 仍静态未证；B0 §1.3 的 P0 是必要前置。**B1 不能开始**，不是“B0 文档不够好”，而是证据边界如此。

### 5.3 B0 小问题

字段表 `+0x81..+0x84` 宽度写 3，实际 `0x84-0x81+1=4`；`+0x84` 与“0x84 B 头”的口径需统一。低严重度，不影响 B1 判断。

---

## 6. 交叉结论

- A′ **不是“可上真机”的包**：F1 使正常 HSL 返回路径带错 `d2`；F2 的 4 个 MMIO 读未证；F3 表明审计对象在审计期间被重建；F4/F5 使模型/verifier 对 F1 失明。
- B0 的字段与生命周期证据**足以支持“当前不能克隆、B1 需 P0”**；B0 没有把未证字段写成已证，这是正确的。
- 因此：**A′ FAIL；B0 PASS_WITH_FINDINGS（F7 low）；B1 被 P0 blocking，不能开始。**

---

## 7. 最小修复清单（按顺序）

1. **F1**：A 桩返回前设 `d2=a3+0xC`（旧 `0x605F2731` / 当前 `0x605F273D` 附近；不要再恢复旧 d2）；重建后用 verifier 继续执行到 `0x604B97DC`。
2. **F2**：移除/替换 4 个页 MMIO 读；未完成前 A′ 只允许 simulator-only。
3. **F3**：冻结 t150 原始 sha `14e27cda…` 或明确以当前 `e715cab0…` 重审；记录重建人/时间。
4. **F4**：修 `build/HSL_A.model.json` 的 `stub_app1`/`template` 地址与说明。
5. **F5**：verifier 的 `d2` 断言改为 `CTX+0xC`，增加 `0x604B978C→0x604B97DC` 用例。
6. **F6**：明确 count 语义；累计则不要重拷模板 count。
7. **B0/F7**：修 `+0x81..+0x84` 宽度；B1 等 P0 通过（ART 下 `O!=0` 且 `O+0x1D` 可读）再启动。

---

## 8. 复现与证据

```bash
# 快照（注意任务 sha 与当前文件不一致）
sha256sum build/HSL_A.BIN
# 14e27cda…（任务） / e715cab0…（审计时当前）

# 旧包 decoded 布局
python - <<'PY'
import sys; sys.path.insert(0,'tools')
from mn10300_dis import Decoder
B=0x60021020; b=open('.tmp/hsl_a/HSL_A.decoded.bin','rb').read()
for pc,nb,raw,mn,ops,rule in Decoder().disasm(b,0x604B9786-B,0x60,B):
    print(hex(pc),raw.hex(),mn,ops)
PY

# 门禁/验证
python tools/model_gate.py --pkg build/HSL_A.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 479
python tools/audit_beta_pack.py build/HSL_A.BIN
python tools/patch_check.py --run build/HSL_A.BIN .tmp/hsl_a/hsl_a_check.json
python tools/verify_hsl_a_sim.py
```

**本报告证据等级**：hook/桩/stock 指令与地址 = 静态已证；`d2` 路径 = 静态已证（stock 指令 + 桩尾部）；14/14 = 模拟；页 MMIO 副作用 = 未证；B0 字段 = 静态已证/未证（按 B0 标注）；B1 前提 = 未证。

**未做**：未写卡、未刷机、未构建、未修改 A′/B0 产物；未对当前 e715 包做完整重审（只做了 d2/APP1 目标的定点复核）。
