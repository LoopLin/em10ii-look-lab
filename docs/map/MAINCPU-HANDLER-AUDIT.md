# 主 CPU handler 触发链与 SCPU 误判复核（t238）

- 任务：t238（只读交叉核验；不构建、不写卡、不刷机、不推送）
- 输入：`docs/map/SCPU-CLASSIFY.md`（t236）、`docs/map/MAINCPU-HANDLER-TRIGGER.md`（t237）、`analysis/00_0100_40300020.decoded.bin`（base `0x60021020`）、`docs/map/segments.json`、`docs/map/functions-index.json`、`.tmp/t237/verify.py`
- 证据等级：静态已证 / 静态推断 / 未证。本文不使用真机或模拟证据。
- 结论：**主 CPU 归类成立；t237 的“触发链已闭合、0 direct caller”不成立；主 CPU 命令链在已审范围内无 HSL/ISP consumer，但不能写成“全镜像无 consumer”。**

---

## 0. 结论（先看这里）

1. `0x607A / 0x609 / 0x610` 三簇是**主 CPU（mn10300）代码**，不是 SCPU/ISP 固件：这一结论成立。段表、任务表、初始化指针表三条证据成立；但 t236 的第四条“全镜像 0 直接 call/jmp 到三簇”**不成立**。直接跨页 call 存在，且这些调用本身进一步说明代码是主 CPU 在调用，而不是 SCPU 在执行。
2. t237 对 **21 个主 handler** 与 **53 个二段 handler** 的分离成立，且 21/53 的计数可复现；t236 的“18 项/19 个 handler 立即数”应被 t237 的 21 项取代。两者没有把 `0x615E3FEC` 的 21 项注册表与 `0x60B317E4` 的 53 桶命令表混成一张表。
3. t237 的 `0x607A6D28` “0 直接调用者”**不成立**：`0x607A37EF` 处有一条真实的 `call 0x607A6D28`（`cd 39 35 e0 b8`，PC 相对 +0x3539）。该函数的入口是 `0x607A37ED`（0x51 B），其直接调用者是 `0x607A32BE`。因此 `0x607A6D28` 的所有者/触发源没有分清，t237 的“触发链闭合到表”只能限定为“注册器链闭合”，不能说分派器链也闭合。
4. 在已审范围内：21 个主 handler 本体、53 个二段 handler / `0x607AC252..0x607AC6B9` 整段、深度 3 调用展开，均**没有**命中 `out+0x2A4`、十个 bank 指针、ISP `0x9E..` 直写、`mulqu 0x18` 的 12×24 循环，也没有调用 consumer/uploader/publisher/LV/HSL 主体/chroma getter。结论只能写“**这条主 CPU 命令链无 consumer**”，不能写“全镜像无 consumer”；`*(obj+0xB10)` 的更深转发仍未审计（t237 的 U2）。
5. 下一步：先追 `0x607A37EF` / `0x607A32BE` 以及 `*(obj+0xB10)` 内的转发目标；若仍无 consumer，再回到备选 1/2。备选 1 仍需要 stock publisher 证明；本链的“无 consumer”不能自动证明备选 2 的“只剩直接 ISP 路径”。

---

## 1. t236 四条硬证据逐条复核

| # | t236 的说法 | 复核 | 证据 |
| --: | :-- | :-- | :-- |
| 1 | 段表 `0x60026CD0` 覆盖 0x607A/0x609/0x610 | **成立** | 表项 3：`0x60673000`，used_end `0x60DA5000`；表项 5：`0x61010000`，used_end `0x610F2000`；装载器 `0x60042150 call 0x6004200D`，`0x60042047` 返回 `0x60DA5000`、`0x60042057` 返回 `0x610F2000`。 |
| 2 | 任务表 `0x60039DB8` id `0x41` → `0x6090BF65`；`0x6003CF54` 有 14 个 `0x610199C7` | **成立** | `0x60039DB8` 首项 28 B 布局中 id 在 +0x0C，值为 `0x41`，entry 在 +0x18 = `0x6090BF65`，stack=`0x9000`；`0x6003CF54` 的 14 项 entry 均为 `0x610199C7`，id `0x101D..0x102B`。 |
| 3 | `0x60DA4C74` 101 项，索引 15 = `0x607A98CC`，消费者 `0x6006DA45` 逐项 `calls` | **成立** | 101 项全部非零，`u32(0x60DA4C74+15*4)=0x607A98CC`；`0x6006DA79` 载入表基，`0x6006DAA4 f0 02` = `mov (a2),a0`，`0x6006DAA9 f0 f0` = `calls (a0)`，`0x6006DAB1 c1 f3` = `bgt`。这是表项调用，不是“直接 call 指令”。 |
| 4 | 从 29 个 code_range 的任意位置 `call/jmp` 到三簇的立即目标 = 0 | **不成立** | 反例见下；`0x60673033` 和 `0x6045DD07` 都是真实调用指令，目标分别是 `0x6090BC57` 和 `0x61012527` 的函数入口。 |

### 1.1 反例字节

```text
0x6067302D  fc dd 24 c0 a9 60      mov 0x60a9c024,a1
0x60673033  dd 24 8c 29 00 00 04   call 0x6090bc57,[],0x4
0x6090BC57  fc cc 00 80 01 00      mov 0x18000,d0          ; 目标函数序言
```

```text
0x6045DD04  f1 63                  add d0,a3
0x6045DD06  9c                     mov a3,a0
0x6045DD07  dd 20 48 bb 00 b0 38   call 0x61012527,[d2,a2,a3],0x38
0x61012527  92                     mov a0,a2               ; 目标函数序言
```

这两条调用都落在 `segments.json` 的 code_range 内，且目标位于三簇内。因此 t236 §2.2 的“任意位置 0 条”与 t236 §3 的“三簇入口全来自表”都需要改写为：

> 表是入口之一；三簇同时被主 CPU 其它函数直接调用。直接调用不指向 SCPU，反而进一步证明三簇由主 CPU 执行。

`0x6006DA45` 的表项 `calls (a0)` 仍然是“表项调用”，不是“直接 call/jmp”；这一点 t236 的表述没有错。错的是把“表项调用”外推成“没有任何直接调用”。

---

## 2. t237 的 21 / 53 分离与两个分派器

### 2.1 21 个注册项

`0x607A98CC` 的注册函数（size `0x2D5`）向 `0x615E3FEC + n*8` 写 21 项：

```text
n   handler
0   0x607A9BA1
1   0x607AAC22
2   0x607AB070
3   0x607AB7F5
4   0x607ABDCC
5   0x607AC252   ← 二段分派器
6   0x607AC6B9
7   0x607AC9B2
8   0x607AD358
9   0x607ADB50
10  0x607ADEAF
11  0x607AE279
12  0x607AE599
13  0x607AEDD8
14  0x607AF186
15  0x607AF4A6
16  0x607AF736
17  0x607AFB3B
18  0x607AFB92
19  0x607AFBCB
20  0x607AFC0C
```

独立复核：21 个不同的 handler 立即数；21 个槽基址 `0x615E3FEC..0x615E408C`（步长 8）；`0x607A98CC` 的 store 目标全部命中。因此 t237 的 21 项正确，t236/任务书里的“18 项、19 个 handler 立即数”是旧数，至少漏了 `0x607AFBCB`、`0x607AFC0C` 两项。

### 2.2 53 桶二段表

`0x607AC252` 的表在 `0x60B317E4`，64 桶 × 8 B，到 `0x60B319E4`；53 桶非空，53 个 handler 全部落在 `0x607AC252..0x607AC6B9` 同一函数体内，默认 `0x607AC6A9`。这与 `0x615E3FEC` 的 21 项注册表是**两张不同的表**；t237 没有混表。`0x607AC252` 本身是注册表 slot 5 的 handler，这是“注册器 → 表 → 二段分派器”的关系，不是“21 项直接等于 53 桶”。

### 2.3 `0x607A6D28` 的真实直接调用者

t237 的 `MAINCPU-HANDLER-TRIGGER.md:59` 与 `:147` 写：
`0x607A6D28 ... 0 调用者`、`0 直接 caller`。

实际字节：

```text
0x607A37EF  cd 39 35 e0 b8   call 0x607A6D28,[d2,d3,a2],0xb8
```

`0x607A37EF + 0x3539 = 0x607A6D28`，这是 PC 相对 `cd` 调用，不是表项。调用者函数入口 `0x607A37ED`（size `0x51`），它的直接调用者是 `0x607A32BE`（`0x58` B）。

t237 自己的 `.tmp/t237/scan.txt:6` 也写着：

```text
607A6D28 callers=1 ['0x607a37ef']
```

这与报告正文的“0”直接矛盾。

原因也可定位：`.tmp/t237/verify.py:57-66` 的 `callers()` 只搜索 `CD` + **绝对低 16 位**（`CD 28 6D`）。本平台的 `cd` 调用使用 16 位 PC 相对位移；`0x607A37EF` 的字节是 `CD 39 35`，不是 `CD 28 6D`。因此该验证器对 `0x607A6D28` 的 `no-callers` 是**假阴性**，不能作为“0 caller”的证据。

结论：`0x607A98CC`（注册器）与 `0x607AC252`（slot 5 二段分派器）没有找到直接 caller，这一点与我们的独立扫描一致；但 `0x607A6D28` 有一个真实直接 caller，t237 的“0 调用者、表驱动/无 owner”不成立。触发链因此只能写成：

```text
0x60DA4C74[15] -> 0x607A98CC -> 21 项注册表
                                  ↑ 读
0x607A37EF -> 0x607A6D28 --------┘
```

`0x607A6D28` 是“读注册表的命令分派器”，不是 21 项里的 handler；它的触发源是 `0x607A37EF`（更上层 `0x607A32BE`），不是 `0x60DA4C74[15]` 的直接 continuation。

---

## 3. consumer 复核

### 3.1 计数与范围

- 21 个主 handler 本体：21/21 扫描，0 命中。
- 主 handler 深度 3 调用展开：独立 BFS 按 `functions-index.json` 得到 37 个 visited 函数（t237 的 `bfs.txt` 写 39）；两套结果均 0 命中。t237 没有留下 BFS 脚本或 visited 列表，39 这个数字不可独立复现；不影响“0 命中”的方向，但应标注证据缺口。
- `0x607AC252` 的 53 桶 / `0x607AC252..0x607AC6B9` 整段：0 命中。
- `0x607A6D28` 的直接调用链 `0x607A37ED`、`0x607A32BE`：0 命中（仅作补充；它们不属于 21 handler）。
- 扫描标记：`call` 到 consumer `0x604790A2`、uploader `0x60479960`、publisher A/B `0x604B922D/0x604B93D8`、HSL 主体 `0x604B974D`、LV 帧 `0x604B500E`、chroma getter `0x604B4B24`；`0x9E00xxxx` 直写；`disp 0x2A4 / 0x1434..0x1458 / 0x1400 / 0xB10`；`mulqu 0x18`。

### 3.2 边界

t237 §7 U2 已承认：二段 handler 会把命令转发到 `*(obj+0xB10)` 内的函数指针（`mov (disp,a2),a2; calls (a2)`），这些目标没有审计。因此本文只能说：

> 在 21 个主 handler、53 个二段 handler、以及主 handler 深度 3 的范围内，**未找到**真正的 HSL/ISP consumer；不能推出“全镜像无 consumer”，也不能推出“`*(obj+0xB10)` 深处没有 consumer”。

`0x607AC252` 的 handler 形态是“转发给 obj+0xB10 内函数指针”，这是下一步最该追的路径，而不是继续扩大 21/53 的静态标记扫描。

---

## 4. 主 CPU / SCPU 归类

### 4.1 成立的部分

- 段表 `0x60026CD0` 是主 CPU 装载器表，三簇在 dst 窗口内；
- 任务表 `0x60039DB8` / `0x6003CF54` 以三簇地址为 entry，函数体是 mn10300 任务序言/收尾；
- 初始化表 `0x60DA4C74` 索引 15 是 `0x607A98CC`，消费者是主 CPU 的逐项 `calls`；
- 额外证据：主 CPU 其它函数直接 `call` 到 `0x6090BC57`、`0x61012527` 等入口（t236 的“0 直接 call”若成立反而更弱；实际存在，进一步证明主 CPU 执行）。

### 4.2 不成立/需改写

- t236 §2.2/§3 的“全镜像 0 直接 call/jmp”与“三簇入口全来自表”不成立；
- t237 的“`0x607A6D28` 0 direct caller / 只由表触发”不成立；
- t237 的“39 visited”没有可复现脚本/列表；独立 BFS 为 37，不能把 39 当作硬数字；
- 18/19 handler 计数错误，应为 21。

### 4.3 归类判定

**主 CPU 归类：成立（静态已证，修正第 4 条证据后仍成立）。**

**SCPU 假设：不成立。** 本轮没有找到任何“SCPU 执行 mn10300 字节”的证据；相反，主 CPU 直接调用三簇的证据更强。om-emu 的 0 执行仍只能说明模拟覆盖边界，不能反过来证明 SCPU。

---

## 5. 触发链判定与下一步

### 5.1 判定

- **注册器链：成立**：`0x60DA4C74[15] -> 0x607A98CC -> 0x615E3FEC[0..20]` 有表项、有 21 个 store、有装订后的表读者。
- **分派器链：证据不足**：`0x607A6D28` 的直接 caller 是 `0x607A37EF`（上层 `0x607A32BE`），不是 `0x60DA4C74[15]` 的直接 continuation；t237 把“0 caller”写成事实，导致链图把 `0x607A6D28` 挂在了表下面而没有真实触发源。
- **consumer：未找到（仅限已审范围）**；`*(obj+0xB10)` 未审。

因此总判定为：**主 CPU 归类成立；触发链部分成立、分派器触发源证据不足；不能称“触发链已闭合”。**

### 5.2 下一步（按优先级）

1. 追 `0x607A37EF -> 0x607A32BE` 的上层调用者/任务项，确认 `0x607A6D28` 是由哪个任务/事件触发；不要再用“0 direct caller”。
2. 追二段 handler 的 `*(obj+0xB10)` 函数指针（disp 从 `0x14FC` 起）；这是唯一仍可能触达 HSL/ISP 的深路径。
3. 若第 2 步仍无 consumer，则主 CPU 命令链可以正式判“无 HSL/ISP consumer”。此时才回到备选 1/2：
   - 备选 1 仍需 stock publisher 的真实写路径证明（t235 已说明 `O+0x10`/`ds` 仍有未证点）；
   - 备选 2 是否“只剩直接 ISP 路径”需要另做全镜像 consumer 搜索；不能用本链的“无”替代。
4. 不作“全镜像无 consumer”结论；不构建、不写卡、不刷机。

---

## 6. 复现命令

```bash
# t237 自带验证（注意：callers() 对 PC 相对 cd 假阴性）
python .tmp/t237/verify.py
# 实际结果：PASS 20 FAIL 0；但 0x607A6D28 的 no-callers 是假阴性

# 21 个 handler / 21 个槽
python - <<'PY'
import sys
sys.path.insert(0,'tools'); import mn10300_dis as M
D=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
d=M.Decoder()
hs=[]; slots=set()
for pc,nb,raw,mn,ops,rl in d.disasm(D,0x607A98CC-B,0x2D5,B):
    if raw.startswith(b'\xfc\xcc'):
        v=int.from_bytes(raw[2:6],'little')
        if 0x607A0000<=v<0x607B0000: hs.append(v)
    if raw.startswith(b'\xfc\xdd'):
        v=int.from_bytes(raw[2:6],'little')
        if 0x615E3FEC<=v<0x615E40A0: slots.add((v-0x615E3FEC)//8)
print(len(hs),len(set(hs)),sorted(slots))
PY

# 0x607A6D28 的直接调用者（PC 相对 call）
python - <<'PY'
import sys,json,re
sys.path.insert(0,'tools'); import mn10300_dis as M
D=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
S=json.load(open('docs/map/segments.json')); d=M.Decoder()
for r in S['code_ranges']:
    a0=int(r['start'],16); a1=int(r['end'],16)
    for pc,nb,raw,mn,ops,rl in d.disasm(D,a0-B,a1-a0,B):
        if mn=='call' and '0x607a6d28' in ops: print(hex(pc),raw.hex(' '),ops)
PY
# 输出：0x607a37ef cd 39 35 e0 b8 call 0x607a6d28,[d2,d3,a2],0xb8

# 直接跨页 call 反例
python - <<'PY'
import sys
sys.path.insert(0,'tools'); import mn10300_dis as M
D=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
d=M.Decoder()
for a in (0x60673033,0x6045DD07):
    for pc,nb,raw,mn,ops,rl in d.disasm(D,a-B,1,B):
        print(hex(pc),raw.hex(' '),mn,ops)
PY
```

---

## 7. 边界

- 本文只读静态；未构建 BIN、未写卡、未刷机、未推送、未改 `stock/`。
- “0 命中”只覆盖 §3.1 的标记集与范围；不覆盖 `*(obj+0xB10)` 深转发，不等于“全镜像无 consumer”。
- 21/53 的计数来自字节和 `functions-index.json`；BFS 的 37 与 t237 的 39 差异来自遍历口径，需 t237 补脚本/visited 列表后才能把 39 当硬数字。
- `0x607A6D28` 的直接 caller 是 PC 相对 `cd`；任何用“绝对低 16 位”搜 `CD` 的扫描都会漏掉它。
