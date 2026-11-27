# 复现 Studio 与小林的混合样片

本例用同一条普通话配音展示四种画面。Studio 画圆规、卷尺角色和字幕；原生小林引擎依次画出粉笔主题白卡柱图、报刊主题网页聚光和终端主题计算器。三个原生镜头实际使用四种原生元素，分别为 `paper`、`webshot`、`tag`、`ui`。其中两枚 `tag` 跟随真实表格单元格，在口播讲到时标出“实际个数”和“估计个数”。样例入口是 [prepare.py](../examples/prime-gaps-fusion/prepare.py)，[fusion.js](../examples/prime-gaps-fusion/fusion.js) 决定每处剪入时间和叠加顺序。镜头表接口和完整组件目录见[小林原生库](xiaolin-library.md)。

## 从已安装的 Studio 重建

在希望保存工程的工作目录打开终端。下列命令使用本机的 Studio 安装路径，并新建一个唯一目录，保存分镜工程、无声视频和带声成片。准备阶段会导出 PNG 帧序列，应预留本地磁盘空间。

```bash
studio_dir="$HOME/.agents/skills/wallstreet-explainer-studio"
build_dir="$(mktemp -d "$PWD/prime-fusion.XXXXXX")"

python3 "$studio_dir/examples/prime-gaps-fusion/prepare.py" "$build_dir/film"
node "$studio_dir/scripts/render.mjs" --dir "$build_dir/film" --out "$build_dir/render" --video --h 1080
ffmpeg -n -i "$build_dir/render/visual_1080.mp4" -i "$build_dir/film/narration.m4a" -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart "$build_dir/final.mp4"
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,channels,duration -of compact "$build_dir/final.mp4"
ffmpeg -v error -xerror -i "$build_dir/final.mp4" -map 0:v -map 0:a -f null -
```

本例使用 Python 3 和 Pillow、Node.js、FFmpeg / ffprobe、Studio 的 Playwright 和 Chromium，以及共享的 Remotion 4.0.242 运行时。`prepare.py` 从相邻的 `examples/prime-gaps-studio/` 取得录音、词时刻、网页截图、词框和基础画面，再建立三个原生镜头。原生工程在缓存准备完成后清理；持续修改分镜时编辑 [gaps/scenes.py](../examples/prime-gaps-fusion/gaps/scenes.py)、[evidence.py](../examples/prime-gaps-fusion/evidence.py) 或 [difference/scenes.py](../examples/prime-gaps-fusion/difference/scenes.py)，并重建到新的输出目录。

## 接入其他片子

用 `scripts/xiaolin_plate.py init` 新建单镜工程，把资源放入其 `public/`，配置 `project.json` 和时间轴。在工程目录运行 `python3 story_core.py timeline.json scenes.py`，核对 `gaps/overlaps []`。再用 `xiaolin_plate.py render` 把原生结果生成到 Studio 影片 `assets/` 下的一个新目录。已有原生视频可通过 `xiaolin_plate.py import` 建立同样的画面序列。命令示例见[组件库接入方法](xiaolin-library.md)。

- 每个素材目录含 `manifest.json` 和从 `000000.png` 起编号的帧。序列与清单一起移动。传给 `XL.load` 的清单 URL 必须能在影片本地服务上读取。
- 整镜可写 `scene:'xiaolin'`。`box:[x,y,w,h]` 用 Studio 舞台像素；`fit:'contain'` 保留全幅比例，`fit:'cover'` 裁切填满，`from` 用片段内秒数。竖屏另选窗口或重排原生镜头，检查数字、来源和字幕的位置。
- 手写镜头可用 `await clip.image(t)` 绘入 Canvas。原生片段按本地秒数取帧，30 fps 成片按原生 24 fps 采样，部分原生帧会被保留两个输出帧；超出末尾时画面停在最后一帧。Studio 的叠加层按成片时间线运动。
- 原生引擎常见主题带不透明背景，适合做全屏或有边界的板块。已有素材带透明通道时，`import` 会将该通道保存在 PNG 中。桥接流程导出画面，声音由 Studio 时间线统一控制。本例直接复用已混好的 AAC 轨。
- 复核时从最终 MP4 抽帧，检查切入当帧、标注命中、计算输入与结果、字幕和 AI 标识，并核对旁白与动作的关系。原生场景的 24 fps 质检工具适合验证原生媒体；混合成片按自己的实际输出帧率检查。
