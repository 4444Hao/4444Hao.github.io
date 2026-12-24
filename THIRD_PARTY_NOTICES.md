# 第三方资源与许可记录

本记录区分随页面发布的依赖、构建工具和来源待核实的内容。条目中的许可证仅适用于所列组件。4444hao 的原创部分见 [LICENSE](LICENSE)。

## 随页面发布的代码

[它在注视](https://4444hao.top/p/it-watches/) 和 [追飞](https://4444hao.top/p/murmur/) 在 HTML 中内嵌 Three.js r170。两份文件均保留了 Copyright © 2010–2024 three.js authors、许可全文和 SPDX 标记。已与 [r170 上游 MIT 原文](https://github.com/mrdoob/three.js/blob/r170/LICENSE) 核对。更新内嵌库或压缩网页时应保留对应版本的版权与许可声明。

## 构建和部署

- 本站以 Python 构建，用 Pillow 处理图片。依赖范围见 [requirements.txt](requirements.txt)。本地核查版本为 [Pillow 11.3.0，MIT-CMU](https://github.com/python-pillow/Pillow/blob/11.3.0/LICENSE)。部署环境可安装范围内的其他版本，以实际版本所附许可为准。
- [部署工作流](.github/workflows/pages.yml) 调用 GitHub 的 [checkout v4](https://github.com/actions/checkout/blob/v4/LICENSE)、[setup-python v5](https://github.com/actions/setup-python/blob/v5/LICENSE)、[configure-pages v5](https://github.com/actions/configure-pages/blob/v5/LICENSE)、[upload-pages-artifact v3](https://github.com/actions/upload-pages-artifact/blob/v3/LICENSE) 和 [deploy-pages v4](https://github.com/actions/deploy-pages/blob/v4/LICENSE)。所列 Action 自身均采用 MIT。上述构建工具未作为网页运行库随站点发布。

## 文档、字体及媒体

以下记录基于本次核查的 49 篇 Journal、11 篇 Workshop 和站点资源。未找到授权材料不代表相关资源不可使用，也不构成已获授权的证明。

| 位置 | 发现及待核实事项 |
| --- | --- |
| [高分子化学与物理](https://4444hao.top/p/polymer/) | 页面包含 16 份内嵌 PDF。需按讲义核对文字、题目、图表来源和对外发布范围。字体线索见下表。 |
| [信号与系统](https://4444hao.top/p/signals/)、[生物电子学](https://4444hao.top/p/bioe/)、[半导体](https://4444hao.top/p/semiconductor/)、[柔性电子学](https://4444hao.top/p/flex/)、[现代仪器分析](https://4444hao.top/p/instruments/) | 页面含课程资料参考或整理说明。保留原有出处，逐项区分自编内容、引文及课件材料。未核实第三方资料的再分发许可。 |
| 它在注视 | 内嵌 8 段 MP3 音频数据。源码有剪辑说明，未找到足以确认录音来源和使用范围的授权记录。 |
| [站点视觉资源](assets/visual/)与[专属封面](assets/covers/) | 仓库中的 WebP、PNG 与 SVG 未全部附有逐件来源记录。复用前请核对原始文件、创作记录和适用许可。 |

### 高分子讲义内的字体线索

下表按 PDF 字体名称匹配上游项目，供追溯使用。字体名称不足以确认具体版本、来源或嵌入条款。这些字体随讲义出现，未发现另行发布的网页字体包。

| 字体族或标识 | 上游参考 |
| --- | --- |
| Noto Sans / Serif CJK JP | SIL OFL 1.1 · [Sans](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE)、[Serif](https://github.com/notofonts/noto-cjk/blob/main/Serif/LICENSE) |
| Liberation Serif | [Liberation Fonts，SIL OFL](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE) |
| DejaVu Serif | [DejaVu 项目许可及 Bitstream Vera 条款](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) |
| Fandol Song / Kai | [CTAN 的 Fandol 许可记录，GPLv3 附字体例外](https://ctan.org/pkg/fandol) |
| Latin Modern Roman / Sans | [GUST Font License](https://ctan.org/pkg/lm) |
| CM 系列、MSAM | [Computer Modern 相关记录](https://ctan.org/pkg/lm)、[AMSFonts](https://ctan.org/pkg/amsfonts)，需按实际字库来源确认 |

新增第三方组件时，记录作品、来源、版本、许可和声明位置。功能合适时优先考虑 MIT，并按实际许可保留原始声明。
