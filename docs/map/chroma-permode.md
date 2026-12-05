# 色度块能不能每档一套

> 全部为 RAM 地址，镜像基址 `0x60021020`（`file_offset = ram - 0x60021020`）。
> 标注：**[实测]** = libsim 跑过；**[反汇编]** = 静态读字节；**[推理]** = 由前两者推。
> 相关：`docs/map/chroma-align.md`（消费链）、`docs/map/hook-sites.md`（钩入口袋）、`docs/map/mode-to-table.md`（每帧装配）、`docs/map/exec-map.md`（装载边界）。

## 结论（8 行）

1. **能做**：原厂就有一套"id → 池块"的选择器和 65 块池，钩一下就能按档选块。**[反汇编+实测]**
2. 选择器 `0x604B4B24` 返回的块指针 = `0x605D4829 + k*100`，k 由 `obj+0x8..0xB` 的四字节 id 查表 `0x60600144` 决定（`id-8` 为键）。**[反汇编+实测]**
3. **卡点**：调用前 `0x604AA228` 每帧把 id 无条件写成 `2`（三条 store），因此生产路径永远走兜底表 → 永远 k=0。**[反汇编+实测]**
4. 所以"每档一套"不是做不到，而是这四字节运行期每帧被覆盖：改 id 没用，必须在选择器里动手。**[反汇编]**
5. 已出包 `build/B39_chroma_perfamily.BIN`：钩 `0x604B4B25`（5 B 远跳）+ 87 B 桩 `0x605DED44`，按族选 k0/k1/k2，原厂 4:3 特判与 `[obj+0x3C0]` 覆写通道都保留。**[实测]**
6. 但"档"目前只有模式族 `{0, 3, 0x0E}` 三个真值（`u16[obj+0x40E]` ← `S+0x11E`），不是像素/LF 意义上的画质档；要按别的档选块，只需换桩里读的字段。**[反汇编]**
7. 想给 65 块都用上也可以：把桩第 ③ 段换成查表，池 k=0..64 全部可用（path A 表 `0x605FFE28` 覆盖 k5..64）。**[反汇编]**
8. 视觉收益未验证：k0/k1 前 12 字节相同、后段才分叉，实际出图差多少要真机试。**[推理]**

---

## 1. 块指针是怎么算出来的（Q1）

### 1.1 三级优先

`0x604B4B24` 是色度块选择器（全镜像唯一调用点 `0x604AA297`）。入口 `a0 = obj`，它按顺序判断：

| 级别 | 判据 | 结果 |
|---|---|---|
| ① 覆写 | `*(u32*)(obj+0x3C0) != 0` | 返回 `*(obj+0x3C0) + 0x1D`（整块 100 B 由外面提供） |
| ② 4:3 特判 | `u8[obj+0x42F] == 2` 且 `u16[obj+0x0C] ∈ {0xA400, 0xA800, 0xA900}` | 直接返回 k=0 |
| ③ id 查表 | 其余情况 | `id = (u8[+8]<<24)\|(u8[+9]<<16)\|u16le[+0xA]`，`id-8` 查 `0x60600144` → handler |
| ④ 兜底 | `id<9`、`id>0x0103007A`、哈希空槽 | `0x604B4C8B` 兜底表（当前恒 k=0） |

### 1.2 反汇编（runtime 地址，完整）

```
604B4B24  93                        mov a0,a3                       ; a3 = obj
604B4B25  25 C0 03                  mov 0x3c0,a1
604B4B28  F1 7D                     add a3,a1                       ; a1 = obj+0x3C0
604B4B2A  71                        mov (a1),d0                     ; d0 = *(obj+0x3C0)
604B4B2B  90 00                     mov 0x0,a0
604B4B2D  A0 00                     cmp 0x0,d0
604B4B2F  C8 09                     beq (0x604b4b38,PC)
604B4B31  F0 01                     mov (a1),a0
604B4B33  20 1D                     add 0x1d,a0                     ; a0 = 覆写块 + 0x1D
604B4B35  DF F0 18                  ret [d2,d3,a2,a3],0x18
604B4B38  FA 43 2F 04               movbu (1071,a3),d0              ; u8[obj+0x42F]
604B4B3C  A0 02                     cmp 0x2,d0
604B4B3E  C9 28                     bne (0x604b4b66,PC)
604B4B40  F8 63 0C                  movhu (12,a3),d0                ; u16[obj+0x0C]
604B4B43  FC C8 00 A4 00 00         cmp 0xa400,d0
604B4B49  C8 14                     beq (0x604b4b5d,PC)
604B4B4B  FC C8 00 A8 00 00         cmp 0xa800,d0
604B4B51  C8 0C                     beq (0x604b4b5d,PC)
604B4B53  FC C8 00 A9 00 00         cmp 0xa900,d0
604B4B59  C8 04                     beq (0x604b4b5d,PC)
604B4B5B  CA 0B                     bra (0x604b4b66,PC)
604B4B5D  FC DC 29 48 5D 60         mov 0x605d4829,a0               ; k=0
604B4B63  DF F0 18                  ret [d2,d3,a2,a3],0x18
604B4B66  95 08                     mov 0x8,a1
604B4B68  F1 7D                     add a3,a1                       ; a1 = obj+8
604B4B6A  F0 45                     movbu (a1),d1                   ; b8
604B4B6C  F8 41 01                  movbu (1,a1),d0                 ; b9
604B4B6F  F8 69 02                  movhu (2,a1),d2                 ; u16le[obj+0xA]
604B4B72  F8 C1 18                  asl 0x18,d1
604B4B75  F8 C0 10                  asl 0x10,d0
604B4B78  F2 11                     or DmDn
604B4B7A  F2 19                     or DmDn                         ; d1 = id
604B4B7C  A5 09                     cmp 0x9,d1
604B4B7E  C2 05                     bge (0x604b4b83,PC)
604B4B80  CC 0B 01                  jmp 0x604b4c8b                   ; id<9 → 兜底
604B4B83  FC C9 7A 00 03 01         cmp 0x103007a,d1
604B4B89  C3 05                     ble (0x604b4b8e,PC)
604B4B8B  CC 00 01                  jmp 0x604b4c8b                   ; id>0x0103007A → 兜底
604B4B8E  29 F8                     add 0xf8,d1                      ; d1 = id-8（表键）
604B4B90  FC DE 44 01 60 60         mov 0x60600144,a2                ; 哈希表基址
604B4B96  99                        mov a2,a1
604B4B97  80 1F                     mov 0x1f,d0
604B4B99  F2 04                     and d1,d0
604B4B9B  F8 C0 03                  asl 0x3,d0                      ; (id&0x1F)*8
604B4B9E  F1 61                     add d0,a1
604B4BA0  71                        mov (a1),d0
604B4BA1  A4                        cmp d1,d0
604B4BA2  C8 18                     beq (0x604b4bba,PC)
604B4BA4  DB                        setlb
604B4BA5  A0 00                     cmp 0x0,d0
604B4BA7  C9 05                     bne (0x604b4bac,PC)
604B4BA9  CC E2 00                  jmp 0x604b4c8b                   ; 空槽 → 兜底
604B4BAC  21 08                     add 0x8,a1                      ; 线性探测
604B4BAE  FC D9 44 02 60 60         cmp 0x60600244,a1
604B4BB4  C4 03                     bcs (0x604b4bb7,PC)
604B4BB6  99                        mov a2,a1                       ; 回绕
604B4BB7  71                        mov (a1),d0
604B4BB8  A4                        cmp d1,d0
604B4BB9  D9                        lne
604B4BBA  F8 25 04                  mov (4,a1),a1                   ; handler = entry[1]
604B4BBD  F0 F5                     jmp (a1)                        ; 分派
604B4BBF  CA 38                     bra (0x604b4bf7,PC)             ; → k1
604B4BC1  FC DC F1 48 5D 60         mov 0x605d48f1,a0               ; k=2
604B4BC7  CC 33 01                  jmp 0x604b4cfa
604B4BCA  FC DC 55 49 5D 60         mov 0x605d4955,a0               ; k=3
604B4BD0  CC 2A 01                  jmp 0x604b4cfa
604B4BD3  CA 24                     bra (0x604b4bf7,PC)             ; → k1
604B4BD5  CA 22                     bra (0x604b4bf7,PC)             ; → k1
604B4BD7  CA 20                     bra (0x604b4bf7,PC)             ; → k1
604B4BD9  CA 1E                     bra (0x604b4bf7,PC)             ; → k1
604B4BDB  CA 1C                     bra (0x604b4bf7,PC)             ; → k1
604B4BDD  FC DC B9 49 5D 60         mov 0x605d49b9,a0               ; k=4
604B4BE3  CC 17 01                  jmp 0x604b4cfa
604B4BE6  CA 11                     bra (0x604b4bf7,PC)             ; → k1
604B4BE8  FC DC 8D 48 5D 60         mov 0x605d488d,a0               ; k=1
604B4BEE  CC 0C 01                  jmp 0x604b4cfa
604B4BF1  CA 0F                     bra (0x604b4c00,PC)             ; → k0
604B4BF3  CA 0D                     bra (0x604b4c00,PC)             ; → k0
604B4BF5  CA 0B                     bra (0x604b4c00,PC)             ; → k0
604B4BF7  FC DC 8D 48 5D 60         mov 0x605d488d,a0               ; k=1
604B4BFD  CC FD 00                  jmp 0x604b4cfa
604B4C00  FC DC 29 48 5D 60         mov 0x605d4829,a0               ; k=0
604B4C06  CC F4 00                  jmp 0x604b4cfa
604B4C09  ...                       ; path A（见 1.5）
604B4C8B  ...                       ; path B 兜底（见 1.6）
604B4CFA  DF F0 18                  ret [d2,d3,a2,a3],0x18
```

要点：
- **`add 0xf8,d1` 会把 id 减 8**，所以表 `0x60600144` 里存的键是 `id-8`（例如表键 `0x0101005C` 对应的真实 id 是 `0x01010064`）。**[反汇编]**
- 表项结构 = `[key:u32][handler:u32]`，32 项，末地址 `0x60600244`，空槽 key=0。**[反汇编]**
- 所以**决定 k 的字段就是 `obj+0x8..0xB` 这 4 字节 id**；`obj+0x0C/0x40E/0x42F/0x3C0` 只参与提前返回与兜底。**[反汇编]**

### 1.3 实测：id → 块

从 `0x604B4B24` 单跑到 `0x604B4CFA`（ret 处读 A0 = 块首），把 id 种进 `obj+8..0xB`：

| id | 返回 A0 | k |
|---|---|---|
| `0x01010064` | `0x605D48F1` | 2 |
| `0x01010065` | `0x605D488D` | 1 |
| `0x01010066` | `0x605D4955` | 3 |
| `0x0101006D` | `0x00000000` | NULL（走默认填充） |
| `0x01020064` | `0x605D49B9` | 4 |
| `0x01010071` | `0x605D488D` | 1 |
| `0x00000002`（生产值） | `0x605D4829` | 0（兜底） |

其余 id 的整表（同一次扫描，`0x010100xx` / `0x010200xx` / `0x010300xx`）：k∈{0,1,2,3,4} 与 NULL 都有，`0x010x006D` 一族是 NULL。**[实测]**
NULL 不是错误：`0x604AA228` 收到 a0==0 就填默认块（16×0 / 16×0 / 17×0x80 ×2）。**[反汇编+实测]**

### 1.4 池

- 65 块，每块 100 B：`0x605D4829 + k*0x64`，`k=0..64`。**[文档+实测]**
- 块结构：`+0x00 Cb x[16] / +0x10 Cb y[16] / +0x20 Cb z[17] / +0x31 pad / +0x32 Cr x / +0x42 Cr y / +0x52 Cr z / +0x63 pad`。
- 只读（在 `.rodata` 段），没有写者。**[反汇编]**
- k0 内容：x/y = `00 00 00 00 40 80 C0 FF FF…`，z = `00 00 00 00 80 …`；k0 与 k1 **前 12 字节相同**，后段才分叉。**[实测]**

### 1.5 path A（`0x604B4C09`，覆盖 k5..k64）

`0x604B4C09` 只被少数 handler 命中；它读 `u8[obj+0x432]`（经 9 项表 `0x605D4818` 换成列）与 `u8[obj+0x433]+4`（经 8 项表 `0x605D4821` 换成行），然后取 `*(u32*)(0x605FFE28 + row*0x24 + col*4)`。实测 `0x605FFE28` 前 9 项全 `0x605D4A1D`(=k5)，往后每 +0x64 递增 ⇒ 该表覆盖 k5..64。**[反汇编+实测]**

### 1.6 path B（`0x604B4C8B`，生产路径的兜底）

```
604B4C8B  F8 63 0E                  movhu (14,a3),d0          ; u16[obj+0x0E]（变体）
604B4C8E  FA 47 15 04               movbu (1045,a3),d1        ; u8[obj+0x415]
604B4C92  DD 0C 90 00 00 80 04      call 0x604bdc9e,[d2],0x4  ; → 0..8 的索引
604B4C99  14                        extbu d0
604B4C9A  A0 00                     cmp 0x0,d0
604B4C9C  C0 11                     blt (0x604b4cad,PC)
604B4C9E  A0 08                     cmp 0x8,d0
604B4CA0  C1 0D                     bgt (0x604b4cad,PC)
604B4CA2  54                        asl2 als2 d0
604B4CA3  FC DC 20 01 60 60         mov 0x60600120,a0         ; 9 项跳转表
604B4CA9  F3 90                     mov (d0,a0),a1
604B4CAB  F0 F5                     jmp (a1)
604B4CAD  FC DC 00 48 5D 60         mov 0x605d4800,a0         ; 12 项 u16 阈值表
604B4CB3  FA 43 27 04               movbu (1063,a3),d0        ; u8[obj+0x427] → 选行
604B4CB7  8A 01                     mov 0x1,d2
604B4CB9  A0 00                     cmp 0x0,d0
604B4CBB  C9 03                     bne (0x604b4cbe,PC)
604B4CBD  08                        clr d2
604B4CBE  F8 9A 04                  movbu d2,(4,SP)
604B4CC1  FA 6B 0E 04               movhu (1038,a3),d2        ; u16[obj+0x40E]（族）
604B4CC5  04                        clr d1
...       （二分阈值 → d1 = 列号；越界用 row+44）
604B4CD7  FC C2 C8 FD 5F 60         add 0x605ffdc8,d2         ; 表基址
604B4CDD  F1 E8                     mov d2,a0
604B4CDF  F3 84                     mov (d1,a0),a0
604B4CE1  CA 19                     bra (0x604b4cfa,PC)
604B4CFA  DF F0 18                  ret [d2,d3,a2,a3],0x18
```

- 这张"每族一张表"的 `0x605FFDC8` 有 2 行 × 12 项，**24 个 u32 全部是 `0x605D4829`（k0）** ⇒ 兜底路径在当前固件里恒 k0。**[实测]**
- 也就是说：**原厂已经把"按族选色度"的钩子留在数据表里了，只是灌的是 k0 占位**。**[推理]**

---

## 2. 这个字段在运行期可写吗、谁写、每帧吗（Q2）

**可写，但每帧被覆盖。** 在调用选择器之前，同一个函数把 id 无条件写成 2：

```
604AA261  95 08                     mov 0x8,a1                   ; a1 = obj+8
604AA263  F1 7D                     add a3,a1
604AA265  F0 41                     movbu (a1),d0
604AA267  A0 00                     cmp 0x0,d0
604AA269  C8 07                     beq (0x604aa272,PC)
604AA26B  00                        clr d0
604AA26C  FA 53 25 04               movbu d0,(1061,a3)           ; obj+0x425 = 0（分支内）
604AA271  F0 51                     movbu d0,(a1)                ; obj+8  = 0   ← 无关分支，必执行
604AA273  F8 51 01                  movbu d0,(1,a1)              ; obj+9  = 0
604AA276  80 02                     mov 0x2,d0
604AA278  F8 71 02                  movhu d0,(2,a1)              ; u16[obj+0xA] = 2
604AA297  DD 8D A8 00 00 F0 18      call 0x604b4b24,[d2,d3,a2,a3],0x18
```

- 谁写：`0x604AA228` 自己（"模式应用"函数）。**[反汇编]**
- 多频繁：`0x6048327A`（每帧装配，见 `docs/map/mode-to-table.md`）→ `0x6048379B call 0x604AA228` → 里面 `0x604AA297 call 0x604B4B24`，**每次装配都重写一遍**。**[反汇编+文档]**
- 所以钩子里"改 id 再让它查表"不成立：等你拿到控制权，id 已经是 2。**[推理，已由 §3 实测反证]**
- 前置短路仍在：① `[obj+0x3C0]` 非 0；② `u8[obj+0x42F]==2` 且 `u16[obj+0x0C]∈{0xA400,0xA800,0xA900}`。写者未定位，桩里原样保留。**[反汇编]**

---

## 3. 钩子与 libsim 证据（Q3）

### 3.1 插入点与桩

| 项 | 值 |
|---|---|
| 钩点 | `0x604B4B25`（覆盖 `25 C0 03` + `F1 7D` 共 5 B） |
| 钩字节 | `DC 1F A2 12 00`（disp = `0x605DED44 - 0x604B4B25` = `0x12A21F`） |
| 桩 | `0x605DED44`，87 B |
| 桩尾 | `DC 9F 5D ED FF` @ `0x605DED96` → `jmp 0x604B4B35`（选择器自己的 ret） |
| 返回约定 | 出口 `a0` = 100 B 块首 |

**桩为什么放这里**：`0x605DED44` 是 tone 槽 53 的槽首（`docs/map/mem-regions.md:282` 记 0xB04/0xB05/53 同块），B16/B24c 的桩曾在这里真机开机多次（`docs/firmware/beta/B16-look4.md:30`、`docs/firmware/beta/B24c-modeprobe.md:33`）；全镜像只有 1 处 u32 引用 `0x604B8B38 mov 0x605ded44,a3`（tone 登记链，比较 0xB04/0xB05），槽宽实测 `0x605E1144-0x605DED44 = 0x2400 = 18×0x200`，87 B 不出槽；`docs/map/exec-map.md` 证明装载器只拷贝到已用末 `0x60DA5000` 之下，**已用末之上的 FF 区不进 RAM**（B13 就是 jmp 到那一带炸的），所以桩必须落在 `0x60DA5000` 以下。**[文档+实测]**

### 3.2 桩逻辑

```
入口 a3 = obj
① [obj+0x3C0] != 0 → a0 = [obj+0x3C0]+0x1D（保留原厂覆写通道）
② u8[obj+0x42F]==2 且 u16[obj+0x0C]∈{0xA400,0xA800,0xA900} → k0（原厂 4:3 特判）
③ u16[obj+0x40E]（族）: 3→k1、0x0E→k2、其余→k0
④ jmp 0x604B4B35
```

汇编（`0x605DED44` 起，`tools/mn10300_asm.py` 汇编后 `--dis` 回读）：

```
605DED44  25 C0 03                  mov 0x3c0,a1
605DED47  F1 7D                     add a3,a1
605DED49  71                        mov (a1),d0
605DED4A  A0 00                     cmp 0x0,d0
605DED4C  C8 08                     beq 0x605ded54
605DED4E  F0 01                     mov (a1),a0
605DED50  20 1D                     add 0x1d,a0
605DED52  CA 44                     bra 0x605ded96
605DED54  FA 43 2F 04               movbu (1071,a3),d0      ; u8[obj+0x42F]
605DED58  A0 02                     cmp 0x2,d0
605DED5A  C9 1A                     bne 0x605ded74
605DED5C  F8 43 0C                  movbu (12,a3),d0        ; u8[obj+0x0C]
605DED5F  A0 00                     cmp 0x0,d0
605DED61  C9 13                     bne 0x605ded74
605DED63  F8 43 0D                  movbu (13,a3),d0        ; u8[obj+0x0D]
605DED66  28 80                     add 0x80,d0             ; 0xA4-0x80 = 0x24
605DED68  A0 24                     cmp 0x24,d0
605DED6A  C8 16                     beq 0x605ded80         ; A400
605DED6C  A0 28                     cmp 0x28,d0
605DED6E  C8 12                     beq 0x605ded80         ; A800
605DED70  A0 29                     cmp 0x29,d0
605DED72  C8 0E                     beq 0x605ded80         ; A900
605DED74  FA 63 0E 04               movhu (1038,a3),d0      ; u16[obj+0x40E] 族
605DED78  A0 03                     cmp 0x3,d0
605DED7A  C8 0E                     beq 0x605ded88         ; → k1
605DED7C  A0 0E                     cmp 0xe,d0
605DED7E  C8 12                     beq 0x605ded90         ; → k2
605DED80  FC DC 29 48 5D 60         mov 0x605d4829,a0       ; k0
605DED86  CA 10                     bra 0x605ded96
605DED88  FC DC 8D 48 5D 60         mov 0x605d488d,a0       ; k1
605DED8E  CA 08                     bra 0x605ded96
605DED90  FC DC F1 48 5D 60         mov 0x605d48f1,a0       ; k2
605DED96  DC 9F 5D ED FF            jmp 0x604b4b35
```

桩 hex（87 B，包内逐字节一致）：

```
25c003f17d71a000c808f001201dca44fa432f04a002c91af8430ca000c913f8430d2880a024c816a028c812a029c80efa630e04a003c80ea00ec812fcdc29485d60ca10fcdc8d485d60ca08fcdcf1485d60dc9f5dedff
```

### 3.3 出包与三道门

构建（只从 stock）：

```
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN \
  --out build/B39_chroma_perfamily.BIN \
  --patch 0x604B4B25=dc1fa21200 \
  --patch 0x605DED44=$(cat .tmp/stub6.hex)
```

包：`build/B39_chroma_perfamily.BIN`，69,599,232 B
sha256 `28d38598d527e10be0d1d2520b310ecef4c90f12449d9eb8d41c0cac7851b4ed`

门 1（审计）：

```
[OK ] B39_chroma_perfamily.BIN  len=69,599,232  hook=8414  m0=[275, -27, 8, 9, 265, -18, 15, 29, 212]  t18%=584
        · matrix: 未改动（原厂 m0），跳过检查
```

门 2（跳转 + 可达）：

```
[PASS] 0x604B4B25 → 0x605DED44
[PASS] 0x604B4B24 → 0x604B4B25：线性路径上没有跳过的分支
[ok  ] 0x604AA269 `beq (0x604aa270,PC)` → 不绕过
[PASS] 0x604AA228 → 0x604AA297：线性路径上没有跳过的分支
```

`--reach` 的口径是"**同一函数内**从入口到插入点的线性路径上没有分支跳过它"，不跨函数跟踪 call，所以：

- `--reach 0x604AA228 0x604B4B25` 会返回 1，原因有两个，都不是包的问题：① 这条线性区间跨了十几个函数（`0x604AB5FC` 之类根本不是本函数）；② 它的分支正则 `^(b\w+|jmp|bra)` 把 `btst 0x4000,d0` 误当成跳转（报"目标 0x00004000"）。
- 同函数内的两组（`0x604B4B24→0x604B4B25`、`0x604AA228→0x604AA297`）都 PASS；跨函数那一段用断点证明（见下）。

门 3（libsim 五用例，镜像 = 包解码回来的 `.tmp/B39.decoded.bin`）：

```
fam=0x0000            → ctx+0x1D=k=0
fam=0x0003            → ctx+0x1D=k=1
fam=0x000e            → ctx+0x1D=k=2
fam=0x0099            → ctx+0x1D=k=0
0x42F=2 0x0C=0xA400 fam=3    → k=0
0x42F=2 0x0C=0xA400 fam=0x0E → k=0
0x42F=2 0x0C=0xA800 fam=0x0E → k=0
obj+0x3C0=0x60801800(LE) → ctx+0x1D=000102030405060708090a0b（我的 100 B 原样）
```

断点（证明钩子真的被执行，不是"静态打上了"）：

```
python tools/em10_run.py --image .tmp/B39.decoded.bin --pc 0x604AA296 --stop 0x604AA313 \
  --breakpoint 0x605DED44 ...
status=breakpoint  attempted=4  PC=605ded44  A3=60800000(=obj)
```

⇒ **拷进 `a2+0x1D` 的 100 字节随 k 变化，已实测**（`ctx+0x1D` 与池块逐字节比对，见 §7 复现）。

### 3.4 要"每档一套"怎么扩

桩第 ③ 段是唯一需要改的地方，三种写法：

1. **按族**（现在）：`u16[obj+0x40E]` 三分支，已出包。
2. **按池表**：把三分支换成"`idx = <档字段>`，`a0 = *(u32*)(0x605DEDC0 + idx*4)`"，在桩后接一张 65 项的指针表（每项 `0x605D4829+k*0x64`）——65 块全可用，桩长约 110 B，槽 53 有 ~200 B 放得下。**[推理，未出包]**
3. **按 path A 表**：若档位天然落在 k5..k64，直接复用 `0x605FFE28`（读法与 `0x604B4C09` 相同），不必自己建表。**[反汇编]**

---

## 4. 如果走"不可写"路线（Q4 的替代方案）

如果不想动选择器，也可以在 `0x604AA30E` 那个 100 次拷贝之前直接改 `a2+0x1D`：

- 做法：钩 `0x604AA2EE`（拷贝循环头，`95 1D` 起始），把 100 字节源换成自己的块再跳回。
- 代价：要么在桩里内联 100 次 `movbu/movbu`（>200 B，槽 53 放不下），要么改成 25 次 u32 拷贝（仍 >100 B）并处理奇地址对齐（该机器 8/16/32 位非对齐都不 fault，但 `mov (a0),d0` 会做 32 位读，末 4 字节会越界 3 B —— 池尾巴后面是别的表，读越界无害但写必须精确 100 B）。
- 结论：可行但笨重，且会覆盖"默认填充"路径；**有选择器可用时不推荐**。**[推理]**

---

## 5. 两个疑问的答复

### 5.1 `obj+0x40E` 到底是族吗？

是。`0x6048327A`（每帧装配）里：

```
a0 = arg0；*(32,SP) = a0+0x10 = S（settings）；a3 = *(36,SP)+0x164 = obj
0x6048369F  FA 60 1E 01   movhu (286,a0),d0     ; u16[S+0x11E]
0x604836A5  FA 73 0E 04   movhu d0,(1038,a3)    ; u16[obj+0x40E] ← 同一份族的拷贝
```

modemap 记的 `0x604837E9 movhu d1,(16,a2)`：`a2 = *(36,SP)+0x3770`（另一个目标对象 C），`d1` 来自 `0x604837E5 movhu (286,a0),d1`，**同样是 `S+0x11E`**。两者同源不同址，不矛盾；色度选择器与它的兜底段都读 `obj+0x40E`（`0x604B4CC1 movhu (1038,a3)`），所以桩读 `+0x40E` 是对的。**[反汇编]**

### 5.2 `ctx = *(SP+52)` 与上传器的 `ctx = *(O+0x0C)` 是同一结构吗？

**不是。**

- 色度链：调用点 `0x6048379B` 前是 `mov (52,SP),a0 / mov (a0),a1`，即 **`ctx = *(O+0x3940)`**（O = `0x6048327A` 的 arg0）。`O+0x3938/0x393C/0x3940` 是 3 槽指针数组（`0x60482FBF..0x60482FC7` 清零，选槽函数 `0x60462195` 用 `0x60461FAF mulqu udfu01 0x1058,d2` 选 `O+0x668 + idx*0x1058`）⇒ 槽指向**步长 0x1058 的"每图记录"**；getter 用的 `+0x0C/+8../+0x1D../+0x3C0/+0x40E/+0x425/0x427/0x42F` 全部 < 0x1058。**[反汇编]**
- tone/hook-abi 链：`S = *(O+0x0C)` 里 `+0x1230` 是 tone 表指针（`docs/archive/one-offs/hook-abi.md`、`docs/map/hook-sites.md:15`），`0x1230 > 0x1058`，**不可能是同一类记录**。**[反汇编+文档]**
- 即：两个 `O` 是不同函数的不同参数对象，两个 `ctx` 是不同结构，别混用字段偏移。**[推理]**

---

## 6. 已知偏差与风险

- 桩占 slot 53 的前 87 B，会覆盖 `0x604B8B38` 引用的那段"全 0"数据；该引用只在 tone 登记链里读，B16 同位置真机通过，但**这是本包最大的未知**。**[文档+推理]**
- 4:3 特判（`0x42F==2` + `{A400,A800,A900}`）原样保留：这三个情况仍然 k0，不会被桩改掉。**[实测]**
- 族只有 `{0, 3, 0x0E}` 三个观察值；`0x99` 归 k0 是我加的默认。按族给的 "每档一套" 目前只有 3 档，且是**模式族**不是画质档（像素/LF 档字段未定位）。**[反汇编+推理]**
- k0 与 k1 前 12 字节相同，视觉差异要真机看；libsim 只能证明"拷进去的字节随 k 变"，不能证明好看。**[推理]**
- `[obj+0x3C0]` 的写者仍未定位（字节模式扫描噪点太大），只知道两处读侧（`0x604B4B25`、`0x604970AA`）。**[反汇编]**

---

## 7. 复现

```bash
# 单跑选择器（判 k）
python tools/em10_run.py --image analysis/00_0100_40300020.decoded.bin \
  --pc 0x604B4B24 --stop 0x604B4CFA --out .tmp/sel.json \
  --reg SP=0x60802000 --reg A0=0x60800000 \
  --code 0x60400000:0x100000 --rw 0x605C0000:0x60000 --rw-any 0x60800000:0x2000 \
  --poke 0x60800008=01016400        # id=0x01010064 → k2

# 桩端到端（包解码回来的镜像）
python .tmp/verify_b08.py           # IMG=.tmp/B39.decoded.bin，5 用例
```

坑（都踩过）：

- `--dump` 在 `em10_run.py` 里是空参数；读内存要么 `--out` 读 JSON，要么让运行以确定性 fault 收尾（captures 在 fault 时才回吐）。
- `--stop` 放在 `0x604AA313`（函数尾 `ret`）会让 PC 弹回 0 触发一次确定性 fault，正好拿到内存回吐。
- 拷贝循环跑完 `a0` 已经 +100（= `0x605D488D`，看起来像 k1 的块首），**判块必须读内存，别读 A0**。
- MN10300 小端：写 `[obj+0x3C0]` 指针要 LE（`0x60801800` → `00 18 80 60`）。
- `cmp imm8`（`A0 xx`）对 ≥0x80 的立即数按符号扩展比较；比 `0xA4` 要用 `add 0x80` 先减下去（桩里就是这么绕的）。
- `mkpatch.py` 拒绝覆盖已有 `--out`，先 `rm -f`。
- `patch_check --reach` 只看同函数线性路径，跨函数的可达性它永远判 False；跨函数用断点证明。
