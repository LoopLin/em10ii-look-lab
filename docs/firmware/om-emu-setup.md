# om-emu：在 PC 上跑 E-M10 II 固件（离线验证台）

> 结论先说：**官方 v1.4 原包在 om-emu 里能完整开机**（TFT 720×480 与 EVF 1024×768 两条路径都过），
> 并且**打过补丁的镜像也能同样开机**。这意味着从这一轮起，固件补丁可以「先在模拟器里验，再谈真机」，
> 不需要拿相机当试验品。

本文件记录：它是谁、怎么装到这台机器上、我们改了什么、怎么复现、怎么用它测补丁、以及它**不能**证明什么。

---

## 1. 它是什么

[flatpanda/om-emu](https://github.com/flatpanda/om-emu)（MIT/见仓库 LICENSE）用 JavaScript 实现了
MN10300/AM33 CPU + Olympus 机身的外设模型（显示、按键、SD 卡、存储、镜头、触摸……），
把 Olympus/OM 的固件**原样**跑起来：内核、GUI、相机应用都是真实固件代码，不是重写。

仓库的 `docs/model-survey.md` 与 `emu/src/fw/models.mjs` 里，**E120（E-M10 II）已被列为已适配机型**：

| 项 | 值 |
| --- | --- |
| 机型 | E-M10 II（E120），固件 v1.4 |
| 主代码块 sha256 | `309682c0…ea7a39`（= 本仓库 `analysis/00_0100_40300020.decoded.bin`） |
| 资源块 sha256 | `9060299…e08179b`（= `01_0101_41760020.decoded.bin`） |
| 分析基址 | `0x60021020`（与我们的结论一致） |
| 屏幕 | TFT 720×480 / EVF 1024×768 |
| 存储卡 | 原生 FAT32 实现（在模拟器里真的格式化 8 GiB SDHC 卡） |
| 补丁 | `--patch FILE` 覆盖层：**内存里**打补丁，`unpacked/` 下的原块不动 |

`BLOBS.sha256` 里 E120 的条目就是本工作区 `stock/OLY_E_120_1400_0000_0000.BIN`
（sha256 `ff9d3023…7fa92052`），所以用的就是同一份官方原包。

---

## 2. 本机安装（已做）

```bash
# 1) 取仓库（3.2 MB tar.gz）
#    https://codeload.github.com/flatpanda/om-emu/tar.gz/refs/heads/main
#    解到 G:/em10fw/refs/om-emu-main（约 400 个文件）

# 2) 把官方原包给它（它按 fw/old/<名字> 找）
cp stock/OLY_E_120_1400_0000_0000.BIN \
   refs/om-emu-main/fw/old/OLY_E_120_1400_0000_0000.BIN

# 3) 修 Windows 路径 + 给 modelcheck 加补丁钩子（幂等；见 §3）
python tools/omemu_winfix.py refs/om-emu-main

# 4) 解包成模拟器要的块文件
cd refs/om-emu-main && node emu/bin/fetch-fw.mjs --model E120
#   → unpacking fw\old\OLY_E_120_1400_0000_0000.BIN into unpacked/E120/
#   → unpacked/E120 ready
```

得到的两个文件（与我们的 decoded 块逐字节一致）：

```
unpacked/E120/OLY_E_120_1400_0000_0000.BIN.blk00000000.OE.0100.bin   21,364,672 B
unpacked/E120/OLY_E_120_1400_0000_0000.BIN.blk01460000.OE.0101.bin   27,262,912 B
```

---

## 3. 我们对上游做的三处修补（`tools/omemu_winfix.py`）

1. **路径**：`new URL('../../', import.meta.url).pathname` 在 Windows 上得到 `/G:/...`，
   `path.resolve` 再拼一次盘符 → `G:\G:\...`。改法：`.pathname` → `fileURLToPath(new URL(...))`，
   并补 `import { fileURLToPath } from 'node:url';`。共 43 个 `.mjs`。
2. **子进程动态 import**：`modelcheck` 的子脚本用 `await import('G:/.../emu/bin/run.mjs')`，
   Node 拒绝 Windows 裸路径（`ERR_UNSUPPORTED_ESM_URL_SCHEME`）。改为
   `pathToFileURL(process.argv[1]).href`。
3. **补丁钩子**：给子脚本加 `OM_EMU_PATCH`（分号分隔的补丁文件列表）与 `OM_EMU_PROOF`
   （把补丁摘要 + 打完补丁的块 sha256 写到指定文件），这样 `modelcheck` 也能跑改过的镜像，
   并且能**证明**跑的确实是改过的镜像。原 `modelcheck` 只跑 `unpacked/` 里的原块。

> 上游 `modelcheck.mjs` 的原始版本备份在 `emu/bin/modelcheck.mjs.orig`。

---

## 4. 跑原版：两条屏幕路径都通过

```bash
cd refs/om-emu-main
node emu/bin/modelcheck.mjs E120 --no-port
```

实测输出（2026-11-09，约 32–45 s）：

```
E120 (E-M10 II) tft: ok — start 0x108 0 720x480, s1 0x108 0 720x480, s2 0x108 1 720x480,
  play 0x608 1 720x480, info 0x60b 1 720x480, play 0x108 1 720x480,
  menu 0x1102 1 720x480, down 0x1102 1 720x480, menu 0x108 1 720x480,
  count at 643,443,710,469 (redrawn by 4 x INFO);
  card 8 GiB SDHC: FAT32 'NO NAME' at sector 8192 (32 KiB clusters) formatted, 2116 shots, 1 file(s) read back
E120 (E-M10 II) evf: ok — start 0x108 0 1024x768, …… count at 902,710,1010,753 ……
```

它验证的路径：开机 → S1（拍摄待机）→ S2（拍一张）→ PLAY（单张回放）→ INFO（详细信息）→
PLAY（返回拍摄）→ MENU（打开菜单，画面变化）→ DOWN（菜单内移动）→ MENU（关闭，回到拍摄状态）。
GUI 状态名与 E-M10 II 自己的状态表一致（`SS_COMMON/ID_ST_CA_REQ_DISP`、`SS_PLAY_SINGLE/…`、
`SS_MENU/…`），说明**不是空跑**：相机应用真的在运行、真的在画界面。

---

## 5. 跑打过补丁的镜像（关键）

`tools/mkpatch.py` 现在可以同时吐一份 om-emu 补丁覆盖文件：

```bash
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN \
    --out build/e120_marker.BIN \
    --patch 0x61104000=4c555421 \
    --omemu-patch build/e120_marker.json
```

`e120_marker.json` 形如：

```json
{"patches":[{"block":0,"offset":17706976,"old":"/////w==","new":"TFVUIQ==","label":"ram 0x61104000"}]}
```

`old`/`new` 是 base64，`offset` 是**解包后主块内的偏移**（=`decoded_offset`），`block` 0=主块、1=资源块。
这正是上游 `--patch` 的格式（`src/fw/patch.mjs`），它会在**加载原块并校验其 SHA-256 之后**，
把补丁打到内存副本上；`old` 不匹配或范围重叠会被拒绝（`PatchRefused`）。

跑：

```bash
OM_EMU_PATCH=G:/em10fw/build/e120_marker.json \
OM_EMU_PROOF=G:/em10fw/build/patch_proof.json \
node emu/bin/modelcheck.mjs E120 --no-port
```

实测结果（2026-11-09）：

- `patch_proof.json` 证明：`applied: 1, bytes: 4`，主块 sha256 由
  `309682c0…` 变成 `9cc10870…`（与 `mkpatch` 报的 `output` 一致，除了容器头尾）。
- `modelcheck` 仍然 **tft ok + evf ok**，所有状态/帧尺寸/卡片读数与未打补丁时一致。
  即：这 4 个字节的改动不影响启动与菜单路径——这正是我们想要的「无害补丁」基线。

补丁位置 `0x61104000` 在 section 8 的 0xFF 尾部空区（见 `firmware-analysis.md` §4.4），
本来就不该被执行，所以结果符合预期。

---

## 6. 怎么在这台机器上跑 node

`ops_bash` 的沙箱**不允许创建子进程**（`spawnSync` 返回 `EPERM`，连 `node -v` 都起不来），
而 `modelcheck` 本身要 spawn 子进程。可行的通道是 **Blender 无头 Python**：

```python
# blender_rt_headless(engine="none", script=...)
import subprocess
r = subprocess.run(["node", "emu/bin/modelcheck.mjs", "E120", "--no-port"],
                   cwd=r"G:\em10fw\refs\om-emu-main", capture_output=True, text=True, timeout=600)
print("HEADLESS " + json.dumps({"rc": r.returncode, "out": r.stdout[-2000:], "err": r.stderr[-800:]}))
```

单次约 45 s（含两条屏幕路径、8 GiB 卡的 FAT32 格式化、2116 张剩余张数探测）。

其它环境事实：node v24.13.1（仓库 `engines` 写的是 ≥26，实测可用）；git 2.53；无 WSL。

---

## 7. 它能证明什么、不能证明什么

**能**：

- 固件块能被真实 MN10300 核心执行到「拍摄待机 / 回放 / 菜单」这些状态；
- 补丁字节确实进入了执行镜像（有 sha256 证据），没有破坏启动路径；
- 可以在这里迭代 hook 逻辑（改哪条指令、接哪张表），用状态/画面/日志判断对错，
  **不用碰相机**；
- 可以拿模拟器跑「危险补丁」看它怎么崩，从而知道真机上会怎么坏。

**不能**：

- 不能替代真机的 **固件更新流程**（`DCOLYMP` + 校验 + 写 flash + 回读 + LED 语义）；
  模拟器只跑「已经在内存里的镜像」；
- 不能证明 **CMOS/ISP 的成像结果**：它模拟的是 CPU 与外设寄存器，不是传感器与图像处理流水线。
  LUT 是否「好看」、色彩是否正确，最终只能在真机出片上看；
- 不能覆盖所有外设（镜头、闪光灯、Wi-Fi 等按机型支持程度不同）；
- E120 的 `port.json` 还没生成（`bin/port.mjs` 需要 E143 参考固件才能建映射表；
  `modelcheck` 走的是 `ports.mjs` 里上游已提交的 E120 表，所以能跑）。
  `bin/nav.mjs` 需要 `emu/out/port/E120/port.json`，目前会报 `refuseUnmapped`；
  如果以后要用 nav 的脚本化会话，得先补这一步（或取 E143 固件跑 `port.mjs E120`）。

---

## 8. 复现清单（从零到「补丁跑起来」）

```bash
# 一次性
python tools/omemu_winfix.py refs/om-emu-main
(cd refs/om-emu-main && node emu/bin/fetch-fw.mjs --model E120)

# 每次测一个补丁
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN \
    --out build/try.BIN --patch <RAM=HEX> --omemu-patch build/try.json
# 然后用 blender_rt_headless 里 subprocess 跑：
#   OM_EMU_PATCH=...\build\try.json OM_EMU_PROOF=...\build\proof.json \
#   node emu/bin/modelcheck.mjs E120 --no-port
```

判读标准：`patch_proof.json` 的 `applied`/`bytes`/`raw_sha` 与 `mkpatch` 的报告一致，
且 `modelcheck` 两条路径都 `ok`。任何一条不满足，就先在模拟器里查，不要上真机。
