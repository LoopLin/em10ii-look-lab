# HSL-S0K —— close 支 + 完整 out 状态（S0J 的修复版）

状态：**已构建、仅离线/模拟器验证**。未写卡、未刷机、未改 UI/菜单/索引表。
上一版 `HSL_S0J`（t268）被 t269 审计判 `FAIL / needs_revision`，本包按审计逐条修。

## 1. 一句话

在标准族的 close 支（`0x604B9797` 的 `call 0x604B9738`）返回后，把 out 的四个状态面
（288 B 表、mask、ctx dirty、十个页指针）一次性补全，并**先**证明 out 是有效对象；
out 无效时只记错误码、绝不写 out。额外把 dispatcher `0x604789CF` 真正会读的
dirty bit3 置起来，让 A 页 consumer/uploader 在这张图上有一个可被观察的入口。

## 2. 产物

| 文件 | 说明 |
| --- | --- |
| `build/HSL_S0K.BIN` | 69,599,232 B，sha256 `2fb573073c276215b0a02d6137cc2451028e8842e97bd4d214855e5e09788cc3` |
| `build/HSL_S0K.allow.json` | 5 段：钩 5 B、桩 241 B、计数 16 B、表 288 B、BANK 512 B |
| `build/HSL_S0K.model.json` | 8 条预测（model_gate 通过） |
| `build/HSL_S0K.BIN.sim.json` | libsim sidecar（closed=true / 8 例 / 100 checks / sha256） |
| `tools/build_hsl_s0k.py` | 构建器（含 F2 静态证据注释、表 CRC 断言、占位计数断言） |
| `tools/verify_hsl_s0k_sim.py` | 8 例 libsim（1 hit + 7 门失败） |
| `.tmp/hsl_s0k/BUILD-NOTES.md` | 尺寸表、门序、F1–F7 处置、坑、边界 |

## 3. 地址表

| 名称 | 地址 | 长度 | 内容 |
| --- | --- | --- | --- |
| 钩 | `0x604B9797` | 5 | `cd a1 ff 00 00`（call close）→ `dc cb 96 13 00`（jmp `0x605F2E62`） |
| 桩 | `0x605F2E62` | 241 | 门 → close → 补状态 → 复原 → `jmp 0x604B979C` |
| 计数 | `0x605F2F55` | 16 | `ERR u16 / OK u16 / 保留 8 B` |
| 表 | `0x605F20CE` | 288 | S0D 表副本（CRC32 `0x94575A19`） |
| BANK | `0x605F2250` | 512 | `0x3F003F00`×128（中性，非有效 HSL） |

## 4. 桩的门与动作

```
add -0x20,sp ; 保存 d1/d2/a0/a1/a2/a3
a1 = *(P+0xC)                     ; out
门1  out != 0 且 (out & 3) == 0            → 失败 ERR=1
门2  out>>24 ∈ {0x60,0x61}                 → 失败 ERR=2
门3  (out+0x1460)>>24 ∈ {0x60,0x61}        → 失败 ERR=2（越界/回绕）
门4  *(P+4)>>24 ∈ {0x60,0x61}              → 失败 ERR=0x20
门5  dirty=*(ctx+8)：非 0 且 4 B 对齐      → 失败 ERR=0x20
全部通过：
  call 0x604B9738,[],0x0          ; close：out+0x3C4=0、out+8 &= ~0x10
  OK++
  表 288 B → out+0x2A4
  out+0x3C4 = 0x07DF
  ctx+0x64 |= 0x10
  *(*(ctx+8)) |= 0x8              ; dirty bit3（A 页 consumer+uploader）
  十指针 out+0x1434..0x1458 = 0x605F2250
  clr d0                          ; 保留 close 的返回值 0
恢复 6 个寄存器、add 0x20,sp、jmp 0x604B979C
```

## 5. 门禁结果

| 门 | 结果 |
| --- | --- |
| model_gate | MODEL_OK（8 条 / 7 可读） |
| check_stub_region ×4 | STUB_OK（桩余 455070 B、表 458546 B、BANK 458160 B、计数 454827 B） |
| audit_beta_pack | `[OK] hook=8414`，矩阵未改 |
| patch_check --run | inserts PASS；**reaches 2 条 FAIL（保留，工具语义）** |
| patch_check --jump | PASS |
| 32 位引用扫描（四岛） | 0 处（桩自身立即数已排除） |
| check_w3_island（排除 S0J/S0K） | 4 × OK、0 重叠（309 区间 / 71 文件） |
| second_verify（裸 / allow） | PASS(0,290) / PASS(0,0) |
| 独立 payload diff | 290 段 / 572 B，声明区外 0 B |
| libsim | closed=true，8 例 / 100 checks |

## 6. 仍未证的事

1. **bit3 被 ISP 消费**：静态证据只到“dispatcher 会因 bit3 调 consumer/uploader”；
   画面是否真的改变仍需真机（本包不声称）。
2. **十指针同 BANK**：指令级合法，但上传的是十份 `0x3F003F00`，不是有效 HSL。
3. **reach 2 条红**：`0x604B9781` / `0x604B9794` 是钩点之前的条件跳过；不改门禁。
4. **`out+0x1460` 上界**：取自静态推断（表区到 `out+0x1458` 起十指针），真机需复核。
5. **与 S0J 互斥**：两者同钩点、共用表/BANK 岛，不能同卡共存。
