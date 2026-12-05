# P2 四条用例根入口收口（half_press / menu_ui / usb_ptp_file_access / mount_fs）

日期：2026-11-22 · 范围：只读取证，未刷机/未构建/未推送 · 证据等级沿用 MAP-PROGRAM §7.1（真机 / 模拟 / 静态已证 / 静态推断 / 未证）

本文件只回答一件事：四条用例各自能不能给出一条**静态已证入口**。能给的写清 PC 与证据链；不能的写明缺什么、下一步怎么取。t8 的模拟根（`docs/map/use-cases/EMU-ROOTS.md`）保留不动，本文与卡片中的 `模拟` 条目与静态条目分栏。

## 结论表

| 用例 | 静态已证入口 | 等级 | 仍缺 |
|---|---|---|---|
| mount_fs | `0x60EB8522`（[firmup] 挂载任务入口，任务表项 `0x6003A134`）；失败分支 `0x60EB859D` / `0x60EB8545` / `0x60EB8577` | 静态已证 | 插卡/无卡触发条件、任务表消费者、失败后是否继续 I/O |
| menu_ui | `0x60934EEB`（GUI_TASK/menu.task 入口）；创建 `0x6092D86C`、启动 `0x6092D8B7` | 静态已证 | MENU 键事件→GUI 状态机的消息路径；`on_menu` 槽位→画质映射 |
| usb_ptp_file_access | `0x6018DECD` / `0x6018DEEF`（TSK_PTPCOM / TSK_PTPACY 创建点）；`0x60E5837F` / `0x60E55060`（任务表项） | 静态已证（任务侧）/ 静态推断（名字绑定） | USB 主机事件→PTP 命令→文件 API 的端到端链；`tpc_ptp_utl_media_write` 地址 |
| half_press | `0x6017E21E`（UI_IN 任务入口）；`0x60E19DBC`（SERV_S1 注册点）；`0x6058C0B2`（AE 初始化入口） | 静态已证（地址）/ 静态推断（S1→AE 因果） | S1 半按事件→SERV_S1→AE/AF 评估的调用链；AF 失败分支 |

“静态已证”指：地址落在函数入口或表项上、由字节级反汇编/表项引用直接支撑；“静态推断”指地址与语义的对应来自名字串/邻接关系，尚未闭合调用链。二者都不等于真机。

## 复现命令

```bash
# 32 位立即数/表项引用（找任务表项、字符串引用）
python tools/pm_xref32.py 0x60EB8522 0x6017E21E 0x60934EEB

# 直接 call/jmp 引用（cia + disp，mn10300 语义；tools/xref_chain.py 的 up 结果需用本命令复核）
python - <<'PY'
import struct
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020
def sites(t):
    out=[]
    for i,b in enumerate(d):
        if b==0xCD and B+i+struct.unpack_from('<h',d,i+1)[0]==t: out.append(B+i)
        elif b==0xDD and B+i+struct.unpack_from('<i',d,i+1)[0]==t: out.append(B+i)
    return out
print([hex(x) for x in sites(0x60EB8522)])
PY

# 反汇编（必须给 FILE，否则退化成 selftest）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
  --base 0x60021020 --off $((0x60EB8522-0x60021020)) --len 0x100

# 函数归属（functions-index.json，字段 [start,size,conf,refs,thin]）
python - <<'PY'
import json
d=json.load(open('docs/map/functions-index.json',encoding='utf-8'))
rows=[(int(r[0],16),r[1]) for r in d['rows']]
a=0x60EB8522
print([(hex(s),z) for s,z in rows if s<=a<s+z])
PY
```

## 1. mount_fs

### 1.1 入口与失败路径（静态已证）

`0x60EB8522` 是一个 598 字节函数（functions-index：`0x60EB8522 size=598`），代码序：

| PC | 指令 | 说明 |
|---|---|---|
| `0x60EB8522` | `movm [d2,d3,a2,a3],(SP)` | 函数入口 |
| `0x60EB853C` | `call 0x60EB8774` | File Init；返回值 d0 |
| `0x60EB8543` | `beq 0x60EB8556` | 成功跳过 |
| `0x60EB8545` | `mov 0x60F6E874,a0` | 失败串 `[firmup]File Init Err.\n` |
| `0x60EB856C` | `call 0x60EB87B8` | Un Mount；d1 |
| `0x60EB8575` | `beq 0x60EB858E` | 成功跳过 |
| `0x60EB8577` | `mov 0x60F6EA8C,a0` | 失败串 `[firmup]Un Mount Err:` |
| `0x60EB8592` | `call 0x60EB8778` | file_mount（`d1=0x708` 参数） |
| `0x60EB859B` | `beq 0x60EB85B4` | 成功跳过 |
| `0x60EB859D` | `mov 0x60F6EAA2,a0` | 失败串 `[firmup]Mount Err:` |
| `0x60EB85B4` | `mov 0x60F6EAB5,a0` | 成功串 `[firmup]mount_ok\n` |

注意：三条失败分支打印后都**继续落到** `0x60EB85B4` 的 `mount_ok` 打印，失败不中止流程；是否有调用方据返回值回滚，尚未证。

### 1.2 入口形态：任务表项，而非直接调用

全镜像直接 call/jmp 扫描对 `0x60EB8522` 命中 0 处；`pm_xref32` 命中 1 处：RAM `0x6003A134`。该地址属于从 `0x6003A000` 起、步长 `0x1C` 的任务表：

- 表项 `0x6003A134` = `0x60EB8522`，`+4` = `0x2D`（优先级/ID），`+8` = `0x800`（栈）
- 同表 `0x6003A1A4` = `0x6017E21E`（UI_IN 任务），`0x6003A1C0` = `0x60089638` 等

→ 结论：`0x60EB8522` 由任务调度进入，静态可作为 mount 的根入口；表消费者（谁按表创建/启动任务）未定位。

### 1.3 仍缺

- 插卡/无卡/坏卡在哪里判定（媒体检测 observer `0x60B945AC`/`0x60B946EF` 与 `0x60EB8522` 的先后关系未证）。
- `0x60EB8774` / `0x60EB87B8` 的语义（File Init / Un Mount 是按错误串推断）。
- 失败后调用方行为；真机拔卡即可验证是否仍进 `mount_ok`。

## 2. menu_ui

### 2.1 GUI_TASK / menu.task 的创建与启动（静态已证）

`0x6092D847`（143 B）是 GUI_TASK 创建函数：

| PC | 指令 | 说明 |
|---|---|---|
| `0x6092D84C` | `mov 0x60934EEB,d0` | 任务入口 = menu.task |
| `0x6092D852` | `mov d0,(12,SP)` | 填创建参数块 +0xC |
| `0x6092D857` | `mov 0x2200,d0` → `(20,SP)` | 栈尺寸 0x2200 |
| `0x6092D861` | `mov 0x60BC373C,a1` | 任务名 `GUI_TASK` |
| `0x6092D86C` | `call 0x606B37FF` | 创建（tk_cre_tsk 风格） |
| `0x6092D875` | `beq 0x6092D88C` | 成功跳过 |
| `0x6092D87F` | `mov 0x60BC3745,a1` | 失败串 `Error. TaskCreateFail!.` |
| `0x6092D8B7` | `call 0x606B4403`（d1=1） | 启动任务 |

调用者：GUI 初始化函数 `0x60917FA5` 在 `0x60918019` 调 `0x6092D847`，随后 `0x60918026` 把 task id 存 `0x618C1FA4`、`0x60918028` 置 `0x618C1F9C=1`。另有第二调用点 `0x609182BC`。

→ 静态根：`0x60934EEB`（task_entry），创建点 `0x6092D86C`，启动点 `0x6092D8B7`。

### 2.2 启动条件

- 创建/启动都在 GUI 初始化里**无条件**执行；创建失败才走错误串分支。
- 表消费点仍是既有静态根：`0x609A1B5B`/`0x609A1B85`（sid 表 `0x60C6D240`）、`0x60A5DBE1`（选项表 `0x60D73B30`）、`0x6037F7C0`（Picture Mode 顺序表）。
- 模拟根（保留）：`0x60180655`（UI_IN push）、`0x602C90ED→0x602E2EB2`、`0x6092B10F→0x60910631`、`0x602F438D`、`0x602E3B97`。

### 2.3 仍缺

- MENU 键从 UI_IN 任务到 GUI 状态机的消息号/队列未闭合（`0x6092D8B7` 之后的 `act_tsk`/`wakeup` 是否只在开机一次也未证）。
- 菜单槽位→画质的第二套映射（真机只改顺序表会黑屏）仍未定案。

## 3. usb_ptp_file_access

### 3.1 任务侧入口（静态已证）

开机初始化任务 `0x6018D857`（1993 B）内，按名字创建并启动：

| PC | 指令 | 名字串 |
|---|---|---|
| `0x6018DECD` | `mov 0x601ADA8E,a0` | `TSK_PTPCOM` |
| `0x6018DED3` | `call 0x6006BE17` | 建对象 |
| `0x6018DEDA` | `call 0x60E58335` | PTPCOM 初始化 |
| `0x6018DEE8` | `call 0x600697FF`（栈 `0x60040CB8`） | 启动 |
| `0x6018DEEF` | `mov 0x601ADA99,a0` | `TSK_PTPACY` |
| `0x6018DEF5` | `call 0x6006BE17` | 建对象 |
| `0x6018DEFC` | `call 0x60E55018` | PTPASY 初始化 |
| `0x6018DF0A` | `call 0x600697FF`（栈 `0x60040CBA`） | 启动 |
| `0x6018DF75` | `call 0x60EB8774` | 随后进入挂载路径 |

任务表同区（`0x60039D98` 起、步长 `0x1C`）：

- `0x60039E40` = `0x60E5837F`（PTPCOM 任务主体：`0x6006932D` 取消息，按 `(40,SP)` 的 1/2 分派 `0x60E583F7`/`0x60E58413`）
- `0x60039E5C` = `0x60E55060`（PTPASY 任务主体，与 `0x60E55018` 邻接；名字绑定为静态推断）

文件 API 入口沿用既有静态根：`0x60E5FA6B`（fat_read）/`0x60E5FD2E`（find_dos_file）/`0x60E5FC05`（DeleteDosFile）/`0x60E5FE3D`（create_dos_dir）/`0x60E60647`（dcf_mount），调用者 `0x60E5A415`（`0x60E5A473` 调 fat_read），其上游 `0x60E597A7`。

### 3.2 仍缺（端到端）

- USB 主机枚举/命令到达哪个中断或回调，如何把 SCSI/PTP 命令投进 `0x60E5837F` 的消息队列——无一手证据。
- `tpc_ptp_utl_media_write` 地址仍未定位（串 `0x60F513D8` 无 4 字节引用）。
- `0x6006BE17` 是“按名字建对象”的通用封装（402 个调用点），其对象名到任务 id 的映射未证。

→ 卡保持 `unverified`：任务侧入口静态已证，端到端未证。

## 4. half_press

### 4.1 三条静态线索（地址已证，因果部分为推断）

1. **UI_IN 任务入口 `0x6017E21E`**（283 B）。`pm_xref32` 命中任务表 `0x6003A1A4`（同表 `0x6003A134` 是 mount 任务），说明物理按键扫描/组投递由该任务承载。E120 ports 记 `ui_in.task 0x5015D1FE` → runtime `0x6017E21E`，与表项一致。
2. **SERV_S1 注册点 `0x60E19DBC`**。函数 `0x60E19DA0`（73 B）：
   - `0x60E19DB5 call 0x60037DCB`（取 id）
   - `0x60E19DBC mov 0x60F300CA,a0`（串 `SERV_S1`）
   - `0x60E19DC2 call 0x6006BE17`（按名字建对象，与 TSK_PTPCOM 同一封装）
   - `0x60E19DD2 call 0x600366EB`（d1=1，参数 `0x60040FEA`）
   相邻函数 `0x60E19DE9` 以同构代码注册 `SERV_S2`；`SERV_F1`/`SERV_F2` 也在此注册。名字串连续位于 `0x60F300CA`（`SERV_S1\0SERV_F1\0SERV_S2\0SERV_F2\0`）。
3. **AE 初始化入口 `0x6058C0B2`**（52 B）。唯一直接调用点 `0x605978B7`，属函数 `0x6059781C`；E120 ports 记 `ae.init 0x5056B092` → runtime `0x6058C0B2`。

### 4.2 为什么还不能算“半按根”

- `SERV_S1` 只证明“存在以 S1 命名的服务对象注册”，**没有**证明它由物理 S1 键触发，也没有证明其后接 AE/AF 评估。
- AE 初始化入口只证明 AE 模块的初始化函数存在；半按事件是否调用它、何时调用，未证。
- 模拟侧（EMU-ROOTS.md）只看到 HLE 合成的 `CBC_SHOOTING_COMMON 0x606A7B89`（`d0=0xd5/0xd6`），真实 AE/AF 链在 emu 中不存在。

→ 卡片保持 `root_undetermined`，但 `roots` 里增加上述三条静态线索并分级；模拟根保留。

### 4.3 下一步

- 真机：S1 半按时在 `0x60E19DC2` 之后的对象消费点、`0x605978B7`、`0x606A7B89` 下断，确认顺序。
- 静态：按名字串过滤 `0x6006BE17` 的 402 个调用点，找 `SERV_S1` 对象的消费者（可能在 `0x60E19DA0` 邻接的注册/查找函数里）。
- 扩展 HLE：给 `SERV_S1` 对象加消息钩子，记录 S1 down 后第一条消息号。

## 5. 未证清单（本文件新增）

| 编号 | 未证项 | 取法 |
|---|---|---|
| P2-U1 | S1 半按事件→SERV_S1→AE/AF 的调用链 | 真机断点 / 扩展 HLE |
| P2-U2 | AF 不锁/失败分支 | 从 `0x6058C0B2` 返回值消费者上追 |
| P2-U3 | MENU 键事件→GUI 状态机的消息号 | 扩展 HLE 记录 UI_IN 投递 |
| P2-U4 | 菜单槽位→画质第二套映射 | 真机对照 / 表交叉引用 |
| P2-U5 | USB 主机事件→PTP 命令→`0x60E5837F` 队列 | 真机 USB 抓包 / 扩展 HLE |
| P2-U6 | `tpc_ptp_utl_media_write` 地址 | 邻接函数扫描 / 偏移表 |
| P2-U7 | 插卡/无卡判定与 mount 任务启动者 | 追任务表消费者 / 真机拔插 |
| P2-U8 | mount 失败后调用方是否继续 I/O | 真机拔卡 |
