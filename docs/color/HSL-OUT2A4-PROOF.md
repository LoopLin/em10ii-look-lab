# out+0x2A4 是不是标准档的 HSL 入口

Status: static proven, real-machine not re-tested  
Date: 2026-11-28  
Evidence: 静态（stock 解码 blob `analysis/00_0100_40300020.decoded.bin`，base `0x60021020`）

## 结论

**不是“消费者直接读的 HSL 表入口”。**

`out+0x2A4` 是一张 **12 条记录 × 24 B = 288 B** 的 per-zone 参数表；stock 的 look 装配代码会写它，H2 会改它。但 HSL 消费者门 `0x60479A77` **不直接读 `out+0x2A4`**；它读的是 `out+0x1434..0x1458` 的十个指针，每个指针指向一块 512 B 的 bank。

所以：

- 如果“入口”指 **look 装配写入的 12 区表**：`out+0x2A4` 是。
- 如果“入口”指 **HSL consumer 实际读的表**：`out+0x2A4` 不是；consumer 读十指针。

## 证据

### 1. `out+0x2A4` 的结构

`0x604AB4AE`（H2）从 `out+0x2A4` 开始，以 **24 B 步长** 读写 12 个 16-bit 字段：

```
604ab4b6  mov (676,a0),d0     ; out+0x2A4
604ab4c5  mov d0,(676,a1)
604ab4cd  mov (700,a0),d0     ; +0x2BC，+24
...
```

它只改每条记录的第一个 16-bit 字段，不是整张 288 B 表。

`0x604B922D`（publisher A）从 ds 的 24 B 记录读入，写到 `out+0x2A4`：

```
604b9286  mov (40,sp),a2      ; ds 记录
604b928f  movhu (a2),d2
604b929d  mov d2,(a3)         ; out+0x2A4
...
604b92f4  add 24,a0
604b92fe  add 24,a1
```

### 2. 标准 look 装配会写它

`0x604AB437` 按 `arg+0x30` 的 look code 选三组表：

- `0x0102007A`
- `0x0103007A`
- 其它（标准档走这一支）

它写 `out+0x3C4`（mask）和 `out+0x2A4` 的 12 条记录。它是 **look 装配/参数设置**，不是帧内 consumer。

### 3. consumer 不直接读 `out+0x2A4`

`0x60479A77` 的门：

```
60479a79  mov (964,a0),d0     ; out+0x3C4
60479a7d  cmp 0,d0
60479a7f  beq 0x60479a92      ; mask=0 -> d1=0
...
60479aae  mov (5172,a0),a3    ; out+0x1434
60479ab2  mov (5176,a0),a1    ; out+0x1438
...
60479abb  mov (a3),d2
60479abd  mov d2,(a0)
60479ac0  mov (a1),d0
60479ac3  mov d0,(a0)
```

它把十个指针指向的 **512 B bank** 拷进工作数组；没有一条 `(676,a0)` 读取。

### 4. 标准 V/N/M/P 为什么可能不消费

- `ctx+0x3C0=0` 时，`0x604B974D` 直接走 `0x604B9786`，**stock publisher A 不跑**，十指针不会被 publisher 填。
- 若 `out+0x3C4=0`，consumer 门直接返回。
- T 系列直接写 `out+0x2A4` + 开 `out+0x3C4`/bit16，但没有铺十指针；consumer 若走十指针路径，读到的是空/旧指针。这能解释“有卡首张重启、无卡正常”的共享缓冲冲突。

### 5. 十指针是 ds 的十个 bank 指针

`0x604B922D` 在 `0x604B936D..0x604B93D1` 写入十个指针；值是 **ds 基址 + 固定偏移**，不是 `out+0x2A4`：

| out 指针 | ds 偏移 |
|---|---|
| `out+0x1434` | `ds+0x150` |
| `out+0x1438` | `ds+0x690` |
| `out+0x143C` | `ds+0x2D0` |
| `out+0x1440` | `ds+0x450` |
| `out+0x1444` | `ds+0x810` |
| `out+0x1448` | `ds+0x990` |
| `out+0x144C` | `ds+0x510` |
| `out+0x1450` | `ds+0xA50` |
| `out+0x1454` | `ds+0x5D0` |
| `out+0x1458` | `ds+0xB10` |

十指针不是一张表，而是 **5 对、共 10 个 512 B bank**。`0x60479A77` 把它们按对拷到 `out+0x1400/0x1600/0x1800/0x1C00/...` 的工作数组。

因此 A11F “十指针全部指向 `out+0x2A4`” 是错误铺路：consumer 会从 `out+0x2A4` 读 512 B，但那只是 288 B 的 setup 表，后面是别的 out 字段；这不是 stock 的 bank 布局。

## 判定

- `out+0x2A4` = **12 区 setup/staging 表**，不是 consumer 的最终表。
- “标准档 HSL 入口”若指 consumer 实际读的表，答案是 **否**；consumer 读的是 `out+0x1434..1458` 十指针指向的 **ds 的 10 个 512 B bank**。
- 若十指针在标准 V/N/M/P 中恒为 0/不被填，则标准档根本不吃这套 HSL，T 系列方向应停止；A11F 把十指针指向 out+0x2A4 也不是 stock 布局，失败不能证明“标准档不消费”，只能证明“铺路错误”。

## 下一步

1. 找 `0x604B922D` 的十指针写入是否只发生在 `ctx+0x3C0 != 0` 的 look 对象路径；标准 V/N/M/P 是否也走。
2. 找 `0x60479A77` 的十指针 bank 内容来源：是 ds 的 12×24 表，还是别的 LUT。
3. 在未证明十指针被标准路径填充前，不再构造“写 out+0x2A4”的包。

## 证据等级

- 静态已证：结构、写入、consumer 读十指针、不直接读 0x2A4。
- 推理：标准 V/N/M/P 不消费；T 系列重启来自共享缓冲冲突。
- 未证：十指针是否在标准路径被填；bank 的具体语义。
