# HSL-A10：文件服务命令追踪

状态：已构建、静态门通过、libsim 4 例通过；**未写卡**。  
目的：不再猜 fclose，先记录 JPEG 收尾到底给文件服务发了什么命令。

## 为什么做

A8/A8B/A9 三个直接 `call 0x60564832` 的站点（`0x604638C6`、`0x6046405C`、`0x60465D92`）真机 `close_seen` 全 0。  
继续换 fclose 点是盲试。A10 改抓分发器入口 `0x604633A8`：

- `d1 = *(a0+8)`；
- 低 5 位索引 `0x605CDF28`；
- 记录命令低字节、最近一条、已见命令位。

## 钩与桩

- 钩：`0x604633A8` 6 B `92 43 0c 22 08 76` → `jmp 0x605F2920` + `nop`，返回 `0x604633AE`。
- 桩 `0x605F2920`（87 B）先复刻 stock 6 B：
  `mov a0,a2; mov a0,(12,sp); add 8,a2; mov (a2),d1`
  然后：
  - `0x605F2A90` 计数 +1；
  - `0x605F2A91` 最近命令低字节；
  - `0x605F2A92` 位图：bit0=见过 `0x02`，bit1=见过 `0x08`，bit2=见过 `0x80`；
  - 跳回 `0x604633AE`，由 stock `clr d2` 继续。
- APP1 在 `UserComment+0x6C` 写 `P02D`，`+0x70` 计数、`+0x71` 最近命令、`+0x72` 位图、`+0x73` 原 flag。

## 静态门

- `audit_beta_pack`：OK。
- `patch_check --blob ... --jump`：三个钩全部 PASS。
- `check_stub_region --target 0x605F2600 --caller 0x604633A8`：STUB_OK。
- `second_verify --base stock`：PASS，block=0，warn=46（全是已登记桩区）。
- reach 仍被 stock `0x604B9781 bne 0x604B97A3` 判“可绕过”，是已知旧项。

## libsim

从 `0x605F2920` 起跑，`a0` 指向命令结构，`a0+8` 放命令；断在 `0x604633AE`：

| cmd | count | last | mask |
|---|---:|---:|---:|
| `0x02000000` | 1 | 0x02 | 0x01 |
| `0x08000000` | 1 | 0x08 | 0x02 |
| `0x80000000` | 1 | 0x80 | 0x04 |
| `0x01000000` | 1 | 0x01 | 0x00 |

`d1` 保持命令值，`a2=a0+8`，PC=`0x604633AE`，无 fault。  
这不证明真实 JPEG 会发命令，也不证明 close/ISP 消费；只证明“若分发器被调用，记录正确”。

## 真机读法

第二张 JPEG 起，读 `UserComment+0x6C..0x73`：

- `P02D` 存在 = APP1 标记生效；
- `count` = 本 boot 至今命令数；
- `last` = 最后一条命令低字节；
- `mask` bit0/1/2 = 是否见过 `0x02`/`0x08`/`0x80`。

若 `count=0`：JPEG 根本不走命令表。  
若 `mask` 只有 bit1：只有 write，没有 close 命令。  
若 bit0/2 出现：close 命令发过，后续查它为什么没进 `0x60464035` 的 fclose 分支。

## 产物

- `build/HSL_A10.BIN` sha `4d0ad1e68d13b8bda3c34d4c1d44f9670722efaccbbbdc65ae35d204d5f77b1f`
- `build/HSL_A10.allow.json`
- `build/HSL_A10.BIN.sim.json`
- `.tmp/hsl_a10/dec/00_0100_40300020.decoded.bin`

## A10 真机结果（2026-11-27）

A10 已写第 21 张卡（20/24，不占额度），用户拍 139–142：

| 文件 | P02D | count | last | mask | flag |
|---|---|---|---:|---:|---:|---|
| 139 第一张 | 无 | — | — | — | — |
| 140 | 有 | 0 | 0x00 | 0x00 | E1 |
| 141 | 有 | 0 | 0x00 | 0x00 | E2 |
| 142 | 有 | 0 | 0x00 | 0x00 | E2 |

`count=0` 在第二张起仍为 0，说明 **JPEG 收尾没有经过 `0x604633A8` 命令分发器**（至少没有走到钩子）。A10 只排除了“命令表 close”这一条，不证明 close 具体在哪。

结论：文件服务命令表不是 JPEG 的写/关路径；继续在这个表里找 close 没有意义。下一步要么从 JPEG 写卡调用侧静态找实际 fileif 低层入口，要么按已记录的备选 1（look 对象载体）绕开 close。

未写卡；卡上 A10（20/24）。
