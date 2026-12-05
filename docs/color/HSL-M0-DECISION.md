# M0 根因裁决与 M1 拆分（t274）

状态：**PASS_WITH_FINDINGS**。
只读交叉审计：未构建、未写卡、未刷机。本文所有“能开机/能进 JPEG”的结论都只在
libsim / 字节层面成立，不等于真机通过。

## 0. 结论

1. **旧 M0（文档对象 `ebd5bded…`）的 boot loop 根因闭合到两处 `DC` 位移编码**：
   tap 桩尾把绝对地址 `0x604B812A` 填进 PC 相对 `jmp`，实际跳
   `0x605F2532 + 0x604B812A = 0xC0AAA65C`；APP1 桩尾同理跳 `0xC0AEB592`。
   独立把当前桩尾改回这两个绝对值，libsim 分别复现
   `PC=0xC0AAA65C`、`PC=0xC0AEB592` 的 `memory_fault`。这是 **旧 M0 的直接根因**。
2. **当前 `build/HSL_M0.BIN` 不是文档审计的那一版**：当前 sha256
   `15ace6670d7d2e159b58ed26c4d30cb54237faa3dfe6fa5c577e37cc368129bf`（M0B），
   文档写的是 `ebd5bded…`。M0B 的两处桩尾已经是正确的相对位移
   （tap `dc f2 5b ec ff` → `0x604B8124`；APP1 `dc 21 69 f0 ff` → `0x604F8F56`），
   字节差异仅 122 B。**旧 M0 废弃；M0B 是修复后的新候选，不是“已验证能开机”的包。**
3. **旧 M0 的“APP1 栈少回 0xE0”不是根因，且该说法本身错误**：
   `f8 fe f0` 的 `add 0xf0,SP` 在 CPU 上按 imm8 符号扩展为 **-0x10**；
   随后 `f8 fe 10` 是 `+0x10`。libsim 以 SP=0x61E30000 跑 APP1 桩，第一次
   `mov a0,(28,SP)` 落在 `0x61E2FFF0`（= SP-0x10），证明它是减 16，不是加 240。
   当前 APP1 桩返回 `0x604F8F56`、`20/20`，SP 平衡。t272 的这条“第二缺陷”应撤回。
4. **M0 废弃、M1 拆两步：同意**。但要修正验收：
   - **M1a（tap-only）**能证“开机不循环 + tap 命中”，**不能单独在真机证 key**：
     它只把 key 写进 `0x605F25C0`，没有读回通道。
   - **M1b（marker）**才能证 key 进了照片；推荐由 tap 直接写
     `X+0x8F8=0x61894CF4`，让 **stock APP1** 带进 UserComment；不要再把
     APP1 桩放回 `0x605F2600`（会重新引入岛重叠和 E3/E4 类风险）。
   - 表/mask 不放进 M1a/M1b；它们是后续 M1c/生效验证。
5. **仍需真机**：M0B/M1a 的实际 boot、首次 LV 时序、栈余量、`0x605F25C0`
   运行期是否被写、M1b marker 是否真进 JPEG。静态全绿不能替代这些。

## 1. 对象与关键字节

| 项 | 值 | 证据 |
| :-- | :-- | :-- |
| 旧 M0（文档） | sha256 `ebd5bded…e51b4fc` | t272/t273；旧包文件未在 `build/` 留存，本文用文档字节 + 当前桩替换复现 |
| 当前 M0B | `build/HSL_M0.BIN` 69,599,232 B，sha256 `15ace667…368129bf` | `sha256sum` |
| M0B 与 stock 差异 | 122 B / 9 个连续段，首 `0x604B811D`，末 `0x605F2639` | 独立逐字节 diff |
| tap 钩 | `0x604B811D` `dc e3 a3 13 00 cb` → `0x605F2500`；resume `0x604B8124` | 实读/反汇编 |
| tap 桩 | `0x605F2500` 55 B，尾 `dc f2 5b ec ff` | 实读 |
| APP1 钩 | `0x604F8F4E` `dc b2 96 0f 00 cb cb cb` → `0x605F2600`；resume `0x604F8F56` | 实读 |
| APP1 桩 | `0x605F2600` 58 B，尾 `dc 21 69 f0 ff` | 实读 |
| 数据 | `0x605F25C0` 32 B（KEY/备份/计数区） | `HSL_M0.allow.json` |
| 岛 | stub 55 / DATA 32 / app1 58；stock 全零 | allow + 实读 |

M0B 的 `build/HSL_M0.BIN.sim.json` 写：`tap_key` actual sim `returned 11/11`；
`app1_marker` 是 `static`（harness 不映射 `0x61894CF4`，未执行）。**不能用它证明
APP1 实际执行**；本轮用 libsim 单独补了 APP1 桩执行，结果见 §3。

## 2. 根因闭合与替代解释

### 2.1 已闭合到具体写

旧 M0 的 tap 桩尾：

```
605F2532  dc 2a 81 4b 60   jmp 0x604B812A  ; 被当作 disp32
target = 0x605F2532 + 0x604B812A = 0xC0AAA65C
```

旧 M0 的 APP1 桩尾：

```
605F2635  dc 5d 8f 4f 60   jmp 0x604F8F5D  ; 被当作 disp32
target = 0x605F2635 + 0x604F8F5D = 0xC0AEB592
```

独立复现（把当前桩尾替换成上述 5 B，再 libsim）：

| 桩 | 结果 |
| :-- | :-- |
| tap bad tail | `status=memory_fault`，`PC=0xC0AAA65C`，12 attempted/11 completed |
| tap fixed tail | `status=returned`，`PC=0x604B8124`，11/11，KEY 写入 `0x605F25C0` |
| APP1 bad tail | `status=memory_fault`，`PC=0xC0AEB592`，21/20 |
| APP1 fixed tail | `status=returned`，`PC=0x604F8F56`，20/20，`0x61894CF4='P02M'` |

这说明 **`DC` 后 4 B 是 PC 相对位移、不是绝对地址**；两处旧桩都会跳进未映射区。
tap 在 LV/发布链上，开机后首帧就命中，因此表现为“开机即重启”。

### 2.2 替代解释逐一排除/降级

- **APP1 的坏 jmp**：是真实缺陷，但 APP1 的 5 个调用点都在照片/JPEG 装配路径；
  没有 boot init 调用者，不能解释开机循环。它是“照片里 marker 不出现”的独立链。
- **APP1 SP 不平衡**：**不成立**。`f8 fe f0` = `add -0x10,SP`（libsim 在
  `SP-0x10` 处 fault 证明符号扩展），`f8 fe 10` = `add +0x10`；恢复后返回。
  t272 的“少回 0xE0”应删。
- **0x604B811D 边界**：6 B 窗口只覆盖到 `0x604B8122`，stock `cmp` 跨到
  `0x604B8123`；桩完整重放 `mov d1,d2` + `cmp`，resume `0x604B8124` 是 `bcc`
  起点，语义闭合；全镜像无分支以该 6 B 为目标（t272 静态普查）。
- **保存区/flash**：`0x605F25C0..` 在 seg3 RAM（`0x603F0000..0x60662000`），
  不是 flash；写有效。
- **岛覆盖**：M0B 只改 122 B；`0x605F2500/25C0/2600` 是 stock 零区；
  M0 与 H1PROBE3 同址、与 T0bL/T0bA2/P40b/P4T0/P1x 互斥。M0B 与 H1PROBE3
  不能叠加，但单独刷 M0B 不会被 H1 钩拉进 M0 桩。
- **boot 可达性**：函数 `0x604B8098` 只有 `0x604AA237`（LV/发布 thunk）与
  `0x604B85C9`（帧/格式 builder）两个调用者，均非 boot init；但开机后立刻进 LV，
  首帧即可命中。om-emu 3,644,955 条指令内命中 0，只是弱否定（om-emu 不驱动
  预览链），不能据此说 boot 不可达，也不能证明可达。
- **M0B 仍可能循环的其它原因**：APP1 在 boot 路径上（无证据）；栈余量（未测）；
  `0x605F25C0` 被其它路径复用（静态未见，需真机）；LV 首帧早于 seg3 装载
  （静态判断否，需真机）。这些是 **M0B 真机待验项**，不是旧 M0 根因的替代解释。

**根因状态：旧 M0 的 boot loop 已闭合到 tap 桩尾绝对位移；APP1 坏 jmp 是独立
潜在缺陷；SP 不平衡说法撤回。M0B 已无这两处坏 jmp，但尚未有 boot 证据。**

## 3. H1PROBE3 与 M0 的差异

| 项 | H1PROBE3 | 旧 M0 | M0B |
| :-- | :-- | :-- | :-- |
| tap 钩 | 无 | `0x604B811D` | 同 |
| tap 桩尾 | — | `dc 2a 81 4b 60`（跳飞） | `dc f2 5b ec ff`（→8124） |
| APP1 桩 | `0x605F2600` 78 B，尾 `dc 0d 69 f0 ff`（→8F56） | `0x605F2600` 58 B，尾 `dc 5d 8f 4f 60`（跳飞） | 58 B，尾 `dc 21 69 f0 ff`（→8F56） |
| 结果 | 能开机/拍照 | 开机循环 | 未真机验证 |

差异足以解释旧 M0：H1PROBE3 没有 tap 钩，且其 APP1 桩尾是相对；旧 M0 的
tap 桩尾是绝对，且 tap 在开机首帧路径上。**但差异只解释旧包**；M0B 修好后
是否 boot，需要真机确认。

t273 表里把 H1PROBE3 的 APP1 桩写成 `0x605F2500` 是错的：H1PROBE3 allow 是
stub `0x605F2500` 82 B、app1 `0x605F2600` 78 B。t273 的 tap 钩字节
`dc 3e c3 13 00` 也与实际 `dc e3 a3 13 00` 不符；t272 的 47 B 应为 55 B。
这些是文档误差，不影响根因，但需订正。

## 4. M0 裁决

- **旧 M0（`ebd5bded…`）废弃，不再上卡**。它是 boot loop 的直接原因，且已被
  M0B 取代；不要再用旧包做任何真机试验。
- **M0B（`15ace667…`）是修复后的实验包，不是可发布包**。两处相对位移、APP1
  SP 平衡、tap resume 0x8124 都已字节级确认；tap/APP1 桩在 libsim 返回。
  但 **没有 boot 实测**；第 47 张卡的“写入/回读一致”只证明字节，不证明能开机。
  如果 M0B 真机能开机，它是“编码修复”的验证包；如果仍循环，说明还有别的
  boot 期写/时序，不能用“静态全绿”盖章。
- **不建议继续扩 M0**：M0 只是诊断包；M1 才是采样路线。

## 5. M1 拆分裁决

### 5.1 M1a：tap-only（先证开机，不证 key 进照片）

| 项 | 方案 |
| :-- | :-- |
| 钩 | `0x604B811D` 6 B，`dc` 相对 → `0x605F2500` |
| 桩 | `0x605F2500`，≤`0xBF`（给 DATA 留 1 B）；只保存/恢复 d1/d2/a2；重放 `mov d1,d2` + `cmp 0x1010066,d2` |
| 数据 | `0x605F25C0` 16 B：KEY/CNT/LAST/magic |
| 尾 | `dc f2 5b ec ff` → `0x604B8124`；resume 必须是 `bcc` 起点 |
| 守卫 | `d1==0` 跳过（不写 key，只计数或直接返回） |
| 删除 | 无 APP1 岛、无表/mask、无 `0x605F2600` |
| 验收 | 真机：能进 LV/菜单、不循环；tap 命中（可用 RAM 计数，但真机无读回则只能看“不循环”）；libsim：`returned 11/11` |
| 回退 | P0S0B（`9d47f519…`）→ stock |

**验收限制**：M1a 只写 `0x605F25C0`，没有真机读回通道，所以它 **不能单独证明
key 正确**；只能证明“tap 修好后 boot 不再被它打断”。把“key”作为 M1a 的
硬验收会造出一个无法观测的指标。

### 5.2 M1b：marker（证 key 进照片）

推荐 **tap 直接写 `X+0x8F8`**，不使用 APP1 桩：

| 项 | 方案 |
| :-- | :-- |
| 钩/桩 | 同 M1a，桩内加 8 B：`'P02M'` + KEY 写到 `0x61894CF4`（`X+0x8F8`，UC+0x6C） |
| APP1 | 保持 stock `0x604F8F4E`；由 stock APP1 把 X 的 UserComment 带进 JPEG（静态推断） |
| 验收 | 真机：M1a 的开机成立；拍一张，`exiftool -UserComment` 含 `P02M`+key；不循环 |
| falsifier | JPEG 无 `P02M` 而 libsim 的 `0x61894CF4` 有 → B 案不成立，退回 M1a + 另找读回 |
| 回退 | M1a（marker 失败但 boot 正常）；boot 失败 → P0S0B |

**不推荐**把 APP1 桩放回 `0x605F2600`：它重新占用 P40b/P4T0/P1x 的岛，且需要
E3/E4 修复；如果必须做 APP1 桩，尾必须是 `dc 21 69 f0 ff`→`0x604F8F56`，
并保留 58 B 岛，风险高于 tap 直写。

### 5.3 M1c（后续）

表/mask/uploader/十指针不在 M1a/M1b；等 M1b 证 key 后再做，否则无法区分
“marker 没进照片”是 tap 问题还是表/ISP 问题。

## 6. 必须真机验证

1. M0B/M1a 的实际 boot：能否进 LV、首帧是否命中 tap、是否循环。
2. tap 栈余量（M1a 无栈；M1b 只加 8 B 写，不借栈）。
3. `0x605F25C0` 运行期是否被其它路径写；M1a 的 KEY 是否被覆盖。
4. M1b 的 `0x61894CF4` 是否在 X 初始化后写、stock APP1 是否读 UC 文本、
   marker 是否被后续 stock 覆盖。
5. LV 首帧与 seg3 装载的精确时序（静态判断 seg3 早于调用者，但未真机断点）。
6. 卡上 M0B 的写入/回读一致只证明镜像字节，不证明 boot；不要把回读当通过。

## 7. 复现与证据

```bash
sha256sum build/HSL_M0.BIN
# 15ace6670d7d2e159b58ed26c4d30cb54237faa3dfe6fa5c577e37cc368129bf

# 独立 diff：122 B，9 段；钩/桩字节见 .tmp/t274/check.py
python .tmp/t274/check.py

# 当前 M0B tap：returned 11/11，KEY=01000101
python tools/em10_run.py --image .tmp/hsl_h1probe/decoded.bin \
  --pc 0x605F2500 --stop 0x604B8124 --code 0x605F2500:0x37 \
  --rw 0x605F25C0:0x20 --reg D1=0x01010001 --reg D2=0 --reg A2=0 \
  --poke 0x605F2500=$(xxd -p .tmp/t274/m0_tap.bin | tr -d '\n')

# 当前 M0B APP1：returned 20/20，PC=604F8F56，UC+0x6C='P02M'
python tools/em10_run.py --image .tmp/hsl_h1probe/decoded.bin \
  --pc 0x605F2600 --stop 0x604F8F56 --code 0x605F2600:0x3a \
  --rw-any 0x61E2FFE0:0x100 --rw-any 0x61894CF0:0x20 \
  --rw-any 0x605F25C0:0x10 --reg SP=0x61E30000 --reg A0=0x61E20000 \
  --reg A1=0 --reg D1=0 --poke 0x605F2600=$(xxd -p .tmp/t274/m0_app1.bin | tr -d '\n')

# 旧坏尾复现：PC=0xC0AAA65C / 0xC0AEB592
python tools/em10_run.py ... --poke 0x605F2500=$(xxd -p .tmp/t274/tap_bad.bin | tr -d '\n')
python tools/em10_run.py ... --poke 0x605F2600=$(xxd -p .tmp/t274/app1_bad.bin | tr -d '\n')
```

## 8. Findings

- **F1 high**：t272/t273 审计对象是旧 M0 `ebd5bded…`；当前 `build/HSL_M0.BIN`
  是 M0B `15ace667…`，两处坏尾已不在。文档必须区分旧包与 M0B，不能把旧包的
  根因直接写成 M0B 已通过。
- **F2 medium**：t272 的“APP1 add 0xf0/add 0x10 少回 0xE0”错误；`f8 fe f0`
  是 -0x10（libsim 在 SP-0x10 fault 证明），当前 APP1 SP 平衡。撤回该缺陷。
- **F3 medium**：t273 的 tap 钩字节 `dc 3e c3 13 00` 与实际 `dc e3 a3 13 00`
  不符；H1PROBE3 app1 地址表写成 `0x605F2500`（实际 `0x605F2600`）；
  t272 的 tap 桩 47 B 应为 55 B。订正文档。
- **F4 high**：M1a tap-only 不能单独证明 key；它只写 RAM 无读回。M1a 验收只能
  是 boot/no reset；key 进照片必须由 M1b marker 或额外读回包证明。
- **F5 medium**：M1b 推荐 tap 直写 `X+0x8F8`，不要把 APP1 桩放回 `0x605F2600`；
  否则重新引入岛重叠与 E3/E4。
- **F6 low**：M0B 已写第 47 张卡并回读一致，但这是字节证据，不是 boot 证据；
  本轮未由 qa 写卡。

## 9. 裁决

- **旧 M0 废弃**；M0B 仅作为编码修复验证包，不作为发布/量产路线。
- **M1 拆 M1a / M1b**：M1a 先证 boot（不承诺 key 可读）；M1b 用 tap 直写
  UserComment 证 key 进照片；表/mask 推后到 M1c。
- 在这些真机项完成前，不能用“静态全绿”或“卡回读一致”替代 boot/JPEG 证据。
