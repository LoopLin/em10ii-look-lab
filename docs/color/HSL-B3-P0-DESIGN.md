# HSL-B3 P0 只读探针契约（H1 / selector / d3 三钩 + EXIF 采集）

- 任务：t172（resolver）。**只设计，不构建 BIN、不写卡、不刷机、不改现有文档**。
- 输入：`docs/color/HSL-B3-STRUCT.md`（P0 读取点）、`docs/color/HSL-STD-VS-CC.md`（读取点）、`docs/color/HSL-B-P0-PROBE.md`（H1 单钩版）、`docs/map/P0S0B-BUILD.md`（APP1 写手基线）。
- 证据：**静态**（本次实读镜像）/ **推理** / **未证**。

---

## 0. 结论先行：三钩能不能安全钩

| 钩 | 地址 | 窗口 | 结论 |
|---|---|---|---|
| H1 | `0x604B9754` | **5 B** `f1 7d 71 a0 00` | ✅ 可直接钩（reach PASS / STUB_OK，前次 t161 已验证） |
| selector | `0x604B97F8` | **8 B** `92 f8 26 04 fa 41 4a 02` | ✅ 但**必须 8 B**：5 B/6 B 都会切断 4 B 的 `movbu`；8 B 恰为 3 条完整指令，恢复点 `0x604B9800` |
| d3 | `0x60477F4C` | **5 B** `92 f8 2e 08 7f` | ⚠️ **必须换点**：原计划 `0x60477F50` 只有 1 B（`7f`），5 B 窗口会切断 `0x60477F54` 的 6 B `btst` ⇒ 换到 `0x60477F4C`（3 条指令 5 B，恢复点 `0x60477F51`） |
| APP1 | `0x604F8F4E` | **8 B** `43 1c f1 d0 fa c0 bc 00` | ✅ 复用 P0S0B 的 `0x605F2470` 写手（328 B） |

- 三个桩目标 `0x605F25C0` / `0x605F2640` / `0x605F26C0` 均 **STUB_OK**（段 3，余量 457,280 / 457,152 / 457,024 B）。
- 三个 reach 均 **PASS**（`0x604B974D→0x604B9754`、`0x604B97F8` 自身、`0x60477F4C` 自身）。

---

## 1. 钩点表（字节级）

### 1.1 H1 `0x604B9754`（5 B）

```
604B974D: 92            mov a0,a2        ; a2 = obj(R)
604B974E: f8 2e 04      mov (4,a2),a3    ; a3 = ctx
604B9751: 25 c0 03      mov 0x3c0,a1
604B9754: f1 7d         add a3,a1        ┐
604B9756: 71            mov (a1),d0      ├ 5 B 窗口
604B9757: a0 00         cmp 0x0,d0       ┘
604B9759: c8 2d         beq 0x604B9786   ← 恢复点
```

- 原字节：`f1 7d 71 a0 00`；替换：`DC <disp32>`（5 B）。
- 寄存器：**ctx = a3**、obj = a2；桩必须复刻 `add a3,a1`、`mov (a1),d0`、`cmp 0x0,d0` 后跳回。
- reach：`python tools/patch_check.py --reach 0x604B974D 0x604B9754` → PASS。

### 1.2 selector `0x604B97F8`（8 B，函数入口）

```
604B97F8: 92            mov a0,a2        ; a2 = obj（调用者 0x604BA862 mov a2,a0，a2 来自 builder 的 a0=obj）
604B97F9: f8 26 04      mov (4,a2),a1    ; a1 = ctx = *(obj+4)
604B97FC: fa 41 4a 02   movbu (586,a1),d0 ; d0 = u8[ctx+0x24A]  ← 4 B，5/6 B 窗口会切断
604B9800: a0 00         cmp 0x0,d0       ← 恢复点
```

- 原字节（8 B）：`92 f8 26 04 fa 41 4a 02`；替换：`DC <disp32> 00 00 00`（5 + 3 填充，同 P0S0B 8 B 钩口径）。
- 寄存器：**a0 = obj**（不是 ds）；**ctx = a1 = *(obj+4)**；返回后 a1/a2/d0 必须与 stock 一致。
- 调用者证据：`0x604BA862 mov a2,a0` → `0x604BA869 call 0x604B97F8,[d2,a2],0xc`（A 组）；`0x604BA8A6/0x604BA8AC` 同形（B 组）。
- 读点：`a0`（obj）、`u32[obj+0x30]`（`0x604B9834 mov (48,a2),d0` 的同一字段）、`u16[ctx+0x24A]`（= d0 来源）、`u16[ctx+0x0C]`、`u16[ctx+0x1C]`。

### 1.3 d3 页面点（换点后）`0x60477F4C`（5 B）

```
60477F4C: 92            mov a0,a2        ; a2 = ctx
60477F4D: f8 2e 08      mov (8,a2),a3    ; a3 = slot = *(ctx+8)
60477F50: 7f            mov (a3),d3      ; d3 = dirty word（原计划点，仅 1 B）
60477F51: f8 03 04      mov (4,a3),d0    ← 恢复点
60477F54: fc ef 00 00 00 08  btst 0x8000000,d3  ← 6 B，5 B 窗口若从 0x60477F50 起会切断
```

- 原字节（5 B）：`92 f8 2e 08 7f`；替换：`DC <disp32>`。
- 寄存器：**ctx = a2（= a0）**、**slot = a3**、**d3 = *(slot)**。
- 桩必须复刻 3 条 → 恢复 a0/a1/d1/d2，但**保留 a2/a3/d3**（a3 供 `0x60477F51` 读 `(4,a3)`）；跳 `0x60477F51`。
- 读点：`d3`、`*(ctx+8)`（= slot 地址）、`out+8` 地址（若 `out` 可由 `*(ctx+0xC)` 得，桩内只读该指针，不 deref）。

### 1.4 APP1 `0x604F8F4E`（8 B，复用）

- 原字节：`43 1c f1 d0 fa c0 bc 00`；替换：`DC <disp32> 00 00 00` 到 `0x605F2470`；恢复点 `0x604F8F56`（`42 20` mov d0,(32,SP)）。
- 写手 328 B 与 P0S0B 字节不变；只把 96 B 模板拷到 `0x61894CA4`，**不调 publisher A / consumer / uploader / fileif**。

---

## 2. 桩布局与预算

| 桩 | 地址 | 长度预算 | 内容 |
|---|---|---|---|
| APP1 写手 | `0x605F2470..0x605F25B7` | 328 B | P0S0B 原样（哨兵检查 + 模板拷贝 + 清环 + `jmp 0x604F8F56`） |
| H1 | `0x605F25C0..0x605F263F` | 128 B | 复刻 3 条 + 读 5 字段 + 写环 + 跳回 |
| selector | `0x605F2640..0x605F26BF` | 128 B | 复刻 3 条 + 读 5 字段 + 写环 + 跳回 |
| d3 | `0x605F26C0..0x605F273F` | 128 B | 复刻 3 条 + 读 3 字段 + 写环 + 跳回 |
| 数据 | `0x605F2A00..0x605F2A43` | 68 B | 哨兵 + 4×16 B 环 |
| 模板 | `0x605F2A80..0x605F2ADF` | 96 B | 96 B 文本模板 |

- 全部落在 `[0x603f0000,0x60662000)`（段 3），与 `0x605F2B10` 起的活 u16 表**不重叠**（末字节 0x2ADF < 0x2B10）。
- 环：4 槽 × 16 B，每槽 `[H1 上次值][SEL 上次值][D3 上次值][count]`；HP 覆盖式写入（一枪一次，取最后值）。

---

## 3. ABI（每个钩读什么、存什么）

### 3.1 H1

- 入口：`ctx = a3`、`obj = a2`。
- 读：`K=u16[ctx+0x1C]`、`O=u32[ctx+0x3C0]`、`M=u16[ctx+0x0C]`、`B=u8[ctx+0x10]`、`A=u16[ctx+0x24A]`。
- 写：ring[H1] = `{K,O,M,B,A}`（压缩到 16 B：K2 O4 M2 B1 A2 + 5 B 保留）。
- 恢复：d0 由复刻的 `mov (a1),d0; cmp` 产生；其余寄存器保存/恢复。

### 3.2 selector

- 入口：`a0 = obj` → 复刻 `a2 = a0`；`a1 = *(a2+4)`（ctx）；`d0 = u8[a1+0x24A]`。
- 读：`S=a0`（obj）、`F=u32[obj+0x30]`、`A=u16[ctx+0x24A]`、`M=u16[ctx+0x0C]`、`K=u16[ctx+0x1C]`。
- 写：ring[SEL] = `{S,F,A,M,K}`。
- 恢复：a1/a2/d0 必须与 stock 一致后跳 `0x604B9800`。

### 3.3 d3

- 入口：`a0 = ctx` → 复刻 `a2 = a0`；`a3 = *(a2+8)`；`d3 = *(a3)`。
- 读：`D=d3`、`P=a3`（slot 地址）、`Q=*(ctx+0xC)`（out 指针，只读地址不 deref）。
- 写：ring[D3] = `{D,P,Q}`。
- 恢复：保存/恢复 d1/d2/a0/a1；**不恢复 a2/a3/d3**（stock 后续要用 `a3` 与 `d3`）。

---

## 4. 96 B EXIF 模板与字段表

记录位置 `0x61894CA4`，96 B 定长，右补空格；一枪一行。

```
B3P0 R=HSD K=.... O=........ M=.... B=.. A=.... S=........ F=........ D=........ P=........ N=..
```

（逐字符计数：5+6+7+11+7+5+7+11+11+11+11+4 = **96**。）

| 字段 | 宽 | 来源 | 说明 |
|---|---|---|---|
| `B3P0` | 4 | 常量 | magic |
| `R=HSD` | 3 | 状态 | H=H1、S=selector、D=d3，见 §5 |
| `K` | 4 | `u16[ctx+0x1C]` | 模式/子模式码 |
| `O` | 8 | `u32[ctx+0x3C0]` | look 对象 |
| `M` | 4 | `u16[ctx+0x0C]` | 帧类型码 |
| `B` | 2 | `u8[ctx+0x10]` | 桶（3=ART、0/0x0E=标准） |
| `A` | 4 | `u16[ctx+0x24A]` | ART 标志/CC 标志 |
| `S` | 8 | selector `a0` | obj 指针 |
| `F` | 8 | `u32[obj+0x30]` | selector 的 filter 字（0x0101006C 判定用） |
| `D` | 8 | `d3` | dirty word |
| `P` | 8 | `*(ctx+8)` | sync slot 地址 |
| `N` | 2 | 计数器 | 本枪序号（1 基，饱和 `FF`） |

- 三组字段共用一行：H1 写 K/O/M/B/A；selector 写 S/F（并复写 K/M/A）；d3 写 D/P。APP1 时刻统一格式化。
- 数量级：96 B = 20 个 32-bit 字 + 16 B 余量（P0S0B 用 24 字拷贝，可沿用）。

---

## 5. 状态字符与失败哨兵（不猜 0）

| 状态位 | 取值 | 含义 | 对应数值字段写什么 |
|---|---|---|---|
| H | `0` | H1 命中且 O 非 0 | K/O/M/B/A 写实测 |
| H | `N` | H1 命中但 **O==0**（对象空） | O 写 `00000000`（真读数），其余实测 |
| H | `-` | H1 未命中 | K/O/M/B/A 写 `DEAD` / `DEADBEEF` |
| S | `0` | selector 命中且 obj!=0 | S/F 实测 |
| S | `N` | selector 命中但 obj==0 | S=`00000000`、F=`DEADBEEF` |
| S | `-` | selector 未命中 | S/F 写 `DEADBEEF` |
| D | `0` | d3 读到且 `d3&(0x8|0x10000)!=0` | D/P 实测 |
| D | `W` | d3 读到但两位都 0（无 HSL 页） | D/P 照样写实测（**不是失败**，是要判的事实） |
| D | `-` | d3 未命中 | D/P 写 `DEADBEEF` |

- `DEAD`（4 hex 位）/`DEADBEEF`（8 hex 位）是**保留哨兵**，正常读数不会等于它们（`O=0xDEADBEEF` 在 RAM 里不可能作为对象指针通过 `0x604B9757 cmp 0`）。
- 原则：**未读到 ≠ 0**；状态位与数值分离，读数为 0 与未读在行内可区分。

---

## 6. 栈 / 寄存器预算（逐钩）

| 钩 | 保存 | 帧 | 恢复 | 平衡 | call |
|---|---|---|---|---|---|
| H1 | d1,d2,d3,a0,a1（movm） | `add -0x20,sp` | 逆序恢复 + `add 0x20,sp` | ✅ | 0 |
| selector | d1,d2,d3,a0,a1 | `-0x20` | 恢复后跳 `0x604B9800`（a2/a1/d0 由复刻产生） | ✅ | 0 |
| d3 | d1,d2,a0,a1（**不存 a3/d3**） | `-0x20` | 恢复 d1/d2/a0/a1，保留 a2/a3/d3 | ✅ | 0 |
| APP1 | P0S0B 原样：d0..a3 + `-0x30` | 0x30 | 逆序 + `add 0x30,sp` | ✅ | 0（纯 RAM/EXIF 写） |

- **禁止**：任何钩内 `call`（尤其 fileif `0x6056570C/0x605649BB/0x60564832/0x605648AF`、publisher A `0x604B922D`、consumer `0x604790A2`、uploader `0x60479960`）。APP1 钩处于 JPEG 写卡栈中，任何 fileif 调用都可能重入文件服务（t72 的 H1 假设）。
- 总代码预算：328 + 3×128 + 96 + 68 ≈ 876 B，远小于段 3 余量。

---

## 7. Falsifier（探针回来后怎么判）

| F | 条件 | 判定 |
|---|---|---|
| F1 | 所有行 `R=---` | 三钩都没命中 ⇒ 钩点/时序错，设计作废重来 |
| F2 | Natural 行 `H=N`（O=0）且 `D=W` | 标准档无 look 且无 dirty 位 ⇒ **四槽 HSL 在标准档判死**（与 t168 一致） |
| F3 | ART 行 `H=0`（O!=0）但 `D=W` | 有对象但无页位 ⇒ 缺 bit3/bit16，仍不可发布 |
| F4 | ART 行 `S=-` | selector 不在 ART 路径上 ⇒ 读点选错 |
| F5 | 某行 `D=0` 且 `O!=0` 且 `B=03` | 唯一“可能成立”的组合 ⇒ 才允许讨论 B1 |

---

## 8. 待证清单

- U1：`u16[ctx+0x1C]` 在 H1 与 selector 处是否同一语义（模式码 vs 子模式码）。
- U2：selector 的 `a0` 是否恒为 obj（`0x604BA862 mov a2,a0` 已证；B 组需同样核对）。
- U3：d3 的 slot（`*(ctx+8)`）与 `out+8` 是否同一对象（桩只记地址，回来后比对）。
- U4：APP1 在 ART 下是否每张命中（t43 的 E120 S-RECFILE 替身为 0，真机未验）。
- U5：96 B 模板是否会盖掉 LOOKS 结果串（`0x61894C98+0x40` 至 CD7）——P0 不写 LOOKS，冲突面只有 k/key 区 `0x61894C90..97`，已避开。

---

## 9. 复现（门禁）

```bash
cd /g/em10fw
python tools/patch_check.py --reach 0x604B974D 0x604B9754
python tools/patch_check.py --reach 0x604B97F8 0x604B97F8
python tools/patch_check.py --reach 0x60477F4C 0x60477F4C
python tools/check_stub_region.py --target 0x605F25C0 --caller 0x604B974D
python tools/check_stub_region.py --target 0x605F2640 --caller 0x604B97F8
python tools/check_stub_region.py --target 0x605F26C0 --caller 0x60477F4C
```

实测：三 reach PASS；三 STUB_OK（段 3，余量 457,280 / 457,152 / 457,024 B）。

---

## 10. 一句话

H1 5 B 可钩；selector **必须 8 B**（5/6 B 切断 `movbu`）；d3 **必须换到 `0x60477F4C`**（原 `0x60477F50` 仅 1 B，5 B 会切断 6 B 的 `btst`）；三桩共 ~876 B 放段 3；96 B 模板 `B3P0 R=HSD …` 一枪一行，状态位与数值分离，未读到写 `DEAD`/`DEADBEEF`，绝不猜 0。
