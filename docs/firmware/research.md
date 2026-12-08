# 调研笔记：奥林巴斯机内 LUT / 胶片模拟的可行路线

记录时间：2026-11-09。对象是 E-M10 Mark II，但下面大部分内容对全系奥林巴斯通用。

---

## 一、先搞清一件事：能不能不改固件就实现

不能。奥林巴斯原厂固件里：

- 机内没有导入 LUT 的功能。视频拍摄也没有 LUT 预览。
- 它有的只是"画质模式"（Picture Mode）：i-Enhance / Vivid / Natural / Muted /
  Portrait / 单色 / 自定义 等，参数是固定的几档。
- 所以任何"机内 LUT / 胶片模拟"都必须是固件补丁。没有中间路线。

## 二、官方固件的获取

`dl01.om-digitalsolutions.net/OMDS/FIRMWARES/...` 直连 403 —— CloudFront 需要签名。

正路是 `fw01.om-digitalsolutions.net/ww_inform/fcache.do`，POST 一段 XML，
服务端回带签名 URL。脚本见 `fetch_firmware.ps1`。

各机型硬代码（`hard_code`）规律：`OLY` + 硬件类字母（多为 `E`）+ 四位 model_id + 十个 `0`。

- E-M10 Mark II → `OLYE120000000000`（model_id `1200`）
- E-M10 Mark III → `OLYE130000000000`
- PEN-F → `OLYE122000000000`（注意 PEN-F 的 model_id 是 `1220`）

## 三、GitHub 上的相关项目

| 项目 | Star | 做了什么 | 对 E-M10 II 的价值 |
|---|---|---|---|
| `cakelesscoder/caduceus-ep7` | 55 | PEN E-P7 全套补丁：29 个胶片 look、机内编辑器、颗粒、bloom、真 log、XPan | **思路最值得抄**，但机型不同 |
| `fishcu/oly_fw_analysis` | 80 | 固件容器解析 + MN103 模拟器 + 工具链 + PEN-F HSL 补丁 + 51 个机型的固件清单 | **工具链直接可用** |
| `cakelesscoder/caduceus-om3` | — | 同家族，OM-3 上的移植，真机测过 | 移植流程的第二个样本 |
| `cmdada/em10-fw` | 3 | E-M10 **一代**（Mark I）逆向，含模拟器、loader | 唯一直接相关的 E-M10 项目，但是一代 |
| `matozoid/em10_1` | 2 | 一代，还在整理文档 | 参考价值有限 |
| `flatpanda/om-emu` | 4 | MN10300 固件模拟器 | 想上真机前做验证要用 |
| `RemeraLl1/epl9-lab` | 2 | E-PL9 诊断 | 边缘相关 |

搜 `em10 mark ii` 在 GitHub 上是 0 个仓库。**E-M10 II 没有现成的补丁项目。**

## 四、Caduceus（E-P7）是怎么做的

这是功能最全的参考，值得逐条看。

**核心思路：数据放卡上，代码只改通道。**

29 个胶片 look 不编进固件，存在 SD 卡：

- `EP7MOD/LOOKS.BIN` —— 出厂 look 库
- `EP7MOD/BUNDLES.BIN` —— 用户在机内编辑后的 look
- 半按快门时加载；机内改动写回卡（并留 `.BAK`）

固件里改的是这么几处：

1. **Color Profile 拨盘加页**：Film / Saturation / Hue / Light / Extras，INFO 键切换。
   拨动时显示每个 film 的饱和度曲线形状，改过的标 `*`。
2. **每个 look 自带 tone curve**：Highlights / Midtones / Shadows 走相机自己的 tone 控制，
   外加新增的 Blacks / Whites（压曲线上最两端）。
3. **按 profile 生效的其他项**：胶片颗粒（Off/Low/Med/High）、关锐化、关降噪、
   关镜头暗角校正、WB 偏移、bloom ↔ clarity、Art 效果。
4. **杂项**：LCD 颜色修正（默认 +8% 绿）、真 log 视频、XPan / 21:9、更长录制。

安全做法（这点很重要）：

> Every patch is checked in an emulator of the camera's CPU before it goes on a camera,
> the SD update and restore path is proven on a real E-P7 (including recovery from a bootloop).

也就是：先模拟器跑通 → 再在真机上验证 SD 卡更新与恢复 → 才敢发布。

还有网页版 Control Panel（`cakelesscoder.github.io/caduceus-ep7`）做 look 并导出，
同家族 OM-3 也能用同一份 look。

## 五、fishcu 的 PEN-F HSL 补丁

比 Caduceus 保守，但是**可复现构建**的范本。

- 从官方 PEN-F 3.1 build 3101 构建，产出与已发布 BIN 逐字节一致。
- 加的东西：COLOR1–3 的 H/S/L、−7…+7、持久化、自定义库召回、机内 RAW 显影、
  ORF 原生元数据、设置备份恢复、Wi-Fi 设置。
- 固件仍显示版本 3.1（不篡改版本号）。
- 明确声明不做：录制时长限制、颗粒、暗角修正。

构建需要：Python 3.12 + 目标为 `mn10300-elf` 的 GNU binutils（2.45 验证过）。

```bash
python3 patches/hsl/pen-f/build.py \
  --stock /path/to/OLY_E_122_3101_0000_0000.BIN \
  --out generated/pen-f-hsl
```

binutils 得自己交叉编译：

```bash
./configure --target=mn10300-elf --disable-nls --disable-werror --disable-gdb \
  --disable-sim --disable-gprof --disable-gold --disable-libctf \
  --with-system-zlib --disable-shared
make -j4 all-gas all-ld all-binutils MAKEINFO=true
```

然后把 `gas/as-new`、`ld/ld-new`、`binutils/objcopy` 传给 Python 构建器。
宿主机的汇编器不能替代。

## 六、E-M10 一代的逆向（cmdada/em10-fw）

只做一代（Mark I），v1.4 镜像 `OLY_E_113_1400_0000_0000.BIN`，签名 `0x1130`。

仓库里自己写了一句要紧的话：

> Other OM-D bodies of the same generation are close enough that the shapes transfer
> and the offsets do not.

意思是：同代机型的**结构**能搬，**偏移**不能搬。这直接判了"照抄偏移"的死刑。

## 七、历史第三方补丁（xdel.ru）

`http://xdel.ru/downloads/olympus-firmware/patched/` 下有各机型的改版固件。E-M10 II 有两个：

| 文件 | 对应原厂 | sha256（改后） | 改动量 |
|---|---|---|---|
| `e-m10ii_v13.rar` | v1.3 | `0d5d3c47…` | 12 字节 @ `0x50d50c` |
| `e_m10ii_v14.rar` | v1.4 | `cef7a8c1b47a894c7e4538d76f47ccd8d76ad8e637404f7022a2f601c1e2f577` | 12 字节 @ `0x50d52b` |

两个都是 16.9 MB、2022-09-18 上架、HTTP 200 目前还能下，成员名 `e1209999.bin`。

改动分析（fishcu 的 `provenance/historical-patches.json` 里有完整记录）：

- `encoded_changed_bytes: 16`，`decoded_changed_bytes: 12`，只有一个 span。
- 另外两个组件（`0x101` / `0x106`）**零改动**。
- `checksums_valid: true`、`exact_roundtrip: true` —— 是干净的重新打包。
- 版本号没动，刷完还是显示 1.4。

**12 字节大概就是六条两字节指令，或三处判断跳转被改写。** 这种量级是"掐掉某个检查"
（比如某个限制、某个校验），不是"加功能"。想加 LUT 不能指望它。

## 八、容器格式（已在本机验证）

每块 = 64 字节 header + 编码 payload + trailer。

已经吃透的部分：

- `oly_container.py parse(bytes)` → blocks（`.kind` / `.header` / `.payload` / `.trailer` / `.offset`）
- `reconstruct(blocks)` → 原始 bytes
- `encode(payload)` / `replace_payload(block, new)` → 重封装
- 校验和在 trailer 末尾，覆盖整块内容

E-M10 II v1.4 实测：三块全部 `checksum_valid: true`，整体 `roundtrip_identical: true`。

**还没吃透的**：主固件的 code base（文件偏移 ↔ CPU 地址的换算基准）。
PEN-F 和 E-P7 都是 `0x60020020`，E-M10 II 未知。这个不定下来就没法反汇编。

## 九、移植可行性判断

| 路线 | 可行性 | 说明 |
|---|---|---|
| 照抄 E-P7 的 LOOKS.BIN 方案 | 中 | 思路通用，但挂点要自己在 E-M10 II 里找 |
| 照抄 PEN-F 的 HSL | 中低 | PEN-F 有 Color Profile 拨盘，E-M10 II 没有 |
| 照抄 em10-fw（一代）的偏移 | 无 | 仓库自己说了偏移不能搬 |
| 自己从头定位色彩处理代码 | 高但慢 | 最靠谱，前提是先把 code base 定下来 |

E-M10 II 与 PEN-F 同为 **TruePic VII**，这是唯一的好消息 —— 代码结构可能比 E-P7
（TruePic VIII）更接近 PEN-F。但必须自己逐处验证。

## 十、参考链接

- Caduceus（E-P7）：https://github.com/cakelesscoder/caduceus-ep7
- Caduceus 网页版调 look：https://cakelesscoder.github.io/caduceus-ep7/
- Caduceus for OM-3：https://github.com/androidfanman/caduceus-om3
- fishcu 固件分析：https://github.com/fishcu/oly_fw_analysis
- E-M10 一代逆向：https://github.com/cmdada/em10-fw
- MN10300 模拟器：https://github.com/flatpanda/om-emu
- 容器格式的原始出处（CHDK 论坛，Altsoph / mx3）：
  https://chdk.setepontos.com/d/2471-olympus-emjustylus-series-fw-analysis
- 历史补丁站：http://xdel.ru/downloads/olympus-firmware/patched/
