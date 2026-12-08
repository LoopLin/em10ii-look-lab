# B37 / B38：按 k 选 tone 表（+ 每档 3×3 矩阵）的钩子链

> 结论（先行）
>
> * **两条链在离线环境都闭合了**：B37（四档 tone）与 B38（四档 tone + 每档矩阵）在 libsim 里
>   跑完"派发 → 算 k → 抄 k → 上传器入口读 k → 选表/装矩阵 → 拷贝 → 汇合"整条，
>   6 个用例 7 项判据全过（【实测】，`tools/verify_b37_chain.py`）。
> * 前序 B32/B34 不闭合是**插入点选错**，不是桩写错：SD 侧在 `0x604B8129`、SU 侧在 `0x60479A27`
>   都会被原厂分支绕过（下文 §4 有 `patch_check` 的逐条判读）。本包把 SD 钩子挪到
>   `0x604AA242`（派发器返回之后）、SU 钩子挪到上传器**入口** `0x60479960`，两处都过了
>   `--reach`。【反汇编 + 实测】
> * **真机没验**（不刷机、不碰 `I:`）。剩余风险集中在槽 53 被占用（§8.1）与 m0 矩阵的硬件口径（§8.3）。
> * 门 3（libsim）抓到 1 个真 bug：B38 的矩阵拷贝第一版把 `a0`（= dest）当源指针踩了，
>   症状是 4 个用例 C6 全 FAIL、C7 全 PASS —— 只改动矩阵的写法就修好（§7.1）。

产物：

| 文件 | 大小 | sha256 |
| --- | --- | --- |
| `build/B37_looks_chain.BIN` | 69,599,232 | `225822ccbb2a708d14c599b98b3c440453675ac75fe6cad1a31ed3f4b1b7af86` |
| `build/B38_looks_mx_chain.BIN` | 69,599,232 | `13769f2e2f1e87d478accb8c05b40f9aa9671adec2431524ba1483f126e141a2` |

两个包都**只从** `stock/OLY_E_120_1400_0000_0000.BIN` 起包（`tools/mkpatch.py --patch-file`），
`refs/`、`analysis/`、`stock/` 全程只读。

---

## 1. 链路

```
                       ┌─ 派发器 0x604B8098（a0 = ctx）算出 key = (u8(ctx+8)<<24)|(u8(ctx+9)<<16)|u16(ctx+0x0A)
                       │
0x604AA228 ────────────┤   0x604AA237 call 0x604B8098
（画质档总入口）        │   0x604AA23E mov (8,SP),d0       ← 派发返回值
                       │   0x604AA241 mov d0,(a2)
                       │   ★ 0x604AA242  SD 钩子（原厂 3 条指令 6 字节：clr d0 / mov d0,(4,a2) / mov a3,(20,SP)）
                       │       a3 = ctx、a2 = out 结构；ctx+8/9/0x0A 此刻仍然有效
                       │       k = ((u8(ctx+8)&3)<<3) | (u16(ctx+0x0A)&7)
                       │       0x605DEDC0 ← k（1 字节 stash）
                       │       重放 clr d0 / mov d0,(4,a2) / mov a3,(20,SP)
                       └─ 0x604AA248 原厂续跑 → 0x604AA253 call 0x604B9E61（LUT 构造）
                                              → 0x604AA261.. 清 ctx+8/9/0x0A（k 的来源在这里被抹掉）

上传器 0x60479960（a0 = dest，a1 = O）
    ★ 入口 5 字节 = 43 08 / 47 0C / 96（mov a0,(8,SP) / mov a1,(12,SP) / mov a1,a2），整条被吃
       S = *(O+0x0C)；stash 读数 k
       k ∈ 1..4 → *(S+0x1230) = 0x605D8344 + (21+k)*0x200      （槽 22..25）
       k ∉ 1..4 → 一个字节都不写（原厂表指针照旧）
       B38 另外：m0 = 0x605ECECA ← 第 k 档 9 个 i16（0x605DEE60 + 0x12*(k-1)）
       重放三条被吃掉的指令 → jmp 0x60479965
    0x60479965 .. 0x60479A0A beq 0x60479A59（*(S+0x420)==0 → 只拷 tone 的那条路）
    0x60479A27 add 0x1230,a0 → mov (a0),d0        （融合路径的 tone 指针读取）
    两条路都从 *(S+0x1230) 取值 → 0x60479A3A 拷贝循环（256×u16 → dest+0x000，步长 4）
    0x60479A77 汇合 → 其余通道（0x1224/0x1228/0x122C 三个表指针）原样
```

一句话：**k 的唯一存活窗口是派发返回后的 20 来个字节；tone 指针的唯一必经窗口是上传器入口。**
两个钩子各守一个窗口，中间只靠 stash 那 1 个字节通信。

## 2. 改动清单

`B37`（patch 文件 `.tmp/b37.patch`，9 条 `ram`；容器 diff 1266 字节 / 900 段，区外 0）
`B38`（`.tmp/b38.patch`，10 条 `ram`；容器 diff 1383 字节 / 902 段，区外 0）

| RAM 地址 | 大小 | stock 原字节 | 新字节 | 用途 |
| --- | --- | --- | --- | --- |
| `0x604AA242` | 6 B | `00 F8 12 04 4F 14` | `DC 02 4B 13 00 00` | SD 钩子（`DC`+disp32=+0x134B02 → `0x605DED44`，末字节 `00`=`clr d0` 是**不可达**填充） |
| `0x60479960` | 5 B | `43 08 47 0C 96` | `DC 70 54 16 00` | SU 钩子（disp32=+0x165470 → `0x605DEDD0`；正好 5 字节，不越界） |
| `0x605DED44` | 37 B | `0000 0000 …`（槽 53 表头 19 个 u16） | 见下 | SD 桩：算 k → 写 stash → 重放 3 条 → `jmp 0x604AA248` |
| `0x605DEDC0` | 1 B | `E7` | `FF` | stash 初值 `0xFF`（= "SD 桩从没跑过"，SU 桩据此回落） |
| `0x605DEDD0` | 70 B (B37) / 116 B (B38) | `1001 1501 1B01 …`（槽 53 表体） | 见下 | SU 桩：读 stash → 选表（+B38 矩阵）→ 重放 3 条 → `jmp 0x60479965` |
| `0x605DEE60` | 72 B（仅 B38） | `5302 5702 5A02 …`（槽 53 表体） | 4×18 B | 四档矩阵（Q8 偶化后），`stride = 0x12` |
| `0x605DAF44` | 0x200 | 槽 22 原厂表 | 512 B | k=1 reala_ace（改动 277 B；`T[22]=426`、`T[46]=689`） |
| `0x605DB144` | 0x200 | 槽 23 原厂表 | 512 B | k=2 astia（294 B；`T[22]=439`、`T[46]=651`） |
| `0x605DB344` | 0x200 | 槽 24 原厂表 | 512 B | k=3 eterna（275 B；`T[22]=430`、`T[46]=642`） |
| `0x605DB544` | 0x200 | 槽 25 原厂表 | 512 B | k=4 bleach_bypass（303 B；`T[22]=412`、`T[46]=716`） |

tone 表由 `tools/build_beta_look.py` 的 `retarget_tone()` 做 22→46 索引重采样
（`np.interp(j*22/46, arange(256), old)`），再 `tone_bytes()` 出 512 B LE u16；
矩阵由 `matrix_flat()/matrix_bytes()` 按 `0x604B6A22` 的硬件口径偶化（`m01`、`m21` 清 LSB、
`m10+m12` 为偶、对角线 = 256 − 同行另两个）。

槽 22..25 的选择理由是硬的：tone 池 `0x60600920` 的 168 个指针只引用槽 0..43，
槽 22..25 是**被池引用的合法表**，把 look 表写进去，上传器拿到的指针仍然是一张"格式正确"的
256×u16 表；槽 44..53 虽然也没被池引用，但全部被 `0x604B8AF8..0x604B8B3E` 那条
"图像效果 id → 三张表"的选择器用立即数写死（§8.1），没有一处是空的。

SD 桩（37 B，`0x605DED44`，`mn10300-elf-as` 现汇编）：

```
605DED44  F8 43 08         movbu (8,a3),d0        ; ctx+8
605DED47  F8 E0 03         and 0x3,d0
605DED4A  F8 C0 03         asl 0x3,d0
605DED4D  F8 67 0A         movhu (10,a3),d1       ; ctx+0x0A
605DED50  F8 E1 07         and 0x7,d1
605DED53  F2 14            or d1,d0               ; d0 = k
605DED55  FC DD C0 ED 5D 60   mov 0x605dedc0,a1
605DED5B  F0 51            movbu d0,(a1)          ; stash = k
605DED5D  00               clr d0                 ; ↓ 以下三条 = 被吃掉的 5 字节原厂指令
605DED5E  F8 12 04         mov d0,(4,a2)
605DED61  4F 14            mov a3,(20,SP)
605DED63  9C               mov a3,a0
605DED64  DC E4 B4 EC FF   jmp 0x604aa248
```

SU 桩（B37 70 B / B38 116 B，`0x605DEDD0`；B38 反汇编见 §7.1 的修后版本）：

```
605DEDD0  F8 FE F0         add 0xf0,SP            ; -0x10，私有保存区
605DEDD3  42 00            mov d0,(0,SP)
605DEDD5  46 04            mov d1,(4,SP)
605DEDD7  4A 08            mov d2,(8,SP)
605DEDD9  F8 2D 0C         mov (12,a1),a3         ; a3 = S = *(O+0xC)
605DEDDC  BF 00            cmp 0x0,a3
605DEDDE  C8 ..            beq Lrep               ; S == 0 → 什么都不做
605DEDE0  FC DE C0 ED 5D 60   mov 0x605dedc0,a2
605DEDE6  F0 42            movbu (a2),d0          ; k = stash
605DEDE8  A0 01            cmp 0x1,d0
605DEDEA  C4 ..            bcs Lrep               ; k < 1  → 回落（C 置位）
605DEDEC  A0 04            cmp 0x4,d0
605DEDEE  C5 ..            bhi Lrep               ; k > 4  → 回落
605DEDF0  28 15            add 0x15,d0            ; slot = 21 + k
605DEDF2  F8 C0 09         asl 0x9,d0             ; * 0x200
605DEDF5  FC DE 44 83 5D 60   mov 0x605d8344,a2
605DEDFB  F1 62            add d0,a2              ; 表地址
605DEDFD  FA D3 30 12      add 0x1230,a3
605DEE01  F0 1B            mov a2,(a3)            ; *(S+0x1230) = 表
             [B38 here: 18*(k-1) → 9×i16 从 0x605DEE60 拷到 0x605ECECA]
Lrep:     58 00 / 59 04 / 5A 08            mov (0,SP),d0 / (4,SP),d1 / (8,SP),d2
          F8 FE 10                        add 0x10,SP        ; ★ 先复原 SP
          43 08 / 47 0C / 96              mov a0,(8,SP) / mov a1,(12,SP) / mov a1,a2
          DC .. .. .. ..                  jmp 0x60479965
```

两趟汇编（`assemble_with_jmp()`）：第一趟把 `@@JRET@@` 换成占位常量 `0x7EAD00xx`，
在产物里找到它 → 指令偏移 = 位置−1；第二趟换成 `0x目标 - (0x基址 + 0x偏移)` 这种**纯常数表达式**
重汇编，并断言 `stub[off:off+5] == DC + pack('<i', 目标-(基址+off))`。
gas 对 `jmp <绝对符号>` 会把操作数当原样 disp32（错），`jmp target - .` 又报 redefined symbol，
所以必须这么绕（B34 的坑，B32 的 D1 缺陷就是手写这里写错：`dc 00 00 f0 ff` 落到 `0x604DED63`）。

## 3. k 的定义与映射

```
k = ((u8(ctx+8) & 3) << 3) | (u16(ctx+0x0A) & 7)        ; 0..31
```

* 高 2 位 = 画质组（`group & 3`），低 3 位 = picture mode 低 3 位（`mode & 7`）。
* 真机四个 picture mode（vivid/natural/muted/portrait）的 k 是 **1,2,3,4**
  （B24b 真机四张灰块显示值 80.5 / 85.7 / 90.2 / 95.0，按 `74.8 + 5.0*k` 反解 ⇒ 连续四档；
  父任务另有一条 0x604B811D 探针在真机读出 k=1/2/3/4 的记录）。【实测（前序真机）+ 推理】
* 映射：`k → 槽 21+k`，即 1→22 reala、2→23 astia、3→24 eterna、4→25 bleach；
  其余取值（含 0）一律回落原厂。**不再使用 `0x605DB744` 的 slot_map**——stock 里那 32 字节是
  非 0 的既有数据（`0000 4000 7C00 B400 E8…`），B32/B34 覆盖它是白白多改一处；本包改成
  代码里直接 `+21`，要换 look 与槽的对应关系就换槽内容。

## 4. 为什么必须换插入点（三条硬证据）

**(a) SD 侧：`0x604B8129` 被派发器的越界分支绕过。**【反汇编 + 实测】

派发器守卫：`0x604B8124 bcc 0x604B8129`（key ≥ 0x01010066 才进），
`0x604B8129 cmp 0x2000096,d2 / 0x604B812F bls 0x604B8134`（key ≤ 0x02000096 才留），
越界就 `0x604B8126 jmp 0x604B8320`。而 `k=1..4` 要求 `b0 & 3 == 0` ⇒ `b0 ∈ {0x04, 0x08, …}`
⇒ `key ≥ 0x04000000 > 0x02000096` ⇒ **必走越界分支，`0x604B8129` 永远执行不到**。
真机四档的 k 是 1..4（同 §3），所以这不是理论问题。

```
$ python tools/patch_check.py --reach 0x604b8098 0x604b8129
[FAIL] 0x604B8126 `jmp 0x604b8320` 目标 0x604B8320：从这条分支可以跳过插入点 0x604B8129
[FAIL] 0x604B80C7 `jmp 0x604b831c` 目标 0x604B831C：从这条分支可以跳过插入点 0x604B8129
```

**(b) 新 SD 插入点 `0x604AA242` 在线性路径上、且 key 的原料还在。**【反汇编 + 实测】

`0x604AA228` 里 `0x604AA237 call 0x604B8098` 之后是一条直线：`0x604AA23E mov (8,SP),d0`、
`0x604AA241 mov d0,(a2)`，`0x604AA242` 正好是 3 条独立指令的起点（`00 F8 12 04 4F 14`，
`clr d0 / mov d0,(4,a2) / mov a3,(20,SP)`，共 6 字节，可以整段吃掉再用 1 个不可达字节补齐）。
`patch_check --reach 0x604AA228 0x604AA242` 从入口到插入点 16 字节内没有任何分支 —— PASS（§6）。
ctx+8/9/0x0A 的清零在 `0x604AA261..0x604AA278`，比插入点晚 0x1F 字节，所以**不必再依赖 stash 传递 key**，
stash 只用于"跨函数"（派发 → 上传器）这一段。

**(c) SU 侧：`0x60479A27` 被"只拷 tone"那条路绕过。**【反汇编 + 实测】

```
$ python tools/patch_check.py --reach 0x60479960 0x60479a27
[FAIL] 0x60479A0A `beq (0x60479a59,PC)` 目标 0x60479A59：从这条分支可以跳过插入点 0x60479A27
[FAIL] 0x604799E5 `btst 0x1,d0` …      （btst 是 patch_check 的已知假阳性，不算证据）
```

`0x60479A0A beq 0x60479A59` 在 `*(S+0x420) == 0` 时跳到"只拷 tone"的 0x60479A59 段；
那条段在 `0x60479A5B add 0x1230,a0 / 0x60479A5F mov (a0),d0` 里**同样从 `*(S+0x1230)` 取值**。
把钩子放在上传器入口 `0x60479960`，一处覆盖两路，`--reach` 也就真的过了
（`--reach 0x60479960 0x60479960`：入口自己就是插入点，天然通过）。
入口那 5 字节正好是"3 条完整指令 + 落点是 `0x60479965 add 0xbd,a2`"，没有半条指令的问题；
桩尾重放这 3 条即可，语义完全等价。

## 5. 三道门

### 5.1 门 1 + 门 2：容器逐块 diff / 回读（`tools/build_b37_b38_chain.py` 内置）

```
$ python tools/build_b37_b38_chain.py                 # 出两个包 + 门 1/门 2/门 3
$ python tools/build_b37_b38_chain.py --variant b37 --verify-only
```

B37：

```
== 门 1：容器 diff 全部落在声明区间（B37_looks_chain.BIN）==
  块 0 payload 21364672 B：差异 1266 字节 / 900 段，区外 0 字节
  块 1 payload 27262912 B：未改动
  块 2 payload 20971456 B：未改动
  合计差异 1266 字节 / 900 段；区外 0 字节 -> OK
    声明区间 0x60479960 + 5：改动 5 字节
    声明区间 0x604aa242 + 6：改动 6 字节
    声明区间 0x605daf44 + 512：改动 277 字节
    声明区间 0x605db144 + 512：改动 294 字节
    声明区间 0x605db344 + 512：改动 275 字节
    声明区间 0x605db544 + 512：改动 303 字节
    声明区间 0x605ded44 + 37：改动 36 字节
    声明区间 0x605dedc0 + 1：改动 1 字节
    声明区间 0x605dedd0 + 70：改动 69 字节
== 门 2：回读（tone / 钩子 / 桩 / stash）==
  k=1 slot 22 @0x605daf44  T[46]=689（期望 689）逐字节一致=True -> OK
  k=2 slot 23 @0x605db144  T[46]=651（期望 651）逐字节一致=True -> OK
  k=3 slot 24 @0x605db344  T[46]=642（期望 642）逐字节一致=True -> OK
  k=4 slot 25 @0x605db544  T[46]=716（期望 716）逐字节一致=True -> OK
  原厂 tone 槽 0 T[46]=584（期望 584）、槽 1 T[46]=804（期望 804）-> OK
  SD 钩子 0x604aa242 = dc024b130000（期望 dc024b130000）-> OK
  SU 钩子 0x60479960 = dc70541600（期望 dc70541600）-> OK
  SD 桩 @0x605ded44 37 B 逐字节一致 = True
  SU 桩 @0x605dedd0 70 B 逐字节一致 = True
  stash @0x605dedc0 = 0xff（期望 0xff）-> OK
```

B38 同理，另外回读四套矩阵
（`257,-14,13,24,206,26,4,6,246` / `296,-66,26,6,218,32,11,-12,257` /
`264,-46,38,8,212,36,0,8,248` / `185,22,49,25,188,43,10,46,200`），
并确认 **原厂 m0（`0x605ECECA`）在静态镜像里一个字节都没动**（矩阵是运行期由桩写进去的）。

B37 与 B38 的差异只能落在"SU 桩 ∪ 矩阵块"：

```
== B37 vs B38：差异只能在 SU 桩 + 矩阵块 ==
  差异 140 字节 / 5 段；不在（SU 桩 ∪ 矩阵块）里的 0 字节 -> OK
    0x605deddf + 1 / 0x605dedeb + 1 / 0x605dedef + 1     （多了矩阵块，分支位移跟着变）
    0x605dee03 + 65                                      （矩阵块本体）
    0x605dee60 + 72                                      （四套矩阵数据）
```

### 5.2 门 3：仓库自带工具

```
$ python tools/audit_beta_pack.py build/B37_looks_chain.BIN
[OK ] B37_looks_chain.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        · matrix: 未改动（原厂 m0），跳过检查

$ python tools/audit_beta_pack.py build/B38_looks_mx_chain.BIN
[OK ] B38_looks_mx_chain.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        · matrix: 未改动（原厂 m0），跳过检查

$ python tools/patch_check.py --reach 0x604aa228 0x604aa242
[PASS] 0x604AA228 → 0x604AA242：线性路径上没有跳过的分支

$ python tools/patch_check.py --reach 0x60479960 0x60479960
[PASS] 0x60479960 → 0x60479960：线性路径上没有跳过的分支

$ python tools/patch_check.py --jump 0x604aa242 0x605ded44 --blob .tmp/b37_payload.bin
[PASS] 0x604AA242 → 0x605DED44

$ python tools/patch_check.py --jump 0x60479960 0x605dedd0 --blob .tmp/b37_payload.bin
[PASS] 0x60479960 → 0x605DEDD0
```

注意 audit 的 `matrix: 未改动（原厂 m0），跳过检查`：audit 只看**静态** m0，而本包的矩阵是
SU 桩在运行期写进 m0 的（和 B26/B34 的机制一样），所以静态检查必然跳过矩阵行和/偶化那几条；
矩阵的合法性由出包器断言（`matrix_flat()` 里每行和 == 256、偶化口径），由 libsim 证实真被写进 m0。
完整输出另存 `.tmp/b37_b38_gate3_b37.txt`、`.tmp/b37_b38_gate3_b38.txt`。

### 5.3 门 3：libsim 端到端（`tools/verify_b37_chain.py`）

```
$ python tools/verify_b37_chain.py build/B37_looks_chain.BIN
$ python tools/verify_b37_chain.py build/B38_looks_mx_chain.BIN
```

每个用例跑 5 次（段 A 两次、段 B 三次），判据 7 条：C1 进 SD 桩、C2 stash==k、C3 回 `0x604AA248`、
C4 进 SU 桩、C5 `*(S+0x1230)`==期望表、C6 dest 里 256 项==期望表内容、C7 m0（B38 改 / B37 不动）。

B37：

```
case                                        k  C1 C2 C3 C4 C5 C6 C7  verdict
k=0 回落（原厂路径）                          0   Y  Y  Y  Y  Y  Y  Y   PASS
k=1 reala_ace                               1   Y  Y  Y  Y  Y  Y  Y   PASS
k=2 astia                                   2   Y  Y  Y  Y  Y  Y  Y   PASS
k=3 eterna                                  3   Y  Y  Y  Y  Y  Y  Y   PASS
k=4 bleach_bypass                           4   Y  Y  Y  Y  Y  Y  Y   PASS
k=1 且 *(S+0x420)==0（只拷 tone 的那条路）     1   Y  Y  Y  Y  Y  Y  Y   PASS

数据链（k -> stash -> 选表 -> 上传器拷贝 -> m0）闭合: True
控制流（派发 -> SD 桩 -> 续跑；入口 -> SU 桩 -> 重放 -> 汇合）闭合: True
VERDICT PASS
```

B38：同样 6×7 全 Y，且 m0 逐档变成矩阵
（k=1 `[257,-14,13,…]`、k=2 `[296,-66,26,…]`、k=3 `[264,-46,38,…]`、k=4 `[185,22,49,…]`），
k=0 时 m0 保持原厂 `[275,-27,8,…]`。`VERDICT PASS`。

关键中间值（B37，`k=1` 用例）：`key=0x04010001` → stash=1 → 槽 22 `0x605DAF44` →
dest 前 6 项 `[0, 26, 53, 83, 114, 139]`（= 槽 22 表的前 6 项，逐项等于包内字节）。
k=0 用例：stash=0（SD 桩照写，但 SU 桩不认）→ 指针仍是原厂槽 21 `0x605DAD44`，
dest 前 6 项 `[0, 7, 15, 23, 32, 42]`（原厂表）—— "回落"这条路也是**真跑过**的。

结构化结果：`.tmp/b37_sim.json`、`.tmp/b38_sim.json`。

## 6. 门 3 抓到的真 bug（B38 第一版）

第一版矩阵片段这样写：

```
	mov	0x605DEDC0,a0     ← 踩了 a0（上传器入口的 dest）
	movbu	(a0),d0
	…
	mov	0x605DEE60,a0
	mov	0x605ECECA,a2
```

症状：B38 的 6 个用例里 `k=1..4` 全部 **C6 FAIL**（dest 里拷出来的不是 look 表）而 **C7 全 PASS**
（m0 确实写对了），控制流 C1..C4 全 PASS。原因：桩尾重放的 `mov a0,(8,SP)` 把被踩过的 a0 存回
参数区，上传器随后的拷贝循环把 tone 拷到了别处。
修法：矩阵块改用 `a2`（源）/ `a3`（目标）/ `d2`（计数）—— 这三个寄存器在入口都是死值，
`d0/d1/d2` 反正会被 `Lrep` 恢复，`a2` 会被重放覆盖，`a3` 在 `0x60479965` 之后才被赋值。
`a0`、`a1` 一个都不许碰。修完 6×7 全过。

顺便记下 B32 的三处字节缺陷在新插入点下的去向（都不再存在）：

| B32 缺陷 | 为什么本包没有 |
| --- | --- |
| D1 桩尾 jmp 占位没回填（`dc 00 00 f0 ff`） | 两趟汇编 + 断言 `stub[off:off+5] == DC+disp` |
| D2 守卫极性反（`bhi` 应为 `bls`） | 本包的守卫是 `bcs`（k<1）+ `bhi`（k>4），语义就是"1..4 之外回落"，且**由 sim 的 k=0 用例实证** |
| D3 标志常量错（`cmp 0x1010066` 应为 `cmp 0x2000096`） | 新插入点不再需要重放派发器的守卫，桩里没有这个常数 |

## 7. 没有验证的东西 / 已知风险

### 7.1 槽 53 被占（继承 B32/B34 的风险，本包仍存在）

槽 53 = `0x605DED44..0x605DEF44` 在 stock 里是**一张真的 256×u16 单调 tone 表**（0..909），
并且被"图像效果 id → 三张表"的选择器写死引用【反汇编，stock 原样】：

```
604B8AEA  cmp 0xB04,d0  / beq 0x604b8b38
604B8AF0  cmp 0xB05,d0  / beq 0x604b8b38
604B8B38  mov 0x605ded44,a3       ; 0xB04/0xB05 → 三张表全指槽 53
604B8B3E  mov a3,a1 / mov a1,d1
```

另外 `0xB00 → 槽 44,45`、`0xB01 → 槽 46`、`0xB02 → 槽 47,48,49`、`0xB03 → 槽 50,51,52`，
**槽 44..53 全被这张表引用**，tone 池又只引用槽 0..43 —— 也就是说"池外"没有一块是真正空闲的。

本包对槽 53 的破坏范围（u16 下标）：

| 区位 | 字节偏移 | 破坏的下标 | 谁 |
| --- | --- | --- | --- |
| `0x605DED44 + 0..36` | 0x00..0x24 | 0..18 | SD 桩 37 B |
| `0x605DEDC0` | 0x7C | 62 | stash 1 B |
| `0x605DEDD0 + 0/70` | 0x8C..0xD2 | 70..104（B37）/ 70..127（B38） | SU 桩 |
| `0x605DEE60 + 0..71` | 0x11C..0x164 | 142..177（仅 B38） | 四套矩阵 |

后果【推理】：选到 0xB04/0xB05 这两个图像效果 id 的档位，其影调表在趾部（下标 0..18）、
中间调（62、70..127）与高光前段（142..177）会被打乱 —— 这两个档的画面会出现阶调断裂/发灰。
**没有真机验证过到底有多难看**，也没验证这两个 id 是否在 E-M10 II 的菜单里可达。
可选的规避（都没做）：把 0xB04/0xB05 的 id 改指别的槽；或找一块真机确认可写、又不被任何
立即数/池引用的 RAM 放桩（需要真机或更完整的 RAM 映射证据）。

### 7.2 k 的真值仍依赖前序真机探针

本包只认 `k ∈ 1..4 → 槽 22..25`。如果真机某个档的 k 落到 5..31 或 0，那个档就**静默回落原厂**
（stash 照写、SU 桩不认），画面看起来"那一档没变"。§8 的判据里专门给了这一条的识别方法。
真机 k 的原始证据是 B24b/B24c 的灰块读数反解（连续四档）+ 父任务记录的 0x604B811D 探针读数，
本包没有重新在真机上测过。

### 7.3 其它未覆盖

* **真机完全没验**：不刷机、不碰 `I:`。本包只在 libsim 上闭环。
* **sim 的覆盖是局部的**：段 A 在 `0x604AA242` 之后还会 `call 0x604B9E61`（LUT 构造）、
  `0x604B9223`、`0x604B8B8E`…，让它一路跑下去会在 `status=memory_fault PC=0x604B8DD3`
  （写未映射页 `0x615DEF8C`）停住。所以"整函数级"的冒烟没做，只证明"派发 → 钩子 → 续跑点"这一段。
* **上传器只改了 tone 指针这一个窗口**：`*(S+0x1224/0x1228/0x122C)` 三个通道表指针没动，
  B38 的矩阵是否真的在 `0x604B6A22` 之后的色彩管线里生效，只验证到"m0 被正确写入"这一步。
* **色度块（chroma）没做**：本包不含 `chroma_bytes` 那套 Cb/Cr 曲线。
* **视频/实时取景是否也走这条上传器**：未验证（静态照片路径是 0x60479960，已证）。
* **未验证 0xB04/0xB05 之外还有谁读槽 53**：只按立即数扫了一遍（§7.1 的表），
  间接指针（寄存器算出来的）没排除。

## 8. 最小真机验证步骤

前置：备份原机固件；只刷 `build/B37_looks_chain.BIN`（先只验 tone，别一上来就 B38）。

1. **拍四张**：M 档，固定 ISO（如 640）、固定快门（1/250）、固定白平衡、EV+1，
   对同一块灰卡（或灰阶楔子）在同一光源下拍 4 张，每张之前把 picture mode 依次切到
   vivid → natural → muted → portrait（就是 k=1..4 的那四档）。
2. **一眼判据**：四张的影调/反差应当**明显不同**——`bleach_bypass` 最硬（高光更早压平、
   中间调更"脆"），`reala_ace` 最平，`astia`/`eterna` 在中间。原厂这四档只是饱和度/反差微调，
   刷了以后差异会大到"一眼看出是两张不同的胶片"。
3. **量化判据**：用 B24b/B24c 那套"读灰块显示值"的办法，四档读数应当
   **两两可区分**，且相对顺序是 `astia > eterna > reala > bleach`
   （对应槽表 `T[22] = 439 > 430 > 426 > 412`）。原厂四档是等间距单调的 +5 序列，
   刷后这套顺序关系一定被打乱——顺序对了基本就说明选表链通了。
4. **失败怎么判**：

| 症状 | 判断 | 下一步 |
| --- | --- | --- |
| 四张与刷机前逐张一致 | 链条没生效：SD 钩子没命中（k 不在 1..4）或 SU 钩子没命中 | 用 B24c 的 stash 探针读真机 k；再单刷 SD 侧 |
| 四张互相一致、但和原厂都不同 | stash 恒定（SD 桩没写进去，或 SU 桩读错地址） | 查 `0x605DEDC0` 是否被别的代码覆盖 |
| 只有 1~2 档变了，其余同原厂 | 只有部分档的 k 落在 1..4 | 读真机 k，把槽映射改成实际 k 集合 |
| 画面出现阶调断裂/发灰/色带，且只在某一个图像效果档 | 命中了 §7.1 的槽 53 冲突（0xB04/0xB05） | 避开那两个档，或按 §7.1 改桩位置 |
| B38 出现整体色偏/偏绿偏品红 | 矩阵口径与 `0x604B6A22` 不符 | 退回 B37 只验 tone，矩阵单独查 |
| 开机失败/黑屏 | 钩子落点或桩越界 | 回滚 stock 包 |

5. **回滚**：把 `stock/OLY_E_120_1400_0000_0000.BIN` 原样刷回。本包没有改任何引导/校验区
   （容器校验和由 `mkpatch.py` 重算，audit 已判 OK），回滚是字节级还原。

## 9. 复现命令（按顺序）

```bash
# 0) 环境（Windows，仓库根目录）
cd /g/em10fw
export PYTHONIOENCODING=utf-8          # 否则中文输出在 cp936 控制台上会乱码/报错

# 1) 从 stock 出两个包（内含门 1/门 2/门 3 的自检；--force 才会覆盖已存在的包）
python tools/build_b37_b38_chain.py --force
#   只出其中一个：
python tools/build_b37_b38_chain.py --variant b37 --force
#   只看桩汇编、不建包：
python tools/build_b37_b38_chain.py --dry-run

# 2) 三道门单独复核
python tools/audit_beta_pack.py build/B37_looks_chain.BIN
python tools/audit_beta_pack.py build/B38_looks_mx_chain.BIN
python tools/patch_check.py --reach 0x604aa228 0x604aa242
python tools/patch_check.py --reach 0x60479960 0x60479960
python tools/patch_check.py --jump 0x604aa242 0x605ded44 --blob .tmp/b37_payload.bin
python tools/patch_check.py --jump 0x60479960 0x605dedd0 --blob .tmp/b37_payload.bin

# 3) libsim 端到端（每个包 6 个用例，5 次运行/用例）
python tools/verify_b37_chain.py build/B37_looks_chain.BIN
python tools/verify_b37_chain.py build/B38_looks_mx_chain.BIN

# 4) 反汇编复核（stdout 里带每条指令的字节）
python tools/mn10300_dis.py analysis/00_0100_40300020.decoded.bin \
    --base 0x60021020 --off $((0x604AA242-0x60021020)) --len 40
```

涉及的中间产物（都可重建）：

| 文件 | 内容 |
| --- | --- |
| `.tmp/b37.patch` / `.tmp/b38.patch` | mkpatch 的补丁文件（9 / 10 条 `ram`，注释纯 ASCII） |
| `.tmp/b37/{sd,su}.tmpl.s` 等 | 桩源码与两趟汇编的中间产物（`_p1` = 占位趟） |
| `.tmp/b37_payload.bin` / `.tmp/b38_payload.bin` | 从包里解出来的 main 块 payload（`patch_check --jump` 用） |
| `.tmp/b37_b38_build.log` | 一次完整构建的门 1/2/3 输出 |
| `.tmp/b37_sim.json` / `.tmp/b38_sim.json` | libsim 的结构化结果 |
| `.tmp/b37_b38_gate3_{b37,b38}.txt` | audit + patch_check 的原始输出 |

## 10. 证据等级汇总

| 结论 | 等级 |
| --- | --- |
| 两个包只从 stock 起、区外零字节改动、四张 look 表逐字节等于出包器产物 | 实测（容器 diff + 回读） |
| 两个钩子的位移/落点、桩字节与反汇编一致 | 实测（`patch_check --jump` + 反汇编回读） |
| `0x604B8129` 被 `jmp 0x604B8320` 绕过、`0x60479A27` 被 `beq 0x60479A59` 绕过 | 实测（`patch_check --reach`）+ 反汇编 |
| k 在派发返回后仍存活到 `0x604AA242`（清零在 `0x604AA261` 之后） | 反汇编 + 实测（sim 中 stash==k） |
| 上传器入口 5 字节 = 3 条完整指令、桩尾重放等价 | 反汇编 + 实测（C4/C6） |
| 两条路径（融合 / 只拷 tone）都从 `*(S+0x1230)` 取值 | 反汇编 + 实测（C5/C6 两种路径各一个用例） |
| 真机四个 picture mode 的 k = 1..4 | 推理（B24b 灰块读数反解）+ 前序真机探针记录，**本包未复测** |
| 槽 53 被占会坏 0xB04/0xB05 的影调 | 反汇编（`0x604B8B38`）+ 推理（没真机看画面） |
| 矩阵在真机色彩管线里生效 | **未验证**（只证到 m0 被正确写入） |
