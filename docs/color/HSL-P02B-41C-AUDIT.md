# HSL-P02B 与 41C A/B/C 审计（t193）

日期：2026-11-26
范围：只读审计 `build/HSL_P02B.BIN`（t191/t202）与 `docs/color/HSL-41C-OPTIONS.md`（t192）；不写卡、不刷机、不改包、不开新任务。
结论：**FAIL**。P0.2B 的边界/门禁大多成立，但“每张当前图一行、hit→miss 自然序列”不成立；consumer/41C 仍不可判；41C 文档有事实性过期。

---

## 0. 结论摘要

| 项 | 结果 | 说明 |
|---|---|---|
| 包 sha / 布局 / 6 钩 | PASS | sha `9d9e1c89…bc50`；984/1008 B；6 钩字节/目标/恢复点与 caps 一致 |
| 能力 profile 5/5 | PASS | `hsl_p02b` 5/5；默认 release 9/11（未放宽） |
| 白名单 1077 B/103 runs | PASS（覆盖） | block0 差异全在 8 段；代码 984 + data 272 + 6 钩 |
| H3 单列断言“严格” | **FAIL（F4）** | 只断言 H3 钩字节/目标 + 桩尾 7 B；未断言 H3 桩头/中段/完整 129 B |
| consumer 可判 | **部分（B2）** | `X=1` 只证 consumer 入口执行；`C=FFFF` 是死字段，CC 的 dst/3F8/page header 未进 EXIF |
| 41C/420 可判 | **否（B2）** | P0.2B 未观测 41C/420；行里没有 V/L 字段（builder 头注释过期） |
| miss 哨兵 | 条件 PASS（B1） | 强制 `D_CNT=0` 时 miss 行是纯哨兵；但 W_ASM 仍 `(CNT&1)==1`，偶数 APP1 调用整行不写 |
| 每图有效性 | **FAIL（B1/B3）** | 测试逐段 `run_case` + 每次重置 `D_CNT`；H1→H2/H3 的 `D_CTX` 缓存未在 miss 时清 |
| 41C 方案诚实性 | **部分（F5/F6）** | “三案都开不了 HSL”成立；420 表落点/+0x800、41C/420 bit 映射已过期 |
| A=0/ISP 边界 | PASS（有边界） | caps 明确 A=0 是 ISP 未映射；hit 行 A=0 不能当“ISP 读到 0” |

---

## 1. 审计对象与证据

### 1.1 P0.2B

- `build/HSL_P02B.BIN` 69,599,232 B，sha256 `9d9e1c89ff166100ba29cfbab2a4276cd8da00924dc0f4bfb247014aa661bc50`；payload `8609d1c8…f5c94245`。
- 6 钩：H1 `0x604AB1C7→0x605F2610`（8 B，恢复 `0x604AB1CF`）；H2 `0x604AB4AE→0x605F26D3`（6 B，恢复 `0x604AB4B4`）；H3 `0x604AB579→0x605F2750`（7 B，函数尾，桩内重放 `mov (940,a1),d1` + `ret [d2,d3,a2,a3],0xd8`）；H4 `0x604789CF→0x605F27D1`（8 B，恢复 `0x604789D7`）；CC `0x604790A2→0x605F2827`（6 B，恢复 `0x604790A8`）；HW `0x604F8F4E→0x605F2880`（8 B，恢复 `0x604F8F56`）。
- 代码 `0x605F2610..0x605F29E8` 984 B；data `0x605F2A00..0x605F2B10` 272 B（活缓冲 + 哨兵母本 + 计数/缓存）。

### 1.2 门禁复跑（本机）

- `python tools/verify_caps.py --bin build/HSL_P02B.BIN --pkg hsl_p02b` → CAPS_OK 5/5；`no_out_of_scope` 显示 block0 `1077B/103 runs` 在 8 段白名单；`hsl_p02b_layout` PASS。
- 同 BIN 默认 release profile → CAPS_FAIL 9/11（未放宽；`tone_tables`/`color_matrices`/`ui_names` 等失败，`stub_region_legal`/`sd_api_intact` 通过）。
- `build/HSL_P02B.BIN.sim.json`：`closed=true`，6 cases，`results` 7 项；hit/miss/nocc 行见 §2。
- 没有跑 `--gate`/libsim 重生成；sim sidecar 未被本审计改写。

---

## 2. 观测口径与可判性

### 2.1 hit / miss / no-consumer 行

```
hit   : P02B m=1 S=1F G=7 Z=AAAAAAAA A=00000000 M=07DF N=00 b=000 H=03 D=00010008 C=FFFF X=1
miss  : P02B m=0 S=00 G=0 Z=00000000 A=00000000 M=FFFF N=FF b=FFF H=FF D=FFFFFFFF C=FFFF X=0
nocc  : P02B m=0 S=0F G=0 Z=00000000 A=00000000 M=FFFF N=FF b=FFF H=FF D=FFFFFFFF C=FFFF X=0
```

- `S` 是差分位图：bit0..3=H1..H4，bit4=CC。hit `1F`、nocc `0F`、miss `00`。
- `G` = mask/bit16/`ctx+0x64` bit2 三位；hit `7`、miss/nocc `0`。
- `Z` = 十指针 `out+0x1434..+0x1458` 之和；hit `AAAAAAAA`，miss/nocc `0`。
- `A` = ISP `0x9E001400` 回读；libsim 无 ISP 映射，**恒 0**。
- `X` = consumer 入口执行位；hit `1`、miss/nocc `0`。
- **`C=FFFF` 在三种行里都是哨兵**。CC 实际写 `D_CCDST`/`D_CC3F8`/`D_CCPH`/`D_CCPL`（data+0xD8..+0xE4），但 W_ASM 的字段表只写 `m/S/G/Z/A/M/N/b/H/D/X`，没有写 `C`，也没有把 CC 的 dst/3F8/page header 放进行。因此 `C` 不是 consumer 计数，也不是 41C；**consumer 只可判“入口执行”，不可判“消费了什么”**。

### 2.2 41C/420 未被观测

- P0.2B 的 H1 只写 `m/G/Z` 与 `D_CTX`，没有 V=41C/420 字段；builder 头注释 `tools/build_hsl_p02b.py:16` 仍写 `V=out+0x41C,out+0x420`，但模板（`:117-118`）已无 V/L。**头注释过期，不能当观测口径。**
- 41C/420 的语义只在 t192 静态分析里；P0.2B 没有在 `0x604B84DF`/`0x60479A77` 等点采样。因此“41C 是否非 0/是否被消费”**不能由 P0.2B 回答**；这与 t191 的“已从输出行移除（只作反面参照）”一致，但任务要求的“41C 可判”不成立。

---

## 3. 阻塞发现

### B1（阻塞）每图一行不成立：`(CNT&1)==1` 仍在，测试每次重置

`tools/build_hsl_p02b.py:92` 注释明确 “u16 throttle counter (kept: HW writes only on (CNT&1)==1)”；`W_ASM` 在 `:454-459`：

```
movhu (0x%02X,a2),d0
add 1,d0
movhu d0,(0x%02X,a2)
and 1,d0
cmp 1,d0
bne 9f          ; 偶数 CNT 整行跳过
```

- `hw_hit` 与 `hw_miss` 在 `tools/verify_hsl_p02b_sim.py:223-224,239-240` **每次都把 `D_CNT` 重置为 0**，所以每次测试看到的都是“奇数调用”，不是自然序列。
- 若 APP1 每张一次，则**每隔一张没有行**；若每张两次（主图+缩略图），才可能一行。每张 APP1 调用次数在 P0S0B 里仍是“1 或 2”未证；因此“每张当前图有效性”不成立。
- 这不是“miss 哨兵有没有”的问题，而是**miss/ hit 行是否出现**的问题；t188 的 F3 在 P0.2B 中仍保留。

### B2（阻塞/高）consumer 只证入口，41C 完全未观测

- CC 钩 `0x604790A2` 确实执行（`X=1`），但 CC 的 `dst/3F8/PH/PL` 在 data 里未被 W_ASM 暴露；`C` 是 `FFFF` 死字段。命中行仍显示 `C=FFFF`，容易被误读为“consumer 计数/41C 值”。
- 41C/420 没有字段；H1 的 `V/L` 注释过期；`C` 不是 41C。结论：**consumer 仅“入口执行”可判；consumer 消费/41C/420 不可判**。
- 若判定表需要区分“缺 consumer / ISP 不消费”，P0.2B 不能提供；只能看到 CC 入口是否执行。

### B3（阻塞/高）H1 缓存 `D_CTX` 在 miss 时未清，H2/H3 可能用上一张

- H1 把 `out` 缓存到 `D_CTX`（data+0xF8），H2/H3 读 `D_CTX`；W_ASM 只恢复文本缓冲、清计数，**没有清 `D_CTX`**。
- 测试的 chain 是 H1→H2→H3→H4→CC→HW 逐段 `run_case`，H1 总是先跑；`l2_W`/`l3`/`l4` 是单独场景，但没有“H1 miss 而 H2/H3 hit”的组合。
- 实机若 H1 未命中而 H2/H3 命中，后两者会用上一张的 `out` 读 H/M/N/b；`S` 的 bit0=0 只能提示 H1 未执行，**不能保证其余字段是当前图**。因此“每张当前图有效性”仍有缺口。

---

## 4. 非阻塞发现

### F4（中）H3 单列断言不够严格

- `verify_caps.py:1351-1353` 只断言 H3 桩尾 7 B = `fa05ac03dff0d8`（重放 `mov (940,a1),d1` + `ret ...,0xd8`）；H3 钩字节/目标在 `cap_hsl_p02b_layout` 里另有断言。
- 但 H3 没有 `cap_stub_integrity` 的 tail jmp，且 **没有断言 H3 桩头/中段/完整 129 B**；`stub_region_legal` 只查段范围。H3 中段被改仍可能通过 caps。称“字节断言覆盖 H3”只在“尾 7 B”意义上成立，不是完整桩完整性。

### F5（中）41C 文档与 t200 事实不一致

`docs/color/HSL-41C-OPTIONS.md`（t192）相对 t200 的更新：

| 项 | t192 文档 | t200 实测/更正 |
|---|---|---|
| 420 表 `*(out+0x1230)` 落点 | `+0x400`/`+0x800`（:10,:48,:61） | **恒 `+0x000`**；`+0x800` 从未写 |
| 41C 门位 | 只写 HSL bit2，未列 41C/420 | 41C=`ctx+0x64` bit0、420=bit1、HSL=bit2 |
| A 的 tone 副作用 | 同表双写 `+0xC00`/`+0x400` | 仍有 420 表 `+0x000`（若 `out+0x1230` 非 0）；`+0x800` 不存在 |

- 结论“41C/420 是 tone LUT、不是 HSL 门；A/B/C 都开不了 HSL；A>B>C”仍成立。
- 但“420 表 +0x400/+0x800”和 bit 映射过期；A 的副作用少列 `+0x000`。需按 t200 更正，否则方案的 tone 影响被低估。

### F6（低）A=0/ISP 的边界

- caps 文档明确：`A` 在 libsim 恒 0（ISP 未映射），profile 只断言 `0x9E001400` 引用一次；这是正确的边界。
- 但 hit 行 `A=00000000` 不是“ISP 读回 0”的证据；报告/判定表若把 A=0 当“ISP 无写”会误判。`A` 只能作为“引用存在”的静态证据，真实 ISP 读回仍未证。

### F7（低）libsim 不是一张图的连续序列

- H1→H2→H3→H4→CC→HW 每一步是独立 `run_case`，data 用 poke 传给下一步；`hw_hit` 还重置 `D_CNT`。这不是同一进程/同一张图的连续执行；只能证明各桩在给定数据下的行为，不能证明“同一张图 hit→miss 的时序”。
- 这与 B1/B3 相互独立：即使去掉 throttle，链式测试仍是分段。

---

## 5. 41C A/B/C 审计结论

- **41C/420 不是 HSL 门**：t192 的核心更正正确；HSL 真门是 `mask!=0 && (bit16 || ctx+0x64 bit2) && 十指针`。
- **A（复用 420）**：不开 HSL；tone 影响至少 `+0xC00`/`+0x400`，若 `out+0x1230` 非 0 还有 `+0x000`；`+0x800` 不存在。排序仍可第一，但文档需修正。
- **B（seg3 造表）**：不开 HSL；需 ≥0x400 B 空区 + 3×10-bit 打包；空区未证，故不能直接上卡。
- **C1（0x604B84A7）**：不开 HSL；需正确源指针，且会误置 bit16，副作用大于 A/B。
- **C2（0x60477F4C）**：不开 HSL；写 SCP/重复上传/PU 信号量配对风险，最后手段。
- **最小方案**：不动 41C；改 mask、bit16/`ctx+0x64` bit2、十指针。该结论不依赖 A/B/C 的过期细节。

---

## 6. 建议的最小修复（供下一包）

1. **去掉/显式处理 throttle**：要么每 APP1 调用都写行，要么证明“每张两次调用”并记录哪一次；测试必须用连续序列，不能用 `D_CNT=0` 重置。
2. **暴露 consumer 数据**：把 `D_CCDST`/`D_CC3F8`/`D_CCPH`/`D_CCPL` 放进行（或至少 `C`=3F8 低 16 位），并明确 `C` 不是 41C；若要 41C，另加字段。
3. **清 `D_CTX`**：W_ASM 在 miss/每行结束后清 `D_CTX` 或加 valid 位，避免 H2/H3 用旧 ctx；补“H1 miss + H2/H3 hit”用例。
4. **H3 完整断言**：caps 增加 H3 桩头/中段哈希或整段字节断言；不能只断尾 7 B。
5. **41C 文档**：按 t200 修正 420 表 `+0x000`、41C/420 bit0/bit1、`+0x800` 不存在；A 补 `+0x000` 副作用。
6. **A=0**：在行/文档中明确“A 在 libsim 未映射，0 不代表 ISP 值”。

---

## 7. 证据与复现

```bash
python tools/verify_caps.py --bin build/HSL_P02B.BIN --pkg hsl_p02b   # CAPS_OK 5/5
python tools/verify_caps.py --bin build/HSL_P02B.BIN                  # CAPS_FAIL 9/11
python - <<'PY'
import json
d=json.load(open('build/HSL_P02B.BIN.sim.json',encoding='utf-8'))
print(d['closed'], d['results']['hit_line'])
print(d['results']['miss_line'])
print(d['results']['nocc_line'])
PY
```

参考：`build/HSL_P02B.BIN.sim.json`、`.tmp/hsl_p02b/hsl_p02b_check.json`、`docs/color/HSL-P02B-CAPS.md`、`tools/build_hsl_p02b.py`、`tools/verify_hsl_p02b_sim.py`、`docs/color/HSL-41C-OPTIONS.md`、`docs/color/HSL-41C-420-COVERAGE.md`。

## 8. 边界

- 本审计只读；未构建、未写卡、未刷机、未改包。
- 所有 P0.2B 数据来自 libsim（`mode: libsim-only`）；A=0、ISP、真机时序均未证。
- t192 的 41C/420 静态结论中，“不是 HSL 门”成立；具体落点/bit 映射以 t200 的 17 例为准。
