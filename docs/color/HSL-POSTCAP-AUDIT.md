# HSL post-capture 清 gate 钩点与状态时序审计（t244）

> **2026-11-28 状态指针**：t244 的 FAIL/needs_revision 仍有效；C2 不是 post-capture、t243 两帧 sim 不成立。当前 post-capture 清 gate 路线已判死，别据此构建。

- 任务：t244（只读设计/静态复核；不构建、不写卡、不刷机、不推送）
- 输入：`docs/color/HSL-POSTCAP-HOOK.md`（t242，135 行）、`docs/color/HSL-GATE-CLEAR-TIMING.md`（t243，141 行）、`.tmp/t243/` 脚本与结果、`analysis/00_0100_40300020.decoded.bin`、`stock/OLY_E_120_1400_0000_0000.BIN`
- 证据等级：静态已证 / 模拟 / 推理。本文的“模拟”只指 libsim（ARM5 线性镜像），不是真机。
- **结论：FAIL（needs_revision）。** t242 的候选 C2 不是“JPEG 写卡完成后”的钩点；t243 的“连续两帧”libsim 实际是两次独立子进程，第二次 `memory_fault`，其“第二帧 mask 残留”证据不成立；t243 还把 `*(ctx+4)+0xC` 写成了 `ctx+0x0C`/`out+0xC`，测试夹具把两个对象别名成同一个地址，掩盖了这个区别。

---

## 0. 结论摘要

1. **C2（`0x60463392`）不是 post-capture 钩点。** 它位于 `0x6046338D call 0x604633A8` 的**公共返回点**，命令处理器每返回一次就执行一次；`0x604633A8` 同时处理 open/write/close 等命令，所以 C2 会在 open_still、write_rec 等**尚未 fclose、尚未完成写卡**的路径上命中。C2 的 `--reach PASS` 只证明“从记录任务入口可达”，不证明“写完 JPEG 后”。
2. **C1（`0x604638E1`）/C3（`0x604638CD`）确实在 close 分支 fclose 之后**，时序上比 C2 接近目标；但它们是**通用文件命令的 close 分支**，没有命令 ID/JPEG 类型门控，且 `--reach` 从 handler 入口 FAIL 是因为其它命令分支绕行，不代表 close 分支不可达。二者都拿不到 `out`，仍不能直接清 HSL gate。
3. **t243 的 mask 语义大体成立**：`out+0x3C4` 的写值 `0`/`0x41<<i`/`0x7DF`/低 12 位表值，符合 12 位等级/使能字，不是指针；`0x604B9738` 清 mask + `out+8` bit4，不清 bit16；bit16 的 setter `0x604B9F6F` 和“没有找到 out+8 bit16 清除点”在**本镜像的精确 `and 0xffffefff` 扫描范围内**成立，但不能外推成运行时绝对没有。
4. **连续两帧 libsim 不成立。** `.tmp/t243/seq.py` 两次调用 `subprocess.run(tools/em10_run.py ...)`，不是同一进程；实际运行 `H1#1 returned`、`H1#2 memory_fault`（`pc=0`，`fault address=0`），并非报告表里的“第二帧 0/1/1”。`.tmp/t243/two_h1.py` 也两帧均 `memory_fault`。`stops.py` 输出 `seen=0`，而报告表写 `SEEN=1`，SEEN 也没有可复现的字段偏移。
5. **正确方向仍然成立**：清 mask/bit16 不会重画 ISP bank 页；`0x9E00A400/0x9E00CC00` 的写点只在 uploader 分发器内，门关后没有 stock 恢复路径。因此“post-capture 只清 gate 救不回当张 LV；应不写假表或同帧用 publisher A 写回真实表”是**静态+推理性结论**，不是被本轮否定的部分。

---

## 1. 钩点时序：C1 / C2 / C3

### 1.1 C2 的真实位置

```text
0x6046338D  call 0x604633A8,[d2,d3,a2,a3],0x4c   ; 记录/文件命令处理器
0x60463392  mov d3,d0                              ; C2 起点（公共返回点）
0x60463393  exthu d0
0x60463394  cmp 0,d0
0x60463396  beq 0x60463351                         ; 状态 0：回去等命令
0x60463398  ret [d2,d3,a2],0x20
```

`0x604633A8` 内部按 `d1=*(a0+8)` 分发命令（open_still `0x60463481`、write_rec `0x604634C9`、close `0x604638C6` 等）。调用返回后必然到 `0x60463392`，**不区分是哪条命令**。

因此：

- C2 会在 `open_still` 返回后执行（文件刚打开，JPEG 尚未写完）；
- C2 会在 `write_rec` 返回后执行（可能只是写记录块，尚未 fclose）；
- C2 也会在 `close` 返回后执行（此时才可能完成写卡）。

t242 的“C2 是唯一 `--reach` PASS 的点”是事实，但 `--reach` 只回答“从 `0x60463349` 能否到达 `0x60463392`”，不回答“此刻是不是 JPEG 写卡完成之后”。把 reach PASS 当成 post-capture 证据，是**时序上的过度推断**。

### 1.2 C1 / C3

C1 `0x604638E1` 是 close 分支成功/错误汇合后的第一条日志前；C3 `0x604638CD` 是 `fclose` 后成功分支的 `bra`。二者在 fclose 之后，时序上确实比 C2 更接近“写卡完成”。但：

- `0x604633A8` 是通用文件命令处理器，close 分支没有命令 ID/JPEG 类型门控；C1/C3 可能在别的文件 close 上命中。
- t242 的 `--reach 0x604633A8 0x604638E1` / `0x604633A8 0x604638CD` = FAIL，是因为其它命令分支 `jmp 0x60463CBC` 等绕过 close 分支；这**不证明** close 分支不可达，也不证明 C1/C3 不能作为地址钩子。它只说明“不是全命令公共路径”。
- C1/C3 仍然拿不到 HSL `out`，只能做“记录任务侧的兜底”，不能直接清 HSL gate。

### 1.3 表

| 候选 | 地址/长度 | 时序 | 命令门控 | reach | 评价 |
|---|---|---|---|---|---|
| C1 | `0x604638E1` 8 B | close 分支 fclose 后，成功/错误汇合 | 无（通用 close） | FAIL（其它命令绕过） | **时序较好，但需命令 ID 门控；拿不到 out** |
| C2 | `0x60463392` 6 B | 任意命令返回后（open/write/close） | 无 | PASS | **不是 post-capture；会早于写卡完成** |
| C3 | `0x604638CD` 8 B | close 成功分支 fclose 后 | 无（成功 close） | FAIL（同上） | **时序较好，但仅成功 close；拿不到 out** |

结论：**没有“既在 JPEG 写卡完成后、又能拿到 out”的现成钩点。** C2 不能作为 post-capture 钩点；C1/C3 只能作为“close 后兜底”，且必须补命令类型门控与 `out` 生命周期证据。

---

## 2. `out+0x3C4` / `aN+0x3C4` 的对象语义

### 2.1 12 位 mask 的判型

t243 的写点/读点表和 `scan3.txt` 基本可复现：

- `0x604B934F` publisher A：`mov d0,(964,a0)`，值来自调用方 mask；
- `0x604B9693` publisher B：`u16[ds+0xBD0]`；
- `0x604B973C` 关闭函数：`clr d0` 后写 0；
- `0x604AB4AE` ART 参数更新：保留高 4 位、低 12 位查表。

这些写值符合“12 位等级/使能字”，不是指针；`0x604B9738` 的 `mov (12,a0),a0` 说明它把 `*(ctx+0xC)` 当作 `out`，而不是把 `ctx+0xC` 本身当 mask。这个判型**成立**。

但 t243 在叙述 H1 条件时把对象写混了：

```text
0x604B974D  mov a0,a2              ; a2 = ctx
0x604B974E  mov (4,a2),a3          ; a3 = *(ctx+4)  ← 另一个对象
0x604B9751  mov 0x3c0,a1
0x604B9754  add a3,a1
0x604B9756  mov (a1),d0            ; *(a3+0x3C0)
...
0x604B9786  mov 0xc,d2
0x604B9788  add a3,d2
0x604B978A  mov d2,a0
0x604B978C  movhu (a0),d0          ; u16[*(ctx+4)+0x0C]
0x604B978E  cmp 0xf00d,d0
0x604B9794  bne 0x604B97AC
0x604B9796  mov a2,a0              ; a0 = ctx
0x604B9797  call 0x604B9738        ; 内部 out = *(ctx+0xC)
```

因此：

- H1 的条件是 **`u16[*(ctx+4)+0x0C] == 0xF00D`**；
- 关闭函数 `0x604B9738` 的 `out` 是 **`*(ctx+0xC)`**；
- `*(ctx+4)` 与 `*(ctx+0xC)` 不是同一个字段，除非运行时恰好相等。

t243 文档同时出现：

- `HSL-GATE-CLEAR-TIMING.md:89`：`u16[ctx+0x0C]==0xF00D`；
- `:94`：`ctx+0x3C0==0` 且 `out+0xC==0xF00D`；
- `:3`：`out+0xC == 0xF00D`。

这三种写法至少有两种与字节不符。正确说法应是：**条件读 `*(ctx+4)+0x0C`；关闭函数读 `*(ctx+0xC)` 作为 out。** 测试装置 `stops.py:18`/`seq.py:18` 把 `OBJ+4` 和 `OBJ+0xC` 都设成同一个 `OUT`，所以模拟里看起来是 `out+0xC`；这是夹具别名，不是 stock 语义。`two_h1.py:21-22` 试图把 `OBJ+4` 指向 `OBJ+0x200`（更接近真实分离），但两次运行都 fault，无法给出有效对照。

### 2.2 远端 `aN+0x3C4`

t243 正确隔离了 `0x6081..0x608D` 等约 90 处 `(964,a0)` 写点，没有把它们都算成本对象；这是本文认可的部分。但“远端属主未证”仍是边界，不能反过来证明本对象 mask 的清除时序。

---

## 3. `out+8` bit16：stock 状态位与 clearer

### 3.1 setter

`0x604B9F6F`：

```text
604B9F6F f8 00 0c  mov (12,a0),d0    ; out = *(ctx+0xC)
604B9F72 90 08     mov 8,a0
604B9F74 f1 60     add d0,a0          ; out+8
604B9F76 70        mov (a0),d0
604B9F77 fc e4 00 00 01 00 or 0x10000,d0
604B9F7D 60        mov d0,(a0)
```

4 个调用者全在 ART/Color Creator builder 链；bit16 是 stock 自己会置的状态位，这点成立。

### 3.2 clearer

`scan3.txt` 的精确 `and 0xffffefff` 扫描只有 9 处；唯一 HSL 邻域的 `0x604B734F` 清的是 `out+4`：

```text
604B734B 91     mov a0,a1
604B734C 51     inc4 a1       ; a1=out+4
604B734D 71     mov (a1),d0
604B734E 04     clr d1
604B734F ...    and 0xffffefff,d0
604B7355 61     mov d0,(a1)
```

其余 8 处基址是全局字/局部结构/寄存器，不是 `out+8`；`0x604B9738` 只清 bit4。因此“**本镜像精确扫描范围内没有 out+8 bit16 的静态清除点**”成立。

但 t243 的表述“全镜像没有找到清除点”应加限定：它只搜了 `and 0xffffefff` 这一种编码，没有穷举 `and dN`、`mov 0,(a0)`、对象重建/memset 等路径；文档在 §7 也承认“只等于本镜像静态没找到”。这是**证据范围**问题，不是核心否定。

---

## 4. libsim：连续两次 H1 是否真跑

### 4.1 实际运行

```text
$ python .tmp/t243/stops.py
post_stub    out8=0x10000 mask=0x1 rec0=0x3f003f00 seen=0
post_clear   out8=0x10000 mask=0x0 rec0=0x3f003f00 seen=0
end          out8=0x10000 mask=0x0 rec0=0x3f003f00 seen=0

$ python .tmp/t243/seq.py
H1#1 returned out8=0x10000 mask=0x0 rec0=0x3f003f00 seen=0 armed=1
H1#2 memory_fault out8=0x10000 mask=0x0 rec0=0x3f003f00 seen=0 armed=1
filter=A400 returned out8=0x10000 mask=0x1 rec0=0x3f003f00 seen=0 armed=1
```

`q2.json` 的故障：`kind=1, pc=0, address=0, size=1`。这不是“第二帧重跑成功”，而是**第二次模拟直接 fault**。`two_h1.py` 的两次运行也都 `memory_fault`。

### 4.2 不是同一进程

`seq.py:5-12` 每次 `run()` 都 `subprocess.run([sys.executable,'tools/em10_run.py',...])`；`H1#1` 和 `H1#2` 是两个独立的 emulator 进程。`q2` 只是把 `q1` 的 `OUT`/`DATA` 内存块通过 `--poke` 注入，不是同一 CPU 会话的连续两枪。`two_h1.py` 同样如此。

因此 t243 §4 的“第二帧（带上帧内存重跑）”至多能叫“状态移植后的第二次独立运行”，不能叫“连续两次 H1 的 libsim”；而这次移植运行还 fault 了。**“第二帧 mask/bit16/表不累加”的结论没有有效模拟证据。**

### 4.3 SEEN

`stops.py` 打印 `seen=0`（`DATA+0x81` 单字节）；t243 表却写 `ARMED`/`SEEN` = 1/1。`q1` 内存中 `0x605F2A80=1`，`0x605F2A81=0`，`0x605F2A82=1`；如果 SEEN 在 +0x82，则脚本读错了字段；如果 SEEN 在 +0x81，则表里的 1 不成立。无论哪种，t243 **没有给出可复现的 SEEN 字段/记录方式**，不能把 1/1 当成已证。

---

## 5. 发现（按严重度）

| ID | 严重度 | 问题 | 需要修 |
|---|---|---|---|
| F1 | **blocker** | C2 `0x60463392` 是命令处理器公共返回点，open/write/close 每条命令都经过；t242 把它当“JPEG 写卡完成后”的唯一 reach PASS 钩点，时序不成立。 | 把 C2 降为“非 post-capture”；若要用 C2，必须增加命令 ID/JPEG close 状态门控，并证明 open/write 不命中。 |
| F2 | **blocker** | t243 的“连续两帧”是两次独立 `em10_run.py` 子进程，不是同一进程；实际 `seq.py` 的 `H1#2` = `memory_fault`（pc=0,address=0），`two_h1.py` 两次也 fault。报告表里的第二帧 0/1/1 没有有效运行支撑。 | 用同一 emulator 进程连续跑两枪；记录每枪 status/停止点/mask/bit16/表/SEEN；失败就写失败，不能用移植内存冒充连续。 |
| F3 | high | H1 条件实际是 `u16[*(ctx+4)+0x0C]`，不是 `ctx+0x0C`；out 是 `*(ctx+0xC)`；t243 三种写法混用，测试夹具又把 `OBJ+4` 与 `OBJ+0xC` 都设成 OUT，掩盖对象区别。 | 统一写成 `frame=*(ctx+4)`、`out=*(ctx+0xC)`；夹具分离两个对象并给出真实值；重跑停止点。 |
| F4 | medium | `SEEN` 不可复现：`stops.py` 打印 `seen=0`，文档表写 1/1；没有定义 SEEN 字段偏移或记录格式。 | 明确 SEEN 地址/宽度，脚本与文档一致；保存每帧 SEEN 值。 |
| F5 | medium | C1/C3 是通用 close 分支，没有 JPEG 命令 ID/状态门控；`--reach` FAIL 只说明其它命令分支绕行，不能直接判死，但也不能证明“JPEG close”命中。 | 给 C1/C3 增加命令类型门控；或明确它们只能做“任何 close 后的兜底”，不宣称 JPEG 专属。 |
| F6 | low/medium | bit16 clearer 只搜了精确 `and 0xffffefff`；未穷举 `and dN`、整字写 0、对象重建/memset。 | 把结论限定为“该编码模式在本镜像未命中”；补全 `out+8` 写点/重建路径的静态边界。 |

### 仍然成立的部分

- `out+0x3C4` 不是指针；12 位 mask 判型成立。
- `0x604B9738` 只清 mask + bit4，不清 bit16；它不是 post-capture 调用者。
- bit16 setter 唯一 `0x604B9F6F`，调用者全在 ART/builder 链。
- 没有找到 `out+8` bit16 的精确 `and 0xffffefff` 清除点；`0x604B734F` 清的是 out+4。
- 清 gate 不会重画 ISP bank 页；`0x9E00A400/0x9E00CC00` 的写点只在 uploader；当张 LV 不会因清 mask 自动恢复。
- “不写假表 / 同帧 publisher A 写回真实表”仍是正确方向；post-capture 只适合做兜底。

---

## 6. 对 t242/t243 的判定

- **t242：FAIL。** C2 不是 post-capture；C1/C3 只是 close 后兜底且缺命令门控；不能把 reach PASS 当成时序证明。
- **t243：FAIL。** mask/bit16 的静态判型大体成立，但连续两帧模拟不支持（独立子进程 + 第二帧 fault + SEEN 不一致），对象命名错误；不能把“第二帧 mask 残留”当作已证模拟。
- **整体：** 方向“清 gate 救不回当张 LV，需重画/不写假表”保留；但“可用 post-capture 钩点在 JPEG 完成后清 gate”**不可做**，至少当前 C1/C2/C3 都不满足“时序 + out 存活 + 命令门控”三项。

---

## 7. 复现命令

```bash
# 1) t243 自带校验（注意：只查常量/文档字符串，不检查 q2 是否成功）
python .tmp/t243/verify.py
# 实际：PASS 29 FAIL 0

# 2) 单帧停点；观察 seen=0
python .tmp/t243/stops.py

# 3) 两帧“移植”运行；第二帧实际 fault
python .tmp/t243/seq.py

# 4) 更接近对象分离的两帧；两次都 fault
python .tmp/t243/two_h1.py

# 5) C1/C2/C3 门禁
python tools/patch_check.py --reach 0x60463349 0x60463392   # C2 PASS
python tools/patch_check.py --reach 0x604633A8 0x604638E1   # C1 FAIL（其它命令分支绕行）
python tools/patch_check.py --reach 0x604633A8 0x604638CD   # C3 FAIL（同上）
```

H1 条件/对象的关键字节：

```text
604B974D 92          mov a0,a2
604B974E f8 2e 04    mov (4,a2),a3      ; a3 = *(ctx+4)
604B9786 8a 0c       mov 0xc,d2
604B9788 f1 5e       add a3,d2
604B978A f1 e8       mov d2,a0
604B978C f0 60       movhu (a0),d0      ; u16[*(ctx+4)+0xC]
604B978E fc c8 0d f0 00 00 cmp 0xf00d,d0
604B9796 98          mov a2,a0          ; ctx
604B9797 cd a1 ff 00 00 call 0x604B9738
```

---

## 8. 边界

- 未构建、未写卡、未刷机、未推送；未改 t242/t243 产物。
- “C2 会在 open/write 返回后执行”是静态控制流；具体命令序列/队列深度未在真机验证。
- “C1/C3 是通用 close”是静态命令处理器结构；没有命令 ID 对照表就不能证明它只服务 JPEG。
- “清 gate 不重画 bank 页”是静态+推理；若 display 路径在恢复 LV 时重 init bank 页，结论需修正；本轮没有真机证据。
- t243 的 `verify.py` PASS 29/0 不代表模拟成功：它没有检查 `q2.status`，且把文档字符串当检查项。
