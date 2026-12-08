# HSL-A4：A3 时序 + 12×24 极值注入

日期：2026-11-26
状态：已构建、已上卡（第 17 张，17/24），等真机第二张。

## 改了什么

相对 A3 只加一处：publisher A 返回后，把 `out+0x2A4..0x3C3` 的 72 个 u32 全填 `0x7FFF7FFF`。

- 不改 stock 源表（`0x605F5A64` 不动），避免开机初始化读到极值；
- 不新增钩点，仍用 A3 的 A 钩 + APP1 钩 + fileif 忙门；
- mask 从 A3 的 `1` 改为 `0x7DF`（12 区全开）；
- 填表在 publisher 之后、`Lset` 之前，`a1` 重新从 `(0,sp)` 取回 out 基址，填完再恢复，后续 `out+0x1438/144C/1454` 读取不受影响。

## 为什么

A3 只证明“不重启”，没有证明“consumer 真读 12×24、ISP 真消费”。A4 把 12×24 记录直接拉到极端值：

- 如果 consumer/ISP 活着，第二张应出现明显（甚至难看）的分区色相/饱和异常；
- 如果画面完全不变，说明 consumer 没读、uploader 门没开，或 ISP 页没被写，而不是“HSL 表太小”。

## 证据

- `build/HSL_A4.BIN` sha `bc9c9b0cdb9fb879beff1c0dd6823980822a49ad6b9ea55910fef1318a9b8bfb`
- A 桩 435 B，APP1 69 B，code 600 B；A 钩 `0x604B9786`→`0x605F2600`，APP1 `0x604F8F4E`→`0x605F27B3`
- `audit_beta_pack` OK；两钩 `patch_check --jump` PASS；`check_stub_region` STUB_OK；`second_verify --base stock` PASS（block=0/warn=0）
- libsim 4 例：armed=0 原样；armed=1 + busy `0xC0000000` 原样；armed=1 + busy=0 进 body；APP1 后 armed=1、回 `0x604F8F56`
- 填表循环是静态代码，未单独跑完整 publisher（会依赖真实 out/ISP）

## 不证明

- 不证明 consumer 一定接受 `0x7FFF7FFF`；可能黑、可能溢出、可能被裁掉。
- 不证明最终 JPEG 一定变；只证明“极值注入后是否有可见变化”。
- 不是 release；stock 基座，不带四 look。

## 真机判据

1. 开机正常；第一张正常写入，不重启。
2. 第二张起强色块应出现明显异常；出现即 consumer/ISP 至少读到了记录。
3. 完全不变：consumer 没读/uploader 门没开/ISP 页没写，回到 `out+0x3C4` 与 uploader 门。
4. 第一张就重启：A4 的填表在 publisher 后，理论上不在第一张触发；若仍重启，说明 A3 的稳定性只是偶然，先回到 A3 复测。
