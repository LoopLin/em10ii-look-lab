# P4T0 构建报告（P4.1-T0 候选包）

> 状态：**已构建、已过离线门；未写卡、未刷机、未上机、未改 `stock/`。**
> 构建日期：2026-11-23。依据：`docs/map/P4.1-T0-BUILD-PLAN.md`（t35）、`docs/map/P4-SD-READ-PROBE.md`（t32）、队长 m01571/m01583 两条修正。
> 证据分级：**[真机] / [模拟]（libsim）/ [静态]（反汇编或字节直读）/ [推理] / [未证]**。本报告除「模拟两例」外，没有任何运行时证据。

---

## 0. 一页结论

| 项 | 值 |
| :-- | :-- |
| 产物 | `build/P4T0.BIN` |
| 大小 | 69,599,232 B（与 stock/RELEASE_v1 同尺寸） |
| SHA-256 | `67d46564a2368a933850548c7a4dd4b2acfffa338d80a1d0b5cf51d5d15a57e4` |
| 基线 | `stock/OLY_E_120_1400_0000_0000.BIN`，sha256 `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`（未改） |
| 打进去的东西 | 1 个 8 B 钩（`0x604F8F4E` → `jmp 0x605F2610`）、4 B 哨兵、954 B 桩、0xA0 B 数据；**不继承 P40b** |
| diff 规模 | payload diff 999 B / 37 段，全部落在 4 个白名单区（见 §3.7） |
| 模型门 | `MODEL_OK P4T0.model.json 预测 4 条 / 可读出 7 个` |
| 五道门 | audit OK、patch_check PASS、check_stub_region STUB_OK、second_verify PASS(block=0,warn=0)、libsim 两例 closed:true 且判定符合 model |
| 能力回归 | `python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN` → **`CAPS_OK 5/5`**；release 路径未改断言（`build/P40b_kfix.BIN` 仍 `CAPS_OK 11/11`） |
| 上卡 | **未上卡**。上卡需单独授权（刷机预算 2/12 已用，T0 是第 3 张） |

**一句话**：这个包只回答「注入到 APP1 装配钩点的桩，能否单拍调用 fileif 读到卡上 `P4TEST.BIN` 的 16 B 并写进 EXIF」。它不碰 tone/矩阵/色度/LOOKS，不写卡，不改容器头/段表。

---

## 1. 产物清单

| 文件 | 大小 | SHA-256 |
| :-- | --: | :-- |
| `build/P4T0.BIN` | 69,599,232 | `67d46564a2368a933850548c7a4dd4b2acfffa338d80a1d0b5cf51d5d15a57e4` |
| `build/P4T0.model.json` | 2,308 | `0239b352eec9cdcc73f84b8a768bd04d256ab56160d65846e3e39641fcc3f079` |
| `build/P4T0.allow.json` | 124 | `bb7830c4b17a613a88c31b3c1de41159961ffdae931ac1ba3c0252f65ede4bae` |
| `build/P4T0.sim.json` | 3,123 | `a9f5c6a19279f0e498e19559828adf2db167c06b2a5ebfe7e5b4d8d5421fb9b8` |

生成脚本（可重跑，属工作目录临时件）：`.tmp/t38/build_p4t0.py`（桩汇编 + 两条补丁 + 容器 trailer 同步）、`.tmp/t38/mksim.py`（模拟镜像与 mock）、`.tmp/t38/mk_simjson.py`（从 libsim 输出生成 `P4T0.sim.json`）。

`build/P4T0.allow.json` 必须写**十进制整数**（`second_verify` 用 `json.load`，十六进制字面量会 `JSONDecodeError`）：

```json
[[1615826766, 1615826774, "T0 F1 hook"],
 [1616848384, 1616849680, "T0 stub/sentinel/data"]]
```

---

## 2. 打过什么字节

### 2.1 钩点 `0x604F8F4E`（8 B）

| | bytes |
| :-- | :-- |
| stock | `43 1C F1 D0 FA C0 BC 00`（`mov a0,(28,SP)` / `mov a0,d0` / `add 0xbc,d0`） |
| P4T0 | `DC C2 96 0F 00 00 00 00` |

`0xDC` = `jmp (d32,PC)`（5 B），`0x605F2610 − 0x604F8F4E = 0xF96C2`，后 3 B 填充。**恢复点 `0x604F8F56` 不替换**（原 `42 20` = `mov d0,(32,SP)`），桩尾部 `jmp 0x604F8F56`。钩入口时 `a0 = R`、SP 是 5 个调用点各自已开 `0x84` 的参数区（`call ..,[d2,d3,a2,a3],0x84`），所以桩复刻第一条 `mov a0,(28,SP)` 后自己开帧，不依赖调用者额外状态。[静态]

### 2.2 桩区 `0x605F2600..0x605F2B10`

| 区 | 内容 |
| :-- | :-- |
| `0x605F2600` | 哨兵 `EF BE AD DE` |
| `0x605F2604..0x605F260F` | 保留（全 0） |
| `0x605F2610..0x605F29C9` | 桩代码 954 B（378 条指令：mov 144 / add 61 / and 37 / cmp 32 / movbu 27 / bls 23 / asr 21 / call 4 / jmp 4 …） |
| `0x605F29C4` | 尾部 `jmp 0x604F8F56`（5 B） |
| `0x605F2A00..0x605F2A9F` | 数据 0xA0 B（下表） |
| `0x605F2A9F..0x605F2B0F` | 未用，全 0（**严格止于 `0x605F2B0F`**，`0x605F2B10` 起是活 u16 表） |

数据布局（实现）：

| 偏移 | 类型 | 名称 | 初值 / 说明 |
| --: | :-- | :-- | :-- |
| +0x00 | u32 | `SENT_COPY` | 运行时从 `0x605F2600` 读回，写进 EXIF `V=` |
| +0x04 | u32 | `CTRL` | 低 16 = `ENTRY`（每次进入 +1，饱和 0xFFFF）；bit16 = `READ_DONE`；bit24 = `E` |
| +0x08 | 0x40 B | `PATHBUF` | `"A:\P4TEST.BIN\0"`，循环里只改首字节 `'A'+idx` |
| +0x48 | 0x10 B | `READBUF` | `fread` 目标 |
| +0x58 | u32 | `STAT` | `P | M<<8 | O<<16 | R<<24` |
| +0x5C | u32 | `C` | 读回 16 B 的 sum16 |
| +0x60 | 64 B | 记录模板 | `T0 V=........ S=.... G=. E=.. M=.. O=. P=. R=.. C=.... D=P4T0    `（固定长度，不足补空格；运行时只覆盖数字位） |

- 8/16 位 store 在 MN10300 上没有（只有 32 位 `mov d,(An)` 与 `movbu d,(d16,An)`），所以 `ENTRY/READ_DONE/E` 打包进一个 u32 `CTRL`，用 `and/or/asl` 位操作更新；这是对 plan §3.1 布局的**实现层偏差**（字段语义不变）。
- `D=P4T0` 是模板常量（plan §3.5 的示例即如此），运行时不再从 `READBUF` 生成。

### 2.3 桩逻辑（与 plan §3.2 一致）

```
0x604F8F4E: jmp 0x605F2610
0x605F2610: mov a0,(28,SP)          ; 复刻被替换的第一条
            add -0x30,SP
            movm [d0,d1,d2,d3,a0,a1,a2,a3],(SP)
            mov a0,(0x20,SP)         ; R
            ENTRY++ (饱和 0xFFFF) → CTRL
            call write_line          ; 写 S/G/V（G 由 READ_DONE 决定）
            cmp 0,READ_DONE(bits) ; != 0 → .done
            READ_DONE=1 (先置位，防重入)
            call probe
            call write_line          ; 写 E/M/O/P/R/C
       .done: 恢复 8 个寄存器; add 0x30,SP; d0=R+0xBC; jmp 0x604F8F56
```

`probe`：`mov (0x605F2600),d0` → `cmp 0xDEADBEEF` → 不等则 `E=0xEE` 直接返回（**不碰 fileif**）；相等则 `get_media_status(d0=0)` → `M`，然后 `A:..F:` 六个路径逐个 `fopen(path,"r",0)`，命中即 `O=1, P=idx`、`fread(buf,1,16)` → `R`、`fclose`、sum16 → `C`，按 `R` 定 `E`（0 / 4 / 0，0 长度 → 3）；六个全失败 `E=2`。

四条 `call` 的真实目标（反汇编直读；`verify_caps --pkg p4t0` 的 `t0_layout` 会扫描桩内全部 d32 call 再核一遍）：`0x605F26FD → 0x6056556D`（get_media_status，帧 `[d2,a2],0xc`）、`0x605F2739 → 0x6056570C`（fopen，`[d2,d3,a2,a3],0x2c`）、`0x605F2788 → 0x605649BB`（fread，`[d2,d3,a2,a3],0x18`）、`0x605F27A9 → 0x60564832`（fclose，`[d2,a2,a3],0x10`）。[静态]

---

## 3. 门禁逐条（命令 + 原样输出）

### 3.1 模型门

```text
$ python tools/model_gate.py --model build/P4T0.model.json
MODEL_OK P4T0.model.json  预测 4 条 / 可读出 7 个
```

`falsifier` 含 `S>=2`（钩点非单拍）、`S=0`（钩未执行）、`S=1 G=0`（矛盾）、`V≠DEADBEEF`、`E∈{2,3,4}`、`R≠16`、`C` 不等于卡上文件复算值、只命中缩略图、时间不对、重启/黑屏。[静态]

### 3.2 包审计

```text
$ python tools/audit_beta_pack.py build/P4T0.BIN
[OK ] P4T0.BIN  len=69,599,232  hook=8414  m0=[275,-27,8,9,265,-18,15,29,212]  t18%=584
     未经 matrix: 未改动原厂 m0
```

### 3.3 线性可达

```text
$ python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
[PASS] 0x604F8F4E → 0x604F8F56（所有路径，没有永久的分支）
```

### 3.4 桩位合法性

```text
$ python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
STUB_OK target 0x605f2600 在段3 [0x603f0000,0x60662000)，装载早于段3，余量 457216 B
```

### 3.5 libsim 两例（[模拟]）

```text
$ python tools/em10_run.py --image .tmp/t38/sim_ok.bin --pc 0x605F2610 \
    --reg A0=0x61DF0BC0 --reg SP=0x61E10000 --breakpoint 0x604F8F56 \
    --stop 0x61E09FF0 --rwx 0x605F2000:0x1000 --rw-any 0x61894C80:0x90 \
    --rw-any 0x61E0F000:0x4000 --rw-any 0x61E20000:0x100 --limit 6000 \
    --out .tmp/t38/sim_ok.json
status=breakpoint  attempted=549  completed=549  fault=None
EXIF: T0 V=DEADBEEF S=0001 G=1 E=00 M=02 O=1 P=0 R=16 C=014A D=P4T0
CTRL=0x00010001  STAT=0x10010200  C=0x014A  mock_calls=4
```

```text
（同命令，--image .tmp/t38/sim_fail.bin --out .tmp/t38/sim_fail.json；该镜像哨兵被清 0）
status=breakpoint  attempted=370  completed=370  fault=None
EXIF: T0 V=00000000 S=0001 G=1 E=EE M=00 O=0 P=0 R=00 C=0000 D=P4T0
CTRL=0xEE010001  mock_calls=0      ← fileif 一个都没调到，符合 model 的 falsifier
```

产物 `build/P4T0.sim.json`：`closed: true`（两例 `status=breakpoint` 且 `fault=None`），记录了两条完整命令、内存区声明、观测字段与判定。**注**：`em10_run.py` 只映射显式声明的区，真 fileif 地址不在映射里（会 instruction fault）；因此模拟镜像把 4 条 call 的 disp32 改指到桩区尾的 mock（`0x605F2C00/2C20/2C40/2C60`），**真 BIN 的 call 目标不变**，由 §2.3 的反汇编与 `second_verify` 的 `call32` 行共同背书。这是与 plan §5-④ 命令的偏差（见 §8）。

### 3.6 二次核验

```text
$ python tools/second_verify.py build/P4T0.BIN \
    --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P4T0.allow.json
结论：PASS（block=0, warn=0）
  OK [ctl] 0x604F8F4E jmp32  → 0x605F2610（7B）
  OK [ctl] 0x605F26FD call32 → 0x6056556D（17B）
  OK [ctl] 0x605F2739 call32 → 0x6056570C（8B）
  OK [ctl] 0x605F29C4 jmp32  → 0x604F8F56（6B）
```

（`second_verify` 只对每个 diff 段的首字节重算控制流目标，所以另外两条 call（`0x605F2788 → 0x605649BB`、`0x605F27A9 → 0x60564832`）不在它的 ctl 行里；它们由反汇编直读与 `verify_caps` 的 `t0_layout` 断言覆盖。）

### 3.7 能力回归

```text
$ python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN
stub_integrity      PASS  P4T0 jmp->0x605f2610 tail->0x604f8f56
stub_region_legal   PASS  1/1 P4T0:0x605f2600 seg3 OK
sd_api_intact       PASS  6/6 fileif_* entries unchanged (16B each)
no_out_of_scope     PASS  block0 999B/37 runs in 4 whitelist ranges; block1 0B/0 runs; block2 identical
t0_layout           PASS  sentinel + 64B record template + A: path buffer + 4 fileif call32 sites + EXIF base + A..F loop bound
CAPS_OK 5/5
```

release 路径（未放任何既有断言，默认参数不变）：

```text
$ python tools/verify_caps.py --bin build/P40b_kfix.BIN   → CAPS_OK 11/11
$ python tools/verify_caps.py --bin build/RELEASE_v1.BIN  → CAPS_FAIL 2/11
```

第二行是**既有状态**、不是本包引入：`RELEASE_v1.BIN`（2026-11-22 00:52）早于 P40b 钩（`0x60479A77` 在它里面仍是 stock `5C 04`），而 `STUB_CHECKS` 的 P40B 条目按"必存在"断言。P40b 包里为 `CAPS_OK 11/11`（见 `docs/archive/snapshots/P4-PRODUCT-LINE.md:52`）。

---

## 4. 失败模式与恢复（上卡后怎么读）

| 观测 | 最可能原因 | 照片/相机 | 处理 |
| :-- | :-- | :-- | :-- |
| 没有 `T0 ` 行 / 拍不出 | 钩内死锁（fileif 重入 FS 写事务）或 APP1 被破坏 | 照片可能坏/无 | 断电重启；坏照片删掉；卡照用 |
| 黑屏 / 无响应 | 寄存器或栈破坏，桩数据越界写活表 | 可能停在启动 | 断电重启；反复则官方卡刷回退 |
| 重启循环 | 装配器在启动链里被调用（概率低，F1 不在启动链） | 需刷回 | 官方升级包卡刷（M1/M1b 走过） |
| `E=2 O=0` | 无卡/未挂载/六个盘符都不对/文件不在根 | 正常 | FAT32 卡、`P4TEST.BIN` 放根目录；盘符与根目录信息进 T0b |
| `E=3` | `fread` 失败 | 正常 | 换卡/重拷文件 |
| `E=4 R<16` | 文件被截断 | 正常 | 重写 16 B |
| `S>=2` | 钩点每张进入多次（主图+缩略图/每帧） | 正常 | **T0 作废，改 T0b**；不要用门控把 S 压回 1 |
| `V≠DEADBEEF` | 桩数据被清/段未装载 | 可能正常 | 判「无效」不是「失败」；不读卡 |
| 写保护卡 | T0 只 `fopen "r"` | 正常 | 换卡；T0 不写卡 |

恢复原则沿用 plan §6：只读卡、不写 flash、不改段表；失败后不反复刷 T0 试探。

---

## 5. 未证清单（上卡前必须知道）

1. **每张进入次数**（`S=`）：分发器 `0x604F258E` 无静态调用者，单拍只能由真机 `S=1` 证明。[未证]
2. **盘符**：静态只证到字母 = `d0 + 0x43`（`0x605655EC → 0x605729EC`），`d0` 从哪来未证；故 A..F 全试，命中即停。T0 不调用 `0x605655EC`。[未证]
3. **`fopen` 的 mode 串**：桩用 `0x6062BC48`（`"r"` 所在处）[静态]，但该地址在 stock 里是否确为 `"r\0"` 由字节直读支持，未在真机验证。
4. **`get_media_status` 返回 0/1/2/7 的语义**：按 MOUNT_STATE 串推断（[推理]），T0 只记录 `M` 不 gate。
5. **桩区在冷启动后是否保持**：`0x605F2600..0x605F2B0F` 在 stock 里全 0、全镜像 0 引用，但装载器只按 `[dst,used_end)` 拷、不清 BSS，理论上存在被 memclr 的路径（3,972 个参数化 memclr 不可静态排除）。**哨兵 `V=` 就是这条的动态检查**：`V=DEADBEEF` 才说明桩区未被清。
6. **真机照片完整性**：APP1 段长常量 `0xA3FE` 不变、记录等长改写，但 EXIF 是否被相机后续重写、JPEG 是否仍可解码，只有真机能证。
7. **P40b 的 `k` 修正随本包消失**：T0 从 stock 构建，刷 T0 = 覆盖 `0x605F2600..0x605F2673` 的 P40b 桩，`k` 按约定记 0。

---

## 6. 与 t35 计划的偏差（逐条）

| # | 计划 | 实现 | 理由 |
| :-: | :-- | :-- | :-- |
| D1 | 盘符 `A:..D:` 四个（§3.4 / model P=0..3） | **`A:..F:` 六个**，`cmp 6,d0`，model `P=0..5` | 队长 m01583：静态证据指向 C..F；A/B 无依据。构建报告按要求写明 |
| D2 | libsim 用 `--code 0x604F8F4E:8 --code 0x605F2610:..` 直跑真桩 | `--image` 模拟镜像 + 桩区尾 mock（4 条 call 改指 mock） | `em10_run.py` 只映射显式区；真 fileif 地址不在映射内会 instruction fault。真 BIN 不动，call 目标由反汇编 + `t0_layout` 断言背书 |
| D3 | `verify_caps` 把 P40B 改"可选"、CAP 加到 15 条 | 新增 `--pkg {release,p4t0}`：p4t0 跑 5 条 T0 专属断言（stub_integrity / stub_region_legal / sd_api_intact / no_out_of_scope / t0_layout），release 的 11 条**原样保留** | 不放宽既有断言；T0 与 P40B 同址且互斥，混在一张表里会把两个包都判错 |
| D4 | 数据区 0x110 B（§3.1 的 u16/u8 字段） | 0xA0 B，`ENTRY/READ_DONE/E` 打包进一个 u32 `CTRL` | MN10300 无 8/16 位 store |
| D5 | 桩估算 0x180..0x220 B | 954 B（0x3BA），仍在 0x3F0 预算内 | 未做尺寸优化；`check_stub_region` 余量 457216 B，余量充足 |
| D6 | `allow.json` 用十六进制 | 十进制整数 | `second_verify` 的 JSON 解析不接受 `0x` |

---

## 7. 复现

```text
# 1) 构建（从 stock 起，生成 patch + 桩，写 build/P4T0.BIN，同步容器 trailer）
python .tmp/t38/build_p4t0.py

# 2) 五道门
python tools/model_gate.py --model build/P4T0.model.json
python tools/audit_beta_pack.py build/P4T0.BIN
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
python tools/check_stub_region.py --target 0x605F2600 --caller 0x604F8F4E
python tools/second_verify.py build/P4T0.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P4T0.allow.json

# 3) 模拟两例（mock 镜像由 .tmp/t38/mksim.py 生成；详见 §3.5）
python .tmp/t38/mksim.py
python tools/em10_run.py --image .tmp/t38/sim_ok.bin ... --out .tmp/t38/sim_ok.json
python tools/em10_run.py --image .tmp/t38/sim_fail.bin ... --out .tmp/t38/sim_fail.json
python .tmp/t38/mk_simjson.py

# 4) 能力回归
python tools/verify_caps.py --pkg p4t0 --bin build/P4T0.BIN
python tools/verify_caps.py --bin build/P40b_kfix.BIN
```

---

## 8. 明确声明

- **未上卡**：没有写卡、没有刷机、没有真机运行、没有从相机读回 EXIF。
- **未改 stock**：`stock/OLY_E_120_1400_0000_0000.BIN` sha256 仍是 `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052`。
- **未继承 P40b**：T0 从 stock 起；P40b 的 115 B 桩与 EXIF `k` 修正不在本包内。
- **未碰**：tone / 矩阵 / 色度 / UI 文本 / LOOKS / 容器的段表与启动链。
- 上卡前建议先按 `docs/P4.1-ACCEPTANCE.md` 的 A-T0-1/2/6 过一遍读回工具（`build/_uc.py --all --min 96`），否则 64 B 记录读不全会被误判。
