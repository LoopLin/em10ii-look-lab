# HSL-A′ v3.2：REAL 表 + 零 MMIO + 桩尾 d2 契约

> 任务：t159（模拟器 only，不写卡、不刷机）。
> 产物：`build/HSL_A.BIN`（69,599,232 B，sha256 `70857c24eccdd3ece4ff16129f0f59bbf1defe0cfb3009b6e5947fa12c081124`）、
> `build/HSL_A.allow.json`、`build/HSL_A.model.json`、`tools/build_hsl_a.py`、`tools/verify_hsl_a_sim.py`。
> 前序：v3.1（t157）经 t152 审计判 FAIL，blocking 项即本文 §1 的 F1。

## 0. 结论

t152 的 blocking 项（**F1：桩尾恢复旧 d2**）已修：桩退出时不再恢复进入时的 d2，而是按 stock
`0x604B9786` 的语义重建 **`d2 = a3 + 0xC`**，再 `a0 = a3 + 0xC`，跳回 `0x604B978C`。
下游 `0x604B97DC` 的 `mov d2,a1` / `movhu (a1),d0` 因此读到 `ctx+0x0C`（之前读到的是调用前的哨兵值）。

libsim 由 19 项扩到 26 项，`closed=true`。**新增的两个用例专门盯这个盲区**：
`b1_d2_contract`（桩返回时 d2）与 `b2_sink_reads_ctx0c`（真的在 `0x604B97DC` 执行两条指令）。

## 1. 相对 v3.1 的改动（对应审计 7 条）

| # | 审计要求 | 落点 |
|---|---|---|
| F1 | 桩尾不恢复旧 d2，`a3` 恢复后 `d2=a3+0xC`，再 `a0=a3+0xC`，跳 `0x604B978C` | `build_hsl_a.py` A 桩尾：删 `mov d2,(8,sp)` 保存与 `mov (8,sp),d2` 恢复，改 `mov a3,d2` / `add 0xc,d2` |
| F1' | verifier 删旧 `d2==0x33330001` 断言、期望 `d2==a3+0xC`，并加 `0x604B97DC` 用例 | `case_rc()` 的 ok 判据 + 新用例 `b1_d2_contract` / `b2_sink_reads_ctx0c` |
| F3 | 记录进入时的 d3（页选择位 0x8/0x10000 靠它），RC3 标 advisory | 模板 `+50 d3`；RC3 文案见 §4 |
| F4 | `rec_cnt` 改名 `nonempty_words`，只声明“记录区非空” | builder/verifier/model/本文全量改名 |
| F5 | 补 `out+0x1438/0x144C/0x1454` 三个指针 | 模板 `+54/+58/+62`；libsim 断言三者落在 `ds..ds+0xBD4` |
| F6 | bit16 标 self-set（桩自己置、自己读） | model json + 本文 §4 |
| F7 | 重跑 libsim 与门禁、出本文 | §5 / §6 |

代码 491 → **518 B**（预算 1024 B，余 506 B）；BIN 其余部分不变（仍是 stock 容器 + 两个钩）。

## 2. A 桩（365 B @ `0x605F2600`）

帧 `0x1C`，保存 `d1@4 d3@12 a1@16 a2@20 a3@24`（**不再保存 d2**）。流程：

1. `a1 = *(12,a2)`（out）；把 96 B 模板常量拷进 `0x605F2A00`；
2. 记录 `d3`（进入值，模板 `+50`）；`out+8`、`out+0x3C4`(mask)、`out+0x00/+0x04`（页源 PH/PL）、
   `out+0x41C`、`ctx+0x64`、`ctx+0x0C`（模式 id）、`ds+0x300/0x3C0/0x450`；
3. 按 REAL 表判据开门：扫 `ds+0x2A4..ds+0x3C3`（72 个 u32），统计既非 `0x3F003F00` 也非 0 的
   word 数 → `nonempty_words`（REAL=72、FLAT=0）；`==0` → RC1；
4. RC2（`ds+0x300|0x3C0|0x450 == 0`）、RC3（页源 `out+0x00|out+0x04 == 0`，**advisory**：这只说明
   页头源为 0，不证明 page enable 的 ISP 语义）、RC4（`out+0x3C4` 已非 0）；
5. 全过才 `mov 0x605F5A64,a0; mov 0x7df,d0; call 0x604B922D,[d2,d3,a2,a3],0x50`；
6. 返回后 `a2=(20,sp)`、`a1=out`、`a0=0x605F2A00` 重装，记录 `out+0x1438/0x144C/0x1454`（`+54/+58/+62`），
   复核 mask（RC6）、补 `out+8 bit16` 并读回（RC7，**self-set**）、否则 RC8；
7. 写 `ctx+0x42F`（builder 门关闭支判据）、RC、计数；恢复 `d1/d3/a1/a2/a3`；
8. **`mov a3,d2` → `add 0xc,d2`**（F1）→ `mov a3,a0` → `add 0xc,a0` → `add 0x1c,sp` → `jmp 0x604B978C`。

APP1 桩 57 B @ `0x605F276D`：`mov a0,(28,sp)` → 24 字循环把 `0x605F2A00` 拷到 `0x61894CA4` →
`mov a0,d0; add 0xbc,d0; jmp 0x604F8F56`。

钩字节：`0x604B9786 → dc7a8e1300cb`（6 B）、`0x604F8F4E → dc1f980f00cbcbcb`（8 B）。

## 3. 96 B 模板（`0x605F2A00`，APP1 桩拷到 EXIF）

| off | 宽 | 内容 |
|---|---|---|
| 0 | 8 | magic `HSLA3v2 ` |
| 8 | 4 | `out+8` |
| 12 | 2 | mask（`out+0x3C4`）|
| 14 | 2 | 模式 id（`ctx+0x0C`）|
| 16 | 4 | `out+0x41C` |
| 20 | 4 | `ctx+0x64` |
| 24/28/32 | 4×3 | `ds+0x300 / ds+0x3C0 / ds+0x450` |
| 36/40 | 4×2 | 页源 `out+0x00 / out+0x04` |
| 44 | 2 | 计数（调用次数）|
| 46 | 1 | RC |
| 47 | 1 | `nonempty_words`（0..72）|
| 48 | 1 | `ctx+0x42F` |
| **50** | **4** | **进入时的 d3**（F3）|
| **54/58/62** | **4×3** | **`out+0x1438 / 0x144C / 0x1454`**（F5）|
| 66 | 30 | ASCII ` A3v2 rc46 ne47 f42f48 d3@50 ` |

## 4. 原因码（RC）

| RC | 含义 | 说明 |
|---|---|---|
| 1 | 记录区空/被压平 | `nonempty_words == 0`；**只证明空，不证明 12 条记录有效** |
| 2 | 表区三个锚点全 0 | `ds+0x300|0x3C0|0x450 == 0` |
| 3 | 页头源为 0 | `out+0x00|out+0x04 == 0`；**advisory**，不声称 page enable 已证 |
| 4 | mask 已非 0 | 别人先写过 `out+0x3C4` |
| 6 | 调用后 mask 仍非 0x7DF | publisher A 没把 mask 写回 |
| 7 | bit16 没置住 | self-set 失败 |
| 8 | 全到位 | 调过 publisher A 且 bit16 已置 |

`0` = 桩没跑到写 RC 的路径（不会出现在“正常结束”的样本里）。

## 5. 门禁（模拟器探针口径，全部在构建后跑）

| 门 | 命令 | 结果 |
|---|---|---|
| 模型 | `python tools/model_gate.py --pkg build/HSL_A.BIN` | **MODEL_OK**（12 条预测 / 可读出 5 个）|
| 桩区 | `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 518` | **STUB_OK**（段 3 `[0x603F0000,0x60662000)`，余 457,216 B）|
| 容器 | `python tools/audit_beta_pack.py build/HSL_A.BIN` | **[OK]** `hook=8414`，matrix 未改动 |
| 插桩 | `python tools/patch_check.py --run build/HSL_A.BIN .tmp/hsl_a/hsl_a_check.json` | inserts **2/2 PASS**；reaches **1/2**（见下）|
| 跳转 | `python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/hsl_a/HSL_A.decoded.bin` | **PASS** |
| 跳转 | `python tools/patch_check.py --jump 0x604F8F4E 0x605F276D --blob .tmp/hsl_a/HSL_A.decoded.bin` | **PASS** |
| 引用扫描 | 全镜像 4 字节小端，两钩窗口（起址与窗口内任意地址两种口径）| **0 命中** |
| 二次校验 | `python tools/second_verify.py build/HSL_A.BIN --base stock/...BIN` | PASS `block=0, warn=28`（全是“落点不在已知表”）|
| 二次校验（带 allow）| `... --allow .tmp/hsl_a/second_verify_allow.json` | PASS `block=0, warn=0`；独立复核 28 段 / 448 B **落在声明区之外 0 字节** |

**reaches 1/2 的性质**：失败项是 `0x604B9781 bne 0x604B97A3`——`check_reach()` 只在
`[entry, insert+16)` 的线性窗口里扫描，任何目标大于插入点的分支都判“可绕过”，它不建 CFG。
这条 `bne` 是 stock 自己的条件跳变（`btst 0x1000` 一类），不是本包的插桩缺陷；按
`docs/WORK-LAW.md` §9.2.1，模拟器专用包的判据用 `--jump 2/2 + 窗口引用扫描 0 + libsim` 替代，
**未放宽任何门禁脚本**。

## 6. libsim（`tools/verify_hsl_a_sim.py`，26 项全 PASS，`closed=true`）

- RC 分支：`rc1_recs`(RC1,`nonempty_words=0`)、`rc2_zero`、`rc3_pagesrc`、`rc4_mask`(mask 原样 `0x0123`)
- RC8：`rc8_ok`、`rc8_mask`(`out+0x3C4=0x7DF`)、`rc8_bit16`(`out+8=0x410000`)、`rc8_nonempty_full`(72)、
  `rc8_d3`、`rc8_p1438_in_ds`/`rc8_p144C_in_ds`/`rc8_p1454_in_ds`、`rc8_mode`(0x0DF0)、`rc8_f42f`(1)、
  `rc8_ps_islands`(1,2)、`rc8_p1434`/`rc8_p1440`/`rc8_p143C`(=`ds+0x150/0x450/0x2D0`)
- **F1 盲区**：`b1_d2_contract`（桩返回 `d2 == 0x61E1000C == CTX+0xC`，`a0` 同）、
  `b2_sink_reads_ctx0c`（`pc=0x604B97DC` 起跑、`stop=0x604B97E0`：`A1 == CTX+0xC`、`D0 == 0x0DF0`）
- 其他：`rc6_nomask`（测试副本把 call 改指 `retf` 空桩）、`app1_copy`（96 B 逐字节）/`app1_d0`/`app1_a0`
- 静态：`code_matches_build`、`tpl_const`、`hook_a`、`hook_app1`、`code_tail_zero`、`buf_area_zero`、
  `real_ds_used`、`flat_ds_absent`、`no_mmio`、`rec_area_const`

**关于 b2 的诚实说明**：从 `0x604B978C` 一路执行到 `0x604B97DC` 的**整条** stock 路径在 libsim 里跑不通——
`0x604B97B8 call 0x604B8F1A` 之后会进入真实对象图（实测 fault `address=0x61E03434`，我们只映射了
`0x61E00000` 起的合成对象）。所以 F1 用两步证明：`b1` 证明桩产出的 `d2` 正确，`b2` 证明下游那两条
指令真的会把它当作 `ctx+0x0C` 指针。两步合起来覆盖了审计所指的“桩尾 → sink”这段契约，
但**不等于**整条函数在 libsim 里跑通。

## 7. 剩余风险 / 限制

1. **RC3 是 advisory**：`out+0x00/+0x04` 非 0 只说明页头源被填过，page enable 的 ISP 语义仍未证（v3 起一直如此）。
2. **bit16 是 self-set**：桩自己置位、自己读回；uploader/ISP 是否消费这个位仍需真机看画面。
3. **1438/144C/1454 未逐条定性**：只断言“落在 REAL 表范围”，未区分具体偏移（v3 笔记里记过
   `ds+0x690/0x3C0/0x480`，未复核，本文不据此下结论）。
4. **`nonempty_words` 只是非空计数**：12 条记录是否有效（锚点/长度/家族）仍需另一条线判。
5. **REAL 表是固件自己在 `ctx+0x24A!=0` 时用的那份**；标准档正常不会走到，副作用（是否要配别的字段）未证。
6. 全包**模拟器 only**，未写卡、未刷机、未碰 `tools/flash.py`；`0x605F2600..0x605F2806` 与 P40b/T0/LOOKS/P1B/P1C 同段，互斥。

## 8. 复现

```bash
python tools/build_hsl_a.py                     # 生成 build/HSL_A.BIN + allow + .tmp/hsl_a/{hsl_a.patch,hsl_a_check.json}
python tools/model_gate.py --pkg build/HSL_A.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 518
python tools/audit_beta_pack.py build/HSL_A.BIN
python tools/patch_check.py --run build/HSL_A.BIN .tmp/hsl_a/hsl_a_check.json
python tools/verify_hsl_a_sim.py                # closed=true 才算过
python tools/second_verify.py build/HSL_A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN \
       --allow .tmp/hsl_a/second_verify_allow.json
```
