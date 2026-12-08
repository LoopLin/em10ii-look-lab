# HSL-A6：一次性 publish（绕过初始 mask 门）

日期：2026-11-26
状态：已构建、已审计；**未写卡**；卡上仍是 A5（18/24）。

## 改了什么

A5 在 body 先看 `out+0x3C4`，只有 mask==0 才调 publisher。上机时 mask 通常已经非 0，所以 A5 直接跳 `Lrc4`，publisher、填表、bit16 全都没发生。

A6 增加 `published` 字节 `0x605F2A81`：

- 每次 `armed==0` 的帧把它清 0（保证每个 boot 第一次重新 publish）；
- `armed!=0` 且 fileif 空闲时：
  - `published==0` → 无视 mask，调一次 publisher，置 `published=1`；
  - `published!=0` → 回到原逻辑（mask==0 才 publish，否则 Lrc4）；
- 保留 12×24 极值填充和 `out+8` bit16。

## 证据

- `build/HSL_A6.BIN` sha `35699727f756d5acd8db9aae63a3ca7239ef969dba5c1fe3091fafa75b395325`
- A 钩 `0x604B9786`→`0x605F2600`；APP1 `0x604F8F4E`→`0x605F27D4`
- A 桩 468 B、APP1 69 B、code 633 B；published `0x605F2A81`
- `audit_beta_pack` `[OK]`；`check_stub_region` `STUB_OK`；`second_verify` `PASS block=0 warn=0`；`model_gate` `MODEL_OK`
- `patch_check --jump` 不适用于改写点（原指令不是 `DC`），不用它冒充门

## 未做

- 未写卡；未跑完整 publisher libsim（publisher 依赖真实 out/ISP，模拟器只到分支/入口）。
- 未跑 `verify_caps`；A6 基于 stock，预期仍 9/11，这不是 release。

## 真机判据

1. 开机正常；
2. 第一张正常，第二张起应出现极值色偏（因为 `published==0` 的第一次 armed 帧会强制 publish）；
3. 仍不变：说明 publisher 返回了但 uploader/ISP 页没消费，下一层查 `out+0x1438/144C/1454` 与 ISP 页；
4. 第一张就重启：A6 的 publish 仍在 fileif 空闲门之后，理论上不在写卡中；若仍重启，先回 A3 复测。
