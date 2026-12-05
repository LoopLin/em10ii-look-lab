# 标准 V/N/P 路径 `0x604B97EB` 注入候选审计

- 任务：t265（qa），只读审计；**不构建、不写卡、不刷机**。
- 对象：`0x604B97EB` 注入候选（S0I 唯一落点）。
- 证据标签：静态已证 / 静态推断 / 未证。结论：**FAIL**。

## 0. 结论

**0x604B97EB 不能作为标准 V/N/P 路径的 S0I 唯一落点。**

1. `0x604B97EB` 的入口唯一性成立：全镜像 29 个 code 段、3,567,466 条指令中，只有 `0x604B97B5 c8 36 beq 0x604B97EB` 进入；`0x604B97E9 ca 0c bra 0x604B97F5` 明确绕过；没有其它 `beq/bne/bra/jmp/call` 目标，也没有落到 `0x97F0..0x97F4` 的入口。**（静态已证）**
2. 但**标准 V/N/P 到不了 `0x604B97EB`**：标准四档构造器 `0x604833C0` 的 `0x604835D7` 写 `u16[ctx+0x0C]=0xF00D`，且标准档 `ctx+0x3C0=0`；H1 在 `0x604B978E cmp 0xf00d,d0` 后 `beq` 到 `0x604B9796` 的 close 支，**不进入 `0x604B97AC`**，更不会到 `0x604B97EB`。**（静态已证）**
3. `0x604B97EB` 是 **`ctx+0x0C != 0xF00D` 且 `ctx+0x3C0==0` 且 `(P+0x38 & 0x64202E)==0`** 的“无 B”支；它不是 V/N/P 的标准支。把它当标准路径落点，注入代码不会在 V/N/P 帧执行。**（静态已证）**
4. `0x604B97EB` 本身**不写 mask `out+0x3C4`**，只清 `ctx+0x64` bit2。288 B 表的消费者 `0x6047911E` 先检查 `out+0x3C4 != 0`；mask 为 0 时不会把 `out+0x2A4..0x3C3` 拷到 `dst+0x2D8..`。因此只写表、不写 mask，表不会被消费。**（静态已证）**
5. 5 B 覆盖在“无其它入口”的前提下**结构上可行**，但候选引用的字节串少写了一个 `FF`（实际 stock 是 10 B，不是 9 B）；桩必须重放完整 10 B、保持 SP、并把 `d0` 恢复成 stock 的清 bit2 结果。当前描述不足以证明 ABI 等价。**（静态已证 + 未证）**

因此：**FAIL**。替代落点应选标准支本身（`0x604B9796` 的 close 支，或族 0 的 `0x604AB437`/`0x604AB4AE`），而不是 `0x604B97EB`；替代落点仍需单独审计。

## 1. `0x604B97EB` 入口唯一性

全 code 段扫描（`docs/map/segments.json` 的 29 个 `kind=code` 段，9,595,392 B，3,567,466 条指令）只得到 1 条目标：

```text
604B97B5  C8 36  beq (0x604B97EB,PC)
```

同一扫描对 `0x604B97EB..0x604B97F4` 的所有直接分支目标也只命中这一条。`0x604B97E9 CA 0C` 是 `bra 0x604B97F5`，因此：

- `0x604B97E4` 的 `call 0x604B93D8` 返回点是 `0x604B97E9`，随后 bra，**不落到 `0x97EB`**；
- `0x97E9` 本身只有 2 B，5 B 覆盖会破坏 `0x97EB`（t263 C4 已判不可行）；
- `0x97EB` 之前没有 fallthrough。

**结论：唯一入口成立。** 这是本候选唯一成立的硬条件。

## 2. 标准 V/N/P 是否走 `0x604B97EB`

### 2.1 标准档的静态边界

- 标准四档构造器 `0x604833C0` 的 `0x604835D7` 写 `u16[ctx+0x0C]=0xF00D`（`docs/map/art-hsl.md` §4 表：`0x604833C0` 支 `0x6048359E`，dest 1116 B，`+0x10=0`，`+0x0C=0xF00D`，默认 key=2 Natural）。
- 标准档 `ctx+0x3C0=0`（`docs/color/HSL-A-PLAN.md`：标准档没有 look 对象）。
- H1 实际字节：`0x604B978E FC C8 0D F0 00 00 cmp 0xf00d,d0`；`0x604B9794 C9 18 bne 0x604B97AC`；相等时 `0x604B9796 98` / `0x604B9797 CD A1 FF 00 00 call 0x604B9738`，进入关闭支。

因此标准 V/N/P 的路径是：

```text
0x604B974D H1
  ctx+0x3C0 == 0
  -> 0x604B9786
  u16[ctx+0x0C] == 0xF00D
  -> 0x604B9796 close 0x604B9738
  -> 0x604B979C..0x604B97AA
  -> 0x604B97F5 ret
```

**没有 `0x604B97AC`，没有 `0x604B97B5`，没有 `0x604B97EB`。** 这是标准路径的静态边界；要让它到 `0x97EB`，必须先有代码把 `ctx+0x0C` 从 `0xF00D` 改掉，标准路径里没有这样的写者。

### 2.2 `0x604B97EB` 实际属于哪条支

`0x604B97EB` 的前置是：

```text
0x604B978E cmp 0xf00d
0x604B9794 bne 0x604B97AC     ; mode != 0xF00D
0x604B97AC mov (56,a2),d0     ; P+0x38
0x604B97AF btst 0x64202E,d0
0x604B97B5 beq 0x604B97EB     ; 位全 0 -> 无 B 支
0x604B97B7..0x604B97E4        ; 有位 -> 一致性比对 + publisher B
0x604B97E9 bra 0x604B97F5
0x604B97EB add 0x64,a2 ...    ; 清 ctx+0x64 bit2
```

所以它是 **`mode != 0xF00D` 的“B 不执行”支**。V/N/P 是 `mode == 0xF00D`，不属于这里。t263 的“B 是 ART 路径”也只说明 B 的调用点；不能反推 `0x97EB` 是标准路径。**（静态已证）**

### 2.3 ART 是否一定不走

不能写成“ART 一定不走”。ART 走 B 的条件是 `(P+0x38 & 0x64202E) != 0`；t263 证明 B 的 mask 来自 `ds+0xBD0` 且 ART 的该 mask 非零，但 **`P+0x38` 与 `ds+0xBD0` 不是同一个字**，现有文档没有给出 ART 各帧 `P+0x38` 的运行期值。若某 ART 帧的这 8 位为 0，它同样会落到 `0x97EB`。因此：

- “标准 V/N/P 不走 0x97EB”是**静态已证**；
- “ART 一定不走 0x97EB”是**未证**，只能写“ART 的 B 支不走；无 B 位时仍可能走”。

## 3. 5 B 覆盖与 ABI

### 3.1 字节事实

`0x604B97EB` 的真实 stock 序列是 **10 B**：

```text
604B97EB  22 64                 add 0x64,a2
604B97ED  72                    mov (a2),d0
604B97EE  FC E0 FB FF FF FF     and 0xfffffffb,d0
604B97F4  62                    mov d0,(a2)
604B97F5  DF B0 10              ret [d2,a2,a3],0x10
```

任务文字里的 `22 64 72 fc e0 fb ff ff 62` 只有 **9 B**，少了 `and` 的最后一个 `FF`；若按 9 B 理解，会漏掉 `mov d0,(a2)` 的 `62`，不能等价重放。

### 3.2 5 B 钩的覆盖

5 B 钩覆盖 `0x604B97EB..0x604B97EF`：`22 64 72 FC E0`，在 `and` 中间（`0x97EE`）切断。由于：

- 唯一入口是 `0x604B97B5 beq`；
- `0x604B97E9` 是 `bra`，不会 fallthrough；
- 全镜像没有目标落在 `0x97F0..0x97F4` 的直接分支；

所以 **5 B 钩在“桩不返回 0x97F0”的前提下结构安全**。但桩必须把 `0x97EB..0x97F4` 的 10 B 语义完整重放，不能只写表；否则会丢掉 `ctx+0x64` bit2 清除。

### 3.3 寄存器/SP/返回值

- `0x604B97F5 ret [d2,a2,a3],0x10` 会从 H1 的栈帧恢复 `d2/a2/a3` 并弹 0x10。桩是 `jmp` 进入（不是 `call`），**不得改变 SP**；若桩内部 `call` 复制例程，必须在返回前完全恢复 SP。
- `d2/a2/a3` 由 `ret` 恢复，桩可临时使用，但 `a2` 在 stock 中先 `add 0x64`；桩若用 `a2` 取 `out`，要先保存 `ctx` 或先读 `*(a2+0xC)`。
- **返回值 `d0`**：stock 在 `0x97F4` 后 `d0 = u32[ctx+0x64] & ~4`。桩做 288 B 拷贝会覆盖 `d0`，必须在 `ret` 前恢复成这个值。候选描述没有写这一点。
- `a0/a1/d1` 是调用者保存；桩可改，但若调用者后续依赖，需按 H1 调用约定确认。当前未证。
- **表源**：候选只说“写 288 B 表到 out+0x2A4”，没有给出源地址、数据岛/allow、零区检查；无法判断是否可构建。**（未证）**

## 4. `out`、mask 与 consumer

### 4.1 `out` 是同一个块

H1 在 `0x604B9774 F8 26 0C mov (12,a2),a1` 取 `out = *(ctx+0xC)`（`a2=ctx`）。消费者调用点：

```text
60478A5E  F8 27 0C        mov (12,a3),a1     ; a1 = *(ctx+0xC) = out
60478A61  FC DC 00 18 00 9E mov 0x9e001800,a0 ; ISP dst
60478A67  CD 3B 06 F0 18  call 0x604790A2,...,0x18
```

`0x604790A2` 内 `mov a1,d1` / `mov a0,d3`，把 `a1+0x2A4..0x3C3` 拷到 `a0+0x2D8..`；`0x6047911E` 读 `a1+0x3C4` 作为门。因此 **`out` 与 consumer 的源块相同**（同一 `*(ctx+0xC)`）。**（静态已证）**

### 4.2 不写 mask，consumer 不读表

`0x6047911E`：

```text
6047911E  mov 0x3c4,a1
60479121  add d1,a1
60479123  mov (a1),d0
60479124  cmp 0x0,d0
60479126  beq 0x60479141
60479128..0x6047913F  ; 非 0：拷贝 0x2A4..0x3F8
60479141  mov (a1),d2  ; 为 0：只把 mask 写到 dst+0x3F8
```

所以：

- **mask `out+0x3C4 != 0` 是 288 B 表被复制的必要条件**；
- `0x604B97EB` stock 只清 `ctx+0x64` bit2，**不写 mask**；如果上游没有先写非零 mask，表不会被 consumer 复制；
- `out+8` bit4 不是这条 288 B 拷贝的门（`0x6047911E` 不看 bit4）；bit4/`ctx+0x64` bit2 属于上传器 `0x60479A79` 的另一条 HSL 门。不要混写。
- 标准族 0 的 writer `0x604AB4AE` 确实会写 `out+0x3C4` 低 12 位（`mov d1,(964,a1)`）；但那是另一条路径，不能用来给 `0x97EB` 补 mask，除非同一帧先执行它且值非零。**（静态已证；运行期顺序未证）**

## 5. Findings

| ID | 严重度 | 问题 | 修复/结论 |
|---|---|---|---|
| F1 | **blocker** | 标准 V/N/P 的 `ctx+0x0C=0xF00D`，在 `0x604B9794` 走 close 支，根本不到 `0x604B97AC/0x97EB` | 0x97EB 不能作 V/N/P 的 S0I 唯一落点；改用标准支 `0x604B9796` 或族 0 writer |
| F2 | **high** | `0x97EB` 不写 `out+0x3C4` mask；consumer `0x6047911E` 在 mask=0 时不复制 288 B | 写表的同时必须写非零 mask，或证明同帧上游已写；否则表不消费 |
| F3 | **high** | 候选字节串 9 B，真实 stock 10 B；5 B 钩在 `and` 中间切断 | 明确 5 B 钩 + 桩重放完整 10 B；补 d0 恢复、SP 不变、表源 |
| F4 | medium | “ART 一定不走 0x97EB”未证；`P+0x38` 与 `ds+0xBD0` 不是一个字 | 只能写“ART 的 B 支不走”；补 ART 各帧 `P+0x38` 读数 |
| F5 | medium | 288 B 表源/数据岛/allow 未给；桩写表后是否置 bit15/bit16 未定 | 补源地址、零区/allow、consumer 需求；不要假设写表即生效 |

## 6. 替代落点（需单独审计，不在本任务放行）

1. **标准 close 支 `0x604B9796`**：`98 CD A1 FF 00 00`（5 B，`mov a2,a0; call 0x604B9738`）。这是标准 V/N/P 必经的关闭支，5 B 完整；桩可先写表/写 mask，再重放 close call。需证明 `a2`/`out`/mask 的时序。
2. **族 0 writer `0x604AB437`**：`5C 04 F8 20 04`（5 B，入口）。标准 V/N/P 的参数集 applier；在它之后 `0x604AB4AE` 会写 mask，适合“表 + mask”一体；但它只覆盖带 HSL 记录的参数集，需补 `obj+0x30` 边界。
3. `0x604AB4AE` 本身只有 4 B（`FA 15 C4 03`），不能直接 5 B 钩；`0x604AB4C5` 也是 4 B。若选它，必须用 2 B/4 B 方案或另找 5 B 边界，不能硬套。

## 7. 复现

```bash
cd /g/em10fw
python - <<'PY'
# 唯一入口扫描：29 个 code 段，目标 0x604B97EB..0x604B97F4
import json,sys,re
sys.path.insert(0,'tools'); import mn10300_dis as m
from pathlib import Path
img=Path('analysis/00_0100_40300020.decoded.bin').read_bytes(); B=0x60021020
segs=[s for s in json.load(open('docs/map/segments.json'))['segments'] if s['kind']=='code']
dec=m.Decoder(); hits=[]; total=0
for s in segs:
    lo=int(s['start'],16); hi=int(s['end'],16)
    for pc,nb,raw,mn,ops,rule in dec.disasm(img[lo-B:hi-B],0,hi-lo,lo):
        total+=1
        if mn in ('beq','bne','bcc','bcs','bge','bgt','ble','blt','bhi','bls','bra','bsr','jmp','call','calls') and ops:
            for tok in re.findall(r'0x[0-9a-f]+',ops):
                v=int(tok,16)
                if 0x604B97EB<=v<0x604B97F5:
                    hits.append((pc,mn,v)); break
print(total, len(hits), hits)
PY
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin --base 0x60021020 --off 0x498772 --len 200
```

`0x498772` 对应 `0x604B9792` 附近（`--off` 的 CLI 口径以脚本实际输出为准）；关键字节以本文 §1/§3 的地址直接读取为准。

## 8. 一句话

**0x604B97EB 是唯一入口、结构上可 5 B 挂钩，但它是 `mode != 0xF00D` 的“无 B”支，不是标准 V/N/P；标准在 `0x604B9794` 已走 close。且 `0x97EB` 不写 mask，consumer 不会复制 288 B 表。故 FAIL，不能作为 S0I 唯一落点。**
