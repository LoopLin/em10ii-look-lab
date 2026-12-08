# T0bA 构建报告（attempt 8）— tone-only apply 落地版

状态：**已构建 `build/T0bA.BIN` 并通过五门 + `verify_caps --pkg p4t0a` + libsim 九用例**。
t71 增补：新增 `commit_short` / `commit_short_k1` / `commit_short_repair` 三个用例并据实测改写 §1/§3/§5/§8；**包字节未变**（sha256 仍是 `61cb6bf0…`），故五门结果沿用并已复跑确认。
证据分级：本次实测（mkpatch 产物逐字节 / libsim 690 万级指令 / 门禁工具输出）。未刷机、未写卡、未改 `stock/`。

## 1 结论（一句话）

T0bL 的生成器里把 P4TEST 阶段 2 换成 **356 B 的 tone-only apply 单段**（`0x605F2470..0x605F25D4`，内含 47 B 共享 CRC-32 子程序 + 309 B 主体），桩 996 B（`0x605F2610..0x605F29F4`）、数据 272 B 不动；**先整段校验卡上 640 B 载荷的 CRC-32，通过才把其中前 512 B tone 逐字节写入 `0x605DAF44+slot*0x200`**；**预检侧的失败（头坏/短读/CRC 不符/槽越界/无卡/哨兵）确实一张表不写、只记失败码**，但**提交阶段的短读是 fail-stop 而非 fail-closed**：表会留下前 k−1 个 32 B 块的新值（实测见 §3.1），靠下一次成功触发整片覆盖修好。记录 96 B（`T=1 M=0 Q=0`、`D=P4A`）。

```
build/T0bA.BIN   69,599,232 B
sha256           61cb6bf047c587423f46193ee7dabb897be7c8ba2e9217ab614e7eef6448f820
零区使用          1628 B / 1684 B（0x605F2470..0x605F2B10），余 56 B
```

## 2 段位表（allow 的 5 段）

| 段 | 地址 | 长度 | 内容 |
|---|---|---|---|
| hook | `0x604F8F4E..0x604F8F56` | 8 B | `dc c2 96 0f 00` = `jmp 0x605F2610` + 3 B 零 |
| apply | `0x605F2470..0x605F25D4` | **356 B** | ACRC `0x605F2470..0x605F249F`（**47 B**，共享 CRC-32，poly `0xEDB88320`）+ APMAIN `0x605F249F`（**309 B**） |
| sentinel | `0x605F2600..0x605F2604` | 4 B | `EF BE AD DE` |
| stub | `0x605F2610..0x605F29F4` | **996 B** | 主桩 + HEX1/HEX2/HEX4/HDEC2/SETE 五个子程序 |
| data | `0x605F2A00..0x605F2B10` | 272 B | CTRL / `A:\SELECT.TXT` / `A:\LOOKS1.BIN` / 头 64 B / 槽表项 32 B / U / A / N / 模板 |

- `patch_check` 的两条插入：`0x604F8F4E → 0x605F2610`、桩尾 `0x605F297E`（`dc d8 65 f0 ff`）`→ 0x604F8F56`。
- 与 T0bL 相比**省掉**：P4TEST 阶段 2（101 B 前置段）、独立 CRC 前置段（86 B）、`D_PP4T`/`D_STAT`/`D_SENT` 三个数据槽（数据区仍是 272 B，空出的位置给 `D_A`/`D_N`）。
- 零区余量 **56 B**（`0x605F25D4..0x605F2600` 44 B + `0x605F2604..0x605F2610` 12 B），未用。

## 3 apply 流程（356 B，无栈帧）

1. **入口**：桩先 `fclose` 掉 LOOKS，再 `call 0x605F249F,[d2,d3,a2,a3],0x14`；`a2` 在段内自增成 IOBUF 基址（`DATA+0x3C`）。
2. **open**：`fopen(a2-0x24 = "A:\LOOKS<F>.BIN", "r")`，失败 → `d0=0, d1=3` 返回（桩记 `E=03`）。
3. **跳载荷**：`d2 = payload_off >> 5`（**重新 open 后 POS=0，所以是 `0x140>>5 = 10`**），10×32 B 读丢弃。
4. **预检遍**：**20 块 × 32 B = 640 B**（`0x280` 整段：tone 512 + 矩阵 18 + 色度 100 + 保留 10）逐块读入 IOBUF 并调 ACRC 累加 CRC-32（`d3` 初值 `0xFFFFFFFF`，末尾 `not d3`）；与槽表项 `payload_crc32`（`SLT+0x18`）比对 → 不等或任一块短读即 `close`、`d0=0, d1=0x0C` 返回，**一张表不写**。
5. **提交遍**：`close` 后重新 `open`、再跳 10 块，然后 **16 块 × 32 B = 512 B** 读入 IOBUF 并逐字节写入 `0x605DAF44 + ((L-1)<<9)`（`movbu (a2),d0 / movbu d0,(a1)`，每块 `add 1,a2` ×32 之后 `sub 0x20,a2` 复位）。提交阶段任一块短读 → `d0=0, d1=0x0E`，**此时前 k−1 块已经落盘、不可回滚**（实测见 §3.1）。
6. **成功**：`d0=1`，`U=CRC&0xFFFF` 由桩写入记录（`a2+0x64`）。

体积账：预检 20 块与提交 16 块共用同一个 32 B IOBUF（`DATA+0x3C`），不额外要缓冲；apply 全程只用 `d2/d3/a3/a1/a0`，**不占栈**（`SP` 只在 `call` 的 frame 上临时下移）。

### 3.1 提交阶段的失败窗口（t61 的 F1，本次实测）

注入方式：`.tmp/t60/sim_t0ba.py` 的 mock `fread` 在“从 payload 起读到的第 20+k 个 32 B 块”（= 提交第 k 块）只返回 16 B（`cshort=k`），其它行为不变；tone 窗口 `0x605DAF00:0x1000` 全量对拍。

| 用例 | 注入 | 记录 | tone 表实测 |
|---|---|---|---|
| `commit_short` | 提交第 5 块短读 | `E=0E A=0 R=000 U=D481`（其余同成功路径） | **前 4 块 = 128 B 已是新值**，其余 384 B 仍是旧表；槽外 0 B 改动（`changed=116 == inside slot`，12 B 与旧表同值属数据巧合） |
| `commit_short_k1` | 提交第 1 块短读 | `E=0E A=0 R=000 U=D481` | **0 B 写入**（表完全没变）——k=1 时表现与 fail-closed 一致 |
| `commit_short_repair` | 以 `commit_short`(k=5) 的残留表为起点，无故障再触发 | `A=1 R=512 E=00` | 512 B **逐字节等于载荷**（0 B 差异）→ 下一次成功触发整片覆盖 |

结论：`E=0E` 是**部分写**窗口，窗口 = (k−1)×32 B，最好 0 B（k=1）、最坏 480 B（k=16）。本包**不回滚**（做不到，见 §7.8），风险与恢复见 §8.5。`U=D481` 说明预检已通过、`U=` 记的是"校验过的载荷 CRC"，不表示写表成功（写表是否完整只看 `A=`/`R=`）。

## 4 记录格式（`0x61894CA4`，96 B 右补空格）

```
T0bA F=. H=. C=. X=........ L=. K=.. P=. S=.... G=. E=.. U=.... R=000 A=. N=.. T=1 M=0 Q=0 D=P4A
```

| 字段 | 口径 |
|---|---|
| `F=` | 家族（`SELECT.TXT` 内容 `1`/`2`；缺省 0 = 家族 1） |
| `H=` | 头结构位（7 项：`EM10/LK01`/ver 1/hsize 0x40/slots 4/slot_size 0x280/payload_off 0x140/file_size 0xB40） |
| `C=` | **头 CRC 位**（与 `0x24` 处 u32 相符）；**不是色度** |
| `X=` | 头 CRC，**8 位十六进制**；`C=0` 时 `00000000` |
| `L=` | 槽号 1..4（0 = 未知） |
| `K=` | 槽表项 `look_id`（十六进制；LOOKS1/2 = 01/02/03/04） |
| `P=` | 盘符序号 0..5（`A`..`F`） |
| `S=` | 触发计数（饱和 4 位十六进制） |
| `G=` | 同一张重复进入位（1 = 首拍） |
| `E=` | 失败码，见 §5 |
| `U=` | 该槽 `payload_crc32` 低 16 位；**预检通过后就有值**（所以 `E=0E` 时 `U=D481` 表示“校验过、但没写完”），预检失败/未跑为 `0000` |
| `R=` | 提交字节数：`512` / `000` |
| `A=` | apply 成功位 |
| `N=` | **tone 池槽号 22..25（十进制，= 21+L）**；本报告定义，t58/设计文档里没有这个记法 |
| `T=1` | tone 已写 |
| `M=0` | 矩阵未写 |
| `Q=0` | 色度未写 |
| `D=P4A` | 包标记（**3 字符**；上一版报告/模型写的 `P4TA` 是笔误，已统一为 `P4A`） |

## 5 失败码

| E | 含义 | 写表？ |
|---|---|---|
| `00` | 成功（`A=1 R=512 N=22..25`） | 是（512 B tone） |
| `02` | 六个盘符都没打开 LOOKS*.BIN | 否 |
| `03` | apply 第二次 `fopen` 失败 | 否 |
| `09` | 头短读（<64 B） | 否 |
| `0A` | `payload_len!=0x280` 或 `payload_off+0x280>0xB40` | 否 |
| `0B` | `default_slot>=4` 或槽表项短读 | 否 |
| `0C` | 预检短读 / 载荷 CRC 不等 | 否 |
| `0D` | 头结构位不符 或 头 CRC 不符（**新增的 fail-closed 闸**：T0bL 只记 `H=`/`C=`，T0bA 不再放行） | 否 |
| `0E` | 提交阶段短读 | **部分**：前 k−1 个 32 B 块（实测 k=5 → 128 B、k=1 → 0 B），不可回滚；下次成功触发整片覆盖 |
| `EE` | 哨兵 `0x605F2600 != 0xDEADBEEF` | 否（且不发任何 fileif 调用） |

## 6 门禁与模拟结果（全部本次实测）

| 门 / 工具 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/T0bA.BIN` | `MODEL_OK T0bA.model.json 预测 7 条 / 可读出 7 个` |
| model_gate（模型） | `python tools/model_gate.py --model build/T0bA.model.json` | `MODEL_OK` |
| audit_beta_pack | `python tools/audit_beta_pack.py build/T0bA.BIN` | `[OK ]`（容器/校验和/锚点；矩阵原厂 `m0` 未改） |
| patch_check | `python tools/patch_check.py --run build/T0bA.BIN .tmp/t60/t0ba_check.json` | `[ALL PASS]`（两条插入 + 线性可达） |
| check_stub_region | `--target 0x605F2610 --caller 0x604F8F4E --need 996` | `STUB_OK`（段 3，余量 457200 B） |
| check_stub_region | `--target 0x605F2470 --caller 0x605F2610 --need 356` | `STUB_OK`（段 3，余量 457616 B） |
| second_verify | `--base stock/… --allow build/T0bA.allow.json` | `PASS`（block=0 warn=0；相对基线 **104 段 / 1330 B**，全在 allow 5 段内；tone 槽：无被改动） |
| verify_caps | `--pkg p4t0a --bin build/T0bA.BIN` | `CAPS_OK 5/5`（新增 p4t0a profile） |
| libsim | `python .tmp/t60/sim_t0ba.py` | 9/9 用例 `breakpoint`，记录逐字符等于 golden，`closed=true`（6 个正常/失败路径 + 2 个提交短读 + 1 个修复） |

libsim 九用例（`.tmp/t60/sim_t0ba.py` → `build/T0bA.BIN.sim.json`，schema `em10fw/p4t0a/sim/1`，镜像 = `build/T0bA.BIN` 解码后的 block 0，`LOOKS1.BIN` 真文件 2880 B 预置在 `0x605F3000`，tone 窗口 `0x605DAF00:0x1000` 映射出来比对）：

| 用例 | 注入 | 记录（golden = 实测） | 检查 |
|---|---|---|---|
| apply_ok | 无 | `T0bA F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=1 E=00 U=D481 R=512 A=1 N=22 T=1 M=0 Q=0 D=P4A` | 5/5：breakpoint、记录、tone 512 B 逐字节等载荷、改动全在槽内、`A=1 N=22` |
| header_bad | 破坏 magic | `F=1 H=0 C=0 X=00000000 L=0 K=00 P=0 S=0001 G=1 E=0D U=0000 R=000 A=0 N=00 …` | 4/4：tone 窗口 **0 B 变化** |
| short_read | 预检某块只给 16 B | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 … E=0C U=0000 R=000 A=0 N=00 …` | 4/4：CRC 预检未过，tone 0 B 变化 |
| missing_file | 所有 LOOKS 打开失败 | `F=1 H=0 C=0 X=00000000 … P=6 … E=02 …` | 4/4 |
| slot_oob | `default_slot=5` + 重算头 CRC | `F=1 H=1 C=1 X=E04F242E L=0 K=00 … E=0B …` | 4/4 |
| sentinel_cleared | 哨兵清零 | `F=0 H=0 C=0 X=00000000 … E=EE …` | 5/5：mock 读位置仍为 0（**一次 fileif 都没发**） |
| commit_short | 提交第 5 块 `fread` 只回 16 B | `F=1 H=1 C=1 X=7B606F69 L=1 K=01 P=0 S=0001 G=1 E=0E U=D481 R=000 A=0 N=00 …` | 5/5：已写块数 == 4（128 B 新值）、其余仍是旧表、槽外 0 B |
| commit_short_k1 | 提交第 1 块短读 | 同上（`E=0E U=D481 R=000`） | 5/5：已写块数 == 0（**表完全没变**） |
| commit_short_repair | 从 k=5 的残留表再触发一次 | `… E=00 U=D481 R=512 A=1 N=22 …`（= apply_ok 记录） | 4/4：512 B 逐字节等于载荷（0 B 差异）、槽外 0 B |

`apply_ok` 的 tone 窗口统计：`changed=500, inside slot=500` —— 载荷 512 B 里有 12 B 与镜像里原表同值，属数据巧合；断言写成「改动字节数 == 槽内字节数」+「槽内容逐字节等于载荷」，比「恰改 512 B」更严谨。

## 7 与裁决/上游的偏差（逐条）

1. **A1 三段布局（170 + 123 + 96 B）不成立，改成单段 400 B 内的 356 B**：A1 的 seg2 `0x605F2A35..0x605F2AB0`、seg3 `0x605F2AB0..0x605F2B10` **压在 apply 自己要读的数据上**（`D_SEL 0x2A38`、`D_HDR 0x2A3C..0x2A7C`、`D_SLT 0x2A7C..0x2A9C`、`D_U 0x2AA0`、`D_SLOTIDX 0x2AAC`，以及必须在 `0x2AB0` 常驻的 96 B 模板），加上「`0x2AB0..0x2B10` 必须是可执行代码」这条硬约束，A1 实际可用只剩 ≈96 B，装不下 123 B。改为：**T0bA 的 model 里 `R=512`（提交字节数），不再需要 P4TEST 阶段 2**，于是 T0bL 的 `0x605F2470..0x605F2600`（101 B 前置段 + 43 B 孔 + 86 B CRC 前置段 = 400 B 连续）整体腾出，apply 落在 `0x605F2470..0x605F25D4`；原独立的 CRC 前置段取消，桩改用 apply 段首的 ACRC（顺带省 86 B）。
2. **640 B 预检而不是 512 B**：LOOKS 槽表项的 `payload_crc32` 覆盖整个 `0x280` 载荷（tone 512 + 矩阵 18 + 色度 100 + 保留 10），不是 512 B。实测 `build/LOOKS1.BIN` 四个槽：`0x2571D481`/`8F…`/… 全部等于 `zlib.crc32(640 B)`。所以预检读 20×32 B，提交只写 16×32 B。
3. **跳数 `= payload_off>>5`**：apply **重新 open** 后 POS=0，探针版沿用的 `(payload_off-0x60)>>5`（承接桩的句柄）在这里是错的；`(0x140)>>5 = 10`。
4. **AM33 `call`/`ret` 的 frame 语义**：`frame` 是**被调用者压栈的字节数**（mask 里各寄存器 + RA），`frame=0x00` 什么都不压，被调用者的 `ret` 退回 `MDR`（最近一次 call 的返回地址）→ 会跳回调用点的上一层。所以跨段调用必须成对对称：apply 入口 `call PH_AP,[d2,d3,a2,a3],0x14` ↔ apply 的 `ret [d2,d3,a2,a3],0x14`；ACRC `[a2,a3],0x0C` ↔ `ret [a2,a3],0x0C`。实测帧矩阵（`.tmp/t60/frame_test2.py`）：`frame 0x10/0x08/0x04/0x00` → `SP-0x10/-0x08/-0x04/0`。
5. **记录字段口径**：`C=` 仍是头 CRC 位（不重命名），色度用新的 **`Q=0`** 表示；`X=` 8 位、`R=` 三字符、`D=P4A`。
6. **`N=`**：本包定义为 tone 池槽号（21+L，十进制 22..25）。实现上让桩把 `0x22..0x25`（BCD）写进 `D_N`，由既有 `HEX2` 子程序印成 `22`..`25`，**零代码增量**。
7. **修掉的真实 bug**：apply 提交循环的指针复位写成 `sub 0x3C,a2`（应为 `sub 0x20,a2`，因为 a2 已经是 `DATA+0x3C` 的 IOBUF 基址）。每块多退 0x1C，16 块下来 a2 一路退到 `DATA`，`fread` 把载荷写进数据区、再写进**桩自己的代码**（`0x605F2890` 一带），执行到 `0x605F289B` 时取指失败 → `memory_fault addr 0x2D2`。定位方法：跑完把映射区内存 dump 出来对比代码字节；`--poke` 打补丁毫无效果正是因为它根本不是静态字节问题。

8. **没有把提交短读做成真 fail-closed（F1 保留）**：回滚需要「写之前把旧 512 B 存下来」或「写失败时用旧副本还原」，两者都要 512 B 影子缓冲或一份 journal；本包零区只剩 **56 B**（`0x605F25D4..0x605F2600` 44 B + `0x605F2604..0x605F2610` 12 B），且 t59 已判死「加 640 B/512 B 缓冲」与「扩到 `0x605DECC5`」。按 t71 的约束，不做扩区、不加缓冲 → **保留 fail-stop**，改为把窗口量化（§3.1）+ 明确恢复路径（§8.5）。也曾考虑“提交失败后在同一触发内重开重写一次”的重试：它只降低概率、不改语义，白改代码还会动包哈希，故不做。

## 8 未证清单（刷机前必须收）

1. **APP1 在曝光之后 ⇒ 只对下一张生效**：取自 t58/t59 的静态链，无真机复核；验收第 ① 条必须按**第二张**判定。
2. **`0x605F2470..0x605F2600` 在 stock 里确实是死区**：来自 T0bL 自己的零区判定 + `second_verify` 的 `DEAD_ZONES`；本包相对基线在该区有改动（属 allow），但没有真机「跑一整天不炸」的证据。
3. **tone 表 `0x605DAF44+slot*0x200` 就是下一张取用的那张**：来自 t58 的指针表 imm32 交叉引用（`0x60600920` 的 `g11/g12/g13`），无真机读回。
4. **`0x2B10` 起是活表**：只做了「没写」的约束与 `second_verify` 的段检查，没证明写它会怎样。
5. **提交阶段短读（`E=0x0E`）会留下半张表（fail-stop，已实测，不是 fail-closed）**：libsim 已注入（§3.1）：k=5 → 前 128 B 新值、其余旧表；k=1 → 0 B。真机风险：下一张会用**新旧混合的 tone 表**（曲线可能既非旧 look 也非新 look），直到下一次成功触发；恢复=**再触发一次**（`commit_short_repair` 实测整片覆盖），不需要拔卡或重刷。未证：真机断卡/掉电的落盘粒度（是否 32 B 边界）、以及混合表在 ISP 上的实际观感。
6. **640 B 预检含 10 B 保留字节**：若某个 LOOKS 生成器把保留区写成非零值，CRC 会过、行为未证（失败方向是 `E=0C` 不写表，属 fail-closed）。
7. **`N=` 的语义**是本报告新增口径，未与任何既有文档对齐。
8. **`0x604F8F4E` 钩点每帧只跑一次**（`READ_DONE` 位）——依赖 T0bL 既有行为，未在本包重新验证。

## 9 复现

```bash
cd /g/em10fw
PYTHONIOENCODING=utf-8 python .tmp/t60/build_t0ba.py                       # 重新生成 BIN/allow/check
python tools/model_gate.py --pkg build/T0bA.BIN                            # MODEL_OK
python tools/audit_beta_pack.py build/T0bA.BIN                             # [OK ]
python tools/patch_check.py --run build/T0bA.BIN .tmp/t60/t0ba_check.json  # [ALL PASS]
python tools/check_stub_region.py --target 0x605F2610 --caller 0x604F8F4E --need 996
python tools/check_stub_region.py --target 0x605F2470 --caller 0x605F2610 --need 356
python tools/second_verify.py build/T0bA.BIN --base stock/OLY_E_120_1400_0000_0000.BIN \
       --allow build/T0bA.allow.json                                       # PASS block=0 warn=0
python tools/verify_caps.py --pkg p4t0a --bin build/T0bA.BIN               # CAPS_OK 5/5
PYTHONIOENCODING=utf-8 python .tmp/t60/sim_t0ba.py                         # 9/9 用例（含 commit_short/k1/repair）
```

## 10 未做

未刷机、未写 SD 卡、未改 `stock/`、未改任何既有产物（`build/T0bL.*` 保持原样）。t71 只改了模拟器与报告/模型：`build/T0bA.BIN` 与 `build/T0bA.allow.json` **字节未变**（sha256 `61cb6bf0…`），五门已复跑确认。`build/T0bA.BIN` 只是候选包，不是可刷镜像的验收结论。
