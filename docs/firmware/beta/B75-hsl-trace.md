# B75 — HSL 双点追踪探针（2026-11-17）

## 一句话

B74 仍然没有可见效果，但已经知道钩子每帧在跑。B75 不再改画面，只在两个点上各写一条记录：A=HSL 安装入口（决策前），B=上传器通过门后（决策后）。拍一张，读 EXIF，就能回答“参数有没有真的被上传给 ISP”。

## 改了什么

- 钩 A：`0x604B974D` 5 B → `0x605DEE4C`；桩记录 `B75A` + 键 + PB + out，置 `PB+0x64` bit2，跳 `0x604B9766`。
- 钩 B：`0x60479A9E` 5 B → `0x605DEE90`；桩先重放 `mov (4,SP),a0 / mov (8,SP),d1 / mov (8,SP),d3`，再记录 `B75B` + out + mask + PB+0x64 + d1 + banks，跳回 `0x60479AA4`。
- 记录区：UserComment 文本区 +0x10（A，16 B）与 +0x28（B，12 B）；`+0x00` 的 `k`、`+0x04` 的键保持不动。
- 其余与 B74 相同（结构 @0x605DEDF4、ds=0x605F5A64、mask 0x07DF、B69 四条曲线）。

## 判读

| A 记录 | B 记录 | 含义 |
|---|---|---|
| 有 | 有 | 钩子跑、门也过了 ⇒ 断点在 ISP 消费（10 个 bank 传了但没用） |
| 有 | 无 | 钩子跑、门没过 ⇒ 看 B 缺失时记录不到，需在门前再补一点（下一包） |
| 无 | 无 | 钩子没跑（与 B73/B74 结果矛盾，说明写点被覆盖） |

## 证据等级

- 两个桩的字节/记录布局/回跳：libsim 通过（A: key/PB/out 正确；B: mask/pb64/d1/banks 正确）。
- 门后是否真执行：待真机（判据=B75B 是否出现）。

## 门

audit [OK]；patch_check `--reach 0x604B974D 0x604B974D` 与 `--reach 0x60479A9E 0x60479A9E` PASS；libsim closed；second_verify `--base stock` PASS（block=0、warn=6）；flash_gate `--copy` 已写 `I:\DCOLYMP\E1209999.BIN`（sha `1cb9c5e0bba3af18…`）。

## 读回

`python tools/read_probe.py <JPG>`
