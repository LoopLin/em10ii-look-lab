# HSL-A11A 离线构建与门禁

状态：**离线已构建、已过静态门与 libsim，未写卡、未刷机。**  
日期：2026-11-27。  
包：`build/HSL_A11A.BIN`  
sha256：`001d4bd9ccf7e85e37a35cb28f044f98484663215e7d86637972b79af0520bc2`

## 0. 一句话

A11A 把 A11 的提交点从 APP1 改到 A 钩 `0x604B9786`：那里 `a1` 才是 `out`。桩只做 288 B 纯内存拷贝到 `out+0x2A4`，写 `out+0x3C4=0xFFF`、置 `out+8` bit16，然后回 stock。不调 publisher、不碰 fileif、不读 SD、不等 close。

## 1. 构建

| 项 | 值 |
|---|---|
| A 钩 | `0x604B9786` 6 B → `0x605F2600`，返回 `0x604B978C` |
| APP1 钩 | `0x604F8F4E` 8 B → `0x605F2661`，返回 `0x604F8F56` |
| A 桩 | 97 B |
| APP1 桩 | 69 B |
| code | 166 B @ `0x605F2600`，结束 `0x605F26A6` |
| 表岛 | `0x605D6D20`，288 B，`check_stub_region` STUB_OK |
| 表内容 | 首包用 72×`0x7FFF7FFF` 极值，只作 falsifier，不是最终色表 |
| 写卡 | **已写第 21 张卡**，`CARD_OK #21`，卡账 21/24；`flash_gate` 内部回读 sha 一致 |

A 桩逻辑：

1. 保存 `d0/d1/d2/a0/a2`；
2. `a1` 为 out；为 0 则跳过写表；
3. 从 `0x605D6D20` 拷 72 个 u32 到 `a1+0x2A4`；
4. `a1+0x3C4 = 0xFFF`；
5. `a1+8 |= 0x10000`；
6. 置标记字节 `0x605F2A80=1`；
7. 恢复寄存器，执行 stock `mov 12,d2; add a3,d2; mov d2,a0`，回 `0x604B978C`。

APP1 桩只把 `P02E` 与标记写到 `EXIF 0x61894CA4` 的 `+0x6C..`；不参与写表。

## 2. 静态门结果

| 门 | 结果 | 说明 |
|---|---|---|
| `audit_beta_pack` | **OK** | `hook=8414`，m0 未改，t18=584 |
| `patch_check --run` 跳转 | **PASS** | A→`0x605F2600`、APP1→`0x605F2661` 都对 |
| `patch_check --reach` | **FAIL（已知）** | `0x604B9781 bne 0x604B97A3` 可绕过 `0x604B9786`；这是 stock 分支，A3 起一直存在，不是本包新增 |
| `check_stub_region` A 桩 | **STUB_OK** | 段 3，装载器覆盖区内 |
| `check_stub_region` 表岛 | **STUB_OK** | 段 3，`0x605D6D20` + 288 B |
| `second_verify --base stock` | **PASS** | `block=0, warn=0`，9 个 diff / 462 B；控制流锚点全过 |

## 3. libsim

### 3.1 正常向量

- `A1=0x61E00000`（out）、`A3=0x61E10000`、`SP=0x61E20000`，表岛映射 288 B。
- 结果：`status=returned`，`completed=535`，`fault=None`。
- `out+8 = 0x00010000`（bit16 已置）。
- `out+0x3C4 = 0x0FFF`。
- `out+0x2A4..0x3C3` 前 16 B = 4×`0x7FFF7FFF`；全 72 word 与表岛一致。
- 返回 `0x604B978C`，未执行 stock 后续。

### 3.2 失败向量

- `A1=0`，其余同。
- 结果：`status=returned`，`completed=19`，`fault=None`。
- 不写表、不写 mask、不置 bit16；仍执行 stock 三条返回。

## 4. 判据（上卡后）

- 第一张：`P02E` 是否存在（APP1 是否执行）。
- 第二张起：`P02E`、`+0x70` 标记=1；`out8`/mask 在标记里可选。
- 画面：V 档同机位/同曝光，强色块应出现明显色偏/饱和变化；若标记正常但画面不变，说明 consumer 不读 `out+0x2A4`。
- 若开机/写卡重启：立即停，回到 A3 的 boot-safe 规则。

## 5. 已知限制

- `patch_check --reach` 仍被 stock `bne` 判绕过；A3/A4/A5/A6 都有这个已知项，不能声称“五门全绿”。
- 极值表不是最终 look；它只回答“consumer 读不读”。
- A11A 仍是实验探针，不是 release；四档 look 不在机内。

## 6. 复现

```bash
python tools/build_hsl_a11a.py --dry-run
python tools/build_hsl_a11a.py
python tools/audit_beta_pack.py build/HSL_A11A.BIN
python tools/second_verify.py --base stock/OLY_E_120_1400_0000_0000.BIN \
  --allow build/HSL_A11A.allow.json build/HSL_A11A.BIN
python tools/check_stub_region.py --target 0x605F2600 --need 166 --caller 0x604B9786
python tools/check_stub_region.py --target 0x605D6D20 --need 288 --caller 0x604B9786
```
