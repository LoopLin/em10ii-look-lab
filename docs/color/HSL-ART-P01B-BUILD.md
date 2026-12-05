# HSL-ART-P0.1B 构建报告（t189 修正版：计数不覆盖、H-S 门控）

状态：**离线构建完成，模拟器全绿**；只读仪表（不写卡、不刷机、不写 tone/矩阵/色度）。
基线：`stock/OLY_E_120_1400_0000_0000.BIN`（从 stock 重建，**不叠**旧 P0.1/P0b/P40b）。
设计：`docs/color/HSL-ART-P01-DESIGN.md`；审核：`docs/color/HSL-ART-P01-AUDIT.md`（t182，判 FAIL）。

产物：

| 文件 | 说明 |
| :-- | :-- |
| `build/HSL_ARTP01B.BIN` | 69,599,232 B，sha256 `54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c` |
| `build/HSL_ARTP01B.allow.json` | 7 段白名单（5 钩 + 代码区 + 数据区） |
| `build/HSL_ARTP01B.model.json` | model_gate 用；14 预测 / 6 observables |
| `build/HSL_ARTP01B.BIN.sim.json` | libsim sidecar：12 用例 / 180 断言 / 0 失败（t194 补 `hs_miss_then_hit`） |
| `tools/build_hsl_artp01b.py` | 生成器（由 build_hsl_artp01.py 派生，`--dry-run` 可只算尺寸） |
| `tools/verify_hsl_artp01b_sim.py` | libsim 验证器（重跑即重建 sidecar） |

## 1 结论

t182 的 blocking F1 已修：**H-CC 只写计数，不再碰 `+0x4C`(S_CNT) 与 `+0x50`(对象表 slot0)**；
EXIF 的 `CC=` 现在是**计数**，新增 `P=` 是 `CC_DST` 低 32 位。F3 已修：H-S 只在
filter ∈ {0x01020068, 0x0101006C, 0x01010077} 时写对象表。F2/F5 已改表述与模型口径。

## 2 t182 发现逐条回应

| 编号 | 等级 | 处置 | 证据 |
| :-- | :-- | :-- | :-- |
| F1 | blocker | H-CC 改 `mov (0x48,a2),d0 / add 1 / mov d0,(0x48,a2)`；`CC_DST→+0xFC`、`CC_OUT→+0x100`；写手仍读 `+0x48` → `CC=`=计数；模板新增 `P=` | libsim `hcc_hit`、`hs_then_hcc`：S_CNT 与对象表 6 槽全部保持；caps `hsl_artp01b_layout` 静态断言桩内没有写 `+0x4C/+0x50` 的编码 |
| F2 | medium | 报告/模型改为「重放 stock `call 0x604BA609` 会清 `out+0x4C`，net 与 stock 相同，桩内确实执行一次清零」 | 代码即 stock 调用（`0x605F271C → 0x604BA609`） |
| F3 | medium | H-S 增加 3 项白名单循环（表在 data `+0x104..+0x10F`），只对白名单 filter 写对象表；S 记录与 S_CNT 仍每次命中都写 | libsim `hs_hit`（写）/`hs_miss`（不写，ring 与 ROT 不变，S_CNT 仍 +1） |
| F4 | medium | libsim 新增**同一镜像上两连 H-S 的 miss→hit**（`hs_miss_then_hit`）、H-S→H-CC 组合、`CC=count`/`P=DST` 行断言 | 180 项断言，12 用例 |
| F5 | low | model 与本文写清 `CC=`=计数、`P=`=DST | `build/HSL_ARTP01B.model.json` |

## 3 布局

钩（stock 原字节 → 本包 8/5/8/6/8 B；`DC <disp32>` + `0xCB` 填充）：

| 钩 | 站点 | 原字节 | 本包字节 | 桩 | 返回 |
| :-- | --: | :-- | :-- | --: | --: |
| H-S selector | `0x604B97F8` | `92f82604fa414a02` | `dc088e1300cbcbcb` | `0x605F2600` (194 B) | `0x604B9800` |
| H-D bit16 | `0x604BA87B` | `cd8efd0000` | `dc557e1300` | `0x605F26D0` (88 B) | `0x604BA880` |
| H-C refresh | `0x604789CF` | `93f82b087ef80204` | `dc819d1700cbcbcb` | `0x605F2750` (79 B) | `0x604789D7` |
| H-CC consumer | `0x604790A2` | `f1d5f1d34300` | `dc2e971700cb` | `0x605F27D0` (55 B) | `0x604790A8` |
| HW APP1 | `0x604F8F4E` | `431cf1d0fac0bc00` | `dce2980f00cbcbcb` | `0x605F2830` (232 B) | `0x604F8F56` |

代码区 `0x605F2600..0x605F2A00`（1024 B）内实际占用：
H-S 194 / H-D 88 / H-C 79 / H-CC 55 / 写手 232 + DEC2 25 + HX 35 + 描述表 31（`0x605F2918/2931/2954`），
模板 `0x605F29A0`（96 B）。桩整体后移是为了给 H-S 的 filter 门控留预算（P0.1 的 H-S 只有 22 B 余量）。

数据区 `0x605F2A00`（272 B）：

| 偏移 | 大小 | 内容 |
| --: | --: | :-- |
| `+0x00` | 4 | magic `AP1\0` |
| `+0x04` | 2 | `CNT`（写手节流/行号） |
| `+0x06` | 2 | `FLAGS` bit0 S / bit1 D / bit2 C（写出后清低 3 位） |
| `+0x08` | 24 | S 记录 obj/ctx/filter/(flag<<8\|mode)/out/+0x38 |
| `+0x20` | 20 | D 记录 obj/out/B/M/D_CNT |
| `+0x34` | 20 | C 记录 C_OBJ/C_DIRTY/C_FRAMEOUT/C_LIST/C_CNT |
| `+0x48` | 4 | **CC 计数（H-CC 唯一写点）** |
| `+0x4C` | 2 | `S_CNT`（H-S 递增；H-CC 不再触碰） |
| `+0x50` | 144 | 对象表 6 槽 × 24 B（**只有 H-S 写**，且只对白名单 filter） |
| `+0xE4` | 2 | 对象表环形索引 ROT |
| `+0xE8..+0xFB` | 20 | 写手派生缓存（S/D/X/CC/VN） |
| `+0xFC` | 4 | **CC_DST**（t189 新址） |
| `+0x100` | 4 | **CC_OUT**（t189 新址） |
| `+0x104` | 12 | **filter 白名单** 3×u32 = `01020068 / 0101006C / 01010077` |

## 4 记录（EXIF `0x61894CA4`，96 B，一行 88 字符）

```
AP1 n=00 S=0 D=0 O=00000000 F=00000000 B=00000 M=0000 C=00000000 X=2 CC=0000 P=00000000
```

| 字段 | 来源 | 语义 |
| :-- | :-- | :-- |
| `n` | D_CNT | 第几次写出（节流 `(CNT&1)==1` 才真正写） |
| `S` / `D` | FLAGS bit0/bit1 | 上一次写出之后是否命中过 selector / bit16 钩 |
| `O` | S.out | ART selector 记录的 out |
| `F` | C_FRAMEOUT | C 钩看到的帧 out |
| `B` | D.B | `u32[out+8] & 0x10018`（bit16 是否置 + bit3） |
| `M` | D.M | `u16[out+0x3C4]`（mask） |
| `C` | C_DIRTY | 真 dirty 字 `*(*(obj+8))` |
| `X` | 派生 | `1` = O==F 且都非 0；`0` = 不等；`2` = 有一侧为 0（不可判） |
| `CC` | D_CCCNT(+0x48) | **consumer 入口计数**（4 位 hex；不是指针） |
| `P` | D_CCD(+0xFC) | **CC_DST 低 32 位**（8 位 hex；不是计数） |

## 5 门禁（全部实跑，2026-11-26）

| 门 | 命令 | 结果 |
| :-- | :-- | :-- |
| model | `python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN` | `MODEL_OK`（14 预测 / 6 observables） |
| 容器/锚点 | `python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN` | `[OK ]`，m0 原厂未改 |
| 插入正确性 | `python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json` | `[ALL PASS]`（5 insert + 5 reach） |
| 钩编码 | `python tools/patch_check.py --jump <site> <dest> --blob .tmp/t189/payload.bin` ×5 | 5/5 `[PASS]` |
| 桩区 | `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B97F8 --need 194`（其余 4 个同） | 5/5 `STUB_OK`（段 3，余量 456,656–457,216 B） |
| 段外改动 | `python tools/second_verify.py build/HSL_ARTP01B.BIN --base stock/… --allow build/HSL_ARTP01B.allow.json` | `PASS（block=0, warn=0）`，相对基线 56 段 / 833 B 全在白名单；tone 槽无改动 |
| 能力 | `python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN` | `CAPS_OK 5/5`（block0 833 B / 56 runs，6 个白名单范围） |
| 旧档回归 | `python tools/verify_caps.py --pkg hsl_artp01 --bin build/HSL_ARTP01.BIN` | `CAPS_OK 5/5`（旧包/旧档未改） |
| libsim | `python tools/verify_hsl_artp01b_sim.py` | **180/180**（12 用例），sidecar 已写 |

## 6 libsim 用例（合成上下文；证据等级=纯模拟）

| 用例 | 断言要点 |
| :-- | :-- |
| `static` | 5 个钩字节 = `DC disp` + 填充；5 桩非空且 `f8fee8` 开头；H-S 含 filter 表立即数与循环；H-CC 含 `+0x48/+0xFC/+0x100` 写、**不含** `+0x4C/+0x50` 写；模板含 ` CC=`/` P=`；data magic；filter 表三值；代码区无 publisher/fileif/uploader 立即数 |
| `hs_hit` | 白名单 filter：S 记录 6 字段、FLAGS.bit0、S_CNT+1、CC 计数与 CC_OUT 保持 0、对象表 slot0 六字段、ROT→1；stock 输出 `a2=obj/a1=ctx/d0=flag` |
| `hs_miss` | 非白名单 filter（0xDEADBEEF）：S_CNT+1、S 记录写了，但 ring slot 保持标记 `0xA5A5A5A5`、ROT 不变 |
| `hs_miss_then_hit` | **同一镜像两连 H-S**：第一次 0xDEADBEEF miss（ring/ROT 不动、S_CNT S+1），第二次以第一次留下的 data 区为初始状态、filter 换 0x01020068 命中 —— S_CNT=S+2、ring slot0 写入第二次六字段、ROT 0→1、S 记录属第二次、slot1/CC 计数/CC_OUT 未动；再跑写手得整行 `AP1 n=01 S=1 D=0 O=61E03000 … X=2 CC=0000 P=00000000` |
| `hs_then_hcc` | 先跑 H-S 再跑 H-CC（把 H-S 的 data 区整体灌入）：S_CNT 仍 1、对象表 6 槽仍 `[obj,0,0,0,0,0]`、CC 计数=1、CC_DST/CC_OUT 正确 |
| `hcc_hit` | 预置 S_CNT=0x1234、slot0 与末槽标记：跑完 S_CNT/slot0/末槽全不变；计数 1；DST/OUT 落在新址；`(0,SP)` 仍写 dst |
| `hd_hit` / `hc_hit` | 记录字段与 stock 输出寄存器（H-D 的重放 call 在测试副本里换成同帧 `ret`） |
| `w_line` | 计数 3、DST=`0x61E05000`：整行 `… CC=0003 P=61E05000`，96 B，`d0=a0+0xBC`，FLAGS 低 3 位清零 |
| `w_x0` | O≠F → `X=0` |
| `w_throttle` / `w_bad` | `(CNT&1)!=1` / magic 坏 → 只拷模板 |

## 7 与 P0.1 的差异（相对旧包的可见变化）

1. 桩地址整体后移：H-D `0x26C0→0x26D0`、H-C `0x2740→0x2750`、H-CC `0x27C0→0x27D0`、HW `0x2820→0x2830`；
   钩字节随 `disp` 改变（`hsl_artp01` 旧 caps 档因此不适用于本包，另立 `hsl_artp01b` 档，旧档保留）。
2. H-S 变长 170→194 B（filter 门控），H-CC 53→55 B。
3. 模板 76→88 字符（新增 ` P=`），EXIF 仍 96 B。
4. `CC=` 语义从「DST 低 4 位 hex」改为「计数」——**旧包读出的 CC 不能与本包对比**。

## 8 未证 / 边界

1. 全部证据来自 libsim 与静态检查，**没有真机数据**；合成上下文（obj/ctx/list 指针）不是真实 ART 对象。
2. filter 白名单来自 t182 审计的静态结论（3 个值）；真机上是否还有别的 ART selector filter 未证。
3. H-S 门控依赖数据区 `+0x104` 的表；若数据区被踩坏（magic 校验只在写手做），门控会失效——探针可容忍，但读出的对象表不可信。
4. H-CC 计数是 u32 无饱和；4 位 hex 显示在高频下会回绕（真机 consumer 频率未知）。
5. `P=` 只取低 32 位；高 32 位（若有）未记录。
6. 本包不改 tone/矩阵/色度，也不写 `0x9E00xxxx` 窗口；真机仍可能因其它原因不触发（U1/U2 待真机回答）。

## 9 复现

```bash
python tools/build_hsl_artp01b.py --dry-run     # 只算尺寸/地址
python tools/build_hsl_artp01b.py               # 写 build/HSL_ARTP01B.BIN + allow + check
python tools/verify_hsl_artp01b_sim.py          # libsim 12 用例 + sidecar
python tools/model_gate.py --pkg build/HSL_ARTP01B.BIN
python tools/audit_beta_pack.py build/HSL_ARTP01B.BIN
python tools/patch_check.py --run build/HSL_ARTP01B.BIN .tmp/hsl_artp01b/hsl_artp01b_check.json
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B97F8 --need 194
python tools/second_verify.py build/HSL_ARTP01B.BIN \
    --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_ARTP01B.allow.json
python tools/verify_caps.py --pkg hsl_artp01b --bin build/HSL_ARTP01B.BIN
```

## 11 t194 修订（2026-11-26，未改固件代码）

t190 审核判 F4 未满足（原 `hs_miss` 只跑一次 miss；`hs_then_hcc` 是数据级组合），F5 为 model 元数据过期。本次修订：

1. `tools/verify_hsl_artp01b_sim.py` 新增 `hs_miss_then_hit`：同一镜像上连续两次 H-S（第二次以第一次写出的 data 区为输入并换白名单 filter），断言 S_CNT=S+2、ring slot0 = 第二次六字段、ROT 0→1、S 记录属第二次，随后跑写手得 `S=1`/`CC=0000`/`X=2`（H-C 未跑 ⇒ C_FOUT=0 ⇒ X=2）。用例总数 11→12，断言 158→180。
2. `build/HSL_ARTP01B.model.json`：`notes.status` 改指本包（此前仍写 `build/HSL_ARTP01.BIN`）、`notes.layout` 改为 194/0x2600·88/0x26D0·79/0x2750·55/0x27D0·232/0x2830·DEC2 0x2918·HX 0x2931·TBL 0x2954、`notes.sha256`/`notes.exif_template` 更新，`audit_response.F4` 与 `verified_by.libsim` 改为 12 用例/180 断言，`deviations` 补 D6/D7/D8。
3. **包字节未变**：重新构建（`tools/build_hsl_artp01b.py`）后 `build/HSL_ARTP01B.BIN` sha256 仍为
   `54b2069c15d9b86a45f4f101eba43ec66b693a8e6bdac12c4dd514296dc4cb4c` —— 本次只加模拟器证据与元数据，没有改桩代码，
   所以不存在“新 sha”；报告如实记录这一点。

## 12 t198 修订（2026-11-26，未改固件代码）

t195 审出 F1：§11 的 `hs_miss_then_hit` 实际是**两次独立 `em10_run` 的数据拼接**
（`p2[bld.DATA] = bytes(d1)`），不是同一 CPU 连续执行。t198 用 trampoline 补了真正的同进程两连：

1. 新增 `.tmp/t198/tramp_two_hs.py`：在 **sim 用的 payload 副本**里把 H-S 桩尾 jmp
   （`0x605F26BD`，包内仍指向 `RES_HS 0x604B9800`）改指 `0x605F2C00` 的 36 B trampoline；
   第一次 miss 后 trampoline 把 `A0` 换成 `OBJ2`（`filter=0x01020068`）并 `jmp 0x605F2600` 再进桩，
   第二遍结束后 `jmp RES_HS`。两次之间无 harness 干预，第二次直接沿用第一次写出的 data 区。
2. 断言 20/20：`S_CNT=S+2`、`ROT 0→1`、ring slot0 = 第二次六字段、`slot1`/`+0x48`/`+0x100` 未动、
   S 记录属第二次、trampoline 状态字节 = 2；随后用该次 data 区跑写手得
   `AP1 n=01 S=1 D=0 O=61E03000 F=00000000 B=00000 M=0000 C=00000000 X=2 CC=0000 P=00000000`。
3. `build/HSL_ARTP01B.model.json`：D8 改为「同一进程连续两次 H-S」，新增 D9（trampoline 只改 sim 副本），
   `audit_response.F4` 重写，`verified_by.libsim.trampoline_two_hs` = 20 断言，`notes.status` 同步。
   **包字节未变**（sha 仍 `54b2069c…cb4c`）；verifier 的 12 用例/180 断言保留为数据级回归。
4. 详见 `docs/color/HSL-P01B-TWO-PASS-TRAMPOLINE.md`。
