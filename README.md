# GIF Patch Repair

A lightweight, mask-based tool for repairing local defects in opaque animated GIFs. It uses OpenCV inpainting, optional SIFT/RANSAC tracking and a shared GIF palette.

一个轻量的 GIF 局部修复实验工具。适合处理自己制作或已获授权的动画中的局部瑕疵，例如抠图边缘、合成碎片与小面积损伤。

## 功能 / Features

- 自定义修复遮罩和保护遮罩，支持不同画布尺寸与帧数。
- 可选 SIFT 特征匹配与 RANSAC 相似变换估计，让遮罩随同一运动主体移动。
- OpenCV Telea 局部修补；修补前后的无损工作帧在有效修补遮罩外逐像素一致。
- 共用 256 色调色板，保存并重新读取验证画布、帧数、每帧时长和循环参数。
- 跟踪不可靠、遮罩无效、透明输入或编码合并帧时停止，不覆盖原文件。
- 输出 JSON，记录每帧遮罩像素数、实际变化像素数、变换矩阵与匹配内点数。

## Installation / 安装

建议 Python 3.10+，使用虚拟环境。

```bash
python -m pip install -r requirements.txt
```

## Quick start / 快速开始

以下示例全部由代码生成，不需要下载任何照片、动漫角色或外部素材。

```bash
python examples/generate_demo.py demo
python repair_gif.py demo/input.gif demo/repaired.gif --mask demo/mask.png --protect demo/protect.png --anchor demo/anchor.png
```

也可以使用自己的 GIF 与遮罩：

```bash
python repair_gif.py input.gif output.gif --mask mask.png
```

所有遮罩均以第 1 帧为参考，尺寸必须与 GIF 一致。黑色为未选中，白色为选中（灰度 >= 128）。

| 参数 | 说明 |
|---|---|
| `--mask` | 必填；需要修补的区域 |
| `--protect` | 可选；不允许修补的区域，优先于修补遮罩 |
| `--anchor` | 可选；用于跟踪的稳定、有纹理的区域，应与待修补区域属于同一运动主体。不传则每帧使用固定位置遮罩 |
| `--radius` | 修补半径，默认 3，允许 1–20 |
| `--min-inliers` | 最少 RANSAC 内点数，默认 12 |

输出路径必须不存在。建议先在副本上实验，人工检查每一帧结果。跟踪不是语义识别，错误匹配仍可能发生。

## How it works / 原理

1. 解码动画为完整 RGB 工作帧，保存时长与循环元数据。
2. 有跟踪遮罩时，在首帧提取 SIFT 特征，逐帧匹配并估计相似变换；过滤低置信度匹配。
3. 将修补和保护遮罩变换到当前帧，扣除保护区域，进行局部修补。
4. 为全部工作帧生成共享调色板并编码 GIF；重新解码核验动画元数据。

## Tests / 测试

```bash
python -m unittest discover -s tests -v
```

发布准备阶段在 Linux 上使用 Python、OpenCV 4.13.0、Pillow 12.3.0、NumPy 2.3.5 执行测试，具体结果见 [TEST_REPORT.md](TEST_REPORT.md)。其他操作系统和依赖版本尚未实测。

## Limitations / 局限

- 仅支持不透明 GIF；不支持透明动画、视频、APNG 或 WebP。
- 只跟踪单个近似刚性运动主体，不处理多个独立运动区域、严重遮挡、非刚性形变或镜头切换。
- 局部修补不是找回被遮挡的原始内容，也不能保证不同帧的修补纹理绝对一致。
- 共享调色板仍有 GIF 固有的颜色量化误差；保护像素逐像素不变的承诺只针对编码前的 RGB 工作帧。
- Pillow 可能合并相同帧；工具检测到后拒绝输出，而不是宣称保留帧数。
- 原实验的特定人物、色彩规则、逐帧轮廓重绘、跨帧供体修补未移植。仅继承通用设计思路，并非原实验的完全等价替代。
- 最大累计解码像素数为 3200 万；大型动画可能占用较多内存。
- 仅处理自己有权编辑和分享的素材。示例为程序生成的几何图案。

## Origin and licensing / 来源与许可

本版本基于个人 GIF 局部修复实验的设计思路重新实现，并新增 CLI、合成样例及测试。没有分发原始人物照片、角色素材或特定坐标脚本。当前仓库采用 [MIT License](LICENSE)。原实验未有独立许可证，当前许可证不自动改变历史项目或第三方依赖的许可。详见 [LICENSE-NOTES.md](LICENSE-NOTES.md)。

## 技术原理补充 / How it works

```mermaid
flowchart TD
 A[解码 GIF 和帧元数据] --> B[读取首帧遮罩]
 B --> C{提供跟踪遮罩?}
 C -->|是| D[SIFT 匹配与 RANSAC 估计]
 C -->|否| E[固定遮罩]
 D --> F[变换修补和保护遮罩]
 E --> F
 F --> G[局部 Telea 修补]
 G --> H[统一调色板并编码]
 H --> I[重新读取核验元数据]
```

SIFT 从有纹理区域寻找关键点，RANSAC 过滤不可靠匹配并估计近似相似变换。将修补区域与保护区域映射到各帧后，先扣除保护区域，再用邻域信息修补；不会凭空恢复被遮挡的真实内容。共享调色板可减少帧间颜色不一致，但量化仍可能改变遮罩外像素。保护保证仅针对编码前的 RGB 工作帧。

## 许可与免责声明 / License and disclaimer

- [第三方许可 / Third-party notices](THIRD_PARTY_NOTICES.md)
- [免责声明 / Disclaimer](DISCLAIMER.md)
- [项目许可证 / License](LICENSE)

仅处理拥有合法编辑权的素材。工具不能恢复未知的原始像素，不保证跟踪、视觉质量、颜色或任意动画的完整性。处理前保留原始文件，检查输出逐帧效果；大型或异常文件可能耗费较多内存。当前仅合成样例测试，不是通用生产级图像恢复方案。
