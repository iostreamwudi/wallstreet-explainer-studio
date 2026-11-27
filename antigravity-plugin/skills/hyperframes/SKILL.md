---
name: hyperframes
description: 使用原生 HyperFrames CLI 制作可按词定位的 HTML/SVG/GSAP 镜头，检验渲染帧率和帧数，并把可复核的镜头交给主剪。
---

# HyperFrames 动效镜头

将讲解中的变化写成有起点、落点和停留时间的动作。选准镜头的实际 FPS，并在镜头工程的 `index.html` 登记构图尺寸、时长和可寻址时间线。先阅读[时间线和媒体约定](upstream/references/runtimes.md)以及[动作设计](upstream/references/motion.md)。制作和验片使用同一个 CLI。

Node.js 22+，在独立的工具目录安装已核验命令行版本 `npm install --save-exact hyperframes@0.9.90`。让 `HF` 指向该目录内的 `node_modules/.bin/hyperframes`，`STUDIO_ROOT` 指向发行仓库，`SHOT` 指向含 `index.html` 的原生工程。可先用[自带的示例工程](examples/focus/index.html)作为 `SHOT`，它在一张原创图上推近焦点并画圈。以下命令中的 FPS、尺寸、期望帧数按导演表填写；示例为 3 秒竖屏镜头。输出必须是工程之外的新目录。

```sh
"$HF" --version
"$HF" lint "$SHOT"
python3 "$STUDIO_ROOT/scripts/hyperframes_plate.py" "$SHOT" --cli "$HF" --out "$PWD/shot-01-export" --fps 30 --frames 90 --size 1080x1920
```

`plate.mp4`、`receipt.json` 和日志用于逐帧核对。若本次使用其他引擎，在交付中填写真实引擎。项目主体、可选字体和浏览器可按需安装；这里随附 Apache-2.0 上游技术参考节选。[锁定的上游项目](https://github.com/heygen-com/hyperframes/tree/1cb750bbae3ab2aaecc19f300d8cc2a55adab08b) · [许可证](upstream/LICENSE)
