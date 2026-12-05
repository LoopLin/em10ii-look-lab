# post-capture 修订：C1/C3 的 JPEG 门控与 out 可得性

- 任务：t245（只读静态 + libsim 设计；未构建、未写卡、未刷机）
- 输入：`stock/OLY_E_120_1400_0000_0000.BIN`（解码镜像）、`docs/map/segments.json`、`docs/map/functions-index.json`
- 前置：t242（`docs/color/HSL-POSTCAP-HOOK.md`）；t244 已否掉 C2
- 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 推理

## 0. 结论

1. **C1/C3 属于 `CMD:DCF_RECNODE`（命令码 `0x10040000`）**，不是普通 close：命令分发器 `0x604633A8` 用 `key = cmd + 0xF0000000` 查 `0x605CDF28` 哈希表，`key=0x40000` 的 handler `0x60463807` 先打印 `[AVM_FILE_IF] CMD:DCF_RECNODE`（`0x605CDC60`），再走 `0x60463814..0x604638E1`。普通 `CMD:CLOSE` 是 `key=0x80`（handler `0x60463488`，字符串 `0x605CDB1D`），走的是另一条 `fclose` 包装（`0x60464035`），**不经过 C1/C3**。
2. **C1 `0x604638E1` / C3 `0x604638CD` 只在 DCF_RECNODE 内**：`0x604638C6 call 0x60464832(fclose)` → `0x604638CD bra 0x604638E1`；节点为空（`0x60463885 cmp 0,a2; beq 0x604638CF`）的出错路径也在 `0x604638DC` 之后汇合到 `0x604638E1`。⇒ 以“落在该 handler”作门控，已经排除了其它 close；但**成功/失败两种情况都会到 C1**（`d3` 状态在 fclose 时已被覆盖）。
3. **在 C1/C3 拿不到 HSL 的 `out`（判死）**：`out = *(obj+0xC)` 是帧管线对象；C1 处的寄存器/栈是 file-if 的：`(12,SP)`=file-if 请求对象、`a2`=文件句柄（`0x60463885` 后，fclose 之后不保证）、`(24/28/32,SP)`=DCF 节点表派生值。三者都不含显示帧对象。唯一可能的来源是 ARM5 在 H1 时把 `out` 存进自己的 RAM —— 但 DCF_RECNODE 发生在 JPEG 编码+写卡之后（至少数十毫秒、若干帧之后），**当帧的 `out` 极可能已释放/复用**；用陈旧指针清位是写坏别人的风险，不是“可得性”问题而是安全性问题（静态推断 + 推理）。
4. **与 stock 清状态函数没有调用关系**：`0x604B9738`（清 mask/bit4）的 4 个调用者（`0x604B9797/0x604B9863/0x604BA7E1/0x604BABA5`）、`0x604B9F6F`（置 bit16）的 4 个调用者、`0x604BA4DA`（清 bit16，内联于 `0x604B9F51`）全部在 HSL 选择/构建/ART 代码内，**DCF_RECNODE 路径一个都不经过**（静态已证）。⇒ post-capture 清状态只能新增代码，不能“复用现有调用”。
5. **即使挂上，时间也偏晚**：绿屏在拍照后第一帧 LV 就已经出现（帧管线在 DCF_RECNODE 之前就已把假表上传到 ISP bank 页），C1 是“写卡完成”而不是“最后一帧完成”。清 mask/bit16 只能阻止**下一张/下一帧**继续上传假表，当张画面不会恢复（与 t242 §5 一致）。

## 1. file-if 命令表（静态已证）

分发器 `0x604633A8` 入口：`d1 = *(a0+8)`（命令字），先做范围检查 `0x10000001..0x12000000`，再 `add 0xf0000000,d1`（取低 24 位语义），`key = d1`；`index = (d1 & 0x1F)*8` 查 `0x605CDF28`（8 B/项 `{key, handler}`，线性探测 +8，空槽 key=0）。

| key | 命令 | handler | 日志字符串 |
|---|---|---|---|
| 0x40 | `CMD:OPEN` | `0x60463470` | `[AVM_FILE_IF] CMD:OPEN` |
| 0x80 | `CMD:CLOSE` | `0x60463488` | `[AVM_FILE_IF] CMD:CLOSE` |
| 0x100 | `CMD:READ` | `0x604634A0` | `CMD:READ` |
| 0x200 | `CMD:WRITE` | `0x604634B8` | `CMD:WRITE`（→ `0x60463E82 write_rec`） |
| 0x400 | `CMD:SEEK` | `0x604634D0` | `CMD:SEEK` |
| 0x800 | `CMD:GET_POS` | `0x604634E8` | `CMD:GET_POS` |
| 0x20 | `CMD:STREAM_GET_POS` | `0x6046345C` | `0x605CDAE5` |
| **0x40000** | **`CMD:DCF_RECNODE`** | **`0x60463807`** | **`[AVM_FILE_IF] CMD:DCF_RECNODE`（`0x605CDC60`）** |

命令码 = `0x10000000 | key`（DCF_RECNODE = **`0x10040000`**）。

DCF_RECNODE handler 主体（`0x60463807` 起）：

```
60463807 mov 0x4,d0 ; mov 0x605cdc60,a0 ; call 0x60462c3f   ; 日志
60463814 mov (12,SP),a0 ; mov d2,d3
60463817 mov (4,a0),d0            ; 命令对象 +4 = 记录索引
6046381A mov 0xa1c1f5cc,a0        ; DCF 目录表
60463826 movbu (d0,a0),d0 ; extb d0 ; cmp 0,d0 ; beq 0x60463830
...
60463850 ... 计算节点（mulqu 0x140 / 0x30）
6046387E call 0x60564829          ; fopen 包装（a1="rd"，返回句柄在 a0）
60463885 mov a0,a2 ; cmp 0,a2 ; beq 0x604638cf   ; 节点空 → 出错日志
604638A6 call 0x6054a9ee,[a2,a3],0x20             ; DCF 节点更新（recnoS）
604638AD mov d0,d1 ; exthu d3 ; cmp 0,d3 ; beq 0x604638c5
604638C6 call 0x60464832,[d2,a2,a3],0x10          ; fclose
604638CD bra 0x604638e1                            ; ← C3（成功分支）
604638CF ... 出错日志 ; 604638DC call 0x60462cdd
604638E1 mov 0x4,d0 ; mov 0x605cd84d,a0 ; call 0x60462c3f   ; ← C1
604638EE mov (32,SP),a2 ; asl 0x6,d2 ; add d2,a2
604638F5 mov 0x2,d0 ; movhu d0,(a2)      ; 节点状态 = 2
604638FE movbu d0,(88,a1)                ; 记录状态字段 = 4
```

## 2. JPEG 门控：能到什么精度

- **可用的门控**：站点本身（C1/C3 只在 DCF_RECNODE handler 里）⇒ 不会在普通 `CMD:CLOSE`/`READ`/`WRITE` 上误触发（静态已证）。DCF_RECNODE 是“记录节点定稿”（rename/收尾）命令，语义上就是“这张 JPEG 的记录完成”。
- **不可用的门控**：成功 vs 失败。`d3`（`0x604638AD` 的 DCF 更新返回值）在 `0x604638C6` 的 fclose 之后不再可靠；C1 到达时 `d0` 已被 `mov 0x4,d0` 覆盖。要把“节点写入成功”作为门控，只能在 `0x604638B0 bne` 之前取 d3，或者读节点状态（但状态字段 `0x604638F5` 的写入在 C1 之后）。
- 语义补充：DCF_RECNODE 用 `fopen(...,"rd")`（`0x6046387E` → `0x60564829` 包装）打开节点文件做目录核对/登记，属**写卡之后的目录步**，不是“最后一个字节写完”的字节级信号；但它发生在 `CMD:CLOSE`（key 0x80）之后，作为“这张 JPEG 已落卡、目录已登记”的门控在语义上成立（静态推断）。
- 结论：**C1 = “DCF_RECNODE 到达且 fclose 已返回”，包括失败的 DCF 更新**；作为“JPEG 写入完成”的门控是**必要不充分**（静态推断）。若要“成功才清”，需要在 `0x604638B2 beq` 处分两路，钩点要前移到 `0x604638C5` 之前。

## 3. out/ctx 可得性（判死）

C1 现场可用值：

| 位置 | 内容 | 是否含 HSL 对象 |
|---|---|---|
| `(12,SP)` | file-if 请求对象（命令分发器入口 `a0`） | 否（命令/参数） |
| `a2` | 文件句柄（`0x60463885 mov a0,a2`，a0 来自 `0x60564829` 的返回；fclose 后不保证） | 否（file-if 句柄） |
| `(24,28,32,SP)` | DCF 节点表派生（`mulqu 0x140/0x30`） | 否 |
| `d0/d1/d2/d3` | 日志/状态临时值 | 否 |
| 全局 | 无 HSL out 的静态保存点（`out` 只在帧管线 `obj+0xC` 里） | 否 |

⇒ **在 C1/C3 静态拿不到 `out`，判死**。唯一绕法：ARM5 在 H1 把 `out` 存进自己的数据区，C1 桩读出来用。但：
- 当帧 `out` 到 DCF_RECNODE 时早已过了若干帧，是否仍分配、是否被复用，静态无法证明；
- 若 `out` 已被释放/复用，清 `+0x3C4`/`+8` 等于改写别人的对象（可能正是“第二张连拍重启”的一类风险）。

## 4. 与 stock 清状态函数的关系

| 函数 | 作用 | 调用者 | 与 DCF_RECNODE |
|---|---|---|---|
| `0x604B9738` | `out+0x3C4=0`、`out+8 &= ~0x10`（清 bit4） | `0x604B9797`/`0x604B9863`/`0x604BA7E1`/`0x604BABA5` | 无（全在 HSL 选择/构建） |
| `0x604B9F6F` | `out+8 |= 0x10000`（置 bit16） | `0x604BA7EF`/`0x604BA875`/`0x604BABB1`/`0x604BA4EB` | 无 |
| `0x604BA4DA` | `out+8 &= ~0x10000`（清 bit16，内联） | 仅经 `0x604B9F53`（ART B 组），随后立刻再置位 | 无 |

结论：post-capture 路径**没有**任何现成清状态调用；要清只能新增。安全性上，清 mask/bit16 本身不破坏 stock 不变量（标准档从不置 bit16），但**时间点在 LV 首帧之后**，且不重画 ISP 页（t242 §5）。

## 5. 最小钩子设计（不写表、不开门）

### 5.1 钩点

- **首选 C1 `0x604638E1`**，8 B：`80 04`（`mov 0x4,d0`）+ `fc dc 4d d8 5c 60`（`mov 0x605cd84d,a0`）。恢复点 `0x604638E9`。
- 备选 C3 `0x604638CD`，8 B：`ca 14`（`bra 0x604638E1`）+ `fc cc 02 00 04 3a`（`mov 0x3a040002,d0`）。恢复点 `0x604638D5`（注意要自己重放 bra 语义）。
- 不选 C1 之前的点：`0x604638C5` 只有 1 B；`0x604638C0` 的 call 是 5 B 边界，但它在 fclose 之前。

### 5.2 桩（≤64 B，放在 ARM5 自己的段/数据区）

```
hook:  jmp stub            ; DC <disp32>，替换 8 B，尾部补 3 B nop
stub:  add -0x8,SP
       mov d0,(0,SP) ; mov a0,(4,SP)
       mov 0x<STASH>,a0        ; ARM5 在 H1 存的 out 指针
       cmp 0,a0 ; beq done
       mov 0x<MAGIC>,d0        ; 有效性：u32[stash+4] == MAGIC
       cmp d0,(4,a0)?          ; 或用独立 magic 槽
       bne done
       clr d0
       mov d0,(964,a0)         ; out+0x3C4 = 0
       mov (8,a0),d0
       and 0xfffeffff,d0
       mov d0,(8,a0)           ; out+8 &= ~bit16
       ; 可选：清 ARM5 自己的 armed 字节，防下一张重复
done:  mov (0,SP),d0 ; mov (4,SP),a0
       add 0x8,SP
       mov 0x4,d0              ; 重放 C1 第 1 条
       mov 0x605cd84d,a0       ; 重放 C1 第 2 条
       jmp 0x604638e9
```

- 寄存器保存：`d0/a0` 必须（被重放指令覆盖前要还原原位——重放本身会重新赋值，但桩内用到的 `d1/a1` 要额外保存）。
- 栈：`add -0x8,SP` 与 `add 0x8,SP` 平衡；`(12,SP)` 等原有槽不动。
- **fail-open**：stash 为 0、magic 不匹配、`out` 未对齐（`&3`）或 `out` 落在 `0x9E/0x61E` 之外 ⇒ 直接跳到 done，**不清任何位**，不影响 file-if。
- 重放的两条指令必须逐字节等价（`80 04` / `fc dc 4d d8 5c 60`），否则日志/状态会漂。
- 不做：不写 72×dword 表、不置 mask、不置 bit16、不调 publisher、不动 `out+0x41C/0x420/0x1434..`。

### 5.3 这个钩子能保证/不能保证什么

- 能：在“记录节点定稿 + fclose 返回”之后清一次 mask/bit16（若 stash 有效），阻止下一张继续上传假表。
- 不能：恢复当张 LV（ISP bank 页已被写）；不能证明 stash 的 `out` 仍有效；不能区分 DCF 更新成功/失败。
- **更稳的替代**：把“清”放在帧管线里、当帧 `out` 仍活着的点（例如 `0x6046AC41`/`0x6046AAB6` 的每帧尾部，用 `obj+0xC` 取 `out`），或干脆不写假表（改 ARM5 只写真实 ds 的拷贝）。

## 6. 复现

```bash
cd /g/em10fw
python - <<'PY'
import sys,io; sys.path.insert(0,'tools')
import mn10300_dis as mn; from oly_container import parse
BASE=0x60021020
img=parse(io.open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read())[0].payload
dec=mn.Decoder()
def dis(a,n):
    o=a-BASE
    for _ in range(n):
        r=dec.match(img,o,a)
        if not r: return
        nb,m,ops,_=r; print(f'{a:08X}: {img[o:o+nb].hex(" "):<24} {m:<8} {ops}'); o+=nb; a+=nb
dis(0x604633A8,40); dis(0x60463807,26); dis(0x60463850,50)
# 命令表
for i in range(20):
    a=0x605CDF28+i*8; o=a-BASE
    print(i, hex(int.from_bytes(img[o:o+4],'little')), hex(int.from_bytes(img[o+4:o+8],'little')))
PY
python tools/patch_check.py --reach 0x60463349 0x60463392   # C2（已否）
```

## 7. 不能证明什么

- 不能证明 DCF_RECNODE 一定是 JPEG 的最后一步（可能是目录项更新；若写卡失败仍会走到 C1）。
- 不能证明 stash 的 `out` 在 C1 时仍有效（这是本设计的最大风险）。
- 不能证明清 mask/bit16 会恢复当张 LV（t242 §5：ISP bank 页不会重画）。
- 未构建/未写卡/未刷机；以上为静态反汇编与只读门禁。
