# HSL uploader 门台架（t196）

**结论（一句话）**：HSL 真门在 `0x60479A77`，条件是
`*(out+0x3C4) != 0 && (force || (*(ctx+0x64) & 0x4))`；
门开时 `out+0x1434..0x1458` 的十个指针指向的数据被写进 ISP `0x9E000000` 的
`+0x1400/+0x1600`、`+0x1800/+0x1C00`、`+0x1A00/+0x1E00`、`+0x2000/+0x2200`、`+0x2400/+0x2600`
十块（前两对 32 位字拷贝，后三对 `movhu` 2 B→4 B 零扩展）。libsim 实测：门开的 6 个用例
**十块全部逐字节等于预期**；门关的 10 个用例 ISP 目标区 **0 字节写入**；`out+8` 的 bit16
**单独并不开门**（它只是 prologue 计算 `force` 的输入之一）。

证据等级：**libsim 动态 + stock 反汇编**。合成帧、合成指针、ISP 是模拟 RAM 而不是 MMIO；
未上机、未写卡、未构建固件。

---

## 1. 反汇编证据（全部来自 `analysis/00_0100_40300020.decoded.bin`）

上传器入口 `0x60479960`：

```
60479960  mov a0,(8,SP)        ; ISP base（调用者给 0x9E000000）
60479963  mov a1,(12,SP)       ; ctx
...
604799C7  mov (12,SP),a0
604799C9  mov (12,a0),d0       ; out = *(ctx+0x0C)
604799CC  mov d0,(4,SP)
```

`(16,SP)` 是 1 字节 **force** 标志，入口后由 prologue 置 1，之后可能被 41C/420 的比较块清 0；
它的计算用到 `out+8` 的 bit16 等输入，**但门本身不读 bit16**（见 §3 用例 `bit16_only`）。

三个门（同一个函数里互相独立）：

| 门 | 位置 | 条件 | 落点 |
| --- | --- | --- | --- |
| 41C | `0x604799D4` | `*(out+0x41C)!=0 && (force \|\| ctx[0x64]&0x1)` | `base+0xC00`，0x400 B，源=`*(out+0x41C)` |
| 420 | `0x60479A01` | `*(out+0x420)!=0 && (force \|\| ctx[0x64]&0x2)` | `base+0x400`（再由 `*(out+0x1230)` 表写 `base+0x800`） |
| HSL | `0x60479A77` | `*(out+0x3C4)!=0 && (force \|\| ctx[0x64]&0x4)` | 见下表十块 |

HSL 段：

```
60479A77  mov (4,SP),a0
60479A79  mov (964,a0),d0      ; *(out+0x3C4)  mask
60479A7D  cmp 0x0,d0 / beq 60479a92
60479A81  movbu (16,SP),d2     ; force
60479A84  cmp 0x0,d2 / bne 60479a95
60479A88  mov (12,SP),a0
60479A8A  mov (100,a0),d0      ; ctx+0x64
60479A8D  btst 0x4,d0          ; mask 语义：测 bit2
60479A90  bne 60479a95
60479A92  clr d1
60479A95  mov 0x1,d1 / extbu d1 / mov d1,(12,SP)   ; 决定字节写回 (12,SP)
```

`(12,SP)` 的**决定字节**随后同时充当「是否继续下一对」的开关（`0x60479AF6` 每对之后重测），
所以帧槽 `(12,SP)` 在门之后**不再等于 ctx** —— 这一点在搭台架时很容易踩到。

十块拷贝（每对 0x200 源 → 0x200/0x200 目标）：

| 目标 | 源指针 | 方式 |
| --- | --- | --- |
| `+0x1400` | `out+0x1434` | 32 位字 |
| `+0x1600` | `out+0x1438` | 32 位字 |
| `+0x1800` | `out+0x143C` | 32 位字 |
| `+0x1C00` | `out+0x1444` | 32 位字 |
| `+0x1A00` | `out+0x1440` | `movhu`（2 B→4 B） |
| `+0x1E00` | `out+0x1448` | `movhu` |
| `+0x2000` | `out+0x144C` | `movhu` |
| `+0x2200` | `out+0x1450` | `movhu` |
| `+0x2400` | `out+0x1454` | `movhu` |
| `+0x2600` | `out+0x1458` | `movhu` |

注意源指针的读取顺序是 `1434,1438,143C,1444,1440,1448,...`（第 3/4 对与第 5/6 对的偏移是**交错**的），
台架按代码顺序建立指针，不能按目标顺序推。

门关时：`0x60479A92 clr d1` → `(12,SP)=0` → `0x60479A9C beq 0x60479AF6` → `0x60479AF6` 处
`mov (12,SP),d0 / cmp 0 / bne` 不成立 → 直接 `0x60479AFC ret [d2,d3,a2,a3],0x24`。

## 2. 台架与帧布局

`.tmp/t196/bench.py`：从 **门入口** 进（绕开 prologue 里两个需要更多映射的 `call`），
栈帧由 harness 直接构造在 `SP=0x61E20800`：

| 槽 | 值 |
| --- | --- |
| `(4,SP)` | `out = 0x61E02000`（0x1500 B） |
| `(8,SP)` | `ISP = 0x9E000000` |
| `(12,SP)` | `ctx = 0x61E01000`（0x200 B，`+0x64` 放门位） |
| `(16,SP)` | `force` 字节（0/1） |

`out` 内：`+8` = bit16、`+0x3C4` = mask、`+0x41C`/`+0x420` = 41C/420 的源指针、
`+0x1230` = 420 的附加表（本台架置 0）、`+0x1434+4*i` = 十个源指针。
源数据 10×0x200 图案 `0x30 + i*0x10 (+1 for upper half)`，因此每块可唯一识别。

停止点：
- 门开 → `--stop 0x60479B8F`（第五对写完、最后一条 `ret` 之前）；
- 门关 → `--stop 0x60479AFC`（早退 `ret` 之前）。

用 `--stop` 而不是让 `ret` 执行，避免帧不匹配带来的假 fault（本任务只关心写没写、写了什么）。

映射：`--code 0x60479000:0x1000`、`--rw-any 0x9E000000:0x4000`、
`--rw-any 0x61E00000:0x6000`（ctx/out）、`--rw-any 0x61E10000:0x8000`（源与 41C/420 源）、
`--rw-any 0x61E20000:0x2000`（栈）。

41C/420 对照用例必须从 `0x604799D4` 进（它们在 HSL 门之前），并用 `--reg A0=out+0x41C`。

## 3. 用例表（17 例，全部 `returned`/`memory_fault`，无超时）

| 用例 | mask | bit16 | ctx[0x64] | force | 指针 | 结果 | HSL 十块 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mask0_all_bits | 0 | 1 | 0x4 | 1 | 合法 | returned | 0 B（门 1 否决） |
| mask_on_all_off | 0x7F | 0 | 0 | 0 | 合法 | returned | 0 B（门 2 否决） |
| **bit16_only** | 0x7F | 1 | 0 | 0 | 合法 | returned | **0 B**（bit16 单独不开门） |
| bit16_force | 0x7F | 1 | 0 | 1 | 合法 | returned | 10/10 逐字节 |
| bit16_ctx | 0x7F | 1 | 0x4 | 0 | 合法 | returned | 10/10 |
| force_only | 0x7F | 0 | 0 | 1 | 合法 | returned | 10/10 |
| ctx_only | 0x7F | 0 | 0x4 | 0 | 合法 | returned | 10/10 |
| ptr_legal_on | 0x7F | 1 | 0 | 1 | 合法 | returned | 10/10 |
| **ptr_null_on** | 0x7F | 1 | 0 | 1 | 全 0 | **memory_fault** `pc=0x60479ABB addr=0x0 size=4` | 0 B |
| **ptr_unaligned_on** | 0x7F | 1 | 0 | 1 | +1 | returned | 写满但**内容错位**（无对齐检查、不 fault） |
| **ptr_oor_on** | 0x7F | 1 | 0 | 1 | `0x90000000` | **memory_fault** `pc=0x60479ABB addr=0x90000000 size=4` | 0 B |
| ctl_41c_hsl_off | 0 | 1 | 0x4 | 1 | 合法 | returned | 0 B；`+0xC00` 被写 |
| ctl_420_hsl_off | 0 | 1 | 0x4 | 1 | 合法 | returned | 0 B；`+0x400` 被写 |
| ctl_41c_ctxbit0 | 0 | 1 | 0x1 | 0 | 合法 | returned | 0 B；`+0xC00` 被写（41C 自己的门） |
| ctl_420_ctxbit1 | 0 | 1 | 0x2 | 0 | 合法 | returned | 0 B；`+0x400` 被写（420 自己的门） |
| ctl_all_on | 0x7F | 1 | 0 | 1 | 合法 | returned | 10/10；同时 `+0xC00`/`+0x400` 被写 |
| ctl_41c_off_force0 | 0 | 1 | 0 | 0 | 合法 | returned | 0 B；41C 也不写（负控） |

"HSL 十块逐字节"用每块期望内容（前四块 32 位拷贝=源原样；后六块 `movhu`=低 16 位为源、高 16 位 0）
与回读内存逐字节比较，10/10 才算过。

## 4. 关键发现

1. **门是 `mask && (force || ctx bit2)`**。`out+8` 的 bit16 不在门里；它只是 prologue 计算
   `force` 的输入之一。因此「bit16 或 ctx bit2 任一成立就上传」的旧口径**不准确**：bit16 单独成立时，
   如果 prologue 没有把 `force` 置 1，HSL 十块一个字节都不写（用例 `bit16_only`）。
2. **指针没有校验**。null 与越界指针在 `0x60479ABB` 直接 data fault（`kind=1, size=4`）；
   未对齐指针不 fault，但读出的数据整体错位，十块内容全错。也就是说 mask 与 force 一旦成立，
   上传路径对 `out+0x1434..0x1458` 是「无条件信任」。
3. **三套门各自独立**：41C 用 `ctx+0x64` bit0、420 用 bit1、HSL 用 bit2；`force` 对三者通用。
   41C/420 写的是 `+0xC00`/`+0x400`(和 `+0x800`)，与 HSL 的 `+0x1400..+0x2600` 不重叠，
   同时在开时两段都写（`ctl_all_on`）。
4. **`(12,SP)` 在门之后是决定字节**，不再是 ctx；任何在门后还想用 `(12,SP)` 取 ctx 的读法都会读错。

## 5. 边界（不要外推）

- 台架**绕过 prologue**（`0x60479960..0x604799D4`），`force` 是 harness 注入的，
  不是由真实比较逻辑算出来的；因此本报告**不**证明「真机上 force 何时为 1」。
- ISP 窗口在 libsim 里是普通 RAM，**不是真 MMIO**：本报告只证明「代码在这十条总线地址上
  写入了这些字节」，不证明 ISP 硬件消费它们。
- 合成 `out`/`ctx`/源指针，不是真实照片的上下文；未验证 `out+0x3C4` mask 在真机上何时非零。
- 未上机、未写卡、未构建固件、未改任何正式 tools。

## 6. 复现

```bash
python .tmp/t196/bench.py            # 17 例，输出 .tmp/t196/results.json
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x458A57 --len 0x90    # 0x60479A77 起
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x4589B4 --len 0x50    # 0x604799D4 起（41C/420）
```

`results.json` 里带 `model` 段（三个门的布尔表达式、十个目标偏移、源指针偏移、拷贝方式）
与 `summary` 段（用例数、逐字节通过的用例数、0 写入用例数、fault 列表）。
