# B82 — HSL 门数据只读探针（0x604B9756）

## 改了什么
- 从 stock 起，钩 `0x604B9756`（5 B，`dc ae 46 cf ff`）→ 桩 `0x601ADE04`（52 B）。
- 桩记录到 UserComment 文本区 `0x61894CA0`：`B82\0`、门值 `*(ctx+0x3C0)`、PB、ctx、模式字 `u16(ctx+0x0C)`、`PB+0x38`；然后按原逻辑分支：门 0 → 跳 `0x604B9786`（关闭），非 0 → 跳 `0x604B975B`（继续）。
- 不改表、不改门、不写运行期记录。

## 为什么
B81 的钩挂在 `0x604B97F8`（flag 选择器），标准档根本不调用它，所以 B81 的“无标记”不能说明任何事。
这次钩在 `0x604B974D` 主体每帧必经的门上，能同时看到 Vivid 与 i-Auto 的门值。

## 预期
- 画面与官方一致；不重启。
- Vivid：门值 0 → 走关闭支。
- i-Auto：若门值非 0（参数集指针），说明标准档强开 HSL 的关键就是让该指针有值。
- UserComment 前 24 B 可读：`B82\0` + 门值 + PB + ctx + 模式字 + PB+0x38。

## 证据
- libsim：`tools/verify_b82.py` closed=True（钩/桩/仅两处 diff；门开/门关两态，EXIF 字段全对）。
- 整机 harness：`tools/em10_run.py --image .tmp/b82.payload.bin` 从 `0x604B974D` 跑，门开落到 `0x604B975B`、门关落到 `0x604B9786`，均无 fault。
- 四道门：audit OK；`patch_check --reach 0x604B9756 0x604B9756` PASS；`second_verify --base stock` PASS（block=0、warn=1）；`flash_gate --copy` 写卡 sha `78852a5b…`。

## 不符时
- 无 `B82`：这两个模式都没走到 HSL 主体（或 EXIF 被重写）——先查钩点是否被别的分支绕过。
- 有 `B82` 但两档门值都为 0：i-Auto 的表是在别的路径装的，转去查 `0x604BA83F` 那条链。
