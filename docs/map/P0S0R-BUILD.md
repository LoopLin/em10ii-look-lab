# P0S-0R 构建报告：半按只读探针（双钩 + EXIF 摘要）

- 生成脚本：`.tmp/t87/build_p0s0r.py`（从 stock 重建，不装 P40b / P0b）
- 产物：`build/P0S0R.BIN` 69,599,232 B
  sha256 `f7b9ff7bbb0a0d5810e866230d4d28ea3301c2559f3d88ac320769c4995e0a66`
- 配套：`build/P0S0R.allow.json`、`build/P0S0R.model.json`、`build/P0S0R.BIN.sim.json`
- 仿真：`.tmp/t87/sim_p0s0r.py`（libsim，真实指令；fileif 为 mock）
- 状态：**离线构建 + 六门全绿 + libsim 6/6**；未写卡、未刷机、未上机

---

## 1. 一句话结论

半按（key 消息 `d0 == 5`）时在 key 分发点 `0x6018005D` 挂钩，先写一条 RAM 环记录，再**只读一次** `P4TEST.BIN` 的 16 B；
下一张照片的 APP1 阶段把摘要格式化成 96 B 写进 EXIF `0x61894CA4`。
整包不读 LOOKS、不 apply、不写 tone/矩阵/色度，零区改动 745 B（41 段），
libsim 六个用例逐字符通过，tone 窗口 0 字节变化。

**可以申请上卡，但要带上 §8 的风险与判据**（尤其"key 上下文里调 fileif 会不会卡住半按"这一条未证）。

## 2. 段与白名单

| 区 | 地址 | 长度 | 说明 |
|---|---|---|---|
| hook_key | `0x6018005D` | 5 B | stock `47 0c 43 04 08`（`mov a1,(12,SP); mov a0,(4,SP); clr d2`）→ `dc 39 ac 01 00`（jmp `0x6019AC96`） |
| code_key | `0x6019AC96` | **325 B** | 段 1 零区洞（584 B）里的 key 桩；尾 `jmp` @`0x6019ADD6` → `0x60180062` |
| hook_app1 | `0x604F8F4E` | 8 B | stock `43 1c f1 d0 fa c0 bc 00` → `dc 22 95 0f 00` + 3 B 零填充（jmp `0x605F2470`） |
| code_app1 | `0x605F2470` | **358 B** | 段 3（预算 400 B）：APP1 轻钩 + HEX 助手（`0x605F2579`/`0x605F258E`/`0x605F25B6`）；尾 `jmp` @`0x605F2574` → `0x604F8F56` |
| data | `0x605F2A00` | 272 B | 哨兵/摘要/环/路径/96 B 模板 |

- `0x605F2600..0x605F2674`（P40b 的 116 B）**逐字节等于 stock**，本包不装 P40b。
- 相对 stock 的差异：**41 段 / 745 字节**，全部落在上面 5 个白名单区间内（`second_verify` 复核）。

## 3. key 桩（`0x6019AC96`，325 B）

```
add -0x30,sp；保存 d0 d1 d2 d3 a0 a1 a2 a3 到 (4..0x20,sp)
哨兵 (0x605F2A00) != 0xDEADBEEF → 直接恢复返回（不写环、不读卡）
N < 8 时：按 RINGPTR(0x605F2A10, 初值 0x605F2A40) 写一条 [seq][d0][d1][flags]，RINGPTR+=4，N++
SEQ++（1 B，饱和到 255）
若 d0 == 5 且 flags.bit0(latch) == 0：
    latch=1，K=d0，S=SEQ（u16）
    i = 0..5：把 'A'+i 写进 "?:\\P4TEST.BIN"，fopen(path, "rb", 0)
        fopen 返回 a0==0 → 下一个盘符；六个都失败 → E=02
        a0!=0 → fread(1, 16, handle, D_BUF)；R = 实际返回字节数；fclose
             R==16 → flags.bit1=1（read_ok）、U = 16 B little-endian u16 累加和（u16 截断）
             R!=16 → E=03（短读，R 保留实际值）
恢复 8 个寄存器；add 0x30,sp
复刻 stock：mov a1,(12,SP)；mov a0,(4,SP)；clr d2
jmp 0x60180062（stock 的 `mov d2,(16,SP)`）
```

要点：

- 钩掉的 5 B 是 stock 函数序言的一部分，桩在返回前**原样重放**这三条，所以 stock 行为不变。
- `fopen` 的路径/模式/参数保持 stock 约定（`a0`=path、`a1`=mode、`d0`=0），`fread` 用 `d0`=1、`d1`=len、`a1`=handle、`a0`=buf，返回值在 `d0`。
- 环固定 8 条，满了只计数不覆盖（N 封顶 8），所以半按/按键风暴不会踩内存。

## 4. APP1 桩（`0x605F2470`，358 B）

```
mov a0,(28,sp)                       # 复刻 stock 第一条（hook 吃掉的 2 B 之一）
add -0x20,sp；保存 d1 d2 d3 a0 a1 a2 a3
哨兵坏(0xDEADBEEF 不符) → D_E=0xEE，走正常格式化（不读环、不清环之外的任何东西）
否则 a1 = D_TPL(0x605F2AB0)，逐个格式化：
    H = flags.bit1（1 位 hex）  K = K 字节（2 位 hex）  S = S u16（4 位 hex）
    E = E 字节（2 位 hex）      R = R 字节（**2 位十进制**，0..19）
    U = U u16（4 位 hex）       N = N 字节（2 位 hex）
24 字（96 B）拷贝 D_TPL → EXIF 0x61894CA4
清环：N=0、SEQ=0、RINGPTR=0x605F2A40（K/S/E/R/U 留在 data 里做证据）
恢复；d0 = a0 + 0xbc；jmp 0x604F8F56（stock 的 `mov d0,(32,SP)`）
```

- 96 B 记录避开 `0x61894C90..0x61894C97`（k/key）与 B73 的 `+0x10..+0x13`：记录从 `0x61894CA4` 开始，跨到 `0x61894D04`，与那两处不重叠。
- APP1 阶段**不碰 fileif、不读卡**，只做寄存器和内存格式化。

## 5. 记录格式（96 B，ASCII）

```
P0S H=. K=.. S=.... E=.. R=.. U=.... N=.. D=P4S
```

| 字段 | 宽度 | 含义 |
|---|---|---|
| `H` | 1 | read_ok：16 B 读成功 = `1`，否则 `0` |
| `K` | 2 hex | 半按时的入口 `d0`（S1 = `05`） |
| `S` | 4 hex | 半按序号（本包 latch 每 boot 一次，成功/失败都记 `0001`） |
| `E` | 2 hex | 错误码，见 §6 |
| `R` | 2 十进制 | 实际读到的字节数（0..16） |
| `U` | 4 hex | 16 B 的 little-endian u16 累加和 |
| `N` | 2 hex | APP1 时刻环内条数（最多 8） |
| `D` | 3 | 字面 `P4S`（包标识） |

**偏差**：任务给的示例是 `U=D481`。`D481` 是旧包 LOOKS 的 payload CRC 低 16 位；16 B 的 sum16 最大 `0x0FF0`，
不可能是 `D481`。所以本包定义 `U` = 16 B sum16，sim 里用 sum = `0x014A` 的 16 B 内容（记录 `U=014A`）。

## 6. 错误码

| E | 含义 | 记录形态 |
|---|---|---|
| `00` | 读到 16 B | `H=1 R=16 U=xxxx` |
| `02` | 六个盘符 fopen 全失败（无卡 / 卡上无 `P4TEST.BIN`） | `H=0 R=00 U=0000` |
| `03` | fread 返回字节数 != 16（短读） | `H=0 R=<实读> U=0000` |
| `EE` | 哨兵被清（data 不可信） | 不读卡、不写环；其余字段按零值格式化 |

## 7. 门禁与 libsim

| 门 | 命令 | 结果 |
|---|---|---|
| model_gate | `python tools/model_gate.py --pkg build/P0S0R.BIN` | `MODEL_OK` 7 预测 / 6 可读出 |
| audit_beta_pack | `python tools/audit_beta_pack.py build/P0S0R.BIN` | `[OK ]`，m0 未改动、矩阵未动 |
| patch_check --run | `python tools/patch_check.py --run build/P0S0R.BIN .tmp/t87/p0s0r_check.json` | `[ALL PASS]`（两条 insert + 两条线性路径） |
| patch_check --reach | `--reach 0x6018005D 0x60180062` / `--reach 0x604F8F4E 0x604F8F56` | 两条均 `PASS` |
| check_stub_region | `--target 0x6019AC96 --caller 0x6018005D --need 325` | `STUB_OK`（段 1，余量 189,290 B） |
| check_stub_region | `--target 0x605F2470 --caller 0x604F8F4E --need 358` | `STUB_OK`（段 3，余量 457,616 B） |
| second_verify | `python tools/second_verify.py build/P0S0R.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0R.allow.json` | `PASS`（block=0, warn=0；41 段 / 745 B 全在白名单；tone 槽无改动） |
| verify_caps | `python tools/verify_caps.py --pkg p4s0r --bin build/P0S0R.BIN` | `CAPS_OK 5/5` |
| libsim | `python .tmp/t87/sim_p0s0r.py` | `6 用例 / rc=0 / fails []` |

`verify_caps --pkg p4s0r` 是本任务新增的最小档（任务要求跑该 pkg，而写范围只列 build/.tmp/docs；
这里做了**追加式**改动：`STUB_CHECKS_T0S`、`STUB_TARGETS_T0S`、`WHITELIST0_T0S`、`cap_t0s_layout`、
`P4S0R_CAPS` 与 `--pkg` choices/mapping，未改任何既有档）。

### libsim 六个用例（记录逐字符比对）

| 用例 | 记录 | 关键检查 |
|---|---|---|
| `half_press_ok` | `P0S H=1 K=05 S=0001 E=00 R=16 U=014A N=01 D=P4S` | build 后 latch=0x03（latch+read_ok）、环 1 条、fileif 1/1/1、APP1 后环已清 |
| `no_card` | `P0S H=0 K=05 S=0001 E=02 R=00 U=0000 N=01 D=P4S` | 六次 fopen 全 0，无 fread |
| `short_read` | `P0S H=0 K=05 S=0001 E=03 R=08 U=0000 N=01 D=P4S` | 只放到 8 B；R 记实际值 |
| `sentinel_cleared` | `P0S H=0 K=00 S=0000 E=EE R=00 U=0000 N=00 D=P4S` | key 桩 0 次 fileif、0 条环 |
| `second_press` | `P0S H=1 K=05 S=0001 E=00 R=16 U=014A N=02 D=P4S` | 第二次半按 open/read/close 增量 0，环 2 条 |
| `other_key` | `P0S H=0 K=00 S=0000 E=00 R=00 U=0000 N=01 D=P4S` | d0=3：只写环，不读卡 |

每个用例都额外检查：两个钩点都到 breakpoint（不跑飞）、tone 窗口 `0x605DAF00..0x605DBF00` 4096 B 逐字节不变。

## 8. 真机操作与判据（未执行）

1. 把 `P4TEST.BIN`（任意 16 B 以上、内容已知）放卡根；`SELECT.TXT` 不需要。
2. 上卡 → 开机 → 半按一次（S1）→ 松开 → **拍一张**。
3. 取记录：EXIF `0x61894CA4` 起 96 B（或读卡上的照片 EXIF）。
4. 判据：
   - 相机不重启、不卡死；半按能对焦；照片能存能解码。
   - 记录应为 `P0S H=1 K=05 S=0001 E=00 R=16 U=<16 B 内容决定> N=01 D=P4S`。
   - 若 `E=02` → 卡上没找到 `P4TEST.BIN`（路径/盘符问题）；`E=03` → 短读（文件 < 16 B 或卡读异常）。
   - 第二张照片：`N=01`（第一张 APP1 已清环），记录里 `K/S/E/R/U` 保持第一张的值。
5. 回滚：本包零区改动 745 B、不写任何表；直接刷回 stock（或对 stock 做 `second_verify` 反查）即可。

## 9. 未证清单

1. **key 分发上下文能否安全调 fileif**：`0x6018005D` 在 key 消息处理路径上；该上下文是否持文件服务锁、是否允许阻塞调用，未证。最坏表现是半按时卡住（见 §10）。
2. **半按 d0 == 5 的语义**：来自 t85 的静态分析（S1 序列），未在真机上确认「每次半按都走这条消息」。
3. **时间预算**：一次半按里做最多 6 次 fopen + 1 次 fread + 1 次 fclose，是否落在按键响应的可接受时间内，未测。
4. **EXIF 96 B 会不会被后续 APP1 覆盖**：本包在 APP1 阶段末尾写，之后 stock 还有没有写 `0x61894CA4` 的路径，未证。
5. **latch 每 boot 一次是否够**：连拍第 2 张起不再记录（N 会随每张清 0）；如果需要"每张都记"，要改成按张清 latch。
6. **环 8 条是否够**：8 条只够覆盖最近 8 条 key 消息。
7. **fileif mock 与真机差异**：sim 里 fopen 返回 1、fread 立即返回 16；真机的超时/重试/错误码不同。
8. **`U` 的意义**：16 B sum16 只能说明"读到的 16 B 与预期一致"，不是加密校验。

## 10. 风险与"可/不可上卡"的判断

**可申请上卡**（本包只读、不写任何表、745 B 改动、回滚只需刷回 stock），但必须先接受下面这条：

- 风险 R1（主要）：key 上下文调 fileif 若阻塞或重入失败，表现是**半按卡住/整机卡住**，比"拍照时不写表"更难受。
  - 缓解：latch 保证**每 boot 最多一次**尝试，之后半按不再碰 fileif；卡死时断电重启即恢复（本包不写 flash 表，重启不会留坏状态）。
  - 判据：半按后 1 s 内没有对焦动作/取景不变 → 记录"key 上下文 fileif 阻塞"，立即改为只写环（P0S-0A）再验证。
- 风险 R2：若 `0x6018005D` 不止 key 消息会走到，环会被别的消息填满（最多 8 条），不影响安全性，只影响可读性。

建议的下一步（如果审核同意）：先做 **P0S-0A（只写环、不调 fileif）**上机确认"key 钩 + 环 + APP1 摘要"这条链，
再上 P0S-0R 验证"读 P4TEST"这一段。这样把 R1 单独隔离出来，一次只引入一个未知。

## 11. 复现

```bash
PYTHONIOENCODING=utf-8 python .tmp/t87/build_p0s0r.py
PYTHONIOENCODING=utf-8 python .tmp/t87/sim_p0s0r.py
PYTHONIOENCODING=utf-8 python tools/model_gate.py --pkg build/P0S0R.BIN
PYTHONIOENCODING=utf-8 python tools/audit_beta_pack.py build/P0S0R.BIN
PYTHONIOENCODING=utf-8 python tools/patch_check.py --run build/P0S0R.BIN .tmp/t87/p0s0r_check.json
PYTHONIOENCODING=utf-8 python tools/patch_check.py --reach 0x6018005D 0x60180062
PYTHONIOENCODING=utf-8 python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56
PYTHONIOENCODING=utf-8 python tools/check_stub_region.py --target 0x6019AC96 --caller 0x6018005D --need 325
PYTHONIOENCODING=utf-8 python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 358
PYTHONIOENCODING=utf-8 python tools/second_verify.py build/P0S0R.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0R.allow.json
PYTHONIOENCODING=utf-8 python tools/verify_caps.py --pkg p4s0r --bin build/P0S0R.BIN
```

## 12. 未做

- 未写卡、未刷机、未上机。
- 未做 P0S-0A（只写环、不读卡）的对照包。
- 未做真机时间测量（半按响应预算）。
- 未改 `docs/map` 之外的文件；`tools/verify_caps.py` 只做了 p4s0r 档的追加。
