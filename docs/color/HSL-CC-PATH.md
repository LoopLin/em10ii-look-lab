# CC 的 HSL 真实路径：ucColorCreatorHue/Sat → 100 B 系数块 → consumer

- 任务：t177（resolver）。只读静态；**不构建、不写卡、不刷机、不改 UI/菜单索引表**。
- 复核输入：`docs/color/hsl-runtime.md`、`hsl-gate.md`、`HSL-STD-VS-CC.md`、`HSL-B3-P0-RESULT.md`、`docs/map/open-channels.md`。
- 证据标签：**静态已证** / **静态推断** / **未证**。

---

## 0. 结论（先行）

1. **CC 的 HSL 不走 ISP 页**：它由 `0x604B4B24` 返回一个 **100 B（0x64）系数块指针**，唯一调用者是 **preview `0x604AA297`** 与 **记录装配 `0x604B4E29`**（静态已证，call 扫描仅这两处）。没有任何一处写 `0x9E00A400/0x9E00CC00`，也没有 `0x604790A2/0x60479960` 调用。
2. **CC 不经过 publisher A `0x604B922D`，也不经过 selector `0x604B97F8`**：publisher A 的真实调用者只有 `0x604B9777`、`0x604B985B`；selector 的调用者是 `0x604BA869/0x604BA8AC`。CC 的调用链里没有它们（静态已证），与 `HSL-B3-P0-RESULT` 的真机结论一致。（t179 F3：`0x604BA7EF/875/ABB1/4EB` 是 bit16 写者 `0x604B9F6F` 的调用点，不是 publisher A。）
3. **CC 读 `ctx+0x3C0`，但只是“优先用已装对象”**：`0x604B4B28 add a3,a1` → `0x604B4B2A mov (a1),d0`；非 0 时返回 `O+0x1D`（`0x604B4B31..35`）；为 0 时**回退到设置字段现场构造**（`0x604B4B38` 起）。⇒ CC 不依赖 3C0 非 0，`O=0` 也能出系数（与标准档不同）。
4. **CC 不写 d3 的 bit3/bit16**：CC 路径的“脏”标记落在 **d2**（`0x60476FD6 and 0xdfffffff,d2`、`0x60476FF2 and 0xfeffffff,d2`，见 §1.2），不是页选择的 d3。
5. **`ctx+0x0C==0x0201` 在本路径里不是门**：这条路径实际判的是 `ctx+0x42F==2` 且 `ctx+0x0C ∈ {0xA400,0xA800,0xA900}`（`0x604B4B38..0x604B4B59`）。`0x0201` 的写者未定位（**未证**），且标准档 `0xF00D` 与 CC 的这条支无关。
6. **CC 色轮是 30 个颜色位置 × 8 档强度**（用户 m11765 更正；旧“18 档”作废）。`+0x1632` 取 0..29，正好 30 个；`+0x1633` 取 -4..+3，正好 8 档；发动机按 9 个色相桶量化，所以 100 B 系数块只有 **9×8=72 种**，相邻 2–5 个位置共用桶。
7. **ART14 Partial Color 是另一套 18 个颜色位置的色轮，且没有强度设置**（用户 m11781/m11793），不属于本条 CC 路径，也不是 18×8；P0 的 ART14/047 未命中 selector（S=-），所以它既不走 CC 的 30 位置 × 8 档，也不走本条 100 B 块路径（未证其真实路径）。

---

## 1. 调用链（逐跳 PC + 字节）

### 1.1 设置字段 → ctx+0x432/433（静态已证）

```
60487157: fa 43 32 16   movbu (5682,a3),d0    ; settings + 0x1632（ucColorCreatorHue）
6048715B: fa 52 32 04   movbu d0,(1074,a2)    ; ctx + 0x432
6048715F: fa 43 33 16   movbu (5683,a3),d0    ; settings + 0x1633（chColorCreatorSat）
60487163: fa 52 33 04   movbu d0,(1075,a2)    ; ctx + 0x433
```

- 同一函数还拷 `+0x162F→ctx+0x42F`（`0x60487143`）、`+0x1630/31→ctx+0x430/431`（`0x6048714B/53`）、`+0x1639→ctx+0x434`（`0x6048716B`）。
- 另有 4 处写 `(1074/1075,aN)`：`0x60476FE0/EB`、`0x604771B5/BD`、`0x6070B8AA/BF`、`0x6082549E/AA`（帧路径/其它模块，静态）。

### 1.2 变更检测（静态已证）

```
60476FDC: fa 44 c8 15   movbu (5576,a0),d1    ; 设置侧 hue
60476FE0: fa 42 32 04   movbu (1074,a2),d0    ; ctx+0x432
60476FE4: a1            cmp d0,d1
60476FE5: c9 13         bne 0x60476FF8
60476FE7: fa 44 c9 15   movbu (5577,a0),d1    ; 设置侧 sat
60476FEB: fa 42 33 04   movbu (1075,a2),d0    ; ctx+0x433
60476FEF: a1            cmp d0,d1
60476FF0: c9 08         bne 0x60476FF8
60476FF2: fc e2 ff ff ff fe  and 0xfeffffff,d2  ; 脏位在 d2，不在 d3
```

### 1.3 getter / 构造 `0x604B4B24`

```
604B4B24: 93            mov a0,a3
604B4B25: 25 c0 03      mov 0x3c0,a1
604B4B28: f1 7d         add a3,a1
604B4B2A: 71            mov (a1),d0        ; d0 = ctx+0x3C0
604B4B2B: 90 00         mov 0x0,a0
604B4B2D: a0 00         cmp 0x0,d0
604B4B2F: c8 09         beq 0x604B4B38     ; O==0 → 现场构造
604B4B31: f0 01         mov (a1),a0
604B4B33: 20 1d         add 0x1d,a0        ; 返回 O+0x1D（100 B 块）
604B4B35: df f0 18      ret [d2,d3,a2,a3],0x18
```

回退支（O==0）：

```
604B4B38: fa 43 2f 04   movbu (1071,a3),d0  ; ctx+0x42F
604B4B3C: a0 02         cmp 0x2,d0
604B4B3E: c9 28         bne 0x604B4B66
604B4B40: f8 63 0c      movhu (12,a3),d0    ; ctx+0x0C
604B4B43: fc c8 00 a4 00 00  cmp 0xa400,d0
604B4B4B: fc c8 00 a8 00 00  cmp 0xa800,d0
604B4B53: fc c8 00 a9 00 00  cmp 0xa900,d0
604B4B5D: fc dc 29 48 5d 60 mov 0x605d4829,a0   ; 命中 → 固定系数块
```

构造主体（`0x604B4C12` 起）：

```
604B4C12: fa 4f 33 04   movbu (1075,a3),d3  ; ctx+0x433（sat）
604B4C18: f1 ec         mov d3,a0
604B4C24: fa 4f 32 04   movbu (1074,a3),d3  ; ctx+0x432（hue）
604B4C2B: fc dd 18 48 5d 60  mov 0x605d4818,a1   ; 9 项桶边界表
604B4C31: f4 01         movbu (d0,a1),d0
604B4C33: a3            cmp d0,d3
604B4C36: f8 96 05      movbu d1,(5,SP)     ; bucket ∈ 0..8
604B4C7B: f9 17 24      mulqu udfu01 0x24,d3 ; 行 stride 0x24 = 36 B（9 个 4 B 指针）
604B4C7E: fc c3 28 fe 5f 60   add 0x605ffe28,d3   ; 9×9 指针矩阵
604B4C84: 54            asl2 d0
604B4C87: f3 80         mov (d0,a0),a0      ; a0 = 选中的 100 B 系数块
```

- 返回的块（静态已证，`0x604B4BC1..0x604B4BEE` 的立即数）：`0x605D48F1`、`0x605D4955`、`0x605D49B9`、`0x605D488D`（+ `0x605D4829` 兜底）。
- 矩阵 `0x605FFE28` 全镜像只有这一处引用（`0x604B4C7E`）⇒ CC 的 9 桶量化只在这里发生（静态已证）。

### 1.4 消费者（静态已证）

`0x604B4B24` 的直接调用点只有 2 个：

| 调用点 | 归属 | 用法 |
|---|---|---|
| `0x604AA297` | preview `0x604AA228` | 取 `O+0x1D`/系数块，拷 **0x64=100 B** 到 `CtxB+0x1D`（`0x604AA312 mov 0x9c,d1` 循环，t69 已 libsim 验证） |
| `0x604B4E29` | 记录装配 `0x604B4DCA` | 按 `+0x1D/+0x2D/+0x3D` 与 `+0x4F/+0x5F/+0x6F` 两组打包到记录字段 `P+0xA4`/`P+0xE8`（t158 已证） |

- 两者都没有 `0x604790A2`/`0x60479960` 调用，也没有 `0x9E00xxxx` 常量（静态已证，t158 复核）。

---

## 2. 四个“是否经过”问题的直接回答

| 问题 | 答案 | 证据 |
|---|---|---|
| 经过 `ctx+0x3C0`？ | **读，但不依赖**：非 0 用 `O+0x1D`，为 0 现场构造 | 静态已证（§1.3） |
| 写/读 d3 bit3/bit16？ | **不写、不读**；CC 的脏位在 **d2**（`0x60476FD6/FF2`） | 静态已证（§1.2） |
| 经过 publisher A `0x604B922D`？ | **不经过**（A 的调用者只有 `0x604B9777/0x604B985B`；`0x604BA7EF/875/ABB1/4EB` 是 bit16 写者 `0x604B9F6F` 的调用点） | 静态已证 |
| 经过 selector `0x604B97F8`？ | **不经过**（selector 调用者只有 `0x604BA869/0x604BA8AC`，都在 ART builder `0x604BA83F` 内） | 静态已证；与 P0 真机一致 |
| 写哪个 out/ISP 窗口？ | **不写 ISP 页**。写 `CtxB+0x1D`（preview 100 B 直拷）与记录 `P+0xA4/P+0xE8`（装配） | 静态已证 |

---

## 3. `ctx+0x0C == 0x0201` 是谁写的

- 全镜像搜 `fc c8 01 02`（`cmp 0x201,d0`）**只有 1 处**：`0x61027AD5`，落在段 6（`0x61010000..0x610F2000`），不在本路径的任何函数内（静态）。
- 32 位形式 `fc c8 01 02 00 00` 搜索 **0 命中**（静态）。
- 本路径实际使用的“门”是 **`ctx+0x42F==2`** 且 **`ctx+0x0C ∈ {0xA400,0xA800,0xA900}`**（§1.3）。
- 标准档 `ctx+0x0C=0xF00D`（`0x604B978E cmp 0xf00d`）⇒ 该支不成立，走另一个构造分支（不影响 CC 的 100 B 块路径）。
- ⇒ **`0x0201` 的写者未证**；`hsl-gate.md` 里“HSL 门 = 0x0201”的说法在本路径上**不成立**，应改为“CC 的 100 B 块路径用 0x42F==2 + 0x0C∈{A400,A800,A900}”。

---

## 4. 证据等级汇总

| 结论 | 等级 |
|---|---|
| 设置 +0x1632/33 → ctx+0x432/433 | 静态已证 |
| 变更检测在 d2（非 d3） | 静态已证 |
| 0x604B4B24 的 O 优先 + 现场构造 | 静态已证 |
| 9 桶 + `0x605FFE28` 矩阵 + 100 B 块 | 静态已证 |
| 消费者只有 preview 与记录装配 | 静态已证 |
| CC 不经过 publisher A / selector / ISP 页 | 静态已证（+ P0 真机侧证） |
| `0x0201` 写者 | 未证 |
| CC 在 ART 下是否走同一函数 | 未证（ART 走 builder，CC 走本函数；二者并集尚未用真机同帧验证） |

---

## 5. 未证点

- U1：`ctx+0x0C=0x0201` 的写者（段 6 的 `0x61027AD5` 是否相关，未判）。
- U2：`0x605FFE28` 矩阵的 9×9 还是 9×8（stride 0x24=9 指针/行已证；“8”可能指有效列数）。
- U3：CC 的 100 B 块是否在 preview 之外也进入 ISP（目前只证到 CtxB 与记录）。
- U4：ART 14 子模式是否复用本函数（P1 探针可同帧比对 `K` 与块指针）。

---

## 6. 复现

```bash
cd /g/em10fw
python - <<'PY'
import sys; sys.path.insert(0,'tools')
import mn10300_dis as mn
d=open('analysis/00_0100_40300020.decoded.bin','rb').read(); B=0x60021020; dec=mn.Decoder()
for a in (0x60487157,0x604B4B24,0x604B4B38,0x604B4C12,0x604B4C7B):
    off=a-B
    for _ in range(6):
        r=dec.match(d,off,a); nb,m,o,_=r; print(f'{a:08X}: {m} {o}'); off+=nb; a+=nb
PY
```

---

## 7. 一句话

CC 的 HSL = 设置 `+0x1632/33` → `ctx+0x432/433` → `0x604B4B24`（有对象用 `O+0x1D`，无对象现场 9 桶量化查 `0x605FFE28`）→ 100 B 系数块 → **只有 preview `0x604AA297` 与记录装配 `0x604B4E29` 两个消费者**；不碰 d3、不碰 publisher A、不碰 selector、不写 ISP 页——它与“四槽/页选择”是两条不同的路。
