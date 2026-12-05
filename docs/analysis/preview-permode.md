# 预览分档取表桩：`PREVIEW_PERMODE.BIN`

> 一页说明。产物：`build/PREVIEW_PERMODE.BIN`（sha256 `f4a643db…`）+ `.spec.json` + `.sim.json` + `.allow.json`。
> 底座：`build/RELEASE_v1.BIN`（stock 四门通过，sha256 `0b08a232…`）。
> 生成：`tools/build_preview_permode.py`；校验：`tools/verify_preview_permode.py`。

## 0. 结论

预览取表函数 `0x604B986B` 的 **G8** 门（`0x604B9C1D`）把 key 的最高字节 ∈ {1,2} 的报文
直接截住，返回 **k=2 常量**处的立即数（`0x604B9D1A`，RELEASE_v1 已把它换成我们的 **N**
表 `0x605DB144`）。于是**预览四档全吃 N 的 tone**：V 接近成片，M/P 偏亮发灰。

本补丁把 G8 改成**无条件跳到新桩**，桩按 `k = u8[ctx+8] & 7` 查**同一张 tone 指针表**
`0x605DEDD4`，1..4 分别给出我们的 V/N/M/P；其余回 stock 路径。除这两处，**一个字节都没动**。

## 1. 改了什么

| # | 位置 | 长度 | 旧 | 新 | 说明 |
|---|---|---|---|---|---|
| 1 | `0x604B9C1D` | 5 B | `f1edf041a0` | `dc81791a00` | stock 的 `mov d3,a1; movbu (a1),d0; cmp`（首字节）→ `jmp 0x6066159E`（`DC + disp32`，disp `+0x1a7981`） |
| 2 | `0x6066159E` | 49 B | 全 `0xFF` | 桩（见 §3） | 0x6066159E..0x606615CE |

- 被盖掉的第 6 个字节 `0x604B9C22`（原 `cmp 0x2,d0` 的立即数 `0x02`）**原样留着**，成为死字节；
  `0x604B9C23` 起的 stock G8 指令也**原样保留**（桩不再落到那里，永不执行，作为回滚的天然参照）。
- 桩位在 `tools/second_verify.py` 的 `KNOWN_ZONES` 内（`0x60661590..0x606615E0`，「小块 FF 口袋」）：
  实测 RELEASE_v1 该处 **0x6066159E 起 66 B 全 `FF`、全镜像 0 个对齐 u32 引用**，桩 49 B 只占前 49 B。
- **为什么不在 `0x60DA4E08`**：那是 `second_verify.py` 的 `DEAD_ZONES` ——
  `0x60DA4E08..0x60DA5000 栈区（B14b/B15/B45 姿态相关重启）`。生成器现在**只允许**在 `SAFE_POCKETS`
  （`0x60661590..0x606615E0` / `0x601ADE00..0x601ADE50`）里放桩，并且**先拒**任何落在 `DEAD_ZONES` 的地址。
- 差异面：block0 共改 **50 个字节**（钩子 5：`f1edf041a0`→`dc81791a00` 全变；桩 49 里 45 变、4 个本来就是 `FF`，故 diff 分成 5 段）。
  block1 / block2 的 payload+header+trailer **逐字节相同**，block0 只重算了 trailer 的校验和。

## 2. 桩怎么工作（`0x6066159E`，49 B）

入口约定与 stock G8 一致：**`a0 = ctx`**、**`d1 = 32-bit key`（不能破坏，G9 要用）**、`d3 = ctx+8`（本桩不碰）；
`d0`、`a2` 可随便用——`0x604B9D26` 的 `ret [d2,d3,a2,a3],0x18` 会从 caller 帧恢复 `d2/d3/a2/a3`；
**栈不动**（桩里没有 push/pop / `add sp`）。`a1` 原来装 `ctx+8`，已被钩子盖掉，所以桩从 `a0` 现算。

| 偏移 | 字节 | 指令 | 作用 |
|---|---|---|---|
| `+0x00` | `f8 40 08` | `movbu (8,a0),d0` | `d0 = u8[ctx+8]`（就是 G8 原来读的那个字节） |
| `+0x03` | `f8 e0 07` | `and 7,d0` | 只取低 3 位 = 档位（与 SU 桩同款） |
| `+0x06` | `28 ff` | `add -1,d0` | 转成 0..3 下标；k=0 变 `0xFFFFFFFF`，被下一条拦掉 |
| `+0x08` | `a0 03` | `cmp 3,d0` | 无符号比较 |
| `+0x0A` | `c5 12` | `bhi Lfall` | 下标 > 3 ⇒ 不是 1..4 ⇒ 回 stock |
| `+0x0C` | `54` | `asl2 d0` | ×4 |
| `+0x0D` | `fc de d4 ed 5d 60` | `mov 0x605DEDD4,a2` | tone 指针表基址 |
| `+0x13` | `f1 62` | `add d0,a2` | |
| `+0x15` | `f0 02` | `mov (a2),a0` | `a0 = ptrtab[k-1]` |
| `+0x17` | `dc 71 87 e5 ff` | `jmp 0x604B9D26` | 函数收尾 `ret [d2,d3,a2,a3],0x18`，`a0` 即返回值 |
| `+0x1C` | `f8 40 08` | `movbu (8,a0),d0` | **回 stock 的兜底**：重读 key 字节 |
| `+0x1F` | `a0 02` | `cmp 2,d0` | |
| `+0x21` | `c8 0b` | `beq Lgate` | key 高字节 ∈ {1,2} ⇒ 走 stock G8 的 gate |
| `+0x23` | `a0 01` | `cmp 1,d0` | |
| `+0x25` | `c8 07` | `beq Lgate` | |
| `+0x27` | `dc 76 86 e5 ff` | `jmp 0x604B9C3B` | 否则回 **G9**（stock 现算 `d0` 的那条） |
| `+0x2C` | `dc 44 87 e5 ff` | `jmp 0x604B9D0E` | **gate 段**：`call 0x604BDD42` → `≠0` 取 k2 立即数、`=0` 取恒等表 `0x605D8144` |

两个设计取舍：

- **兜底不做常量表，而是跳回 stock 段**。这样"key 高字节 ∉{1,2}"和"k ∉ 1..4"两类输入的行为与改前**逐指令等价**，
  比直接给一张兜底表更保守（G9 还覆盖 `d0 ≥ 3` 的现算路径）。
- **桩里不做 `call`**。`call (d16,PC)` 是 5 字节、`call (d32,PC)` 是 6 字节，编码随位移大小变，容易错；
  跳回 stock 已有的 `call` 现场（`0x604B9D0E`）既不新增编码风险，也不占额外栈。
- 三条远跳都是 `DC + disp32`，**disp 相对指令自身地址**。`objdump` 会把 d32 当位移显示成
  `c125eb47 <_end+0x604b9d0b>` 这种样子，核对时按"位移 + 指令地址"算回目标地址（校验器就是这么做的）。

## 3. 映射约定

```
k = u8[ctx+8] & 7
k = 1 → V (Vivid)   0x605DAF44     k = 3 → M (Muted)    0x605DB344
k = 2 → N (Natural) 0x605DB144     k = 4 → P (Portrait) 0x605DB544
其它（0/5/6/7）      → 回 stock（key∈{1,2} 走 gate；否则 G9）
```

这与成片上传器的 **SU 桩 `0x605DECD4`** 是**同一套**语义：它也是 `and 0x7` → `add 0xff` → `cmp 3` →
`bhi` 跳过 → `asl2` → `0x605DEDD4 + (k-1)*4`（不同的是 SU 交出去的是**表项地址**，本桩直接取出**表指针**放进 `a0`）。
即：**没有引入新约定，只是把成片已在用的约定搬到预览那条路径上。**

> 别名提示（刻意沿用 SU 桩）：只看低 3 位，所以 `0x09..0x0C`、`0x11..` 之类同余值也会被当成 1..4。
> 真实 key 是 `0x01xxxxxx` / `0x02xxxxxx`（高字节 1/2）与 3/4，碰不到这些值。

真机旁证（`docs/color/hw-calibration-2026-11-21.md` §一，Y1 实拍 075–079，只切档）：
模式号 **1/2/3/4 = V/N/M/P**，而 stock 的 tone 指针是 **V/N/P → `0x605DF34E`（k2）、Muted → `0x605DF74E`（k4，+0x400）**
—— 说明 stock 对四档并**不是**同一个常量：M 能落另一张表，正是因为它的高字节**不是 1/2**、从 G8 边上绕进了 G9。
这与"高字节 = 模式号"的解释相符；但 V/N/P 各自的高字节仍是**推断**（三档在 stock 里恰好同表，分不出谁是谁），
所以真机核对时请按"四档各切换到对应 look、看预览/成片是否对得上"来确认。

> 若真机发现档位**错位**（例如 Muted 拿到了 Portrait 的表）：只需改桩里"取第几项"那一步
> （`add -1,d0` 之后的索引、或换成本桩自带的 4 项小表），重跑生成器即可；`tone_ptrtab` 是 SU 桩共用的，**别动**。

## 4. 副作用面（只看这几处）

- **桩本身不写任何内存**：17 条金标指令里只有 load 和 jmp，没有一条 store；它只改"返回值 a0 指向哪张表"。
- 写 `record+8` 的是**模式应用 `0x604AA228`**，不是桩：`604AA25A: mov a0,(8,a2)` 把 `0x604B986B`
  的返回值（表指针）存进它**第二个参数**那个记录的 +8 字段；同一个记录 +0x282（`604AA24E: mov 0x282,a1; add a2,a1`）
  被 `0x604B9E61` 写进映射后的 512 B 表。所以 record+8 = 表指针、record+0x282 = 表内容，两者都会随我的改动变。
- 成片链**是否**优先吃这个 record+8：**未证**。静态已确证的是另一条独立路径 `0x604B9EBF`
  （caller `0x604BA81B`）会"取 `u32[ctx+960]` → 再读该对象 `+8` → 存到 `ctx+0x1230`"
  （`604B9ED3: mov (8,a0),a0` / `604B9ED6: mov a0,(4656,a3)`），即**确实存在"复用已存表指针"的写法**，
  但 `u32[ctx+960]` 是否就是模式应用写过的那个记录，我没有闭合证据 ⇒ 结论写"未证"，上机前别把它当等价。
- `0x604B986B` 只有**一个**调用点 `0x604B9E67`（全镜像扫描），因此"分档表"只会经由这一条拷贝循环扩散；
  没有第二处代码向它要表。
- 没动的：`0x604B9D1A` 的 k2 立即数（仍是 N）、恒等表 `0x605D8144`、`0x604B9D20` 那条兜底、
  tone 四表（各 512 B）、`tone_ptrtab`（16 B）、矩阵四组（各 18 B）、色度四组（各 100 B）、
  已有 4 个钩子与 7 段桩/表、block1 里 4 个 UI 名字。
- 死字节安全：整个 `0x604B986B` 函数内**没有任何分支/调用目标**落进被盖掉的 `[0x604B9C1D, 0x604B9C23)`
  （校验器扫了 70 个目标），`0x604B9C1D` 也不是任何 caller 的直接入口（唯一入口 `0x604B986B`、唯一 caller `0x604B9E67`）。

## 5. 生成 / 校验 / 回滚

```bash
python tools/build_preview_permode.py --dry-run     # 只算不写
python tools/build_preview_permode.py               # → build/PREVIEW_PERMODE.BIN + .spec.json
python tools/verify_preview_permode.py              # → CLOSED 69/69，写 .sim.json（UTF-8）
python tools/second_verify.py build/PREVIEW_PERMODE.BIN --base build/RELEASE_v1.BIN \
       --allow build/PREVIEW_PERMODE.allow.json     # 二次核验：PASS（block=0）
python tools/flash_gate.py build/PREVIEW_PERMODE.BIN            # 四条硬门判定，不 --copy 不碰卡
```

生成器做的事：校验底座（G8 字节 / 桩区全 FF / ptrtab 顺序）→ 用 `mn10300-elf-as/ld/objcopy`
汇编桩（远跳用 `-defsym` 让**链接器**算位移）→ 与 49 B 金标逐字节比对 + `objdump` 核对三条远跳目标
→ 生成 `.tmp/permode/preview_permode.patch` 交给 **`tools/mkpatch.py`**（容器重建与校验和都在它里面，
避开它"输出不能与输入同目录"的限制）→ 对**输出文件**再逐字节审计 → 写 `.spec.json` 与 `.allow.json`（给 `second_verify.py --allow` 的落点声明，
闭区间 `[[0x604B9C1D,0x604B9C21,...], [0x6066159E,0x606615CE,...]]`）。

校验器的独立性：金标常量**另抄一份**（不 import 生成器），并额外把镜像里的桩字节用 `.byte` 重建后交给
`mn10300-elf-objdump` 反汇编、逐条比对助记符/操作数/分支目标（不是反汇编"我自己写的汇编源码"）。

**回滚**：底座就是 `build/RELEASE_v1.BIN`（sha256 `0b08a232cee544c5724e8ed661fcad97d75d1e9f9886229c30ea01d2280cafad`），
重新从它生成即可得到干净包。只想撤掉本补丁、保留别的改动时：把 `0x604B9C1D` 的 5 字节写回
`f1 ed f0 41 a0`（`0x604B9C22` 的 `0x02` 本来就没动），`0x6066159E` 的 49 B 留着也无害（原厂 FF 口袋 + 无引用）。

## 6. 证据等级

| 结论 | 等级 | 依据 |
|---|---|---|
| G8 结构、钩子/桩机器码、差异面、死字节安全、桩位合法性、不动清单 | **静态·核实** | 反汇编 + 逐字节比对（`verify_preview_permode.py` 69 项）+ `second_verify --allow` PASS |
| `k = u8[ctx+8] & 7` ↔ V/N/M/P | **推断 + 与成片共用同一约定** | SU 桩 `0x605DECD4` 同款语义（`and 7`/`add -1`/`cmp 3`/`asl2`/`ptrtab[k-1]`）；hw-calibration 075–079 证明模式号 1..4 = V/N/M/P 且 stock 对 M 单独用 +0x400 的表；`preview-tone-dispatch.md` §3.3 的 d0↔档位仍未证，本桩绕开 d0 |
| 预览四档观感变好 | **待真机** | 需实拍四档对比 |
| 成片是否因 `record+8` 跟着变 | **未证** | 见 §4：`0x604B9EBF` 有"读 +8 表指针"的写法，但没闭合到同一个记录 |
