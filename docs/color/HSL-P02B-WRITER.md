# HSL P0.2B-writer-only 探针（HSL_P02B_W，t209）

> **⚠️ 已撤回（2026-11-26，t210 FAIL）**：本文的“writer 命中”不是 stock writer 的证据。校验器的 trampoline 从 H1 桩直接跳到 H2/H3/H4/HW 桩，桩尾被改成 `jmp t1..t5`，**stock `0x604AB437/0x604AB4AE/0x604AB579` 从未执行**；`W` 由桩写、`M` 是 `out+0x3C4` 回显、`N=03` 是 H3 对预置前 3 条 bit15 的计数。t209 不能作为 writer 证据，不得据此上卡。审计见 `docs/color/HSL-P02B-WRITER-AUDIT.md`。
>
> **相机 P0.3 仍用同一 BIN（第 15 张卡）**：它的 sidecar 只标 stub-safety，不证明 stock writer。真机拍 V/N/M/P 后读 `W/M/N/D/G/S`，才是 writer 层的语义测试；`W=0` 判死，`W=1` 才进入 consumer/ISP。

只读·只进模拟器/静态门。回答一个问题：**V/N/M/P 族标准档下，HSL writer `0x604AB437` 是否命中，并在命中时把 mask 写进 `out+0x3C4`、把 12 条记录的 bit15 数出来？**

本包不含 consumer/C 元组观测（t207 的 consumer 证据已被 t208 审计判为不可区分"入口命中"与"真正写 dst"，且 `C` 读的是无写者单元）。本轮只回答 writer，且用**同一个 `em10_run` 进程连跑四枪**。

## 1 包结构

| 项 | 值 |
| --- | --- |
| 产物 | `build/HSL_P02B_W.BIN`（69,599,232 B） |
| sha256 | `c2eb2f447eeeba8cf39d402076ae7833574fe4eb87605e0cfc58534994cca4d6` |
| 构建器 | `tools/build_hsl_p02bw.py` |
| 校验器 | `tools/verify_hsl_p02bw_sim.py` |
| allow / 覆盖 | `build/HSL_P02B_W.allow.json`（7 段） |
| sim sidecar | `build/HSL_P02B_W.BIN.sim.json` |
| caps profile | `verify_caps.py --pkg hsl_p02bw` |
| 代码区 | `0x605F2610..0x605F28C9`（761 / 1008 B） |
| 模板 | 96 B @`0x605F2909`（随代码长度浮动） |
| 数据区 | `0x605F2A00..0x605F2B10`（272 B） |

### 钩（5 个，全部只读）

| 钩 | 地址 | 原始字节 | 桩 | 恢复点 | 桩长 |
| --- | --- | --- | --- | --- | --- |
| H1 | `0x604AB1C7` | `4304f82004f84010` | `0x605F2610` | `0x604AB1CF` | 193 B |
| H2（writer 内） | `0x604AB4AE` | `fa15c403f003` | `0x605F26D1` | `0x604AB4B4` | 95 B |
| H3（记录区） | `0x604AB579` | `fa11ac03dff0d8` | `0x605F2730` | 无（含 stock `ret`） | 118 B |
| H4（dirty） | `0x604789CF` | `93f82b087ef80204` | `0x605F27A6` | `0x604789D7` | 74 B |
| HW（APP1 写行） | `0x604F8F4E` | `431cf1d0fac0bc00` | `0x605F27F0` | `0x604F8F56` | 246 B |

H3 的 7 B 窗口里第 4..6 字节是 stock 的 `ret [d2,d3,a2,a3],0xd8`：桩把它**重放**（`df f0 d8`），并在其前面重放 stock 的 `mov d0,(940,a1)`（`fa 11 ac 03`）——这是本轮修掉的一处真缺陷（此前误写成 load，会把 stock 的 store 丢掉）。

### EXIF 行（每张一行，96 B 定长，右补零）

```
P02W P=00000000 O=00000000 W=0 M=0000 N=00 D=00000000 G=0 S=00
```

| 字段 | 偏移 | 宽度 | 含义 |
| --- | --- | --- | --- |
| P | 7 | 8 hex | `*(obj+0x30)`（= filter） |
| O | 18 | 8 hex | `*(ctx+0x3C0)` |
| W | 29 | 1 | writer 是否命中（H2 直接把 `'1'` 写进模板） |
| M | 33 | 4 hex | `u16[out+0x3C4]`（mask） |
| N | 40 | 2 hex | 12 条记录里 bit15 置位的条数 |
| D | 45 | 8 hex | `dirty`（H4 重放后的 d3） |
| G | 56 | 1 | 门状态三位（mask≠0 / out+8 bit16 / ctx+0x64 bit2） |
| S | 60 | 2 hex | 本张命中位图（bit0..3=H1..H4），值 = 本张序号；未命中写 `00` |

写点 `0x61894CA4`，只写 96 B，不碰 `0x61894C90..97`。

### 未命中哨兵（t193 B2）

数据区两份 96 B：活缓冲 `+0x00`、哨兵母本 `+0x60`。HW 先算本张字段 → 拷活缓冲到 EXIF → 用母本回填活缓冲 → 清 `D_CTX`。因此下一张未命中时字段就是哨兵，绝不继承上一张。

## 2 单进程四枪（t193 B1）

`tools/verify_hsl_p02bw_sim.py` 只调用一次 `tools/em10_run.py`：

1. 把 5 个桩尾的 `jmp` 改指 trampoline（H1/H2/H4/HW 的 5 B 尾跳、H3 的 3 B `ret` + 4 B 填充）；
2. driver 放在 `0x605F3800`，`STATE=0x605F2C40`，`RING=0x605F2C80`（4 槽 ×0x60），`--stop` = driver 的 `finish` 标签；
3. trampoline 依次给下一枪喂参数（`A1=OUT`、`D1=*(OUT+0x3C4)`、`A3=OUT`…），每枪把 EXIF 24 字拷进对应环槽，`STATE++` 后分派下一枪；
4. 四枪：hit → hit（同输入）→ miss（只跑 HW）→ hit（换输入：mask 0x1234、dirty 0x20004、ctx+0x434=0x5A）。

**禁止**每步 `subprocess.run` 拼接、**禁止**预 poke dst（`out+0x3C4` / `dirty` 只由 driver 在 shot 内写）。

实测四行（同一次进程）：

```
shot1  P02W P=0101007A O=00000000 W=1 M=07DF N=03 D=00010008 G=7 S=01
shot2  P02W P=0101007A O=00000000 W=1 M=07DF N=03 D=00010008 G=7 S=02
shot3  P02W P=00000000 O=00000000 W=0 M=0000 N=00 D=00000000 G=0 S=00
shot4  P02W P=0101007A O=00000000 W=1 M=1234 N=03 D=00020004 G=7 S=04
```

## 3 WORK-LAW §5.4.1 证据表

| 工具 | 结论 | 证据 |
| --- | --- | --- |
| **静态** | writer `0x604AB437` 的 mask 写点在 `0x604AB4AE`（`mov d1,(964,a1)`，`a1=out`）；记录区 12 条 ×0x18 在 `out+0x2A4`；H3 的 7 B 窗口含 stock `ret` | 钩字节：`dc49741400cbcbcb`(H1) / `dc23721400cb`(H2) / `dca9711400cbcb`(H3) / `dcd79d1700cbcbcb`(H4) / `dca2980f00cbcbcb`(HW)；`patch_check --jump` 5/5 PASS；32 位绝对引用扫入 5 个钩窗口 **0** |
| **libsim** | 同一进程四枪：W=1/M=07DF/N=03 的 hit 行、第二张 S=02（差分而非累积）、miss 行纯哨兵、第四张 M=1234/D=00020004/G=7/S=04 | 桩：上述 5 个；造的 ctx/out/ds：`OBJ=0x61E00000`、`CTX=0x61E01000`、`OUT=0x61E02000`、`LIST=0x61E03000`、`DIRTY=LIST+0x40`；输入：`OUT+0x3C4=0x07DF`、`OUT+8=0x10000`、`CTX+0x64=4`、`CTX+0x434=0x03`、`OUT+0x2A4+0x18*0..2=0x8000`、`*(LIST+8)=0x10008`；期望 vs 实际见上四行，`closed=true` |
| **om-emu** | 未跑（本轮只做 writer-only 包，t208 已证此模拟器会话进不到 HSL 调用链；要证需要另建场景，不能拿 0 命中当反证） | — |
| **五门** | 安全放行，**不等于语义已证** | MODEL_OK(6/3)；STUB_OK×5；audit_beta_pack `[OK] hook=8414`（矩阵未改）；patch_check `--run` **ALL PASS**（inserts 5 + reaches 5）；`--jump` 5/5；second_verify 裸跑 `PASS(block=0, warn=81)`、带 allow `PASS(0,0)`；独立逐字节 diff 81 段 / 895 B、7 个声明区外 **0 B**；caps `hsl_p02bw` **CAPS_OK 5/5**（同一 BIN 默认 release profile 仍 `CAPS_FAIL 9/11` = 未放宽） |
| **真机** | 未做；离线只剩"这一会话不执行该路径"与"真实 ART/标准档 writer 是否真被调用"两个未知 | — |

## 4 偏差与未证边界

1. **H3 尾部**：窗口 7 B 里含 stock `ret`，桩里重放 `mov d0,(940,a1)` + `ret [d2,d3,a2,a3],0xd8`；桩后补 4 B `0xCB` 填充，使尾跳有 5 B 改写空间。
2. **D_CTX 归还**：HW 每次写行后清 `D_CTX`（t193 要求"H1 未命中要清零"）；H2 读到 0 时 H 打 `FF`（本包无 H 字段，逻辑保留在 builder 注释里）。
3. **W 直接写入模板**：H2 命中时把 ASCII `'1'` 写进活缓冲的 W 位（不是写到数据单元再格式化），少一条描述表项。
4. **S 语义**：本张命中位图；值取 `D_HWN`（本张序号），未命中写 `00`；HW 在算完 d3 后把四个计数器抄进 `D_LH*`，所以下一枪的差分基准是上一枪。
5. **om-emu / 真机未跑**（见上表）。
6. 本包与 P1B/P1C/ARTP01/P02/B3P0 同占 `0x605F2600..0x605F2B10`，互斥单用。

## 5 复现

```bash
python tools/build_hsl_p02bw.py                 # 构建（会先删除旧 BIN）
python tools/verify_hsl_p02bw_sim.py            # 单进程四枪，closed=true
python tools/model_gate.py --pkg build/HSL_P02B_W.BIN
python tools/check_stub_region.py --target 0x605F2610 --caller 0x604AB1C7 --need 193   # 其余四桩同理
python tools/audit_beta_pack.py build/HSL_P02B_W.BIN
python tools/patch_check.py --run build/HSL_P02B_W.BIN .tmp/hsl_p02bw/hsl_p02bw_check.json
python tools/verify_caps.py --bin build/HSL_P02B_W.BIN --pkg hsl_p02bw --verbose
```

不写卡、不刷机。
