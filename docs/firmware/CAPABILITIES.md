# E-M10 II 固件能力断言（CAPABILITIES）

本文档是 `tools/verify_caps.py` 的**能力清单**，不是“包合法”检查。  
`tools/second_verify.py` / `tools/verify_release.py` 回答“容器、锚点、落点、白名单是否成立”；本文档回答“每一项逆向出来的功能是否真的在镜像里成立”。

## 规则：先加断言，再实现能力

**新增任何一项固件能力（新的 patch / hook / 表 / 菜单项）时，必须先在下面表格里加一行 CAP 断言，再改 `tools/verify_caps.py`。**  
没有在本文档登记的 CAP，不得进入 release；`verify_caps.py` 的 `CAPS_OK n/n` 中的 `n` 必须等于本表行数。

实施顺序：

1. 在本表新增一行：CAP 名称、断言（可执行、字节/反汇编可判）、证据等级、真机状态。
2. 在 `tools/verify_caps.py` 注册检查函数；若改动了镜像，把改动区间加入 `WHITELIST0` / `WHITELIST1`，并在 `cap_scope` 里给出来源。
3. 运行 `python tools/verify_caps.py --bin build/RELEASE_x.BIN`，只有 `CAPS_OK n/n`、退出码 0 才能交付。

## 断言表（每项一行）

| CAP | 断言（verify_caps.py 实际检查） | 证据等级 | 真机验过？ |
|---|---|---|---|
| `tone_tables` | 四张 tone 表 `0x605DAF44 / 0x605DB144 / 0x605DB344 / 0x605DB544` 各 512 B；u16 非降、≤1023；每张与 stock 至少 4 个 u16 槽不同 | A 字节级 | 是（四 look 实拍；HANDOFF-S6） |
| `nslot_fallback` | `0x605E9CCC` 字节 == `0x02`；反汇编 `0x604B9D18`，其 `mov` 立即数目标 == `0x605DB144` | A 字节级 + B 反汇编级 | 是（HANDOFF-S6 记录 N 档兜底修复生效） |
| `curvature_gate` | `0x604B9F1F` == `0xCA`（stock `0xC8`）；反汇编显示为 `bra` | A 字节级 + B 反汇编级 | 是（随整包四 look 实拍；未单独 A/B 开关） |
| `color_matrices` | `0x605DEE3C` 的 4 个 u32 指针精确指向 `0x605DEEE0/F2/04/16`；每个 3×3 与 stock 不同；Q8 系数 \|v\| ≤ 512（±2.0） | A 字节级 + B 指针/结构 | 是（四 look 实拍） |
| `chroma_block` | V 档 `0x605DEB44` 起 100 B 与 stock 不同；`y[16]` 非降；`z[17]/128 ≤ 1.992` | A 字节级 | 是（四 look 实拍） |
| `ui_names` | 8 处 UTF-16LE 菜单字符串精确匹配四个 look 名；14 个指针（6 主 + 8 别名）都指向新名；编辑区内不含 `@A094@Vivid` / `@A095@Natural` / `@A096@Portrait` | A 字节级 | 是（菜单实际显示，HANDOFF-S6） |
| `stub_integrity` | SD/SU hook 的 `jmp` 落点 == `0x605DED44` / `0x605DECD4`；桩尾 `jmp` 回到 hook+7（`0x604B8124` / `0x60479A32`）；桩尾不越出桩体 | B 反汇编级 | 否（静态反汇编；真机启动与功能路径间接覆盖） |
| `stub_region_legal` | 对 SD/SU/MX/chroma 四个跳转目标调用 `tools/check_stub_region.py` 的 `check(target, caller, 16)`，必须全 OK（落在已装载段） | C 段表/结构级 | 否（静态段表检查） |
| `sd_api_intact` | 六个 `fileif_*` 入口（`0x6056570C / 0x605649BB / 0x605648AF / 0x60564832 / 0x6056556D / 0x6056561E`）各 16 B 与 stock 完全一致 | A 字节级 | 否（静态；真机 SD 读写未单独做 A/B） |
| `no_out_of_scope` | 三个 block 的解码 payload 全量 diff 落在白名单内；block2 完全相同；容器头/尾元数据不变（只允许尾部 32 位校验和随 payload 变化） | C 容器/白名单结构级 | 否（静态全镜像 diff） |

证据等级：

- **A 字节级**：直接读镜像字节/表结构，不依赖反汇编。
- **B 反汇编级**：用 `tools/mn10300_dis.py` 解码指令并取出目标地址，防止“字节碰巧像”的假通过。
- **C 结构级**：容器解析、段表、白名单覆盖；证明“没有越界改动”。

## 实测 RELEASE_v1

- 镜像：`build/RELEASE_v1.BIN`
- SHA-256：`0b08a232cee544c5724e8ed661fcad97d75d1e9f9886229c30ea01d2280cafad`
- 命令：`python tools/verify_caps.py`
- 日期：2026-11-22
- 结果：`CAPS_OK 10/10`，退出码 0

```text
BIN   G:\em10fw\build\RELEASE_v1.BIN
STOCK G:\em10fw\stock\OLY_E_120_1400_0000_0000.BIN
SHA256 0b08a232cee544c5724e8ed661fcad97d75d1e9f9886229c30ea01d2280cafad

CAP                    RESULT  EVIDENCE
---------------------- ------- --------
tone_tables            PASS    4/4 tables 512B, non-decreasing, <=1023; 0x605daf44:max=753,diff=255/256; 0x605db144:max=731,diff=255/256; 0x605db344:max=967,diff=256/256; 0x605db544:max=954,diff=255/256
nslot_fallback         PASS    0x605E9CCC=0x02; 0x604B9D18 mov 0x605db144,a0
curvature_gate         PASS    release=0xCA stock=0xC8; bra (0x604b9f50,PC)
color_matrices         PASS    4/4 pointers exact; 0x605deee0:diff=9/9 0x605deef2:diff=9/9 0x605def04:diff=9/9 0x605def16:diff=9/9; max|Q8|=257 (1.004 <= 2.0)
chroma_block           PASS    V 0x605deb44: diff=95/100; y non-decreasing; zmax=241 (1.883 <= 1.992)
ui_names               PASS    8/8 strings exact; 14/14 pointers (6 primary + 8 aliases) resolve into renamed text; old names absent
stub_integrity         PASS    SD jmp->0x605ded44 tail->0x604b8124; SU jmp->0x605decd4 tail->0x60479a32
stub_region_legal      PASS    4/4 SD:0x605ded44 seg3 OK; SU:0x605decd4 seg3 OK; MX:0x601ade04 seg1 OK; chroma:0x605ded1c seg3 OK
sd_api_intact          PASS    6/6 fileif_* entries unchanged (16B each)
no_out_of_scope        PASS    block0 2625B/154 runs in 15 whitelist ranges; block1 184B/164 runs in 14 ranges; block2 identical; headers/trailer metadata identical
CAPS_OK 10/10
```

说明：`CAPS_FAIL k/n` 里的 `k` 是**失败项数**（例如 1 项失败时打印 `CAPS_FAIL 1/10`）；只有全部 PASS 才打印 `CAPS_OK n/n`。

## 已知差异：block1 的 8 个别名指针

`RELEASE_v1` 的 block1 有 184 B 与 stock 不同。`.tmp/ui_names.spec.json` 只登记了 6 个需要重写的 pointer word，但实测镜像里还有 **8 个别名 pointer word**，它们指向新名字去掉 `@A0xx@` 前缀后的正文（即 `site + 0xC`）：

| 指针偏移 | 新值 | 指向的 block1 偏移 | 对应文本 |
|---|---|---|---|
| `0x75020C` | `0xA31B41C4` | `0x7529A4` | `Classic Chrome` |
| `0x751914` | `0xA31AB3B8` | `0x749B98` | `Ektachrome 100 VS` |
| `0x751918` | `0xA31B4198` | `0x752978` | `Elite Color 200` |
| `0x751924` | `0xA31AB3E8` | `0x749BC8` | `Pro Neg Hi` |
| `0x814220` | `0xA31C51D8` | `0x8169B8` | `Classic Chrome` |
| `0x815928` | `0xA31B4FAA` | `0x80678A` | `Ektachrome 100 VS` |
| `0x81592C` | `0xA31C51AC` | `0x81698C` | `Elite Color 200` |
| `0x815938` | `0xA31B4FDA` | `0x8067BA` | `Pro Neg Hi` |

判断：这 8 个是菜单/别名对同一批新名字的合法引用，不是越界改动；`verify_caps.py` 在 `ui_names` 里逐项验证“指针值 + 指向文本”，并在 `no_out_of_scope` 里只白名单这 8 个 4 B word。  
与现有脚本的出入：`tools/verify_release.py` 只对 block0 做 2625 B 全量白名单，block1 只抽查 UI 名称，因此不会报出这 8 个指针；`.tmp/ui_names.spec.json` 的 `pointers` 列表也没有它们。**RELEASE_v1 本身自洽，但 `.tmp/ui_names.spec.json` / `verify_release.py` 对 block1 的覆盖落后于实际镜像。**

## 备注

- 默认输入是 `build/RELEASE_v1.BIN`，默认基线是 `stock/OLY_E_120_1400_0000_0000.BIN`；可用 `--bin` / `--stock` 覆盖。
- `--json` 输出 JSON 后仍打印同一行唯一哨兵；`--verbose` 增加每个断言的字节/反汇编明细。
- 本工具只读文件，不写镜像、不访问设备、不刷机。
