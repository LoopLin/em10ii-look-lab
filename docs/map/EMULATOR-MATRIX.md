# 三模拟器能力矩阵（Phase 1）

> 目的：把本仓库能用的三个模拟器写成**可复用配方**，并说清每个模拟器**能证什么、不能证什么**。
> 只读分析：本文件不产出固件补丁、不刷机、不构建固件。
> 证据等级标记：`D` = 静态已证（读代码/字节）、`X` = 动态已证（在模拟器里跑出来）、
> `I` = 推断、`N/A` = 本机不可用（附实测原因）。

## 0. 结论速览

| 模拟器 | 是什么 | 能证 | 不能证 | 本机状态 | 等级 |
|---|---|---|---|---|---|
| **libsim + `tools/em10_run.py`** | GNU binutils mn10300 libsim（**已打 strict 补丁**）+ 我们自己的 PFMN002 驱动，镜像 = E-M10 II 主块 | 单函数/单基本块的语义、寄存器与内存副作用、派发表的槽位走向（含 wrap）、未映射访问的第一现场 | 中断/时间/外设、多任务、跨函数完整链（需要每条路径都显式映射） | ✅ 可用，13 MB 引擎在位 | `X` |
| **strict + `penf_emulator.py`** | 上游 fishku 的**严格**驱动（PFMN002 同协议），镜像写死 PEN-F 3101 且校验 sha256 | （若能跑）只显式映射区、未映射即停的"最小语义"执行 | 我们这台机器（E-M10 II）——镜像与哈希都不对口 | ❌ 不可用：引擎缺失 + 镜像缺失 + 哈希门（见 §2.3） | `N/A` |
| **om-emu** | 整机 HLE（JS，自己一套模型/端口表），`E120` 模型 == E-M10 II | 端到端 GUI/按键/卡/播放行为；**运行副本内存**与我们的镜像逐字节一致 | 大部分相机内部代码路径（HLE 缺口：`0x6047/0x6048/0x6049` 三页 0 指令）；不是指令级验证器 | ⚠️ 能启动，但 boot 后停在 DRAM `0x8a100007`（581 insns），本仓库现有 pc-hit 脚本给出的是伪迹 | `X`（有限） |

**关键结构发现（`D`）**：本仓库 `.tmp/olya/toolchains/mn103-gnu-src/sim/mn10300/interp.c:21-22,121,236-240,270-273`
已经带着 strict 补丁（`penf_fault_*` 全局 + `/* PEN-F: no implicit memory regions. */`），
`tools/mn103_runner.c:27-28,108,126,137` 也在读这些全局。
所以 **"libsim" 与 "strict" 不是两套引擎，而是同一个已打 strict 补丁的引擎 + 两个驱动 + 两块不同镜像**——
"严格模式"的行为（只认显式映射区、未映射直接停）在我们现有实验里**已经是默认行为**，不需要另装一个引擎。

---

## 1. libsim（主引擎，`tools/em10_run.py`）

### 1.1 入口与"没有 CLI"这件事

```
引擎（真程序，13,458,378 B）：.tmp/olya/toolchains/mn103-gnu-build/.libs/penf-mn103.exe
                              ^^^^^^ 必须带 .libs/；同级 mn103-gnu-build/penf-mn103.exe 是 52 KB libtool wrapper，不能用
驱动：tools/em10_run.py        （也可直接用 tools/verify_b32_chain.py 里的 sim()）
镜像：analysis/00_0100_40300020.decoded.bin，21,364,672 B = 0x145FFC0，基址 0x60021020
```

引擎**没有命令行**：`penf-mn103.exe --help` 不解析参数，直接读 stdin，回一行
`Truncated harness input`（rc=0，`X`）。协议全部在 stdin/stdout 上：

```
stdin : b'PFMN002\0'
      + struct.pack('<6I', limit, stop_pc, trace_limit, n_regions, n_bps, trace_tail)
      + struct.pack('<{n_bps}I32I', *bps, *regs)          # regs 按 §1.2 的 32 槽顺序
      + 每区: struct.pack('<5I', start, len(data), mask, capture, alias) + data
stdout: JSON {status, attempted, completed, signal, registers[32], memory[{address,hex}],
              fault{kind,pc,map,address,size}|null, before_last_instruction, trace[], trace_truncated}
```

- `mask`：`1|2|4` = r/w/x 位。`3` = rw scratch（零填充）；`5` = rx（从镜像切片）；
  `7` = rwx（**既可写又可执行**，桩页/自改页必须用 7）。
- `capture`：`1` = 运行后回传该区内容（`memory[].hex`）；`2` = 变化才回传。
- `status ∈ returned / breakpoint / memory_fault / instruction_fault / simulator_stop`（`D`：`tools/mn103_runner.c:126-130`）。

### 1.2 32 个寄存器槽的正确顺序（**这是最大的坑**）

ground truth = `.tmp/olya/toolchains/mn103-gnu-src/sim/mn10300/mn10300-sim.h:66-82`：

| 槽 | 0-3 | 4-7 | 8 | 9 | **10** | **11** | 12 | 13 | 14 | 15 | … | 23 | 24 | 25 | 26 | 27 | 28 | 29 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 寄存器 | D0-D3 | A0-A3 | SP | PC | **MDR** | **PSW** | LIR | LAR | MDRQ | E0 | … | SSP | MSP | USP | MCRH | MCRL | MCVF | FPCR |

- `penf_emulator.py:25-27` 的 `REGISTERS` 与此**逐槽一致**（`mdr`=10, `psw`=11）→ 正确（`D`）。
- 我们这边**曾经**是错的（t10 记录、t12 已修）：`tools/em10_run.py` / `verify_b32_chain.py` /
  `verify_b37_chain.py` / `watch_field.py` 各自手抄了一份表，把 **10 写成 PSW、11 写成 MDR**，
  槽 15-31 也标成 `FAULT/Z/XY/R0..R7/RAMB/RAR/U/VC/EXB/CRT/UNK`。harness 的
  `tools/mn103_runner.c:106` 是 `State.regs[i]=initial[i]` 直通、没有换名层 →
  当时 **`--reg PSW=…` 实际写进 MDR，打印的 PSW/MDR 也是互换的**。
  现在四处统一 `from mn103_regs import ORDER`（`tools/mn103_regs.py`，`D`：与
  `.tmp/olya/.../sim/mn10300/mn10300-sim.h:66-79` 的 17 个 `REG_*` 逐项对照），
  回归命令 `python tools/em10_run.py --selftest`（见 §7 第 1 行）。
- 结论：**新写驱动请 `from mn103_regs import ORDER`**，不要再手抄 32 槽。

### 1.3 配方（`em10_run.py`）

```bash
python tools/em10_run.py --pc 0x60483209 --stop 0x60483259 \
  --reg A0=0x61E00000 --reg A1=0x61E04000 --reg D0=1 \
  --code 0x60021020:0x145ffc0 \        # 整块镜像当 rx（21 MB，harness 上限 256 MB）
  --rw-any 0x61E00000:0x8000 \         # 合成 scratch（零填充）；镜像内的切片要用 --rw / --rwx
  --limit 5000 --trace 200 --out .tmp/t10/<name>.json
```

- `--stop` 给**函数最后一条 `ret` 的地址**（不是返回地址哨兵）：执行到它就停，状态干净。
- `--code` 只映射你给的范围，**不会自动映射整个镜像**；不映射 = 第一条指令就 `memory_fault`（§1.4 坑 2）。
- `--dump` 是解析了但**没被使用**的参数；要读内存就靠 `--out` 里的 `memory[].hex`（§1.4 坑 6）。

### 1.4 实测坑清单（全部本机复现，`X`）

| # | 坑 | 复现/证据 |
|---|---|---|
| 1 | 用 `.libs/` 之外的 52 KB wrapper 会静默失败 | 只有 `.libs/penf-mn103.exe` 是 13 MB 真程序 |
| 2 | **不映射代码 = 第一条指令就 fault**，`attempted=1`、`fault.pc == PC`、`map=2`、`size=1` | 实测：只给 `--rw-any` 不给 `--code` 时 `status=memory_fault, attempted=1`，`fault.pc` 就是入口地址 |
| 3 | `--rw` 只接镜像内区间，给外地址直接退出：`code span outside image: 0x61e00000-0x61e08000` | `--rw / --rwx` 从镜像切片，**合成内存必须用 `--rw-any`** |
| 4 | 区间重叠 → 引擎 rc=2，stderr `Overlapping regions` | 例如 `--rw-any 0x61E00000:0x8000` 与 `--rw-any 0x61E02000:0x40` 同时给 |
| 5 | 镜像长度是 `0x145FFC0` 不是 `0x1460000`；`--code 0x60021020:0x1460000` 直接 `code span outside image` | `ls -l` → 21,364,672 B；`models.mjs` 的 `rom_len` 也是 `0x145ffc0` |
| 6 | 打印只输出每个 capture 的前 512 B；`--dump` 不生效 | 全量数据在 `--out` 的 JSON 里，字段是 `hex`（不是 `data`） |
| 7 | `--poke addr=hex` 落在所有区间之外时**静默丢弃**，不报错 | `tools/em10_run.py:118-121` 只在区间内替换 |
| 8 | 断点停在 `jmp (a1)` 时 `A1` 已是**跳转目标** | §1.5 实验 C：PC=0x604B8D86 时 A1=handler 地址，不是槽地址 |
| 9 | `trace` 是"每条指令执行前的快照"，最后一条不一定等于最终 PC；用 `registers[9]` 取最终 PC | §1.5 实验 C 的 `trace[-1]` = 0x604B8D73，`registers[9]` = 0x604B8DA1 |

### 1.5 三个定点实验（`X`，全部在本机跑通，产物在 `.tmp/t10/`）

**实验 A — `0x60483209` tone 表登记 API 的两个分支**

```bash
# 槽位先塞一个表指针 0x605d8144（44 81 5d 60），再看 force 位
python tools/em10_run.py --pc 0x60483209 --stop 0x60483259 \
  --reg A0=0x61E00000 --reg A1=0x61E04000 --reg D0={1,0} \
  --code 0x60021020:0x145ffc0 --rw-any 0x61E00000:0x8000 \
  --poke 0x61E04000=44815d60 --limit 5000 --out .tmp/t10/exp1_force<D>.json
```

| D0（force） | status | insns | `obj+0x3938` | `obj+0x3938` | 槽位 `0x61E04000` 内容 |
|---|---|---:|---|---|---|
| 1 | returned | 30/30 | **0x605d8144** | 0 | `00 00 00 00 …`（被清零） |
| 0 | returned | 30/30 | **0x605d8144** | 0 | `44 81 5d 60 …`（保留） |

- 结论（`X`）：函数把**槽位里的指针登记进 `obj+0x3938`**，force=1 时**清零槽位**、force=0 时保留。
  与 `docs/firmware/simulator-harness.md` §5 记录的 `obj+0x3938 = 0x605d8144 / counter = 0 / slot = 0 / 30 insns` **逐项吻合**（该文档没记 force=0 这一支）。
- 隐含：`+0x3938` 计数器全程为 0，说明本次走的是"计数为 0"的快路径而不是限流分支。

**实验 B — HSL 数据集的 mask 字段就是 `+0xBD0`（把我 t4 的表边界结论从静态推到动态）**

```bash
# 只跑 0x604B9854 这一条：movhu (3024,a0),d0    —— 3024 = 0xBD0
python tools/em10_run.py --pc 0x604B9854 --stop 0x604B9858 --reg A0=<数据集起点> \
  --code 0x60021020:0x145ffc0 --limit 10 --out .tmp/t10/exp2_<addr>.json
```

| A0 | `D0`（动态读出） | 镜像直读 `u16@start+0xBD0` | 备注 |
|---|---|---|---|
| 0x605ED848（n0 默认） | `0x000003CF` | `0x3CF` | flag@+0xBD2=0, pad@+0xBD3=0 |
| 0x605F0798（n4 平表） | `0x000007DF` | `0x7DF` | 与 `docs/color/hsl-writer.md:22-23` 的 0x7DF 一致 |
| 0x605F5A64（n11 真集） | `0x00000000` | `0x0000` | 描述符区被清零 |
| 0x605F6638（n12） | `0x000003CF` | `0x3CF` | 步长 0xBD4 的下一记录 |

- 结论（`X`）：`0x604B9854` 这条指令读出的就是 `start+0xBD0`，且四张表的 mask 互不相同 →
  **`+0xBD0` 是 mask 字段、记录长 0xBD4、0x605F5A64 与 0x605F0798 各占一条记录**这三件事不只是字节对齐的推断，
  而是被"真执行了一条读指令"钉住的。`docs/map/data-classification.md` 里 `0x605F5A64 = 3028`、
  `0x605F0798 = 3028` 的边界列可以并列引用本实验。

**实验 C — `0x60601CC4` 32 槽绝对键派发表：槽位、线性探测与 wrap**

```bash
python tools/em10_run.py --pc 0x604B8D4E --reg A3=<key> --reg SP=0x18010800 \
  --code 0x60021020:0x145ffc0 --rw-any 0x18010000:0x2000 \
  --breakpoint 0x604B8D86 --trace 200 --limit 400 --out .tmp/t10/exp3_<key>.json
```

代码（`D`，0x604B8D4E 起）：`cmp 0x1,a3 / bcs 默认`（键门 a3≥1）、`cmp 0x20003e9,a3 / bhi 默认`（a3≤0x020003E9）、
`d0=(a3&0x1F)<<3`、`a2=0x60601CC4`、`a1=a2+d0`；不命中就 `add 0x8,a1`，`cmp 0x60601DC4,a1` 到头则 `mov a2,a1` 回绕；
`mov (4,a1),a1`、`jmp (a1)`（PC 0x604B8D83/0x604B8D86）。

| A3（键） | bucket | 走到 | insns | 结论 |
|---|---|---:|---|---|
| 0x1 | 1 | `0x604B8D88` | 15 | 直接命中槽 1 |
| 0x020000C8 | 8 | `0x604B8D9D` | 32 | 槽 8/9 不中 → 槽 10（`X`：trace 里 A1 依次 0x60601D04→0x60601D0C→0x60601D14） |
| 0x020003E9 | 9 | `0x604B8D9F` | 32 | 槽 9/10 不中 → 槽 11 |
| 0x0200009B | 27 | `0x604B8D9D` | 15 | 槽 27 直接命中 |
| 0x0200007F | 31 | `0x604B8D99` | 15 | **最后一个槽（0x60601DBC）命中** |
| 0x1F | 31 | 槽 31（`0x60601DBC`）不中 → `add 8` 越界到 `0x60601DC4` → 绕回 base 槽 0（key=0）→ 默认 `0x604B8DA1` | 26 | **wrap 实测**：trace 里 `#18 PC=604b8d77 A1=0x60601dc4` → `#21 PC=604b8d80 A1=0x60601cc4` |
| 0x1234 | 20 | 槽 20-26 全不中，槽 26 key=0 → 默认 | 65 | 首次遇到空槽即停（不是绕整圈） |

- 结论（`X`）：**这张表确实是 32 槽 × 8 B、区间 `0x60601CC4..0x60601DC4`、线性探测 +8、越界回绕到基址**，
  `0x60601DC4` 是它的**末边界**（不是下一张表的起点而已）。槽内容与我的静态 dump（见 `.tmp/t10/` 里的表转储）逐槽一致。
- 附注（`I`）：从 `0x604B8D4E` 直接进（不经过真实的调用者）时，默认分支 `0x604B8DA1` 会 `mov (0,SP),a1` →
  在空栈上以地址 0 取字节而 fault（`X`：`fault.pc=0x604B8DA4, address=0, size=1`）。这是**入口不对**的正常表现，不是表的问题。
- 邻居表（`D`，同一形状第二份）：`0x60601DC4..0x60601EC4` 是**另一张** 32 槽表，被第二派发块用
  —— 基址 `mov 0x60601dc4,a2`（PC `0x604B8BD7`，imm32@`0x604B8BD9`），回绕判定 `cmp 0x60601ec4,a1`（PC `0x604B8BED`，imm32@`0x604B8BEF`），
  键是**相对键**（`d3 = a3 + 0xfefeff9d`，PC `0x604B8BC6-0x604B8BCC`），空槽直接跳默认 `0x604B8CA8`。
  → 「`0x60601CC4` 是 16 槽表的 wrap 边界」这个旧说法是把 **`0x60601C44`（16×8=128 B）的边界**错记成了本表起点；
  三张表的真实布局是 `0x60601C44..0x60601CC4`（16×8）/ `0x60601CC4..0x60601DC4`（32×8 绝对键）/ `0x60601DC4..0x60601EC4`（32×8 相对键）。

### 1.6 整链用例的现状

`tools/verify_b32_chain.py` 是"整链"实验（C1..C6），但它默认吃 `build/B32_looks_guard.BIN`，
本仓库 `build/` 下只有 `B01/B02b/B04/B05/B06…`，**没有 B32 包**：

```
FileNotFoundError: 'G:\\em10fw\\build\\B32_looks_guard.BIN'
```

要跑必须自己构建 B32（本任务约束"不构建固件"，故未做，`N/A`）。脚本本身可复用：
`--case N` 只跑某个 mode、`--json OUT` 存结果、`--no-whatif` 关对照。

---

## 2. strict（`penf_emulator.py` + `mn103_strict.patch`）

### 2.1 它是什么

```
入口：.tmp/cx/external/oly_fw_analysis/tools/penf_emulator.py
引擎：<ROOT>/toolchains/mn103-gnu-build/penf-mn103          （ROOT = tools/.. ）
镜像：<ROOT>/analysis/penf_3.1/00_0100_403a0020.decoded.bin  （路径写死，无 --image/--base）
哈希：penf_landmarks.MAIN_SHA256 = a2eb1d1f1afe47cce148e9aae0a04dfb82547d9de9437d342e012341140913f4
```

设计意图（`D`，模块 docstring）：**只存在显式映射区；未知指令/访问直接停，没有设备模型、没有宿主 syscall、没有自动硬件桩**。
`mn103_strict.patch`（11,126 B，针对 binutils-gdb `87ffb882e0f4d73401a0746177ffabb8e8bbe4ac` 的 `sim/mn10300/interp.c`）：

- 删掉两处隐式内存区（`memory region 0,0x100000` 与 `0x40000000,0x200000`）；
- 整段删掉 `board == AM32` 的 hw/中断/glue 设备建模；
- 新增 `penf_fault_kind/map/size/address/pc` 全局，**把越界访问记成 fault 而不是合成板级异常**。

→ **"严格对齐"的含义**：不是对齐到某个内存页，而是"没有任何默认映射"，你给几个区它就只认几个区；
一条越界读就停在那条指令上并回报 `fault.pc/address/size`。

### 2.2 与 libsim 的 ABI 交叉检查（`D`）

| 项 | libsim（我们） | strict（上游） | 判定 |
|---|---|---|---|
| magic | `PFMN002\0` | `PFMN002\0` | 同 |
| 头 6×u32 | limit, stop, trace, n_regions, n_bps, trace_tail | limit, stop, **trace_limit**, n_regions, n_bps, **int(trace_tail)** | 同（字段语义也同） |
| 32 槽寄存器顺序 | 10=MDR, 11=PSW（t12 修正；此前 10/11 互换、15-31 标签全错） | 10=mdr, 11=psw, 14=mdrq, 15-31=extra15-31 | 修正后一致（ground truth `mn10300-sim.h:66-79`；回归 `python tools/em10_run.py --selftest`） |
| 结果字段 | `fault{kind,pc,map,address,size}` | 同样 + `firmware_sha256` | strict 多一个 |
| 区域权限 | mask 1/2/4 | permissions 字符串 `rwx` → 同 mask | 同 |
| 未映射访问 | 停 + `memory_fault` / `instruction_fault` | 停 + `penf_fault_*` | 同（因为同一份补丁） |

**跨机型交叉点**：`penf_landmarks.COLOR_TABLE_SIZE = 3028`，`COLOR_TABLE_ADDRESS = 0x60622d74`。
3028 = `0xBD4` = 我们 HSL 数据集的记录长（t4 已定边界）→
**PEN-F 与 E-M10 II 的 color table 记录长一致**，说明 0xBD4 不是某台机器的偶然值，
而是这一代 color/HSL 表的公共结构尺寸（`D` + t4 的 `X`）。这条只能作为结构长度旁证，
不能用来推任何地址（两台机器地址完全不同）。

### 2.3 本机为什么跑不了（`N/A`，三条独立原因，全部实测）

1. **镜像缺失**：`python tools/penf_emulator.py color` →
   `FileNotFoundError: ...\.tmp\cx\external\oly_fw_analysis\analysis\penf_3.1\00_0100_403a0020.decoded.bin`。
   整仓 `find -name "00_0100_403a0020*"` 无结果；该 vendored 树的 `analysis/` 六个子目录全空。
2. **引擎缺失**：`<ROOT>/toolchains/mn103-gnu-build/penf-mn103` 不存在（`toolchains/` 整个目录都没有）；
   `execute()` 抛 `RuntimeError: Build tools/build_mn103_emulator.py before executing firmware`。
3. **哈希门**：即使把镜像指过去也过不了 —— 只把模块常量在内存里改指我们的镜像（不写文件）后：
   `firmware() -> ValueError: Requires the exact stock PEN-F 3101 main image`。
   我们镜像的 sha256 是 `309682c05a96d3079ebcae598169d487fea7f8b2531d8ae99445d63e80ea7a39`，
   PEN-F 的 `MAIN_SHA256` 是 `a2eb1d1f…`，**必然不等**。
4. 即便三条都解决，`penf_landmarks.py` 的 `WINDOWS`/`SEEDS`（`color_creator2_conversion` 0x602FC370..0x602FC619、
   `"E122????BIN"` 等）都是 **PEN-F 地址**，对 E-M10 II 无意义；`--image/--base` 也没暴露出来。

→ 结论：**strict 在本机是"配方可读、执行不可用"**。它能证的语义（显式区 + fail-closed）
已由我们的 libsim 引擎等价提供（§0 的结构发现），所以"strict 交叉检查"落到 §2.2 的 ABI 对照 + §1.5 的越界实测，
不再伪造一次 strict 运行。

---

## 3. om-emu（整机 HLE）

### 3.1 入口与"它模拟的就是这台机器"

```
node tools/emu_pc_hits.mjs                     # 参考脚本（本文件不改它）
node .tmp/t10/probe_omemu.mjs                  # 本次新增：boot 后打印 PC/insns/lastStop
node .tmp/t10/probe_omemu_mem.mjs              # 本次新增：比对运行副本与静态镜像的字节
仓库：G:/em10fw/refs/om-emu-main ，模型由 OM_EMU_MODEL 选（默认 E120 = E-M10 II）
```

`refs/om-emu-main/emu/src/fw/models.mjs:1129-1135`：

```
E120: { name: 'E-M10 II', bin: 'OLY_E_120_1400_0000_0000.BIN', version: '1.4',
        rom_len: 21364672, rom_sha256: '309682c05a96d3079ebcae598169d487fea7f8b2531d8ae99445d63e80ea7a39',
        image_base: 0x60021020, ... }
```

`rom_sha256` 与 `analysis/00_0100_40300020.decoded.bin` 的 sha256 **逐字符相同**，`image_base`/`rom_len` 也相同（`D`）→
**om-emu 的 E120 模型就是我们手上这块镜像**，不需要"端口换算"就能对上地址，但它跑的是**运行副本**。

### 3.2 地址桥：静态地址 → om-emu 运行地址（`X`，本次实测）

复位头把主块拷到 `0x50000000` 运行（`models.mjs:1132` 的注释：`mov 0x60021114,a0; jmp (a0)`）。
所以：

```
om-emu 运行副本地址 = 0x50000000 + (静态地址 − 0x60021020)
```

实测（`.tmp/t10/probe_omemu_mem.mjs`，boot 后 `M.dbgRead`）：四处各 8 字节，运行副本与静态镜像**完全相同**

| 静态地址 | 运行副本地址 | 读回 8 字节（两者一致） |
|---|---|---|
| `0x60483209` | `0x504621E9` | `47 04 82 92 27 4c 39 f1` |
| `0x604B97F8` | `0x504987D8` | `92 f8 26 04 fa 41 4a 02` |
| `0x60601CC4` | `0x505E0CA4` | `00 00 00 00 a1 8d 4b 60` |
| `0x605F5A64` | `0x505D4A44` | `00 00 00 00 00 00 00 00` |

→ 给 om-emu 设断点**必须**用 `0x50000000 + RVA`；直接塞 `0x6048xxxx` 永远不命中（`X`）。
这也顺带证明了：`0x60601CC4` 那张表在运行副本里就是同一份字节（前 4 字节 0 = 槽 0 的 key），
`0x605F5A64` 真集的头部确实是全 0。

### 3.3 能证 / 不能证（写到具体页与场景）

**能证（`X`/`D`）**
- 内存布局与表内容：任何静态地址的字节都能用 §3.2 的桥在运行副本里回读比对（本任务即用它验了 4 处）。
- 端到端行为（上游 README 记录，本机未复跑）：E120 的 start / S1 / S2 / 回放 / EVF 在 `emu/bin/modelcheck.mjs` 下通过。
- **正对照**：settings 区在一次四阶段实验里命中 **2756** 次（t9 结果）→ 断点机制本身是好的。

**不能证（`N/A`，缺口在 emulator 侧，不是装置失败）**
- **`0x60470000`、`0x60480000`、`0x60490000` 三个 64 KB 页：一条指令都没执行**（t9 四阶段；本仓库
  `docs/map/ctx-emu-watch.md:19,54-56`、`docs/map/ctx-schema.md:427` 独立复述过同一现象）。
  这三页正是 O 构造器（`0x60482EF5`）、CtxC/CtxR 构建器（`0x6048327A`/`0x604837B1`）、每帧主循环（`0x6047xxxx`）所在 →
  **凡是要靠"某字段被谁写/读"来证的结论，在 om-emu 上都无法取证**。
- **O 实例不存在**：按构造器自指针签名（`O+0x3944 == O+0x38A8`）扫 512 MB，59 个偶然命中全不自洽 →
  连 watchpoint 都没有可挂的地址（t9 结果）。
- `control camapp 2/3`（组件模式 / 事务原生）同样 0 命中（`docs/map/ctx-schema.md:427`）。
- **原因归属**：`refs/om-emu-main/docs/hle-gaps.md` §4.2（Sensor / ISP front end / live view）把这块整块列为未跑，
  用 S-SCENE / S-EXPOSE / H-REQ 之类的 HLE 替身替代；文档 §1 也写明"只执行主块 5.54% 的指令"。
  → 这是**HLE 缺口**，不要写成"模拟器坏了"，也不要据此说"这段固件没被调用"。

### 3.4 本机 boot 现状与 `emu_pc_hits.mjs` 的伪迹（`X`）

`.tmp/t10/probe_omemu.mjs`（boot 1500e6 lab-time 后每 100 ms 打一次）：

```
state=0x108  PC=0x8a100007  insns=581  lastStop={"kind":"break","code":0}   ← 12 次采样全一样
```

- 机器只跑了 **581 条指令**就停在 DRAM `0x8a100007`，`insns` 不再增长（`idle:'on'` 也一样）→ 还没进到相机应用。
- `tools/emu_pc_hits.mjs` 在同一状态下输出 `{"total":400,"counts":{"0x8a100007":400}}`：
  400 次"命中"是伪迹。机制（`D`，`emu/src/machine.mjs:243,344`）：`lastStop.kind === 'break'` **既表示断点，
  也表示"一次单步正常结束"**，于是 pumping 循环每次都被判成"命中"，把同一个停顿 PC 记 400 次。
- 要用它取证，必须同时满足：① 断点用 §3.2 的桥换算；② 先确认 `insns` 在增长（否则命中无意义）。

---

## 4. 交叉验证结论（哪些结论被两个独立工具同时支持）

| 结论 | libsim（`X`） | om-emu（`X`/`D`） | 静态（`D`） |
|---|---|---|---|
| 主块基址 `0x60021020`、长度 `0x145FFC0` | 镜像切片边界 | `models.mjs` `image_base/rom_len` | 镜像文件大小 |
| `0x60601CC4` 32 槽 × 8 B，末边界 `0x60601DC4` | 实验 C：槽 31 命中、越界 wrap 到 base | 运行副本 `0x505E0CA4` 字节相同 | 表 dump + `0x604B8D77` 的 `cmp 0x60601DC4` |
| `0x605F5A64` 头 4 字节为 0 | 实验 B：`+0xBD0` 读出 0 | 运行副本 `0x505D4A44` 前 8 字节全 0 | 镜像直读 |
| HSL 记录长 0xBD4 = 3028 | 实验 B 的 `+0xBD0` 定位 | — | PEN-F `COLOR_TABLE_SIZE = 3028` 旁证 |
| 未映射访问 = 立即停并报 fault | 实验 C 默认分支 `address=0` | — | strict 补丁 + runner 的 `penf_fault_*` |

---

## 5. 复用配方速查

```bash
# A. 单函数（最常用）：整块镜像 rx + 一块 scratch，stop 给函数最后那条 ret
#    新驱动的寄存器表请 `from mn103_regs import ORDER`（别手抄，见 §7.1）
python tools/em10_run.py --pc 0x<entry> --stop 0x<ret> \
  --code 0x60021020:0x145ffc0 --rw-any 0x61E00000:0x2000 \
  --reg A0=0x61E00000 --limit 5000 --out .tmp/x.json

# B. 单条指令（验证"某 PC 读的就是某字段"）
python tools/em10_run.py --pc 0x<insn> --stop 0x<next> --reg A0=<ptr> \
  --code 0x60021020:0x145ffc0 --limit 10 --out .tmp/y.json

# C. 派发表走向（断点在 jmp 之前，读 A1 = handler）
python tools/em10_run.py --pc 0x604B8D4E --reg A3=<key> --reg SP=0x18010800 \
  --code 0x60021020:0x145ffc0 --rw-any 0x18010000:0x2000 \
  --breakpoint 0x604B8D86 --trace 200 --out .tmp/z.json

# D. om-emu 内存比对（确认运行副本 == 静态镜像）
node .tmp/t10/probe_omemu_mem.mjs

# E. strict：本机不可用，只读配方（§2.3）；若拿到 PEN-F 3101 镜像 + 引擎再启用
```

判读要点：`status=returned` 才算跑到函数尾；`breakpoint` 是断点；`memory_fault/instruction_fault`
要读 `fault.pc/address/size` —— **那就是"第一个未建模访问"的第一现场**。

---

## 6. 未做 / 被阻塞

1. `tools/verify_b32_chain.py` 未跑：缺 `build/B32_looks_guard.BIN`（构建固件被任务约束排除）。
2. strict 未跑：§2.3 三条原因，非模型问题。
3. om-emu 端到端（start/S1/S2）未复跑：`emu/bin/modelcheck.mjs` 会重生成 `ports.mjs` 并起子进程，属"改仓库状态"，
   本任务只做只读；且当前 boot 停在第 581 条指令（§3.4），先要解决 boot 本身。
4. 本次实验产物（JSON + 探针脚本）都在 `.tmp/t10/`（索引见 `.tmp/t10/README.md`），可重跑复现。

---

## 7. 与既有文档的偏差（本次实测发现，未改那些文件）

| 文件 | 写法 | 实测 | 影响 |
|---|---|---|---|
| `docs/firmware/simulator-harness.md:51` 附近 §4 示例命令 | `--rw 0x61E00000:0x8000`，且只给 `--rw`/`--dump` 不给 `--code` | `--rw` 只切**镜像内**字节 → `sys.exit('code span outside image: 0x61e00000-0x61e08000')`；把 `--rw` 换成 `--rw-any` 后仍会因未映射代码在入口 `memory_fault` | 命令不能照抄；照 §5 的 A 配方（`--code` 整镜像 + `--rw-any`） |
| 同上 §4 | 镜像大小写"21 MB" | 精确 21,364,672 B = `0x145FFC0`（END `0x61480FE0`） | 用 `0x1460000` 当长度会 `code span outside image` |
| `docs/firmware/simulator-harness.md` §5 实验记录 | 只记 force=1 一支 | force=0 支同样 `returned 30/30`，但槽位指针保留不清零（§1.5 实验 A） | 补一条分支，不是错误 |
| `docs/map/mode-dispatch.json` | 只登记 `0x60601C44..0x60601CC4`（16×8） | 紧跟其后还有两张 32×8 表：`0x60601CC4..0x60601DC4`（绝对键）与 `0x60601DC4..0x60601EC4`（相对键） | t4 已在 data-classification 登记其边界；mode-dispatch.json 未跟进 |
| `docs/map/art-hsl.md` E6（t4 报） | 把 `0x604B980E/0x604B9810` 记作 `cmp 0x201` | 实测字节 `A0 00` = `cmp 0x0,d0` + `C9 02` = 空跳（下一指令） | 语义不变（命中条件在别处），但引用会误导 |

### 7.1 本仓库工具的 PSW/MDR 缺陷：已修 + 回归（t12）

| | |
|---|---|
| 缺陷 | 4 份手抄的 32 槽表（`tools/em10_run.py`、`tools/verify_b32_chain.py`、`tools/verify_b37_chain.py`、`tools/watch_field.py`）把槽 10/11 写成 `PSW, MDR`（互换），15-31 写成 `FAULT/Z/XY/R0..UNK`。harness runner 是 `State.regs[i]=initial[i]` 直通，没有换名层 → `--reg PSW=…` 实际写进 **MDR**，打印出来的两者也互换。 |
| 修法 | 新增 `tools/mn103_regs.py` 作为唯一来源（32 槽 + 17 个 `REG_*` 期望下标 + 与 `mn10300-sim.h` 的对照函数），四处改为 `from mn103_regs import ORDER`；`em10_run.py` 的未知寄存器报错现在直接给出合法槽名。 |
| 回归 1（结构 + 头文件） | `python tools/mn103_regs.py` → `OK: 32 slots, 17 REG_* defines match (mn10300-sim.h)`，rc=0 |
| 回归 2（引擎端到端） | `python tools/em10_run.py --selftest` → 断点打在 `0x60021020`（`attempted=0`，寄存器原样回显），三行 OK、`PASS`、rc=0：`--reg MDR=0xdeadbeef → registers[10]`、`--reg PSW=0x00000007 → registers[11]`、`--reg SP=0x61e007f0 → registers[8]` |
| 负例 1（表写错） | 把 `mn103_regs.ORDER` 的 10/11 换回去跑 `--selftest` → `FAIL   MDR: index 11 != 10` / `PSW: index 10 != 11`，rc=1 |
| 负例 2（头文件写错） | `python tools/mn103_regs.py --header .tmp/t12/header_swapped.h` → `FAIL: 4 problem(s)`，rc=1 |
| 不破坏原用法 | `python tools/em10_run.py --help` 正常；`--pc 0x604B9854 --reg A0=0x605F5A64 --code 0x60021020:0x145ffc0 --limit 10` 仍 `returned 1/1`、`D0=0`（与 §1.5 实验 B 的 HSL 真集 mask 一致）；`--pc … --breakpoint … --reg PSW=0x7 --reg MDR=0xdeadbeef --out` 回包 `registers[10]=deadbeef, registers[11]=7` |
| 遗留 | `--dump` 仍只被解析、不生效（t10 已记，未在 t12 处理）；`verify_b32_chain.py` 仍因缺 `build/B32_looks_guard.BIN` 跑不到验证主体（构建被任务约束排除）。 |
