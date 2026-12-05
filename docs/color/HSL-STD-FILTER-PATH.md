# V/N/M/P 影像风格族的 HSL 写者 `0x604AB437`：参数集滤镜路径能不能当载体

> **术语（2026-11-26 用户定义）**：V/N/M/P 是**影像风格**，与 ART、Color Creator 同级；PASM 是**拍摄模式**，两者正交。本文旧称“标准桶”，现统一改写为 **族 0（`ctx+0x10==0`，V/N/M/P 影像风格族）**；它不是 PASM 拍摄模式。CC/ART 也可在四个 PASM 模式下使用，但它们是另一套影像风格，不能混称“标准档”。

- 任务：t185（resolver）。只读静态；**不构建、不写卡、不刷机**。
- 前置：t184 已证该函数写 `out+0x3C4` 低 12 位与 12 条记录 bit15，不写数据、不置 dirty、不调 consumer/uploader。
- 证据标签：**静态已证** / **静态推断** / **未证**。

---

## 0. 结论

1. **它不是“Dramatic/Partial Color 专属”路径，而是族 0本身**：入口门是 `ctx+0x10==0`（V/N/M/P 影像风格族），由 `0x605D10FC[0]=0x6046EAAA` 分派进来（该表项在镜像里只有这一处引用，静态已证）。
2. **5 个码是“参数集 ID”（0x01xx00YY 形态），不是滤镜 ID**：`0x60601840` 表把 `0x101007A/0x102007A/0x103007A` 映射到 `0x604B742A/0x604B7C5B/0x604B7D72`（HSL 族 handler）；`0x101006D/0x102006D` 走 `0x604AB1C7` 的另一支（`0x604AB20F`），不写 mask。
3. **`ctx+0x434` = settings `+0x1639` 的 1 字节**（`0x60487167` 拷入），是这条 writer 的“表索引”；语义**未证**（疑似 Partial Color/滤镜强度档，1 字节 0..N）。
4. **写完之后仍然没人接**：mask 的读者只有 consumer `0x6047911E` 与 uploader `0x60479A79`；dirty bit3/bit16 全镜像仍无写者；`out+0x41C` 的写者是通用结构初始化（`0x60476DCD` 一次写 1044/1048/1052/1056），不是 HSL 请求位。**缺的三步：记录数据、dirty、out 门。**
5. **能否作“V/N/M/P 影像风格 + HSL”的载体**：能作**钩点**（它已经在 V/N/M/P 风格帧里写 mask/enable，位置固定、纯算术、无 call），但不能直接作**载体**——它还差“写 12×24 数据 + 置 dirty + 开 out 门”。这正好是 B3/P2 的三件事，且钩点比 `0x604B9786` 更靠上游（每帧一次、V/N/M/P 风格族必经）。但 `obj+0x30==0x7A` 可能只对应 Partial Color 一类参数集，不能据此断言普通 V/N/M/P 已经启用 HSL；这是下一步要证的关键。

---

## 1. 调用链与条件（静态已证）

### 1.1 分派表

`0x605D10FC`（u32×N，按 `u8[ctx+0x10]` 索引，`0x6046E9B5` 使用）：

```text
[0] 0x6046EAAA   <- 族 0（ctx+0x10==0）
[1] 0x6046EC1C
[2] 0x6046EC96
[3] 0x6046ED33   <- ART 桶
[4] 0x6046EC5E
[5..8] 0x6046EDD3
[9] 0x6046EC42
[10] 0x6046ECCB
[11] 0x6046ED13
```

- `0x6046EAAA` 的 u32 指针引用**只有 `0x605D10FC` 一处**（静态已证）⇒ 它没有被别的表/函数指针引用。
- 因此“`ctx+0x10==0` 的帧会进 `0x6046EAAA`”成立（静态推断，依赖 `0x6046E9B5` 的索引方式已在 t66 实测）。

### 1.2 `0x6046EAAA`（370 B）头部

```text
6046EAAA: cf f0            movm [d2,d3,a2,a3],(SP)
6046EAAC: f8 fe f8         add 0xf8,SP
6046EAAF: 93               mov a0,a3
6046EAB0: 7f               mov (a3),d3          ; d3 = *(arg) = obj
6046EAB1: call 0x60473E32
6046EAB7: call 0x6046F6A3
6046EABE: call 0x6046EDDF   ; 门 1
6046EAC3: cmp 0,d0
6046EAC5: beq 0x6046EAD6
6046EAC9: call 0x604AB580   ; 同族 applier（参数集）
6046EAD1: call 0x6046FCDF
6046EAD8: call 0x6046EE12   ; 门 2（family）
6046EADD: cmp 0,d0
6046EADF: beq 0x6046EAF9
6046EAE3: call 0x604AA336
6046EAEC: call 0x604B500E   ; 选择器分发（ART 桶才会深入）
6046EAF4: call 0x60476927
...
6046EC10: mov d3,a0
6046EC12: call 0x604AB1C7,[d2,d3,a2,a3],0xd8
```

### 1.3 `0x604AB1C7` 的门

```text
604AB1C7: 43 04            mov a0,(4,SP)
604AB1C9: f8 20 04         mov (4,a0),a0      ; ctx
604AB1CC: f8 40 10         movbu (16,a0),d0   ; ctx+0x10
604AB1CF: a0 00            cmp 0x0,d0
604AB1D1: c8 05            beq 0x604AB1D6     ; ==0 才继续
604AB1D3: df f0 d8         ret [d2,d3,a2,a3],0xd8
604AB1D6: 5c 04            mov (4,SP),a0
604AB1D8: f8 00 30         mov (48,a0),d0     ; obj+0x30 = 参数集 ID
               cmp 0x101006d / 0x102006d -> 0x604AB20F
               cmp 0x101007a -> jmp 0x604AB437
               cmp 0x102007a -> jmp 0x604AB437
               cmp 0x103007a -> jmp 0x604AB437
```

⇒ **只有族 0 + 这三个参数集 ID 才会进 `0x604AB437`**。

---

## 2. 5 个码是什么（静态已证：是参数集 ID，不是滤镜 ID）

`0x60601840` 起的表是 `{u32 handler, u32 code}` 对：

```text
60601840: 2a 74 4b 60  0x604B742A   | 60601844: 7a 00 01 01  0x0101007A
60601848: 6f 7d 4b 60  0x604B7D6F   | 6060184C: 81 00 00 02  0x02000081
60601850: 5b 7c 4b 60  0x604B7C5B   | 60601854: 7a 00 02 01  0x0102007A
60601858: 72 7d 4b 60  0x604B7D72   | 6060185C: 7a 00 03 01  0x0103007A
```

- 三个 0x7A 码各有一个 HSL 族 handler（`0x604B742A/0x604B7C5B/0x604B7D72`）；handler 头部都按 `*(obj+0x427)`（1063）二选一跳 `0x604B7DC7/7DD5/7E18/7E26`（静态已证）。
- `0x101006D/0x102006D` 另外出现在 `0x604AF417`/`0x60488186` 的分派里；它们走 `0x604AB20F`（另一支，不写 mask）。
- ⇒ 这些码是**参数集（Picture Mode / ParameterSet）ID**，形态 `0x01_xx_00YY`；0x7A 组是“带 HSL 记录”的参数集，0x6D 组是“不带”的参数集。

---

## 3. `ctx+0x434`（settings `+0x1639`）是什么

- 拷贝：`0x60487167 fa 43 39 16 movbu (5689,a3),d0` → `0x6048716B fa 52 34 04 movbu d0,(1076,a2)`（ctx+0x434）。
- settings `+0x1639` 的存储点：`0x604F16F7`、`0x604F2C87`（a0）、`0x60537C11`（a1）、`0x604861FE`（a3）。
- 用途：在 `0x604AB437` 里作为**表索引**（`0x605ED674/698/6BC…` 的 u16 表，`2*idx` 偏移）。
- 语义**未证**：1 字节，值域待探针读；从表值随 idx 单调下降（0x2C71→0x2555→0x1E38…）看，像“强度档/色相档”，但**不能**断言是 Partial Color。

---

## 4. 写完之后谁接（静态已证）

| 环节 | 状态 |
|---|---|
| `out+0x3C4` 读者 | consumer `0x6047911E`、uploader `0x60479A79` |
| 12×24 记录读者 | consumer `0x604790A2`（拷到 `dst+0x2D8..0x3F7`）；无别的读者 |
| dirty bit3 / bit16 | **全镜像无写者**（t139/t168） |
| `out+0x41C` 门 | 写者 `0x60476DCD`（通用结构初始化，一次写 1044/1048/1052/1056）、`0x604B8501`；读者 `0x60470B2D`/`0x6070B989`/`0x609C58FD` |
| consumer/uploader 调用 | 只在 dispatcher `0x604789CF`（bit3/bit16 支） |

⇒ **缺的三步**：① 12×24 数据（本 writer 只置 bit15，不写颜色数据）；② dirty bit（没有它，dispatcher 不会走 HSL 页）；③ `out+0x41C` 的“请求”语义（现在是通用初始化值）。

---

## 5. 判断：能不能作 V/N/M/P 影像风格的载体

**能作钩点，不能直接作载体。**

- 作钩点的优点（相对 `0x604B9786`）：
  * 族 0**必经**（`ctx+0x10==0`），每帧一次；
  * 纯算术、无 call、无栈操作（无 `add SP`/`movm`），插入桩的栈负担小；
  * 已经持有 `out`（`a3=obj+0xC`）与 `obj`（`(4,SP)`），桩可直接读 `obj+0x30`、`ctx+0x434`、`out+0x3C4`。
- 作载体的缺口：见 §4 三步；补法是 **在同一处**写 12×24 数据 + 置 `*(out+8)|=0x10000` + 写 `out+0x41C`（或直接 call `0x60477F4C`，但要处理 SCP/PU 副作用，t139 已列风险）。
- 若只想“让族 0 帧的 HSL 记录有数据”，最小改动是：在 `0x604AB4C5`（第 12 条写完后）插桩，把 12 条记录（`out+0x2A4..0x3C3`）填成目标表 + 置 bit15（已有）+ 置 dirty bit16。**这仍然需要一次真机/模拟验证**，不能凭静态断言“可见变化”。

---

## 6. 下一次最小读数（沿用 H1 钩，不新增）

1. 在 `0x604AB1C7` 入口记：`ctx+0x10`、`obj+0x30`、是否落到 `0x604AB437`。
2. 在 `0x604AB4AE` 之后记：`out+0x3C4`、`out+0x2A4/0x2BC/…` 的 bit15、`ctx+0x434`。
3. 在 `0x604789CF` 入口记：`*(ctx+8)` 的 dirty 字（看族 0 帧是否恒 0）。
4. 三元组（`obj+0x30`, `ctx+0x434`, `dirty`）足以判定：族 0 帧是否真的走这条 writer、以及缺的是数据还是脏位。

---

## 7. 复现

```bash
cd /g/em10fw
python - <<'PY'
import struct,sys; sys.path.insert(0,'tools'); import mn10300_dis as mn
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020; dec=mn.Decoder()
u32=lambda a: struct.unpack_from('<I',d,a-B)[0]
print([hex(u32(0x605D10FC+4*i)) for i in range(12)])
a=0x604AB1C7; off=a-B
for _ in range(24):
    nb,m,o,_=dec.match(d,off,a); print(f'{a:08X}: {m} {o}'); off+=nb; a+=nb
PY
```

---

## 8. 一句话

`0x604AB437` 是**族 0的参数集 applier**（`ctx+0x10==0`，参数集 ID `0x101007A/0x102007A/0x103007A`），它已经在族 0 帧里写 HSL 的 mask/enable，但数据、dirty、out 门三步都缺；因此它是**比 `0x604B9786` 更好的钩点候选**，而不是现成载体。它服务的是“带 HSL 记录的标准参数集”，不是 Dramatic/Partial Color 专属。
