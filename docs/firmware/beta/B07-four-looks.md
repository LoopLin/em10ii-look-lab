# B07 四套 look 包

每包 = tone（相机口径重采样）+ 168 指针全指同一张 + 色度 k=0（含实测补偿）+ 矩阵 m0 + 门补丁。

| look | 文件 | sha256 前 16 |
|---|---|---|
| reala_ace | `build/B07_reala_ace.BIN` | `b39b42bc4917e46b` |
| astia | `build/B07_astia.BIN` | `3c96e0fcc6ea224d` |
| eterna | `build/B07_eterna.BIN` | `c84c98a6b3d0ac1a` |
| bleach_bypass | `build/B07_bleach_bypass.BIN` | `19a33fd0554c52f0` |

四份都过了独立回读：tone / pool / chroma / matrix / gate 字节 / 容器大小。

未上卡。要试哪一套，拷 `build/B07_<look>.BIN` → `I:\DCOLYMP\E1209999.BIN` 即可。
