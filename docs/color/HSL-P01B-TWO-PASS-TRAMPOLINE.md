# P0.1B：同一进程内连续两次 H-S（真 miss→hit，trampoline，t198）

**结论**：`build/HSL_ARTP01B.BIN` 的 H-S 桩在**同一个 `em10_run` 进程里连续执行两次**
（先 miss 再 hit），第二次直接从第一次写出的 data 区继续——`S_CNT=S+2`、`ROT 0→1`、
ring slot0 是第二次的六字段、slot1 与 `+0x48`/`+0x100` 未被覆盖、S 记录属第二次；
随后用**这次运行自己的** data 区跑写手，得到
`AP1 n=01 S=1 D=0 O=61E03000 F=00000000 B=00000 M=0000 C=00000000 X=2 CC=0000 P=00000000`。
**24/24 断言通过**（含 t205 新增的 3 条落点证据断言；`.tmp/t198/results.json`）。

包字节未变：`build/HSL_ARTP01B.BIN` sha256
`54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c`（与 t189/t194 相同）。
t198 只补模拟器证据与 model 文本。

证据等级：**libsim + 合成上下文**。未上机、未写卡、未刷机、未改桩代码。

---

## 1. 为什么两次 `em10_run` 不够（t195 F1）

t194 的 `hs_miss_then_hit` 是两次独立运行：第二次把第一次运行 dump 出来的 0x110 B data 区
poke 回镜像再跑（`p2[bld.DATA] = bytes(d1)`）。这在**数据上**是对的，但它没有证明
「同一颗 CPU 连续执行两次 H-S 时状态机成立」——中间没有任何真实的寄存器/内存延续，
也绕过了「第二次进入时桩看到的是第一次留下的活状态」这件事。t195 因此判 F1。

## 2. trampoline 设计（只改 sim 副本）

真实固件里 H-S 桩的尾部是 `jmp 0x604B9800`（`RES_HS`，stock 的后续代码），桩本身不返回。
所以要让它在同一进程里跑两次，只能**换它的返回目标**。t198 在 **sim 用的 payload 副本** 上做两件事
（`build/HSL_ARTP01B.BIN` 不动）：

1. 桩尾 jmp `0x605F26BD`（5 B `dc 43 71 ec ff`，disp = `RES_HS − site`）改成指向
   `TRAMP = 0x605F2470`：`dc <TRAMP − 0x605F26BD>`；
2. 在 `0x605F2470..0x605F2494`（36 B）放 trampoline（用工程自带的 `mn10300-elf-as` 汇编后回填 jmp 位移）：

**落点证据（t205，脚本每次运行都现场重算并断言）**：这段 36 B 在 `build/HSL_ARTP01B.BIN`
的解码镜像里 **逐字节全 0**；全镜像线性扫描 **0 条** `DC`/`DD` 控制转移的目标落在区间内
（区间内全 0，也不可能有指令起始）；全镜像 **0 个** 4 字节立即数等于区间内任一地址
（覆盖指针表/立即数引用）。三条断言 `tramp_site_all_zero` / `tramp_site_no_ctrl_refs` /
`tramp_site_no_imm_refs` 每次运行都跑，结果写进 `results.json` 的
`trampoline.placement = {range, size, all_zero, dc_dd_refs:[], imm32_refs:0}`。

> t198/t199 的原落点 `0x605F2C00` **不是空区**：那段 36 B 里有 16 B 非零
> （`00000000ff030000800eab03800900000000ff7f10…`），t198 报告里「包里是 0」的说法不成立。
> t205 把落点换到上表验证过的 `0x605F2470`，并把证据做成可重跑的断言。

```
TRAMP:
  mov 0x61E00700,a1        ; 数据页里的状态字节（0=还没跑过，1=第一遍已跑，2=完成）
  movbu (a1),d0
  cmp 0,d0
  bne Ldone
  mov 0x1,d0
  movbu d0,(a1)            ; 标记：第一遍已跑
  mov 0x61E06000,a0        ; OBJ2：filter = 0x01020068（命中）
  jmp 0x605F2600           ; 回 H-S 桩，第二次
Ldone:
  mov 0x2,d0
  movbu d0,(a1)            ; 标记：两遍都跑完
  jmp 0x604B9800           ; RES_HS，harness 的 --stop
```

第一次由 harness 从 `0x605F2600` 进入（`A0 = OBJ`，其 `+0x30 = 0xDEADBEEF` ⇒ miss），
桩尾 jmp 落到 `TRAMP`；`TRAMP` 看到状态 0 → 写 1、把 `A0` 换成 `OBJ2`（`+0x30 = 0x01020068`）→
`jmp 0x605F2600` 再进桩；第二遍 tail jmp 又落 `TRAMP`，状态 1 → 写 2 → `jmp RES_HS`。
两次之间**没有 harness 干预**：第二次读到的 data 区就是第一次写出来的那份。

`0x61E06000`（OBJ2）与 `0x61E00700`（状态字节）都在 `--rw-any 0x61E00000:0x8000` 里；
`0x605F2470` 用 `--code 0x605F2470:0x100` 映射（代码区不能当数据读，所以状态字节放在数据页）。

## 3. 断言（20 条，全过）

| 组 | 断言 |
| --- | --- |
| 运行 | `status=returned` 无 fault；`PC == RES_HS`；`SP == 0x61E20800`；`A0 == OBJ2`（第二遍桩结束后恢复的是第二遍的入口值） |
| 计数 | `S_CNT == SCNT0 + 2`（0x10 → 0x12） |
| 环 | `ROT == 1`（miss 不推进、hit 才推进，正好加 1）；slot0 六字段 = 第二遍（`OBJ2 / CTX / OUT / 0x01020068 / R34 / R38`）；**slot1 全 0 未被写** |
| S 记录 | `S.filter == 0x01020068`、`S.obj == OBJ2`（第一遍已被第二遍覆盖） |
| H-CC 槽 | `+0x48`（计数）== 0、`+0x100`（CC_OUT）== 0：两遍 H-S 都不碰它们 |
| trampoline | 状态字节 == 2（确实跑了两遍并走到完成分支） |
| 落点 | 36 B 全零；`DC`/`DD` 目标命中 0 条；`imm32` 引用 0 个（t205） |
| 写手 | 用**本次运行**的 data 区跑 `STUB_W`，EXIF 行 == `AP1 n=01 S=1 D=0 O=61E03000 F=00000000 B=00000 M=0000 C=00000000 X=2 CC=0000 P=00000000`（`X=2` 因本序列未跑 H-C） |

## 4. model 同步（D8/F4/D9）

- `notes.deviations`：D8 改为「**同一 em10_run 进程内连续两次 H-S**（trampoline）」，并明确
  verifier 里的 `hs_miss_then_hit` 仍是**数据级两段**（较低强度、保留作回归），两者不矛盾；
  新增 D9 说明 trampoline 只改 sim 副本、包字节未变，并写明落点
  `0x605F2470..0x605F2494`（36 B 全零、0 条控制转移目标、0 个 imm32 引用；t205 现场断言）——
  t199 F1 指出的原落点 `0x605F2C00` 有 16/36 非零，已弃用。
- `audit_response.F4`：按 t198 实测重写（含 20/20 与写手行）。
- `verified_by.libsim` 增加 `trampoline_two_hs` 条目（cases/checks/json/script，注明 sim-only 改副本）。
- `model_gate --pkg build/HSL_ARTP01B.BIN` → `MODEL_OK`（14 预测 / 6 可读出），BIN sha 未变。

## 5. 边界（不要外推）

- trampoline 是**测试装置**，不是固件的一部分：包里 `0x605F26BD` 仍是 `jmp RES_HS`，
  落点 `0x605F2470..0x605F2494` 在包里是全 0（这一点由脚本每次断言，不是口头声明）。
  断言的是「桩在两遍之间的状态延续正确」，不是「真机会连续两次 H-S」。
- trampoline **确实改了运行状态**：它把 `A0` 从 `OBJ` 换成 `OBJ2`，并往数据页写状态字节
  `0x61E00700`（0→1→2）。所以本用例证明的是「同一进程里桩连跑两次、第二次继承第一次的 data 区」，
  不等于「真实两次快门之间的状态机」。
- 写手那一行是**独立的一次 `em10_run`**（另一条代码路径），它的输入是本次两连运行留下的
  真实 data 区——不是手工拼接的字节块，但它本身不是第二次 H-S 的产物。
- 真机上两次 H-S 之间还夹着 stock 代码与其他钩（H-D/H-C/H-CC），本用例只隔离 H-S 的状态机。
- 合成 `OBJ`/`OBJ2`/`CTX`/`OUT`；libsim 是解释器，不含 cache/中断/DMA 时序。
- 写手仍是独立一次调用（它是另一条代码路径），它的输入是本次两连运行的真实 data 区，不是拼接。

## 6. 复现

```bash
python .tmp/t198/tramp_two_hs.py        # 24/24，输出 .tmp/t198/results.json
python tools/verify_hsl_artp01b_sim.py  # 老 verifier 回归 12 用例 / 180 断言
python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN
```

`.tmp/t198/results.json` 里除断言外还记录：包 sha、trampoline 地址/大小/落点证据/源码、桩尾 jmp 站点
（`0x605F26BD`）、补丁范围（`sim payload copy only`）、以及写手行文本。
