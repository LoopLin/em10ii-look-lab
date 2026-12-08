# 0x0101 资源块尾部 8.8 MB 零区：运行时到底能不能读？

调查范围：`stock/OLY_E_120_1400_0000_0000.BIN` 的 block 1（kind `0x0101`）payload 偏移
`0x1190000..0x19FFFC0`，容器/闪存绝对地址 `0x428F0000..0x4315FFE0`。
只读调查：未改 `stock/`、未构建固件包、未刷机。*（2026-12-05）*

## 一、结论先行

| 问题 | 结论 | 证据等级 |
| --- | --- | --- |
| 1. 内容 | 属实：`0x1190000` 之后 8,847,296 B 全零，非零字节 0，熵 −0.0，sha256 `eccb12c0…6d14a0` | 【铁证】镜像字节 |
| 2. 运行时映射 | **DRAM 里没有映射，闪存里在**。段表、资源索引、代码字面量三路都没有指向尾部；但 `0x428F0000` 属于与资源前缀同一片 NOR 线性区，固件自己的拷贝例程（`0x602983df`，flag `0x101`，长度是参数）能按闪存地址读任意长度 ⇒ **可被代码读，只是没人读过**（"能读尾部"这一步是【推理】，见 2.3） | 【铁证】+【静态】+【模拟】/【推理】 |
| 3. 可用性 | 当**只读数据区**可用（自己写指针去读），当 **DRAM 缓冲/文件系统**不可用。写入后相机"能读到"的概率高的前提是：你的代码显式引用 `0x428F0000` 并用 `0x602983df` 读；官方升级包整块重写会把它清零。**需要一次真机读回闭环** | 【推理】+【模拟】 |

一句话：**文件里有、RAM 里没有、CPU 能读到**。

## 二、证据

### 2.1 容器结构与尾部内容复核【铁证】

```bash
python - <<'EOF'
import sys; sys.path.insert(0,'tools')
import oly_container as oc, struct, hashlib, math, collections
d = open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read()
for i,b in enumerate(oc.parse(d)):
    h=b.header
    print(i, hex(b.offset), hex(struct.unpack_from('<I',h,8)[0]),
          struct.unpack_from('<I',h,12)[0], hex(struct.unpack_from('<H',h,20)[0]))
pl = oc.parse(d)[1].payload
tail = pl[0x1190000:]
c = collections.Counter(tail)
print(len(tail), hex(len(tail)), sum(1 for x in tail if x),
      -sum(v/len(tail)*math.log2(v/len(tail)) for v in c.values()))
print(hashlib.sha256(tail).hexdigest())
print(hashlib.sha256(tail[:0x100000]).hexdigest())
EOF
```

```
0 0x0       0x40300000 21364672 0x100
1 0x1460000 0x41760000 27262912 0x101
2 0x2e60000 0x43160000 20971456 0x106
8847296 0x86ffc0 0 -0.0
eccb12c029bb118253bcacbe02edc93e07792826fdd27ee18d8485123e6d14a0
30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58
```

- 长度 `8,847,296 = 0x86FFC0`，正好 `0x19FFFC0 − 0x1190000`；非零字节 **0**；唯一符号 `0x00`；熵 `−0.0`（按浮点算出来是负零）。
- 前半段（前 1 MB）sha256 是空文件里那种 `30e14955…`（1 MB 全零的 sha256），与"全零"一致。
- 块 1 的 32 B **尾记录**（payload 末尾）全零；32 B **头**记录里 checksum 字段（offset 28）= `0x00000000`，即容器层没有可见的块校验值。
- 块 1 头原文 32 B：`4f451200 00000000 00007641 c0ff9f01 00010000 01010000 …`，即 addr `0x41760000`、size `0x19FFFC0`、kind `0x0101`。**头里的 size 覆盖尾部**（`0x19FFFC0`，不是 `0x1190000`），这是"更新包可能整块写尾部"的伏笔。

### 2.2 地址换算与段表：DRAM 侧没有它【静态】

- 项目口径：`RAM = 0x60021020 + (容器地址 − 0x40300020)`（只对块 0 成立）。
- 尾部起点 `0x428F0000` → **`0x62611000`**；尾部终点 `0x43160000` → **`0x62E81000`**（uncached `+0x40000000` 则是 `0xA2611000`/`0xA2E81000`）。
- `tools/execmap.py segments` 的 8 段目标全部落在 `0x60130000..0x61104000`，**没有一段覆盖 `0x62611000`**；镜像终点只有 `0x61108000`。段 7/8 是 `used_end == dst` 的 0 字节空段（`0x61100000`/`0x61104000`），与尾部无关。
- 8 段的**源地址**全在块 0 内，最远 `0x413E3000+0x4000 = 0x413E7000`；**块 1 之后没有任何段源**。
- `execmap.py holes` 的 4 个段内空洞都在 `0x60xxxxxx` 段内，与尾部无关。
- `docs/map/exec-map.md:150/214` 说"组件 0x0101/0x0106 的装载表没找到、`0x61104000` 之后没评估"——本次调查把"之后"具体到资源块：**确实没有装载表把块 1 整体搬进 DRAM**；资源块是**原地按闪存地址读**的（见 2.3）。
- 结论：【静态】层面，"DRAM 里有没有它"的答案是**没有**；`0x62611000` 落在 384 MiB DRAM 的物理范围内（om-emu 板级 `dram_size = 384<<20`，见 `refs/om-emu-main/emu/src/machine.mjs`），但没有任何装载路径往里写，读出来只可能是 memset 的零或残值。

### 2.3 资源索引与加载器：它读的是"前缀"，且可读任意长度【铁证】

资源块 payload 前 `0x7E0` 是索引区（126 个 16 B 槽，`INDEX_AREA = 0x800 − 0x20`），槽内容是
`[u32 addr, u32 size, u32 0, u32 0]`；前 70 条有效，`om-emu` 的 `index()`（`resources.mjs:82`）遇到
`!address || z1 || z2` 即停：

```bash
python - <<'EOF'
import sys,struct; sys.path.insert(0,'tools'); import oly_container as oc
pl = oc.parse(open('stock/OLY_E_120_1400_0000_0000.BIN','rb').read())[1].payload
e = [struct.unpack_from('<II',pl,i) for i in range(0,0x7E0,16)]
e = [(a,s) for a,s in e if a]
origin = e[0][0]-0x7e0
print(len(e), hex(origin), hex(origin-0x20), hex(max(a-origin+s for a,s in e)))
print(max(a-origin+s for a,s in e) == 18415584)
EOF
```
```
70 0x41760020 0x41760000 0x118ffe0
True
```

例：70 条之后的槽全是零；读出窗口最后 32 B（payload `0x7E0..0x800`）不是索引项，内容是
`14a7bda2 ccdcbfa2 c0dcbfa2 f4dcbfa2 3066bda2 15100102 05150503 12431203`
（含 `0xA2BDxxxx` 这类 uncached RAM 指针），用途未明，见第五节。

- `origin = 0x41760020`（= payload 起点），`loadAddress = 0x41760000`（= 容器头地址），完全自洽。
- 索引 extents 的终点 `0x118FFE0 = 18,415,584` **就是** `MODEL_INFO.res_len`（om-emu E120 模型值，`docs/analysis/omemu-patch-format.md`），绝对终点 `0x41760020 + 0x118FFE0 = 0x428F0000`。
- **尾部不在任何目录项里**（`tail covered = False`）；最后一个目录项 `0x424B7A00 + 4,425,216` 正好结束在 `0x428F0000`。

固件怎么读这个块（反汇编，`tools/mn10300_dis.py --base 0x60021020 --off 0x2767e0`）：

```
0x60297842  mov 0x43160000,a0     ; block 2 @ 0x43160000
0x6029784A  mov 0x400,d0
0x6029784D  mov 0x101,d1
0x60297850  call 0x602983df      ; flash→RAM copy，flag 0x101
...
0x602978ED  mov 0x41760000,a0     ; block 1 头
0x602978F3  mov d0,a1
0x602978F5  mov 0x800,d0          ; 32 B 头 + 2048 B 索引 —— 只读这么多
0x602978F8  mov 0x101,d1
0x602978FB  call 0x602983df
```

`0x602983df` 本身是个分派器（`cmp 0x101 → d0=0x1ff`、`cmp 0x103 → d0=0x3ff`；dst 按 16 B 对齐；末了 `0x6029841D call 0x60073b90`），`0x60073b90` 就是 flash→RAM 的搬运例程。**它接受任意长度**——固件只是在这里传了 `0x800`。

**这一条同时证明两件事**：
1. `0x4xxxxxxx` 闪存地址可以被 MN10300 直接寻址并由代码按任意长度读取（不是模拟器里的"文件偏移"）；
2. 固件从不读 `0x428F0000` 之后——字节在，但没有任何索引/指针引用它。

### 2.4 模拟器：能证什么、证不到什么【模拟】

**补丁层（patchLayout，`refs/om-emu-main/emu/src/fw/patch.mjs`）**——`OM_EMU_MODEL=E120`，直接调 `applyPatches`：

```
MODEL E-M10 II res_len 18415584 rom_len 21364672
0x118ffd0 ACCEPTED bytes=4 sha=96d181ba507df170
0x118ffe0 PatchRefused: tailprobe patch 0: 0x0118ffe0+4 lies outside the resource block's part the lab reads (18415584 bytes)
0x1190000 PatchRefused: tailprobe patch 0: 0x01190000+4 lies outside the resource block's part the lab reads (18415584 bytes)
```

`0x118FFE0` 正是 `res_len` 终点（绝对 `0x428F0000`）。`python tools/omemu_patch.py` 走 CLI 的结果一致：

```
1 patches (3 bytes changed; 0 main, 1 resource)      # blk 1:0x118ffd0=00112233 → JSON resource offset 18415568
0x118ffe0+4 lies outside the resource block prefix the lab reads (18415584 bytes)   # 拒绝，不写 JSON
```

**内存模型（`mem.mjs`，`initMemory(0x18000000)` 后 `ld32`）**：

```
0x41760000 FAULT Fault {"code":2,"addr":1098252288}
0x428f0000 FAULT Fault {"code":2,"addr":1116667904}   # = 尾部起点
0x4315ffe0 FAULT Fault {"code":2,"addr":1125515232}
0x61108000 read32 = 0x0
0x62611000 read32 = 0x0        # 尾部"换算后"的 DRAM 地址
0x62e81000 read32 = 0x0
```

**能证到什么**：
- om-emu 的**补丁/lab 层**刻意为"只读索引前缀"：`resprefixed` 只保留 `res_len` 前缀，所以 `0x118FFE0` 起的一切补丁被拒。**这是工具策略，不是固件边界**——同一行拒绝信息里的 "part the lab reads" 就是自认。
- om-emu 的**地址空间**里根本没有 `0x4xxxxxxx` 区域（`machine.mjs` 只映射 ROM `0x50000000+0x2000000`、DRAM `0x60000000+dramBytes`、uncached `0xA0000000`、LOW、SRAM），闪存字节只经 JS 文件缓冲进入 lab，从不经 CPU 地址。所以 `0x62611000` 读 0 **不能**当作"映射存在"的证据，它只是 memset 出来的 DRAM。
- **证不到什么**：真机运行时 `0x428F0000` 能否被普通 load/拷贝例程读到、读回的是 `0x00` 还是擦除态 `0xFF`、更新包是否真的写过尾部——这三件都必须真机读一次。模拟器在这三个问题上**没有发言权**，因为它的闪存不是 CPU 可寻址设备。

### 2.5 字面量交叉引用：没有现成指针进入尾部【静态】

- 全镜像按 4 B 对齐扫 `0x428F0000`：**0 次**。
- 按 4 B 对齐扫 `0x41760000`：0 次（上面的 `0x602978ED` 是 `fc dc 00 00 76 41` 非对齐立即数，说明按字对齐扫会漏）。
- 按 4 B 对齐扫 `0x43160000`：1 次，`@0x60297844`（块 2 加载，2.3 已验证）。
- 按每 2 B 扫 `0x41760000..0x43160000`：73,819 命中——全是 `0x42xxxxxx` 立即数巧合，**不可作为指针证据**。
- 结论：代码里**没有**任何字面量指向 `0x428F0000` 或尾部任意地址；只有 `0x41760000`（头）和 `0x43160000`（块 2 头）两个锚点。

## 三、风险与可用性判定

**把几百张缩略图写进尾部，相机能读到的概率**：

- 前提 A（必须）：你的代码（插件）自己拿 `0x428F0000` 当源地址，调 `0x602983df` 这类 flash→RAM 例程读；**或者**在真机上证明普通 `ld` 能读 `0x4xxxxxxx`。
- 前提 B（必须）：更新包/刷写流程确实把尾部写进去了。头 size 是整块 `0x19FFFC0`（含尾部），文件里尾部是 `0x00` 而非擦除态 `0xFF`，说明打包器**显式补了零**；但 updater 是按 size 全写还是只写"有效数据"未证。这是唯一需要真机读回才能区分的点：读回 `00` = 写过且可读；读回 `FF` = 该区实际从未被写（那它连"数据区"都当不了）。
- 前提 C（不需要）：不需要"装载器映射全长"。资源块本来就是原地读，不存在"整块进 DRAM"的步骤；也没有任何段/索引覆盖尾部。
- 风险 1：官方下一次固件更新会整块重写 `0x0101`（头 size 覆盖尾部），自定义数据被清零——这与"改字库/加字符串"同源，`docs/firmware/firmware-analysis.md:135` 已把它称作"现成空间"。
- 风险 2：尾部紧接块 2 头 `0x43160000`。自定义数据**绝不能越过 `0x43160000`**，且 `0x4315FFE0..0x43160000` 是块 1 的 32 B 尾记录（全零，用途未知），建议留 `0x400` 保护带。
- 风险 3：若将来做自定义更新包，容器/块校验的语义未明（头 checksum 字段为 0、尾记录全零、`MODEL_INFO.res_sha256` 只覆盖 `res_len` 前缀）。往尾部加数据**大概不**破坏官方校验（校验只看前缀），但"大概"没验证过，写包前必须先确认 updater 的校验口径。

## 四、最小真机验证方案（只读，一个插件）

目标：一次开机回答"`0x428F0000` 在真机上读得到吗、读回什么"。不改任何字节。

用现成的 FENYKL 设施（`docs/firmware/FENYKL-LOADER.md`：卡根 `FENYKL.BIN`，运行后写 `J:\FENYKL.LOG`，load base `0x60DA5000`，崩溃删文件即恢复），新插件 `tailprobe`：

```c
#include <fenykl.h>
#include <log.h>
static FENYKL_LOG_MODULE(tp, "tailprobe", FENYKL_LOG_INFO);

/* 用固件自己的 flash→RAM 例程读；ABI 见 0x602983df：a0=src, a1=dst, d0=len, d1=flag */
static void fcopy(uint32_t dst, uint32_t src, uint32_t len)
{
    register uint32_t d0 asm("d0") = len;
    register uint32_t d1 asm("d1") = 0x101;
    register uint32_t a0 asm("a0") = src;
    register uint32_t a1 asm("a1") = dst;
    asm volatile("call 0x602983df" : "+d"(d0), "+a"(a0)
                 : "d"(d1), "a"(a1) : "memory");
}

void plugin_main(void)
{
    uint8_t b[32]; int i;
    char line[3*32+1];
    fenykl_log_init(NULL);
    fenykl_log_task_start();

    fcopy((uint32_t)b, 0x428F0000u, 16);        /* 尾部起点 */
    for (i = 0; i < 16; i++) sprintf(line + 3*i, "%02x ", b[i]);
    fenykl_log_info(&tp, "tail 428f0000: %s", line);

    fcopy((uint32_t)b, 0x4315FFE0u, 32);        /* 块 1 尾记录，对照文件里的全零 */
    for (i = 0; i < 32; i++) sprintf(line + 3*i, "%02x ", b[i]);
    fenykl_log_info(&tp, "tail 4315ffe0: %s", line);
}
```

读法：
（实现注意：`sprintf`/寄存器变量绑定取决于该 SDK 的编译器；若不可用，改为手写 hex 循环或直接 `fenykl_rd32`。）
- 日志出现 `tail 428f0000: 00 00 …` → **尾部在真机闪存里、可读、是更新包写的零** ⇒ 数据区成立，可以往里放缩略图（仍受风险 1/2 约束）。
- 出现 `tail 428f0000: ff ff …` → 该区是擦除态，更新包**没写**尾部 ⇒ 需要自己写一次才能当数据区，"写"这一步是新的风险面。
- 插件无日志/相机重启 → `0x4xxxxxxx` 不能这样读（`fcopy` 路径也不可用），只能走"先把块拷到 DRAM 再读"的绕路，需另设计。

备选（更弱但零 ABI 风险）：直接 `fenykl_rd32(0x428F0000)`（SDK 里就是 `volatile` 读），代价是若该地址不可普通寻址，插件可能崩——用完删卡上文件恢复，属可接受的一次性试验。

## 五、未解问题

1. **真机尾部实际字节是 `00` 还是 `FF`**——决定"更新包是否写过尾部"。需要上面的插件读回，或一份真机 NAND/闪存 dump。
2. **updater 的写入口径**：按块头 size 全写、还是只写索引可达前缀？`0x0101` 头 size 覆盖尾部，但 updater 是否信任这个 size 未反汇编核对。
3. **普通 `ld` 能否直接读 `0x4xxxxxxx`**：固件自己走 `0x602983df`→`0x60073b90`，说明有一条正规路径，但普通 load 的可用性（总线等待/缓存属性）没验证。
4. **块 1 的 32 B 尾记录用途**：全零，`0x4315FFE0..0x43160000`；官方工具是否校验它，未知。
5. **`0x61100000/0x61104000` 两个空段**（`docs/firmware/FIRMWARE-ANALYSIS.md:230/243/257`，`docs/map/mem-regions.md:318`）与资源块的关系仍未明——它们不指向尾部（尾部换算地址是 `0x62611000`），但"0x61104000 之后未评估"这句话本报告只回答到"没有装载表覆盖资源块尾"。
