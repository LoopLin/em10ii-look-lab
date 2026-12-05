# 前置工作清单 · 恢复路径 · 首补丁试验计划

> 目标：在动真机之前，把所有**能离线做完、能离线验证**的事做完，并写清楚哪些结论
> 还没有证据。最后更新：2026-11-09。

---

## A. 已完成并且有证据的前置工作

| # | 事项 | 证据 |
|---:|---|---|
| A1 | 原厂 v1.4 包取得并通过校验 | `stock/OLY_E_120_1400_0000_0000.BIN`，SHA-256 `ff9d3023…7fa92052`，69,599,232 B |
| A2 | 容器格式解析、拆包、回封逐字节一致 | `tools/oly_container.py`；`analysis/manifest.json` 的 `roundtrip_identical=true` |
| A3 | 主块分析基址 `0x60021020` | `refs/em10-fw__tools_findbase.py` 184/3000 → 2284/3000；同代 PEN-F / E-M5 II 同址 |
| A4 | 地址换算 `RAM = 0x60021020 + file_offset = flash + 0x1FD21000` | 8 条 section 描述符 `dest = src + 0x1FD21000` 逐条成立 |
| A5 | section 装载表 `0x60026cd0`（8×12 B）与 loader `0x60042082` | 反汇编见 `docs/firmware/firmware-analysis.md` §4.2 |
| A6 | section 结束地址表 `0x6004200D`，id2–id8 与实测内容终点逐条吻合 | `docs/firmware/firmware-analysis.md` §4.3 |
| A7 | 各 section 尾部可写空间量化（s4+s5 ≈ 986 KB） | §4.4 表 |
| A8 | MN10300 线性反汇编器，18/18 自测向量通过 | `tools/mn10300_dis.py`（LE 立即数已修正） |
| A9 | 三块组件画像（主代码 / OSD 语言字体 / 面板 JPEG+参数表） | `analysis/notes_block0.md`、`analysis/notes_res.md` |
| A10 | 画质/色彩子系统入口（名字槽、设置注册表、COLORTONE 枚举） | §6 |
| A11 | **打补丁工具 `tools/mkpatch.py`**：按 RAM 地址或文件偏移改字节，自动重算 block trailer checksum，输出后重新全量 parse 校验 | 见下节实测 |
| A12 | **MN10300 汇编器 `tools/mn10300_asm.py`**：由反汇编规则表反推的编码器，两遍汇编、标签、`!N` 强制长度；dis→asm→bytes 往返 93.3%（short，n=2000） | `tools/mn10300_asm_report.md`；样例 hook 12 条 27 字节闭环 |
| A13 | **模拟器验证台**（om-emu E120）：原版与补丁镜像都跑通 TFT/EVF 双路径，补丁有 sha256 证据 | `docs/firmware/om-emu-setup.md` |

### A11 实测（离线，不碰相机）

1. **恒等测试**：用解码后的原字节打「同值补丁」→ 输出与源文件 **逐字节相同**，
   SHA-256 仍为 `ff9d3023…7fa92052`。
2. **12 字节改动测试**：改 `0x50D52B`（历史补丁位置）12 字节 →
   - 输出仍 69,599,232 B，`parse()` 全量校验通过（签名 / model / 尺寸 / header-trailer / additive checksum）；
   - 变化只落在预期位置 + block0 trailer 的 4 B checksum（`…ecaa4799`）；
   - block1 / block2 payload 完全未变。
3. 拒绝覆盖源文件、拒绝写入 `stock/`；输出名像 `E1209999.BIN` 会警告。

复现：

```bash
python tools/mkpatch.py stock/OLY_E_120_1400_0000_0000.BIN \
    --out build/patched.bin --patch 0x6052E52B=00112233445566778899AABB
```

## B. 正在进行（4 个子代理，离线）

| 事项 | 作用 | 产出 |
|---|---|---|
| call/jmp 位移语义 + 函数边界 | 没有 call graph 就只能猜「色彩分派函数」 | `analysis/notes_calls.md`、`functions.tsv` |
| 设置注册表 ↔ block1 标签对表 | 锁定「画质模式」的 setting_id 与值表 | `analysis/notes_settings.md`、`settings.tsv` |
| firmup 校验算法 / 版本比较 / SD 选取 | 决定「改过的包能不能刷、同版本会不会被跳过」 | `analysis/notes_firmup.md` |
| MN10300 汇编器（往返 2000 条） | 之后要写 hook，不能只靠改字节 | `tools/mn10300_asm.py` |

## C. 恢复路径（已知 / 未知，必须分清）

**已知（有字符串或第三方文档佐证）**

- 升级入口在 boot 侧：SD 卡 `DCOLYMP/` 目录、文件名族 `E120????BIN`（同族还有
  `S/G/H/W/A/M/V/D/T/I/K/N` 前缀，按 TYPE 区分），开机**按住 OK** 进入。
- 包必须过：H/W model 匹配、每块 header/trailer 一致、additive checksum、组件级校验。
- 更新时按固定顺序写，**main 最后**；每块整块擦写并回读；**没有 A/B、没有回滚**。
- LED 语义（E-P7 文档）：常亮=读写，约 2 Hz 闪=成功，快闪无常亮=拒绝且未写。
- E-P7 有过一次 bootloop 后「取电池 + 按住 OK 开机」恢复的记录（先例，不是保证）。

**已由 `analysis/notes_firmup.md` 回答（本机反汇编）**

1. **没有版本比较**。固件更新代码只搬 info 结构、打印 `info->version`（来自上层，不来自文件）。
   唯一的「相同则跳过」是对 **SYS 块内容做完整 memcmp**：内容一致 → 打印
   `[firmup] same result of the comparison.` → 直接不写。内容不同（哪怕版本号相同）就走写入。
2. **校验 = 32 位字累加、总和必须为 0**（`0x60172719` 的 `add (a0),d2` 循环），不是 MD5/CRC/签名；
   另有组件记录头 magic 检查（首字节 `'O'`，`0x601727AD` + 常量 `4F 00 00 00`）与头尾副本比对。
   → 改包只需：每块字和为 0、`+1='E'`、`+2..3=0x1200`、头尾副本自洽。
3. **文件名选择**：`DCOLYMP` 里先试 `S120????BIN` 再试 `E120????BIN`，同 pattern 取后缀**最大**的；
   `E1200000` 不会被选中（只有它时等同找不到）。
4. 仍**未知**：刷坏后能否用官方同版本包救回（没有任何代码证据，只能实测）；
   是否有隐藏 USB/PTP 恢复通道；flash 控制器的擦写/回读行为与专用写函数
   `0x60EB9B10/0x60EB9ADC/0x60EB9AF7` 的语义。

## D. 风险分级

| 级别 | 动作 | 后果 |
|---|---|---|
| 低 | 只改 SD 卡上的 look 文件（若走 caduceus 路线） | 拔卡即恢复 |
| 中 | 改 block1（OSD/语言）里的同长度字符串 | 可能菜单异常，仍能开机重刷 |
| 高 | 改 block0 代码 / 往 section 尾部塞 hook | bootloop，只能靠 boot 侧更新或送修 |
| 极高 | 改 loader / 校验逻辑 / section 表 | 更新入口本身失效，基本砖 |

## E. 首补丁计划（阶梯，逐级验收）

- **S0 离线**：`mkpatch` 恒等测试 + 12 字节测试（已完成）。
- **S0′ 模拟器**（**已完成，2026-11-09**）：om-emu（flatpanda/om-emu）里 E120 原版与
  「打过 4 字节标记补丁」的镜像都能完整开机，TFT/EVF 两条路径、卡格式化、2116 张剩余张数都正常；
  补丁有 sha256 证据（主块 `309682c0…` → `9cc10870…`）。详见 `docs/firmware/om-emu-setup.md`。
  → 从此每个补丁可以「先在模拟器里跑，再谈真机」，这是比 S1 更早的一道闸。
- **S1 真机写路径 + 可逆性（已完成，2026-11-09 深夜）**：实际执行顺序与原计划相反——
  因为「官方包同版本重刷」会被 memcmp 判定相同而**跳过、不写 flash**，证明不了写路径。
  所以先刷「只改 block1 一条 UI 串」的补丁（原 S2 的内容），再回刷官方原包：
  结果 = 写入成功、菜单显示 `Patched mode`、回刷后恢复 `Picture Mode`。
  详见 `docs/experiments/s1-patched-mode.md`。
- **S2 最小功能补丁（下一级）**：改 block0 里的**数据表**（不改代码），例如色彩/画质参数表的一个常数；
  先过 om-emu，再真机验证「效果可见 + 可回刷」。
- **S3 功能挂点**：在色彩分派函数处加最小 hook（先只写日志/固定输出），确认执行路径。
- **S4 LUT 引擎**：数据放 SD 卡（caduceus 路线）或塞进 s4/s5 尾部（986 KB 够 33³ LUT）。

**每一级的验收门槛（缺一不可）**

1. 输出包 `parse()` 全量通过，且除目标字节外无其他差异；
2. 相机能正常开机、进菜单、拍照、关机；
3. 版本号显示与预期一致（默认保持 1.4，不改版本字段）；
4. 能回刷官方原包并再次正常开机；
5. 记录 SD 卡型号/容量/簇大小、电池电量、每步 LED 行为与耗时。

## F. 红线

- 不修改 `stock/` 下的原包；所有输出写 `build/`。
- 不在未验证恢复路径前刷 block0 代码改动。
- 不生成/散布可直接刷的成品包，除非本人明确要求并在场。
