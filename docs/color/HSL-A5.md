# HSL-A5：A4 的门修正（mask≠0 置 bit16）

日期：2026-11-26
状态：已构建、已上卡（第 18 张，18/24），等真机第二张。

## 改了什么

相对 A4 只改 4 B：

```text
605f2744  cmp 1,d0  →  cmp 0,d0
605f2746  bne Lrc6  →  beq Lrc6
```

原逻辑“mask==1 才置 out+8 bit16”；A4 的 mask=0x7DF 因此直接跳走，bit16 没置，uploader 门仍关。A5 改成“mask!=0 就置 bit16”，保留 publisher 后的 12×24 极值填充。

## 为什么

A4 的 99–104 全部正常、无任何极值色偏，静态确认不是 consumer 不读，而是 A4 根本没把 `out+8` bit16 置起来。A5 是同一实验的正确门。

## 证据

- `build/HSL_A5.BIN` sha `75987af9b776c4c4b448ee04a3076260cc43eda200e1186ade00a571f031717d`
- A 钩 `0x604B9786`→`0x605F2600`，APP1 `0x604F8F4E`→`0x605F27B3`；435 B / 69 B / code 600 B
- `audit_beta_pack` OK；`check_stub_region` STUB_OK；`second_verify` PASS（block=0/warn=0）；`model_gate` MODEL_OK
- libsim 4/4：armed=0 原样；忙门原样；忙门清零进 `0x605F2626`；APP1 置 armed=1 并回 `0x604F8F56`
- 第 18 张卡，18/24，回读一致；原厂 `E1200001.BIN` 未动

## 真机判据

1. 开机正常；第一张正常写入，不重启。
2. 第二张起强色块应出现明显异常；出现即证明 consumer/ISP 至少读到 12×24。
3. 完全不变：bit16 已置但 uploader/ISP 页仍未消费，下一层查 `out+0x1438/144C/1454` 与 ISP 页。
4. 第一张就重启：A5 的 publisher 在忙门后，理论上不在第一张；若仍重启，先回 A3 复测稳定性。
