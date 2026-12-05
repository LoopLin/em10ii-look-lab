# om-emu 补丁格式：我们的 `blk N:0xOFF=HEX` 如何映射

> 结论：**偏移是 identity（同一个数）**。om-emu 打补丁的对象不是 `loadImage()` 返回的 23,033,124 字节运行期镜像，而是它解包后的原始块：main 21,364,672 字节、resource 前缀 18,415,584 字节。我们的 `oly_container` 解出的 payload 与 om-emu 的 unpacked 块**逐字节相同**，所以文本补丁的 `OFF` 原样写进 JSON 即可。
>
> 日期：2026-11-22。样本：E120 原厂 `stock/OLY_E_120_1400_0000_0000.BIN` 与 `.tmp/m1b.patch`（M1b 自制包，71 条）。

## 1. 为什么 `loadImage()` 不能用来查 `old`

om-emu 的补丁流程（`refs/om-emu-main/emu/checks/lib/env.mjs patchedFirmware()`）：

1. 读原始容器，按块解包 → `blocks.main`；
2. 对 `blocks.main` 调用 `applyPatches()`（`refs/om-emu-main/emu/src/fw/patch.mjs`），逐字节比对 `old`；
3. 之后才 `expandImage()`（`refs/om-emu-main/emu/src/fw/expand.mjs`）生成运行期镜像。

`loadImage()` 返回的是第 3 步之后的镜像：

- `expand()` 只就地解 `olycompress` 容器；E120 的 main 块里没有该 magic（**解扰后重扫仍为 0**，不是密文所致），所以这一步不改字节；
- `relocate()` 把 board 的 preload 行复制到运行期偏移，数组从 21,364,672 长到 23,033,124（多 1,668,452 字节）。

因此 `.tmp/omemu_main.bin` 的前 21,364,672 字节与 stock 在 `0x112ffc0` 就开始不同；拿它查 `old` 必然 `PatchRefused`。用户最初看到的“两个偏移空间不同”是**对象拿错了**，不是映射不存在。

## 2. 逐字节证据

| 对象 | 长度 | sha256 |
|---|---:|---|
| `stock/OLY_E_120_1400_0000_0000.BIN`（容器） | 69,599,232 | `ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052` |
| 我们 `oc.decode(blocks[0].payload)` | 21,364,672 | `309682c05a96d3079ebcae598169d487fea7f8b2531d8ae99445d63e80ea7a39` |
| om-emu `unpacked/E120/...blk00000000.OE.0100.bin` | 21,364,672 | `309682c05a96d3079ebcae598169d487fea7f8b2531d8ae99445d63e80ea7a39` |
| 我们 block1 payload | 27,262,912 | `9060299579236c099ec3f318d186cddab004f27eb373b1e6da75e72c4e08179b` |
| om-emu `...blk01460000.OE.0101.bin` | 27,262,912 | `9060299579236c099ec3f318d186cddab004f27eb373b1e6da75e72c4e08179b` |
| resource 前缀（`MODEL_INFO.res_len` = 18,415,584） | 18,415,584 | `f12ebf2598496f11bfdecff105f933a9f60c2cfff6a479258e9c6c34cb9236f0` |
| `.tmp/omemu_main.bin`（`loadImage()`） | 23,033,124 | `179b0169c9ae28474eb25346c940c459be0911117b5baa0cab12cfafe17cc47f` |

解码本身也相同：om-emu 的 `PERM = [1,3,0,2,6,4,7,5,11,10,9,8,13,14,12,15]`、`out[k]=src[PERM[k]]^0xFF`，与 `oly_container.DECODE_ORDER` 一字不差。没有第二层置换、XOR 或移位。

## 3. 映射函数

```python
def map_offset(block, our_offset):
    # block 0 -> "main", block 1 -> "resource"
    return our_offset          # identity
```

限制：main 只到 21,364,672；resource 只到 18,415,584（om-emu 的 `patchLayout` 用 `MODEL_INFO.res_len` 截断，虽然后面还有约 8.8 MB 文件内容）。block 2（kind 0x106，20,971,456 B）om-emu 根本不加载，本工具直接拒绝。

## 4. 自检（≥1000 随机偏移）

```text
python tools/omemu_patch.py --selftest
selftest: base ff9d302318ecf6e06c0b31c181fc6a185e93623e819749db31cec7977fa92052
selftest: main  21364672 bytes sha256 309682c0...
selftest: res   27262912 bytes sha256 90602995...
selftest: block 0 (main): 1000/1000 random offsets byte-identical to om-emu's unpacked file
selftest: block 1 (resource): 1000/1000 random offsets byte-identical to om-emu's unpacked file
selftest: 240 synthetic text patches -> JSON: all old bytes verified, all new bytes applied (block counts: 192 main, 48 resource)
selftest: out-of-range / unloaded-block patches are refused as om-emu would
selftest: PASS
```

自检同时用 240 条合成文本补丁走了一遍 `old` 校验 + `new` 应用，并确认越界/未加载块会被拒。

## 5. 转换器用法

```bash
python tools/omemu_patch.py <our.patch> <out.json>
# 例：
python tools/omemu_patch.py .tmp/m1b.patch .tmp/m1b.omemu.json
```

输出：

```json
{
  "tool": "tools/omemu_patch.py",
  "model": "E120",
  "main_sha256": "309682c0...",
  "resource_prefix_sha256": "f12ebf25...",
  "patches": [
    {"block": "main", "offset": 1625572, "old": "...base64...", "new": "...base64...", "label": "blk 0:0x18cde4"}
  ]
}
```

- `old` 从 **stock 解包块** 现场查，不从输入补丁里抄；`new` 用文本里的 HEX。
- 输入必须是 stock→target 的补丁。若补丁的 base 不是 om-emu 认的 stock，`old` 对不上，om-emu 仍会拒。
- 输出里两个 sha 只作可追溯性注记，om-emu 不读。
- 不重打 `.BIN`、不改校验和；它只生成 overlay。

M1b 转换结果：71 条（55 main / 16 resource），2,879 字节变化；把 overlay 应用到 stock 后：

- main sha256 `d20c80d955eade5abc16ee342f3a9a978e5de2ba11d5c9eb553e0e7f5077d37a`
- resource 前缀 sha256 `04f077eaef8c7e078af1a183c897a365be6c0c10ac50f3d2d5de30710951b549`
- resource 全文件 sha256 `e02cd71472df96870e80241fd45d254ca62b6f131e4480c261f187ea438cdde6`

与 `build/M1b_marker.BIN` 的两个 payload 完全一致。

## 6. M1b 在 om-emu 里的实测四个数

命令：

```bash
OM_EMU_PATCH=G:/em10fw/.tmp/m1b.omemu.json \
HIT_PCS=0x60479A2B,0x60672C58 \
HIT_OUT=G:/em10fw/.tmp/m1b_hits.json \
node tools/emu_pc_hits_patch.mjs
```

| 项 | 值 |
|---|---|
| `applyPatches` | **applied 71**，2,879 字节；**没有 `PatchRefused`** |
| `0x60479A2B` 命中 | **0** |
| `0x60672C58` 命中 | **0** |
| 模拟结局 | **没有崩**：`booted state=0x108`（拍摄界面），**没有重启**；400 次 pump 全部停在 `0x8a100007` |

原始输出（`.tmp/m1b_run.log`）：

```text
patched: {"applied":71,"bytes":2879,...}
booted state=0x108
{"pcs":["0x60479a2b","0x60672c58"],"total":400,"counts":{"0x8a100007":400},"state":"0x108"}
```

### 400 个 `0x8a100007` 是工具假象，不是命中

`tools/emu_pc_hits_patch.mjs` 每轮 `idle_slice()` 后检查 `M.lastStop().kind === 'break'`，然后读 `PC`（`getRegs()[9]`）。但：

- 每次 `idle_slice` 的最后一个动作是 clock 的 `run_to_event → cpu_store`，它写 stub 并执行一次 `step()`；
- `machine.mjs step()` 开头无条件把 `lastStop` 置为 `{kind:'break', code:0}`；
- 于是每轮都“看到 break”，PC 是 store stub 的下一条，观测值恒为 `0x8a100007`，正好 400 轮。

而且 `M.setBreakpoints(PCS)` 也活不过第一次 HLE continue：`sim.run([...stops])` 会 `break_at(stops)` 重置断点表。**不加补丁的原厂对照跑出完全相同的 400×`0x8a100007`、state 0x108**（`.tmp/m1b_control_hits.json`），证明与补丁无关。

### 覆盖率证明 hook 根本没执行

通过 `machine:{coverage:{mark(pc){...}}}` 打开“每解码一个 PC 就标记”（`cpu.mjs` 的 `CV(pc)`）：

- 只按 s1：进入 0x604xxxxx，最高到 `0x6045a7b0`；两个目标 PC 都没出现。
- 完整按快门（s1 down 150 ms → s2 down 700 ms → s2 up → s1 up 1000 ms）：最高到 `0x606f8ce0`，但 `0x60479A2B`、`0x60672C58` 仍未出现；`0x61894CA0` 的 16 字节 EXIF 区读回全 0，没有 `M1B!`。

所以：**补丁本身被 om-emu 接受并正确应用，但 om-emu 的 HLE 相机路径不执行 M1b 的 SU hook**。M1b 在 om-emu 里既没有复现标记，也没有复现重启。这不是转换器失败。

试过 `control camapp 2`（原生组件路径），本 harness 里启动即失败：`RuntimeError: GDB mfea00000,800: E14`；未继续。

## 7. 局限

- 只覆盖 E120 的 main 块与 resource 前缀；resource 尾部（18,415,584 之后）和 block 2 不归 om-emu 加载。
- 只做文件偏移，不做 RAM 地址换算；现有 `.omemu.json` 里的 `label` 只是注记。
- 不重打容器、不更新校验和；要上真机仍需走原有打包流程。
- 输入补丁必须以 om-emu 的 stock 为 base；从别的 base 生成的 diff 需要先 rebase。
- 常量（长度/sha/model）按 E120 写死；换机型要改 `tools/omemu_patch.py` 顶部。
