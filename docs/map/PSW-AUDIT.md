# PSW / MDR 参数审计（t18）

> 背景：`t12` 修了 `tools/em10_run.py` 等 4 份手抄的 32 槽寄存器表里的 **10/11 互换**
> （GNU sim 的真值是 `10=MDR, 11=PSW`，见 `.tmp/olya/toolchains/mn103-gnu-src/sim/mn10300/mn10300-sim.h:66-79`）。
> 本文件评估：**历史上凡是写了 `PSW=`/`MDR=` 或按名字比较这两个槽的脚本与实验，其证据还算不算数。**
>
> 结论先行：**没有任何一条交付结论因此失效**；但有一条「寄存器守恒」判据（look4 系的 `PSW` 项）
> 在旧工具下**比较的是 MDR 槽**，需要重建镜像后复核，已作为待办登记在本文件 §4。

- 环境：`G:\em10fw`，镜像 `analysis/00_0100_40300020.decoded.bin`（21,364,672 B，base `0x60021020`）
- 引擎：`.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe`（PFMN002 线协议）
- 方式：只读扫描 + 引擎级复核；未构建、未刷机、未推送、未改任何产品代码

---

## 1. 结论速览

| # | 对象 | 旧行为 | 影响 | 等级 |
|---|---|---|---|---|
| 1 | `tools/verify_b62.py:100`（C23 传 `{'D0':0,'PSW':0}`） | `PSW=0` 写进 slot 10（MDR） | payload **逐字节相同**（两槽默认都是 0）⇒ C23 结论不变 | 无影响（已证） |
| 2 | `tools/verify_hook_look4.py:228`、`tools/verify_hook_look4b.py:262`（`must_same` 含 `'PSW'`） | `'PSW'` 解析到 slot 10，**比较的是 MDR** | 「寄存器守恒」里 PSW 那一项**从未被真正验证**；MDR 相同是额外证据但名字不对 | **需复核 → t21 已按「不重建、只改文档」处理**（B13–B16 改为「PSW 未验证」，见 §4） |
| 3 | `tools/verify_beta_modeprobe.py:105,145` | 用同名表，但只取 `PC/D0/D1/A0` | 不涉及 PSW/MDR | 无影响 |
| 4 | `tools/emu_fn_probe.mjs:54`（om-emu 探针，`psw: 10`） | — | **正确**：om-emu 自己的布局就是 `PSW=10`（§2） | 无影响 |
| 5 | `.tmp/simrun.py:8` | 第五份副本，曾是 `PSW, MDR` | 上面 #2/#3 用的就是它 ⇒ #2 的缺陷仍在代码里 | **t21 已修**（`from mn103_regs import ORDER as REGS`，回归 `PASS`，见 §6.2） |
| 6 | `.tmp/hook_verify.py:105`、`.tmp/libsim_nomap.py:19`、`.tmp/try_mask7.py:4` | 含错表 | 只按名字取 `PC/D0/D1/A0`，输出里没有 PSW/MDR 行（实测 `.tmp/hook_*.txt` 无 `PSW`） | 无影响 |
| 7 | `build/*.sim.json`（109 个） | — | `grep PSW\|MDR` = **0 命中** ⇒ 归档证据未被污染 | 无影响 |
| 8 | `docs/archive/one-offs/hook-scaffold.md:272` | 写成 `…SP,PC,PSW`（第 11 项） | 文档口径错，属于第 11 项应为 `MDR` | 文档偏差 |
| 9 | `tools/verify_b62.py:15`（docstring） | 说 C24「把 PSW 调到…」 | 实现是 `D0=1/D0=0` 驱动 `cmp` 的 Z 位，根本没动 PSW | 文档偏差 |

---

## 2. 根因：两套布局，名字一样、编号差 1

| 来源 | 声明 | 10 | 11 |
|---|---|---|---|
| GNU sim（**PFMN002 payload 的语义**） | `mn10300-sim.h:66-79`：`REG_MDR 10 / REG_PSW 11` | MDR | PSW |
| om-emu 自己的核 | `refs/om-emu-main/emu/src/core/cpu.mjs:9`：`export const D0 = 0, A0 = 4, SP = 8, PC = 9, PSW = 10, MDR = 11, …` | **PSW** | **MDR** |

手抄表把 **om-emu 的顺序**写进了 **GNU sim 的 payload**，于是 10/11 互换。
harness 侧 `mn103_runner.c` 是 `State.regs[i] = initial[i]` 纯直通（`.tmp/olya/tools/mn103_runner.c:62,106,133`），
没有按名字重排的中间层，所以「名字」只存在于 Python 端的清单里 —— 清单写反，写读就全反。

---

## 3. 引擎级复核（实测，命令可复制）

### 3.1 `--reg PSW=` 现在落在 slot 11，且真 PSW 会随指令变化

```bash
python tools/em10_run.py --pc 0x60021020 --stop 0x60021024 --breakpoint 0x60021024 \
  --reg PSW=0x0FFF --code 0x60021020:0x145ffc0 --limit 5 --out .tmp/t18/r1_psw.json
```

`0x60021020` 是复位头第一条 `FA FC FF F0` = `and 0xf0ff,PSW`。结果：

```
status=returned  slot8 SP = 0x61e00800
                 slot9 PC = 0x60021024
                 slot10   = 0x0        ← MDR，没被 and 动过
                 slot11   = 0xff       ← 0x0FFF & 0xF0FF，PSW 真的被执行了
```

### 3.2 同一份负载用**旧表**跑，`PSW=0x0FFF` 落到 slot 10

脚本 `.tmp/t18/old_map_replay.py`（自建 PFMN002，旧表 `[…,'SP','PC','PSW','MDR',…]`，其余与新表一致）：

```
新表 ORDER[10:12] = ['MDR', 'PSW']
旧表        [10:12] = ['PSW', 'MDR']
新表: status=returned slot10=0x0   slot11=0xff   PC=0x60021024
旧表: status=returned slot10=0xfff slot11=0x0    PC=0x60021024

旧表下 dict(zip(REGS, registers))["PSW"] = 0xfff  ← 实际是 MDR 槽
真 PSW(slot 11) = 0x0
```

⇒ 旧工具里凡写 `'PSW'` 的地方，写的、读的、打印的都是 **MDR**；真 PSW 始终保持 payload 里的默认 0。

### 3.3 C23 那种 `PSW=0` 是**逐字节等价**的（所以无影响）

`tools/em10_run.py:190` 是 `regs = {name: 0 for name in REGISTERS}` —— 两槽默认都 0。
实测（同一脚本的 `payload()`）：

```bash
python -c "... payload({'D0':0,'PSW':0,'PC':0x604803AF,'SP':0x61E0F000}, 新表) vs 旧表 ..."
→ payload 长度 21364852 21364852  逐字节相同 = True
```

所以 `verify_b62.py:100` 的 C23 在旧表下发出的字节与新表**完全一致**，结论不受影响。

---

## 4. 唯一真需要复核的一条：look4 系的 `PSW` 判据（t21 已处理：改文档 + 修表）

**状态（t21）**：按「不重建镜像、只改文档 + 只改工具」处理完毕。
- `.tmp/simrun.py` 的表已改成 `from mn103_regs import ORDER as REGS`（对外接口 `simrun.REGS` 名不变），
  所以这两个 look4 脚本**下次跑**时 `must_same` 里的 `'PSW'` 才真的指向 slot 11（真 PSW）。
  回归见 §6.2（结构 + 引擎实测 + 旧表负例，`PASS`）。
- 文档侧：`B13-look4.md`、`B14-look4.md`（两处）、`B15-look4.md`、`B16-look4.md` 已把
  「`D1/D2/D3/A1/A3/SP/PSW` 与原厂逐位相同」改成「`D1/D2/D3/A1/A3/SP` 相同；`PSW` **未验证**」，
  并各链回本文件。受影响行：`B13-look4.md:234`、`B14-look4.md:87`、`B14-look4.md:161`、
  `B15-look4.md:78`、`B16-look4.md:68`。
- **仍未实证**：B13–B16 的镜像不在仓库（见下），所以「PSW 与原厂相同」这句话现在是**未知**，
  不是**已证**。重建镜像后照下面的命令复核；在那之前不要在任何下游文档里引用 PSW 相同。

- 判据：`tools/verify_hook_look4.py:228` `must_same = ['D1','D2','D3','A1','A3','SP','PSW']`，
  `tools/verify_hook_look4b.py:262` 同名单。
- 解析表：这两个脚本用的是 `.tmp/simrun.py`（`import simrun`），第 8 行原先手抄 `[...,'SP','PC','PSW','MDR',...]`，
  **不是** `tools/verify_b32_chain.py`，所以 t12 的修复没有覆盖它们。t21 已把该文件改为 import 单一真值。
- 旧行为：`dict(zip(REG, registers))['PSW']` = `registers[10]` = **MDR**（§3.2 已证）。
  即：这条判据实际比较的是「MDR（`call` 写入的返回地址寄存器）相同」，真 PSW 从未参与比较。
- 受影响的文档表述（t21 已改，原样留档）：
  - `docs/firmware/beta/B13-look4.md:234`、`B14-look4.md:87`、`B14-look4.md:161`、
    `B15-look4.md:78`、`B16-look4.md:68`：原写「`D1/D2/D3/A1/A3/SP/PSW` 与原厂逐位相同」。
    其中 D1/D2/D3/A1/A3/SP 的结论**照旧成立**（这些名字的槽位没错），只有 `PSW` 一项是空的，
    现在这五处都改成了「`PSW` **未验证**（旧寄存器表把 `PSW` 写到 `MDR`；无对应镜像可复核）」并链回本文件。
- **为什么现在不能复核**：`build/B13_look4.BIN`、`B14_look4.BIN`、`B14b_look4.BIN`、
  `B15_hook_stocktables.BIN`、`B16_hook_datapool.BIN`、`B16b_hook_slot71.BIN` 全部不在仓库里
  （`ls build/B1[3456]*.BIN` 无输出，`.sim.json` 也没有）。重建它们属于任务约束里排除的「构建固件」。
- 复核命令（重建镜像后照抄即可，脚本本身不用改 —— 它比较的是真实 `registers` 数组，只受表影响）：

```bash
# 先把 .tmp/simrun.py:8 的 REGS 换成 tools/mn103_regs.py 的 ORDER（或在脚本里 import 它）
python tools/verify_hook_look4.py                 # B13
python tools/verify_hook_look4b.py --tables stock # B15/B16 系
# 看输出 "[寄存器守恒] … PSW" 那一行的 PASS/FAIL
```

- 保守判断（拆开讲，别把「没写 PSW」当成「PSW 一定相同」）：
  - 插点 `0x60479A27` 原来的 `FA D0 30 12`（`add 0x1230,a0`）被换成 5 字节 `DC D9 65 96 00`
    = **`jmp (d32,PC)`**（`tools/mn10300_dis.py:305` 的规则），位移 +0x009665D9 ⇒ 目标 `0x60479A27+0x9665D9 = 0x60DE0000`（stub）。
  - stub 源码 `tools/hooks/look4_stub.s` 的助记符统计：`mov ×9、cmp ×4、bra ×4、beq ×4、add ×1` ——
    **没有任何写 PSW 的指令**（无 `and imm,PSW` / `or imm,PSW` / `mov Am,EPSW` / `lcc`）。
  - 但 `cmp`/`beq` 本身**改标志位**，所以「交接点的 PSW 必然与原厂相同」并不能从静态直接推出；
    必须用重建后的镜像实测。**没有实证就不写「已证」**，这里登记为「待复核」。

---

## 5. 文档偏差清单（t18 只登记；t21 只订正了 B13–B16 的 `PSW` 措辞）

| 文件:行 | 现在写的 | 实际 |
|---|---|---|
| `docs/archive/one-offs/hook-scaffold.md:272` | 寄存器顺序 `D0,D1,D2,D3,A0,A1,A2,A3,SP,PC,PSW`（A0 是第 4 个） | 第 11 项是 **MDR**，PSW 是第 12 项；A0 是 0 基下标 4 / 1 基第 5 个 |
| `tools/verify_b62.py:15`（docstring） | 「C24 libsim：把 PSW 调到原 bne 不跳的那一位」 | 实现（`:105-116`）是 `D0=1` → `cmp` 相等 → `Z=1` → `bne` 不跳；从未设置 PSW |
| `docs/firmware/probe-harness.md:33-34` | 「`psw=10`」「探针会把 `PSW & ~0x800`（关中断）」 | 这段是 **om-emu 探针**（`tools/emu_fn_probe.mjs:54` 的 `IDX.psw = 10`），在 om-emu 布局下**正确**；但和 libsim 的 10=MDR 混在一起极易读错，建议加一句「om-emu 编号，不是 PFMN002 编号」 |
| `docs/firmware/beta/B13/B14/B15/B16-look4.md`（§4 所列四处五句） | 原写「…SP/PSW 与原厂逐位相同」 | PSW 那项从未验证（MDR 那项是真比过的）；**t21 已改成「PSW 未验证」并链回本文件** |

---

## 6. 已知遗留

1. **`--dump` 只解析不生效**（`tools/em10_run.py:140` 收参数，全程没有使用；t10 已记录，t12 未处理）。
   现在要看内存只能：`--rw/--rwx/--rw-any` 建的区会整段进 `result['memory']`，
   再用 `--out` 拿完整 `hex`（stdout 只打前 512 B）。写脚本时不要指望 `--dump` 缩小捕获范围。
2. ~~`.tmp/simrun.py:8` 的错表**仍在**（t12 只修了 `tools/` 下的 4 份）~~ —— **t21 已修**：
   该文件现在 `sys.path` 指向 `tools/` 后 `from mn103_regs import ORDER as REGS`，
   对外接口仍是 `simrun.REGS`（`tools/verify_hook_look4.py`、`tools/verify_hook_look4b.py`、
   `tools/verify_beta_modeprobe.py` 三个引用方的 `--help` 均已实测可 import）。
   回归脚本 `.tmp/t21/test_simrun_regs.py`（结构 + 引擎实测 + 旧表负例）输出 `PASS`、rc=0：
   - 结构：`REGS[10]=='MDR'`、`REGS[11]=='PSW'`、与 `mn103_regs.ORDER` 逐槽相同、无 `FAULT/RAMB` 残留；
   - 引擎（`0x60021020` 的 `and 0xf0ff,PSW`）：传 `PSW=0x0FFF` → slot 11 = `0x000000FF`、slot 10 = `0`；
   - 负例（把旧表 monkeypatch 回去跑同一实验）：slot 10 = `0x00000FFF`、slot 11 = `0` ⇒ 旧表确实把 PSW 写进 MDR。
3. `.tmp/hook_verify.py:105`、`.tmp/libsim_nomap.py:19`、`.tmp/try_mask7.py:4` 也带同款错表；
   它们目前只用 `PC/D0/D1/A0`，但谁下次改成读 `PSW` 就会踩同一个坑（t21 未动，写范围外）。
4. `tools/emu_fn_probe.mjs` 走的是 om-emu 编号（`psw=10`），与 libsim 的 PFMN002 编号不同，
   两边脚本不要互相抄 `IDX`。

---

## 7. 附：本次跑过的命令与产物

（t18 的取证命令见下表前半；t21 的订正与回归命令在 `t21` 那几行。）

| 命令 | 结果 | 产物 |
|---|---|---|
| `python tools/em10_run.py --pc 0x60021020 --stop 0x60021024 --breakpoint 0x60021024 --reg PSW=0x0FFF --code 0x60021020:0x145ffc0 --limit 5 --out .tmp/t18/r1_psw.json` | returned；slot10=0、slot11=0xff | `.tmp/t18/r1_psw.json` |
| `python .tmp/t18/old_map_replay.py` | 新表 slot11=0xff / 旧表 slot10=0xfff | `.tmp/t18/old_map_replay.json` |
| payload 等价比对（§3.3） | 逐字节相同 = True | — |
| `python .tmp/t18/scan_copies.py`（全仓手抄表扫描，含 `.tmp`） | 4 处仍在：`.tmp/simrun.py:8`、`.tmp/hook_verify.py:105`、`.tmp/libsim_nomap.py:19`、`.tmp/try_mask7.py:4` | 见 §1 表 |
| `ls build/B1[3456]*.BIN` | 无输出（look4 镜像全丢） | — |
| `grep -rn "PSW\|MDR" build/*.sim.json` | 0 命中 | — |
| **t21** `PYTHONIOENCODING=utf-8 python .tmp/t21/test_simrun_regs.py` | `PASS`，rc=0（结构 5 项 + 引擎 4 项 + 负例 5 项，明细见 §6.2） | 脚本 `.tmp/t21/test_simrun_regs.py` |
| **t21** `python -m py_compile .tmp/simrun.py` | 通过 | — |
| **t21** `python tools/verify_hook_look4.py --help`、`verify_hook_look4b.py --help`、`verify_beta_modeprobe.py --help` | 三个引用方全部 import 成功（rc=0） | `.tmp/t21/*.err`（均为空） |
| **t21** `grep -n "SP/PSW" docs/firmware/beta/B1[3-6]*-look4.md` | 旧措辞已清零；五处均含「`PSW` **未验证**」+ `../../map/PSW-AUDIT.md` 链接 | 见 §4 |
