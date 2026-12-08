# 影像风格（Picture Mode）菜单顺序：来源与重排可行性

对象：Olympus E-M10 II v1.4 stock（`stock/OLY_E_120_1400_0000_0000.BIN`，sha `ff9d3023…2052`）。
地址为 RAM（block0 `analysis/00_0100_40300020.decoded.bin`，基址 `0x60021020`，文件偏移 = 地址 − 基址）。
证据等级：**【实测】**=emu/真机看到效果 ·【静态】=镜像字节/反汇编 ·【推理】=推断未证。

## 0. 结论

1. **顺序是数据，不是代码。** 由一张 23 项 `u32` 值序列决定：
   `0x6037F7C0` = `7,0,1,2,5,3,6,20,21,8,9,10,11,12,13,14,15,16,17,18,19,26,27`。
   【实测】只改这张表 48 B，emu 里 Cross Process 立刻出现在 Portrait 之后。
2. 每行的**名字/图标**不靠位置，而是按该 u32 去记录表 `0x60D717B8`（23×36 B）查【实测】。
   搬项时**不用**动记录表。
3. 另有**位置→裸名 sid** 表 `0x60C6D240`（23×u16），服务菜单以外的文本面（SCP 快速条/顶栏）
   【静态+推理】；要那几处也顺，需同步搬（§5-B）。
4. **只改它不够（真机已证，见 §8）**：显示顺序会变，生效画质按"槽位"另取；单改顺序数组在真机上
   表现为名字/画质错位并黑屏 ⇒ 此路放弃。

## 1. 顺序本体 `0x6037F7C0`（23 × u32，下标 0 起）

值 = 记录表 `0x60D717B8` 的 `value` 字段（内部档位码，非 colorTone 枚举）。

`7,0,1,2,5,3,6,20,21,8,9,10,11,12,13,14,15,16,17,18,19,26,27`
= i-Enhance, Vivid, Natural, Muted, Portrait, Monotone, Custom, e-Portrait, Color Creator,
Pop Art, Soft Focus, Pale & Light Color, Light Tone, Grainy Film, Pin Hole, Diorama,
**Cross Process**, Gentle Sepia, Dramatic Tone, Key Line, Watercolor, Vintage, Partial Color。

逐项地址 = `0x6037F7C0 + 4×下标`；关键点：下标 4 Portrait = `0x6037F7D0`(5)，
下标 16 Cross Process = `0x6037F800`(15)。

旁证【静态】：

- 表尾 `0x6037F81C` 紧接**另一张** 23 项序列（`7,0,1,2,5,3,0,11,16,1,14,…`，另一套次序），
  `0x6037F834` 之后还有多张 ⇒ 像"按机型/模式变体并列"的候选顺序表。
- `0x60390134` 起 0x14 步长指针表（26 项），条目 `{u32 序列指针, u32 0x400xxx, u32 0x600, u32 0x8000xxxx}`；
  第 12 项 `0x60390210` = `c0 f7 37 60 | c0 05 40 00 | 00 06 00 00 | d3 00 80 00` → `0x6037F7C0`。
- 无 `mov imm32` 直接引用 `0x6037F7C0`（经指针表间接消费）；read-watch 抓到读取点
  `0x602A4E88`（`mov (d1,a2),d3`，通用"取数组第 i 项"），见 `art-slots.md` §9。

## 2. 值→名字 `0x60D717B8`（23 × 36 B）

记录形态：`{u32 value, u16 type=4, u16 sid, u32 ptr=0x60D86C, u32 0×3, u32 0x60D86C, u32 0×2}`。
【实测】第 1 条 value 保持 7、sid 594→1713 ⇒ 第 1 行立刻显示 `2↗ Vivid`（`.tmp/mo_menu_probe.png`），
即行名按 **value 查表**、位置不动 ⇒ 本表是 value→(名字 sid, 图标) 字典，与顺序无关。

## 3. 菜单框架：选项表 `0x60D73B30`（45 × 20 B）【静态】

`{u16 id, u16 pad, u32 values_ptr, u32 nvalues, u32 ptrC, u32 ptrD}`；消费代码 `0x60A5DBE1`
（`setlb; mulqu 0x14,d1; add 0x60d73b30,d1; movhu (a0),d0; cmp d0,d3`，id 上限 `0x2d`=45）。
id 1 = Picture Mode：`values=0x60D717B8, n=23, C=0x60D73220, D=0x60D733B0`
（C=12 B 名字池，首项 sid 203 "Picture Mode"；D=图标池）。
`n=23` 是写死常量；重排不改项数 ⇒ 这条**不用动**。

## 4. 位置→裸名 sid `0x60C6D240`（23 × u16）【静态+推理】

下标 0 为 `0`，下标 1..23 = 各位置的**裸名** sid：
`145,1657,1658,183,1661,176,95,114,1270,67,68,66,65,64,69,61,60,63,62,1535,1800,1161,1162`。

消费者 `0x609A1B85`（由 `0x609A1B5B` 调）：`movbu (a1),d0`（`a1=this+0x328`=位置号，
`cmp 0x17` 守卫，合法 1..23）→ `add d1,d1` → `mov 0x60c6d240,a1; movhu (d1,a1),d0`
→ `call 0x60A58E15`（设文本 sid）。

【实测】主菜单渲染**不用**它：顺序表+裸名表一起改（`.tmp/mo_order.omemu.json`）后截图与
只改顺序表**逐字节相同**（`55057d87…`/`1217da06…`）⇒ 它服务别的文本面——SCP 快速条读的正是
1657/1658/183/1661（＝本表下标 2..5），与 `docs/firmware/beta/B95-ui-names.md` 吻合。
emu 不渲染 SCP（B36 记过 INFO 全黑），此条**只能真机验**。

## 5. 最小改法（已验证的那种）

### A. 必改：Cross Process 的 15 从下标 16 移到下标 5 —— `0x6037F7D4` 起 48 B

```
old  03000000 06000000 14000000 15000000 08000000 09000000
     0a000000 0b000000 0c000000 0d000000 0e000000 0f000000
new  0f000000 03000000 06000000 14000000 15000000 08000000
     09000000 0a000000 0b000000 0c000000 0d000000 0e000000
```

改后：i-Enhance, Vivid, Natural, Muted, Portrait, **Cross Process**, Monotone, Custom,
e-Portrait, Color Creator, Pop Art, Soft Focus, Pale & Light, Light Tone, Grainy, Pin Hole,
Diorama, Gentle Sepia, Dramatic, Key Line, Watercolor, Vintage, Partial Color。

### B. 可选（让 SCP/顶栏文本同序）：`0x60C6D242` 起 34 B

`0x003C`(60 = CrossProcess 裸名 sid) 从下标 16 插到下标 5：

```
old  9100 7906 7a06 b700 7d06 b000 5f00 7200 f604 4300 4400 4200 4100 4000 4500
     3d00 3c00 3f00 3e00 ff05 0807 8904 8a04
new  9100 7906 7a06 b700 7d06 3c00 b000 5f00 7200 f604 4300 4400 4200 4100 4000
     4500 3d00 3f00 3e00 ff05 0807 8904 8a04
```

**不动**：记录表、选项表、名字池 `0x60D73220`、图标池 `0x60D733B0`。
档位键仍按 value 派生（`ctx+8`），与位置无关 ⇒ ART 键 `0x0102006B` 不变【推理，未拍照证】。

## 6. emu 验证（无头；未出包、未写卡）

`node emu/bin/play.mjs --model E120 --lang en --no-browser --nvram off --start shooting --port <P> --patch <abs>.omemu.json`；
按键 `POST /api/input?sync=1`，截图 `GET /api/frame?after=0&t=<token>`；进列表 `menu→right→down→down→ok`。

| 场景 | 文件 | 首屏 sha | 观察 |
|---|---|---|---|
| stock | `.tmp/mo_menu_stock.png` | `2a02358d5a1f6336` | …Portrait, Monotone, Custom |
| 仅改顺序表 | `.tmp/mo_ord2_top.png` | `55057d87a0ad707e` | 第 6 行 `ART₈ Cross Process` 紧跟 Portrait ✅ |
| 仅改顺序表（底部） | `.tmp/mo_ord2_bot.png` | `1217da06a88e4844` | 原第 17 位已消失 ✅ |
| 顺序表+裸名表 | `.tmp/mo_order3*` | 同 order2 | 裸名表不参与本节渲染 |

选中第 6 行按 OK 正常回菜单、无报错。【实测】

## 7. 子挡位：Cross Process 的"效果 I / II"

【实测】该行 RIGHT → 两行页：**Filter Type**（I / II）+ **Add Effects**（OFF + 5 图案）；
描述符 `0x60D75690` 起 12 B 项 ⇒ **I/II = value 1/2**。键表里 Cross Process 只有
`0x0102006B → 0x604B90E3` 一条 ⇒ I/II 更像同一 handler 内改参数【推理】；存储字段未定位。详见 `docs/map/art-slots.md`。

## 8. 真机首测：名字动、效果不动（**已证：只改顺序数组不够**）

真机只刷 §5-A 那 48 B 后的结果（用户实测）：

- 菜单里 Portrait 之后那行**显示**"负片冲印"，名字依次后退 ✅；
- 但该行的**实际画质仍是原来的黑白**，EXIF 记录的也是黑白 ❌ ⇒ 显示顺序与生效画质是两套索引。

emu 侧同步复现（【实测】）：同一按键路径选"第 6 行"，
stock（第 6 行=Monotone）与 order2 补丁（第 6 行=Cross Process）的 after 快照
（`0x61500000..0x61600000` + `0x61C00000..0x61D00000`，2 MB）**逐字节相同**（差异 0 字节；
before 只差 1 字节瞬态）⇒ **落进设置的是"行号/槽位"，不是档位值**。

- 但 Shooting Menu 1 里 Picture Mode 行的图标**按值**渲染：stock 选第 6 行显示 `M`
  （`.tmp/mo_sel_S_after.png` `f35d4290…`），order2 选第 6 行显示 `ART₈`
  （`.tmp/mo_sel_P_after.png` `c385e5ea…`）⇒ 图标/名字走 `order[slot]`，属显示层，**不能**用它判断效果。
- 选 Natural（第 3 行）与第 6 行对比：after 仅差 26 B，全在 UI 队列/计数区 ⇒ 设置块不在这两段 RAM。

⇒ 结论修正：`0x6037F7C0` 只决定**显示顺序**；"第 i 行用哪个画质"另有一套**按槽位**的映射
（候选 = 36 B 记录表 `0x60D717B8` 被按槽位下标读，见 `art-slots.md`）。
**只搬顺序数组会导致"名字/画质错位"，真机上后果是黑屏——此路已放弃。**

## 9. 未闭合项

1. **SCP 快速条/顶栏顺序**未在 emu 观察（emu 不渲染 SCP）——§5-B 后需真机确认。
2. `0x6037F81C` 起多套变体序列用途未定；本机为何选 `0x6037F7C0` 未证。
3. `0x6037F7C0` 无直接代码引用；真正"取出并遍历这 23 项"的消费者未定位（仅指针表旁证）。
4. 改序后"打开菜单时光标落点"（`this+0x328` 位置号）与 value 的双向映射未实测。
5. 子挡位存储字段与读取者未定位（§7）。
6. "槽位→画质"的映射是数据（记录表按槽位读）还是代码 switch，未定案；
   定案方法：read-watch 记录表 `0x60D717B8`+0x33C（`{op:'watch',list:[{addr,len,kind:'r',action:'stop'}]}`），
   已在 emu 跑通（抓到 `0x602A4E88` 读顺序数组），但 shooting 态未见读记录表。
7. 顺序表是否另有校验和/签名覆盖未查（stock 容器未见校验逻辑，但未穷证）。
