# 旧文档索引（存档层）

> `docs/` 顶层现在有 **78 篇** md，绝大多数是 11 月各阶段的过程记录。
> **canonical 只在 `docs/notes/`**；这里只做"这篇还在不在用、被谁取代"的索引，**不搬文件**。
> 规则：日/周记录、被否证的实验、一次性 handoff 一律标"存档"；方法论、术语、证据规则保留"现役"。
> 最后核对 2026-12-05

## 现役（继续看）

| 文件 | 作用 | 备注 |
|---|---|---|
| `START-HERE.md` | 15 分钟总览 | 新读者入口 |
| `CONCEPTS.md` | 术语表（卷/观感/对照拍摄/合格线…） | 说"接近"必须按这里写 |
| `GLOSSARY.md` | 早期简表 | 与 CONCEPTS 重叠，以 CONCEPTS 为准 |
| `EVIDENCE-RULES.md` | 证据 A/B/C/D/X 与台帐规则 | 与 notes/README 一致 |
| `WORK-LAW.md` | 硬规矩（不刷机/不推送/只读优先…） | 每轮开工先看 |
| `AGENT-MEMORY.md` | 长期记忆（红线、已证、判死） | 含 §8g/§8h 新增结论 |
| `METHOD-efficiency.md` | 降低试错的方法论 | 现役 |
| `EXIF-PROBE.md` | EXIF 文本通道（UserComment 117 B） | 现役，未实装 |
| `FILMSIM-EVIDENCE.md` | 11 卷拟合证据汇总 | 现役 |
| `capability-compare-3way.md` / `capability-inventory.md` | 能力对比 | 与 `notes/CAPABILITY.md` 互补；以 CAPABILITY 为准 |
| `feasibility-whitebox-isp.md` | 相机引擎当正向模型的可行性 | 下一阶段主线依据 |
| `research-external.md` | 外部资料摘要 | 现役 |

## 存档：日/阶段记录

| 文件 | 替代 |
|---|---|
| `DAILY-2026-12-01/02/03/04.md` | 各自当天记录；最新状态看 `notes/README.md` |
| `STATE-2026-11-16.md`、`STATUS-2026-11-16/18/19.md`、`NOW.md`、`SUMMARY.md` | `handoff/HANDOFF-CURRENT.md` → `notes/README.md` |
| `AUDIT-SELF-2026-11-16.md`、`DOCS-OPT-2026-11-17.md` | 文档自审记录，过程归档 |
| `READING-NOTES-S5.md`、`handoff-notes-2026-11-13.md` | 存档 |
| `evidence-regrade-2026-11-15.md`、`incident-2026-11-14.md` | 证据重定级/事故记录，结论已进 AGENT-MEMORY |

## 存档：handoff（全部被 S7 与 notes 取代）

`HANDOFF-CURRENT.md` `HANDOFF-N8.md` `HANDOFF-S4.md` `HANDOFF-S5.md` `HANDOFF-S6.md` `HANDOFF-S7.md` `HANDOFF-S7-PROMPT.md` `HANDOFF-GITHUB.md`
→ 现役入口 `notes/README.md` + `notes/00-SYSTEM.md`。

## 存档：计划（当时有效，现被 goal 取代）

`PLAN-2026-11-19.md` `PLAN-2026-11-21.md` `PLAN-2026-12-03.md` `SIDE-PLAN.md` `P4-PRODUCT-LINE.md` `ROADMAP-longterm.md`
→ 现役路线见 `notes/README.md` §目标、`docs/notes/CAPABILITY.md`。

## 存档：HSL / 六轴 / tone 实验（结论已收口，实验本身别重跑）

| 组 | 文件 | 收口结论 |
|---|---|---|
| HSL | `hsl-color-table-lab.md` `hsl-dataset-sim.md` `hsl-dataset-spec.md` `hsl-flag-enable.md` `hsl-gates-2026-11-14.md` `hsl-hook-plan.md` `hsl-real-gate.md` `s73-hsl-only.md` `s75-hsl-gate.md` | 标准档选择器关闭；12 区 per-mode 冻结（`notes/40-COLOR.md`） |
| 六轴 | `sixaxis-cellmap.md` `sixaxis-layout.md` | A 组活、B 组死；±150 安全（40-COLOR） |
| tone | `n3-hook-tone.md` `tone-selector.md` `s72-fourlooks.md` `s72a-hook-test.md` | 就地写 + 27 点重采样 + 弯曲门（40-COLOR） |
| hook | `hook-abi.md` `hook-scaffold.md` `route-table-vs-patch.md` `mode-key-map.md` | 结论已进 00-SYSTEM / 10-MENU |

## 存档：对比与外部项目

`compare-pen-f-ep7.md` `compare-reuse-verify.md` `PEN-F-REFERENCE.md` `PENF-CHECKLIST.md` `GITHUB-PROJECTS-COMPARISON.md` `GITHUB-PROJECTS-EM10-FAMILY.md`
→ 跨代地址不可搬的教训已进 AGENT-MEMORY；外部项目索引见 `research/INDEX.md`、`docs/refs/`。

## 存档：发布流程（一次性）

`RELEASE-CHECKLIST.md` `UPLOAD-CHECKLIST.md` `DEV-SCRIPTS.md` `ctx-map.md` `ctx-copymap.md`
→ 发布流程以发行仓 `docs/release/RELEASE-CHECKLIST.md` 为准。

## 怎么用这份索引

1. 找**现状**：`notes/README.md` → 五页子系统 → `CAPABILITY.md`
2. 找**某条结论的证据**：`notes/*.md` 的"证据"段 → 再回这里按组找旧实验
3. 找**术语**：`CONCEPTS.md`
4. 找不到时：`tools/doc_inventory.py` 生成 `docs/notes/_INVENTORY.md`，或直接 grep
