# B86 — HSL 入口字段探针（i-Auto vs Vivid）

2026-11-18。只读探针包，不改画面、不改门逻辑。

## 改了什么

- 基线：stock（`stock/OLY_E_120_1400_0000_0000.BIN`）。
- 钩：`0x604B974D` 5 B → `jmp 0x605DEE4C`（`dc ff 56 12 00`）。
- 桩（68 B @ `0x605DEE4C`）：
  - 重放被覆盖的 5 B，并补完被劈开的 `mov 0x3c0,a1` 的后半 + `add a3,a1`；
  - 写 `0x61894CA0`（UserComment 文本区 +0x10）：
    `B86\0` | flag `u8[ctx+0x24A]` | family `u8[ctx+0x10]` | mode `u16[ctx+0x0C]` |
    key `u32[ctx+8]` | gate `u32[ctx+0x3C0]` | param `a2` | out `u32[a2+0x0C]`；
  - 跳回 `0x604B9756`，原门逻辑照常。
- 落点：槽 53（`0x605DEE4C`）。越过 200 B 预算，代价=ART `0xB04/B05` 两张表被覆盖（与 B76/B79 同）。

## 为什么

第 1 步要回答“i-Auto 和 Vivid 的请求差在哪”。静态已确认：族来自持久 settings（`S+0x11E` → `ctx+0x10`），mode/key 来自拍摄上下文；但两者的运行时值只能实测。这个包一次拍两张就能给出四组候选字段。

## 预期

- 画面与 stock 相同（不改色调/矩阵/色度）。
- 每张 JPG 的 UserComment 文本区 +0x10 起有 `B86` 记录。
- 不重启，i-Auto 可正常拍。

## 不符预期时怎么查

- 没有 `B86` ⇒ 钩子没执行（标准路径没走 `0x604B974D`），用 B76/B79 的已知可用钩点对照。
- 有 `B86` 但 i-Auto 死机 ⇒ 探针本身触发了消费链（记录字段不足以解释），先退回 B69。
- 画面变了 ⇒ 桩没跳回 `0x604B9756` 或劈开指令重放错。

## 判读

拍 Vivid 与 i-Auto 各一张（同场景、同参数尽量一致），读两个记录：

| 字段 | 含义 | 若不同 |
|---|---|---|
| flag | `ctx+0x24A` 参数集下发帧 | 可能是“A/B 组”选择子 |
| family | `ctx+0x10` 处理族 | 若 i-Auto 为 3/0xE，这就是判别量 |
| mode | `u16(ctx+0x0C)` | 0xF00D/F00C 之类 |
| key | `u32(ctx+8)` | 模式键（0x0101xxxx） |
| gate | `u32(ctx+0x3C0)` | 非 0 ⇒ 参数集已装 |

四组全同 ⇒ 差异在消费侧（ISP），不在 CPU 请求；有不同 ⇒ 按不同字段设计注入条件。

## 证据等级

- 钩/桩/落点/劈开指令重放：静态 + libsim（closed=True，`tools/verify_b86.py`）。
- 四道门：audit [OK]、`patch_check --reach 0x604B974D 0x604B974D` PASS、second_verify PASS（block=0、warn=2）。
- 真机：待测。

## 四道门

见 `build/B86_hsl_fields.BIN.sim.json`；sha256 `60b701e74ba993a77a2d97e5f6cceb2c5b0846a96b1f2cdd92a7798379e2ab83`。
