# 12 区 HSL 的运行时侦察（om-emu）

日期：2026-11-19 ｜ 角色：hsl-feed ｜ 范围：只读侦察（不改固件/工具/卡）
结论先行；每条标注 **铁证**（镜像字节/反汇编可复现）/ **实测**（本次 emu 运行产物）/ **推理**（未上机）。

---

## 0. 结论

1. **om-emu 观测不到 ISP 数据通路。** `0x9E00A400`、`0x9E00CC00` 属设备空间，`M.dbgRead` 两个窗口都抛 `RspError('E14')`；stub 只允许 32 个建模设备区间，ISP 不在其中（`src/dev/stub.mjs`）。【实测 + 铁证】
2. **在 emu 里，15 套 HSL 数据集在「标准拍摄 / Vivid / Partial Color」下全是零读**：`0x605ED848..0x605F89A0`（n0..n14 全套）在 boot、进菜单、选档、两次拍照的所有阶段命中 **0**。ART 色键表 `0x60601EC4..0x60601FC4` 同样 0。两 ISP 窗口 0 访问。【实测】
3. **阳性对照证明 watchpoint 是有效的**：同一会话里 `0x6037F7C0..0x6037F81C`（画质模式序表）命中 118 次（两次独立运行另计 37 次），来源 pc `0x602a4e88` / `0x602a4fe6`。【实测】
4. ⇒ 「12 区 HSL 有没有被推给 ISP」在 emu 中**未观测到**，而且原因不是"门没开"，是**这条链在这台模型里根本不执行**：空拍/出图走 HLE 合成，不经过真正的 ImgPro 图像链。旁证：2026-11-12 已实测色度曲线块 `0x605D4000..0x605D8000` 在整个拍摄过程 **0 次命中**（`docs/firmware/emu-trace-2026-11-12.md` 结果二），与本轮同型。【实测】
5. **`0x9E00B800` 不是缺失的字面量，而是 `0x9E00A400 + 0x1400`**：上传器 `0x60479960` 把十槽写到 `dst+0x1400..dst+0x27FF`（窗口 A → `0x9E00B800..0x9E00CBFF`，窗口 B → `0x9E00E000..0x9E00F3FF`）。文档里的地址一直是对的，只是以"基址+偏移"形式编码。【铁证：上传器五组拷贝的 `add 0x200` 循环，见 B70-hsl-plan §1.5】
6. **写者（静态唯一候选）**：`0x60479960`，唯一调用链是调度器 `0x604789CF` 的 dirty **bit3**（dst `0x9E00A400`）与 **bit16**（dst `0x9E00CC00`）。镜像里没有任何别的代码写这两个窗口。【铁证：`60478A6C` / `60478A8E` 两处 `mov 0x9e00a400/0x9e00cc00,a0; call 0x60479960`】
7. **数据来源（静态）**：HSL 分支恒读 **n11 = `0x605F5A64`**（mask = `0x41<<n`，n 由 level 桶决定）；平表分支只在 id=`0x0101006C` 且 `u16[ctx+0x0C]==0x201` 时读 **n4 = `0x605F0798`**（mask=`0x07DF`）。ART 特化的 n5..n10 不走这条上传器，而走 colorTone 键表 `0x60601EC4` → 13 指针块（`docs/map/art-hsl.md`）。【铁证】
8. 因此这条问题的运行时答案**只能来自真机**：上一轮 B70 探针的设计（钩 `0x60479960` 入口，记录 `a0`=dst、`a1`=ctx、`out+0x3C4`、dirty bit3/16）仍然有效，且 emu 无法替代。【推理】

---

## 1. 方法与环境

- 模型：`OM_EMU_MODEL=E120`（`E-M10 II`，`rom_len=21364672`，`image_base=0x60021020`，与 `analysis/00_0100_40300020.decoded.bin` 同源）。
- 会话：`new Player({...PLAYER_PARSER, no_browser:true, idle:'off', a15:'on', no_wait_on_error:true, device:'tft'}, env)` → `pl.open_session()`；`s=pl.session; lab=s.lab; M=lab.sim.m`。
- 驱动：`s.key(k,'down') → s.camapp.pump() → s.idle_slice(lab.lab_time()+hold) → s.key(k,'up') → pump → idle(settle)`；拍照 `s1` 同上（down 150 ms、up 后 2500–3000 ms）。
- 可见状态：开机直达 `lab.state()==0x0108`（拍摄屏）；进菜单 `0x1102`（`SS_MENU`）；退出回 `0x0108`。
- 菜单路径：`menu → right → down → down → ok` 进画质模式列表（`docs/map/menu-order.md` 已实测），列表内 `down`×N + `ok` 选档。
- 监视：`M.setWatchpoints([{id,lo,hi,kind:3,stop:false}], {onLog})`（kind 3 = 读+写）。命中记录含 `pc/addr/dir/size/value`。
- 阳性对照（canary）：`0x6037F7C0`（画质模式序表，23×u32）。它是本会话里唯一被读的"我们关心的表"，用来证明监视器在 ROM 区同样生效。

> 方法论告警：**本轮不能用 `M.getRegs()` 取 PC**。实测 `getRegs()` 返回的是合成模式值（`0x22222222`、`0x33333333`、`0xAAAAAAAA` 一类），index9 恒为 `0x8A100007`；`M.step()` 又因 `pendingDebug` 首步即空转（`machine.mjs:321`）。指令计数是真实增长的（`stats.insns` 从 46,213,703 → 55,029,185，boot→拍一张），所以固件确实在跑，只是断点/寄存器法在这套 build 上不可用。**据 `0x8A100007` 断言"没调用"是错的**（上一轮曾误读，此处更正）。

---

## 2. 观测结果

### 2.1 主运行（`hsl_final`：boot → Vivid → 拍 → Partial Color → 拍）

| watch | 区间 | 大小 | 命中 | top pc |
|---|---|---|---|---|
| `ord`（canary） | `0x6037F7C0..0x6037F81C` | 0x5C | **118** | `0x602a4e88` ×108、`0x602a4fe6` ×10 |
| `art`（ART 色键表） | `0x60601EC4..0x60601FC4` | 0x100 | **0** | — |
| `ds`（阈值表 + n0..n11） | `0x605ED240..0x605F6638` | 0x9418 | **0** | — |
| `isp`（两 ISP 窗口） | `0x9E00A400..0x9E00CC00` | 0x2800 | **0** | — |

阶段标记（lab 时间，ns；`idx` = 该时刻累计命中数）：

```
boot         idx 0     t 2,219,837,005     state 0x0108
list1        idx 30    t 6,676,531,915     state 0x1102   ← 进画质模式列表
vivid        idx 36    t 8,878,392,205     state 0x1102   ← down×1 + ok 选 Vivid
shot_vivid   idx 38    t 12,079,481,140    state 0x0108   ← 拍一张
list2        idx 71    t 16,536,176,050    state 0x1102
partial      idx 124   t 27,996,799,285    state 0x1102   ← down×21 + ok 选 Partial Color
shot_partial idx 126   t 31,198,181,950    state 0x0108   ← 再拍一张
```

`ord` 的阶段分布：boot 30、list1 6、vivid 2、shot_vivid 33、list2 45、partial 2、shot_partial 0。
样本全部是同一条读：`pc 0x602a4e88, addr 0x6037F7C8, dir r, size 4, val 0x00000001`。

### 2.2 补测 n12..n14（`n1214`：boot → Vivid → 拍）

| watch | 区间 | 命中 | top pc |
|---|---|---|---|
| `ord` | 同上 | **37** | `0x602a4e88` ×33、`0x602a4fe6` ×4 |
| `n1214` | `0x605F6620..0x605F89A0`（n12/n13/n14 全套 + 尾） | **0** | — |

### 2.3 ISP 窗口可读性（`pcdiag`）

```
dbgRead 0x9E00A400 → RspError('E14')
dbgRead 0x9E00CC00 → RspError('E14')
```
⇒ 窗口内容（"标准四档时这段是零还是默认值"）在 emu 中**无法 dump**，只能标 **未观测到**。

### 2.4 汇总

15 套数据集（n0..n14）在 **boot / 进菜单 / 选 Vivid / 选 Partial Color / 两次拍照** 全程零读；
阈值表 `0x605ED254 / 0x605ED260 / 0x605ED2A8` 零读；
ART 色键表 `0x60601EC4` 零读；
两 ISP 窗口零访问。
同时阳性对照在同一次会话内正常命中 —— **零命中的解释只能是"这条链没执行"，不是监视器失效**。

---

## 3. 为什么是零（机制解释）

1. **拍摄不经过真正的 ImgPro 链**：emu 的出图是 HLE 合成的。2026-11-12 的独立实测（监听 `0x605D4000..0x605D8000` 读写，整个拍摄 0 命中）与本轮 `ds`/`art`/`n1214` 的三个零完全同型：**凡属图像链的表，emu 都不读**。
2. **ISP 是设备，不是内存**：`0x9E00xxxx` 落在 `0x80000000..0x9FFFFFFF` 的设备区，stub 的 allow 表里没有它，访问即 DENIED、调试读即 E14。即使上传器运行，写也发生在"端口写"通道，不会进内存 watch。
3. **ART 的 HSL 本来就不走这个上传器**：`docs/map/art-hsl.md` 已证 15 张表按 colorTone 键选（`0x604B8F1A`，64 项线性探测表 `0x60601EC4`），去向是 ISP bank，而不是每帧装。本报告测到该表零读，进一步说明 emu 里连 colorTone 分派都没跑。
4. **静态链本身是完整的**（B70-hsl-plan §1）：`0x604B97F8` 门 → 发布者 A `0x604B922D`（写 `out+0x3C4` 掩码与十个指针）→ 调度器 dirty bit3/16 → `0x60479960` 十槽上传。缺的不是代码，是 emu 的执行覆盖。

---

## 4. 写者定位（静态，供真机验证）

- **唯一写者**：`0x60479960`（HSL 十表上传器）。
- **唯一调用链**：调度器 `0x604789CF`
  - dirty **bit3**：`60478A5E a1=(12,a3)` → `call 0x604790A2`（dst `0x9E001800`）→ `60478A6C mov 0x9e00a400,a0; mov a3,a1; call 0x60479960`
  - dirty **bit16**：→ dst `0x9E005800` → `60478A8E mov 0x9e00cc00,a0; call 0x60479960`
- **写到哪里**：`dst+0x1400` 起，五组×两槽×0x200 = `+0x1400..+0x27FF`。窗口 A = `0x9E00B800..0x9E00CBFF`；窗口 B = `0x9E00E000..0x9E00F3FF`。
- **何时写**：只有调度器处理到 bit3/bit16 的那一帧；两道门是「掩码非零」AND「(ctx+0x34 变化) 或 (ctx+0x64 bit4)」。
- **写的是谁**：HSL 分支恒 n11（`0x605F5A64`，mask `0x41<<n`）；平表分支 n4（`0x605F0798`，mask `0x07DF`）。**ART 键到 n6/n8 的映射不经过这里**。
- 真机验证建议（即 B70）：钩 `0x60479960` 入口 5 B，桩里记录 `a0`（dst）、`a1`（ctx）、`*(ctx+0xC)+0x3C4`（掩码）、`*(ctx+8)` 的 bit3/bit16、`insns`；一条记录 16 B 写进 `0x60DA4E08` 的 504 B 洞。判读：bit3=1 且掩码≠0 就是"十二区表被推进了 ISP 窗口 A"的直接证据。

---

## 5. 证据等级

| # | 结论 | 等级 |
|---|---|---|
| 1 | `0x9E00A400/0x9E00CC00` 不可读（E14）、ISP 未建模 | 实测 + 铁证（stub.mjs / README） |
| 2 | 15 套数据集 + 阈值表 + ART 色键表在 emu 全流程零读 | 实测（`hsl_final`、`n1214`） |
| 3 | watchpoint 有效（canary 118 / 37 次命中，含 ROM 区） | 实测 |
| 4 | `0x9E00B800 = 0x9E00A400 + 0x1400` | 铁证（上传器反汇编） |
| 5 | 唯一写者 `0x60479960`，仅 bit3/bit16 调用 | 铁证（调度器反汇编 + 全镜像引用） |
| 6 | 数据源恒 n11、平表分支 n4 | 铁证（`0x604B9808/0x604B984A`） |
| 7 | 零命中的原因是 HLE，不是门没开 | 推理（三条实测同型 + 2026-11-12 旁证） |
| 8 | 菜单选择真的落到 Vivid / Partial Color | 推理（state 0x1102→0x0108，未取屏逐行确认） |

---

## 6. 未闭合

- **U1** 未取屏确认列表高亮的行号：只证了"进列表→选一项→回拍摄屏"。若 `down×1`/`down×21` 的落点与预期差一行，本报告的"Vivid/Partial Color"应改称"列表第 2 / 第 23 项"。对"零读"结论无影响（所有档位都是零），但写报告引用时要带这句限定。
- **U2** `n12..n14` 只在 Vivid 那一轮覆盖，没在 Partial Color 下单独跑；`n12..n14` 的语义本身也未知。
- **U3** ISP 窗口内容（零/默认值）无法在 emu 观测，只能真机。
- **U4** ART 的 12 区 HSL（n5..n10）是否经 colorTone 块直达 ISP：静态指向 `0x604B8F1A` + 13 指针块，但**没有任何运行时证据**。
- **U5** `ctx+0x24A` 的写者/语义（另一子智能体在查）：本轮未涉及；它只决定 `0x604B97F8` 走哪支，与"表有没有到 ISP"是两件事。
- **U6** `M.getRegs()` 为何返回合成值：未查；影响所有依赖 emu PC 的旧结论（`tools/emu_pc_hits.mjs` 的输出应复核）。

---

## 7. 复现

```bash
cd G:/em10fw
OM_EMU_MODEL=E120 node .tmp/hsl_final.mjs      # 主运行：canary + art + ds + isp，约 6–10 min
OM_EMU_MODEL=E120 node .tmp/n1214.mjs          # n12..n14 补测，约 3–5 min
OM_EMU_MODEL=E120 node tools/emu_shot_trace.mjs 605ED848 605F89A0 a .tmp/ds_all.json
```
注意：脚本相对路径的输出会落到 emu 进程的 cwd（`Player` 内部会 chdir），要用绝对路径落盘；stdout 被 `head` 截断会 SIGPIPE 掉进程、丢掉尾部写盘。

产物：`.tmp/hsl_art_probe.mjs`（首轮，全零）、`.tmp/hsl_final.mjs`、`.tmp/n1214.mjs`、`.tmp/pc2.mjs`（insns/寄存器诊断）、`.tmp/pcdiag.mjs`（E14）。
本轮未改动任何固件、工具或卡。
