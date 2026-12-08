# HSL-S0K 修订：t271 四项修复

> 状态：**离线构建 + libsim + 静态门通过；未写卡、未刷机。**  
> 包：`build/HSL_S0K.BIN`，sha256 `958063b0ccd246fad11cb03f0fba33963548a3fcab8357dcda0a2a55c8cb4403`。  
> 证据等级：libsim = 模拟；地址/字节 = 静态；真机 = 未做。

## 修了什么

| t271 项 | 修法 | 证据 |
| --- | --- | --- |
| F1b dirty 指针可 fault | 先查非空、4 B 对齐、高字节 0x60/0x61；失败只写 DATA 的 ERR，不 deref | libsim `bad_dirty_low/high/align/null` 四例；`dirty=4` 不再 fault |
| F2a 置 bit3 未清 bit16 | dirty 置 bit3 后 `and 0xFFFEFFFF` 清 bit16 | hit：`0x00010000 → 0x00000008` |
| F2b libsim 停在 0x979C | 新增真实 dispatcher 用例：从 `0x604789CF` 跑到 consumer 入口 `0x604790A2` | `PC=0x604790A2`、`A0=0x9E001800`、`A1=out`、`D3=8`、无 fault |
| F6 d0 被强制 0 | close 返回后把 d0 存 `(12,sp)`，结尾恢复 | hit：`D0=0x0F`（输入 out+8=0x1F） |

同时把 `DATA` 移到 `0x605F2FA4`（独立 16 B 零区），桩 257 B 落在 `0x605F2E62..0x605F2F63`。

## 门禁（实跑）

- `model_gate`：MODEL_OK（8 预测 / 7 可观测）
- `check_stub_region`：桩 257 / 表 288 / BANK 512 / DATA 16，四岛 STUB_OK
- `audit_beta_pack`：`[OK] hook=8414`
- `patch_check --run`：inserts PASS；reaches 2 FAIL（`0x604B9781`、`0x604B9794`，线性窗口假阴性，按 WORK-LAW 9.2.1 保留）
- `patch_check --jump 0x604B9797 0x605F2E62`：PASS
- `second_verify --base stock --allow build/HSL_S0K.allow.json`：PASS（block=0, warn=0）
- `check_w3_island` 四岛（exclude S0J/S0K）：4 × OK，0 重叠
- `verify_hsl_s0k_sim.py`：closed=true，9 例 / 123 checks

## 仍未证明

- dispatcher 用例只到 consumer 入口，没有执行 consumer/uploader 函数体，也没有证明 ISP/JPEG 真消费；
- BANK 仍是 `0x3F003F00` 中性测试数据，不是有效 HSL 表；
- S0K 与 S0J 同钩点，机器互斥判据仍只靠文档声明（F5b 未关闭）；
- 未写卡，未刷机，未把 S0K 写进 `docs/firmware/PACKAGES.md`。

## 复现

```bash
python tools/build_hsl_s0k.py
python tools/verify_hsl_s0k_sim.py
python tools/second_verify.py --base stock/OLY_E_120_1400_0000_0000.BIN --allow build/HSL_S0K.allow.json build/HSL_S0K.BIN
```
