# HSL CC / ART 路径交叉审核（t179）

- 任务：t179。只读交叉审核 `docs/color/HSL-CC-PATH.md`（t177）与 `docs/color/HSL-ART-PATH.md`（t178）。
- 证据基准：`analysis/00_0100_40300020.decoded.bin`，BASE `0x60021020`；指令/字节均为本次实读。
- 证据标签：**静态已证** = 指令字节可复核；**静态推断** = 多条静态事实组合、缺运行期取值；**未证** = 必须真机/新探针。
- 约束：未构建、未写卡、未刷机、未改 UI/菜单索引表；只写本文件与 `docs/color/INDEX.md` 一行。

## 0 结论

| 对象 | 结论 | 说明 |
| :-- | :-- | :-- |
| **t177 CC 路径** | **PASS_WITH_FINDINGS** | “CC 不走 selector / publisher A / ISP 页；100 B 系数块只到 preview `0x604AA297` 与记录装配 `0x604B4E29`”成立；但 §0 和 §2 表把 publisher A 的调用者写成了 bit16 写者的四个调用点（F1，medium）。 |
| **t178 ART 路径** | **FAIL（一个 blocking）** | “selector → publisher A → mask → bit16 → consumer/uploader”的静态链成立；但 §0.4/§3 把 P0 的 `D` 说成“selector/H1 入口寄存器 d3”，实际 `D` 是 **dirty word `*(*(ctx+8))`**。用这个错误前提否定 P0 的 `D=W` 证据不成立（F1，blocking）。 |
| **标准 look 对象写 CC 100 B 块** | **不可行（作为标准 HSL 路径）** | `obj+0x1D` 的唯一读者是 CC getter `0x604B4B24`；标准 H1/publisher A/consumer 都不读 `+0x1D`。把 CC 块写进四个标准 look 对象不会让标准档发布 HSL（见 §4）。 |
| **总体** | **FAIL** | 因 t178 的 blocking 结论；t177 的结论可用但需订正引用。 |

## 1 方法

1. 用 `tools.mn10300_dis.Decoder` 对 `functions-index.json` 的每个函数区间逐条解码，收集直接 `call/jmp` 目标（不依赖旧的 `callgraph`，避免把函数指针/间接调用混入）。
2. 对关键函数逐字节解码：selector `0x604B97F8`、publisher A `0x604B922D`、bit16 写者 `0x604B9F6F`、CC getter `0x604B4B24`、preview 调用点 `0x604AA297`、记录装配调用点 `0x604B4E29`。
3. 用 `HSL-B3-P0-DESIGN.md` 的 d3 钩定义与 P0 桩字节核对 `D` 的实际来源（这是本次 blocking 的关键）。
4. 仅复核字节/调用关系；未重跑 libsim、未改任何包。

调用扫描结果（直接 call）：

| 目标 | 直接调用点 | 数量 |
| :-- | :-- | --: |
| selector `0x604B97F8` | `0x604BA869`, `0x604BA8AC` | 2 |
| publisher A `0x604B922D` | `0x604B9777`, `0x604B985B` | 2 |
| bit16 写者 `0x604B9F6F` | `0x604BA4EB`, `0x604BA7EF`, `0x604BA875`, `0x604BABB1` | 4 |
| CC getter `0x604B4B24` | `0x604AA297`, `0x604B4E29` | 2 |
| 记录装配 `0x604B4DCA` | `0x604B4D36` | 1 |

> 方法与 t177 的“call 扫描仅这两处”一致；本次独立得到同样的 2 个 getter 调用点。

## 2 t177（CC）审核

### 2.1 成立的主链

设置字段入口（静态已证）：

```
0x60487157  fa 43 32 16   movbu (5682,a3),d0   ; settings+0x1632 (hue)
0x6048715B  fa 52 32 04   movbu d0,(1074,a2)   ; ctx+0x432
0x6048715F  fa 43 33 16   movbu (5683,a3),d0   ; settings+0x1633 (sat)
0x60487163  fa 52 33 04   movbu d0,(1075,a2)   ; ctx+0x433
```

getter `0x604B4B24`（静态已证）：

```
0x604B4B24  93          mov a0,a3
0x604B4B25  25 c0 03    mov 0x3c0,a1
0x604B4B28  f1 7d       add a3,a1
0x604B4B2A  71          mov (a1),d0     ; O=*(ctx+0x3C0)
0x604B4B2D  a0 00       cmp 0,d0
0x604B4B2F  c8 09       beq 0x604B4B38  ; O=0 → 现场构造
0x604B4B31  f0 01       mov (a1),a0
0x604B4B33  20 1d       add 0x1d,a0     ; 返回 O+0x1D（100 B）
0x604B4B35  df f0 18    ret [d2,d3,a2,a3],0x18
```

- `0x604B4B24` 的直接调用点恰为 `0x604AA297`（preview）与 `0x604B4E29`（记录装配）；扫描无第三处。
- `0x604AA297` 确实在 `0x604AA228` preview 内；`0x604B4E29` 在 `0x604B4DCA` 记录装配内。
- CC 不调用 selector `0x604B97F8`（其两个调用点都在 ART builder `0x604BA83F` 内），也不调用 publisher A `0x604B922D`（其两个调用点是 `0x604B9777` H1 与 `0x604B985B` selector 支）。
- CC 的脏位在 `d2`（`0x60476FD6`/`0x60476FF2` 的掩码），不是页选择的 `d3`；这一点与 t177 §1.2 一致。

### 2.2 F1（medium）：publisher A 调用者写错

t177 `HSL-CC-PATH.md:12` 与 `:115` 说 publisher A 的调用者是：

```
0x604BA7EF, 0x604BA875, 0x604BABB1, 0x604BA4EB
```

这四个地址实际都是 **bit16 写者 `0x604B9F6F`** 的调用点（本次扫描：`0x604BA4EB/7EF/875/ABB1` → `0x604B9F6F`），不是 publisher A 的调用点。publisher A 的真实调用点只有：

```
0x604B9777  cd b6 fa f0 50   call 0x604B922D,[d2,d3,a2,a3],0x50
0x604B985B  cd d2 f9 f0 50   call 0x604B922D,[d2,d3,a2,a3],0x50
```

**影响**：CC“不经过 publisher A”的结论仍然成立（CC 的两个消费者都不调用 `0x604B922D`），但原报告把“静态已证”的调用者表写错，属于证据引用错误；改为上述两个地址即可。不是 blocking，但不能再作为“已证”引用。

### 2.3 其他

- `ctx+0x0C==0x0201` 的写者仍未定位；t177 已标“未证”，本次不追加结论。
- CC 的 100 B 块来源、9 桶表 `0x605FFE28`、四个候选块 `0x605D48F1/4955/49B9/488D` 未发现与本次审核冲突；本次只抽检了 getter 与两个消费者。
- **CC 结论：PASS_WITH_FINDINGS（F1 medium）**。

## 3 t178（ART）审核

### 3.1 成立的静态结构链

- selector `0x604B97F8` 的两个调用点 `0x604BA869`、`0x604BA8AC` 都在 ART builder `0x604BA83F` 内（本次扫描确认）。
- selector 的两条分支都调用 publisher A `0x604B922D`：
  - `0x604B9832 bra 0x604B985B` → `call 0x604B922D,[d2,d3,a2,a3],0x50`
  - FLAT 支 `0x604B9858/5B` 同样调用 publisher A。
- publisher A 的真正调用者只有 `0x604B9777`（H1）与 `0x604B985B`（selector）；没有第三处。
- bit16 写者 `0x604B9F6F` 的四个调用点 `0x604BA4EB/7EF/875/ABB1` 都直接写 `*(*(obj+0x0C)+8) |= 0x10000`：

```
0x604B9F6F  f8 00 0c    mov (12,a0),d0   ; out=*(obj+0x0C)
0x604B9F72  90 08       mov 0x8,a0
0x604B9F74  f1 60       add d0,a0
0x604B9F76  70          mov (a0),d0
0x604B9F77  fc e4 00 00 01 00  or 0x10000,d0
0x604B9F7D  60          mov d0,(a0)
0x604B9F7E  de 00 00    retf
```

- ART builder 的 flag≠0 支 `0x604BA875 call 0x604B9F6F`；flag==0 支 `0x604BA8B8 call 0x604BA4EB`，后者 `0x604BA4EB call 0x604B9F6F`。这条静态链成立。
- refresh host `0x604789CF` 的 bit16 分支、consumer `0x604790A2`、uploader `0x60479960` 的调用关系与 t178 所述一致（本次未逐条重跑，沿用 t120/t143 的静态结论，标“静态推断/沿用”）。

### 3.2 F1（blocking）：P0 的 `D` 不是“selector/H1 入口寄存器 d3”

t178 `HSL-ART-PATH.md:11` / `:95` 写：

> P0 的 `D=W` 记录的是 selector/H1 入口处的寄存器 d3（全批恒 `0x80003061`，一个标志字），不是 dirty 字 `*(*(obj+8))`。

这与 P0 的设计和实际桩字节不一致。`docs/color/HSL-B3-P0-DESIGN.md:55-68` 明确：

```
0x60477F4C  92          mov a0,a2      ; a2 = ctx
0x60477F4D  f8 2e 08    mov (8,a2),a3  ; a3 = *(ctx+8) = slot
0x60477F50  7f          mov (a3),d3    ; d3 = dirty word
...
0x60477F51  f8 03 04    mov (4,a3),d0
```

P0 的 d3 钩桩（本次从 `build/HSL_B3P0.BIN` 解码，`0x605F26C0`）也逐条复刻：

```
0x605F26CB  92          mov a0,a2
0x605F26CC  f8 2e 08    mov (8,a2),a3
0x605F26CF  7f          mov (a3),d3        ; d3 = dirty word
0x605F26D0  fc dc 00 2a 5f 60  mov 0x605f2a00,a0
0x605F26D6  f8 1c 20    mov d3,(32,a0)     ; D = d3
```

因此：

- `D` 是 `*(*(ctx+8))` 的 **dirty word**，不是 selector/H1 入口寄存器里的某个标志字。
- P0 的 `D=0x80003061` 表示该 dirty word 的 bit3/bit16 都为 0；这是**关于页位的一条实测证据**，不能以“D 不是 dirty 字”为由取消。
- t178 的“bit16 在 selector 之后才置”可以是一个**时序解释**，但必须用真实的 dirty word 和帧内顺序重新论证；不能用错误的“D 是入口寄存器”来否定 P0。U1（ART obj 的 out 与帧 obj 的 out 是否同一）与 U2（运行期 consumer/uploader）仍然是未证，需要 P0.1 的 H-D/H-C 计数。
- **结论**：t178 的“结构链存在”可保留；但“P0 的 D=W 不能当页位证据”这一条是 blocking 错误，t178 需改写后才能 PASS。

### 3.3 F2（medium）：“没有缺步”把静态链说成运行期

t178 §0.1/§2.2 说“结构上没有缺步”。按静态字节，selector→publisher A→mask→bit16 的指令链确实存在；但：

- ART builder 的 selector 调用在 `0x604BA869/8AC`，bit16 写在其后的 `0x604BA875/8B8`；
- page dispatch `0x60477F4C` 读 dirty word 与 builder 的先后顺序没有本次实测；
- U1 未证：ART 对象的 out 与 consumer 读的帧对象 out 是否同一；
- U2 未证：运行期 consumer/uploader 是否执行；B77 现象与“执行了”矛盾。

因此“结构上没有缺步”只能写成“静态指令链完整；运行期未证”，不能写成“不会缺步/一定会到达”。这是 medium，和 F1 分开。

### 3.4 其他

- t178 对 selector 的 `obj+0x10`/`+0x1D..+0x80`“selector 不读”的判断与本次反汇编一致；`+0x10` 是标准 look 对象的 ds，不适用于 ART selector。
- t178 的 5 个 ART 对象布局、filter 字、`ctx+0x24A/0x24C/0x0C` 读取点未发现反证；本次只抽检 selector 前 0x70 B 与关键分支，标“未逐条复核”。
- **ART 结论：FAIL（F1 blocking；F2 medium）**。

## 4 标准 look 对象的 `+0x1D` 100 B 块能否写 CC 块

问题：标准 look 对象本来就有 `+0x1D..+0x80` 100 B 块，是否可以把 CC 的 100 B 块写进四个标准 look 对象，使标准档走 CC 的色度？

结论：**不能，作为标准 HSL 路径不成立。**

证据：

1. `obj+0x1D` 的唯一已知读者是 CC getter `0x604B4B24`（`0x604B4B33 add 0x1d,a0`）。它的直接调用点只有 `0x604AA297`（preview）与 `0x604B4E29`（记录装配），二者都在 **CC/preview/记录装配** 路径，不在标准 HSL 页路径。
2. 标准 H1 体在 `0x604B9766/9768` 读的是 `obj+0x10`（ds），`0x604B976A/976D` 再读 ds；publisher A 用的是 ds/mask，不读 `obj+0x1D`。标准 consumer 读 `out+0x3C4`/mask 与页头，不读 `obj+0x1D`。
3. 要让 standard 的 H1 进入 publish 支，还需要 `ctx+0x3C0 != 0` 与 `obj+0x38` bit28；t171 已证明 standard 的 W1 门把 `0xF00D` 排除，对象不会被安装；即使强行写 `+0x1D` 也不会补上 dirty 位。
4. 因此把 CC 块复制到四个标准 look 对象的 `+0x1D`：
   - 对标准 HSL：**没有读者 → 不产生发布**；
   - 对 CC：只有当 `ctx+0x3C0` 指向该对象且 CC getter 被调用时才可能被读到；但 P0 的 CC 场景 `O=0`，CC 走现场构造；强行安装对象是另一条未证路径，且不解决标准页位。
5. 结论：**“写入标准 look 对象”不是可用的标准 HSL 方案**；如果要做 CC 参数注入，应直接以 CC 的 getter/消费者为目标，而不是伪装成标准 look 对象。

## 5 发现汇总

| ID | 报告 | 严重度 | 问题 | 最小修正 |
| :-- | :-- | :-- | :-- | :-- |
| F1 | t178 ART | **blocking** | P0 `D` 被说成 selector/H1 入口寄存器 d3；实际是 dirty word `*(*(ctx+8))`；用错误前提否定 P0 页位证据。 | 改写 §0.4/§3：承认 D 是 dirty word；按 H-D/H-C 重新论证时序/U1；在此之前不能以“D 不是 dirty 字”下结论。 |
| F2 | t178 ART | medium | “结构上没有缺步”把静态指令链写成运行期保证；U1/U2 仍未证。 | 改为“静态链完整；运行期未证”，保留 U1/U2。 |
| F3 | t177 CC | medium | §0/§2 把 publisher A 调用者写成 `0x604BA7EF/875/ABB1/4EB`；这四个是 bit16 写者 `0x604B9F6F` 的调用点。 | 改为 `0x604B9777`、`0x604B985B`。 |
| F4 | t177 CC | info | `0x0201` 写者未定位，报告已标“未证”。 | 无需改；不要写成“已证”。 |
| F5 | t178 ART | info | 五个 ART 对象布局/过滤字未逐条复核，本次只抽检 selector/关键分支。 | 若要完全 PASS，需按 0x70 B 全表复核或明确标“静态推断”。 |

## 6 下一步（只读、最小）

1. **P0.1 H-D**：在 `0x604B9F6F` 返回处或 `0x604BA875` 之后读 `*(out+8) & 0x10018`，确认 ART 是否真的置 bit16；这是“结构链”与“运行期”的桥。
2. **P0.1 H-C**：在 `0x604789CF` 入口读 `d3=*(*(a3+8))`（真 dirty word），并在 `0x604790A2`/`0x60479960` 入口计数；确认 consumer/uploader 是否执行。
3. **U1**：同一会话 dump ART obj `+0x0C` 与帧 obj `+0x0C`，确认是否同一 out。
4. 在这三项之前，`HSL-ART-PATH.md` 不能把“ART HSL 消费者存在”写成已证；只能写“结构静态链存在，运行期未证”。

## 7 复现

```bash
# 1) 关键调用点（本次独立扫描）
python - <<'PY'
# 见本次审计脚本：按 functions-index 逐函数解码，收集 call/jmp 目标
# 目标：0x604B922D,0x604B97F8,0x604B9F6F,0x604B4B24
PY

# 2) P0 d3 桩
python - <<'PY'
from tools.mn10300_dis import Decoder
# 解码 .tmp/hsl_b3p0/HSL_B3P0.decoded.bin 的 0x605F26C0
PY
```

本次没有修改 `HSL-CC-PATH.md` / `HSL-ART-PATH.md`；只新增本文件并在 `INDEX.md` 加一行。
