# HSL-P02B 能力 profile（t202）

目的：补 t191 唯一未过的验收项——`tools/verify_caps.py` 没有 `hsl_p02b` 独立 profile。
只做静态/模拟器能力断言，不写卡、不刷机、不改 BIN。

## 1. 新增 profile

`--pkg hsl_p02b`，5 项 cap（与其它探针 profile 同结构）：

| cap | 断言内容 |
| --- | --- |
| `stub_integrity` | 5 个带 tail jmp 的钩：钩点解码为 `jmp`、目标 == 桩址、`hook+hlen == 恢复点`、桩尾 5 B 也是 `jmp` 且跳回恢复点 |
| `stub_region_legal` | 6 个桩 + data 段逐段 `check_stub_region`（落段 3、装载早于段 3） |
| `sd_api_intact` | 6 条 `fileif_*` 表项 16 B 原样 |
| `no_out_of_scope` | block0 差异 run 全部落在 8 个白名单段；block1/block2/头尾元数据不变 |
| `hsl_p02b_layout` | 6 钩字节、H1/CC/HW 桩头、H3 桩尾（重放 `mov (940,a1),d1` + `ret [d2,d3,a2,a3],0xd8`）、EXIF 引用 1 次、data 引用 ≥10 次、ISP `0x9E001400` 仅 1 次、禁用立即数缺席、空隙归零、data 双模板与计数器归零 |

钩表（BIN 实测，sha256 `9d9e1c89ff166100ba29cfbab2a4276cd8da00924dc0f4bfb247014aa661bc50`）：

| 钩 | 站点 | 长度 | 桩 | 桩长 | 尾跳 | 恢复点 |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | 0x604AB1C7 | 8 | 0x605F2610 | 195 | 0x605F26CE | 0x604AB1CF |
| H2 | 0x604AB4AE | 6 | 0x605F26D3 | 125 | 0x605F274B | 0x604AB4B4 |
| H3 | 0x604AB579 | 7 | 0x605F2750 | 129 | **无**（函数尾，桩内重放 ret） | — |
| H4 | 0x604789CF | 8 | 0x605F27D1 | 86 | 0x605F2822 | 0x604789D7 |
| CC | 0x604790A2 | 6 | 0x605F2827 | 89 | 0x605F287B | 0x604790A8 |
| HW | 0x604F8F4E | 8 | 0x605F2880 | 318 | 0x605F29B9 | 0x604F8F56 |

白名单 8 段：6 个钩点 + `0x605F2610..0x605F29E8`（984 B 代码）+ `0x605F2A00..0x605F2B10`（272 B 数据，活缓冲 + 哨兵母本 + 计数器）。

H3 为何单列：它钩掉的是函数尾的 `mov (940,a1),d1` + `ret [d2,d3,a2,a3],0xd8`（7 B），桩内重放同一条 `ret`，因此没有 5 B `jmp` 尾巴，无法套 `cap_stub_integrity` 的 tail 断言；改由 `hsl_p02b_layout` 用字节断言 `fa05ac03dff0d8` 覆盖（仍是严格断言，不是放宽）。

## 2. 结果

```
python tools/verify_caps.py --bin build/HSL_P02B.BIN --pkg hsl_p02b
CAPS_OK 5/5
  stub_integrity      PASS  5 钩 jmp + tail 全中
  stub_region_legal   PASS  7/7 落段 3
  sd_api_intact       PASS  6/6 fileif_* 未变
  no_out_of_scope     PASS  block0 1077B/103 runs 全在 8 段白名单
  hsl_p02b_layout     PASS  6 钩 + 984 B 代码 + 272 B 数据
```

回归（同一 profile 集合，各跑自己的 BIN）：

| BIN | profile | 结果 |
| --- | --- | --- |
| build/HSL_P02B.BIN | **默认 release**（不指定 --pkg） | **CAPS_FAIL 9/11**（未放宽：block0 差异落在 0x604789CF/0x604790A2/0x604AB1C7/0x604AB4AE 等处超白名单） |
| build/HSL_BP0.BIN | hsl_bp0 | CAPS_OK 5/5 |
| build/HSL_BP1.BIN | hsl_bp1 | CAPS_OK 5/5 |
| build/HSL_P02.BIN | hsl_p02 | CAPS_OK 5/5 |
| build/HSL_P1C.BIN | hsl_p1c | CAPS_OK 5/5 |
| build/HSL_ARTP01.BIN | hsl_artp01 | CAPS_OK 5/5 |
| build/HSL_B3P0.BIN | hsl_b3p0 | CAPS_OK 5/5 |
| build/HSL_I1.BIN | hsl_i1 | CAPS_OK 5/5 |

## 3. 边界

- profile 只断言“包的结构与桩位没被改坏”，不证明真机行为；H3 的 `ret` 在 penf-mn103 里仍是近似实现（libsim 侧 stop 在 ret 指令地址）。
- `A` 字段（ISP `0x9E001400` 回读）在 libsim 恒 0（ISP 未映射），真机未验；profile 只断言该地址被引用恰好 1 次。
- 本包与 P1B/P1C/ARTP01/P02/B3P0 同占 `0x605F2600..0x605F2B10`，互斥单用。


## t207 rebuild (sha256 84573a7f…74d90c) — caps profile refreshed

- 包尺寸：H1 158 B @0x605F2610（tail 0x605F26A9）、H2 127 @0x605F26AE（0x605F2728）、
  H3 129 @0x605F272D（函数尾，无 tail）、H4 86 @0x605F27AE（0x605F27FF）、
  CC 89 @0x605F2804（0x605F2858）、HW 335 @0x605F285D（0x605F29A7）、HX 35 @0x605F29AC、
  TBL 13 @0x605F29CF；代码 972 B，空隙 0x605F29DC..0x605F2A00 归零。
- `hsl_p02b` profile 现在断言：6 条钩字节 → 6 个桩；H3 桩 **129 B 全桩 sha256**
  `136048dd4e45d6bda761324a05474ee72b8eabde3850e73d7a6bf01696f8bda8`（原先只断尾部 7 B）；
  桩代码**不再读 ISP 0x9E001400**（Z/A 已从行里去掉，改由 C 元组给 consumer 证据）；
  EXIF 常量恰 1 次、data 常量 ≥10 次、禁用 publisher/fileif/uploader/页 MMIO 立即数缺席。
- 结果：`CAPS_OK 5/5`（hsl_p02b）；同一 BIN 默认 release profile `CAPS_FAIL 9/11`（未放宽）；
  `--pkg hsl_artp01` / `hsl_b3p0` 各 5/5 无回归。
