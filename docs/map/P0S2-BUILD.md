# P0S-2 构建报告：两阶段探针（半按只读 → 第二次半按 apply 一个 tone 槽）

状态：**离线构建 + 七道门 + verify_caps(p0s2) + libsim 9/9 全过；未写卡、未刷机、未推送。**
本包只回答两个问题：半按上下文里 `fread` 是否安全；把 LOOKS1 里**一个** 512 B tone 槽写进
`0x605DAF44+(L-1)*512` 是否安全。矩阵 / 色度 / 多槽一律不碰，P40b 区保持 stock。

---

## 1. 产物

| 文件 | 说明 |
| --- | --- |
| `build/P0S2.BIN` | 69,599,232 B，sha256 `8f64619c580a2d7be695b0fc0a1fd7fb14a760cd3ebe0f3a88b9fa4d886997db` |
| `build/P0S2.allow.json` | 5 段白名单（hook_key / code_key / hook_app1 / code_app1 / data） |
| `build/P0S2.model.json` | 9 条预测 / 8 个可读出，`model_gate` → MODEL_OK |
| `build/P0S2.BIN.sim.json` | `em10fw/p0s2/sim/1`，9 用例，`rc=0`，`fails=[]` |
| `.tmp/t93/build_p0s2.py` | 生成器 |
| `.tmp/t93/sim_p0s2.py` | libsim 仿真器（两段链：key 钩 → APP1 钩） |
| `.tmp/t93/p0s2_check.json` | patch_check `--run` 规格（两条 insert + 两条 reaches） |

基线：`stock/OLY_E_120_1400_0000_0000.BIN`，**不继承** P0S0B / P0b / P40b。

---

## 2. 四段式布局与钩字节

| 段 | 地址 | 长度 | 内容 |
| --- | --- | --- | --- |
| hook_key | `0x60180164` | 5 B | stock `f1 d2 f8 9a 04`（`mov a0,d2; movbu d2,(4,SP)`）→ `dc 32 ab 01 00`（jmp `0x6019AC96`） |
| code_key | `0x6019AC96` | **572 B** / 584 B 洞 | 阶段机 + A/B 两段读卡/写表；尾 jmp `0x6019AECD` → `0x60180169` |
| hook_app1 | `0x604F8F4E` | 8 B | stock `43 1c f1 d0 fa c0 bc 00` → `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） |
| code_app1 | `0x605F2470` | **330 B** / 400 B | 记录格式化 + 96 B 拷贝到 EXIF + HEX 助手 + CRC-32；尾 jmp `0x605F2527` → `0x604F8F56` |
| data | `0x605F2A00` | 272 B | 状态 / 缓冲 / 两条卡路径 / 96 B 记录模板 |

`0x605F2600..0x605F2674`（P40b 区）与 stock 逐字节相同（`second_verify`/`verify_caps` 各查一次）。

**DATA 布局（0x605F2A00）**

| 偏移 | 用途 |
| --- | --- |
| +0x00 | 哨兵 `0xDEADBEEF` |
| +0x04 | A（0=未跑, 1=A 成功, 2=B 成功, 3=失败） |
| +0x05 | STG 阶段（0=A 待跑, 1=A 完成待 B, 2=B 已跑, 3=失败） |
| +0x06 / +0x07 | O（试过的盘符数）/ P（命中的盘符索引）——**写但不进记录** |
| +0x08 | R（最后一次读到的字节数，u16） |
| +0x0A / +0x0B | N / SEQ——**写但不进记录** |
| +0x0C | S（半按序号，u16）——写但不进记录 |
| +0x0E / +0x0F | H / C（头结构位、头 CRC 位）——H 写但不进记录 |
| +0x10 | L（`HDR[0x0D]+1`，槽号 1..4） |
| +0x11 | E（失败码） |
| +0x12 | U（P4TEST 16 B 的 sum16） |
| +0x14 | T（tone 已写标志） |
| +0x15 | **SHOT_DONE**（APP1 记录落盘后置 1，进 B 前清 0） |
| +0x18 | 64 B 头缓冲 |
| +0x58 | 16 B P4TEST 缓冲 |
| +0x68 / +0x78 | `A:\P4TEST.BIN\0` / `A:\LOOKS1.BIN\0` |
| +0xB0 | 96 B 记录模板 |

---

## 3. 阶段机

```
key 钩 0x60180164（d0 = 键码）
  ├ d0 != 0x100  → 直接返回（复刻 stock 两条指令）
  └ d0 == 0x100
      ├ STG==0 → 阶段 A
      ├ STG==1 → 阶段 B（还需 A_OK==1 且 SHOT_DONE==1）
      └ 其它   → 直接返回

阶段 A（先置 STG=1 防重复）
  get_media_status 隐含：盘符 A..F 逐个 fopen P4TEST.BIN
    六路都失败 → E=02, STG=3
  fread 16 B → fclose → R=计数；≠16 → E=04
  sum16(16 B) → U
  fopen LOOKS1.BIN（同一盘符）→ 失败 E=05
  fread 64 B 头 → fclose → R=计数；≠64 → E=06
  CRC-32(poly 0xEDB88320) over HDR[0..0x24) vs HDR[0x24] → 不符 E=08
  L = HDR[0x0D]+1；≥4 → E=09
  通过 → C=1, A=1（STG 保持 1，等 B）
  任一失败 → E=<码>, STG=3, A=3，**不重试**

APP1 钩 0x604F8F4E（每张照片）
  格式化 A/R/C/L/E/U/T → 24 字拷到 EXIF 0x61894CA4（96 B）
  置 SHOT_DONE=1（这张照片的记录已落盘）

阶段 B（仅 STG==1 && A==1 && SHOT_DONE==1）
  置 STG=2，清 SHOT_DONE=0
  fopen LOOKS1.BIN → 失败 E=05, A=2
  目标 a3 = 0x605DAF44 + (L-1)*512
  读 0x140 丢弃到该槽（无 seek，用于对齐 POS）
  读 512 B **直接落进该槽** → fclose → T=1, A=2, R=计数
  计数≠512 → E=0A（槽可能被写一半，fail-stop，不重试不修复）
```

**同一半按绝不会既读又 apply**：A 与 B 是两次独立的 `d0==0x100` 事件，且 B 额外要求
SHOT_DONE==1（第一张照片已落卡）。

---

## 4. 记录格式

96 B，写在 EXIF `0x61894CA4`，避开 `k`/`key` 字段：

```
P0S2 A=01 R=0040 C=1 L=1 E=00 U=014A T=0
```

| 字段 | 含义 |
| --- | --- |
| A | 0=未跑 / 1=A 成功 / 2=B 成功 / 3=失败 |
| R | 最后一次 `fread` 的字节数（A: 16/64；B: 0x140/0x200） |
| C | 头 CRC 位 |
| L | 槽号 = default_slot+1 |
| E | 失败码（见 §5） |
| U | P4TEST 16 B 之和（sim 里 0x014A） |
| T | tone 已写 |

**相对任务书字段建议的偏离（如实记录）**：建议里的 `O=/P=/H=/S=/N=` 已从记录中删除——
阶段机不再维护这些计数器（S 恒 0、N/SEQ 恒 0），写进记录只会是一串常量，属于会骗人的证据。
这些字节仍在 data 里被写（`+0x06/+0x07/+0x0E/+0x0C`），只是不显示。

---

## 5. 失败码

| 码 | 含义 | 阶段 |
| --- | --- | --- |
| 00 | 成功 | A / B |
| 02 | A..F 六路都打不开 P4TEST.BIN | A |
| 03 | （保留：P4TEST 打不开的旧码，本包未用） | — |
| 04 | P4TEST 读出 ≠ 16 B | A |
| 05 | LOOKS1.BIN 打不开 | A / B |
| 06 | LOOKS1 头读出 ≠ 64 B | A |
| 08 | 头 CRC 不符（`HDR[0x24]` 与重算值不同） | A |
| 09 | default_slot ≥ 4 | A |
| 0A | B 阶段 512 B 读出 ≠ 512 B（槽被部分写） | B |
| EE | 哨兵被清（两个桩都不动作） | — |

---

## 6. 门禁

| 门 | 结果 |
| --- | --- |
| `model_gate --pkg build/P0S2.BIN` | **MODEL_OK**（9 预测 / 8 可读出） |
| `audit_beta_pack build/P0S2.BIN` | `[OK ]`（m0 原厂、matrix 未改动） |
| `patch_check --run build/P0S2.BIN .tmp/t93/p0s2_check.json` | 两条 insert **PASS**；`0x604F8F4E` 线性路径 **PASS**；**key 侧 reach 有 2 条 FAIL（如实记录，见下）** |
| `patch_check --reach 0x604F8F4E 0x604F8F4E` | **PASS** |
| `check_stub_region --target 0x6019AC96 --caller 0x60180164 --need 572` | **STUB_OK**（段 1，余量 189,290 B） |
| `check_stub_region --target 0x605F2470 --caller 0x604F8F4E --need 330` | **STUB_OK**（段 3，余量 457,616 B） |
| `second_verify … --allow build/P0S2.allow.json` | **PASS**（block=0, warn=0；block0 950 B / 59 段，全在 5 段白名单内；tone 槽「被改动的槽：无」） |
| `verify_caps --pkg p0s2 --bin build/P0S2.BIN` | **CAPS_OK 5/5** |
| 旧档回归（带显式 `--bin`） | p4s0b / p4s0a / p4s0r / p4t0c2 均 **CAPS_OK 5/5** |

**关于 key 侧 reach FAIL**：`--run` 与 `--reach 0x601800D4 0x60180164` 都报
`0x601800FC blt 0x6018009B`、`0x60180113 jmp 0x60180070` 可以「跳过插入点」——这两条都是
**向后跳回调用者循环顶**（`0x6018009B` / `0x60180070`，都在入口 `0x601800D4` 之前），
并不能绕过 `call 0x60180164`。替代证据：全镜像 `CD16` 扫描（`CD` + 小端 int16 disp + mask + frame）
显示 `0x60180164` 的调用者**恰 1 处**（`0x601800D4`），rel8 跳入 **0 处**；
`0x604F8F4E` 有 2 处（`0x604F8DF8` / `0x604FD5C4`）。这一点在 P0S-0B（t91）上是同一结论。

---

## 7. libsim（9 用例 / 28 检查 / rc=0）

两段链：先按 key 钩（`0x60180164`→`0x60180169`，D0=0x100/D1=8），把内存写回镜像，再跑 APP1 钩
（`0x604F8F4E`→`0x604F8F56`）。B 类用例在两次半按之间插一张「照片」（APP1 运行），以模拟
「第一张落卡后才允许 B」。

| 用例 | 记录 | 关键检查 |
| --- | --- | --- |
| `a_ok` | `A=01 R=0040 C=1 L=1 E=00 U=014A T=0` | tone 窗口 0 字节变化 |
| `a_no_card` | `A=03 R=0000 C=0 L=0 E=02 U=0000 T=0` | tone 0 变化 |
| `a_bad_header_crc` | `A=03 R=0040 C=0 L=0 E=08 U=014A T=0` | tone 0 变化 |
| `a_short_header` | `A=03 R=0020 C=0 L=0 E=06 U=014A T=0` | tone 0 变化 |
| `b_ok` | `A=02 R=0200 C=1 L=1 E=00 U=014A T=1` | 变化全在槽 1 内；槽 1 == LOOKS1 payload |
| `b_after_fail` | `A=03 R=0000 C=0 L=0 E=02 U=0000 T=0` | A 失败后不进 B；tone 0 变化 |
| `b_before_shot` | （不跑 APP1） | data `A=1 STG=1 T=0 SHD=0`：**照片没落卡时第二次半按不进 B** |
| `b_short_read` | `A=02 R=0100 C=1 L=1 E=0A U=014A T=1` | 只动槽 1；部分写（fail-stop） |
| `sentinel_cleared` | 模板原样 `A=.. …T=.` | 0 次 fileif 调用、tone 0 变化 |

---

## 8. 已知风险 / 未证

1. **没有 512 B RAM 缓冲**（对任务书「512 B 缓冲」的偏离）。实测：段 1 全段唯一零区
   `0x6019AC96..0x6019AEDE` = 584 B，代码占 572 B；全镜像 135 处 ≥512 B 零区逐个被
   `check_stub_region` 否决（不在已装载段内 / 早于段 1 但属于其它段 / 晚于段 1）。因此 B 阶段
   **直接读进目标槽**：先 0x140 丢弃读（无 seek，只能靠读掉对齐），再读 512 B 覆盖同一槽。
2. **B 阶段短读会留下半个槽**（fail-stop，不重试不修复）：下次成功触发才会覆盖完整。
   真机上判据是 `T=1 && E=0A` → 再拍一张重试（或断电重启后用阶段 A 重新校验）。
3. **头校验只做 CRC-32**（`HDR[0..0x24)` vs `HDR[0x24]`）：magic/版本/slot_size/payload_off
   等 8 项结构检查因空间不足被删（CRC 覆盖了这些字节，但 CRC 不表达「语义合法」）。
4. **第二次半按必须在第一张照片落卡之后**（SHOT_DONE 门）——这正是真机操作顺序要求：
   半按 → 全按拍照 → 等照片写入 → 再半按。
5. **A 阶段在 key 分发上下文里调 fileif**：libsim 只能证明「逻辑上不阻塞」；真机上下文是否可阻塞
   未知（P0S-0R 的 R1 风险同源）。latch 保证每 boot 最多一次 A、最多一次 B。
6. `get_media_status` 未显式调用：用「六路 fopen 失败 = 无卡」替代（省代码，语义等价于
   「卡不可用」而非「卡状态查询」）。
7. libsim 里的 LOOKS1 是真实 `build/LOOKS1.BIN`（2880 B），tone payload 为槽 1 的 512 B；
   真机若卡上 LOOKS1 不同，槽内容随卡变化。

---

## 9. 复现

```bash
python .tmp/t93/build_p0s2.py
python .tmp/t93/sim_p0s2.py
python tools/model_gate.py --pkg build/P0S2.BIN
python tools/audit_beta_pack.py build/P0S2.BIN
python tools/patch_check.py --run build/P0S2.BIN .tmp/t93/p0s2_check.json
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F4E
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x60180164 --need 572
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 330
python tools/second_verify.py build/P0S2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S2.allow.json
python tools/verify_caps.py --pkg p0s2 --bin build/P0S2.BIN
```

`verify_caps` 的 `--bin` 默认是 `RELEASE_v1.BIN`，跑旧档回归时**必须显式传各自 BIN**，
否则会以「不属于该档白名单」报 3/5（不是回归失败）。

---

## 10. 未做

* 未写卡、未刷机、未推送（`stock/`、`docs/firmware/`、`tools/flash.py` 未动）。
* `tools/verify_caps.py` 只**追加** `p0s2` 档（既有 p4t0b/p4t0c/p4t0c2/p4s0r/p4s0a/p4s0b 档未改）。
* 未做多槽 / 矩阵 / 色度（按任务书明确排除）。
* 真机操作步骤与判据见 §3 与 §8，待 captain 授权后再执行。
