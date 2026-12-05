# HSL A-direct baseline 审计（t253）

- 审计对象：`build/HSL_BASE_A.BIN`（sha256 `98f5a4c579dbb3553562c60885721ed41e8f4d9791233b9ffc20bc4d837629f8`）、`docs/color/HSL-BASE-A.md`、`tools/build_hsl_base_a.py`、`.tmp/t252/sim_base_a.py`
- 方式：只读审计 + libsim 复跑；**未构建、未写卡、未刷机**
- 结论：**FAIL（needs_revision）**
  - H1 8 B 钩、返回点、四条 stock 重放、A 调用 ABI、栈平衡、门禁字节本身都成立。
  - 但 `out≥0x1460` 没有运行时守卫；`0x605F5A64` 真实表在镜像里前 `0x150` 全 0，t252 的 23/23 用合成表填充，不能证明真实 baseline 会发布有效记录；硬编码 `0x07DF` 也不是 stock 在 `0x604B9777` 的“同掩码”（REAL 表 `+0xBD0=0`）。这三点足以阻止上卡。

## 1. H1 钩与 ABI

### 1.1 8 B 窗口

`0x604B9786` stock 8 B：

```
604B9786  8a 0c        mov 0xc,d2
604B9788  f1 5e        add a3,d2
604B978A  f1 e8        mov d2,a0
604B978C  f0 60        movhu (a0),d0
604B978E  fc c8 0d f0 00 00  cmp 0xf00d,d0   ; 不替换
```

包内：

```
604B9786  dc 7a 8e 13 00  jmp 0x605F2600
604B978B  cb cb cb        nop ×3
```

- 8 B 窗口只覆盖这四条 stock 指令，**没有覆盖** `0x604B978E` 的 `cmp 0xf00d,d0`。
- 桩尾 `0x605F2633..263A` 逐字节重放 `8a0c f15e f1e8 f060`，`0x605F263B` `dc 53 71 ec ff` 跳回 `0x604B978E`；反汇编复核一致。
- 桩长度 0x3D（61 B），未越过 `0x605F2A00`；`check_stub_region` 报 `STUB_OK`。

### 1.2 A 调用

桩在 `0x605F2621`：

```
dd 0c 6c ec ff f0 50   call 0x604B922D,[d2,d3,a2,a3],0x50
```

- `a0=0x605F5A64`、`a1=*(P+0xC)=out`、`d0=0x07DF`。
- call frame `[d2,d3,a2,a3]` 声明保存/恢复这四个寄存器；`0x604B922D` 最后用 `retf [d2,d3,a2,a3],0x50`，语义对。
- 桩自己保存 `a0/a1/d0/d1` 到 `(4/8/12/16,SP)`，`add -0x1C,SP` / `add 0x1C,SP` 平衡；libsim 在恢复点读到 `SP=0x61E08000`、`d2=L+0xC`。
- 桩不写 `out+0x2A4`、不写 mask、不写十指针；A 的 `0x604B934F` 写 `out+0x3C4`，`0x604B9371..93D1` 写十指针，`0x604B928D..92FB` 写记录块——**写者全在 A 内**，与报告一致。

**ABI 结论：通过**（`d3/a2/a3` 的恢复只有 call frame 语义与 `d2` 实测，未逐项断言；见 F6）。

## 2. out/表/uploader

### 2.1 out 没有 ≥0x1460 守卫（blocker）

桩只做：

```
mov (12,a2),a1
cmp 0,a1
beq Lskip
```

它检查 `out != NULL`，**没有检查 `out` 是否 ≥0x1460**。A 会写：

- `out+0x2A4..0x3F4`（12×28 记录，336 B）
- `out+0x3C4`（mask）
- `out+0x1434..0x1458`（十指针）

即至少需要 `out+0x1460`。t252 文档 §3 自认“`out≥0x1460` 只是设计前提，桩里不做运行时校验”。fallback 是 `*(L+0x3C0)==0` 的帧，stock 在这条路上**本来不调用 A**，因此没有“stock 也这么写”的同等前提；首张/非 HSL 帧的 `out` 是否已初始化、是否够长，未证。libsim 的 `out` 是 0x2000 的合成区，不能证明真机首帧。

**Falsifier**：把 `out` 指向 0x100 B 的可写区，A 会在 `out+0x2A4` 之后越界；或让 `out` 指向未初始化的帧缓冲，观察是否崩溃/污染。当前包没有守卫，所以这条是 blocker。

### 2.2 真实表在镜像里是零（blocker）

`0x605F5A64` 是 REAL 表基址；`build/HSL_BASE_A.BIN` 中：

```
0x605F5A64 + 0x000..0x14F = 全 0
0x605F5A64 + 0xBD0 = 00 00 00 00
```

t252 的 libsim 用 `TBL = 0x11+i` 合成表（`sim_base_a.py:44`），并断言 `records_nonzero`、`records_from_table`、换表差分。这证明 **A 会读我们给的表**，但不证明 **真实表 baseline** 会发布非零记录。

我用同样的 A 调用、把表换成实际的全 0 表复跑（只写 `.tmp/t252/sim_audit_zero_table.json`，不改包）：

- `status=breakpoint`、无 fault；
- `out+0x3C4=0x07DF`（mask 仍写）；
- 记录块首 28 B 全 0；`out+0x3C0` 是 `53 54 55 56`，`df 07` 实际在 `out+0x3C4`，不是报告写的 `out+0x3C0`；
- 记录块“非零”只是因为 `out+0x3C4` 的 mask 落在 336 B 窗口内，不是表记录。

因此“A 把记录发布出去”在真实镜像上**没有成立**；t252 文档 §3 的偏差③“真机由 stock 先构建”是未证前提。必须在构建前证明表已被 stock 构建，或在桩里检测/构建，或换用已初始化的表；否则 baseline 只是写 zeros。

### 2.3 mask 0x07DF 不是 stock 同掩码（high）

REAL 表 `+0xBD0=0x0000`；FLAT 表 `+0xBD0=0x07DF`。stock 非 fallback 在 `0x604B9777` 的 `d0` 来自 `movhu (3024,a1)`，即 `ds+0xBD0`；用 REAL 表时它会传 `0`，不是 `0x07DF`。t252 文档 §1 写“帧/掩码与 stock 在 0x604B9777 的调用完全一致”不成立：这是**主动注入 0x7DF**，不是 stock 同值。

注入本身可以是有意设计（否则 REAL 表默认 mask=0 不生效），但报告必须改写成“注入”，并说明它会让 `out+0x3C4=0x7DF`；不能拿“stock 同掩码”作为证据。

### 2.4 uploader 的 ds+0xC10

`0x605F6674 = ds+0xC10` 比表尾 `0x605F6638` 多 `0x3C`。t252 文档 §3 已记录“先接受并记录”，但没有证明该地址属于同一表/安全可读，也没有在桩里防护。审计结论：**已记录，但未证安全**；不是当前最大 blocker（A 本身不读它），但上卡前应确认 uploader 的读取范围。

## 3. 是否真的不写 out+0x2A4/mask/十指针

反汇编与字节检查：

- 桩 `0x605F2600..263B` 没有 `mov` 到 `out+0x2A4`、`out+0x3C4`、`out+0x1434..`；只有 A 的调用。
- A 的写点：
  - `0x604B934F mov d0,(964,a0)` → `out+0x3C4`；
  - `0x604B9371..93D1` → `out+0x1434..0x1458`；
  - `0x604B928D..92FB` → 记录块。
- 桩不申请数据区；`second_verify` 4 段/70 B，tone 槽无改动。

**结论：通过**。唯一要修的是 §2.2 的“真实表零记录”和 §2.1 的 out 守卫；不是桩偷偷写。

## 4. 每帧直调 / 重复触发

钩子在 `*(L+0x3C0)==0` 的 fallback 分支，每个这样的帧都会调用 A；没有一次性 arm、没有 mode/JPEG 门、没有 out 初始化门。A 的写是“每帧重写同一组记录/指针/mask”：

- 对同一 `out` 重复调用可能是幂等的，但 t252 只测单次；没有两帧/多次调用数据。
- 对非 HSL/首张帧，A 也会执行；如果 `out` 未初始化，见 §2.1。
- 若同一帧 stock 自己还会走非 fallback 的 A 调用，不会发生：fallback 与 `L!=0` 互斥；但“每帧都调”本身没有经过 mode 门。

**建议**：至少加“out 已初始化/长度足够”的运行时门；若要避免每帧重复，先做一个明确的 arm 条件（例如首次标准 JPEG、表已构建）；当前没有，不能宣称“只调一次”。

## 5. libsim 23/23 的边界

我复跑 `python .tmp/t252/sim_base_a.py`：**23/23，exit 0**。断言覆盖：

- A 进入一次，`a0=0x605F5A64`、`a1=0x61E05000`、`d0=0x07DF`；
- 恢复点 `0x604B978E`、`SP` 复原、`d2=L+0xC`；
- `out+0x3C4=0x07DF`；
- 十指针非零；
- 记录 336 B 非零、全部字节属于合成表集合、换表即变；
- `P=0`/`out=0` 两例不调用 A、无 fault、到恢复点。

不足：

1. **合成表不是真实表**：真实表全 0；零表复跑记录首 28 B 全 0（§2.2）。
2. **十指针只断言 `0x60000000..0x62000000`**，报告却说“都落在表区间”；应直接断言 `0x605F5A64..0x605F6638`。
3. **没有 `out<0x1460`、未初始化 out、首帧、重复帧**用例。
4. **没有断言 `d3/a2/a3` 恢复**；只有 `d2` 和 `SP`。call frame 语义上应恢复，但未实测。
5. **没有 `d0=0x07DF` 与 stock `ds+0xBD0` 的对照**；它只证明 A 接受这个入参。
6. **没有测试 uploader 的 `ds+0xC10`**；只记录。
7. 每个 case 是独立 `subprocess` 调 `em10_run.py`；对“单次 A 调用”足够，但不能证明多帧连续行为。

## 6. boot/首张崩溃风险

- **out 越界**：无长度门；fallback 帧的 out 可能不是 HSL 帧的 0x1460 缓冲；A 写十指针时越界可 fault/污染。**blocker**。
- **表零**：不会 fault，但发布 zero records，标准 JPEG 无法得到 HSL 记录；**功能 blocker**。
- **首帧表未构建**：t252 说 stock 先构建；未证。若 fallback 首帧早于构建，A 发布 zeros。
- **P 非空但无效**：stock 在 `0x604B974E` 已解引用 `P+4`、`L+0x3C0`；若 P 无效，stock 先崩，不是本钩新增；但桩额外读 `P+0xC`，风险同级。
- **A 目标/字节**：`0x604B922D`、call 字节与 stock 一致；无新增目标错误。

## 7. 结论与修复项

**FAIL（needs_revision）**。可保留的结构：8 B 钩、四条重放、返回点、A 调用 ABI、栈平衡、不写 out/十指针的边界。必须修：

1. **out 守卫**：在调 A 前检查 `out` 非空、4 B 对齐、`out+0x1460` 落在已知 frame buffer（或拿到帧长度）；不满足则跳过并记录。当前只有非空检查。
2. **真实表初始化**：证明 stock 在 fallback 前已构建 `0x605F5A64` 的 12 条记录；否则桩不能把该表当“真实表”，需换已初始化表或在桩内构建。零表复跑已显示记录首 28 B 全 0。
3. **mask 口径**：把 `0x07DF` 标成“主动注入”，删除“与 stock 同掩码”；若要 stock 等价，应传 `ds+0xBD0`（REAL=0）或换 FLAT 表，并重新评估效果。
4. **每帧/一次性**：明确是否每帧都要 A；若否，加 arm/mode 门；若是，补两帧测试，证明重复写不破坏。
5. **uploader 越界**：确认 `ds+0xC10` 的映射/语义，或加范围防护；不能只“记录”。
6. **libsim 补强**：真实零表/非零表、`out` 小缓冲、首帧、两帧、`d3/a2/a3` 恢复、十指针精确表区间；报告 §2 的 `out+0x3C0` 应为 `out+0x3C4`。

## 8. 复现

```bash
sha256sum build/HSL_BASE_A.BIN
python .tmp/t252/sim_base_a.py          # 23/23
# 真实零表复跑（本次审计新增，写 .tmp/t252/sim_audit_zero_table.json）：
python - <<'PY'
import sys; sys.path.insert(0,'.tmp/t252'); import sim_base_a as S
js=S.run('audit_zero_table',[S.RESUME],S.common_pokes(table=bytes(0x150)))
rec=S.mem(js,S.OUT+0x2A4,0x150)
print(js['status'], rec[:28].hex(' '), S.u16(js,S.OUT+0x3C4))
PY
```

未构建、未写卡、未刷机；以上为只读静态、libsim 与文档复核。
