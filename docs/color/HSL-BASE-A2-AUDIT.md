# HSL_BASE_A2 审计：A-direct v2（真实表 + 一次性 arm）

> **2026-11-28 状态指针**：本报告只判 A2 上卡安全性，判定仍有效（F1/F2 未修）。当前 HSL 路线与“已证/未证”以 `docs/color/HSL-INJECTION-SEMANTICS.md` 为准；A2 未写卡。

状态：**FAIL / needs_revision**（只判上卡安全性，不判“HSL 成立”）
审计对象：`build/HSL_BASE_A2.BIN`（69,599,232 B，sha256 `a433cd8f324742d63250ee139382db5ac2e856df55e04409261d4314cff6e2e6`）
设计/构建：`docs/color/HSL-BASE-A2.md`（148 行）、`.tmp/t254/build_hsl_base_a2.py`、`.tmp/t254/sim_base_a2.py`
审计范围：静态、模拟、待真机三栏；只读审计，未构建、未写卡、未刷机。

## 1. 结论

包的两条 hook、stub 长度、A 的 table/mask/记录/十指针路径、真实表 `0x605F0798` 的 12×28 内容，均可独立复核；libsim 27/27 也成立。但 **out 守卫只做了 64 MB 孔径的高位判断，不能证明 A 的 `out+0x145C` 写入仍在孔径/缓冲区内**；**ARMED 是全局字节，没有帧绑定，APP1 与 H1 的先后/漏调未被证明**。这两项是上卡安全性的阻断项，故 FAIL。

## 2. 三栏

| 项 | 静态 | 模拟 | 待真机 |
|---|---|---|---|
| H1 hook `0x604B9786` | 8 B `dc 7a 8e 13 00 cb cb cb` → `0x605F2600`，恢复 `0x604B978E`；H1 stub 88 B | 27/27 中 H1 once/guard/chain 通过 | 未跑 |
| APP1 hook `0x604F8F4E` | 8 B `dc b2 97 0f 00 cb cb cb` → `0x605F2700`，恢复 `0x604F8F56`；APP1 stub 34 B | `app1_arms_*` 置 ARMED，通过 | 未跑 |
| A 调用 `0x604B922D` | `a0=0x605F0798`，`a1=out`，`d0=0x07DF`，frame `0x50`；A 只读表，写 out 记录/mask/bit16/十指针 | `once_*` 记录/十指针/mask 通过 | 未跑 |
| out 守卫 | 仅 `out != 0 && (out & 0xFC000000)==0x60000000`；无 `out+0x1460` 上界、无 4 B 对齐 | `h1_bad_out=0x90000000` 被挡；**未测 0x63FFFF00** | 未跑；长度未知 |
| ARMED `0x605F2A80` | APP1 置 `0x31`；H1 比 `0x31`；A 后清 0；无帧号/模式绑定 | `chain_app1`、`chain_h1` 分开跑；非同一进程 | 未跑；先后未证 |
| 表 `0x605F0798` | 12×28，`+0xBD0=df 07`=0x07DF；记录 5/11 为零；A 不写表 | 27/27 用真实表；记录非零断言 | 未跑；stock 清零/重建未证 |
| 包间冲突 | ARMED/代码落在 `0x605F2A00..2B10`；11 个 allow 包使用该区 | 未测组合包 | 未跑；未声明互斥 |

## 3. 静态证据

- hook 字节、stub 长度、恢复点、`audit_beta_pack`、`patch_check --run`、`second_verify` 均独立复跑通过；diff 13 段/125 B，tone 未变。
- H1 stub：保存 a1/d1；`ARMED==0x31`、out 非空、孔径掩码；调用 A；清 ARMED；恢复；重放 4 条 stock；jmp `0x604B978E`。
- APP1 stub：保存 d1；置 ARMED；恢复 d1；重放 3 条 stock；jmp `0x604F8F56`。APP1 stub 改了 a1，但 stock 在 `0x604F8F83/0x604F8FAA` 重新设置 a1，未证明 ABI 破坏。
- A：`a0` table、`a1` out；读 12×28 记录；写 out+0x2A4 起的 24 B 记录、out+0x3C4 mask、out+8 bit16、out+0x1434..0x1458 十指针；不写 table；`ret [d2,d3,a2,a3],0x50`。
- 表：12 条记录、5/11 为零、mask `0x07DF`，与构建脚本/报告一致；A 只读。
- **out 守卫**：`0x63FFFF00 & 0xFC000000 == 0x60000000`，守卫放行；A 的 `out+0x2A4` 写 `0x640001A4`，`out+0x1458` 写 `0x64001358`，已越过 `0x64000000`（64 MB 孔径末端）；也允许 `out` 非 4 B 对齐。地址计算即证，不依赖模拟。
- **ARMED**：`0x605F2A80` 是全局单字节；APP1 与 H1 没有共同帧号/序列号；H1 只在 A 后清，守卫失败/未命中时保留。APP1 在 H1 之后时，本帧不会 A，ARMED 留到下一次 fallback；下一次可能是非 HSL/live view。
- **包间**：`0x605F2A80` 位于共享数据岛，H1/APP1 桩位于 `0x605F2600/2700`；至少 11 个 allow 包使用 `0x605F2A00..2B10`。t254 只声明自己的 allow，未声明组合互斥。

## 4. 模拟证据与边界

- `python .tmp/t254/sim_base_a2.py`：**checks 27, fails 0**（退出 0）。
- `audit_beta_pack`：OK；`patch_check --run`：ALL PASS；`second_verify`：PASS，block 0，warn 0。
- 27/27 覆盖 H1 once、A 记录/十指针、mask、bit16、APP1 arm、chain；`h1_bad_out` 只测 `0x90000000`，未测孔径上端/非对齐。
- `chain_app1` 与 `chain_h1` 是两个独立 `run()` 子进程，不是同一进程/同一帧；只证明“字节状态可被衔接”，不证明 APP1→H1 的真实顺序，也不证明 ARMED 不跨帧。
- 未跑 E3（真机/整机 JPEG 链路）；所有模拟结论只能算“模拟”，不能写成“真机通过”。

## 5. Findings

- **F1 blocker — out 守卫不是长度证明，且允许越界写入**：`(out&0xFC000000)==0x60000000` 只证明 64 MB 孔径的高 6 位；`out=0x63FFFF00` 仍放行，A 写到 `0x64001358`，越过孔径；也未检查 `out&3`。需要 `out` 4 B 对齐 + `out+0x145C` 上界（或真实缓冲长度），否则可 fault/踩内存。
- **F2 high — ARMED 全局、无帧绑定，APP1/H1 先后未证**：APP1 在 H1 后则本帧漏调并留到下一帧；下一帧非 HSL/live view 也可能 A；没有模式/JPEG 门。需要帧 token（帧号/序列号）或可证的 arm 点，并证明同帧只消费一次。
- **F3 medium — 表零/重建无运行时检测**：换到 `0x605F0798` 后真实表非零（5/11 记录为零），但 stock 若清零/重建，A 会把零记录发布；报告 §6.4 已承认，但没有运行时表头/记录校验或跳过。
- **F4 medium — 共享岛/包间互斥未声明**：ARMED 与两段桩落在 `0x605F2A00..2B10` / `0x605F2600/2700`，至少 11 个 allow 包使用该区域；t254 只声明自己的 allow，组合时会互相覆盖。
- **F5 low — A 写 out+8 bit16 未在报告副作用中列出**：stub 确实不写 out，但 A 在 `0x604B936C` 写 out+8；报告“桩不写 out”字面成立，整体副作用说明不完整。
- **F6 medium — 27/27 的 chain 不是同进程**：`chain_app1`/`chain_h1` 分两次子进程；不能作为“同帧 APP1 前/后”的证据；需同一 `run()` 内完成。
- **F7 low — 模拟未断言 a0/a1 恢复**：只断言 d0/d1；a1 的静态分析显示 stock 会重设，但模拟没有直接覆盖。
- **F8 low — 记录内容只做“非零”，未逐条比对 12×28**：十指针范围已断言，记录/掩码的精确内容仍依赖表快照。

## 6. 必改项

1. out 守卫：`out & 3 == 0` 且 `out + 0x145C <= 0x64000000`（或真实缓冲上界）；最好把长度证明/分配点写进报告，而不是“RAM 段”。
2. 帧绑定：APP1 置 token（帧号/序列号），H1 只消费同 token；明确 APP1→H1 顺序，或改到必然先于 H1 的点；非 HSL/非 fallback 不消费。
3. 表零检测：至少检查表头/记录非零，零表时跳过 A 并保留 ARMED/报错；不要发布零记录。
4. 包互斥：声明 `0x605F2A00..2B10`、`0x605F2600/2700` 的互斥或迁移 ARMED/桩；加组合 allow 检查。
5. 文档补 A 写 out+8；模拟改为同一进程 APP1→H1→A，并断言 a0/a1；补 E3 真机后才可谈“上卡”。

## 7. 复现

```text
sha256sum build/HSL_BASE_A2.BIN
python .tmp/t254/sim_base_a2.py
python tools/audit_beta_pack.py build/HSL_BASE_A2.BIN
python tools/patch_check.py --run build/HSL_BASE_A2.BIN .tmp/t254/hsl_base_a2_check.json
python tools/second_verify.py build/HSL_BASE_A2.BIN --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_BASE_A2.allow.json --json
```

只读审计；未构建、未写卡、未刷机。
