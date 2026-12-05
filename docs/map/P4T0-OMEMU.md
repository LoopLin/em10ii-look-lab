# P4T0 钩子执行路径：om-emu 与静态调用图评估

- 任务：t43（P4.1 / P4T0 只读评估）
- 日期：2026-11-23
- 对象：`build/P4T0.BIN`（钩点 `0x604F8F4E`，桩 `0x605F2610`）与 `stock/OLY_E_120_1400_0000_0000.BIN`
- 范围：只读分析。未改固件、未构建、未刷机、未写卡、未推送。模拟器为 refs/om-emu-main（E120 / `E-M10II`）。
- 证据分级：真机 / 模拟 / 静态已证 / 静态推断 / 推理。本文所有「模拟」结论只在 om-emu E120 + 本场景成立，不等于真机。

## 0. 结论（四问）

1. **Q1：E120 的 still 拍照在 om-emu 里不走固件 APP1 装配链。** 相机模型用 S-RECFILE 的 lab 替身直接合成 JPEG（`P1010001.JPG`，20,891 B，无 EXIF），固件侧的记录/EXIF 路径不在环上；`0x604F8F4E` 与 5 个调用点命中 **0**。把 T0 补丁叠进模拟器后重跑同一拍摄序列，JPEG 照旧写出，而桩的副作用 **CTRL=0、SENT_COPY=0、EXIF 记录区仍是填充点** ⇒ 钩子/桩一次都没进入。这是**副作用级**证据（不依赖 trace），证据等级 **模拟**（E120 替身路径）。
2. **Q2：可以直接 CPU 调用 `0x604F8F4E`，但不等于它会在拍照时被调到。** 用 `lab.call` 以反汇编记法（`D(a)=0x50000000+(a-0x60021020)`）传帧 `[0xF0,0x84]` 调用 T0 版本：桩完整执行，写 `CTRL=0x02010001`、EXIF 记录 `T0 V=DEADBEEF S=0001 G=1 E=02 M=80 O=0 P=0 R=00 …`；第二次调用只增 `S=0002` 不再探测（READ_DONE 防重入生效）；第三次以 `a0=0` 调用时先写 `S=0003`、随后在 stock 续体 `0x604F8F68` 因空指针 fault（说明桩本身不改调用约定）。可证：入口可执行、帧/ABI 与桩逻辑在模拟器自洽、失败回退（E=02）不写图像。不可证：仍拍路径会经过它；真机 fileif/挂载语义；EXIF 数值在真机有效。
3. **Q3：静态上「still JPEG 必然经过 5 个调用点之一」不成立。** 5 个调用点全在「某个 flag word == 0 才调用」的条件分支里，分属 4 个函数（`0x604ED5D9` / `0x604F0D23` / `0x604F8D3D` / `0x604FD552`），**这 4 个函数在 10 条用例的可达集里一个都没有**；`0x604F8F4E` 自己之所以出现在 still_write/full_press 的 reach 里，是因为它是 t8 定义的 **root 本身**，不是从快门路径反向推出来的。装配器的 25 个调用者全在 `0x6028xxxx` 页，也不在 10 用例可达集。证据等级：**静态已证**（可达性/条件）+ **静态推断**（“属 JPEG/记录子系统”）。
4. **Q4：H1（「钩子没执行」）在 om-emu 内置信度高，但不能外推到真机。** om-emu 的 0 命中是替身路径的必然结果：lab 自己编码 JPEG、文件请求由 HLE/原生答，固件 APP1/EXIF 链没有理由运行；真机上固件大概率自己装配 APP1（否则不会有 EXIF），所以「换到真机也不执行」目前**没有证据**。缺的关键证据只有两类：真机对 `0x604F8F4E`（或 5 个调用点）的一次实机轨迹/补丁自证；或 libsim 以真实 fileif + 相机记录链接管（现在 libsim 是 mock，见 t39 F8）。

## 1. 方法与环境

- 模拟器：`refs/om-emu-main`，模型 E120（E-M10 II），`no_browser: true`、`idle: 'off'`、`a15: 'on'`、`device: 'tft'`、`debug_api: true`。
- 拍照序列（照抄 `emu/test/test_storage.mjs:470-474`）：`WAIT:100` → `s1` down → `s2` down → `WAIT:700` → `s2` up → `s1` up；随后 idle 3 s 让写卡完成。
- 指令级观察：`sim.m.setExecTrace(fn, {mode:'native'})`（`setForceHelper(true)`，每条指令进 `step()` 前回调）。
- **trace 的盲区（实测）**：`lab.call` 内部不触发 exec trace（575 条指令、目标 pc 命中 0），因为 `hle.call` 走 `sim.run` 的另一条循环。⇒ 判断「钩子是否被进入」不能只看 trace，必须看副作用。
- T0 补丁叠加：从 t39 的 37 段 / 999 B diff 生成 `OM_EMU_PATCH` 文件 `.tmp/t43/t0_patch.json`（`{block:"main", decoded_body_offset, before, after}` × 37）；只在内存里叠加，**未落盘任何新固件**，`build/P4T0.BIN` 与 `stock/` 均未被改。
- 地址口径（易错）：`lab.call` 要传 **反汇编记法** `D(a)=0x50000000+(a-0x60021020)`。直接传 `0x60xxxxxx` 会进入错误地址（表现为停在 SCPU 命令 `0x6007F104`、`fault=7` 指令上限）。
- 帧（从被调函数自己的 `ret [regs],size` 反解）：`0x604F8F4E` = `[0xF0,0x84]`（mask `0xF0` = d2/d3/a2/a3；`size=0x84`）；`0x6056556D` = `[0xA0,0x0C]`；`0x6090B175`（访问器对照）= `[0x00,0x00]`。

## 2. Q1：still 拍照路径

### 2.1 无补丁（stock）

一次完整拍摄，14,948,921 条指令；`storage.files` 记录 1 张：

| 项 | 值 |
| --- | --- |
| 文件 | `C:\DCIM\100OLYMP\P1010001.JPG`，20,891 B |
| 在用 stand-in | **S-RECFILE**、S-SDCARD、H-FILEINIT、H-FILECLBK、S-SDHOST、S-SDPOWER |
| `0x604F8F4E`（APP1 装配器） | **0** |
| 5 个调用点（0x604ED7C0/0x604ED847/0x604F0D96/0x604F8DF8/0x604FD5C4） | **0 / 0 / 0 / 0 / 0** |
| `0x6056570C` fopen / `0x605649BB` fread / `0x60564832` fclose | **0 / 0 / 0** |
| `0x6056556D` get_media_status | 109 |
| `0x60565346` mount | 0 |

解释（静态已证 + 模拟）：E120 在 om-emu 里没有 `recorder`（`src/fw/facts.mjs:2799`：recorder 只在 E143/E146/E147/E144/E148 上），`write_picture()` 因此走 `fileif_picture()`；lab 用 `jpeg.mjs` 自己编码一张图，把字节直接交给 S-RECFILE 替身落卡。固件的记录/EXIF 生成不在环上，`get_media_status` 的 109 次来自状态查询，不代表 APP1 路径。

### 2.2 叠加 T0 补丁（同一拍摄序列）

16,561,358 条指令，JPEG 照旧写出（同路径同大小）；桩的副作用：

| 地址 | 含义 | 值 |
| --- | --- | --- |
| `0x605F2A00` | SENT_COPY | `00 00 00 00`（未被复制） |
| `0x605F2A04` | CTRL（低16=ENTRY，bit16=READ_DONE，bit24=E） | `00 00 00 00` |
| `0x61894CA4` | EXIF 记录 64 B | 全是填充点 `.` |

⇒ **钩子没有被进入**。这条证据不依赖 trace，也不受 `lab.call` trace 盲区影响；钩 `0x604F8F4E` 一旦执行，桩必然先写 CTRL，无法静默。

## 3. Q2：直接 CPU 调用 `0x604F8F4E`

| 试验 | 调用 | 结果 |
| --- | --- | --- |
| stock + `a0=0` | `lab.call(D(0x604F8F4E), {a0:0}, null, [0xF0,0x84], 2e6)` | 进入函数，在 `0x604F8F68` 因读空指针 fault=2（续体需要有效 a0） |
| T0 + `a0=0x61894C90`（EXIF UserComment 区） | 同上 | 桩执行完：返回 `d0=0x1c`，`CTRL=0x02010001`，记录 `T0 V=DEADBEEF S=0001 G=1 E=02 M=80 O=0 P=0 R=00 C=0000 D=P4T0` |
| 第二次（`a0=heap`） | 同上 | `S=0002`，记录被重写但**不再探测**（READ_DONE 防重入） |
| 第三次（`a0=0`） | 同上 | 先写 `S=0003`，随后 stock 续体 `0x604F8F68` fault=2 |

读法：`E=02` 是「A..F 六条 fopen 全失败」的失败回退；`M=0x80` 是媒体状态字（模拟器里未挂载）、`O=0`（未打开）、`R=0`（未读）。桩没有改写被调函数的返回约定（`d0=R+0xBC` 复刻 stock 的后两条算术），所以 `a0=0` 时仍和 stock 一样在续体崩——这不是桩的缺陷，是调用上下文本来就不成立。

**能证明**：钩点可执行；桩在模拟器里能完整跑通探测/记录/防重入/失败回退；帧与寄存器保存和 stock 约定一致；失败时不会去写图像或卡。
**不能证明**：still 路径会调用它；真机的 fileif、挂载状态、EXIF 语义与数值；桩在真机上不会被中断/重入以外的并发路径撞上。

## 4. Q3：5 个静态调用点

| 调用点 | 所在函数 | 函数大小 | 入度 | 调用条件（原样） | 10 用例可达 |
| --- | --- | --- | --- | --- | --- |
| `0x604ED7C0` | `0x604ED5D9` | 727 B | 15 | `mov (16,SP),a0; movhu (a0),d0; cmp 0,d0; bne 0x604ED7C7` | 否 |
| `0x604ED847` | `0x604ED5D9` | 727 B | 15 | 守卫在 `0x604ED83A`（同形） | 否 |
| `0x604F0D96` | `0x604F0D23` | 147 B | 0 | `mov 0xe,a2; add a3,a2; movhu (a2),d0; cmp 0; bne 0x604F0D9D`，a0=a3 | 否 |
| `0x604F8DF8` | `0x604F8D3D` | 364 B | 9 | `mov 0xe,d2; add a3,d2; movhu (a0),d0; cmp 0; bne 0x604F8DFD`，a0=a3 | 否 |
| `0x604FD5C4` | `0x604FD552` | 237 B | 6 | `mov 0xe,d3; add a3,d3; movhu (a0),d0; cmp 0; bne 0x604FD5C9`，a0=a3 | 否 |

- 五处的共同语义：**记录上下文里的某个 flag word 非 0 就跳过装配**；即「只有在没有现成 APP1/记录时才会装配」。这正是「每张 JPEG 只装配一次」的写法，但它是条件路径，不是快门主干。
- `0x604F8D3D` 自身含 2 个间接调用站点（`docs/map/indirect-calls.json`），其余 3 个函数没有站点。
- **可达性**：用 `tools/decision_surface.py` 的 `build_graph` / `load_indirect` / `reach_from` 对 10 条用例逐一重算，上述 4 个函数**全部不可达**。`0x604F8F4E` 只在 still_write / full_press 的可达集里出现，因为 t8 把它列为 still_write 的 root（root_functions 还有 `0x60564832` fclose、`0x605648AF` fwrite、`0x605649BB` fread、`0x6056570C` fopen）——这是**定义**，不是从快门调用链推出来的证据。
- **上游**：装配器有 25 个调用者函数，全部落在 `0x6028xxxx` 页（如 `0x60283699` 226 B×2、`0x60288DE7` 168 B×2、`0x60289163` 126 B×2、`0x6028DFEF` 503 B），共 28 个 call target，**没有一个在 10 用例可达集**。
- **注意 callgraph 漏记**：`.tmp/callgraph.json` 对 target=`0x604F8F4E` 记录 0 条（同 t39 的 F6），而静态扫描能确认 5 条直接 call；因此不能用「callgraph 里 0 callers」推断「没人调用」。

结论：静态无法证明 still JPEG 必然经过这 5 个之一；能站住的说法是「装配器是 `0x6028xxxx` JPEG/记录子系统的一个记录装配函数，5 个显式调用点都在 10 用例可达集之外」。still_write 把装配器列为 root，当前证据不足以把它改成「快门路径可达」。

## 5. Q4：H1（钩子没执行）的置信度

| 层面 | 判断 | 依据 |
| --- | --- | --- |
| om-emu E120 / 本场景 | **高**：钩子确实没执行 | 副作用级：T0 补丁下 CTRL 仍为 0、EXIF 未写；且 lab 替身路径根本不产出固件 EXIF |
| 同一机型 / 其他场景 | 中：只说明「这些场景里也没走到」 | t6 的动态轨迹（837 站）从未进入 `0x604F8F4E`；但 t6 场景不覆盖完整拍摄写卡 |
| 真机 | **未证**：不能外推 | 真机没有 lab 替身，固件必须自己生成 APP1/EXIF；「0 命中」是替身的产物 |

**还缺的一条证据**：真机上的一次实机轨迹（或补丁自证：桩在真机 EXIF 里留下 `DEADBEEF`），或者 libsim 以真实 fileif + 相机记录链运行（当前 libsim 是 mock，`build/P4T0.sim.json` 明说 4 条 call 的 disp32 被改指桩区尾 mock；见 t39 F8）。

## 6. 不能证明什么

1. 不能证明 P4T0 补丁在真机会被执行、或不会崩——WORK-LAW §5：om-emu 的结论不作「补丁会不会被执行/会不会崩」的证据。
2. 不能证明真机 still 路径不经过 `0x604F8F4E`：om-emu 的 0 命中来自替身，不是固件行为。
3. 不能证明 `0x604F8F4E` 就是 APP1 装配器：它按记录上下文装配记录（`0x6028xxxx` 调用者、`movhu d0,(18372,a0)` 等），与 t38 的「APP1 装配」一致，但名称仍属静态推断。
4. 不能证明 10 用例可达集之外就没有拍照路径：可达集是静态下界，未展开的间接边（`0x604F8D3D` 的 2 个站点等）和 HLE/运行期派发都可能补上路径。
5. 不能证明 A..F 六候选在真机的挂载/盘符语义：模拟器里 `get_media_status=0x80`（未挂载），六条 fopen 全失败，这是「未插卡」的合理表现，不是盘符枚举的真机验证。

## 7. 复现

```bash
# 1) stock still 场景（trace 计数）
node .tmp/t43/still_probe2.mjs

# 2) 叠加 T0 补丁的 still 场景（副作用判定）
OM_EMU_PATCH=.tmp/t43/t0_patch.json node .tmp/t43/probe10.mjs

# 3) 直接 CPU 调用（stock / 补丁后）
node .tmp/t43/probe5.mjs        # 入口可执行性
OM_EMU_PATCH=.tmp/t43/t0_patch.json node .tmp/t43/probe6.mjs   # 桩副作用 + 防重入

# 4) 5 个调用点与可达性
python .tmp/t43/q3.py           # enclosing / 守卫 / 调用者
```

产物（只读快照，均未改动）：

| 文件 | 大小 | sha256（前 16） |
| --- | --- | --- |
| `build/P4T0.BIN` | 69,599,232 | `67d46564a2368a93` |
| `stock/OLY_E_120_1400_0000_0000.BIN` | 69,599,232 | `ff9d302318ecf6e0` |
| `docs/map/P4T0-AUDIT.md` | 26,523 | `c684404653913236` |
| `.tmp/t43/t0_patch.json` | 37 段 diff | 内存叠加用，不落固件 |
