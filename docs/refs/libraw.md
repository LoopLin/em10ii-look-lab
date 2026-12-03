# LibRaw

- 仓库：<https://github.com/LibRaw/LibRaw>（LGPL-2.1 / CDDL-1.0 双许可）
- 参考了什么：
  - ORF 的解析路径与白平衡/色彩矩阵字段位置，用来读我们自己的样张 EXIF 与 RAW；
  - 只作为**读取工具**在本地使用（`photos/EM102/*.ORF` 的提取）。
- 我们**没有**拿的：没有把 LibRaw 代码链接进我们的工具链；没有分发它的源码；没有用它的 demosaic 结果做拟合目标。
- 证据等级：工具使用。
