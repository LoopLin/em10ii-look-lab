# HSL-A′ v3.1：REAL 表 + 零 MMIO

> 状态：**已构建，仅模拟器**（不写卡、不刷机、不碰 flash.py）。
> 基线：v3（`build/HSL_A.BIN` sha `14e27cda…`，t150）。
> 本版产物：`build/HSL_A.BIN` **sha256 `e715cab06ed6bdbbff03901b09911c5444baed5dd27a0fd7e0249562bafc55e3`**，
> 69,599,232 B；代码 **491 B / 1024 B**（结束 `0x605F27EB`，余 533 B）。
> 构建：`tools/build_hsl_a.py`；验证：`tools/verify_hsl_a_sim.py`（19 项，`closed=true`）。

## 1. 与 v3 的差异（只有三处）

| # | 项 | v3 | v3.1 | 为什么 |
|---|---|---|---|---|
| 1 | HSL 表 `ds` | FLAT `0x605F0798` | **REAL `0x605F5A64`** | FLAT 80% 的 u16 是 `0x3F00`（1217/1514），会把效果压平到看不出；REAL 才是 `ctx+0x24A!=0` 时固件自己选的那张（`docs/color/HSL-TABLE-SOURCE.md` §1–§3） |
| 2 | “表有效”判据 | `ds+0xBD0 == 0x7DF` | **扫 12 条 24 B 记录区**（`ds+0x2A4..ds+0x3C3`，72 个 u32），统计既非 `0x3F003F00` 也非 `0` 的 word 数 `rec_cnt`；`rec_cnt==0 → RC1` | REAL 的 `+0xBD0` 默认是 **0**，拿 `0x7DF` 当判据会永远判“表无效”；mask 是 publisher A 的**入参**，不读 `+0xBD0`（t153 A1） |
| 3 | 页 “enable” | 读 4 个 MMIO：`0x9E001834/838`、`0x9E005834/838` | **改读 `out+0x00` / `out+0x04`**（页头源 PH/PL）；两者都为 0 → `RC3` | A′ 原设计零 MMIO；真机页关时读未映射页寄存器可能 fault |

captain m01084 追加的两个解释字段也进了模板（不改判定，只解释“为什么关”）：

| 字段 | 偏移 | 值/含义 |
|---|---|---|
| `ctx+0x0C` | `+14`（u16） | 模式 id（如 `0x0DF0`）。**不用 `ctx+0x10` 判家族**——t155 已订正家族判据在 `rec+0x10` |
| `ctx+0x42F` | `+48`（u8） | builder 门 `0x604B50FF`：∈{1,3} 走关闭支并置 bit16 |

## 2. 运行逻辑（A 桩，338 B @ `0x605F2600`）

```
钩 0x604B9786（stock 6 B `8a 0c f1 5e f1 e8`）→ `dc 7a 8e 13 00 cb`（jmp 桩 + nop），返回 0x604B978C
桩：
  保存 d1/d2/d3/a1/a2/a3（(4..24,SP)）；a1 = out = *(12,a2)
  96 B 模板常量 → 运行期缓冲 0x605F2A00
  记录：out+8(u32) / mask out+0x3C4(u16) / ctx+0x0C(u16) / out+0x41C(u32) / ctx+0x64(u32)
        / ds+0x300 / ds+0x3C0 / ds+0x450（u32×3）/ 页源 out+0x00 / out+0x04（u32×2）
  RC1：扫 ds+0x2A4..0x3C3 的 72 个 u32 → rec_cnt；==0 → RC1（表空/被压平）
  RC2：ds+0x300 | ds+0x3C0 | ds+0x450 == 0 → RC2
  RC3：out+0x00 | out+0x04 == 0 → RC3（页源为 0）
  RC4：out+0x3C4 != 0 → RC4（mask 已被别人写过，不动它）
  call 0x604B922D,[d2,d3,a2,a3],0x50   (a0 = 0x605F5A64 = REAL, d0 = 0x7DF)
  返回后：a2 = (20,SP)（obj）→ a1 = out；a0 重装模板缓冲（publisher A 破坏 a0）
  RC6：读回 mask != 0x7DF → RC6
  否则 out+8 |= 0x10000（uploader 门，0x60479A8A 读 obj+0x64）
  RC7：bit16 读回 0 → RC7；全好 → RC8
  Lset：读 ctx+0x42F → +48；写 RC(u8@46)、count(u16@44)；恢复 6 个寄存器；
        a0 = a3+0xC；jmp 0x604B978C（与 stock 等价，后续只 movhu/cmp，不读 d2）
```

APP1 侧不变：钩 `0x604F8F4E`（stock 8 B）→ `dc 04 98 0f 00 cb cb cb`（jmp APP1 桩 + 3×nop）；
APP1 桩 57 B @ `0x605F2752` 先复刻 `mov a0,(28,sp)`，再 24 字循环把 `0x605F2A00` 的 96 B 拷到
EXIF `0x61894CA4`，`d0 = a0+0xbc` 重建后回 `0x604F8F56`。

### RC 表

| RC | 含义 | 触发 |
|---|---|---|
| 0 | 桩没跑到 Lset（不该出现） | — |
| 1 | 记录区空 / 表被压平 | `rec_cnt == 0` |
| 2 | 表区三条记录全 0 | `ds+0x300|0x3C0|0x450 == 0` |
| 3 | 页源为 0（页关） | `out+0x00|out+0x04 == 0` |
| 4 | mask 已被写过 | `out+0x3C4 != 0` |
| 6 | 调用没生效 | 返回后 mask 仍非 `0x7DF` |
| 7 | bit16 没置上 | `out+8 & 0x10000 == 0` |
| 8 | 全到位 | 以上都过 |

（5 留给“publisher A 崩了/跳过”，本版没有独立路径。）

## 3. REAL 表判据的实测依据

`analysis/00_0100_40300020.decoded.bin`（base `0x60021020`）实测：

| 表 | `+0xBD0` | 12 记录区 `+0x2A4..+0x3C3` | `+0x300` | `+0x3C0` | `+0x450` |
|---|---|---|---|---|---|
| FLAT `0x605F0798` | `0x7DF` | 144/144 个 u16 = `0x3F00` ⇒ `rec_cnt = 0` | `0x3F003F00` | `0x3F003F00` | `0x3F003F00` |
| **REAL `0x605F5A64`** | **0** | **0 个 `0x3F00`、0 个 0 ⇒ `rec_cnt = 72`** | `0x15FB15FB` | `0x15FB15FB` | `0x10100010` |

也就是说 `rec_cnt` 对两张表是干净的两极（72 vs 0），比 `+0xBD0` 更能表达“这张表到底有没有曲线”。
**注意**：REAL 的 `+0xBD0 = 0` 同时说明 **stock 里 REAL 也没被启用**——A′ 是主动给 mask 才打开的，
这一点在 `HSL-TABLE-SOURCE.md` §3 建议 4 里已经写明。

## 4. 门禁（模拟器探针口径）

| 门 | 结果 |
|---|---|
| `model_gate --pkg build/HSL_A.BIN` | **MODEL_OK**（9 条预测 / 可读出 4 个） |
| `check_stub_region --target 0x605F2600 --caller 0x604B9786 --need 491` | **STUB_OK**（段3 `[0x603F0000,0x60662000)`，余 457,216 B） |
| `audit_beta_pack build/HSL_A.BIN` | **[OK]** hook=8414，矩阵未改动 |
| `patch_check --run` inserts | **2/2 PASS**（`0x604B9786→0x605F2600`、`0x604F8F4E→0x605F2752`） |
| `patch_check --run` reaches | **1/2**：`0x604B9781 bne 0x604B97A3` 被 `check_reach` 判为“可跳过插入点”——它在插入点**之前**、且属于 `O != 0` 的另一支；`check_reach` 只做线性窗口、不建 CFG，属结构性假阴性（与 v3/P1B/P1C 同因）。按 `docs/WORK-LAW.md` §9.2.1 用下面三条替代证据，**未放宽生产门** |
| `patch_check --jump` | **2/2 PASS**（`--blob` 喂解码 payload `.tmp/hsl_a/HSL_A.decoded.bin`） |
| 全镜像 32 位小端引用扫描（两钩窗口，起址/任意址两种口径） | **0 / 0** |
| `second_verify --base stock` | 裸跑 `PASS block=0 warn=27`；加 `.tmp/hsl_a/second_verify_allow.json`（3 区）→ **`PASS block=0 warn=0`** |

## 5. libsim（`tools/verify_hsl_a_sim.py`，19 项全 PASS，`closed=true`）

| 用例 | 断言 | 结果 |
|---|---|---|
| `rc1_recs` | 记录区全 `0x3F003F00` → RC=1、`rec_cnt=0` | PASS |
| `rc2_zero` | `ds+0x300/3C0/450` 全 0 → RC=2 | PASS |
| `rc3_pagesrc` | `out+0x00/0x04` 全 0 → RC=3 | PASS |
| `rc4_mask` | `out+0x3C4=0x0123` → RC=4，mask 不被改写 | PASS |
| `rc8_ok` | 全到位 → RC=8、count=1、`a0=ctx+0xC`、6 个寄存器复原、SP 平衡 | PASS |
| `rc8_mask` | `out+0x3C4 == 0x7DF` | PASS |
| `rc8_bit16` | `out+8 & 0x10000` | PASS |
| `rc8_rec_full` | 模板 `+47 == 72` | PASS |
| `rc8_mode` | 模板 `+14 == ctx+0x0C`（poke `0x0DF0`） | PASS |
| `rc8_f42f` | 模板 `+48 == ctx+0x42F`（poke `1`） | PASS |
| `rc8_ps_islands` | 页源岛 `+36=1`、`+40=2` | PASS |
| `rc8_p1434/143C/1440` | `out+0x1434/143C/1440 = ds+0x150/+0x2D0/+0x450`（REAL） | PASS |
| `rc6_nomask` | spy 副本把 call 改指空 `retf [d2,d3,a2,a3],0x50` → RC=6 | PASS |
| `app1_copy` | 96 B 逐字节进 `0x61894CA4` | PASS |
| `app1_d0` / `app1_a0` | `d0 = a0+0xBC`、`a0` 复原 | PASS |

静态断言（同脚本）：`real_ds_used`（桩里 `0x605F5A64` ≥2 处）、`flat_ds_absent`（`0x605F0798` 0 处）、
`no_mmio`（4 个页寄存器立即数 0 处）、`rec_area_const`（`0x3F003F00` 出现）。

`rc8` 的岛值（libsim 实录）：`out8=0x410000 mask=0x7DF mode=0x0DF0 rec=72 f42f=1
ds300=0x15FB15FB ds3C0=0x15FB15FB ds450=0x10100010 ps0=1 ps1=2 v41c=0x11223344 v64=0x10000 count=1`。

## 6. 96 B EXIF 行布局（APP1 UserComment `0x61894CA4`）

| 偏移 | 宽 | 字段 |
|---|---|---|
| 0 | 8 | magic `HSLA3v1 ` |
| 8 | 4 | `out+8` |
| 12 | 2 | mask |
| 14 | 2 | `ctx+0x0C` 模式 id |
| 16 | 4 | `out+0x41C` |
| 20 | 4 | `ctx+0x64` |
| 24/28/32 | 4×3 | `ds+0x300` / `ds+0x3C0` / `ds+0x450` |
| 36/40 | 4×2 | 页源 `out+0x00` / `out+0x04` |
| 44 | 2 | count（调用次数） |
| 46 | 1 | **RC** |
| 47 | 1 | `rec_cnt`（0..72） |
| 48 | 1 | `ctx+0x42F` |
| 50 | 46 | ASCII ` A3v1 rc@46 rec@47 f42f@48 mode@14 ps@36 ` |

## 7. 剩余风险

1. **页源语义仍是推断**：`out+0x00/+0x04` 是页头源，依据是 `0x604790B3` 起的静态拷贝（`9f34 / f16f / 2eb800 / db`）与 P0/Q0 追踪；ISP 侧“这两个字就是 enable”属推断（`HSL-P1C-PROBE.md` 的 F7）。若真机 `out+0x00/+0x04` 不是 enable，RC3 会误判页关——届时以 RC8 与画面为判据，不要只看 RC3。
2. **12 记录区的布局不是权威定义**：`+0x2A4..+0x3C3`（12×24 B）来自 `HSL-GATE-CONTRACT.md:64` 的循环体读数；`HSL-TABLE-SOURCE.md` §7 明确“`+0xBD0` 之前的分组没有权威定义”。本版只把它当**非空判据**（72 vs 0 两极），不解析记录内容，所以布局细节错也不影响判据方向。
3. **REAL 表在 stock 里同样是惰性的**（`+0xBD0=0`、记录区前 `0x58 B` 全 0）：A′ 是**主动**给 `mask=0x7DF` 才让它生效；这与固件在 `ctx+0x24A!=0` 时走 REAL 的路径不是同一条，不能宣称“标准档原本就会这样”。
4. **publisher A 的写面**：本版只复核了 `out+0x3C4`、`out+8`、`out+0x1434/143C/1440` 与 `out+0x41C`；`0x1438/144C/1454` 只做了指针预测，未逐个断言（写法相同、值不同）。
5. **EXIF 只写 UserComment 96 B**：不 memset、不碰 `k=`/`key=`（`0x61894C90..97`）、不动 APP1 段长 `0xA3FE`；但如果真机 APP1 段被别的东西改写，本包不会察觉。
6. **仍未上卡**：所有结论都来自 `penf-mn103` libsim + 静态门；真机第一刷应先只看 RC 与岛值，再谈画面。

## 8. 复现

```bash
python tools/build_hsl_a.py                 # 重建（先 rm -f build/HSL_A.BIN，mkpatch 不覆盖）
python tools/verify_hsl_a_sim.py            # 19 项 libsim，closed=true
python tools/model_gate.py --pkg build/HSL_A.BIN
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 491
python tools/audit_beta_pack.py build/HSL_A.BIN
python tools/patch_check.py --run build/HSL_A.BIN .tmp/hsl_a/hsl_a_check.json
python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/hsl_a/HSL_A.decoded.bin
python tools/patch_check.py --jump 0x604F8F4E 0x605F2752 --blob .tmp/hsl_a/HSL_A.decoded.bin
python tools/second_verify.py build/HSL_A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN \
       --allow .tmp/hsl_a/second_verify_allow.json
```

不写卡、不刷机、不使用 `tools/flash.py`。
