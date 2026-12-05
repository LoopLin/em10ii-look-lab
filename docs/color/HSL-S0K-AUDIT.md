# HSL-S0K 复审（t271）

状态：**FAIL / needs_revision**。
只审设计与离线包；**未写卡、未刷机、未改 BIN**。
证据等级：静态已证 / 模拟 / 真机（本轮无真机）。

## 0. 结论

S0K 对 S0J 的 F3（表源说法）、F4（reach 两条红保留）、F5（岛排除自身）、F7（BANK 中性）
处理是诚实的；F1 的 `out` 门本身也覆盖了非空、4B 对齐、`0x60000000..0x61FFFFFF`
与 `out+0x1460` 高字节/回绕。但仍有三个阻塞点：

1. **F1 失败路径不完整**：`dirty = *(ctx+8)` 只检查非零/4B 对齐，不检查
   `0x60000000..0x61FFFFFF` 或 `dirty+4` 上界；`dirty=0x00000004` 会通过门，
   然后在 `0x605F2F11` 取 `*(dirty)` 时 fault。实测
   `memory_fault address=4, size=4, pc=0x605F2F11`，不是“只写 ERR、不 fault”。
2. **F2 只证了“写 bit3”，没有证明单页/同帧调用**：stub 对 dirty 只做
   `or 0x8`，**不清 bit16**；它自己的 hit 输入 `DIRTY=0x00010000`，输出
   `0x00010008`（`HSL_S0K.BIN.sim.json` 的 `hit.dirty_bit3=08000100`）。
   若该 dirty 字进入 dispatcher，`0x60478A59`（bit3→A 页）与 `0x60478A78`
   （bit16→B 页）**两条都会走**，不是“bit16 留给 ART、只开 A 页”。
   另外 libsim 的 stop 是 `0x604B979C`，**没有执行 `0x604789CF`/consumer/uploader**；
   BUILD-NOTES “在 libsim 里 … dispatcher 的两个调用点会被经过”不成立。标准 F00D
   是否真被调用仍只有静态推断。
3. **F6 仍未修**：`close`（`0x604B9738`）在 `0x604B9742` 把 `*(out+8)` 读入 d0，
   `0x604B9743` 只清 bit4，`0x604B974A retf`。out+8=0x1F 时返回 **0x0F**，不是 0。
   S0K 结尾 `clr d0` 是**强制 0**，不是“保留 close 返回值”；libsim
   `hit.d0_close_return` 断言 0，把这个错误前提固化了。H1 在 `0x604B979C`
   会重新读 d0，所以当前没有观察到功能后果，但 F6 的验收声明为假。

因此 **不能申请写卡**。F1 的 `out` 门、F3、F4、F5、F7 可作为后续修订的基础。

## 1. 包与字节

| 项 | 值 | 证据 |
| --- | --- | --- |
| BIN | `build/HSL_S0K.BIN` 69,599,232 B | `sha256sum` |
| sha256 | `2fb573073c276215b0a02d6137cc2451028e8842e97bd4d214855e5e09788cc3` | 实测 |
| 钩 | `0x604B9797` `cd a1 ff 00 00` → `dc cb 96 13 00` | 实读 |
| 桩 | `0x605F2E62`，241 B，尾 `jmp 0x604B979C` | 反汇编 |
| 表 | `0x605F20CE` 288 B，CRC32 `0x94575A19` | 实读/CRC |
| BANK | `0x605F2250` 512 B，`0x3F003F00`×128 | 实读 |
| 计数 | `0x605F2F55` 16 B | 实读 |

stub 实际保存/恢复：`add 0xe0,SP`（-0x20）；d1/d2/a0/a1/a2/a3 存 4/8/16/20/24/28(SP)；
`add 0x20,SP` 复原。`call 0x604B9738,[],0x0` 用入口 a0=P；close 无帧；返回
`0x604B979C` 时 SP、a2=P、a1、a3 均复原。d0 被 `clr d0`。

## 2. F1：out 门与失败路径

### 2.1 out 门（通过）

反汇编 `0x605F2E7D..0x605F2EAB`：

- `out=*(P+0xC)`；`and 3` 判 4B 对齐，失败 → ERR=1；
- `out>>24 ∈ {0x60,0x61}`，失败 → ERR=2；
- `(out+0x1460)>>24 ∈ {0x60,0x61}`，失败 → ERR=2；`out=0xFFFFFF00` 时
  `+0x1460` 回绕到 `0x1360`，高字节 0x00，被拦；
- `out=0x61FFEB9C` 是可通过的最大对齐值之一（`+0x1460=0x61FFFFFC`）；
  `out=0x61FFEBA0` 得 `0x62000000`，被拦。上界比最后指针 `out+0x1458`
  多 4 B 余量，保守但正确。
- sim 的 `bad_null`/`bad_align`/`bad_range_hi`/`bad_wrap` 均只写 ERR，
  `out+0x2A4`/`out+0x3C4`/十指针不变（`build/HSL_S0K.BIN.sim.json`）。

### 2.2 dirty 指针门（失败）

反汇编 `0x605F2EBB..0x605F2EC8`：

```
mov (8,a3),d1      ; dirty = *(ctx+8)
mov d1,d0
and 3,d0
cmp 0,d0
bne err            ; 只查 4B 对齐
cmp 0,d1
beq err            ; 只查非零
```

没有 `dirty>>24 ∈ {0x60,0x61}`，也没有 `dirty+4 <= 0x62000000`。实测把
`dirty_ptr` 设为 `0x00000004`（非零、4B 对齐）时，门全过，stub 在
`0x605F2F11` 执行 `mov (a2),d0`，libsim 返回：

```
status=memory_fault  address=0x4  size=4  pc=0x605F2F11
```

这违反 BUILD-NOTES §1.4 “任一门失败只写 ERR、不 fault”。修正：对 dirty 加
`0x60000000..0x61FFFFFF` 与 `dirty+4` 上界，或把 dirty 指针作为只读、确认可写
后再置位；同时增加 `bad_dirty_range` 用例。

## 3. F2：dirty 位与 dispatcher

### 3.1 静态映射（通过，但只到映射）

`0x604789CF`：

```
mov a0,a3
mov (8,a3),a2
mov (a2),d3
...
btst 0x8,d3    -> 0x60478A59: a1=*(12,a3); a0=0x9E001800; call 0x604790A2;
                              a0=0x9E00A400; call 0x60479960
btst 0x10000,d3-> 0x60478A78: a1=*(12,a3); a0=0x9E005800; call 0x604790A2;
                              a0=0x9E00CC00; call 0x60479960
```

bit3/bit16→A/B 页的映射、consumer/uploader 调用点属实。`bit3` 无 stock 写者、
bit16 的 `0x604B9F6F` 写 `out+8`（不是 `*(ctx+8)`）也属实；但 **out+8 的 bit16
不是 dirty 字**，S0K 的 sim 用 `DIRTY=0x10000` 是测试注入，不是 stock 传播证明。

### 3.2 单页/同帧（失败）

- stub 只 `or 0x8`，**不清 bit16**：
  `mov (8,a3),d1; a2=d1; mov (a2),d0; or 0x8; mov d0,(a2)`。
- hit 的 `DIRTY` 输入是 `0x00010000`，输出 `0x00010008`；
  `HSL_S0K.BIN.sim.json` 的 `hit.dirty_bit3=08000100`。若该 dirty 进入
  dispatcher，A 与 B 两页的 consumer/uploader 都会走，不能声称“只开 A 页”。
- libsim 的 `--stop` 是 `0x604B979C`，**没有执行 0x604789CF**，也没有执行
  consumer/uploader；BUILD-NOTES §2 最后一句“在 libsim 里 … dispatcher 的两个
  调用点会被经过”不成立。`HSL-S0K.md` §6.1 承认“bit3 被 ISP 消费未证”，
  这是诚实的；但 §2 的 libsim 说法需要删掉。
- 标准帧顺序“builder/H1 → 0x60477F4C → refresh → consumer”仍是静态推断；
  没有同进程两帧或 H1→dispatcher 的实测。bit3 置位后是否在下一帧被帧准备覆盖、
  是否永久粘住，也未证。

修正要求：要么显式清 bit16（只保留 bit3），要么读-改-写前断言 bit16=0；
要么走一次性 arm 并在 dispatcher 后清 bit3。并给出同进程 H1→refresh 的调用证据，
否则只能写“静态推断”，不能写“会被调用”。

## 4. F3：表源（通过）

独立读取：

| 区域 | 非零字节 | CRC32 |
| --- | ---: | --- |
| stock `0x605F5A64` 288 B | 58 | `0x6C56FB68` |
| 288 B 全零 | 0 | `0xEBF26A52` |
| S0D payload `0x605F2700` 288 B | 82 | `0x94575A19` |
| S0K 表 `0x605F20CE` 288 B | 82 | `0x94575A19` |

BUILD-NOTES 已改正“stock 全 0”的错误；表源是 S0D 的 `0x605F2700`，S0K 复制到
`0x605F20CE`，CRC 一致。**F3 关闭**。

## 5. F6：d0（失败）

`0x604B9738`：

```
604B9738  mov (12,a0),a0     ; out
604B973B  clr d0             ; mask=0
604B973C  movhu d0,(964,a0)  ; out+0x3C4=0
604B9740  add 8,a0
604B9742  mov (a0),d0        ; d0=*(out+8)
604B9743  and 0xffffffef,d0  ; clear bit4
604B9749  mov d0,(a0)
604B974A  retf [],0x0
```

所以 close 的返回值是 `*(out+8)&~0x10`，不是 0。S0K 在 `0x605F2F3E` 执行
`clr d0`，把返回值强制为 0；sim 的 hit 用 `OUT+8=0x1F`，close 应返回
`0x0F`（sim 自己断言 `out8_bit4_cleared=0f000000` 也证明这点），却断言
`D0=0`。F6 仍是“改了表象，没有保留返回值”。虽然 H1 在 `0x604B979C` 立刻
重新读 d0，当前没有功能后果，但验收声明为假。修正：去掉 `clr d0`，让 close
的 d0 自然返回；若必须为 0，应在文档中说明“H1 不使用 d0，故意清零”，不能写
“保留 close 返回值 0”。

## 6. F4 / F5 / F7 与门禁

- **F4**：`patch_check --run` 实测 inserts `[PASS]`，reaches 两条 `[FAIL]`
  （`0x604B9781→0x604B97A3`、`0x604B9794→0x604B97AC`）；BUILD-NOTES 和
  `HSL-S0K.md` 都保留红色、没有声称全绿。诚实，通过。
- **F5**：`check_w3_island` 四个岛 `--exclude HSL_S0J,HSL_S0K` 全部
  `allow_overlaps=0`（309 区间/71 文件），`stock_all_zero=True`、`imm32_refs=0`、
  `func_starts_inside=0`。排除自身 allow 后 0 重叠，通过。
  但 S0K 与 S0J 共用 `0x605F20CE` 表、`0x605F2250` BANK；这种互斥仍只是文档声明，
  没有机器判据（低风险，后续可加）。
- **F7**：BANK 明确写“中性测试数据，不是有效 HSL”，没有把 0x3F003F00 当成画面
  改变证据。通过。
- **门禁**：`model_gate` MODEL_OK（8/7）；`audit_beta_pack` `[OK] hook=8414`；
  `verify_hsl_s0k_sim.py` `closed=true, 100/100, 8 cases`；`sha256sum` 与文档一致；
  `check_w3_island` 四岛 OK；`patch_check --run` 2 红保留。

## 7. 结论与必须修

**结论：FAIL / needs_revision。** 允许继续修包，不允许写卡。

必须修：

1. **F1b**：dirty 指针加段内/上界检查；`dirty=4` 不得进入 `*(dirty)`；增加
   `bad_dirty_range` 用例，失败只写 ERR。
2. **F2a**：明确单页策略：清 bit16 或断言 bit16=0；不能把 `0x00010008` 作为
   hit 通过值。
3. **F2b**：删掉“libsim 经过 dispatcher”的说法；补同进程 H1→refresh/consumer
   证据，或明确降级为静态推断；说明 bit3 的清除/一次性语义。
4. **F6**：去掉 `clr d0`（或改为明确“H1 不消费、故意清零”的文档），不要写
   “保留 close 返回值 0”。
5. **F5/F7 文档**：S0K/S0J 共用表/BANK 的互斥、BANK 非有效 HSL 已写；补机器
   互斥判据可选，不阻塞。

未做：真机、ISP 实际消费 bit3、同进程帧调用；这些不在本轮证据内。
