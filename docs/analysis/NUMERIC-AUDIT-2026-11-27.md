# 数值进制审计（2026-11-27）

> 范围：`docs/**/*.md`、`tools/**/*.py`、`build/*.json`。  
> 目标：找出“反汇编打印的十进制被当成十六进制偏移”这一类错误，并区分错误、纠正说明、正确换算和不相关。  
> 本报告只记录审计与修正，不构建、不写卡、不刷机。

## 1. 结论

- 扫描 **1,367 个文件**。
- 初筛候选 **4,106 条**。
- 最终分类：
  - **确认错误：0**
  - 纠正说明：8
  - 正确换算：421
  - 不相关：3,677
- 修正后，`X+0x14648` 这类错误写法已从文档和构建 JSON 中清除；保留的 `0x14648` 只出现在“纠正说明/审计器注释”里。
- 已上卡的 A2–A11D 构建脚本没有使用错误偏移；`RELEASE_v1` 与四档 look 不受影响。
- W3 组文档已标 **superseded**：W3 从未构建、从未上卡，错误偏移只污染了文档，不构成新的真机结论。

## 2. 映射表

| 十进制（反汇编打印） | 正确偏移 |
|---:|---:|
| 14648 | `0x3938` |
| 14652 | `0x393C` |
| 14656 | `0x3940` |
| 13332 | `0x3414` |
| 5228 | `0x146C` |
| 3024 | `0xBD0` |

错误形态是 `0x14648`（把十进制 14648 直接加 `0x`），不是 `0x3938`。

## 3. 修正覆盖

确认错误集中在以下文档/构建文件（去重后 20 余个文件）：

- `docs/color/HSL-B-OBJECT.md`
- `docs/color/HSL-B-PLAN.md`
- `docs/color/HSL-LOOK-INSTALL-PATH.md`
- `docs/color/HSL-LOOK-LIFECYCLE-AUDIT.md`
- `docs/color/HSL-LOOK-PROBE-AUDIT.md`
- `docs/color/HSL-FOUR-SLOT-STATIC.md`
- `docs/color/HSL-FOUR-SLOT-DESIGN.md`
- `docs/color/HSL-OBJ30-WRITER.md`
- `docs/color/HSL-OMEMU-LOOK-CACHE.md`
- `docs/color/HSL-A-AUDIT.md`
- `docs/color/HSL-ENTRY-CENSUS.md`
- `docs/color/HSL-FALLBACK1-OBJECT.md`
- `docs/color/HSL-FIRST-BUILD-TIMING.md`
- `docs/color/HSL-GATE-CONTRACT.md`
- `docs/color/HSL-W3.md`
- `docs/color/HSL-W3-APP1.md`
- `docs/color/HSL-W3-AUDIT.md`
- `docs/color/HSL-W3-AUDIT-2.md`
- `docs/map/EMULATOR-MATRIX.md`
- `docs/archive/snapshots/NOW.md`
- `build/HSL_W3.model.json`

W3 四个设计/审计文档已加 `Status: superseded (2026-11-27)`；历史结论原文不重写，只修数值并标明作废。

## 4. 影响面

### 4.1 已上卡包

- A2–A11D 的构建脚本未使用 `X+0x14648`；没有包因为这条错误被“错误构建”。
- A11D 仍在卡/机（24/36），按快门重启；这是真机行为，不是本审计引入。
- `RELEASE_v1` sha `0b08a232…cafad` 未变；原厂 `E1200001.BIN` 未动。

### 4.2 结论

- HSL“标准档未接通/写 out 会重启”的结论由 A2–A11D 真机阴性独立支撑，不依赖 `0x14648`。
- W3 的“APP1 当前对象探针”设计因偏移错误和代码岛/五栏问题本来就没有构建；现在只把数值改对，并标记 superseded，不把它升级为有效结论。
- `HSL-FIRST-BUILD-TIMING.md` 的口径已改为：`0x393C+idx` 是绝对低 RAM 槽位；`X+0x37A4` 与 `X+0x3938` 是 X 相对字段，不能混读。

### 4.3 构建

- `build/HSL_W3.model.json` 内 3 处错误 token 已改；W3 没有对应 BIN，也没有写卡记录。
- 没有新增/修改任何已上卡 BIN。

## 5. 工具与复现

- 审计器：`tools/audit_numeric_bases_v2.py`
- 分类结果：`.tmp/numeric-audit-v2/findings.json`
- 报告：`.tmp/numeric-audit-v2/report.md`
- 复跑：

```text
python tools/audit_numeric_bases_v2.py
```

当前输出应为 `确认错误=0`。

## 6. 仍未做的事

- 没有继续构建 A11/备选 1；当前停在 A11D 真机重启。
- 没有恢复相机；没有写卡/刷机。
- 下一步若继续 HSL，先按 `docs/archive/snapshots/NOW.md` §7 的备选 1/2 决策，不直接开新包。
