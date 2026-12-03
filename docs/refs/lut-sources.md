# LUT 来源：abpy/FujifilmCameraProfiles 与 Kodak Hald 组

- 来源：<https://github.com/abpy/FujifilmCameraProfiles>；Kodak Hald CLUT 组来源不明（本地已有素材，无法确证出处）。
- 许可：abpy 仓库以"公开参考"发布，未附明确再分发许可；Hald 组来源不明。
- 我们怎么用的：
  - 富士 11 个 32³ cube：**线性光进/出**，读法 `reshape(17,17,17,3).transpose(2,1,0,3)`；
  - 柯达 9 张 Hald PNG（4096²=Hald256、1728²=Hald144）：**sRGB 进/出**；
  - 只做**本地拟合目标**，拟合结果是参数（tone 曲线 + 3×3），不是 LUT 本身。
- 我们**没有**拿的：**不随仓库/Release 分发任何 cube/hald/PNG**；不把 LUT 文件放进文档；不在正文贴大段 LUT 文本。
- 风险与处置：
  - 参数（tone 曲线数值）是派生数据，可能被视为衍生作品——发行版**不发参数文件**，只发生成器与复现步骤；
  - Kodak 组来源不明：文档只写"参考目标"，不写具体下载来源，也不分发原文。
- 证据等级：静态（素材在本地，未随仓库）。
