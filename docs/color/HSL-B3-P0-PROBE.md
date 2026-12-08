# HSL B3-P0 构建记录（三钩只读联动探针 + APP1 96 B 行）

状态：**已构建、门禁全绿、libsim closed；仅模拟器，未写卡、未刷机。**
契约来源：`docs/color/HSL-B3-P0-DESIGN.md`（t172，revision 36942910…）。

## 1. 产物

| 文件 | 说明 |
| --- | --- |
| `build/HSL_B3P0.BIN` | 69,599,232 B，sha256 `3772149bbba566770f2f81171477d4c9125c0d56f068faf54a225426ed9359c8`（t175 F1 重建；t173 版 `7b8b1f94…`） |
| `build/HSL_B3P0.allow.json` | 10 段声明区（4 钩 + 写手 + CLR + 3 桩 + 数据） |
| `build/HSL_B3P0.model.json` | 11 条预测（model_gate：11 条 / 可读出 3 条） |
| `tools/build_hsl_b3p0.py` | 构建器（自包含，`--dry-run` 只汇编） |
| `tools/verify_hsl_b3p0_sim.py` | libsim 验证（149 项，closed=true） |
| `.tmp/hsl_b3p0/` | patch / check / payload / 各段 .s/.dis / sim 结果 |

## 2. 包结构（段 3）

| 区 | 地址 | 长度 | 内容 |
| --- | --- | --- | --- |
| 写手 code_app1 | `0x605F2470` | 318 B | 状态位 + 描述表格式化 + 24 字拷贝 + `call CLR`（含内联 HX @`0x605F258B`、描述表 @`0x605F256C`） |
| CLR 复位块（t175 F1） | `0x605F2700` | 58 B | 拷完 96 B 后把字段复位成 `DEAD`/`DEADBEEF`、清 `+0x2C/2D/2E` 三个命中标志（`f8 14 2c` 一次 4 B） |
| 桩 H1 | `0x605F25C0` | 81 B | 读 K/O/M/B/A，重放 stock 三条后跳回 |
| 桩 selector | `0x605F2640` | 85 B | 读 S/F/A/M/K，重放 stock 三条后跳回 |
| 桩 d3 | `0x605F26C0` | 58 B | 读 D/P/Q，只恢复 d1/d2/a0/a1 后跳回 |
| 数据区 | `0x605F2A00` | 272 B | 哨兵 + 10 个字段 + 3 个命中标志 + 计数器 + Q + 96 B 模板 @`0x605F2A80` |

钩点（都是 `DC <disp32>` 远跳，`target = site + disp`）：

| 钩 | 原字节 | 长度 | 目标 | 恢复点 |
| --- | --- | --- | --- | --- |
| H1 `0x604B9754` | `f1 7d 71 a0 00` | 5 B | `0x605F25C0` | `0x604B9759` |
| selector `0x604B97F8` | `92 f8 26 04 fa 41 4a 02` | 8 B | `0x605F2640` | `0x604B9800` |
| d3 `0x60477F4C` | `92 f8 2e 08 7f` | 5 B | `0x605F26C0` | `0x60477F51` |
| APP1 `0x604F8F4E` | `43 1c f1 d0 fa c0 bc 00` | 8 B | `0x605F2470` | `0x604F8F56` |

钩字节实测：`dc6c8e1300` / `dc488e1300cbcbcb` / `dc74a71700` / `dc22950f00cbcbcb`。

## 3. ABI（本包的三条硬契约）

1. **H1**：入口 `a1=0x3C0`、`a3=ctx`、`a2=obj`。桩内 `add a3,a1` 取 `O=*(a1)`；出口先恢复 `a1=0x3C0`，
   再重放 `add a3,a1 / mov (a1),d0 / cmp 0x0,d0` —— 所以离开桩时 `a1=ctx+0x3C0`、`d0=*(a1)`，与 stock 一致。
2. **selector**：入口 `a0=obj`。桩内复刻 `mov a0,a2 / mov (4,a2),a1 / movbu (586,a1),d0`；出口**只恢复入口 a0**，
   再重放这三条 —— 离开时 `a2=obj`、`a1=ctx`、`d0=u8[ctx+0x24A]`，都是 stock 值（`cmp 0,d0` 读的是它）。
3. **d3**：入口 `a0=ctx`。复刻 `mov a0,a2 / mov (8,a2),a3 / mov (a3),d3`；出口只恢复 `d1/d2/a0/a1`，
   **保留 a2/a3/d3**（`0x60477F51` 之后要读 `(4,a3)`、`0x60477F54` 要 `btst` d3）。

三个桩都是 `add -0x20,sp` + 保存、**0 call**、`add 0x20,sp` 平衡；不写 ctx/out、不置 bit16、不碰 fileif/publisher/consumer/uploader/MMIO。
写手帧 0x20（`(0,sp)` 留给内联 HX 的 `call ...,[],0x4` 返回地址），只调本包内联 HX。

## 4. EXIF 行（96 B，一枪一行）

```
B3P0 R=HSD K=.... O=........ M=.... B=.. A=.... S=........ F=........ D=........ P=........ N=..
```

- 字段偏移：K 13 / O 20 / M 31 / B 38 / A 43 / S 50 / F 61 / D 72 / P 83 / N 94；状态位 H/S/D 在 7/8/9。
- 状态字符：`0` 命中且值非 0；`N` 命中但值为 0（对象空）；`W` d3 的 `0x8|0x10000` 两位都为 0；`-` 未命中（数值是 `DEAD`/`DEADBEEF` 哨兵，不猜 0）。
- `N` = 本枪序号（u16 计数器，饱和到 2 位十六进制）。
- 写点 `0x61894CA4`（UserComment +0x14），96 B 整块写；**不碰** `0x61894C90..97` 的 `k=`/`key=`、不动 APP1 段长 `0xA3FE`。
- 哨兵 `u32[0x605F2A00] != 0xDEADBEEF` 时只拷模板（字段全 `.`），避免把垃圾当测量值。

## 5. 门禁（全部在本包 BIN 上实跑）

| 门 | 命令 | 结果 |
| --- | --- | --- |
| 模型 | `python tools/model_gate.py --pkg build/HSL_B3P0.BIN` | `MODEL_OK` 预测 11 条 / 可读出 3 个 |
| 桩区 | `check_stub_region.py --target 0x605F25C0 --caller 0x604B9754 --need 81` | `STUB_OK` 余 457,280 B |
| 桩区 | `--target 0x605F2640 --caller 0x604B97F8 --need 85` | `STUB_OK` 余 457,152 B |
| 桩区 | `--target 0x605F26C0 --caller 0x60477F4C --need 58` | `STUB_OK` 余 457,024 B |
| 桩区 | `--target 0x605F2700 --caller 0x605F2470 --need 58`（CLR） | `STUB_OK` 余 456,960 B |
| beta 包 | `audit_beta_pack.py build/HSL_B3P0.BIN` | `[OK] hook=8414`，matrix 未改动 |
| 插入/可达 | `patch_check.py --run build/HSL_B3P0.BIN .tmp/hsl_b3p0/hsl_b3p0_check.json` | **ALL PASS**（inserts 4/4、reaches 4/4） |
| 跳转 | `--jump <site> <dest> --blob .tmp/hsl_b3p0/HSL_B3P0.decoded.bin` ×4 | 4/4 PASS |
| 二级校验 | `second_verify.py build/HSL_B3P0.BIN --base stock/...BIN` | `PASS(block=0, warn=40)`；带 `--allow build/HSL_B3P0.allow.json` → `PASS(block=0, warn=0)` |
| 独立 diff | numpy 逐字节比对 payload | 40 段 / 721 B，**落 10 个声明区之外 0 B**，payload 头一致 |
| 32 位引用 | 全镜像 LE32 扫描（4 个字节偏移） | 落 4 个钩窗口 **0** 处 |
| caps | `verify_caps.py --bin build/HSL_B3P0.BIN --pkg hsl_b3p0` | **CAPS_OK 5/5** |
| caps 回归 | 同 BIN 默认 profile | `CAPS_FAIL 9/11`（未放宽）；`--pkg hsl_bp1` 在 HSL_BP1.BIN 上仍 5/5 |

## 6. libsim（`tools/verify_hsl_b3p0_sim.py`，149/149，closed=true）

- `h1_hit` / `h1_miss`：K/O/M/B/A 写入、命中标志、`a1=ctx+0x3C0`、`d0=*(a1)`（含 O=0 时 d0=0）、其余寄存器复原、SP 平衡、PC=恢复点。
- `sel_hit`：`S=obj`、`F=u32[obj+0x30]`、`A/M/K` 写入、命中标志、出口 `a2=obj`/`a1=ctx`/`d0=u8[ctx+0x24A]`。
- `d3_hit` / `d3_word0`：`D`/`P`/`Q` 写入、命中标志、`a2/a3/d3` 保留、`d1/d2/a0/a1` 复原。
- `app1_ok`：整行 96 B 逐字节比对（`B3P0 R=000 K=0304 O=CAFEB0BA M=0DF0 B=03 A=0003 S=61E00000 F=0000CAFE D=00010008 P=61E11000 N=01`）、`d0=a0+0xBC`、PC=`0x604F8F56`。
- `app1_nohit`：三钩都没命中 → `R=---`（字段仍是真实值，不是 0）。
- `app1_word0`：`D=0` → `R=00W`。
- `app1_bad`：哨兵坏 → 只拷模板（字段全 `.`）。
- `app1_seq`（t175）：**hit → APP1 → miss → APP1** 两枪序列。第 1 枪 DATA 是命中态 → 出 `R=000` 行，同时从 memory capture 断言写完 CLR 生效：三个命中标志全 0、`O=0xDEADBEEF`、`K=0x0000DEAD`、`S=0xDEADBEEF`；第 2 枪把第 1 枪真实留下的 DATA 原样 poke 回去（不再写任何命中标志/字段）→ 必须出 `R=---` 行、字段全哨兵、`N=02`。（写手结尾是 `jmp 0x604F8F56`，不能从测试桩里连调两次，所以拆成两枪、第二枪从第一枪的真实 RAM 状态起步。）
- `static`：4 个钩字节、三个桩内无 `dd`、**写手 call 恰好两条（内联 HX `0x605F258B` + CLR `0x605F2700`）**、CLR 头 `fcdc`/尾 `df0004`/含 `f8 14 2c`、无 publisher/consumer/fileif/uploader/MMIO 立即数、EXIF 立即数 1 次、描述表 31 B 原样。

## 7. 与设计的偏差 / 边界

1. **d3 换点**：设计 §2 原表写 `0x60477F50`，但那里只有 1 B（`7f`），5 B 窗口会切断 `0x60477F54` 的 6 B `btst 0x8000000,d3`；按 t172 与 captain 指示改用 `0x60477F4C`（3 条完整指令，5 B）。钩字节 `dc74a71700`。
2. **selector 必须 8 B**：5/6 B 会切断 4 B 的 `movbu (586,a1),d0`；8 B = 5 B jmp + 3 B `nop`（`cb`），恢复点 `0x604B9800`。
3. **H1 出口保留 stock a1/d0**：captain 要求“拿不准就按保留 stock 实现”。我按保留实现（重放三条），代价是桩内多 5 B；BUILD-NOTES 里同样记了这一点。
4. **数据区比设计大**：设计只列了 68 B 值区，本包还要放 3 个命中标志、序号计数器与 96 B 模板，实际用 `0x605F2A00..0x605F2B10`（272 B），模板在 `+0x80`，仍在段 3 内、仍不越 `0x605F2B10`。
5. **N 是“本枪序号”不是“命中次数”**：写手每跑一次 ++，饱和到 2 位；三钩命中次数靠 EXIF 里没有（避免 96 B 放不下），需要计数时看 RAM 数据区 `+0x2C..0x2E`。
6. **Q 只在 RAM**：`Q=*(ctx+0xC)`（out 指针）写 `DATA+0x34`，不进 EXIF —— 96 B 放不下，且它只是地址、不是判据。
7. **不写卡、不刷机**：本包只用于 `om-emu`/libsim；真机流程要等 t174 审计与 captain 决定。

## 8. t175 F1 修复：命中标志只增不清

t174 审计判 FAIL 的唯一阻断项：三个命中标志 `DATA+0x2C/2D/2E` 由桩只增不清，而 APP1 写手用它们决定 `R=H/S/D`——上一枪命中、下一枪三钩都没命中时，EXIF 会继续显示上一枪的 `R=000` 与旧数值（把“这一枪没走 HSL”读成“走了”）。

修法（不动三钩、不动 96 B 写区、不动 ABI）：新增 58 B 的 **CLR 块 @`0x605F2700`**，写手在 24 字模板拷完之后 `call 0x605F2700,[],0x4`：

- `mov 0x605F2A00,a0`；
- `mov 0xDEADBEEF,d1` → 写 `+0x08`(O) / `+0x18`(S) / `+0x1C`(F) / `+0x20`(D) / `+0x24`(P)；
- `mov 0xDEAD,d1` → 写 `+0x04`(K) / `+0x0C`(M) / `+0x14`(A)；
- `mov 0xDE,d1` → 写 `+0x10`(B)；
- `clr d1` → 写 `+0x28`(N) 与 `+0x2C`（**一次 4 B 清掉 0x2C..0x2F 三个命中标志**）；
- `ret [],0x4`。

写手因此 311 → **318 B**，尾跳移到 `0x605F2567`，描述表 `0x605F256C`、内联 HX `0x605F258B`。语义：**CLR 之后的字段值 = “这一枪没有任何钩命中”**，下一枪的钩若命中会重新覆盖对应字段并置自己的标志；未覆盖的字段保持 `DEAD`/`DEADBEEF`，所以 `R` 里的 `-` 与 `H=N`（命中但 O==0）不会再混淆。

## 9. 未做 / 交给下游

- 真机取景/半按/ART 各档的 18+ 张样本（本阶段不刷机）。
- `om-emu` 带 `--patch` 的命中探针：B0-P1 经验是模拟器这一会话不执行 0x604B974D 那条路径（H1 0 命中），B3-P0 的三钩大概率同样为 0；如需记录，按 `.tmp/hsl_bp1/omemu_bp1_probe.mjs` 的做法另起一轮（本任务未跑，不把“模拟器没走”当固件结论）。
- U1..U5（`ctx+0x1C` 两处同义、selector `a0` 恒为 obj、d3 slot 与 out+8 同对象、ART 下 APP1 每张命中、模板不盖 LOOKS 串）只有真机数据能回答。
