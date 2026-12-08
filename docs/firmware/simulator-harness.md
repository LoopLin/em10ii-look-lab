# 离线 MN10300 模拟器（GNU libsim）—— 自建记录

目标：照 fishcu PEN-F 项目的路子，用**真正的 GNU MN10300 模拟器**跑 E-M10 II 的
主块代码，只看「CPU 交给 ISP 的那张单子」，不去猜 ISP 硬件。

## 一、工具链（本机从零搭）

本机原本没有任何 C 编译器。步骤：

1. 下载 MSYS2 基础包（`https://repo.msys2.org/distrib/msys2-x86_64-latest.tar.xz`）解到
   `G:\em10fw\.tools\msys64`，首次运行 `usr/bin/bash.exe` 生成 pacman 密钥。
2. `pacman -Sy --noconfirm --needed mingw-w64-x86_64-gcc make`。
   **坑**：包里的 `gcc.exe` 等是硬链接，MSYS2 解包建链失败（`warning: Can't create '...'`）。
   修法：用 python + `zstandard` 读 `var/cache/pacman/pkg/*.pkg.tar.zst`，把每个
   `tarfile.LNKTYPE` 成员在目标存在、自身缺失时补 `os.link`（失败退 `shutil.copy2`）。
   本项目一次补了 808 个。
3. gcc 能跑的两个前提（否则 `cc1` 静默退出或 `Cannot create temporary file`）：
   - `export PATH=/usr/bin:/mingw64/bin`（**不要继承外层 PATH**，外层 winux 有临时路径）
   - `export TMP/TEMP/TMPDIR=G:/em10fw/.tmp/gtmp`

## 二、编译模拟器

- 源码：binutils-gdb 提交 `87ffb882e0f4d73401a0746177ffabb8e8bbe4ac`
  （`https://gnu.googlesource.com/binutils-gdb/+archive/<commit>.tar.gz`）。
  **该 archive 的 SHA 每次下载都不同**（googlesource 动态打包），以提交号为准。
- 解到 `.tmp/olya/toolchains/mn103-gnu-src`，跑 `python tools/prepare_mn103_sim.py`
  打上游的 strict-mode 补丁（两个文件 pristine SHA 可校验）。
- configure（`.tmp/configure_sim.sh`）：
  `--target=mn10300-elf --host/--build=x86_64-w64-mingw32 --disable-gdb/-gdbserver/
  -binutils/-gas/-ld/-gprof/-gprofng/-nls/-werror --without-debuginfod --enable-sim
  --disable-sim-hardware`
- `make -j4 all-sim MAKEINFO=true`（`.tmp/make_sim.sh`）→ `sim/mn10300/run.exe`。
- 链接 harness（`.tmp/build_harness.sh`）：`$(LINK) mn10300/penf_runner.o
  mn10300/libsim.a $(filter-out -l%,$(SIM_COMMON_LIBS)) $(LIBS)` →
  `penf-mn103.exe`。libtool 在 Windows 上会生成 **wrapper exe（52 KB）**，
  真程序在 **`.libs/penf-mn103.exe`（13 MB）**——必须用后者。

## 三、为 Windows 打的三个补丁（都在 `tools/mn103_runner.c`）

- `#ifndef SIGTRAP / #define SIGTRAP 5`：mingw 没有 SIGTRAP，编译报错。
- `_setmode(0, _O_BINARY); _setmode(1, _O_BINARY);`：Windows 的 stdin 默认文本模式，
  会把 0x0A 翻成 0x0D 0x0A，导致 `Truncated harness input`。
- 链接时把 `-lws2_32` 这类开关从依赖里过滤掉（`$(filter-out -l%,...)`），
  否则 make 报 `No rule to make target '-lws2_32'`。

## 四、驱动：`tools/em10_run.py`

协议与上游 `penf_emulator.py` 相同（magic `PFMN002\0`），只是把镜像换成 E-M10 II 主块
（`analysis/00_0100_40300020.decoded.bin`，基址 `0x60021020`）。

推荐用法是把**整个镜像当一个 rx 区**映射（21 MB，harness 上限 256 MB），再补一块
可写 scratch，这样只有当代码真的去读外设/未映射地址时才会停：

```
python tools/em10_run.py --pc 0x60483209 --stop 0x60483259 \
  --reg A0=0x61E00000 --reg A1=0x61E02000 --reg D0=1 \
  --rw 0x61E00000:0x8000 --dump 0x61E00000:0x20 --limit 5000
```

要点：
- `--stop` 给**函数 ret 指令的地址**（不是返回地址哨兵），执行到它就停，状态干净。
- 结果里的 `status` 有 `returned / breakpoint / memory_fault / instruction_fault /
  simulator_stop`；`fault` 会带出 `kind/pc/address/size`——**这就是「第一个未建模访问」**，
  正是我们要的「单子还没交出去」的那一刻。
- capture 区返回 JSON 字段 `hex`（不是 `data`）。

## 五、第一个验证（已通过）

目标：`0x60483209`（tone 表登记 API），参数 `a0=对象`、`a1=槽位指针`、`d0=force`。

```
obj+0x3938 = 0x605d8144   counter = 0   slot = 0x0
status: returned   insns: 30
```

即：槽位里的表指针被登记进 `obj+0x3938`、槽位被清零、解锁后正常返回——与静态反汇编
推出的语义逐条吻合（`0x60483209` → 计数分支 → `mov d0,(14648,a2)` → `clr d0; mov d0,(a0)`
→ `call 0x6008850a` 解锁）。

## 六、下一步

1. 用 `--stop` 逐层跑「谁调用 `0x60483209`」（`0x6048306E` / `0x60483137`），
   看它登记的是哪张表；
2. 跑到 `0x60479960`（LUT 上传）那一刻，把 `out+0x1230` 的内容取出来——那就是
   真正进 ISP 的 tone；
3. 把这张表换成 film 曲线，出 S22。
