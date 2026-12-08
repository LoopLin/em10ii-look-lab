# HSL consumer / uploader 最小合法状态与表源审计

日期：2026-11-29  
范围：只读静态审计 `consumer 0x604790A2`、`uploader 0x60479960`、`publisher A 0x604B922D`、表源与 close 支。  
证据等级：除标注“模拟/推理”外，均为**静态已证**；没有构建、刷机、写卡或真机证据。

## 0. 结论

- **consumer-only：成立**。`0x604790A2` 在 mask≠0 时会把 `out+0x2A4` 起的记录区写到 ISP 页；mask==0 时把 `dst+0x3F8` 写 0。t266 的 consumer-only PASS 仍然成立。
- **close 支 + 表 + mask 作为 S0I：FAIL（ISP/JPEG 路径）**。close 支只能写 `out+0x2A4` 与 `out+0x3C4`；它没有 dispatcher 的 dirty 位，也没有十个 bank 指针。只写表+mask 的结果是“consumer 可能复制，但 uploader 不会上传，或上传时取 0 指针 fault”。
- **bit16 不是 uploader 的 HSL 门**。bit16 是 dispatcher 选 B 页的 dirty 位；uploader 的 HSL 门是 `mask != 0` 且（`(16,SP)` cache-miss 标志非 0 或 `ctx+0x64` bit4）。强制 bit16 只会改变页选择，不能保证上传。
- **V 表源不是一份可直接拷贝的 288 B blob**。可用路径是 call publisher A，以 `ds=0x605F5A64`、`mask=0x07DF` 生成 12×24 记录；`0x605F0798` 是平表（72 word 全 `0x3F00`），不是真实 V 档；`0x605D6D20` 288 B 全 0，不是 V 表。

因此：**S0I 目前不能上卡**；缺的字段见 §3。consumer-only 只能作为“页面拷贝”证据，不能当作 ISP 已消费。

## 1. consumer `0x604790A2`

### 1.1 入口、页与参数

`0x604790A2` 入口：

```text
604790A2  F1 D5        mov a1,d1      ; d1 = out
604790A4  F1 D3        mov a0,d3      ; d3 = dst (ISP 页)
604790A6  43 00        mov a0,(0,SP)  ; 保存 dst
```

调用点：

- `0x60478A5E`：`a1 = *(a3+0xC)`（out），`a0 = 0x9E001800`（页 A）；随后 `0x60478A67 call 0x604790A2`。
- `0x60478A83`：`a0 = 0x9E005800`（页 B）；`0x60478A89 call 0x604790A2`。

`a3` 是帧对象，`out` 是帧对象 `+0x0C`；`dst` 是 ISP 页基址，不是普通 RAM 结构体。页 A 的表基址是 `0x9E00A400`，页 B 是 `0x9E00CC00`。

### 1.2 头拷贝与 mask 分支

入口先做页头拷贝：

- `dst+0x34..0xB7` ← `out+0x00..0x83`，33 word（`0x84 B`）；
- 若 `out+4` bit16 置位，再拷 `out+0x88..0x178` → `dst+0xBC..0x178`，47 word（`0xBC B`）。

mask 门在 `0x6047911E`：

```text
6047911E  25 C4 03     mov 0x3c4,a1
60479121  F1 65        add d1,a1      ; a1 = out+0x3C4
60479123  71           mov (a1),d0    ; mask
60479124  A0 00        cmp 0x0,d0
60479126  C8 1B        beq 0x60479141 ; mask==0 -> 写 dst+0x3F8=0
```

mask≠0 时：

```text
60479128  26 D8 02     mov 0x2d8,a2   ; a2 = dst+0x2D8
6047912D  25 A4 02     mov 0x2a4,a1   ; a1 = out+0x2A4
60479132  24 F8 03     mov 0x3f8,a0   ; a0 = dst+0x3F8（循环上界）
60479137  DB           setlb
60479138  79           mov (a1),d2
60479139  9B           mov a2,a3
6047913A  6B           mov d2,(a3)
6047913B  51           inc4 a1
6047913C  52           inc4 a2
6047913D  B2           cmp a0,a2
6047913E  D7           lls
```

这是 **do-while**，且 `lls` 在“lower or same”时继续。起点 `dst+0x2D8`，上界 `dst+0x3F8`，所以实际是 **73 个 word（292 B）**：

- 第 1..72 word：`out+0x2A4..0x3C3` → `dst+0x2D8..0x3F7`；
- 第 73 word：`out+0x3C4`（mask）→ `dst+0x3F8`；
- 然后 `a2=0x3FC`，比较后退出。

mask==0 的分支：

```text
60479141  79           mov (a1),d2    ; d2 = mask = 0
60479142  58 00        mov (0,SP),d0
60479144  FA C0 F8 03  add 0x3f8,d0
60479148  F1 E0        mov d0,a0
6047914A  68           mov d2,(a0)    ; dst+0x3F8 = 0
```

**订正**：`HSL-CONSUMER-SWEEP.md` 的“288 B，`dst+0x3F8` 只在 mask==0 时写 0”不完整。mask≠0 时第 73 个 word 会把 mask 写进 `dst+0x3F8`；这也是 t154 模拟看到 `dst+0x3F8=0x07DF`、`loop_hits=73` 的原因。因此 consumer 写入的记录/控制区是 **292 B（含 mask word）**，不是 288 B。

### 1.3 谁读 `dst+0x2D8` / `dst+0x3F8`

- 对 `0x9E001AD8`、`0x9E001BF8`、`0x9E001834`、`0x9E005834` 做全镜像 imm32 扫描：**0 命中**。
- 对页基址 `0x9E001800` 的立即数引用只有 `0x60478A63`、`0x6060CB31`；`0x9E005800` 只有 `0x60478A85`。没有找到以这些页基址加 `+0x2D8` / `+0x3F8` 的 CPU 读者。
- 因此“消费者写完后由 ISP 硬件消费”是**静态推断**；没有 CPU 读者，不等于已证明 ISP 读了这两个字段。若要钉死，需要 MMIO/硬件观测或真机画面。

### 1.4 这是不是 JPEG/ISP 的 HSL 输入

- 路径是 **ISP 页 A/B 的 HSL 记录/控制区**，属于图像流水线；consumer 本身只负责把 `out` 的记录搬到 ISP 页。
- dispatcher `0x604789CF` 只在 `*(ctx+8)` 的 **bit3（0x8）** 或 **bit16（0x10000）** 置位时调用页 A/B 的 consumer/uploader。标准 F00D 帧这两位都不置位（t265/t266），所以标准路径不会自动走这里。
- “JPEG-only”未被证明：它也可能服务预览/其他图像路径；目前只能写“ISP 图像路径”，不能写“已证 JPEG 输入”。

## 2. uploader `0x60479960`

### 2.1 分段

入口 `a0=ISP bank`（A `0x9E00A400` / B `0x9E00CC00`），`a1=ctx`。前面依次处理：

1. `out+0x41C` 的 41C LUT：0x400 B → ISP `+0xC00`；
2. `out+0x420` 的 420 页：0x400 B → ISP `+0x400` / `+0x800`；
3. `*(out+0x1230)` 的 256×u16 表 → ISP `+0x000`；
4. **HSL 段从 `0x60479A77` 开始**，与本审计相关。

### 2.2 HSL 门

```text
60479A77  25 C4 03     mov 0x3c4,a1
60479A7A  F1 65        add d1,a1
60479A7C  71           mov (a1),d0    ; mask
60479A7D  A0 00        cmp 0x0,d0
60479A7F  C8 2B        beq skip       ; mask==0 -> 不上传
...
60479A8D  F8 EC 04     btst 0x4,d0    ; ctx+0x64 bit4
```

在 `0x60479997`，`(16,SP)` 被置 1；若 `*(a1)` 与缓存 tag 相等，`0x6047999D` 将其清 0。HSL 门的实际条件是：

```text
mask = *(out+0x3C4) != 0
且 ( (16,SP) != 0  || (ctx+0x64 & 0x04) != 0 )
```

- `(16,SP)` 是 **bank/cache 去重标志**，默认 1；cache 命中的路径会清 0。
- `ctx+0x64` 的位是 **bit4（0x10）**，不是 bit2。
- **不是** `out+8` bit16，也不是 `out+8` bit2。bit16 只由 dispatcher `0x60478A78` 读来选页 B；uploader 本身不读 bit16。

### 2.3 十个 bank 指针

HSL 段读取：

```text
out+0x1434, 1438, 143C, 1440, 1444, 1448, 144C, 1450, 1454, 1458
```

每个指针指向 0x200 B 的 bank 源，分别写到 ISP：

```text
+0x1400, +0x1600, +0x1800, +0x1C00, +0x1A00,
+0x1E00, +0x2000, +0x2200, +0x2400, +0x2600
```

代码没有逐指针范围/非空检查。指针为 0 时，在 `0x60479ABB` 取数会 fault（历史 A11D/t200 已见 0 地址 fault）。所以“只写表+mask”可能让 consumer 复制，但 uploader 要么因门关跳过，要么因十指针为空而 fault。

## 3. 最小合法状态

| 目标 | 必需字段 | close 支能提供 | 结论 |
|---|---|---|---|
| consumer 复制 288/292 B | dispatcher dirty bit3 或 bit16；`out+0x2A4` 记录；`out+0x3C4` mask | 表/mask 可以写；dirty 位不在 close 路径 | consumer 函数本身 PASS；close 支不能单独触发 |
| ISP 上传（A 页） | dirty bit3；mask；十指针 + 十个 0x200 B bank；门条件 | 无 dirty、无十指针、无 bank 数据 | **FAIL** |
| ISP 上传（B 页） | dirty bit16；mask；十指针 + bank；门条件 | 同上 | **FAIL** |
| 只强置 bit16 | 选 B 页；不满足 uploader 门，也不填十指针 | 不提供 | **不成立**；空指针时 fault |
| 复用 stock 当前十指针 | 若 stock 已把它们指向有效数据 | close 不写 | 未证；即使非空也可能指向旧数据，不是新表 |

关键区分：

- `bit16` 是 **页选择/dirty**，不是上传门；`bit3` 是 A 页。
- uploader 门是 **mask + cache 标志/ctx bit4**；`ctx+0x64 bit2` 的说法是旧文档错误。
- 288 B 记录表不是十张 bank；十指针是十个独立的 0x200 B 源，必须另有数据。

## 4. 表源

### 4.1 REAL `0x605F5A64`

- 数据集 3028 B（`0xBD4`）。
- `+0x000..0x14F`：81 个非零字节，不是 t266 说的“首 0x150 全 0”。
- `+0x2A4..0x3C3`：288 B = 72 word，**72 word 全非零**；这是 12×24 记录区（但字段布局没有权威定义）。
- `+0xBD0 = 00 00`；mask 默认 0，所以 stock 的 REAL 表在没有外部 mask 时是惰性的。
- 十个 bank 源偏移：`+0x150, +0x2D0, +0x450, +0x510, +0x5D0, +0x690, +0x810, +0x990, +0xA50, +0xB10`。
- 末尾风险：`+0xB10 + 0x200 = 0x605F6774`，比 `0x605F5A64+0xBD4=0x605F6638` 多 **0x13C**；`+0xA50+0x200` 多 0x7C。若 uploader 直接读最后两个 bank，会跨出 3028 B 数据集。必须证明 stock 的实际数据/边界，不能假设。

### 4.2 FLAT `0x605F0798`

- 3028 B；`+0x2A4..0x3C3` 的 72 word **全是 `0x3F003F00`**；`+0xBD0 = DF 07`（0x07DF）。
- 这是平表/调试输入，不是真实 V look；consumer 会复制一片 `0x3F00`，不能作为 V 表。

### 4.3 其它候选

- `0x605F1368`：等于 FLAT 的 `+0xBD0`，是 mask word（0x07DF），不是表。
- `0x605D6D20`：288 B 全 0（A11A 的 falsifier 区域），不是 V 表。
- `0x605F5A64` 的 `+0x2A4` 是 **记录区**，不是独立“成品表 blob”；A 的源是 `ds+0` 的 12×28 记录，输出到 `out+0x2A4` 的 12×24。

### 4.4 12×28 → 12×24

- publisher A `0x604B922D` 在 `0x604B928D` 起按 7 word（28 B）/记录读取，按 6 word（24 B）/记录写到 `out+0x2A4`；中间有字段重排/`mulq`。
- 没有独立的“12×28 转 12×24”函数；精确字段布局在 `HSL-A-V3.1.md §7` 明确“没有权威定义”。
- 因此不要手工把 `0x605F0798` 的 28 B 记录重排成 24 B；唯一可复现路径是 call A，让 A 做重排。对 REAL，传 `ds=0x605F5A64`、`mask=0x07DF`。

## 5. Findings

- **F1 high（文档/模拟口径）**：consumer 在 mask≠0 时循环 **73 word**，并把 mask 写到 `dst+0x3F8`；旧文档“288 B，3F8 只在 mask==0 写 0”错误。`HSL-CONSUMER-SWEEP.md`、`HSL-H1-PROPAGATION.md` 等需订正；t266 的 consumer 边界也应按 292 B 重新表述。
- **F2 high（uploader 门）**：HSL 门是 mask +（`(16,SP)` cache-miss 或 `ctx+0x64` bit4），不是 bit16/bit2；bit16 只选 B 页。旧 A11D/CLOSE 文档的“bit16 或 ctx bit2”需订正。
- **F3 high（表源）**：`0x605F5A64` 首 0x150 不是全 0（81 非零字节），记录区 72 word 全非零；`0x605F0798` 记录区全 `0x3F00`，不是真实 V；`0x605D6D20` 288 B 全 0，不是 V。V 表只能用 REAL+A 生成，不能用 flat/零表冒充。
- **F4 medium（bank 越界）**：REAL 最后两个 bank（`+0xA50`、`+0xB10`）加 0x200 超出 3028 B 数据集 0x7C/0x13C；uploader 没有逐指针边界检查。需证明 stock 的实际布局或加 guard。
- **F5 medium（消费者读者）**：`dst+0x2D8`/`dst+0x3F8` 未找到直接 CPU 读者；只有页基址立即数。ISP 消费是推断，JPEG-only 未证。
- **F6 medium（S0I 最小性）**：close 支没有 dispatcher dirty 位和十指针；consumer-only 不能构成 ISP S0I。若只写表+mask，结果最多是“consumer 可能复制”，不是“上传/显示”。
- **F7 low（任务/文档用词）**：任务书的“bit16/十指针”把页选择位和 uploader 门混在一起；应分开写 dirty 位与门条件。

## 6. 判定

**消费者函数：PASS（consumer-only）。**  
**close 支 + 表 + mask 作为 S0I（ISP/JPEG）：FAIL。** 缺：

1. dispatcher dirty 位（A 页 bit3 或 B 页 bit16）的写点/时序；
2. 十个 bank 指针及其 10×0x200 B 数据；
3. 十指针的边界/非空证明（最后两 bank 还有越界风险）；
4. 记录区字段布局/消费者实际读到的证明（目前只有 ISP 硬件推断）。

不建议在缺这些字段时盲刷；下一步应转向完整 publisher A/B 路径，或先做一个只读探针记录 dirty 位、十指针和 consumer/uploader 实际执行。

## 7. 复现与证据

```bash
# consumer prologue / mask / loop
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x458082 --len 70
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x4580E8 --len 100
# uploader cache flag + HSL gate
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x45896F --len 55
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off 0x458A57 --len 120
```

表计数（本次实测，字节/word）：

```text
REAL 0x605F5A64: first150_nz=81 bytes; +0x2A4..0x3C3 = 72 word, 72 非零; +0xBD0=0000
FLAT 0x605F0798: +0x2A4..0x3C3 = 72 word, 全 0x3F003F00; +0xBD0=07DF
ZERO 0x605D6D20: 288 B 全 0
```

未构建、未写卡、未刷机。
