# HSL-A′ 方案：直接给 publisher A 塞 HSL

> 2026-11-25，用户决定：**先做 A′，A′ 不行再全力 B**。本文是 A′ v2 的设计与任务分解，不写卡、不刷机。
> 证据等级：静态反汇编（stock 0x604B974D..97AC）、真机（HSLGATE2 计数器）、推理（uploader 门）。
>
> **2026-11-25 晚 t154/t156 定论（A′ v2 必须按此改）：**
> - A4 已定：mask≠0 时 consumer **确实写** `dst+0x3F8=mask`（0x7DF→`df 07 00 00`），写者 `0x6047913A` 第 73 次迭代；mask=0 才写 0。页头 PH/PL 由开头无条件拷贝落下，PH 只门控后续段。
> - t156 已定：`ds` 必须用 **REAL 0x605F5A64**，不是 FLAT 0x605F0798；FLAT 80% 是 0x3F00，会把效果压没。REAL 的 `+0xBD0=0` 只是默认 mask，A′ 必须显式传 0x7DF。
> - 因此 A′ 的 mask/页风险已关闭一半；剩下的关键未知是 REAL 记录是否非空、bit16、`out+0x41C/ctx+0x64` 门。

## 1. 为什么是 A′

- 标准档没有 look 对象：`ctx+0x3C0=0`，H1 每帧执行但 `C=ctx+0x0C` 恒 0。
- 但 publisher A `0x604B922D` 是叶子函数，可以直接调用：
  - `a0=ds`（REAL 表 0x605F5A64；t156 已证 FLAT 0x605F0798 不是标准档源，且 80% 被压成 0x3F00）
  - `a1=out=*(ctx+0x0C)`
  - `d0=mask=0x7DF`
- 它写 HSL 记录、mask、bank，不依赖 look 对象本身。
- A′ 不造对象、不碰 refcount，爆炸半径小；代价是要补 bit16 和 uploader 门。

## 2. stock 控制流（已反汇编）

```
0x604B974D  mov a0,a2
0x604B974E  mov (4,a2),a3        ; a3 = ctx
0x604B9751  mov 0x3c0,a1
0x604B9754  add a3,a1            ; a1 = ctx+0x3C0
0x604B9756  mov (a1),d0          ; O
0x604B9759  beq 0x604B9786       ; O==0 -> 标准空上下文
0x604B9774  mov (12,a2),a1       ; out
0x604B9777  call 0x604B922D      ; publisher A
...
0x604B9786  mov 0xc,d2
0x604B9788  add a3,d2
0x604B978A  mov d2,a0
0x604B978C  movhu (a0),d0        ; C = ctx+0x0C
0x604B978E  cmp 0xf00d,d0
0x604B9794  bne 0x604B97AC
```

A′ 钩在 `0x604B9786`，6 B：`8A 0C F1 5E F1 E8`。

## 3. A′ v2 桩（定稿草案）

入口：`0x604B9786`，`a2` = 标准记录，`a3=*(a2+4)=ctx`。
桩放 `0x605F2600`（seg3，已过 check_stub_region）。

```asm
add -0x20,sp
mov d2,(0,sp)
mov d3,(4,sp)
mov a2,(8,sp)
mov a3,(12,sp)
mov a1,(16,sp)

mov (12,a2),a1        ; out
mov 0x605F5A64,a0     ; ds REAL 表（t156）
mov 0x7df,d0          ; mask
call 0x604B922D,[d2,d3,a2,a3],0x50

; publisher A 自己不置 bit16；这里补
mov (12,a2),a1
mov (8,a1),d0
or 0x10000,d0
mov d0,(8,a1)

; 探针写入模板 0x605F2AB0
mov 0x605F2AB0,a0
mov (12,a2),a1
mov (8,a1),d0
mov d0,(8,a0)         ; out+8
mov (0x41c,a1),d0
mov d0,(12,a0)        ; out+41C
mov (0x64,a3),d0
mov d0,(16,a0)        ; ctx+64
movhu (52,a0),d0
add 1,d0
movhu d0,(52,a0)      ; count

; 恢复寄存器；a3 必须先恢复，a0 最后算 ctx+0xC
mov (8,sp),a2
mov (0,sp),d2
mov (4,sp),d3
mov (12,sp),a3
mov a3,a0
add 0xc,a0
add 0x20,sp
jmp 0x604B978C
```

注意：

- 不能把 `(12,sp)` 的旧 a3 直接当 `a0` 返回；必须在恢复 a3 后算 `a3+0xC`。
- 不能再用保存的 a0 覆盖 `ctx+0xC`。
- `call 0x604B922D` 必须按 PC 相对回填位移，不能把绝对地址塞进 `call` 字段。
- 桩尾跳 `0x604B978C`，不是 `0x604B9786`。

## 4. 关键未知

1. `out=*(ctx+0x0C)` 是否总是有效；标准档 C 恒 0，但 out 指针可能仍有效。
2. `out+0x41C` 是否为 0；uploader 真门要求非 0。
3. `ctx+0x64 & 1` 是否已置位；若否，A′ 还要补。
4. 直接 `or 0x10000` 到 `out+8` 是否安全；bit16 写者 `0x604B9F6F` 可能还做别的事。
5. publisher A 的 `ds` 用 REAL 表 0x605F5A64（t156 已证）；仍要确认 REAL 的 12 区记录非空，且 `+0xBD0=0` 只是默认 mask，A′ 必须显式传 mask 0x7DF，不能靠表内默认。
6. 调用 publisher A 后，标准链后半段是否会把记录覆盖/清掉。

## 5. 分阶段

### A0 — 静态/模型（离线）

- 写 `build/HSL_A.model.json`：预测 publisher A 命中、mask 非 0、bit16 置位、uploader 门过、画面局部变化；falsifier 逐条。
- 构建脚本从 stock + P0S0B 骨架重建，只加 6 B 钩 + 桩 + 96 B 模板。
- `libsim` 合成 `a2/a3/out`，验证：publisher A 被调用、bit16 写入、恢复 a0、返回 0x604B978C。
- 不写卡。

### A1 — 只读/最小真机

- 先跑 A′ 包，两 shots；看 EXIF 计数、out+8、out+41C、ctx+64。
- 若 publisher A 命中但 uploader 门不过：补 bit16/ctx+64 后再试。
- 若 publisher A 不命中：查 A′ 钩/桩/返回。

### A2 — HSL 使能

- 确认 mask/bit16/uploader 后，看画面是否出现局部 HSL 效果。
- 若记录/mask 都到但画面不变：转 B 或判定 ISP 不消费。

## 6. 决策门

A′ 成功（进入 A2）必须同时满足：

- [ ] publisher A 命中（count>0）；
- [ ] `out+0x3C4` mask 非 0（`dst+0x3F8` 是页落点，不是 mask）；
- [ ] `out+8` bit16 置位；
- [ ] uploader 门 `out+0x41C != 0` 且（bit16 或 ctx+64&1）；
- [ ] 画面出现可测局部变化。

前 4 条过、第 5 条不过：A′ 失败，转 B。
前 4 条不过：先修 A′，不转 B。

## 7. 风险与恢复

- A′ 不造对象、不碰 refcount，风险低于 B；但仍可能写坏 out/ctx 导致重启。
- 恢复：P0S0B / 原厂 E1200001；卡上保留原厂。
- 一包一改；先模拟器，再真机；不写卡直到 A0 过。

## 8. 并行任务

- **A-build**：builder2 建 A′ v2 包，模拟器-only，过静态门/ libsim。
- **B0-recon**：resolver 抓 ART/Color Creator 的真实 `ctx+0x3C0` 对象，画 0x84 B 布局；为 A′ 失败后的 B 做准备。
- **QA**：审计 A′ 桩的栈/返回/bit16/uploader 逻辑，以及 B0 对象布局证据。

## 9. 非目标

- 不先做 B 对象构建；B 只做侦察。
- 不写卡/不刷机直到 A0 过。
- 不再做 H1/K/T 边角探针。
