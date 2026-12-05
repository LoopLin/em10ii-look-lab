# HSL-B 方案：给标准档造一个 look 对象

> 2026-11-25，用户决定“直接按 B 方案来”。本文只做分析与任务分解，不构建、不写卡、不刷机。
> 证据等级：真机（HSLGATE2 计数器）、静态（反汇编）、推理（对象 schema）；未证项逐条标出。
>
> **2026-11-25 晚 t151 闸门结果：B1 暂不能开始。**
> - ART 下 `O=*(ctx+0x3C0)` 是否非 0 **静态未证**；只有写者/读者链，P0 断点未跑。
> - `O` 不是 HSL 子对象：三个槽 `X+0x668 + idx*0x1058`（4,184 B/槽），至少含 `+0x10` ds 指针与 `+0x1D..+0x80` 的 100 B look 块；`+0x18/+0x1A` 未证。
> - refcount 在对象外（`u16[X+0x394C]`），release 只减不 free；克隆风险高。
> - ART selector 使用字面量表 `0x605F5A64/0x605F0798`，不读 `O+0x10`；**只换 `O+0x10` 的 hybrid 对 ART 无效**。
> - 因此 B 从“克隆 0x84 B HSL 子对象”升级为“造完整 look 对象或改 selector 表”，风险/工作量都变大。A′ 仍是主线；B1 要等 ART P0 证明 O 非 0 后再评估。
>
> **用户硬约束（2026-11-25）：ART 不是一种模式，是 14 种模式的集合；不能只测一个 ART 就概括。**
> - B0-P0 必须枚举 14 个 ART 子模式，至少给出每个子模式对应的 `ctx+0x1C`/mode 码与 O/C 读数；若只测代表样本，必须证明 O 在该样本内不变。
> - **UI/菜单索引表不再是硬禁区（用户 m11859 废除）**：如果最终确认必须改 UI，可以改。但前几代只改 UI 数字/索引表并没有效果——**UI 标签/索引 ≠ 运行状态**。任何 UI 改动必须同时证明“UI → 设置字段/模式状态 → 真正的 consumer”三段；只改索引表不算。
> - 优先级仍是纯结构/钩子 > UI 改造。UI 是最后手段；改之前先用 om-emu 确认这个菜单项写的是哪个字段，再在真机验证同一个字段确实改变 consumer。

## 1. 目标

让 E-M10 II 的**标准拍照档**（P/A/S/M + Natural/Vivid/Muted/Portrait）拥有可用的 12 区 HSL，而不进入 ART / Color Creator 这类独立模式。

做法不是改 H1 条件，也不是直接调 publisher A，而是：

> 在 seg3 合成/克隆一个标准链认的 look 对象，把 `ctx+0x3C0` 指向它，让标准链自己走“有 look”的路径。

## 2. 已知事实

- 标准档 `ctx+0x3C0 = *(X+0x3938)` 为 0；H1 每帧执行（579/758 次），但 `ctx+0x0C` 恒 0，F00D/A200/A600/other 四类计数全 0（HSLGATE2，PB250071/072）。
- 结论：标准档不是“有一道 F00D 门被关”，而是**没有 HSL 载体/look 对象**；H1 只是空上下文里的早读点。
- 标准档只跑 publisher B `0x604B93D8`（只写 out+0x2A4 记录），不跑 publisher A `0x604B922D`（写 mask/十 bank）。
- publisher A 是叶子函数：`a0=ds`、`a1=out`、`d0=mask`，帧 `[d2,d3,a2,a3],0x50`，无内部 call、无返回值；它本身不置 bit16。
- bit16 唯一写者 `0x604B9F6F`，在标准 builder `0x604BA774` 内；uploader 真门是 `out+0x41C != 0` 且（flag16 或 `ctx+0x64&1`）。
- B77“表到了、画面不变”最可能是 mask=0；page enable 是页头 `+0x34/+0x38`（PH/PL），不是 `dst+0x3F8`。
- ART/Color Creator 是独立模式；Color Creator 与标准档同级，不能作为“标准档 + WB”的载体（用户已排除）。

## 3. B 到底改什么

B 只碰影像处理层：

1. 一个代码钩：在标准链某处把 `ctx+0x3C0` 指向合成对象；
2. 一个对象：约 0x84 B，放在 seg3 空区；
3. 对象里的 HSL 字段/表：12 区记录、mask、bank 指针。

不碰：bootloader、刷机协议、fileif/SD 驱动、传感器/镜头/电源/对焦驱动、原厂分区表。

## 4. 对象 schema：当前已知与未知

| 偏移 | 已知/推测 | 证据 | 风险 |
|---|---|---|---|
| +0x00 | 类型/ID 或自指针 | 未证 | 填错会被当别的对象 |
| +0x04 | ctx/宿主指针？ | `ctx=*(obj+4)` 在 publisher 链出现 | 未证 |
| +0x08 | flags（bit16 等） | t139 只证 out+8，不是对象+8 | 不能直接套 |
| +0x0C/+0x0E | C0/C1 | H1 读 ctx+0x0C/0x0E | 标准档恒 0 |
| +0x18/+0x1A | 未知，无静态中性值 | t137 | 填 0 可能黑屏 |
| +0x38 | R38，bit28 | H1 读 ctx+0x38，值 0xC0000000 | 语义未证 |
| +0x3C0 | tone 缓存指针 | `ctx+0x3C0` 是宿主字段，不是对象内 | 写者未定位 |
| +0x2A4.. | HSL 记录 | publisher B/A 写 | 记录布局已知一部分 |
| +0x3C4 | mask/发布标志 | publisher A 写 | 需与 mask 一致 |
| +0x41C/0x420 | tone 表 A/B 指针 | H2 读到 | 不是 HSL 门 |
| +0x1434 | 区参数 | publisher A 写 | 未证 |

**关键未知**（B0 必须回答）：

1. `ctx+0x3C0` 指向的到底是“完整 look 对象”还是“HSL 子对象”？
2. 对象 0x84 B 的完整布局：类型、ds/out、tone/matrix/chroma 指针、refcount、释放钩。
3. 谁分配/注册/释放它；标准链会不会对假对象做 refcount++/--。
4. `ctx+0x3C0` 的写者链：`*(host+0x146C)` → `X+0x3938` 之外还有谁写；能否一次设置、不被每帧覆盖。
5. 有没有可克隆的真实对象：ART/Color Creator 的 `ctx+0x3C0` 实例；Vivid/Natural 标准档没有对象。
6. 克隆后是否会把 ART 的 tone/矩阵/色度一起带进标准档；若是，必须把 tone/matrix/chroma 指针换回标准值，否则“HSL 有了，look 变了”。

## 5. 工作包

### B0 — 对象侦察（只读，不构建）

- 在 ART/Color Creator 真机/模拟器里抓 `ctx+0x3C0` 指针和 0x84 B 对象；记录对象在 RAM 的地址、周围指针、refcount。
- 用 publisher A/B、consumer、uploader 的读写偏移反推字段；标出每个字段的读者/写者。
- 找 `ctx+0x3C0` 的写者/清零点；判断能否在标准链入口前设置一次。
- 判断对象是“完整 look”还是“HSL 子对象”；这决定 B 是否会把 ART look 带进来。
- 产物：`docs/color/HSL-B-OBJECT.md`（布局表 + 证据 + 未证项）。

### B1 — 克隆模型（模拟器）

- 取一个真实对象作为模板，克隆到 seg3；先不改任何字段，只把 `ctx+0x3C0` 指向克隆。
- 模型预测：标准链应开始跑 publisher A、写 mask、置 bit16、过 uploader；图像应先保持原样（若对象是完整 look，可能变成 ART）。
- 若对象是完整 look：做 hybrid，把 tone/matrix/chroma 指针换回标准 Vivid/Natural 的指针。
- 只跑 libsim/om-emu；不写卡。

### B2 — 只读激活（真机，最小）

- 只装“指针 + 克隆对象”，不改 HSL 表；看标准链是否接受对象。
- 用 P1B/P1C 仪表读：publisher A 命中、mask、bit16、uploader 门、页头 PH/PL。
- 两张照片；第一张可能仍空白；不允许写卡崩溃。
- 若 O 仍 0、publisher A 不命中、或崩溃：回退 P0S0B，B 方案暂停。

### B3 — HSL 使能（真机）

- 对象被接受后，再填 HSL 12 区记录/mask/表；先只开一个区（例如红），确认局部变化。
- 逐区扩展到 12 区；每步一张，不一次全开。
- 若计数器全对但画面不变：查 consumer/uploader/页头，不继续加表。

### B4 — 产品化

- 四档 look 与 HSL 的组合、卡上选择、回退；但 LOOKS loader 仍冻结，不在 B 里解冻。
- 只有 B3 稳定后才谈。

## 6. 决策门

B0 结束必须回答：

- [ ] 对象是完整 look 还是 HSL 子对象？
- [ ] 对象布局是否有 ≥80% 字段有读者/写者证据？
- [ ] 是否有真实对象可克隆（ART/Color Creator）？
- [ ] `ctx+0x3C0` 能否安全设置一次？
- [ ] 克隆后标准 look 是否不变？

任一为否，B 不进入 B1；先补证据或退回 A′/停止。

B1 结束必须回答：

- [ ] 克隆对象后 publisher A 是否命中？
- [ ] mask/bit16/uploader 门是否过？
- [ ] 图像是否保持标准 look（或可控变化）？
- [ ] 是否无 fault/黑屏？

B2 结束必须回答：

- [ ] 真机 O 是否非 0 且稳定？
- [ ] 是否不崩溃、能写卡？
- [ ] 仪表是否能读到 publisher A/mask/bit16/uploader？

## 7. 安全与恢复

- 克隆真实对象，不从零填未知字段；未知字段保持模板值。
- 对象和表放 seg3 空区；不碰 fileif/驱动/bootloader。
- 不在 JPEG 写卡事务内做文件 I/O；B 的对象初始化放在标准链入口前。
- 每包只改一件事；先模拟器，再只读真机，再 HSL。
- 恢复：卡上保留 `E1200001.BIN`；异常时回刷 `P0S0B`/原厂；电池满，不断电。
- 变砖风险：B 不写启动区；最坏是运行期崩溃/boot loop，通常可由原厂卡恢复；但刷机本身仍有断电风险。

## 8. 现在就要做的三件事

1. **抓对象**：在 ART/Color Creator 下抓 `ctx+0x3C0` 和 0x84 B 对象；确认它是完整 look 还是 HSL 子对象。
2. **画布局**：把对象每个字段的读者/写者标出来，尤其 refcount、tone/matrix/chroma 指针、+0x18/+0x1A。
3. **判 hybrid**：如果对象是完整 look，先设计“克隆 ART 对象 + 换回标准 tone/矩阵/色度指针”的 hybrid，否则 B 会把 ART look 带进标准档。

## 9. 非目标

- 不通过 B 解冻 LOOKS loader。
- 不把 Color Creator 当标准档载体。
- 不在 B0/B1 阶段写卡/刷机。
- 不承诺“B 一定不崩”；只承诺先模拟器、再只读、再一次一改。

## 10. 证据等级

- 真机：HSLGATE2 计数器、H1/H2 探针、P1C 崩溃。
- 静态：publisher A/B、bit16、uploader、consumer 反汇编。
- 推理：对象 0x84 B 布局、refcount、hybrid 方案。
- 未证：对象完整 schema、生命周期、`ctx+0x3C0` 写者、标准 look 是否保持不变。
