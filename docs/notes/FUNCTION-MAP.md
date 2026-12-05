# FUNCTION-MAP —— E120 函数/交叉引用索引

> 自建索引，替代 Ghidra 的 xref 查询（Ghidra 12.2 已下但暂未用）。
> 工具：`tools/func_index.py`（线性反汇编整块 block00，产出 calls / imms / funcs 三张表）。
> 数据：`.tmp/func_index.json`（28 MB，可重跑）。基线 sha256 `ff9d3023…2052`。

## 规模（2026-12-05 实测）

| 指标 | 数值 |
|---|---|
| 扫描 | block00 全块 21,364,672 B |
| 指令 | 13,595,245 |
| 无法解码 | 19,802（0.15%） |
| `call` 指令 | 365,416 |
| 函数入口（被 call 过的地址） | **59,190** |
| 不同 32 位立即数 | 461,649 |
| 耗时 | 139.9 s |

对比：`em10-fw`（Mark I）的 Ghidra 库是 67,616 个函数。数量级一致。

## 用法

```
python tools/func_index.py --limit 1048576     # 试跑 1 MB（8 s）
python tools/func_index.py                     # 全块（140 s）
python tools/func_index.py --q 0x60eb8e8b      # 查某地址：谁调用 / 谁引用
```

## 已用它解出的链（更新器）

| 地址 | 角色 | 证据 |
|---|---|---|
| `0x60eb8522` | 遍历 item 描述符表、构造参数 | 反汇编 |
| `0x60eb8922` | item 类型分发（switch） | 反汇编 + 跳转表 |
| `0x60eb8a2d` | switch 本体（`cmp 0x12` + `jmp (a0)`） | 反汇编 |
| `0x60f6f59c` | 19 项跳转表 | 数据 |
| `0x60f6e958` | 11 条 item 描述符（size/name/count/type） | 数据 |
| `0x60eb8e8b` | 共享 worker（读文件→校验→写 flash） | 9 个调用点 |

## 已知局限

- 线性扫描在数据区会误判（0.15%），**查到的 xref 需再看反汇编确认**。
- 只索引了 block00；block01/02 未扫。
- 立即数索引包含数据区里的"伪立即数"，噪声大，查地址时优先看 `called by`。
- 函数边界来自 `call` 目标，**间接调用/跳转表目标不会自动成为函数入口**（如 `0x60eb8922` 是从 `0x60eb8864` 直接 call 的，没问题；但 handler 们不是）。
