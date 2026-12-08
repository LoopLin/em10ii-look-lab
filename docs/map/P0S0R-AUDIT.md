# P0S-0R 半按只读探针 · 独立审计

> 任务：t88（attempt 2 `72903d3c-952a-46f5-8675-b38c2deb64db`）。只审不构建：不写卡、不刷机、不推送、不改 t87 产物。
> 对象：`build/P0S0R.BIN`，sha256 `f7b9ff7bbb0a0d5810e866230d4d28ea3301c2559f3d88ac320769c4995e0a66`，69,599,232 B。
> 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 推理。本文没有真机证据；模拟只证明“按假定输入执行”，不证明真实按键语义。

## 0. 结论

**不可上卡。**

补丁机制本身是干净的：5 B 钩子完整重放、返回点正确、段 1 洞不覆盖函数或 32-bit 引用、APP1 记录避开 k/key、只读边界成立、六门与 libsim 均通过。**但“半按”这个前提不成立**：

- 入口 `0x6018005D` 的 `d0` 不是键码，而是该消息源的**位数/源索引**（ADC 源实测 5、其它源 8）。S1 键码在更内层 `0x601800D4` 才进入 `d0`，t86 模拟为 `0x100`。
- 桩在 `0x6019ACF1..F5` 只判断 `d0 == 5`，**不判断键码、不判断按下/松开、不判断是否 S1**；因此 ADC 源上的任意按键消息（包括 menu/OK 等）都可能先触发读卡并把 latch 置上。
- 一旦这个“第一次 ADC 消息”不是半按，EXIF 仍会写出 `K=05` 的“半按样式”记录；5 张连拍也无法区分“半按时读的”还是“menu 时读的”。

这是设计层面的 high finding，不是构建或门禁能补的。修法只有把触发点/判断条件改到能拿到 S1 键码的位置（`0x601800D4`，或桩内读取并校验键码 `0x100`），并增加“d0=5 但键码=0x89”的碰撞用例。修好前不应申请上卡。

## 1. 方法与独立产物

- 用 `tools/oly_container.py` 独立解码 `build/P0S0R.BIN` 到 `.tmp/t88/dec/00_0100_40300020.decoded.bin`（base `0x60021020`），另解码 stock 对照。
- 反汇编：`tools/mn10300_dis.py`（`Decoder().disasm`）。
- 独立 libsim：把 `.tmp/t87/sim_p0s0r.py` 复制到 `.tmp/t88/`，只改 DEC/OUTDIR/输出路径，**不写 build 下的 sim JSON**；结果 `.tmp/t88/new.sim.json`（6 用例、closed=true、sha 与 BIN 一致）。
- 门禁实跑：`model_gate`、`audit_beta_pack`、`patch_check --run/--reach`、`check_stub_region`、`second_verify`、`verify_caps`（见 §2）。
- 字节级 diff：逐字节比较 package payload 与 stock payload；白名单取自 `build/P0S0R.allow.json`。

## 2. 产物与门禁（独立复跑）

| 项 | 结果 | 证据 |
|---|---|---|
| `model_gate --pkg` / `--model` | `MODEL_OK`，7 预测 / 6 可读出 | rc=0 |
| `audit_beta_pack` | `[OK]`，len 69,599,232，hook=8414，矩阵未动 | rc=0 |
| `patch_check --run` | `[ALL PASS]`（两条插入都解析为 jmp） | rc=0 |
| `--reach 0x6018005D→0x60180062` | `[PASS]` | rc=0，线性路径无分支 |
| `--reach 0x604F8F4E→0x604F8F56` | `[PASS]` | rc=0 |
| `check_stub_region` key 桩 | `STUB_OK`，段 1，余量 189,290 B | rc=0 |
| `check_stub_region` APP1 桩 | `STUB_OK`，段 3，余量 457,616 B | rc=0 |
| `second_verify` | `PASS block=0 warn=0`；41 段/745 B 全在白名单；tone 槽无改动 | rc=0 |
| `verify_caps --pkg p4s0r` | `CAPS_OK 5/5`（stub 2/2、sd_api 6/6、越界 745 B/41 段、布局） | rc=0 |
| 独立 libsim | 6/6 用例、closed=true、sha 一致 | rc=0 |

> 门禁只证明“补丁落在允许范围、可以被工具解析、桩可执行”；它们不证明入口的语义是半按。

## 3. 钩子与重放：机制正确，语义不对

**stock（`analysis/00_0100_40300020.decoded.bin`）**

```
0x6018005D  47 0c        mov a1,(12,SP)
0x6018005F  43 04        mov a0,(4,SP)
0x60180061  08           clr d2
0x60180062               ; 返回点（下一条）
```

**package**

```
0x6018005D  dc 39 ac 01 00   jmp 0x6019AC96   ; DC + disp32，PC 相对
0x60180062                   ; stock 原下一条
```

桩尾 `0x6019ADD1..DA`：

```
mov a1,(12,SP)
mov a0,(4,SP)
clr d2
jmp 0x60180062
```

返回点、SP 恢复、寄存器恢复（d0/d1/d2/d3/a0/a1/a2/a3）都对；`patch_check --reach` 的 PASS 是真实的，不是伪造。`d0/d1` 在重放时没有被桩改变（恢复后重放三条原指令），这一点也没有问题。

**问题在入口参数**。调用者 `0x6017FB62` 在 `0x6017FBD6` 调 `0x6018005D`，传参前：

```
0x6017FBC1  mov (0xA1C17C1C),d0
0x6017FBC7  asl2 d0
0x6017FBC8  mov (d0,a1),d1
0x6017FBCA  movbu (9,a0),d0      ; ← d0 = 键表项偏移 9 的字节（该源的位数）
0x6017FBCD  mov (4,a0),a1        ; ← a1 = 状态字节指针
0x6017FBD0  mov d1,(4,SP)
0x6017FBD2  movbu (12,SP),d1
0x6017FBD5  mov a2,a0
0x6017FBD6  call 0x6018005D,[d2,d3,a2,a3],0x38
```

- `0x6018005D` 入口的 `d0` 是**位数/源索引**：t86 在 om-emu 里实测该入口 `d0=5/8`，其中 ADC 源为 5；这不是 S1 键码。
- 真正的键码在 `0x601800C7` 才进 `d0`（`mov (a0),d0`），随后 `0x601800D4 call 0x60180164` 构造边沿事件。t86 在该点实测 S1=`0x100`、S2=`0x101`、menu=`0x89`。
- 桩在 `0x6019ACF1..F5` 只做 `cmp 0x5,d0`；既没有比较 `0x100`，也没有读 `a0` 里的键码，更没有判断 `d2` 的按下/松开方向。

因此：**`d0 == 5` 只表示“ADC 源有一条按键消息”**，不是“S1 半按”。ADC 源上的 menu/OK 等按键也会以 `d0=5` 进入这个钩子；如果它在 S1 之前发生，桩会先读卡、先置 latch、先写 `K=05` 记录。t86 的 menu 键码 `0x89` 正是同一 ADC 状态字节 `0xA1C18024` 的 bit0，可由同一入口进入。

这一点也被 t87 自己的未证清单承认（`docs/map/P0S0R-BUILD.md:152`：“半按 d0 == 5 的语义……未在真机上确认”），但报告正文 `docs/map/P0S0R-BUILD.md:41,86` 仍按 “S1 = 05” 写记录格式。内部口径不一致，且现有模拟没有覆盖碰撞。

## 4. latch、读卡与第二次半按

桩的顺序（`0x6019ACFA..AD0B`）：

```
0x6019ACFA  movbu (5,a2),d3     ; flags
0x6019ACFD  and 0x1,d3
0x6019AD00  beq 0x6019AD05      ; latch 未置 → 继续
0x6019AD02  jmp 0x6019ADBE      ; 已置 → 跳过读
0x6019AD05  movbu (5,a2),d3
0x6019AD08  or 0x1,d3
0x6019AD0B  movbu d3,(5,a2)     ; ← 先置 latch
0x6019AD0E  mov (4,SP),d0
0x6019AD10  movbu d0,(6,a2)     ; K = 入口 d0（位数，不是键码）
...
0x6019AD39  call 0x6056570C     ; fopen("A".."F:\P4TEST.BIN","rb")
0x6019AD59  call 0x605649BB     ; fread(1,16)
0x6019AD6A  call 0x60564832     ; fclose
```

- **latch 在读卡之前置位**，且失败路径（E=02/03）不会清 bit0。`short_read` 用例的 `flags==1`（latch 仍置）印证了这一点。
- 后果：第一次 ADC 消息若是 menu/OK，或第一次读卡失败（无卡/短读），这次“唯一机会”就被消费；要再试只能重启（`docs/map/P0S0R-BUILD.md:165` 也把“断电重启”写成恢复手段）。
- 第二次半按：`second_press` 的 fileif 增量 0，代码上确实不重复读；但这是 latch 的“一次/BOOT”语义，不是“每次半按一次”的计数。
- APP1 的 flush（`0x605F2547..255B`）只清 `N/SEQ/RINGPTR`，**不清 flags**。所以 latch 不会被下一张照片重置；P0S 不是“每张一次”，而是“每 boot 一次”。
- 记录在每次 APP1 都会重写：`H/K/R/U` 来自持久 flags 与 K/E/R/U，第一次读成功后，后续每张都会写出同样的 `H=1 K=05 E=00 R=16 U=014A`。因此 `docs/map/P0S0R-BUILD.md:155` 说“连拍第 2 张起不再记录”不准确——不再**读卡**，但仍在**写记录**；5 张连拍无法指出哪一张真的读了卡。

“按下/松开是否两次读”：代码只会在第一次 ADC 消息读一次，松开消息被 latch 挡住，所以不会两次读；但这也说明它不是“按下边沿”触发，而是“第一条 ADC 消息”触发。若第一条是松开（例如按下消息丢失/被合并），同样会读。

## 5. 段 1 洞与 APP1 flush

**段 1 洞**：

- `0x6019AC96..0x6019ADDB`（桩 325 B）在 stock 中全为 `00`；桩后 `0x6019ADDB..0x6019AE00` 也全为 `00`。反汇编确认桩尾在 `0x6019ADD6` 起 jmp，止于 `0x6019ADDA`。
- `docs/map/functions-index.json` 在 `0x6019A000..0x6019B000` 无函数起点；镜像中无 32-bit 立即数指向 `0x6019AC96/0x6019ADD6`（0 个）。
- 段 1 `[0x60130000,0x601C9000)` 装载序 1，`check_stub_region` 通过。
- 但桩访问的 `0x605F2A00` 数据在**段 3**（装载序 3）。`check_stub_region` 只验证代码段，不验证数据段。若 UI 键消息在段 3 装载前就到达，`mov (0x605F2A00),d3` 可能读到未装载内容（或总线异常），哨兵检查未必能兜住。正常开机 UI 任务应在段 3 之后，但这是静态推断，未证。列为低风险。

**APP1 flush / EXIF**：

- 记录 96 B 从 `0x61894CA4` 起，到 `0x61894D03`（不含）；UserComment 区 `0x61894C90..0x61894D04` 的 117 B 内。
- k/key 在 `0x61894C90..0x61894C97`，B73 标记在 `0x61894CA0..0x61894CA3`；记录起点 `0x...CA4` 避开两者。
- 写记录后清 `N/SEQ/RINGPTR`，不清 flags；与 §4 的 latch 语义一致。
- 只读边界：桩只调 fopen/fread/fclose，路径仅 `A..F:\P4TEST.BIN`；没有 LOOKS 路径、没有 tone/矩阵/色度写、没有 apply。

## 6. 字节级 diff 与只读边界

逐字节比较 package payload 与 stock payload：

- 总计 **41 段 / 745 B**；全部落在 5 段白名单内（越界 0）。
- 分段：hook_key 5 B、code_key 308 B、hook_app1 7 B、code_app1 308 B、data 117 B。
- `0x605F2600..0x605F2674`（P40b）diff 0；tone `0x605DAF44..0x605DB744` diff 0；matrix `0x605DEEE0..0x605DEF28` diff 0；chroma `0x605DEB44..0x605DEC98` diff 0。
- code_key/code_app1 内没有 tone/matrix/chroma/live table 的 little-endian imm32（0 命中）。
- 只读结论成立：**P0S 没有写 tone/矩阵/色度/LOOKS，也没有写 P40b 区**。

## 7. libsim 的证明边界

独立跑 `.tmp/t88/new.sim.json`：6/6 用例通过，closed=true，bin_sha 与 package 一致；记录与 t87 表一致。但这些用例的输入是**人为指定**的：

- `half_press_ok` 直接以 `d0=5` 调用钩子，等于把“d0=5 就是半按”当前提，未证明真实 S1 会产生这个输入。
- `other_key` 用 `d0=3`（非 ADC 源位数），所以不读卡；但真实 menu 是 **d0=5 + 键码 0x89**，这个碰撞用例没有跑。若补上，按当前桩逻辑会读卡并写 `K=05`。
- `no_card`/`short_read` 证明失败时 latch 仍置、E 正确；也证明失败后不会重试。
- `second_press` 证明第二次不重复读；但记录仍在每次 APP1 重写（见 §4）。

因此 libsim 支持“桩逻辑在假定输入下自洽”，**不支持**“半按上下文读卡安全”这个结论。

## 8. Findings

| # | 严重度 | 问题 | 证据 | 需要的修法 |
|---|---|---|---|---|
| F1 | **high** | `d0==5` 是 ADC 源位数/源索引，不是 S1 键码；桩不校验键码/方向，任意 ADC 消息（menu/OK）可先触发读卡和 latch | caller `0x6017FBCA movbu (9,a0),d0`；t86 入口 d0=5/8、边沿键码 S1=0x100/menu=0x89；桩 `0x6019ACF3 cmp 0x5` | 改钩 `0x601800D4` 或桩内读键码并校验 `0x100`+按下方向；增加 d0=5/键码 0x89 碰撞用例 |
| F2 | medium | latch 在 fileif 之前置位，失败不清；一次失败/一次误触发后只能重启再试 | `0x6019AD05..0B` 先置位；`short_read flags==1`；APP1 只清 N/SEQ/RINGPTR | 明确“每 boot 一次”的证据边界；若需重试，改为成功后才置 latch 或加显式重试门 |
| F3 | medium | 每次 APP1 都重写同一 `H/K/R/U` 记录；“第 2 张起不再记录”不成立，5 张连拍无法定位哪张读了卡 | APP1 `0x605F2547..255B` 只清环不清 flags；记录 H 来自 flags.bit1，K 来自持久字节 | 记录加“本次是否读/读的 shot 序号”，或在 APP1 后清 H/K/E/R/U 并单独保存 |
| F4 | medium | libsim 的 `other_key` 用 d0=3，未覆盖真实 ADC 碰撞（d0=5 + keycode 0x89）；6/6 通过是“假定输入”下的通过 | `.tmp/t88/sim_p0s0r.py` `other_key` d0=3；t86 menu=0x89 | 增加 d0=5、keycode=0x89 的用例；预期当前桩会读卡 |
| F5 | low | 构建报告正文把 K 写成“S1=05”，未证清单又说 d0 语义未确认；口径矛盾 | `docs/map/P0S0R-BUILD.md:41,86,152` | 正文改为“ADC 源位数/未证”，或删除“S1=05”表述 |
| F6 | low | key 桩代码在段 1，数据在段 3；早期键消息可能在段 3 装载前访问数据 | 段表/装载序；`check_stub_region` 只验代码 | 真机确认 UI 消息晚于段 3；或把哨兵/flags 放段 1 洞内 |
| F7 | info | 只读边界、EXIF 避开 k/key、P40b 未动、diff 全在白名单、六门通过 | §2/§5/§6 | 无 |

## 9. 最终裁决

**不可上卡。**

不是因为补丁脏、门禁假、或越界写；这些都对。是因为**探针的触发条件与它要证明的“半按”不是同一个东西**：`d0==5` 是 ADC 源消息的位数，S1 键码 `0x100` 在更内层；menu/OK 同样能以 `d0=5` 进入并先读卡。当前记录把这种情况写成 `K=05` 的“半按样式”，会让真机 5 张测试得出不可解释的结果。

在改到能校验 S1 键码（`0x601800D4` 或桩内读 `0x100`）并补上 ADC 碰撞用例之前，不应申请上卡。修改后应重新跑：六门 + caps + libsim（含 d0=5/keycode=0x89 用例）+ 真机 5 张判据。

## 10. 复现

```bash
python tools/oly_container.py build/P0S0R.BIN --out .tmp/t88/dec --code-base 0x60021020
python tools/model_gate.py --pkg build/P0S0R.BIN
python tools/audit_beta_pack.py build/P0S0R.BIN
python tools/patch_check.py --run build/P0S0R.BIN .tmp/t87/p0s0r_check.json
python tools/patch_check.py --reach 0x6018005D 0x60180062
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x6018005D --need 325
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 358
python tools/second_verify.py build/P0S0R.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0R.allow.json
python tools/verify_caps.py --pkg p4s0r --bin build/P0S0R.BIN
python .tmp/t88/sim_p0s0r.py
```

关键反汇编（stock，base `0x60021020`）：

```
0x6017FBCA  movbu (9,a0),d0     ; 入口 d0 = 表项字节 9（位数）
0x6017FBD6  call 0x6018005D
0x601800C7  mov (a0),d0         ; 键码在此进入 d0
0x601800D4  call 0x60180164     ; 边沿构造（S1=0x100）
0x6019ACF3  cmp 0x5,d0          ; P0S 只判断位数
0x6019AD05  or 0x1,d3           ; 先置 latch
0x6019AD39  call 0x6056570C     ; 然后才 fopen
```

## 11. 证据边界

- 本文的“d0=5 是 ADC 位数、键码在 0x601800D4”来自 stock 反汇编（静态已证）+ t86 om-emu 采样（模拟）；没有真机寄存器证据。
- t86 的 `0x100/0x89` 是 om-emu HLE 注入下的键码，真机矩阵可能不同；但“入口 d0 不是键码”是代码结构决定的，不依赖 HLE。
- 未改动 `build/P0S0R.*`、`docs/map/P0S0R-BUILD.md` 或任何 t87 产物；未写卡、未刷机、未推送。唯一写入是本文。
