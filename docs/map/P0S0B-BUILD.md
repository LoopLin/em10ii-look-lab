# P0S-0B 构建报告：键码入口只记录探针（零 fileif）

状态：**离线构建 + 门禁完成，未写卡、未刷机、未推送**。结论：产物可申请上卡做「半按是否
拿到 0x100 键码」的单一真机判别；`patch_check --reach 0x601800D4 0x60180164` 这条门**实测
FAIL**（见 §6.3），原因是该门对「函数入口钩」不适用，不是补丁问题——请队长按 §6.3 的口径决定
是否接受替代证据（§6.2 的调用者普查 + §6.1 的钩跳校验）。

## 1 产物

| 文件 | 说明 |
| --- | --- |
| `build/P0S0B.BIN` | 69,599,232 B，sha256 `9d47f519762c892f6fd3070241d7fe54c087bc3da7efb4b2491e7a511f6b65e7` |
| `build/P0S0B.allow.json` | 5 段允许区（hook_key / code_key / hook_app1 / code_app1 / data） |
| `build/P0S0B.model.json` | P0S-0B 模型：6 条预测 / 8 个 observables |
| `build/P0S0B.BIN.sim.json` | libsim 6 用例 / 26 检查，`rc=0`，schema `em10fw/p4s0b/sim/1` |
| `.tmp/t91/build_p0s0b.py` | 生成器（从 stock 重建；可重跑） |
| `.tmp/t91/sim_p0s0b.py` | 仿真器（两段链：key 钩 → APP1 钩） |
| `.tmp/t91/add_p4s0b.py` | `tools/verify_caps.py` 的 p4s0b 档追加脚本（只增不改旧档） |
| `tools/verify_caps.py` | **追加** `P4S0B_CAPS` / `STUB_CHECKS_T0B0` / `cap_t0b0_layout`，`--pkg` 增加 `p4s0b` |

## 2 零区布局

| 段 | 地址 | 长度 | 预算 | 内容 |
| --- | --- | --- | --- | --- |
| hook_key | `0x60180164` | 5 B | stock `f1 d2 f8 9a 04` | 改成 `dc 32 ab 01 00`（jmp `0x6019AC96`） |
| code_key | `0x6019AC96..0x6019AD3F` | **169 B** | 584 B（段 1 实测全 0） | 环记录 + 0x100 latch + 复刻 stock 两条 |
| hook_app1 | `0x604F8F4E` | 8 B | stock `43 1c f1 d0 fa c0 bc 00` | 改成 `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） |
| code_app1 | `0x605F2470..0x605F25B8` | **328 B** | 400 B（段 3） | 记录格式化 + 96 B 拷贝 + HEX 助手 |
| data | `0x605F2A00..0x605F2B10` | 272 B | — | 哨兵 / 字段 / 8 条环 / 96 B 模板 |

尾跳：code_key `0x6019AD3A -> 0x60180169`；code_app1 `0x605F2556 -> 0x604F8F56`。
`0x605F2600..0x605F2674`（P40b 的 116 B）**逐字节等于 stock**，本包不装 P40b。
零区共改动 567 B / 25 段，全部落在 5 段白名单内。

## 3 为什么改钩点（t88 的结论）

t88 审核证明 `0x6018005D` 的 d0 是 **ADC 源位数/源索引**，不是 S1 键码，所以 P0S-0R /
P0S-0A 的判据（K=05）本身不成立。本包改钩 `0x60180164`——边缘事件构造器的入口：

```
0x601800D4  CD 90 00 C0 18   call 0x60180164,[d2,d3],0x18     ← 全镜像唯一 CD16 调用者
0x60180164  F1 D2            mov a0,d2                        ← 5 B 正好两条完整指令
0x60180166  F8 9A 04         movbu d2,(4,SP)
0x60180169  F1 D7            mov a1,d3                        ← 返回点
```

全镜像 CD16 扫描：目标 `0x60180164` 的调用者 **恰 1 处**（`0x601800D4`）；目标
`0x604F8F4E`（APP1 钩）的调用者 2 处（`0x604F8DF8` / `0x604FD5C4`）。另有 rel8 分支指向
`0x60180164` 的数量为 **0**，所以进入该函数只可能落在 `0x60180164` 上。

## 4 桩流程

### 4.1 code_key（段 1，169 B）

1. `add -0x30,sp`，保存 `d0/d1/d2/d3/a0/a1/a2/a3` 到 `(4..0x20,sp)`；
2. `a2 = 0x605F2A00`，校验 `(a2) == 0xDEADBEEF`，坏则直接进 `Lkrep`；
3. `SEQ++`；若 `N < 8`：按 `RINGPTR` 写一条 4 B `[seq][d0lo][d0hi][flags]`，`RINGPTR += 4`、`N++`；
4. 若 `d0 == 0x100` 且 `flags.bit0 == 0`：置 bit0、`movhu d0,(6,a2)`（K=0x0100）、
   `D = a0 & 0xFF`、`S = seq`；
5. `Lkrep`：恢复 8 个寄存器、`add 0x30,sp`、复刻 `mov a0,d2` / `movbu d2,(4,SP)`、
   `jmp 0x60180169`。

**包内 0 个 fileif 调用、0 个卡路径字符串**（verify_caps `t0b0_layout` + sim 的
`no_fileif_call` / `no_path_string` 双证）。

### 4.2 code_app1（段 3，328 B）

1. 复刻 stock 第一条 `mov a0,(28,sp)`；`add -0x20,sp`，保存 `d1/d2/d3/a0/a1/a2/a3`；
2. 哨兵坏 → 直接 `Lcopy`（原样拷模板，字段留 `.`）；
3. 否则 `a1 = 模板`，依次格式化 `H`(hexdig) / `K`(3 hex：高位内联 + hexbyte) / `D`(hexbyte)
   / `S`(hexword) / `N`(hexbyte)；
4. `Lcopy`：24 字把模板拷到 EXIF `0x61894CA4`；
5. 清环：`N=0`、`SEQ=0`、`RINGPTR=0x605F2A40`（K/D/S 留作证据）；
6. 恢复寄存器，`d0 = a0 + 0xbc`、`a0` 复原、`add 0x20,sp`、`jmp 0x604F8F56`。

## 5 记录格式

模板（96 B，右补空格）：`P0S0B H=. K=... D=.. S=.... N=..`

| 字段 | 含义 | 期望（首次 0x100） |
| --- | --- | --- |
| `H` | 是否见过 `d0==0x100`（latch） | `1` |
| `K` | 该消息的 d0（3 hex） | `100` |
| `D` | 该消息入口 `a0` 的低字节（stock 会 `mov a0,d2`） | 随现场变化（sim 用 `34`） |
| `S` | 该消息的 1 基序号 | `0001` |
| `N` | APP1 时环内条数（上限 8） | `01` |

没有 `E=`/`R=`/`U=`/`G=` 字段——本包没有任何可失败的文件操作，也没有上一代包的
payload CRC 校验。

## 6 门禁（全部实跑，输出如实记录）

### 6.1 通过项

| 门 | 命令 | 结果 |
| --- | --- | --- |
| model_gate | `python tools/model_gate.py --pkg build/P0S0B.BIN` | `MODEL_OK P0S0B.model.json 预测 6 条 / 可读出 8 个` |
| audit_beta_pack | `python tools/audit_beta_pack.py build/P0S0B.BIN` | `[OK ] len=69,599,232 hook=8414 m0=[275,-27,8,9,265,-18,15,29,212] t18%=584`（matrix 未改动） |
| patch_check --run（inserts） | `python tools/patch_check.py --run build/P0S0B.BIN .tmp/t91/p0s0b_check.json` | 两条 insert 均 `[PASS]`（见 §6.3 关于 reaches 的说明） |
| check_stub_region（key） | `--target 0x6019AC96 --caller 0x60180164 --need 169` | `STUB_OK` 段 1，余量 189,290 B |
| check_stub_region（app1） | `--target 0x605F2470 --caller 0x604F8F4E --need 328` | `STUB_OK` 段 3，余量 457,616 B |
| second_verify | `--base stock/… --allow build/P0S0B.allow.json` | `PASS（block=0, warn=0）`；相对基线 25 段 / 567 B；`tone 槽：无改动` |
| verify_caps | `--pkg p4s0b --bin build/P0S0B.BIN` | `CAPS_OK 5/5` |
| libsim | `python .tmp/t91/sim_p0s0b.py` | 6 用例 / 26 检查，`rc=0`，`fails []` |

`second_verify` 的 ctl 行：`0x60180164 jmp32 → 0x6019AC96（5B）`、`0x604F8F4E jmp32 →
0x605F2470（7B）`、`0x605F2527 rel8 → 0x605F2519（4B）`（最后一条是 code_app1 内的短跳）。

### 6.2 调用者普查（替代「从 caller 走到 insert」的证据）

- `0x60180164`：CD16 调用者 1 处 = `0x601800D4`；rel8 分支目标为它的 **0 处**。
- `0x604F8F4E`：CD16 调用者 2 处 = `0x604F8DF8`、`0x604FD5C4`。
- 因此「进入 key 函数必落在 `0x60180164`」由调用图确定，不依赖线性区间扫描。

### 6.3 **未通过项：`patch_check --reach 0x601800D4 0x60180164`**

```
[FAIL] 0x601800FC `blt (0x6018009b,PC)` 目标 0x6018009B：从这条分支可以跳过插入点 0x60180164
[FAIL] 0x60180113 `jmp 0x60180070` 目标 0x60180070：从这条分支可以跳过插入点 0x60180164
```

（`--run` 里的 `reaches` 条目同因，因此整体打印 `[SOME FAILED]`。）

原因：`check_reach(entry, insert)` 把 `[0x601800D4, 0x60180174)` 当成一条「线性路径」扫描，
而这段区间跨了**调用者的循环体**和**被调函数的序言**：

- `0x601800FC blt 0x6018009B` 与 `0x60180113 jmp 0x60180070` 都是**向后**跳回循环顶
  （`0x60180070`），它们既不跳过 `call 0x60180164`，也不越过插入点——它们只是让循环再转一圈；
- 对「函数入口钩」而言，「从 caller 线性走到入口」本来就不是可达性判据：入口只由 `call`
  进入（§6.2）。

**如实结论**：这条门按任务给的口径执行，实测 FAIL；它是门对钩型的误用，不是补丁缺陷。
替代证据：§6.2 的调用者普查（1 处调用、0 处 rel8 跳入）+ `verify_caps` 的
`stub_integrity`（钩字节 = DC、目标 = 桩首、尾跳 = 返回点）+ `second_verify` 的 ctl 行。
`patch_check --reach 0x604F8F4E 0x604F8F4E`（APP1 轻钩，线性路径）**PASS**。

## 7 libsim（6 用例 / 26 检查 / rc=0）

两段链：先跑 key 钩（`--pc 0x60180164 --breakpoint 0x60180169`，`D0=键码`、`D1=索引`、
`A0=0x61E20034`），把内存写回镜像；再跑 APP1 钩（`--pc 0x604F8F4E --breakpoint 0x604F8F56`），
读 EXIF 96 B。

| 用例 | 输入 | 记录 | 额外断言 |
| --- | --- | --- | --- |
| `press_ok` | d0=0x100 | `P0S0B H=1 K=100 D=34 S=0001 N=01` | latch bit0=1、K(u16)=0x0100、ring0=(1,0x00,0x01,0)、APP1 后环清、K/S 留证据 |
| `key_s2` | d0=0x101 | `H=0 K=000 D=00 S=0000 N=01` | latch 未置 |
| `key_menu` | d0=0x89 | `H=0 K=000 D=00 S=0000 N=01` | ring0=(1,0x89,0x00,0) |
| `second_press` | 两次 0x100 | `H=1 K=100 D=34 S=0001 N=02` | SEQ=02、S 仍 0001 |
| `sentinel_cleared` | 哨兵清 0 | 模板原文（字段全 `.`） | key 桩不写 N/flags |
| `ring_saturate` | 10 条，第 7 条 0x100 | `H=1 K=100 D=34 S=0007 N=08` | N 封顶 8、SEQ=10 |

每例另查：tone 窗口 4096 B **0 字节变化**；结构断言 `no_fileif_call`、`no_path_string`。

## 8 与任务口径的偏差

1. **U=/E=/R= 字段取消**：任务示例 `P0S0B H=1 K=100 D=.. S=.... N=..` 与本包一致；上一代
   P0S-0R 的 `E=00 R=16 U=D481` 来自「读 P4TEST 16 B」，本包**不读卡**，因此没有这三个字段。
2. **D 只在 latch 时写**：`D` 是首次 `d0==0x100` 那条消息的 `a0` 低字节；非 0x100 的键码只
   进环（环里同时有 d0 高低字节），所以 `key_s2` / `key_menu` 的记录是 `D=00`。
3. **S 是 1 基序号**，不是计数：第二次 0x100 不改 S。
4. **`patch_check --reach`（任务指定用 caller 0x601800D4）实测 FAIL**，见 §6.3。
5. **`tools/verify_caps.py` 被追加**（写范围只列 build/.tmp/docs，但任务要求 `--pkg p4s0b`）：
   `.tmp/t91/add_p4s0b.py` 只**新增** `P4S0B_CAPS` / `STUB_CHECKS_T0B0` / `STUB_TARGETS_T0B0`
   / `WHITELIST0_T0B0` / `cap_t0b0_layout`，并把 `p4s0b` 加进 `--pkg` choices 与映射；既有
   p4t0b / p4t0c / p4t0c2 / p4s0r / p4s0a 全部未改，回归仍 5/5。

## 9 未证清单

1. `0x60180164` 处的 d0 在**真机**上是否真是键码——本包就是去测这一条的；sim 只能证明
   「若 d0==0x100，则记录写成 K=100」。
2. 该函数在正常开机路径上是否会被调用（若一直没被调用，N=00、H=0、K=000，需等待拍照/半按）。
3. 「一次快门周期」内该函数的真实调用次数（sim 里是手工注入的 1 次/多次）。
4. `D`（a0 低字节）在真机上的取值范围与含义未解释，仅用作「stock 会用 a0 造 d2」的旁证。
5. 显影/录像/回放时是否也会走这个入口（未知；latch 每 boot 一次，最多多探一次，只读无副作用）。
6. 环与记录在 EXIF 里的时序：记录在**下一张**照片的 APP1 才落盘（本包设计如此）。
7. `0x604F8F4E` 的 2 个调用者（0x604F8DF8 / 0x604FD5C4）里哪一个是写照片 EXIF 的那条路径，
   未在真机上分辨。

## 10 真机操作与判据（未执行）

1. 写卡：把 `build/P0S0B.BIN` 按既有流程写卡（**本次未做**），保留 stock 备份。
2. 开机 → 半按对焦一次 → 拍一张照片（记录在**下一张**的 APP1 落盘，所以拍两张更稳）。
3. 取回照片，`exiftool -b -UserComment` 或直接看 `0x61894CA4` 起 96 B：
   - `H=1 K=100`：0x60180164 处 d0 确实是 S1 键码 → **本钩点成立**，可用于后续真正的
     LOOKS/apply 探针；
   - `H=0 K=000 N>=1`：入口被调用了，但 d0 不是键码 → 再往上找入口；
   - `N=00`：该入口在这条路径上根本没被调用 → 换路径。
4. 判据：记录出现 + 相机不重启 + 照片可解码。若半按后 1 s 内无对焦/无记录，视为未命中。
5. 回滚：重新写 stock（或只回写 5 B + 8 B 两处钩），并用
   `second_verify --base stock --allow build/P0S0B.allow.json` 对照。

## 11 复现

```bash
python .tmp/t91/build_p0s0b.py                       # -> build/P0S0B.BIN + allow + check
python .tmp/t91/sim_p0s0b.py                         # -> build/P0S0B.BIN.sim.json
python tools/model_gate.py --pkg build/P0S0B.BIN
python tools/audit_beta_pack.py build/P0S0B.BIN
python tools/patch_check.py --run build/P0S0B.BIN .tmp/t91/p0s0b_check.json
python tools/patch_check.py --reach 0x601800D4 0x60180164   # 见 §6.3，实测 FAIL
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E   # PASS
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x60180164 --need 169
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 328
python tools/second_verify.py build/P0S0B.BIN --base stock/OLY_E_120_1400_0000_0000.BIN \
       --allow build/P0S0B.allow.json
python tools/verify_caps.py --pkg p4s0b --bin build/P0S0B.BIN
```

## 12 未做

- 未写卡、未刷机、未在真机上执行任何步骤（§10 全部待授权）。
- 未读 LOOKS/SELECT/P4TEST，未写 tone/矩阵/色度，未装 P40b。
- 未改 `stock/`；未提交、未推送。
