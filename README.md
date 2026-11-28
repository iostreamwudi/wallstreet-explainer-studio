<p align="center">
  <img src="docs/media/cover.jpg" alt="Wallstreet Explainer Studio 封面，取自复平面三维讲解镜头" width="100%">
</p>

# Wallstreet Explainer Studio · 零一

**用 Codex 或 Antigravity 做中文讲解视频。** 给工作室一个选题，先看编剧的切口和口播，再看关键镜头与带声预演。满意后，沿用同一份导演表渲染成片。适合财经、科技和科普，也可以从你已经录好的口播或待返修的镜头开始。

[看样片](#看样片) · [快速开始](#快速开始) · [试试这些委托](#试试这些委托) · [从选题到成片](#从选题到成片) · [镜头是怎样做出来的](#镜头是怎样做出来的) · [工具与授权](#工具与授权)

## 项目一键生成的完整成片

**《黄仁勋重返英伟达 CEO》** 是使用本项目一键生成的完整竖屏讲解视频，交付分辨率为 2160 × 3840，30 fps，BT.709。点击封面即可播放或下载 4K MP4。

[![《黄仁勋重返英伟达 CEO》4K 竖屏成片封面，点击播放完整视频](docs/media/huang-return-nvidia-poster.jpg)](https://github.com/iostreamwudi/wallstreet-explainer-studio/releases/download/showcase-huang-return-nvidia-2026-11-28/huang-return-nvidia-4k-vertical.mp4)

这段作品展示了工作室从财经选题到完整竖屏成片的一键制作流程。视频长约 6 分 8 秒，为避免将 909 MB 视频放进 Git 源码历史，原始 MP4 作为 GitHub Release 发行附件提供。[观看或下载完整 4K 成片](https://github.com/iostreamwudi/wallstreet-explainer-studio/releases/download/showcase-huang-return-nvidia-2026-11-28/huang-return-nvidia-4k-vertical.mp4)。

## 看样片

[![复平面三维镜头的动态节选，点击打开高清 MP4](docs/media/complex-plane-preview.gif)](docs/media/complex-plane.mp4)

**把一个函数拍成一片地形。** 格网上的位置表示复数输入，高度用经过压缩的函数值大小来表现。镜头贴着曲面移动，观众先认出起伏，再听后面的解释。这段来自实际制作的数学讲解试片，使用 Blender 4.2.3 和 Cycles。上方自动播放短预览，高清节选保留原片画面与字幕，长 7.43 秒，1080p、30 fps、无声。[打开 MP4](docs/media/complex-plane.mp4) · [拍摄与取样说明](docs/media/CREDITS.md)

![同一条片三个实际镜头，从数轴上的圆规到复平面曲面，再到曲线叠加](docs/media/shot-sequence.jpg)

同一条片用了三种拍法。介绍质数时，圆规在数轴上落脚；需要多一个维度时，切进三维曲面；说到叠加时，再把多条曲线放到观众能比较的位置。图下时间码可以对照镜头顺序。

## 快速开始

在 macOS 或 Linux 上克隆仓库。先试选题和分镜只需 Python 3.8+ 与已配置好的 Agent 客户端。

```bash
git clone https://github.com/iostreamwudi/wallstreet-explainer-studio.git
cd wallstreet-explainer-studio
```

**用 Codex**，在仓库里注册 Skill 和六个岗位，再开一个新对话。

```bash
python3 install.py
python3 install.py --check
```

**用 Antigravity**，把插件登记到一个做视频的项目文件夹，再在 App 里打开那个文件夹。

```bash
mkdir -p "$HOME/Movies/我的讲解片"
python3 install.py --antigravity "$HOME/Movies/我的讲解片"
python3 install.py --antigravity "$HOME/Movies/我的讲解片" --check
```

在 Codex 输入 `$wallstreet-explainer-studio`，在 Antigravity 输入 `/wallstreet-explainer-studio`，接上这一段就可以试第一轮。

> 火星上的空气这么稀薄，机智号是怎么飞起来的？给第一次听说这件事的人讲 30 秒。先写我能直接念的口播，指出哪一秒该看真实飞行、哪一句需要动效。先交方案。

要预览真实组件，在仓库根目录运行以下命令。Remotion Studio 里可以直接拖动时间轴检查翻页片头和摄影机运动。制作和渲染建议使用 Node.js 20+、Python 3.11+、FFmpeg 与 ffprobe。[完整安装说明](docs/installation.md) · [组件预览说明](studio-kit/README.md)

```bash
cd studio-kit
npm ci
npm run studio
```

## 试试这些委托

| 你手里有什么 | 可以直接交给工作室的话 |
| --- | --- |
| 一个选题 | “为什么同样降价十块钱，折扣店和奢侈品牌的反应会完全不同？查原始案例，给我两个开场。我选定一个后再写口播。” |
| 一段已录好的口播 | “保留我的原话和停顿。说到这份财报时，让原表占满画面。等我念到‘毛利率’，再推近对应的行，把年份和单位留在画内。” |
| 一条已有的试剪 | “第 7 秒切到数据卡时我会迷路。看切点前后各两秒，给两种接法，沿用同一声轨。先交能播放的对照。” |

## 从选题到成片

工作室默认按 **9:16** 设计，指定横屏后按 **16:9** 重新安排构图。一条完整委托有三次看样的机会。只委托其中一段时，可以直接从相应岗位开始。[总导演主控手册](SKILL.md)

| 什么时候看 | 打开什么 | 这次要决定什么 |
| --- | --- | --- |
| 定稿前 | 选题切口、完整口播、事实出处、逐镜导演表 | 开头让观众产生哪个问题？看到片尾能回答吗？ |
| 铺全片前 | 已验看的原始素材、3～4 张关键帧、1～2 段带声动态小样 | 原件有没有支持这句话？最难的动作缩到手机宽度还能看懂吗？ |
| 出终版前 | 临时配音和整条带声预演 | 揭晓有没有抢在口播前面？观众来得及看完原文吗？ |

定版后再做正式声音、分段渲染、混音和编码复核。完整制作流程还会准备封面、标题和发布文案。你可以让导演说明某一镜实际用了哪个引擎，打开相应工程接着改。

## 镜头是怎样做出来的

### 给真实材料留一个完整镜头

![机智号导航相机实拍与同一像素区域的放大对照](docs/media/evidence.jpg)

这张图来自机智号向下看的导航相机。观众先看到地表，再从影子认出直升机。右侧是左图框选区域的放大。遇到新闻网页或财报，素材编辑采用同样的原则，先建立出处和位置，再围绕口播指出原文，保留署名和上下文。[NASA/JPL-Caltech 原图记录](https://images.nasa.gov/details/PIA24584) · [素材编辑方法](references/sourcing.md)

### 把动作挂在真正说出口的词上

![口播时间轴上“二、三、五、七、十一、十三”六个词各自开始的时刻](docs/media/word-cues.jpg)

这段数质数的口播里，“二”始于 59.398 秒，“十三”始于 62.121 秒。六个实际词首给字幕、标点和数轴动作提供了可检查的落点。换正式配音后，主剪可以回到同一行时间记录复核。[动效设计方法](references/motion-direction.md) · [剪辑与返修](references/lead-editing.md)

### 在现成组件和原创镜头之间切换

![四类可复用版式：等式、占比、比较和时间线](docs/media/component-gallery.jpg)

解释比例、差额或时间关系时，可直接选工作室的版式。需要强调真实网页中的一句话时，Studio Kit 提供原件聚焦、圈注和逐词字幕。要讲清空间与遮挡，可以单独制作三维镜头，再按锁定的声轨接回。样片里的 Blender 曲面属于该期定制镜头。[横竖屏版式](kit/README.md) · [原创 Remotion 组件与示例](studio-kit/README.md)

## 六个岗位怎样接力

| 岗位 | 交给下一位的东西 |
| --- | --- |
| [总导演](references/director-decisions.md) | 同一张导演表，写清叙事顺序、每镜第一眼看哪里、怎样接到下一镜、什么样才算过。 |
| [主编剧](references/editorial-planning.md) | 可直接朗读的净稿、来源和词锚。屏幕上的专名与实际读法分别处理。 |
| [素材编辑](references/sourcing.md) | 可打开的原件、视频入出点、出处与允许使用的范围。 |
| [美术指导](references/art-direction.md) | 关键镜构图、材质和用光对照，以及动效师能继续编辑的资产。 |
| [动效师](references/motion-direction.md) | 有起点和落点的动作、带声上下文、能重新打开的工程。 |
| [主剪辑师](references/lead-editing.md) | 实际切点、试剪对照、字幕与混音，以及最终编码里的复查结果。 |

## 工具与授权

主入口和 11 个专项 Skill 共用同一套镜号。想从制作中途接手，可以直接打开[选题与原件采集](antigravity-plugin/skills/topic-research-and-assets/SKILL.md)、[正文文字动效](antigravity-plugin/skills/body-text-motion-effects/SKILL.md)、[配音](antigravity-plugin/skills/voicestudio/SKILL.md)或[封面制作](antigravity-plugin/skills/viral-cover-studio/SKILL.md)。[全部专项入口](antigravity-plugin/skills) 标明了随包工具与单独安装的依赖。

浏览器镜头走 Playwright，React 镜头可用 Remotion，原创网页动效可接 HyperFrames，合成和解码复核使用 FFmpeg。外部模型、商业配音、自托管服务和 GPU 按镜头需要接入，费用和账号由使用者掌握。公开包提供可运行的示例、岗位与制作脚本。制作案例中的私人声音、完整节目和第三方媒体按各自授权管理。

本项目沿用 **HeyChengC / wallstreet-explainer** 的网页制作系统，并整合 **howoneai / xiaolin-explainer-packaging** 的原生分镜与包装工具。感谢两个上游为中文讲解视频留下可复用的工程。发布版的改动、上游版权、字体与示例图的许可可分别查阅。[上游及依赖清单](THIRD_PARTY.md) · [代码许可证](LICENSE) · [本页配图与样片署名](docs/media/CREDITS.md)
