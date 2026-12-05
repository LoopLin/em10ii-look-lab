# 地图卡（Map Cards）

Phase 0 的“一张卡只回答一个问题”工作单元。目标不是把 15 MB 全写一遍，而是把
L2 的 9 站、L3 的 10 个核心用例，压成可查询、可校验、可交接的卡片。

## 单一事实源

- **源文件**：`<id>.json`（schema `em10fw/map-card/1`）
- **生成文件**：`<id>.md`（由 `tools/map_schema.py --render` 生成，不要手改）
- **索引**：`_INVENTORY.md`（旧文档入库清单，由 `tools/map_schema.py --inventory` 生成）

## 命名

- 小写 kebab-case，例如 `hsl-standard-gate`、`preview-fork`、`fileif-task-context`
- 边界卡用 `*-boundary`：`video-boundary`、`art-boundary`、`recovery-boundary`
- 一张卡只回答一个问题；跨站的大链拆成多张卡，用 `links` 串起来

## 必填字段

`schema`, `id`, `title`, `status`, `layer`, `summary`, `addresses`,
`functions`, `data`, `gates`, `calls`, `evidence`, `unresolved`, `owner`,
`revision`, `updated`

`layer` 取值：`L1`（地址/字节）、`L2`（图像管线站）、`L3`（整机用例）、
`boundary`（边界卡）。

`status` 取值：`draft` → `reviewed` → `verified` → `frozen`；废弃用 `superseded`。

## 证据等级（只能用这四个）

| 等级 | 含义 |
|---|---|
| `真机` | 真机实测/对账；有可复现步骤或照片/EXIF 证据 |
| `模拟` | libsim / strict / om-emu 跑过；不等于真机 |
| `静态已证` | 写者与读者都能逐条指到 PC，或指令字节可复核 |
| `静态推断` | 只有一侧证据 + 结构/命名/旁证 |
| `未证` | 只有文档级说法或完全缺失 |

`reviewed` 及以上至少要有 3 条 evidence，且至少 1 条不是 `静态推断`/`未证`。
`verified` 及以上至少要有 1 条 `真机` 或 `模拟`。

## 命令

```bash
# 校验全部卡（Phase 0 不要求全 reviewed，draft 也校验结构）
python tools/map_schema.py --check docs/map/map-cards

# 渲染人读 md
python tools/map_schema.py --render docs/map/map-cards

# 旧文档入库清单
python tools/map_schema.py --inventory docs/map

# 查询
python tools/map_query.py --addr 0x604B7AFF
python tools/map_query.py --use-case still_write
python tools/map_query.py --field ctx+0x3C0
python tools/map_query.py --list
```

## 纪律

- 不把“文档这么说”当 `静态已证`；没有 PC/字节/真机证据就写 `静态推断` 或 `未证`。
- `unresolved` 必须写“下一步怎么拿”，不能只写“待查”。
- 卡片不产出固件补丁；补丁仍走五道门 + 一包一问。
- 不向 GitHub 推送；不刷机，除非用户明确说。
