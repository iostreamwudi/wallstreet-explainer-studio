# 在 Studio 的镜头里使用小林原生组件

给镜头选两件事：让观众理解什么，哪一样东西会在下句话里继续用。列举时可让 Studio 角色跟读数，同时让小林象形图堆起来；举证时让角色退到边上，让真实原文占满画面；算出答案时把原文里的数接到计算器、公式条或大字上。这样一段片可以经历道具演示、证据阅读和结果计算三种不同画面。

Studio 的小林资源放在 `vendor/xiaolin-explainer-packaging/`。底座取自上游提交 `36b89c3cc4cfa3cabc96be4ec30685f731d2dc74`，包括原装 Remotion 工程、脚本、主题、素材和示例。[上游工作流](../vendor/xiaolin-explainer-packaging/UPSTREAM-SKILL.md)保存在独立文档中，Codex 继续从原来的安装目录注册小林 Skill。需要查某个元素的属性时，先看[原版版式参数](../vendor/xiaolin-explainer-packaging/references/layouts.md)。[上游版本](https://github.com/howoneai/xiaolin-explainer-packaging/tree/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74)

## 把原生镜头放进 Studio

以下路径从 Studio 的 Skill 根目录算起，示例以既有 Studio 影片目录 `film/` 和新建原生分镜目录 `native-shot/` 为例。先执行第一行，在新目录写入本镜的 `timeline.json`、`scenes.py` 和 `project.json`；需要的图像放进该目录的 `public/`。写好分镜再运行其余命令。

```bash
python3 scripts/xiaolin_plate.py init native-shot
(cd native-shot && python3 story_core.py timeline.json scenes.py)
python3 scripts/xiaolin_plate.py render native-shot film/assets/xiaolin/calculation
```

`init` 与 `render` 的目标均使用新目录。可以用 `--start 0 --end 23` 只导出第一秒的 24 个原生帧，结束帧包含在内。如果已经有完整的原生渲染视频，可用 `python3 scripts/xiaolin_plate.py import native.mp4 film/assets/xiaolin/calculation`。生成的序列随影片一起保留，以原生帧率映射到 Studio 时间；这些文件只含画面。

模板镜头表中使用 `{scene:'xiaolin', plate:'assets/xiaolin/calculation/manifest.json', says:'把两个结果代入同一个算式'}`，其 `overlays` 与 Studio 其他镜头相同。手写模式可先 `await XL.load('assets/xiaolin/calculation/manifest.json')`，再使用返回值的 `image(镜内秒数)` 把帧绘到 Canvas，或用 `html(镜内秒数, {box:[x,y,w,h],fit:'contain'})` 指定放置范围。原版整幅画面可作为全屏镜头；使用有背景的片段时，按窗口或独立板块构图。

## 从讲解任务选组件

原版的 `sc.add('元素名', 绝对时刻, …)` 有下列 **53 个元素名**。表内列全了六个普通元素注册表，以及绝对坐标和屏幕层两个分发表。主题、转场、入场方式和附加素材槽单独计算。[渲染分发源码](../vendor/xiaolin-explainer-packaging/templates/engine/src/Main.tsx)

| 镜头需要 | 可选的原生元素名 | 编排方法 |
|---|---|---|
| 讲机制或让金额可见 | `wall`、`paper`、`ent6`、`bignum`、`ui`、`formula6` | 同类对象用卡片墙；讲出处和数据用白卡图表；核算过程用计算器或逐项聚焦的公式条；结果用大数字 |
| 读一份文件或网页 | `docpage`、`webshot`、`logo` | 文件按段排版并标记原文；网页使用真实截图和逐行词框；Logo 素材使用原始比例。查阅 `add_doc` 和 `add_web` |
| 看趋势、比例、历史或结构 | `line6`、`timeline6`、`pie6`、`flow6`、`tree6`、`map6`、`vs6`、`graph6` | 按论点选择坐标系。折线可带随线头移动的道具；航线可载物；关系图可沿边流动；实物图可切为扇区 |
| 把名词做成道具 | `prop`、`stack6`、`tiles` | 透明道具能走路径、改变比例或排成队列；象形图可堆叠或铺成网格；图标砖墙适合展示一组对象 |
| 卡片、人物、证据、文字反应 | `card`、`concept`、`panel`、`icon`、`people`、`doc`、`flag`、`entity`、`txt`、`photo`、`meme`、`bubble`、`comment`、`stamp`、`toon`、`tag` | 可以给真实照片加署名，让角色气泡跟重音，使印章在结论落定时盖上 |
| 基础图形和数量 | `slider`、`stack`、`pillar`、`roof`、`formula`、`spark`、`box`、`chart`、`bars`、`coin`、`note` | 用滑块比较、柱子堆叠、线图、条形图或钱币演示数量和结构 |
| 固定坐标或整屏画面 | `coinflow`、`arrow`、`scribble`；`titlecard`、`endcard`、`ruler` | 箭头和手绘圈沿原生坐标指向目标；整屏层可做片名、章节、片尾和标尺 |

[主版式图鉴](https://github.com/howoneai/xiaolin-explainer-packaging/blob/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74/docs/layouts.jpg) · [八种扩展图鉴](https://github.com/howoneai/xiaolin-explainer-packaging/blob/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74/docs/layouts7.jpg) · [可运行的画法示例](../vendor/xiaolin-explainer-packaging/templates/scenes_treat.py)

## 用原生画风给章节换景

`project.json` 的 `theme` 选择整套背景、材料、字体和片名片尾动效。七个主主题是 `finance` 剪纸印刷、`press` 报刊纸本、`terminal` 复古终端、`banknote` 纸币雕版、`casefile` 档案证据墙、`chalk` 黑板粉笔、`pixelgame` 像素关卡。旧主题和局部覆盖写法见原版文档。在混合片里可以在“回到图解”“开始计算”等段落切换材料；继续沿用代表同一对象的强调色、数字和口播时刻。[七种主题预览](https://github.com/howoneai/xiaolin-explainer-packaging/blob/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74/docs/styles7.jpg) · [主题实现](../vendor/xiaolin-explainer-packaging/templates/engine/src/styles7/index.ts)

`prop_look` 的 20 种画风各有提示词、阴影规则和参考图，实际绘制的道具由本期准备。现成可直接使用的有 **25 个通用图标、21 个咖啡道具和 6 个 OpenClaw 道具**。另外有 8 张带来源的示例照片。道具变换动作可用 `prop` 或布局自己的素材槽，新题目的多状态角色也可以由 Studio 逐帧绘制。[20 种画风名称和提示词](../vendor/xiaolin-explainer-packaging/templates/prop_styles.json) · [道具画风图鉴](https://github.com/howoneai/xiaolin-explainer-packaging/blob/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74/docs/prop_styles.jpg) · [道具如何挂进原生图表](../vendor/xiaolin-explainer-packaging/references/treatment.md)

## 镜头、对时和声音

- 原生工程的画布为 1920×1080、24 fps。时间以秒为单位。共用能力包括当前项高亮、景深、三维机位、矩形或圆形画中画、安静的纸面、实拍背景、片名重击、镜头震动和闪白；内建转场包括 `whip`、`zoom`、`zoomspin`、`flash`、`glitch`、`push`、`iris`。屏幕层和世界层的坐标行为不同。[分镜 API](../vendor/xiaolin-explainer-packaging/references/storyboard-api.md)
- 用 Studio 最终录音的词边界安排主体和反应。原生的 `G.k` 按字符在句中的位置估时。制作短原生片段时，将已知词边界换算为“全片词时刻减原生片段入点”，同一词的原生图表落点和 Studio 前景可共用该时刻。剪入竖屏时，决定留全图还是为竖构图重排原生镜头，并保留原文、单位、署名和字幕阅读区。
- 要复用资料处理，直接查阅真实网页词框采集、Commons 图片和 Logo、道具裁边、地理数据、混音和质检的[原版脚本](../vendor/xiaolin-explainer-packaging/scripts)。原生 24 fps 工程的 `audit.py` 比对原生文件；Studio 混合成片需按最终帧率抽查并解码。混音选择一条主旁白，导入单镜时明确它的音效是否已经进入总混，防止一声重音触发两次。
- 源码附 [MIT 许可](../vendor/xiaolin-explainer-packaging/LICENSE)。随附 8 个字体的许可与署名见 [OFL 清单](../vendor/xiaolin-explainer-packaging/templates/engine/public/fonts/LICENSES.txt)；示例照片各自的许可见 [素材署名](../vendor/xiaolin-explainer-packaging/templates/demo_assets/CREDITS.md)。包内财经默认标题可回退到 Noto Sans SC 900。优设标题黑由使用者按原版指引取得。使用真实来源和演示素材时保留相应署名，画面台标和 AI 标注沿用本片真实身份。Remotion 引擎依其发布方许可使用。
