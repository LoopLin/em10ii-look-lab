# P0S-0A 只记录探针独立审核（t90）

- 审核对象：`build/P0S0A.BIN`（P0S-0A，key 钩 `0x6018005D` + RAM 环 + APP1 写 EXIF，零 fileif）
- 对象 sha256：`8b61d76be282032a7d798f3fbfb42fa64165c5c22d6b99f55d8cbfa30a0f7a3b`（69,599,232 B）
- 审核时间：2026-11-24
- 结论：**不可上卡**。不作废机械检查结果；作废的是“用 `d0==5` 代表 S1 半按”这一语义前提（t88 F1）。因此本包不能回答“半按是否触发只读”，不应为它申请上卡。

## 0. 结论与依据

1. 机械面：六门、能力回归、独立字节 diff、独立反汇编均通过；本包确实没有 fileif，也没有写 tone/matrix/chroma。
2. 语义面：`0x6018005D` 入口的 `d0` 是 **ADC 源位数（实测 5/8）**，不是 S1 键码；键码 `0x100` 只在 `0x601800D4` 之后才进入 `d0`（t88 F1，t86 实测）。
3. 本包桩只做 `cmp 0x5,d0`，不校验键码/方向；菜单 `0x89`、OK 等同一 ADC 源消息也可能先命中并置 latch。因此 `H=1 K=05 S=0001` 只能说明“ADC 源出现过一条消息”，不能说明“发生过一次半按”。
4. 所以：不申请上卡；t91 的 P0S-0B 改用 `0x60180164` 并校验 `d0==0x100`，才是正确的下一步（等 t91 完成后再由 t92 审）。

## 1. 对象与布局

| 项 | 值 |
|---|---|
| 包 | `build/P0S0A.BIN` |
| sha256 | `8b61d76b…0f7a3b` |
| key 钩 | `0x6018005D`，stock `47 0c 43 04 08` → `dc 39 ac 01 00`（jmp `0x6019AC96`） |
| key 桩 | `0x6019AC96..0x6019AD31`，155 B，段 1 洞 |
| APP1 钩 | `0x604F8F4E`，stock 8 B → `dc 22 95 0f 00 00 00 00`（jmp `0x605F2470`） |
| APP1 桩 | `0x605F2470..0x605F258D`，285 B，段 3 |
| 数据 | `0x605F2A00..0x605F2B10`，272 B；P40b `0x605F2600..0x605F2674` 与 stock 逐字节相同 |
| 记录 | `0x61894CA4` 起 96 B，模板 `P0S0A H=. K=.. S=.... E=NA R=0 U=0000 N=.. D=P4SA` |

## 2. 独立机械检查（通过，但不足以改变语义结论）

命令均在本机实跑，rc=0：

```text
python tools/model_gate.py --pkg build/P0S0A.BIN          → MODEL_OK 7/7
python tools/model_gate.py --model build/P0S0A.model.json → MODEL_OK 7/7
python tools/audit_beta_pack.py build/P0S0A.BIN           → [OK] matrix 未改
python tools/patch_check.py --run build/P0S0A.BIN .tmp/t89/p0s0a_check.json → [ALL PASS]
python tools/patch_check.py --reach 0x6018005D 0x60180062 → [PASS]
python tools/patch_check.py --reach 0x604F8F4E 0x604F8F56 → [PASS]
python tools/check_stub_region.py --target 0x6019AC96 --caller 0x6018005D --need 155 → STUB_OK 189,290 B
python tools/check_stub_region.py --target 0x605F2470 --caller 0x604F8F4E --need 285 → STUB_OK 457,616 B
python tools/second_verify.py build/P0S0A.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/P0S0A.allow.json → PASS block=0 warn=0
python tools/verify_caps.py --pkg p4s0a --bin build/P0S0A.BIN → CAPS_OK 5/5
```

独立解码与 diff（`tools/oly_container.py`，base `0x60021020`）：

- 22 段 / 517 B，全部在 5 段白名单；白名单外 0 段。
- 分段：hook_key 5 B、code_key 154 B、hook_app1 7 B、code_app1 247 B、data 104 B。
- tone `0x605DAF44..0x605DB744`、matrix `0x605DEEE0..0x605DEF28`、chroma `0x605DEB44..0x605DEC98`、P40b 区 diff 全为 0。
- 两个桩内 `DD` call 目标只有桩内 HEX 助手（`0x605F2530/2545/256D`），**0 个 fileif 目标**。
- data 内 `P4TEST`/`LOOKS`/`SELECT`/`.BIN` 字符串数 = 0。

## 3. 阻断项（继承 t88 F1，本包未修复）

`0x6018005D` 的入口约定：

- 调用方 `0x6017FBCA` 执行 `movbu (9,a0),d0`，把“该 ADC 源的位数”放进 `d0`；t86 实测半按时 `d0=5`、另一路径 `d0=8`。
- 键码 `0x100`（S1）直到 `0x601800D4` 的 `mov (a0),d0` 才出现；菜单是同一 ADC 源的 `0x89`。
- 本包 key 桩在 `0x6019ACF0` 只做 `cmp 0x5,d0`；`0x6019ACF4` 起检查 latch bit0。它没有键码、没有按下/松开方向、没有 S1 身份校验。
- 后果：任何 ADC 源消息（含菜单/OK）都可能先置 latch；`K=05` 只是源位数，不是 S1 键码。`H=1 K=05 S=0001` 不能证明半按，更不能证明“半按上下文读卡安全”。

这与 t88 的 F1 是同一事实：t88 因该钩点无法区分 S1 而判 `不可上卡`；P0S-0A 只是删掉 fileif，语义缺陷没有变化。t90 审核对象因此作废，不应申请上卡。

## 4. 次要发现

| id | 严重度 | 问题 | 需要 |
|---|---|---|---|
| F2 | medium | “一次半按 = 一条有效事件”只对 latch 成立；环对每条 key message 都写一条（`0x6019ACC8..ACEC`），`second_press` N=02。按下/松开是否各一条未证，不能把 N=01 当作半按判据。 | 改报告判据措辞；真实机看 N 与 K/S。 |
| F3 | medium | latch 在 `d0==5` 首次出现时置位，**每 boot 一次**；失败不会清除，第二次半按不重试。 | 明确“首条 ADC 消息”语义；不要把它当“每次半按”。 |
| F4 | low | APP1 在拷贝 96 B 后清 N/SEQ/RINGPTR（`0x605F2504..2511`）；拷贝与清空之间的新消息可能丢环记录，未证并发行为。 | 记录为未证；不要从单拍 N 推断计数完整性。 |
| F5 | low | 环 8 条饱和后覆盖最早；`ring_saturate` 只能看到 N=08、SEQ=10，无法回看首条。 | 记录边界；需要更多环或早停。 |
| F6 | info | 本包无 fileif、无路径字符串、无 tone/matrix/chroma 写；EXIF 记录 `0x61894CA4..0x61894D03` 避开 k/key 与 B73 区。 | 机械安全面成立，但不构成 S1 证据。 |

## 5. 结论

**不可上卡。** 不是因为机械检查失败（它们通过），而是因为审核对象建立在一个已被 t88 证伪的前提上：`0x6018005D` 的 `d0==5` 不是 S1 键码，本包无法回答“半按是否触发只读”。它最多能记录“ADC 源有消息”，不能作为半按证据，也不应为它申请上卡。

下一步：等 t91 完成 P0S-0B（钩点 `0x60180164`，校验 `d0==0x100`，零 fileif）后，由 t92 独立重审；本报告不复用、不预判 t92 结论。

## 6. 复现

```text
python tools/oly_container.py build/P0S0A.BIN --out .tmp/t90/dec --code-base 0x60021020
# 反汇编 key 桩 0x6019AC96 155 B；APP1 桩 0x605F2470 285 B（base 0x60021020）
# diff 与 allow：build/P0S0A.allow.json 5 段
```

## 7. 边界

- 未写卡、未刷机、未改固件、未推送。
- libsim 的 5 用例/30 检查来自 t89 产物；本次未把它当真实机证据。其 `other_key` 只覆盖 `d0=3`，不覆盖真实 `d0=5` + 菜单 `0x89` 同源碰撞。
- 机械通过只说明“包没有越界写/没有 fileif”，不说明“半按语义成立”。
