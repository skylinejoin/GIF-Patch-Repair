# Third-party notices / 第三方许可说明

本仓库新实现的工具、测试及生成器适用 [MIT](LICENSE)。未包含原实验图像、角色素材、第三方应用源码或依赖二进制。

| Component | Upstream license | Purpose |
|---|---|---|
| [OpenCV](https://github.com/opencv/opencv/blob/4.x/LICENSE) | Apache-2.0 for current 4.x | 特征匹配、变换及修补 |
| [opencv-python wrapper](https://github.com/opencv/opencv-python/blob/4.x/LICENSE.txt) | MIT | Python 包装及构建脚本 |
| [NumPy](https://github.com/numpy/numpy/blob/main/doc/source/license.rst) | BSD-3-Clause | 数组处理 |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | MIT-CMU (current upstream) | GIF 解码、量化及编码 |

这些依赖由用户另行安装；实际版本、随附库（含可能的编解码器）和许可证以安装包自带的声明为准。若未来分发 wheel、EXE 或依赖二进制，需逐项核对并保留必要声明。此清单不代表完整 SBOM 或法律认证。参见 [LICENSE-NOTES.md](LICENSE-NOTES.md)。
