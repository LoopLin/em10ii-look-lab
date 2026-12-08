# HSL-A9：JPEG close 标记包设计

状态：**已构建、已上卡、真机结果 negative**（PB270134–138，`close_seen` 全 0）。  
目标：确认 `0x60465D92` 是不是 JPEG 写卡完成后的真正 fclose；先只写标记，不 publish HSL。

## A9 真机结果（2026-11-27）

- 134（开机第一张）无 `P02D`；135 `P02D close_seen=0 flag=E1`；136–138 全部 `P02D close_seen=0 flag=E2`。
- `close_seen` 在 4 张里始终 0，说明 `0x60465D92` 也没有在 JPEG 收尾时执行（或 close 桩没有走到标记段）。
- 结合 A8（`0x604638C6`）和 A8B（`0x6046405C`）都为 0，**三个直接 `call 0x60564832` 站点全部被真机排除**。
- 结论：不能再猜 fclose 调用点；下一步先抓文件服务命令，确认 JPEG 收尾到底发了什么命令、有没有 close 命令。

## 0. 结论与证据等级

- **已排除（真机）**：`0x604638C6`（DCF_RECNODE）和 `0x6046405C`（CLOSE 包装）都不是 JPEG 收尾实际走的 fclose；A8/A8B 的 `close_seen` 在 120–133 全部为 0。
- **已定位（静态）**：全镜像只有三处 `call 0x60564832`；第三处是 `0x60465D92`。
- **高置信推断（静态链）**：`0x60465D92` 位于 `0x60465CBB`，被 `0x60465A72` 调用；`0x60465A72` 只被 `0x60463C91` 调用，即命令 `0x02000000` 的处理器。这个链像 JPEG/文件收尾。
- **未证**：它是否在每次 JPEG 写卡后执行、是否在 APP1 之后执行。必须用 A9 真机标记确认，不能把“很可能”写成“已证”。

## 1. 命令表

`0x604633A8` 是文件服务命令分发器：

- `d1 = *(a0+8)`，命令范围 `0x10000001..0x12000000`；
- `d1 += 0xF0000000`，取低 5 位做索引；
- 表 `0x605CDF28`，每项 8 B：`u32 cmd_low` + `u32 handler`；
- 先比较 cmd，再 `jmp (4,a0)`。

关键项：

| cmd 低位 | 语义 | handler |
|---|---|---|
| `01` | STREAM_OPEN | `0x604633FB` |
| `02` | STREAM_CLOSE | `0x6046340E` |
| `04` | STREAM_READ | `0x60463421` |
| `08` | STREAM_WRITE | `0x60463434` |
| `80` | CLOSE | `0x60463488` |
| `40000` | DCF_RECNODE | `0x60463807` |
| `200000` | DCF_RECABORT | `0x60463BC4` |
| `02000000` | 未命名，JPEG 收尾候选 | `0x60463C72` |

`STREAM_CLOSE` / `CLOSE` 都跳到 `0x60464035`；该包装在 `*(a2)!=0` 时于 `0x6046405C` 调 `0x60564832`。A8B 钩的就是这里，但真机未命中。

## 2. 目标调用点

```text
60465d8c: 5c 04        mov (4,sp),a0
60465d8e: b0 00        cmp 0,a0
60465d90: c8 09        beq 0x60465d99
60465d92: dd a0 ea 0f 00 b0 10   call 0x60564832,[d2,a2,a3],16
60465d99: 5c 08        mov (8,sp),a0
```

- 调用指令 7 B：`dd a0 ea 0f 00 b0 10`；
- 返回点：`0x60465D99`；
- 被调 fclose 的结尾是 `ret [d2,a2,a3],16`，所以桩里必须用同样的 `[d2,a2,a3],16` 调原函数，才能正确回收 16 B 栈。

## 3. 钩与桩

### 3.1 钩

`0x60465D92` 7 B 替换为：

```text
dc <disp32> cb cb
```

即 `jmp 0x605F2920` + 2 个 `nop`，返回点仍是 `0x60465D99`。

### 3.2 close 桩

```asm
    .am33
    .text
    .globl _start
_start:
    add -8,sp
    call 0x60564832,[d2,a2,a3],16
    mov d0,(4,sp)              ; 保存 fclose 返回值

    ; 无条件标记：每次走到这里都记 close
    mov 0x605F2A83,a0
    mov 1,d0
    movbu d0,(a0)              ; close_seen=1

    mov 0x605F2A88,a0
    mov (4,sp),d0
    movbu d0,(a0)              ; close_ret 低 8 位

    mov 0x605F2A80,a0
    clr d0
    movbu d0,(a0)              ; 清 armed，阻止 close 后 publish

    mov (4,sp),d0              ; 恢复 fclose 返回值
    add 8,sp
    jmp 0x60465D99
```

要点：

- 桩入口是 `jmp` 进来的，没有 16 B 调用帧；桩内 `call ... ,16` 自己分配、由 fclose 的 `ret ...,16` 回收，净栈不变。
- `d0` 保存到栈上，避免标记代码覆盖 fclose 返回值。
- 标记无条件写，不依赖 `armed`；否则 first-shot/close 早于 APP1 时会再次得到 0。
- 不再调用 publisher A；本包只证明 close 路径。

### 3.3 APP1 标记

沿用 A8B 的 96 B 模板，但 magic 改 `P02D`：

| UserComment 偏移 | 字段 |
|---|---|
| `+0x6C` | `P02D`（50 30 32 44） |
| `+0x70` | `close_seen`（上一张 close 是否执行） |
| `+0x71` | `close_ret` 低 8 位 |
| `+0x72` | A 钩 flag（E0/E1/E2/E3/1/2/3） |
| `+0x73` | A 钩 branch code |

APP1 在 JPEG 数据写入之前执行，所以 **close 标记天然滞后一张**：

- 第 1 张：`close_seen` 应为 0（boot 初值）；
- 第 2 张：若第 1 张的 close 真执行，`close_seen` 应为 1，`close_ret` 非 0；
- 第 3 张：继续为 1（除非被重置）。

如果第 2/3 张仍为 0，说明 `0x60465D92` 也不是 JPEG 收尾；届时停止盲试，转向 look 安装链/备选 1。

## 4. 预期与判据

| 现象 | 解释 |
|---|---|
| 第 1 张 `P02D close_seen=0` | 正常，boot 初值 |
| 第 2 张 `close_seen=1`，`close_ret` 非 0 | `0x60465D92` 是 JPEG close，路径成立 |
| 第 2 张 `close_seen=1`，`close_ret=0` | close 执行了，但返回 0/参数异常，需看 fclose 参数 |
| 第 2/3 张仍 0 | 该点不是 JPEG close，停止盲试 |
| 无 `P02D` | APP1 模板没执行/被覆盖，先查 APP1 钩 |

## 5. 静态门与模拟

构建后必须过：

- `audit_beta_pack`；
- `patch_check --jump`：`0x60465D92` 和 APP1 钩都要 PASS；
- `check_stub_region`；
- `second_verify --allow`；
- `model_gate`；
- 解码后核对 7 B 钩、桩内 `call`/`jmp` 的 rel32、返回点 `0x60465D99`；
- libsim：至少验证 close 桩入口能执行、`close_seen=1`、`close_ret` 写入、返回 `0x60465D99`；若 fclose 在 libsim 里不可执行，需在桩里加一个只读测试入口或断点，不能把“没跑完”当通过。

## 6. 风险

- `0x60465D92` 可能也被非 JPEG 文件调用；无条件标记会污染 close_seen，但不会改图像。先接受；若发现误标，再加命令/上下文过滤。
- close 桩在 JPEG 写卡收尾执行，栈/寄存器必须完全复原；`d0` 返回值、`d2/a2/a3`、16 B 栈都要核对。
- 本包不 publish HSL，不改 12×24 表，不动 mask；只是把 close 事实写进下一张 EXIF。
- 仍不写卡，直到设计审计通过；真机只拍 3 张，不连拍。

## 7. 下一步

1. 按本设计写 `tools/build_hsl_a9.py`；
2. 先静态构建，核对 7 B 钩与 rel32；
3. 过门 + libsim；
4. 设计审计通过后写第 21 张卡；
5. 用户刷 A9，拍 3 张，读 `P02D` 的 `close_seen/close_ret`。

不派新子智能体；不写卡/不刷机直到审计通过。
