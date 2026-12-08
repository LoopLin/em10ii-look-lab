# A11D vs stock：H1 fallback 与内存写坏定位

- 任务：t239（只读离线；未构建、未写卡、未刷机）
- 输入：`stock/OLY_E_120_1400_0000_0000.BIN`、`build/HSL_A11D.BIN`、`analysis/00_0100_40300020.decoded.bin`（stock 解码镜像）
- 工具：`tools/oly_container.py`（容器解析/差分）、`tools/mn10300_dis.py`（反汇编）、`tools/em10_run.py`（libsim，PFMN002）
- 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 推理

## 0. 结论（四段式摘要）

1. **`0x604B9786` 确实是 `d0==0` 的 fallback 分支入口**（静态已证）。`0x604B9756 mov (a1),d0` / `0x604B9757 cmp 0,d0` / `0x604B9759 beq 0x604B9786`。stock 在该分支先做 `ctx+0x0C` 的 `0xF00D` 检查：等号成立 → `call 0x604B9738`（关 HSL：mask=0、清 `out+8` bit4）；不等 → `0x604B97AC`（`btst 0x64202E` 于 `obj+0x38`，走 `0x604B8F1A`/publisher B `0x604B93D8`）。
2. **A11D 在同一帧上只多写三处 + 一处栈越界**（模拟已证，libsim 同输入对比）：`out+0x2A4..0x3C3`（288 B，72×`0x00007FFF`）、`out+0x3C4`（mask=`0x0FFF`）、`out+8` bit16；另有 **4 B 写在自己的 0x18 帧之外**（写进入口 SP 指向的实参块；`0xF00D` 路径随后被 close 的压栈覆盖，`0xF005` 路径保留到 ret）。到达 ret 时 **32 个寄存器与 stock 逐个相同**（模拟已证）⇒ 桩的寄存器保存/恢复、帧平衡没有问题。
3. **"内存写坏"不在 out/ctx 对象内部越界**：288 B 恰好落在 publisher A 的 HSL 记录区（`dest = out+0x2A4`，12×24 B），mask 与 bit16 也是合法字段。真正会炸的是**门开了但十 bank 指针没铺**：uploader `0x60479960` 在 `*(out+0x3C4)!=0` 且（`out+8` bit16 或 `ctx+0x64` bit2）时执行 `a3 = *(out+0x1434)`，A11D 从不写 `out+0x1434..0x1458` ⇒ 读到 0/旧值。**libsim 实测：指针为 0 时在 `0x60479ABB` 对地址 0 取数 fault**（模拟已证）。这与"第一次不在本帧炸、下一帧/写卡时炸"一致（推理）。
4. **A11D 写的位置结构上就是 HSL 记录块，但内容不是 HSL**：偏移与 publisher A 相同（`out+0x2A4..0x3C3`/`out+0x3C4`/`out+8` bit16 都是 HSL out 结构），但数据是常量 `0x7FFF`（不是从 ds 12×28 B 记录转换）、mask 是常量 `0xFFF`（不是 `ds+0xBD0`）、十个 bank 指针完全没写 ⇒ 是"地址对、内容假"的半套 HSL（静态已证 + 模拟已证）。
5. **★ 但按镜像字节，HSL 桩体默认根本不会执行**（静态已证 + 模拟已证）：桩在写完 out 之前会先查 `0x605F2A80`，为 0 就跳到恢复/返回；而该字节在 stock 与 A11D 镜像里都是 **0**，全镜像对它的 imm32 引用只有桩自己的 4 处（`0x605F2618/2650/267D/2694`）⇒ 上电后没有别的代码把它置 1，桩体是**死代码**。`build/HSL_A11D.BIN.sim.json` 的 `armed0` 也自证：未置位时 21 条指令、零写入。§2/§3 的写坏结论都建立在"人为 `--poke 0x605F2A80=01`"之上；**真机上真正会跑的 A11D 差异只剩两处**：APP1 桩每次写 8 B（`0x61894CA4+108..115`，无门），以及 H1 入口那 4 B 栈越界（见 §3）。⇒ 若真机重启复现，这两处才是要查的对象；HSL 记录/mask/bit16 在 flag=0 的前提下不成立（推理，需真机 flag 观测确认）。

## 1. 控制流确认（stock，逐字节）

`0x604B974D`（H1）：

```
604B974D 92            mov  a0,a2
604B974E f8 2e 04      mov  (4,a2),a3        ; ctx
604B9751 25 c0 03      mov  0x3c0,a1
604B9754 f1 7d         add  a3,a1            ; a1 = ctx+0x3C0
604B9756 71            mov  (a1),d0          ; d0 = O
604B9757 a0 00         cmp  0x0,d0
604B9759 c8 2d         beq  0x604B9786        ; <== fallback（A11D 钩点）
604B975B f8 02 38      mov  (56,a2),d0       ; obj+0x38 flags
604B975E fc ec 00 00 00 10  btst 0x10000000,d0
604B9764 c8 18         beq  0x604B977C
604B9766 f0 01         mov  (a1),a0          ; O
604B9768 f0 05         mov  (a1),a1          ; O
604B976A f8 20 10      mov  (16,a0),a0       ; ds
604B976D f8 25 10      mov  (16,a1),a1       ; ds
604B9770 fa 61 d0 0b   movhu (3024,a1),d0    ; mask = ds+0xBD0
604B9774 f8 26 0c      mov  (12,a2),a1       ; out
604B9777 cd b6 fa f0 50  call 0x604B922D,[d2,d3,a2,a3],0x50   ; publisher A
604B977C 22 34         add  0x34,a2
604B977E 72            mov  (a2),d0
604B977F a0 00         cmp  0x0,d0
604B9781 c9 22         bne  0x604B97A3
604B9783 df b0 10      ret  [d2,a2,a3],0x10
```

fallback `0x604B9786`（stock 原文 6 B = `8a 0c f1 5e f1 e8`）：

```
604B9786 8a 0c         mov  0xc,d2
604B9788 f1 5e         add  a3,d2
604B978A f1 e8         mov  d2,a0            ; a0 = ctx+0x0C
604B978C f0 60         movhu (a0),d0
604B978E fc c8 0d f0 00 00  cmp 0xf00d,d0
604B9794 c9 18         bne  0x604B97AC        ; 非 0xF00D → 另一支
604B9796 98            mov  a2,a0
604B9797 cd a1 ff 00 00  call 0x604B9738,[],0x0  ; 关 HSL：mask=0、清 bit4
604B979C 22 34         add  0x34,a2
604B979E 72            mov  (a2),d0
604B979F a0 00         cmp  0x0,d0
604B97A1 c8 54         beq  0x604B97F5
604B97A3 f0 02         mov  (a2),a0
604B97A5 00            clr  d0
604B97A6 fa 10 f4 15   mov  d0,(5620,a0)     ; obj+0x15F4 = 0
604B97AA ca 4b         bra  0x604B97F5
604B97AC f8 02 38      mov  (56,a2),d0
604B97AF fc ec 2e 20 64 00  btst 0x64202E,d0
604B97B5 c8 36         beq  0x604B97EB
…
604B97E4 cd f4 fb f0 78  call 0x604B93D8,[d2,d3,a2,a3],0x78   ; publisher B
604B97F5 df b0 10      ret  [d2,a2,a3],0x10
```

**回答**：`0x604B9786` 是 `d0==0`（无 look 对象）的 fallback；stock 在这里**不发布**，只做两件事之一：
- `ctx+0x0C == 0xF00D` → 主动关 HSL（`0x604B9738`：`out+0x3C4=0`、`out+8` 清 bit4）；
- 否则 → `0x604B97AC`：按 `obj+0x38 & 0x64202E` 决定是否 `0x604B8F1A` + publisher B（B 只写 `out+0x2A4` 记录、不写 mask/十指针）。

## 2. libsim 对比（同帧输入，`--image` 切 stock / A11D）

### 2.1 A11D 的改动面（容器级差分，静态已证）

`oly_container.parse` 后逐字节 diff：**10 段 / 478 B**：

| 地址 | 长度 | stock | A11D | 说明 |
|---|---|---|---|---|
| `0x604B9786` | 6 | `8a0cf15ef1e8` | `dc7a8e1300cb` | `jmp 0x605F2600` + nop（H1 fallback 钩） |
| `0x604F8F4E` | 8 | `431cf1d0fac0bc00` | `dc24970f00cbcbcb` | APP1 钩（写 EXIF 记录） |
| `0x605D6D20` | 288 | 全 0 | 72×`ff7f`（u32 `0x7FFF`） | 静态表，桩拷贝源 |
| `0x605F2600` 起 | 19 | 全 0 | 桩头 | |
| `0x605F2614` | 11 | 全 0 | 桩体 | |
| `0x605F2620` | 24 | 全 0 | 桩体 | |
| `0x605F2639` | 14 | 全 0 | 桩体 | |
| `0x605F2649` | 1 | 00 | 01 | |
| `0x605F264B` | 87 | 全 0 | 桩体（含 APP1 写手） | |
| `0x605F26A3` | 20 | 全 0 | 桩体 | |

桩（`0x605F2600`，静态已证）：

```
add -0x18,SP                     ; 0x605F2600（f8 fe e8 = 有符号 -0x18）
mov d0,(4,SP) / d1,(8,SP) / d2,(12,SP) / a0,(16,SP) / a2,(20,SP) / a1,(24,SP)   ; ← (24,SP) 在 0x18 帧之外
mov (12,a2),a1                   ; a1 = out
cmp 0,a1 ; beq skip
mov 0x605F2A80,a2 ; movbu (a2),d0 ; cmp 0,d0 ; beq skip    ; 一次性门（flag 必须非 0 才执行）
mov 0x605D6D20,a2 ; a0 = a1+0x2A4 ; d1 = 0x48
loop: mov (a2),d0 ; mov d0,(a0) ; add 4,a2 ; add 4,a0 ; add 0xff,d1 ; bne loop   ; 72×u32
mov 0xfff,d0 ; movhu d0,(964,a1) ; *(out+0x3C4) = 0xFFF
mov (8,a1),d0 ; or 0x10000,d0 ; mov d0,(8,a1)              ; out+8 |= bit16
mov 0x605F2A80,a2 ; mov 0x1,d0 ; movbu d0,(a2)             ; flag = 1
restore d0/d1/d2/a0/a2/a1 ; add 0x18,SP
mov 0xc,d2 ; add a3,d2 ; mov d2,a0 ; jmp 0x604B978C        ; 重放 3 条 stock 指令并回主流程
```

### 2.2 同帧运行结果

> 注意：A11D 桩体受 `0x605F2A80` 的一次性门控制，而该字节在镜像里是 0（§0 第 5 条）。下表全部是 **`--poke 0x605F2A80=01` 强行置位**后的结果，用于回答"桩体若执行会写坏哪块"；未置位时写量为零（`sim.json` 的 `armed0`：21 条、`writes:false`）。

帧：`obj=0x61E08000`（`+4=ctx 0x61E09000`、`+0xC=out 0x61E0A000`、`+0x38=0`）、`ctx+0x3C0=0`（强制 fallback）、`out` 预填 `0x5A`；断点 `0x604B97F5`（H1 的 ret）。

| 项 | stock（`ctx+0x0C=0xF00D`） | A11D（同） | stock（`0xF005`） | A11D（同） |
|---|---|---|---|---|
| 执行指令数 | 27 | 566（+539） | 20 | 559（+539） |
| `out+0x2A4..0x2B3` | `5a5a…` | `ff7fff7f…` | `5a5a…` | `ff7fff7f…` |
| `out+0x3C4` | `0000`（close 清零） | `0000`（同样被 close 清零） | `5a5a` | **`ff0f`（0x0FFF，保留）** |
| `out+8` | `4a5a5a5a`（bit4 清、bit16=0） | **`4a5a5b5a`（bit16=1 保留）** | `5a5a5a5a` | **`5a5a5b5a`（bit16=1）** |
| `out+0x1434/0x1438` | `5a5a5a5a` | `5a5a5a5a`（未写） | `5a5a5a5a` | `5a5a5a5a`（未写） |
| 入口 SP 处 4 B | `00000000` → ret 后 `0x604B979C` | **`0x61E093C0`（=ctx+0x3C0）** | 同 | 同 |

要点：
- 100% 一致的只有三处：表 288 B、mask、bit16；**十 bank 指针从未被写**（stock 在同一 `out` 上也不写，因为它走的是 fallback）。
- `0xF00D` 帧上 mask 被 `0x604B9738` 立刻清零 ⇒ A11D 的 mask 写入在该分支**无效**；只有 **bit16 残留**。
- 非 `0xF00D` 帧上 mask `0x0FFF` 保留，**门保持可开**，但十指针仍是未初始化值。
- **寄存器级**：到达 `0x604B97F5` 时 32 个寄存器 stock 与 A11D **逐个相同**（含 SP=0x61E00800、A2=0x61E08034/64、A3=0x61E09000）⇒ 桩的保存/恢复与帧平衡（`-0x18`/`+0x18`）正确。
- **内存级**（0x61E00000 区逐字节 diff，仅 4 段）：
  - `0x61E0A2A4..0x61E0A3C4`（288 B，记录区）；
  - `0x61E0A00A`（1 B，`out+8` 的 bit16 字节）；
  - `0x61E0A3C4..0x61E0A3C6`（2 B，仅 `0xF005` 路径，mask）；
  - `0x61E007F9..0x61E00800`（`0xF00D`）或 `0x61E007FD..0x61E00804`（`0xF005`）—— 栈：桩在入口 SP 处写的 4 B；`0xF00D` 路径随后被 `call 0x604B9738` 压入的返回地址覆盖回原样，`0xF005` 路径则一直留到 `ret ...,0x10` 弹出。

## 3. "内存写坏"落在哪块

| 写点 | 地址/范围 | 是否越界 | 证据 |
|---|---|---|---|
| HSL 记录区 | `out+0x2A4..0x3C3`（288 B） | 否（publisher A 同一 dest） | 模拟：A11D 写入 72×`0x7FFF`；静态：stock `add 0x2A4` |
| mask | `out+0x3C4`（2 B） | 否 | 模拟：`0x0FFF`；静态：`movhu d0,(964,a1)` |
| dirty bit | `out+8` bit16 | 否 | 模拟：`5a5a5a5a→5a5a5b5a` |
| **栈** | **`SP_entry..SP_entry+3`** | **是（帧 0x18，保存到 24(SP)）** | 模拟：写入 `0x61E093C0`；静态：`add -0x18,SP` 后 `mov a1,(24,SP)`；`0xF00D` 路径随后被 close 的返回地址压回，`0xF005` 路径保留到 ret 弹出 |
| 十 bank 指针 | `out+0x1434..0x1458` | 未写（不是越界） | 模拟：保持 `5a5a5a5a` |

**栈越界的落点**：H1 的唯一调用点是 `0x604BA814 call 0x604B974D,[d2,a2,a3],0x10`（静态已证）。入口 SP 指向被压入的实参块首字，callee 用 `ret [d2,a2,a3],0x10` 把这块整体弹掉 ⇒ 这 4 B 写在**将被弹出的实参槽**里，当前调用点下是"脏写但被丢弃"；它不是 caller 的局部变量槽，所以不是重启的直接原因（模拟 + 静态推断）。若将来换调用点/改帧大小，这个越界会落在别人的数据上。

**真正会导致重启的路径**（推理 + 模拟已证机制）：
1. 非 `0xF00D` 帧上 `mask=0x0FFF` 保留、bit16 置位；
2. 下一次 uploader `0x60479960` 在 `0x60479A77`：`d0 = *(out+0x3C4)`≠0，且（`*(SP+16)` 去重标志非 0 或 `*(ctx+0x64)&4`）成立 → 进入 HSL 段；
3. `0x60479AAE mov (5172,a0),a3`（`a3 = *(out+0x1434)`）→ `0x60479ABB mov (a3),d2`；
4. 若 `*(out+0x1434)==0` → **读地址 0 的 data fault**（libsim 实测：`pc=0x60479ABB, address=0, kind=1`）；若为旧指针 → 把旧缓冲 0x200 B 拷进 ISP `+0x1400`，属"脏 DMA"，可能触发 ISP 侧 watchdog（推理）。
5. 有卡时 uploader 与 fileif/JPEG 写卡同窗，fault/watchdog 表现为"写卡中重启"；无卡时 fileif 不写、uploader 的脏 DMA 也可能不致命（推理，需真机对照）。

## 4. A11D 写的是不是 HSL

- **结构上：是。** 三处偏移（`out+0x2A4..0x3C3`、`out+0x3C4`、`out+8` bit16）就是 publisher A `0x604B922D` 的目标（`0x604B922D` 内 `add 0x2A4,d0`、`mov d0,(964,a0)`、`and 0xffffffef`/`or` 写 `out+8`），也是 consumer `0x604790A2`/uploader `0x60479A77` 读取的同一组字段。
- **内容上：不是。**
  - 记录：publisher A 从 `ds+0` 的 12 条 28 B 记录经 `mulq`/字段重排生成 12×24 B；A11D 直接写 72 个 `0x7FFF`，没有读 ds（静态：桩里没有任何 `ds` 指针装载；模拟：ds 区域未被读）。
  - mask：publisher A 取 `ds+0xBD0`（真表 0x0000 / 平表 0x07DF）；A11D 固定 `0xFFF`（静态 + 模拟）。
  - 十 bank 指针：publisher A 写 `out+0x1434..0x1458`（`ds+0x150/0x2D0/…`）；A11D 完全不写（模拟：保持哨兵）。
- **反证**：如果 A11D 是"完整 HSL"，uploader 的十指针段应该能取到合法指针；实测为哨兵/0，且 uploader 在 `0x60479ABB` 对 0 取数 fault。另外 `0xF00D` 帧上 mask 被 close 清零，说明该帧根本不打算发布 HSL —— A11D 在该帧只留下 bit16。

## 5. 复现命令

```bash
cd G:/em10fw
# A11D 解码镜像（block0 payload），供 libsim --image 使用
python - <<'PY'
import io,sys; sys.path.insert(0,'tools')
from oly_container import parse
io.open('.tmp/t239/a11d.decoded.bin','wb').write(parse(io.open('build/HSL_A11D.BIN','rb').read())[0].payload)
PY
# 同帧对比（stock 与 A11D 各跑一次；两条路径 ctx+0x0C=0xF00D / 0xF005）
python .tmp/t239/run_frame2.py
# uploader 十指针为 0 的 null-deref 复现
python .tmp/t239/run_uploader3.py
```

脚本 `.tmp/t239/run_frame.py`、`run_frame2.py`、`run_uploader3.py` 与输出 JSON 均在 `.tmp/t239/`。

## 6. 证据表

| # | 结论 | 等级 |
|---|---|---|
| E1 | `0x604B9786` 是 `d0==0` fallback；`0xF00D` 时 stock 调 `0x604B9738` 关 HSL | 静态已证（反汇编） |
| E2 | fallback 另一支走 `0x604B97AC`，可到 publisher B（只写记录） | 静态已证 |
| E3 | A11D 桩写 `out+0x2A4..0x3C3`/`out+0x3C4`/`out+8` bit16，各 288 B/2 B/4 B | 模拟已证（libsim 同帧） |
| E4 | A11D 不写 `out+0x1434..0x1458` | 模拟已证（哨兵保持） |
| E5 | `0xF00D` 帧上 mask 被 close 清零、bit16 残留 | 模拟已证 |
| E6 | 桩的 4 B 写在 0x18 帧外（入口 SP） | 模拟已证 + 静态已证 |
| E7 | 该 4 B 落在 callee 将弹出的实参块（唯一调用点 `0x604BA814`,0x10） | 静态推断 |
| E8 | uploader 在 `*(out+0x1434)==0` 时对地址 0 取数 fault | 模拟已证（`0x60479ABB`） |
| E9 | 真机重启由"门开 + 十指针空/旧 + 写卡同窗"引起 | 推理（需真机 A11D/E1/E2 对照） |

## 7. 不能证明什么

- 不能证明真机上一定在 uploader 处 fault（ISP 侧可能有更强保护/不同地址映射）；只能证明"指针为 0 会 fault"这一机制。
- 不能证明 4 B 栈越界在真机上无害；只证明当前唯一调用点下它落在被弹出的实参块。
- 不能证明 `mask=0xFFF` 一定让门开（还要 `*(SP+16)` 去重标志或 `ctx+0x64` bit2；真机值未测）。
- **不能证明 HSL 桩体在真机上跑过**：镜像里 `0x605F2A80` 为 0，且除桩自身外无人写它；真机是否曾出现非 0（例如上电残留、别的补丁共用该地址）未观测。要判定，最小探针是读一次 `0x605F2A80`（P02/APP1 记录里已带这个字节，见 §2.1 APP1 桩把 flag 写进记录 `+112`）。
- 不能证明 APP1 桩那 8 B（`0x61894CA4+108..115`）在真机上安全：它无门、每张都写；T0bL 的同址 96 B 写曾通过，但字段位置与内容不同。
