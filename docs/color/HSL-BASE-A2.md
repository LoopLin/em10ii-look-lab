# HSL A-direct v2：真实表 + 一次性 arm（t254）

`build/HSL_BASE_A2.BIN` 69,599,232 B sha256 `a433cd8f324742d63250ee139382db5ac2e856df55e04409261d4314cff6e2e6`

## 1. 结论（先读这一节）

包已构建，四道静态门全过，libsim 27/27 断言通过。它做两件事：

1. **APP1 钩**（`0x604F8F4E`，8 B，stock `431cf1d0fac0bc00`）在每张照片的 EXIF 装配点把 `ARMED` 字节
   `0x605F2A80` 置为 `0x31`，然后原样重放 stock 三条并回 `0x604F8F56`；
2. **H1 钩**（`0x604B9786`，8 B，stock `8a0cf15ef1e8f060`）在该帧真正走 fallback（`*(L+0x3C0)==0`）时，
   若 `ARMED==0x31` 且 `out=*(P+0x0C)` 通过守卫，就用**镜像内真实表 `0x605F0798`**、mask `0x07DF`
   调一次 stock 发布者 A（`0x604B922D`，帧 `0x50`，与 stock 在 `0x604B9777` 的调用同参同帧），
   成功后把 `ARMED` 清 0，再重放 stock 四条并回 `0x604B978E`。

桩不写 `out+0x2A4`／`out+0x3C4`／十指针——这些全部由 A 完成，包内只多一个 1 字节标志。

### 证据等级（必须分清）

| 等级 | 内容 | 现在到哪一步 |
|---|---|---|
| E1 静态 | 钩字节、桩编码、跳转位移、门禁 | **已过**（audit / patch_check×2 / stub×2 / second_verify） |
| E2 模拟 | A 被调用、三个参数正确、返回后 `out+0x3C4=mask`、十指针落在表区间、记录块非零、`ARMED` 清 0、无 fault | **已过**（libsim 27/27） |
| E3 真机 | 连拍 2 张：不重启、不绿屏、JPEG 可解码、第二张消费到新内容 | **未做**，本任务不写卡、不刷机 |

E2 只证明"能调、参数对、不炸"，**不证明画面效果成立**。E3 才是效果闭环，按 captain 的验收纪律必须分列，
不得把 E2 写成"效果成立"。

## 2. 包结构

| 项 | 地址 | 字节 |
|---|---|---|
| H1 钩 | `0x604B9786` | 8 B `dc 7a 8e 13 00 cb cb cb`（jmp `0x605F2600`） |
| APP1 钩 | `0x604F8F4E` | 8 B `dc b2 97 0f 00 cb cb cb`（jmp `0x605F2700`） |
| H1 桩 | `0x605F2600..0x605F2658` | **88 B**（尾 jmp @`0x605F2652` → `0x604B978E`；A 调用 @`0x605F2633` → `0x604B922D`，帧 `0x50`） |
| APP1 桩 | `0x605F2700..0x605F2722` | **34 B**（尾 jmp @`0x605F271C` → `0x604F8F56`） |
| ARMED | `0x605F2A80` | 1 B，stock 该处为 0（`0x605F2A70..0x605F2B10` 实测全 0） |
| 表 | `0x605F0798` | 0xBD4 B 真实表，未改动 |
| mask | 立即数 `0x07DF` | 12 条记录中 bit5 关掉（第 5 条），与镜像里第 5/11 条为零自洽 |

H1 桩做的事，按顺序：

```
add -8,sp / 存 a1,d1
ARMED == 0x31 ?            ── 否 → 跳过
out = *(P+0x0C) != 0 ?     ── 否 → 跳过
(out & 0xFC000000)==0x60000000 ?  ── 否 → 跳过
a0 = 0x605F0798 ; d0 = 0x07DF ; call A（帧 0x50）
ARMED = 0
恢复 a1,d1 ; add 8,sp
重放 mov 0xc,d2 / add a3,d2 / mov d2,a0 / movhu (a0),d0
jmp 0x604B978E
```

守卫失败时**不调用 A、保留 ARMED**——这样下一帧若拿到合法 out 仍会尝试；A 成功返回才清 ARMED，
所以"一次性"的语义是"成功一次即止"，不是"尝试一次即止"。`out` 指针本身不被桩改动。

## 3. `out` 的分配大小：查到了什么、没查到什么

任务要求先查 `out` 的真实分配大小，查不到就退回守卫；结论是**没查到**，退回守卫，理由如实写在这里。

查过的路径：

1. `out = *(P+0x0C)`（`0x604B974D`：`mov a0,a2 / mov (4,a2),a3 / … / mov (12,a2),a1`），P 是调用者持有的帧上下文；
2. `0x604B974D` 的调用者**只有一处**：`0x604BA814`（在帧驱动 `0x604BA774` 内，`mov d3,a0`）；
3. 帧驱动的调用者是 `0x604BAB27` / `0x604BAB43`，两处都把 `a2` 当 P 传下去；
4. 对整个 HSL 模块 `0x604B0000..0x604C0000` 做线性反汇编，**没有一条写 `(12,aX)` 的指令（0 命中）**
   ⇒ `P+0x0C` 是在这个模块之外填的，P 的分配点不在本模块，静态无法给出缓冲区长度；
5. 镜像里 `0x605F0798` 附近是 RAM 快照表，`out` 指向的缓冲区不在镜像里（运行时分配）。

能当作"边界证据"的事实（不是长度证明）：

- stock 自己在同一条路径上写 `out+0x3C4`（`0x604B9738`：`mov (12,a0),a0 / clr d0 / mov d0,(964,a0)`），
  并在有 L 的兄弟分支 `0x604B9777` 用**同一个 out** 调 A，A 会写到 `out+0x1458`；
- 因此凡是能合法走到本钩子的帧，stock 自身已经假定 `out ≥ 0x3FC`，兄弟分支已假定 `out ≥ 0x1460`；
  缓冲区是整个帧上下文一次性分配的，不随分支变化。

守卫取法（在"长度未知"下的最强可做版本）：

```
out != 0
(out & 0xFC000000) == 0x60000000     # 落在 0x60000000..0x63FFFFFF
```

第二条同时保证 `out + 0x1460` 不会回绕（上界 0x63FFFFFF + 0x1460 远小于 2^32），也就是"地址运算不越界"。
**它不是长度证明**：它无法证明 `out` 之后确实还有 0x1460 字节。残余风险因此写成"与 stock 兄弟分支同级"，
而不是"已验证安全"。

## 4. libsim（`.tmp/t254/sim_base_a2.py`，27 断言 / 0 失败）

台架：从钩点进入，运行时状态全部用 `--poke` 注入（`P=0x61E01000`、`L=0x61E02000`、`out=0x61E05000`、`SP=0x61E07000`），
区域 `--code 0x604B8000:0x2000`、`--code 0x604F8000:0x2000`、`--rwx 0x605F0000:0x3000`、`--rw-any 0x61E00000:0x8000`。

| 用例 | 条件 | 结果 |
|---|---|---|
| `app1_arms` | APP1 钩 | 断在 `0x604F8F56`；`ARMED=0x31`；`d0=a0+0xBC`；`d1` 保持 `0x55667788` |
| `h1_armed0` | `ARMED=0` | 断在 `0x604B978E`；A 未调用（`out+0x3C4` 仍是预填 `0xA5A5A5A5`） |
| `h1_armed1` | `ARMED=0x31`，out 合法 | A 调用一次；`out+0x3C4=0x07DF`；十指针**全部非零且都落在 `0x605F0798..0x605F136C`**；记录块 0x150 B 非零；`ARMED` 清 0；`d2=L+0xC`、`d0=0xF00D`（stock 重放正确） |
| `h1_null_out` | `out=0` | A 未调用；`ARMED` 保持 `0x31`；无 fault |
| `h1_bad_out` | `out=0x90000000` | 孔径守卫拒绝；A 未调用；`ARMED` 保持 `0x31`；无 fault |
| `chain` | 先 APP1 再 H1 | APP1 置位 → H1 调用 A（`out+0x3C4=0x07DF`）→ `ARMED=0` |

十指针实测值（`h1_armed1`，全部落在 `0x605F0798..0x605F136C` 内，顺序与 §2 的源指针读取顺序一致、与目标块交错）：
`0x605F08E8 / 0x605F0E28 / 0x605F0A68 / 0x605F0BE8 / 0x605F0FA8 / 0x605F1128 / 0x605F0CA8 / 0x605F11E8 /
0x605F0D68 / 0x605F12A8`。

## 5. 静态门（全部实跑）

| 命令 | 结果 |
|---|---|
| `python tools/audit_beta_pack.py build/HSL_BASE_A2.BIN` | `[OK ]`，len 69,599,232，m0 原厂未动 |
| `python tools/patch_check.py --run build/HSL_BASE_A2.BIN .tmp/t254/hsl_base_a2_check.json` | `[ALL PASS]`（两条 insert + 两条线性路径） |
| `python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t254/dec/a2.decoded.bin` | `[PASS]` |
| `python tools/patch_check.py --jump 0x604F8F4E 0x605F2700 --blob .tmp/t254/dec/a2.decoded.bin` | `[PASS]` |
| `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 88` | `STUB_OK`（段 3，余量 457,216 B） |
| `python tools/check_stub_region.py --target 0x605F2700 --caller 0x604F8F4E --need 34` | `STUB_OK`（余量 456,960 B） |
| `python tools/second_verify.py build/HSL_BASE_A2.BIN --base stock/… --allow build/HSL_BASE_A2.allow.json --json` | `verdict PASS`，block 0，warn 0；相对基线 **13 段 / 125 字节**；tone 槽"被改动的槽：无" |

`--jump` 必须给 `--blob`，否则它读的是 stock 镜像（会误判 PASS）。

## 6. 偏差与未证

1. **ARMED 用 `0x31`（ASCII '1'）而不是 1**：便于在十六进制转储里一眼看出是人写的标志；H1 桩比较 `0x31`。
2. **守卫失败不清 ARMED**（见 §2 末），与"调用成功才清"一致；代价是每个 fallback 帧都要多走三条比较。
3. **`out` 长度未证**（§3），守卫只能保证地址有效、不回绕；真实长度依赖 stock 自己的分配。
4. **表是镜像快照**：`0x605F0798` 在真机上由 stock 先构建；若 stock 尚未构建（全 0），A 读到的就是 0，
   本包不检测这一点（不做表内容校验），如实记录。
5. **只覆盖 fallback 帧**（`*(L+0x3C0)==0`）；有 L 的帧本来自己调 A，本包不改。
6. **A 的记录块是表内偏移的置换**（t252 已实测），不是逐字节拷贝；本包不改 A，也不重排。
7. **未做**：真机 2 张验收（E3）、`uploader` 侧 `ds+0xC10` 越表尾 0x3C 的问题（t252 遗留，未处理）、
   `ARMED` 掉电位（断电重启后自动为 0，无副作用）。

## 7. 复现

```bash
python .tmp/t254/build_hsl_base_a2.py        # 生成 build/HSL_BASE_A2.BIN + allow + check
python .tmp/t254/sim_base_a2.py              # 27 断言，写 .tmp/t254/results.json
python tools/audit_beta_pack.py build/HSL_BASE_A2.BIN
python tools/patch_check.py --run build/HSL_BASE_A2.BIN .tmp/t254/hsl_base_a2_check.json
python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t254/dec/a2.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2700 --blob .tmp/t254/dec/a2.decoded.bin
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 88
python tools/check_stub_region.py --target 0x605F2700 --caller 0x604F8F4E --need 34
python tools/second_verify.py build/HSL_BASE_A2.BIN \
    --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BASE_A2.allow.json --json
```

未写卡、未刷机、未改 `tools/` 以外的仓库文件（生成器与台架都在 `.tmp/t254/`）。
