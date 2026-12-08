# post-capture 修订与两帧模拟复审（t247）

- 任务：t247（只读复核；未构建、未写卡、未刷机）
- 复审对象：`docs/color/HSL-POSTCAP-C1C3.md`（t245，163 行）、`docs/color/HSL-GATE-CLEAR-TIMING.md` §8（t246，199 行）、`.tmp/t246/{sim.py,sim.json,verify.py}`
- 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 推理；本报告没有新增真机证据。
- 结论：**FAIL（needs_revision）**。C1/C3 的命令门控成立，但它不是“JPEG 写成功”的门；C1 处拿不到 HSL `out/ctx`；8 B 钩子的 fail-open 在设计文本里没有落实。t246 的“同进程”对帧 2 成立，但 split 是人工构造，不能当作真机 split 的证据。**post-capture 清 gate 路线按现稿不成立**，应回到真实表/publisher A，或恢复 bank 页。

## 1. 结论先行

| # | 结论 | 等级 |
|---|---|---|
| 1 | C1 `0x604638E1` / C3 `0x604638CD` 只在 `CMD:DCF_RECNODE` handler `0x60463807` 内；普通 `CMD:CLOSE`（key `0x80`，handler `0x60463488`）不经过 C1/C3 | 静态已证 |
| 2 | “到达 C1/C3”只证明 DCF_RECNODE 的 `fclose` 已返回；成功与失败两路都到 C1，**不是 JPEG 写成功门** | 静态已证 + 静态推断 |
| 3 | C1 处没有可用的 HSL `out/ctx`；`(12,SP)`、`a2`、`(24/28/32,SP)` 都不是显示帧对象 | 静态已证 + 推理 |
| 4 | t245 的 8 B 钩子只写了“零/magic 检查”的伪代码；没有对齐/范围检查，magic 还写成 `(4,a0)`，不是独立 stash 槽 | 静态检查（设计缺口） |
| 5 | t246 的 F2 运行确实是单进程两枪；但 F1/F2 是两次独立 `E.run_engine`，split 是人工设置 `FRAME+4/FRAME+0xC`，不是 stock 对象布局的证明 | 模拟 + 推理边界 |
| 6 | 两帧读数支持“若 `*(obj+4)` 与 `*(obj+0xC)` 不同，mask 会留在 writer 缓冲；bit16 跨帧粘滞”；不支持“真机已经证明 split” | 模拟（条件成立） |
| 7 | 即使钩子挂上，C1 在 DCF_RECNODE，晚于当张 LV 首帧；清 gate 不能救当张画面 | 静态推断（与 t242/t245 一致） |

## 2. C1/C3 的命令门控：成立，但不是 JPEG 成功门

`0x604633A8` 的 file-if 分发器把命令字 `cmd + 0xF0000000` 作为 key，查 `0x605CDF28` 的 `{u32 key,u32 handler}` 表。实测表项：

- `0x605CDFB8`: key `0x40000` → handler `0x60463807`（`CMD:DCF_RECNODE`）。
- `0x605CDF50`: key `0x80` → handler `0x60463488`（`CMD:CLOSE`）。

`0x60463807` 内的 C1/C3：

```
604638C6  dd 6c 0f 10 00 b0 10   call 0x60564832   ; fclose
604638CD  ca 14                  bra 0x604638E1    ; C3
604638CF  ...                    ; 节点空/出错日志
604638DC  cd 01 f4 80 18         call 0x60462cdd
604638E1  80 04                  mov 0x4,d0        ; C1
604638E3  fc dc 4d d8 5c 60      mov 0x605cd84d,a0
```

因此：

- **命令门控成立**：C1/C3 不在 `CMD:OPEN`/`CMD:WRITE`/`CMD:CLOSE` 的 handler 里；普通 close 的 `0x60463488` → `0x60464035` → `0x6046405C(fclose)` 不会落到 C1/C3。
- **“JPEG 写完成”不成立**：C1 在 `fclose` 之后，但 `0x604638B0 bne` 所代表的 DCF 更新成功/失败两路都汇合到 C1；C1 的 `d0` 已被日志指令覆盖，`d3` 也在 `fclose` 时被覆盖，钩子无法区分成功/失败。t245 §2 已写明“必要不充分”；这不是“已经证明 JPEG 写成功”。
- **DCF_RECNODE 的语义不是 JPEG 关闭本身**：它是对 DCF 记录节点做 `fopen("rd")` + 目录/节点更新；t245 §7 也写“不能证明它一定是 JPEG 的最后一步”。把“到达 C1”写成“JPEG 写入完成”属于过度概括。
- 如果设计目标只是“DCF_RECNODE 到达后清一次”，命令门控足够；如果目标是“成功写卡后清”，必须在 `0x604638B2` 之前取成功位，或读节点状态，C1 不行。

**判定**：第 1 问“是否真的在 JPEG 写完成后”答 **否/未证**；第 1 问“命令门控是否排除 open/write”答 **是**。

## 3. C1 处 out/ctx：判死

C1 现场：

| 位置 | 内容 | HSL 对象？ |
|---|---|---|
| `(12,SP)` | file-if 请求对象 | 否 |
| `a2` | file handle（`0x60463885 mov a0,a2`，fclose 后不保证） | 否 |
| `(24/28/32,SP)` | DCF 节点表派生 | 否 |
| `d0/d1/d2/d3` | 日志/状态临时值 | 否 |

`out` 在 stock 里只从帧管线对象的 `*(obj+0xC)` 取得；C1 没有该对象。t245 §3 的“ARM5 stash”只能在 H1 时保存指针，但到 DCF_RECNODE 已过若干帧，`out` 可能已释放/复用；用陈旧指针清 `+0x3C4`/`+8` 是写坏别人的风险。t245 已承认这一点，但没有把它升级成“路线不成立”，仍给出了 C1 钩子。

**判定**：C1/C3 不能安全取得当前帧 `out/ctx`；这不是实现细节，是路线前提缺失。

## 4. t245 的 8 B 钩子：重放基本对，fail-open 没落实

### 4.1 能对上的部分

- 钩点 C1 8 B：`80 04` + `fc dc 4d d8 5c 60`；恢复点 `0x604638E9` 正确（C1 共两条指令，8 B）。
- 桩尾部重放 `mov 0x4,d0` / `mov 0x605cd84d,a0`，再 `jmp 0x604638e9`，语义正确。
- `add -0x8,SP` / `add 0x8,SP` 平衡；保存 `d0/a0` 与伪代码使用的寄存器一致；未发现栈槽覆盖 C1 后续的 `(32,SP)`。
- 清 `out+0x3C4=0`、`out+8 &= ~0x10000` 的方向正确；不写 72×dword 表、不置 mask/bit16、不调 publisher，范围控制正确。

### 4.2 设计缺口（需要修）

1. **fail-open 未落实**：正文说“stash 为 0、magic 不匹配、`out` 未对齐或不在 `0x9E/0x61E` 内 ⇒ 直接 done”；伪代码只写了 `cmp 0,a0` 和 magic 比较，没有 `and 3`、没有范围检查，也没有在失败路径避免读 `out+0x3C4`。
2. **magic 槽不明确/可能读错**：伪代码 `mov 0x<MAGIC>,d0; cmp d0,(4,a0)?` 里的 `a0` 若是 `out`，`(4,a0)` 是 `out+4`（帧字段），不是 magic；若 `a0` 是 stash，则 `mov 0x<STASH>,a0` 与 magic 读取又不是同一对象。需要明确 `stash{out,magic}` 两个槽，magic 从 stash 读，不从 `out+4` 读。
3. **out 生命周期未解**：magic 只能证明“指针曾由 H1 写入”，不能证明 C1 时该地址仍是同一帧对象；stash 过期后 magic 仍可能匹配。要么在 stash 里带帧序号/对象身份，要么放弃 C1 清。
4. **寄存器保存说明与代码不一致**：正文说“`d1/a1` 要额外保存”，伪代码没有保存；若后续改动用到 `d1/a1`，会破坏 file-if。当前伪代码只用到 `d0/a0`，所以现在不算已证 bug，但设计文本与代码必须统一。
5. **成功/失败门缺失**：钩子在 C1 执行，失败路径也清；若“失败也要清”是产品决定，应写明；否则必须前移到 `0x604638B2` 之前。

**判定**：钩子重放/返回点基本正确，但 fail-open 与 magic 设计不完整，不能按现稿构建。

## 5. t246 两帧模拟：同进程成立，split 是构造

### 5.1 实际执行

- `.tmp/t246/sim.py:47-63` 的 `run()` 只调用一次 `E.run_engine`；没有 `subprocess`。
- `sim.py:102-105` 对每个场景分别以 `STOP_F1=0x604C000B` 和 `STOP_F2=0x604C0016` 各跑一次；F2 的一次运行内确实执行了两次 H1。
- 蹦床 `0x604C0000` 22 B：`mov FRAME,a0; call 0x604B974D; mov FRAME/FRAME_B,a0; call 0x604B974D; bra .`；帧 1 停点/帧 2 停点与文档一致。
- 我复跑 `python .tmp/t246/sim.py` exit 0；`python .tmp/t246/verify.py` **41 PASS / 0 FAIL**；`sim.json` 的 `status` 全为 `returned`。
- `SEEN` 在 `DATA+0x84`，`ARMED` 在 `+0x80`；文档 §8.4 对 `stops.py` 读 `+0x81` 的解释正确。

### 5.2 数据支持什么

- `split_0xF00D`：`*(FRAME+4)=OUT_A`、`*(FRAME+0xC)=OUT_B`，`OUT_A+0xC=0xF00D`；H1 写 `OUT_A+0x3C4=1`，close 清 `OUT_B`，故 `maskA` 跨帧为 1、`maskB=0`。这证明“两个字段不同 ⇒ mask 留在 writer 缓冲”的机制。
- `same_0xF00D`：两个字段都指 `OUT_A`；H1 写 1，close 清回 0。证明“同一对象时清得掉”。
- `same/split_0xA400`：filter 不是 `0xF00D`，close 支跳过，mask=1 存活。
- `two_obj_A400_then_F00D`：F2 一次运行内，帧 A 用 `OUT_A`（A400），帧 B 用 `OUT_B`（F00D）；`OUT_B` 的 `table0=0x3F003F00`、`out8=0x10000` 只在 F2 后出现，`attempted` 345→697。**帧 2 同进程成立。**
- `out+8` bit16 在两帧后均为 `0x10000`；close 只清 bit4，**bit16 粘滞**成立。

### 5.3 不能支持什么

- `split` 是人工把 `FRAME+4/FRAME+0xC` 指向两块 `OUT_A/OUT_B`，不是 stock 对象布局的观测。t246 §8.3 已写“残留要求真机上两块不同”，这是正确边界；但 §8.5 第 190 行“真机记录 `out+0x3C4=1` 因此是两块缓冲或 filter 不匹配的直接证据”是**过度概括**：`out+0x3C4=1` 也可能只是 close 没跑/门没进，单凭一个值不能区分。
- F1 与 F2 是两次独立 `run_engine`；F2 证明帧 2，F1 只是同一初始状态的对照，不是“同一次运行里帧 1 后/帧 2 后”的连续快照。若报告要写“同一次运行的两帧读数”，应在一个 F2 运行里增加帧 1 后的 capture，而不是拿 F1 运行代替。
- `two_obj` 的 F1/F2 对照同样跨运行；`table0B` 在 F2 出现能证明帧 2，但不能证明同一次运行内帧 A 之后 `OUT_B` 一直为 0（F1 运行是另一进程状态）。

**判定**：t246 的“同进程两枪”对 F2 成立，机制数据成立；但不能把它升级为“真机 split 已证”或“post-capture 清 gate 可行”。

## 6. 对“post-capture 清 gate”路线的结论

**路线按现稿不成立**，理由按重要性：

1. C1/C3 是 DCF_RECNODE 的 `fclose` 后汇合点，不是 JPEG 写成功门；失败路径也清。
2. C1 没有当前帧 `out/ctx`；stash 的 out 到 DCF_RECNODE 已过若干帧，生命周期无法证明；清错对象风险高于收益。
3. 即使能清，C1 晚于当张 LV 首帧；清 mask/bit16 只能影响下一张/下一帧，不能救当张画面（与 t242 §5、t245 §0.5 一致）。
4. 8 B 钩子的 fail-open 未落实；magic 槽与 out 生命周期未解。
5. t246 的 split 是构造，不是 stock 证据；不能反过来证明 C1 能找到正确的 out。

可保留的结论：t246 证明“mask 残留的机制是 writer/clear 用了不同块，或 filter 跳过关闭支”，以及“bit16 粘滞”；这支持“H1 应写 `*(obj+0xC)` 的块，或写完后对那块调 stock 关闭函数”，但不支持在 C1 清。

建议回到：

- 真实表/publisher A 的写点（表来源正确，避免假表上传）；或
- 恢复 bank 页/在帧管线内、当帧 `out` 仍有效的点清；或
- 直接不做“post-capture 清 gate”，把资源放在 publisher A / 表内容。

## 7. 复核命令与证据

```bash
python .tmp/t246/sim.py          # exit 0; 5 场景 × F1/F2; 写 .tmp/t246/sim.json
python .tmp/t246/verify.py       # 41 PASS / 0 FAIL
```

静态核对：

- 命令表 `0x605CDF28`：key `0x40000` → `0x60463807`；key `0x80` → `0x60463488`。
- C1 `0x604638E1` 字节 `80 04 fc dc 4d d8 5c 60`；C3 `0x604638CD` `ca 14`；`fclose` 调用 `0x604638C6`。
- 普通 close：`0x60463488` → `0x60464035` → `0x6046405C`，不经过 C1/C3。
- t246 `sim.py:47-63` 单次 `E.run_engine`；`sim.py:102-105` F1/F2 分两次运行。
- t246 `verify.py` 的 41 项包含 sim 数据与文档文本检查；`sim.json` 当前 5 场景，`status=returned`，`armed/seen=1/1`。

## 8. 不能证明什么

- 不能证明 DCF_RECNODE 一定是 JPEG 的最后一步，也不能证明它只用于 JPEG。
- 不能证明 C1 时 stash 的 `out` 仍有效；不能证明清 `out+0x3C4`/bit16 一定安全。
- 不能证明真机 `*(obj+4)` 与 `*(obj+0xC)` 不同；t246 只证明“若不同，mask 会残留”。
- 不能证明清 gate 能恢复当张 LV；ISP bank 页不会因清状态而重画。
- 未构建、未写卡、未刷机；以上为只读静态、libsim 与文档复核。
