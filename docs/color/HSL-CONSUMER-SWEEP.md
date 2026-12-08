# HSL 消费者普查：100 B CC 块与 12×24 记录还有没有别的读者

- 任务：t183（resolver）。只读静态普查；**不构建、不写卡、不刷机**。
- 方法：全镜像线性反汇编（29 个 code_ranges、3,567,411 条指令）+ 字节/操作数字符串匹配 + 按“基址来源”与“所在代码簇”过滤；再对每个 call 目标做精确目标匹配。
- 证据标签：**静态已证** / **静态推断** / **未证**。不复述 t177/t178 的结论，只补全镜像清单。

---

## 0. 结论

1. **调用图闭合**：HSL 相关入口一共只有 **16 个调用点**（§2 表）。其中 getter `0x604B4B24` 的调用者只有 `0x604AA297`（preview）与 `0x604B4E29`（记录装配）；publisher A/B、selector、consumer、uploader 的调用者全部落在 `0x604B7xxx–0x604BABxx` 这一簇或其 dispatcher 里。**没有任何V/N/M/P 影像风格族/视频/回放函数直接调用它们**（静态已证）。
2. **字段级 xref 不能只按位移认**：`676`/`964`/`3024`/`29` 在别的结构体里也是常见偏移；全镜像命中 300 条，其中绝大多数是巧合（§3 给出的“非 HSL 簇”清单）。按“基址来自 `*(obj+0xC)` 且在 HSL 簇内”过滤后，12×24 记录/mask 的读者就是 §2 里那 8 个 PC。
3. **发现 2 个“待判”异常**，都不是已证 HSL 消费者：
   - `0x604AB437` 一带（`0x604AB4A1/AB/AE/B6/C5`）：以 `*(4,SP)+0xC` 取对象，读写 `+0x3C4`/`+0x2A4`，并读 `ctx+0x434`、比较对象 `+0x30` 与 `0x102007A`/`0x103007A`。**外形与 HSL out 同构，但是另一套对象**（静态推断）；要判它是不是“预览/记录的第二份 HSL 壳”，需要 1 次只读读数（见 §5）。
   - `0x60480420` 一带：读 `(29,a0)`/`(45,a0)` 与 `0x60480D48` 的 `(3024,a0)`，但基址来自另一个结构（`0x60480D44 mov (a2),a0`），**与 HSL out 无关**（静态推断）。
4. **`0x7DF` 立即数**：全镜像 4 处（`0x6008B8F1`、`0x60173802`、`0x60543910`、`0x60570F44`），都不在 HSL 簇内；**语义未证**（2015 也可能是无关常量），不能据此说“还有标准读者”。
5. 对两个 B 方案的影响：
   - **“CC 100 B 搬进标准 look”**：只要标准路径存在**任何**读 `O+0x1D` 的消费者，搬运就有意义；普查结果：读 `O+0x1D` 的**只有** preview `0x604AA297` 与记录装配 `0x604B4E29`（静态已证）⇒ 搬 100 B 只影响这两处，**不会**自动点亮 ISP HSL 页（页要 mask + dirty + out 门）。
   - **“标准借 ART 段”**：ART 段（builder `0x604BA83F` → publisher A → bit16）**只有** `ctx+0x10==3` 的桶能进；族 0（V/N/M/P 影像风格族）（0/0x0E）在调用图上到不了（`0x604BAB14/0x604BAB42` 的调用列表里没有 builder）。普查没有找到“标准路径也能进 builder”的第 3 个调用点（与 t119 一致）。

---

## 1. 先确认“HSL out”身份

- `out = *(ctx+0xC)`（沿用 t122/H1 口径）；HSL 记录区 `out+0x2A4..0x3C3`（12×24 B）、mask `out+0x3C4`、ds 表 mask `ds+0xBD0`。
- 仅在 **HSL 簇**（`0x604B922D`、`0x604B93D8`、`0x604B9738`、`0x604B974D`、`0x604B97F8`、`0x604790A2`、`0x60479960`、`0x604789CF`）里，`+0x2A4/+0x3C4/+0xBD0` 才绑定到 HSL 语义（静态已证：这些函数里 `out` 都由 `mov (12,aN),aN` 取得）。

---

## 2. 消费者清单（call 级，静态已证）

| 入口 | 调用点 | 所在上下文 | 类别 |
|---|---|---|---|
| getter `0x604B4B24` | `0x604AA297` | preview `0x604AA228` | LV/预览 |
| getter `0x604B4B24` | `0x604B4E29` | 记录装配（`0x604B4DCA` 中段） | 回放/记录 |
| record_asm `0x604B4DCA` | `0x604B4D36` | 记录装配外层 | 回放/记录 |
| publisher A `0x604B922D` | `0x604B9777` | HSL 主体 `0x604B974D`（`ctx+0x3C0!=0` 且 bit28） | 标准/ART 共用 |
| publisher A `0x604B922D` | `0x604B985B` | selector `0x604B97F8` 命中支 | ART |
| publisher B `0x604B93D8` | `0x604B97E4` | 标准/ART 发布器分派 | 标准/ART |
| selector `0x604B97F8` | `0x604BA869` / `0x604BA8AC` | 完整 builder `0x604BA83F` A/B 组 | ART |
| consumer `0x604790A2` | `0x60478A67` / `0x60478A89` | dispatcher `0x604789CF`（bit3 / bit16） | 帧刷新 |
| uploader `0x60479960` | `0x60478A73` / `0x60478A95` | 同上 | 帧刷新 |
| bit16 setter `0x604B9F6F` | `0x604BA4EB`(thunk) / `0x604BA7EF` / `0x604BA875` / `0x604BABB1` | 标准 builder d0≠0 支 / 完整 builder / ART | 标准+ART |
| slot_clear `0x604B9F51` | **0 直接 call** | 只经中段 `0x604B9F53`（ART B 组 `0x604BA8B2`） | ART |

**12×24 记录 / mask 的读点（函数内，静态已证）**

| PC | 读/写 | 说明 |
|---|---|---|
| `0x604B934F` | 写 `out+0x3C4` | publisher A 写 mask |
| `0x604B968D` | 读 `ds+0xBD0` | publisher B 取表 mask |
| `0x604B9693` | 写 `out+0x3C4` | publisher B（分支） |
| `0x604B973C` | 写 `out+0x3C4=0` | 关闭支 |
| `0x604B9770` | 读 `ds+0xBD0` | HSL 主体取 mask |
| `0x604B9854` | 读 `ds+0xBD0` | selector 取 mask |
| `0x6047911E` | 读 `src+0x3C4` | consumer 判 mask |
| `0x60479A79` | 读 `out+0x3C4` | uploader 门/锁 |

**12×24 拷贝循环**：只在 consumer `0x604790A2` 内（`src+0x2A4..0x3C3` → `dst+0x2D8..0x3F7`，288 B），无第二处（静态已证）。`dst+0x3F8` 只在 mask==0 时写 0。

---

## 3. 字段级命中的“非 HSL”清单（去掉巧合）

全镜像位移匹配（`676`/`964`/`3024`/`29`）共 300 条；按“基址来自 ctx/out”过滤后仍混入大量同名偏移。逐条判读后，**明确不属于 HSL out** 的是（示例，完整表在 `.tmp/t183/xrefs.tsv`）：

- `0x60402080/0x6040209B/0x6040288D`：`(676,a0/a1)`，另一个大结构（页面/参数块）。
- `0x60779DF3/0x60815A6C/0x608167E3/0x608497B9/0x6084A52C/0x6084CF2C` 等：连续写 `948/952/956/960/964`，是**另一个对象的初始化**（0x3C0 在这里是普通字段，不是 ctx）。
- `0x60686B6F`：`mov 0x3cc,a0; add d3,a0; mov d0,(a0)`，栈上另一个对象。
- `0x6091156F/0x60914AEC/0x609193E8/0x609F4FFF/0x609F6946`：`mov (676,a1),a1`，指针表遍历。
- `0x60138974/0x6013F01A/0x6015C85E/0x6021xxxx/0x6027A8xx` 等 `(29,aN)`：普通结构体字段 29（大量）。
- `0x604AB4xx`：见 §4（待判，单独列）。

---

## 4. 待判异常：`0x604AB437`

```text
604AB437: 5c 04            mov (4,SP),a0
604AB439: f8 20 04         mov (4,a0),a0        ; ctx
604AB43C: fa 40 34 04      movbu (1076,a0),d0   ; ctx+0x434（settings +0x1639）
604AB442: f8 04 30         mov (48,a0),d1       ; obj+0x30
604AB445: fc c9 7a 00 02 01  cmp 0x102007a,d1
604AB44D: fc c9 7a 00 03 01  cmp 0x103007a,d1
...
604AB49B: 23 0c            add 0xc,a3
604AB49D: f0 03            mov (a3),a0
604AB4A1: fa 00 c4 03      mov (964,a0),d0      ; +0x3C4
604AB4AE: fa 15 c4 03      mov d1,(964,a1)      ; 拷到另一个对象
604AB4B6: fa 00 a4 02      mov (676,a0),d0      ; +0x2A4
604AB4C5: fa 11 a4 02      mov d0,(676,a1)      ; 拷到另一个对象
```

- 它确实读写 **同一组偏移**（0x2A4/0x3C4），且读 `ctx+0x434`；但对象来自 `*(4,SP)+0xC`，不是 HSL 的 `*(obj+0xC)`。
- 两种解释：①另一套“picture control”对象，偏移巧合；②这是 **HSL 记录的镜像/复制器**（例如预览侧复制一份）。
- **判据**：在 P0/后续探针里同时记录 `out` 指针与 `*(4,SP)+0xC` 指向的地址；若两者相等（或它复制到 `out`），则②成立。**当前判未证**。

---

## 5. 各管线分类汇总

| 管线 | 是否有 HSL 读者 | 证据 |
|---|---|---|
| V/N/M/P 影像风格族（拍照主路径） | **无直接读者**（只有 publisher B `0x604B93D8`，在 `ctx+0x10∈{0,0x0E}` 桶内） | 静态已证（call 表） |
| Color Creator | 有：getter → 100 B → preview/记录装配 | 静态已证（t177） |
| ART | 有：builder → selector → publisher A → bit16 | 静态已证 |
| LV / 预览 | 有：`0x604AA297` 拷 100 B 到 CtxB+0x1D | 静态已证（t69 libsim） |
| 视频 | **未发现**读者 | 静态（call 表 0 命中） |
| 回放 / 记录装配 | 有：`0x604B4DCA`/`0x604B4E29` 打包 P+0xA4/P+0xE8 | 静态已证（t158） |
| 其他 | `0x604AB437` 待判 | 未证 |

---

## 6. 对两个方案的影响

- **CC 100 B 搬进标准 look**：读者只有 preview 与记录装配两处，搬 100 B **能改变这两处的输出**，但**不能**让 ISP 的 HSL 页被使用（页需要 `d3` 位 + `out+0x41C` 门 + mask）。若目标是“让标准照片带上 CC 的 HSL 观感”，这条搬运算“部分可行”，但效果上限是“记录/预览里的 100 B 值”，不是“ISP 侧 HSL 生效”。
- **标准借 ART 段**：没有发现第 3 个 builder 调用点，族 0（V/N/M/P 影像风格族）仍进不去；要借就得改调用图（或钩 `0x604B9786` 强跳），不是“数据搬运”能解决的。

---

## 7. 未证 / 待证

- U1：`0x604AB437` 的对象是不是 HSL out 的第二份壳（需 1 次指针读数）。
- U2：`0x7DF` 的 4 个立即数是否与 HSL mask 语义有关（`0x6008B8F1`/`0x60173802`/`0x60543910`/`0x60570F44`）。
- U3：视频路径是否通过 `0x604B93D8`（publisher B）间接使用 HSL（当前只证“无 getter/selector 调用”）。
- U4：`0x604B9F51` 的进入方式（0 直接 call；是否仅中段 `0x604B9F53`）。

---

## 8. 复现

```bash
cd /g/em10fw
# 全镜像 call 级 xref（16 条）
python - <<'PY'
import sys,json,re; sys.path.insert(0,'tools')
import mn10300_dis as mn
seg=json.load(open('docs/map/segments.json')); d=open('analysis/00_0100_40300020.decoded.bin','rb').read()
B=int(seg['image']['base'],16); dec=mn.Decoder()
T={0x604b4b24:'getter',0x604b4dca:'record_asm',0x604790a2:'consumerA',0x60479960:'uploader',
   0x604b922d:'publisherA',0x604b93d8:'publisherB',0x604b97f8:'selector',0x604b9f6f:'bit16'}
for r in seg['code_ranges']:
    a=int(r['start'],16); end=int(r['end'],16); off=a-B
    while a<end:
        x=dec.match(d,off,a)
        if not x: off+=1; a+=1; continue
        nb,m,ops,_=x
        if m=='call':
            t=int(re.match(r'0x([0-9a-f]{8})',ops).group(1),16)
            if t in T: print(hex(a),T[t])
        off+=nb; a+=nb
PY
```

---

## 9. 一句话

HSL 的入口是**闭合**的：16 个调用点，全部属于 CC / ART / 预览 / 记录装配 / 帧刷新；V/N/M/P 影像风格族 只有 publisher B 一条（且进不了 ISP 页）。字段级 xref 里没有发现能在标准拍照路径上“读 12×24 记录或 100 B 块”的隐藏读者；唯一悬而未决的是 `0x604AB437` 的镜像对象，需要一个指针读数来定性。

## 10. 口径：i-Auto 不是标准影像模式

`docs/plans/done/PLAN-2026-11-18.md:11` 与 `docs/analysis/future-needs-2026-11-18.md:187` 提到 B80 在 i-Auto 下卡死，只能证明 **i-Auto 自己**消费 HSL/平表；i-Auto 是“高级 P 档 + 场景自适应”的拍摄模式，不是 V/N/M/P 影像风格。不得把 i-Auto 的消费者算作“V/N/M/P 影像风格族 有 HSL 消费者”的证据。

## 11. 后补：t184 找到族 0（V/N/M/P 影像风格族） writer，但不是完整消费者

`0x604AB437` 是 `ctx+0x10==0` 族 0（V/N/M/P 影像风格族）的 HSL **记录/mask 写入者**（filter `0x101/0x102/0x103 006D/007A`）：写 mask 低 12 位、给 12 条记录置 bit15，但**不写记录数据、不置 dirty、不调 consumer/uploader**。它不在本文件 §2 的 16 个 HSL 调用点内，所以：
- “标准没有完整 HSL 消费者”仍成立；
- 但不能再说“标准没有 HSL 写者”。
详见 `docs/color/HSL-CONSUMER-CANDIDATE.md`；下一步 t185 追 `0x6046EAAA` 的调用条件与缺步。
