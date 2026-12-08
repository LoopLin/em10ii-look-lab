# HSL post-capture 清 gate 钩点（静态审计）

- 任务：t242（只读离线；未构建、未写卡、未刷机）
- 输入：`stock/OLY_E_120_1400_0000_0000.BIN`（解码镜像 0x60021020 起）、`docs/map/segments.json`、`docs/map/functions-index.json`
- 方法：`tools/mn10300_dis.py` 线性反汇编 + `tools/patch_check.py --reach`（只读门禁）
- 证据等级：真机 / 模拟 / 静态已证 / 静态推断 / 推理

## 0. 结论

1. **JPEG 写卡完成有可用的“结束后”点**：记录任务循环 `0x60463349` 在 `0x6046338D call 0x604633A8`（记录/文件命令处理器）返回后紧接着 `0x60463392`，`patch_check --reach 0x60463349 0x60463392` = **PASS**。命令处理器内部，close 分支在 `0x604638C6 call 0x60464832`（fclose）之后收敛到 `0x604638E1`，该点两条路径（成功/出错）都经过（静态已证）。
2. **`0x604B9738` 没有 post-capture 调用者**：全镜像扫描只有 4 处 `call 0x604b9738` —— `0x604B9797`、`0x604B9863`（H1 自己的 fallback）、`0x604BA7E1`（标准 builder 的 d0≠0 支）、`0x604BABA5`（ART 模式 `0x604BAB86`）。**全部在 HSL 选择/构建代码内**，与 JPEG 写卡完成路径无交集（静态已证）。该函数本身也只清 `out+0x3C4` 与 `out+8` bit4，**不清 bit16**。
3. **bit16 在 stock 里只有 setter、没有“收尾 clearer”**：唯一 setter `0x604B9F6F`（`*(out+8) |= 0x10000`）；唯一 clearer `0x604BA4DA`（`and 0xfffeffff`），在 `0x604B9F51` 体内，只经 ART B 组 `0x604BA8B2` 调用，且随后的 `0x604BA8B8` 立刻再置位（“先清后置”）。⇒ **stock 没有“拍完清 bit16”这条路径**，想清只能新增代码。
4. **能清，但清了救不回 LV**：清 mask/bit16 只关掉“后续上传”，不会重画 ISP 里已经写进去的 bank 页。bank 页（`+0x1400/+0x1600`…）只由 uploader `0x60479960` 写；页常量 `0x9E00A400`/`0x9E00CC00` 全镜像各只有 1 处引用（`0x60478A6E`/`0x60478A90`，都在上传分发器 `0x604789CF` 内）⇒ 门关上后没有任何 stock 路径会把这些页恢复成有效表。绿屏会一直留到下一次“合法上传”（进入 ART/Color Creator 等会开门的模式）或重启（静态已证 + 推理）。
5. **因此正确的 post-capture 动作不是“清 gate”，而是“重画”**：要么在写表前就不写（ARM5 改为先校验/只写有效表），要么在同一帧里用 publisher A `0x604B922D` 写回真实 ds（`0x605F5A64`/`0x605F0798`）并让门保持一拍，把 ISP 页覆盖回有效内容，然后再清。只清 bit16/mask 的钩点即使挂上，也只是“下一张不再绿”，当张 LV 仍绿（推理）。

## 1. JPEG 写卡完成路径（静态已证）

记录任务循环 `0x60463349`（82 B，`movm [d2,d3,a2],(SP)` + `add 0xec,SP`）：

```
60463351 movhu (0x6004114a),d0      ; 事件号
60463361 call 0x60467f41,[d2,d3],0x1c   ; 等命令（超时/状态）
60463369 cmp 0,d2 ; bge 0x6046338c      ; 有命令才处理
6046338C mov a2,a0
6046338D call 0x604633a8,[d2,d3,a2,a3],0x4c   ; 记录/文件命令处理器
60463392 mov d3,d0 ; exthu d0 ; cmp 0,d0 ; beq 0x60463351   ; 状态 0 继续等，否则 ret
```

命令处理器 `0x604633A8`（2,329 B，无 prologue，直接用 caller 的 `ret ...,0x4c` 弹参）按 `d1 = *(a0+8)` 分发：命令号范围 `0x10000001..0x12000000`，索引 `(d1 & 0x1F) >> ...`，表 `0x605CDF28`（8 B/项）。各分支典型形态：

```
60463470 mov 0x4,d0 ; mov 0x605cdb06,a0 ; call 0x60462c3f   ; 日志
6046347D mov (12,SP),a0 ; mov 0x2,d0
60463481 call 0x60463cc1,[d2,d3,a2,a3],0x30   ; open_still
...
604634C9 call 0x60463e82,[d2,d3,a2,a3],0x20   ; write_rec
...
604638C6 call 0x60464832,[d2,a2,a3],0x10      ; fclose
604638CD bra 0x604638e1                        ; 成功汇合
604638CF ... (错误日志)
604638E1 mov 0x4,d0 ; mov 0x605cd84d,a0 ; call 0x60462c3f  ; fclose 后记日志
604638EE mov (32,SP),a2 ; asl 0x6,d2 ; add d2,a2
604638F5 mov 0x2,d0 ; movhu d0,(a2)              ; 状态字
604638FE movbu d0,(88,a1)                        ; 记录状态字段
```

另两个 fclose 站点属于别的命令/函数：

- `0x6046405C` 在 **`0x60463E82`**（write_rec 本体，525 B）——短写/出错时它自己关文件；
- `0x60465D92` 在 **`0x60465A72`**（838 B）——另一个文件命令（与 still 保存不是同一命令）。

## 2. `0x604B9738` 的调用者（全镜像扫描）

| 调用点 | 所在上下文 | 是否 post-capture |
|---|---|---|
| `0x604B9797` | H1 `0x604B9786` 的 `ctx+0x0C==0xF00D` 支 | 否（每帧） |
| `0x604B9863` | 选择器 `0x604B97F8` 的关闭支 | 否（ART/选择器内） |
| `0x604BA7E1` | 标准 builder `0x604BA774` 的 d0≠0 支 | 否（构建时） |
| `0x604BABA5` | ART 处理器 `0x604BAB86` | 否（ART 模式） |

结论：**没有现成的 post-capture 清状态调用**（静态已证）。

## 3. `out+8` bit16 / mask 的写者全表

| 角色 | 地址 | 指令 | 条件 |
|---|---|---|---|
| bit16 setter | `0x604B9F6F` | `mov (12,a0),d0; mov 8,a0; add d0,a0; mov (a0),d0; or 0x10000,d0; mov d0,(a0)` | 4 个调用者：`0x604BA7EF`（标准 builder d0≠0）、`0x604BA875`（完整 builder A 组）、`0x604BABB1`（ART）、`0x604BA4EB`（thunk，被 `0x604BA8B8` 调） |
| bit16 clearer | `0x604BA4DA` | `and 0xfffeffff,d0; mov d0,(a0)` | 只在 `0x604B9F51` 体内 `0x604BA4C8..0x604BA4E8`（清 bit8 → 置 bit12 → 清 bit16 → 置 bit20–23），实际只经 `0x604B9F53` 被完整 builder B 组 `0x604BA8B2` 调用，随后 `0x604BA8B8` 立刻再置位 |
| mask 写 | `0x604B934F` | `mov d0,(964,a0)`（`out+0x3C4`） | publisher A（每帧，mask 来自 ds+0xBD0） |
| mask 清 | `0x604B9738` | `mov (12,a0),a0; clr d0; mov d0,(964,a0); … and 0xffffffef` | H1 fallback 的 0xF00D 支、选择器关闭支、builder d0≠0 支、ART 处理器 |
| `out+8` 其它位 | `0x604B84A7`/`0x604B851D` | 写 `out+0x41C`/`0x420` 指针（tone 双页），非 bit16 | tone 选择 |

补充：bit16 是 **stock 合法位**（ART/Color Creator 路径会置），不是 ARM5 私有；但 stock 从不“拍完清它”，因为 ART 模式每帧都会重新发布。

## 4. 候选钩点

| # | 地址 | 指令边界（原字节） | 语义 | `--reach` | fileif 事务内 | 单拍/连拍 | 证据 |
|---|---|---|---|---|---|---|---|
| C1 | `0x604638E1` | 8 B：`80 04`（mov 0x4,d0）+ `fc dc 4d d8 5c 60`（mov 0x605cd84d,a0） | close 分支成功/出错汇合后的第一条日志前 | `--reach 0x604633A8 0x604638E1` = **FAIL**（其它命令分支 `jmp 0x60463CBC` 绕过；close 分支自身线性到达，静态已证） | 否（fclose 已返回） | 每次 close 一次；连拍会有多次 | 静态已证 |
| C2 | `0x60463392` | 6 B：`8c`（mov d3,d0）+ `1c`（exthu d0）+ `a0 00`（cmp 0,d0）+ `c8 bb`（beq） | 命令处理器返回后、循环回到等待前 | `--reach 0x60463349 0x60463392` = **PASS** | 否 | 每条命令一次；连拍多命令 ⇒ 多次 | 静态已证 |
| C3 | `0x604638CD` | 8 B：`ca 14`（bra 0x604638E1）+ `fc cc 02 00 04 3a`（mov 0x3a040002,d0） | fclose 之后的成功分支 | `--reach 0x604633A8 0x604638CD` = **FAIL**（同上绕行） | 否 | 每次成功 close 一次 | 静态已证 |

三者共同的硬限制：**都拿不到 HSL 的 `out`**。`out = *(obj+0xC)` 是帧管线里的输出对象；记录任务手里只有命令对象（`a0`/`(12,SP)`）与状态结构，静态看不到 `out` 的保存点。要让 post-capture 桩清 `out+0x3C4`/`out+8`，只能让 ARM5 在 H1 时把 `out` 存进自己的数据区，再加一个“指针是否仍有效”的判据 —— 而 `out` 的生命周期静态未证（见 §6）。

## 5. 为什么“清 gate”不等于“恢复 LV”

- uploader `0x60479960` 把 `*(out+0x1434..0x1458)` 十个 bank 指针各拷 0x200 B 到 ISP `+0x1400/+0x1600`…；ARM5 写入的是 72×`0x00007FFF`（libsim 已证，`docs/color/HSL-A11D-RUNTIME-DIFF.md` §2）。
- 这些页只在 uploader 里被写；`0x9E00A400`/`0x9E00CC00` 全镜像各 1 处引用（`0x60478A6E`/`0x60478A90`），consumer `0x604790A2` 只写 `0x9E001800` 侧（`+0x34..`/`+0x2D8..0x3F7`），不碰 bank 页。
- 门（mask≠0 且 bit16/`ctx+0x64` bit2）一关，uploader 直接跳过 HSL 段 ⇒ **已绿的页保持绿**，直到下一次合法上传（ART/Color Creator 重新发布）或重启。
- ⇒ post-capture 只清 flag/mask 的结果是“下一张不再上传假表”，当张 LV 仍然绿。要当张恢复，必须再写一次有效表（publisher A + 真实 ds，或把 bank 指针指回真实数据并保持门一拍）。

## 6. 结论：能否在第一张 JPEG 完成后、下一次预览前清 mask/bit16？

- **能清（有钩点）**：C2 是唯一 `--reach` PASS 的点（命令返回后、等待前）；C1/C3 在 close 分支内线性可达但函数级 reach FAIL（其它命令分支绕行）。三者都在 fileif 事务之外，连拍会多次命中。
- **但清了救不回 LV**（§5）：绿来自 ISP bank 页，清 gate 不会重画；stock 也没有任何“拍完清 bit16”的现成路径（§3）。
- **缺的两件事**：
  1. `out` 指针的跨阶段存活证据：静态看不到 `out` 在 post-capture 时仍有效；若 `out` 是逐帧对象，post-capture 清它等于清一个已失效/将复用的对象（甚至写坏别人）。
  2. bank 页的恢复路径：需要一次“有效表上传”（publisher A 或等价写入）才能覆盖 `+0x1400` 的 `0x7FFF`；stock 只在开门时上传，关门后无路径。
- **最小可行方向（推理，未实现）**：ARM5 不写假表（改为写真实 ds 的拷贝 + 正确 mask），或写完立刻在同一帧内用 publisher A 写回真实表并关 gate；post-capture 钩点只作为“兜底清 flag”，不能作为恢复手段。
- **必须真机确认**：①`out` 是否逐帧分配；②LV 恢复时 ISP bank 页是否被 display 路径重init（若是，则“清 gate”足够）；③连拍时 C2 的命中次数与命令队列深度。

## 7. 复现

```bash
cd /g/em10fw
# 调用者扫描（0x604B9738 / 0x604633A8 / publisherA）
python - <<'PY'
import sys,io,json; sys.path.insert(0,'tools')
import mn10300_dis as mn; from oly_container import parse
BASE=0x60021020
img=parse(io.open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read())[0].payload
segs=[(int(r['start'],16),int(r['end'],16)) for r in json.load(io.open('docs/map/segments.json',encoding='utf-8'))['code_ranges']]
dec=mn.Decoder(); hits=[]
for s,e in segs:
    a=s
    while a<e:
        r=dec.match(img,a-BASE,a)
        if not r: a+=1; continue
        nb,m,ops,_=r
        if m in ('call','calls') and '0x604b9738' in ops: hits.append(hex(a))
        a+=nb
print(hits)
PY
# 门禁
python tools/patch_check.py --reach 0x60463349 0x60463392
python tools/patch_check.py --reach 0x604633A8 0x604638E1
python tools/patch_check.py --reach 0x604633A8 0x604638CD
```

## 8. 不能证明什么

- 不能证明 C2 在真机上“每张 JPEG 恰好一次”（命令队列可能有 open/write/close 多条，也可能合并）。
- 不能证明 `out` 在 post-capture 时仍有效（静态未找到保存点，也未证明已释放）。
- 不能证明 LV 恢复不会重画 ISP bank 页（若重画，§5 的“清了救不回”不成立）。
- 未做任何构建/刷机/写卡；以上均为静态反汇编 + 只读门禁结果。
