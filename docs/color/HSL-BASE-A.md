# HSL A-direct baseline（t252）

目标：验证「直接调发布者 A（`0x604B922D`）+ stock 真实 HSL 表（`0x605F5A64`）」这条路径能否把标准 JPEG 需要的
记录/十指针/mask 发布出去，而**不需要造 look 对象 L**。只做离线构建 + 门禁；**未写卡、未刷机**。

产物：`build/HSL_BASE_A.BIN`（69,599,232 B，sha256 `98f5a4c579dbb3553562c60885721ed41e8f4d9791233b9ffc20bc4d837629f8`）、
`build/HSL_BASE_A.allow.json`、生成器 `tools/build_hsl_base_a.py`、仿真 ` .tmp/t252/sim_base_a.py`、报告本文件。

---

## 1. 设计与字节

只挂一处：stock 的 fallback 入口 `0x604B9786`（**8 B**）。这 8 B 不是随便选的——它是 fallback 分支被
`*(L+0x3C0)==0` 选中后要执行的四条指令，也是本包唯一替换点：

| 地址 | stock 字节 | hsf 语义 |
|---|---|---|
| `0x604B9786` | `8a0c` | `mov 0xc,d2` |
| `0x604B9788` | `f15e` | `add a3,d2` |
| `0x604B978A` | `f1e8` | `mov d2,a0` |
| `0x604B978C` | `f060` | `movhu (a0),d0` |
| `0x604B978E` | `fcc80df00000` | `cmp 0xf00d,d0`（本包不动，从这里恢复） |

替换后：`0x604B9786` = `dc 7a8e1300 cb cb cb`（`jmp 0x605F2600` + 3×`nop`），返回点固定 `0x604B978E`。

**桩（`0x605F2600..0x605F2640`，64 B）**：

| 地址 | 字节 | 指令 | 说明 |
|---|---|---|---|
| `0x605F2600` | `f8 fee4` | `add -0x1C,SP` | 4 槽保存区 + 对齐 |
| `0x605F2603..09` | — | `mov a0,(4,SP)` / `a1,(8,SP)` / `d0,(12,SP)` / `d1,(16,SP)` | 保存 A 会破坏的寄存器 |
| `0x605F260B` | `f1d8` | `mov a2,d0` | 保护：P 为空 |
| `0x605F260D` | `a000` | `cmp 0,d0` | |
| `0x605F260F` | `c819` | `beq 0x605F2628` | P==0 ⇒ 不调用 A |
| `0x605F2611` | `f8260c` | `mov (12,a2),a1` | a1 = out = `*(P+0xC)` |
| `0x605F2614` | `b500` | `cmp 0,a1` | |
| `0x605F2616` | `c812` | `beq 0x605F2628` | out==0 ⇒ 不调用 A |
| `0x605F2618` | `fcdc645a5f60` | `mov 0x605F5A64,a0` | **stock 真实 HSL 表** |
| `0x605F261E` | `2cdf07` | `mov 0x7DF,d0` | mask |
| `0x605F2621` | `dd f4a3ecff f0 50` | `call 0x604B922D,[d2,d3,a2,a3],0x50` | disp = −0x13A3F4（`call` 也不会自动算相对，已回填）；帧/掩码与 stock 在 `0x604B9777` 的调用完全一致 |
| `0x605F2628..30` | — | 恢复 a0/a1/d0/d1 + `add 0x1C,SP` | |
| `0x605F2633..39` | `8a0c f15e f1e8 f060` | **逐字节重放** stock 那四条 | 保证 stock 语义不变 |
| `0x605F263B` | `dc 5371ecff` | `jmp 0x604B978E` | 回到 stock 的 `cmp 0xf00d,d0` |

要点：
- 桩**不写** `out+0x2A4`、不写 mask、不写十指针，全部由 A 完成；桩也不申请数据区（常量都是立即数）。
- `add -0x1C,SP` 汇编成 `f8 fee4`（反汇编显示 `add 0xe4,SP`，CPU 符号扩展后即 −0x1C，与既有包同款）。
- `call`/`jmp` 的操作数都被汇编器**原样写进 disp**，必须自己回填 `disp = target − 指令地址`（本包两处都由 `patch_jmp()` 断言只命中一次后回填）。
- 只在 fallback 被选中时进入：stock 在 `0x604B9756` 处 `mov (a1),d0 / cmp 0`，`*(L+0x3C0)==0` 才 `beq 0x604B9786`。
  也就是说"有 look 对象 L"的帧走 `0x604B975B` 那条路（那条路本来就自己调 A），本包只覆盖"没有 L"的帧。

## 2. 门禁与 libsim

| 门 | 命令 | 结果 |
|---|---|---|
| audit | `python tools/audit_beta_pack.py build/HSL_BASE_A.BIN` | `[OK ]` len=69,599,232、m0 原厂、matrix 未改动 |
| patch_check（插入） | `python tools/patch_check.py --run build/HSL_BASE_A.BIN .tmp/t252/hsl_base_a_check.json` | `[PASS] 0x604B9786 → 0x605F2600` + `[PASS]` 线性无跳过分支 + `[ALL PASS]` |
| patch_check（远跳） | `python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t252/payload.bin` | `[PASS]`（必须给 `--blob`，否则读的是 stock 镜像） |
| stub 区域 | `python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 64` | `STUB_OK` 段3 `[0x603f0000,0x60662000)`，余量 **457,216 B** |
| second_verify | `python tools/second_verify.py build/HSL_BASE_A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BASE_A.allow.json --json` | `verdict PASS`、`block=0`、`warnings=0`：4 段 / **70 字节**全在白名单；ctl `0x604B9786 jmp32 → 0x605F2600 (8B)`、两处 rel8 在桩内；tone 槽**无改动** |

libsim（`.tmp/t252/sim_base_a.py`，23/23 断言，`.tmp/t252/results.json`）：合成 `P=0x61E03000`、`L=0x61E04000`、
`out=0x61E05000`，表区 `0x605F5A64` 灌入唯一字节图案 `0x11+i`（0x150 B）。

| 断言组 | 结果 |
|---|---|
| A 被调用一次且参数正确 | 断在 `0x604B922D`：`a0=0x605F5A64`、`a1=0x61E05000`、`d0=0x07DF`，无 fault |
| 回到 stock 恢复点 | 断在 `0x604B978E`，`SP` 回到 `0x61E08000`，`d2 = L+0xC`（重放的 `add a3,d2` 生效） |
| A 的产出 | `out+0x3C4 = 0x07DF`；十指针 `0x605F5BB4 / 60F4 / 5D34 / 5EB4 / 6274 / 63F4 / 5F74 / 64B4 / 6034 / 6574` 全部非零且都落在表区间 `0x605F5A64..0x605F6638` 内 |
| 「记录首 28B 被读」 | 记录块 `out+0x2A4..0x3F4` 非零、336 B 全部取自表的字节集合，且**换一张表图案后记录块随之改变**（差分对照） |
| 空指针保护 | `P=0` 与 `out=0` 两例都不调用 A、无 fault，仍到达 `0x604B978E` |

**记录块不是逐字节拷贝**：用唯一字节图案时，A 写出的是表内偏移的一个**置换**（例如 `11 12 13 14 15 16 17 18 19 1a 1b 1c 25 26 27 28 …`），
且记录块末 4 B（`out+0x3C0`）里嵌着 `df 07`——这是 A 自己的记录布局（12×28 记录 + mask 字段），属 stock 行为，本包不重排。
因此断言用「非零 + 取值来自表 + 换表即变」而不是「逐字节相等」。

## 3. 判读与风险

- **能证明的**：fallback 帧里直接调 A、喂真实表地址与 0x07DF，A 会把记录块、十指针与 mask 写进 `out`，然后 stock 从 `0x604B978E` 原样继续；
  空指针时段不调用 A、不改任何表；包内没有第二处写入点（second_verify 只有 4 段/70 B，tone 槽未动）。
- **未证的**：① `a0=0x605F5A64` 与 stock 自己那条路传入的 `a0=*(ds+0x10)`（`ds=*(L+0x3C0)`）是否语义等价；
  ② 镜像里 `0x605F5A64` 前 0x150 B 全 0（该区是 RAM 快照，真机由 stock 在使用前构建），因此真机能否直接拿它当记录源仍待验；
  ③ uploader 会读到 `ds+0xC10`（= `0x605F6674`），比表尾 `0x605F6638` 多 0x3C——按任务要求先接受并记录，未做防护；
  ④ `out ≥ 0x1460` 只是设计前提，桩里不做运行时校验（无法知道缓冲长度）。
- **风险**：若真机此帧 `*(L+0x3C0)!=0`，走的不是 fallback，本钩不执行（设计如此，不是缺陷）；反之若真机 `out` 小于 0x1460，
  A 会写到缓冲之外（本包不增加任何写点，风险与 stock 同源）。

## 4. 复现

```
python tools/build_hsl_base_a.py                     # 生成 build/HSL_BASE_A.BIN + allow + check
python tools/audit_beta_pack.py build/HSL_BASE_A.BIN
python tools/patch_check.py --run build/HSL_BASE_A.BIN .tmp/t252/hsl_base_a_check.json
python tools/patch_check.py --jump 0x604B9786 0x605F2600 --blob .tmp/t252/payload.bin
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604B9786 --need 64
python tools/second_verify.py build/HSL_BASE_A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BASE_A.allow.json --json
python .tmp/t252/sim_base_a.py                        # 23 条断言
```

（sim 的 `--poke` 按**字节序列**写，多字节值要先 `struct.pack('<I', v)`；表区需映射到 `0x605F5A64+0xBD4` 之外，
否则 A 读 `ds+0xBD0` 会 fault。）
