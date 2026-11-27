# 讲解片的研究、画法、声音与审片

以下步骤适用于 Studio 原创片和混合片。全文示例假定 `STUDIO` 是已安装的 `wallstreet-explainer-studio` 绝对路径、`FILM` 是当前 Studio 影片绝对路径。原版的引擎、流程文档及素材集中在 `NATIVE="$STUDIO/vendor/xiaolin-explainer-packaging"`。明确用哪一种工程的时间线和渲染器，档案里记下成片实际帧率。

## 1. 从导演表生成资料需求

已有工程运行 `python3 "$STUDIO/scripts/xiaolin_production.py" init "$FILM"` 即可补齐片内 `facts.md` 和 `director.md`。再次运行会保留已填写的文档。可对照原版[已填写事实样例](../vendor/xiaolin-explainer-packaging/templates/facts_template.md)了解引用、推算、照片和待核实线索的写法。

导演表一行写清楚“讲到哪个词 → 观众看见哪个对象发生什么变化 → 镜头最后留下什么”。把尚缺的资料拆成可搜索的对象。例如“火箭升空”需要日期、任务编号、发射场和能辨认火箭的实拍片段；“原文说飞船何时入轨”需要署名机构、原文段落、发布时间、词框和页面版本。带着这些要求去找素材，优先使用用户指定的原件、官方公告和可核实的原始影像。新闻报道可以提供线索，搜索返回的缩略图用来判断是否值得打开。每个事实、引文、素材给一个片内编号，剪进哪一镜就把编号写回导演表。[原版研究方法](../vendor/xiaolin-explainer-packaging/references/research.md)

- 数字要记年份、单位、口径及表号。横向比较时统一口径；需要换算时保留输入、计算式、精度和屏上“约”字。来源冲突时记录差异，用一手材料查清；证据不足时调整台词与画面。
- 引用原帖或网页时，让观众先认出账号、发布日期、所在页面，再推进到讲话引用的词。双语片保留原文，译文放在字幕。PDF 摘录记版本、页码和高亮的原句，保留留有上下文的原页。
- 资料中明确“拍摄日期”和“发布日期”。同一型号的另一次事件、概念动画或本期生成的道具，都在镜头记录中标明用途。报道中第三方图片权利单独核实。使用视觉素材时保存逐件许可、署名、链接、下载日期及修改；需要署名的图片和视频在画面或片尾落实署名。网址可访问只证明能查到该页。
- 从正式品牌指南或 Commons 的具体原文件取 Logo，按署名及商标条件使用并保留宽高比。原版 [commons_logo.py](../vendor/xiaolin-explainer-packaging/scripts/commons_logo.py) 支持 `python3 "$NATIVE/scripts/commons_logo.py" public/logos "显示名=File:具体文件.svg"`，运行后核对版本、颜色和 `CREDITS.txt`。其他素材工具及可用渠道按 Studio 的[素材工作流](sourcing.md)执行。

## 2. 画法、场景与输入

全片用自己的品牌。AI 生成及非本人标注按实际素材保留。确定画幅、主持人、影片基调和主要道具。按叙事选择七套主题中的一套或按章节变换。同一对象跨镜头保留颜色、读数和形状。例如从网页高亮的橙色估计值，直接接入下一镜计算器里的橙色输入。用户给了品牌板或底图时优先使用。道具美术可以选一种主画风，以样图延续角色姿势和造型；定制组件可按时间绘制，动词要真的改变形状、位置、状态或数量。[画法与生成参数](../vendor/xiaolin-explainer-packaging/references/treatment.md) · [同数据比较画风的分镜](../vendor/xiaolin-explainer-packaging/templates/scenes_cross.py)

| 内容 | 采用的素材与动作 |
|---|---|
| 报告、网页、社交帖子 | 真实像素与真实词框一起保存。原版 `web_shot.mjs` 有 `--scroll`、`--boxes`、`--full`、`--blur`；产物为 PNG 与相邻的 `.png.boxes.json`。原版 `add_web` 可据它逐行刷亮、框选、下划线或聚光。重拍页面同步重测词框。对历史事件应找当时版本。 |
| 机制、数量、流向 | 用同一主题的实物贯穿具体动作。例如让货船沿航线移动、给供应链边加流动货箱、把一个物件分成饼图区块。记录哪些是实证素材，哪些是解释性插画。选择道具槽、照片底图的暗度和虚化可直接参照[可执行画法示例](../vendor/xiaolin-explainer-packaging/templates/scenes_treat.py)。 |
| 构图、字幕、主持人 | 小林镜头参考主体宽约 60% 或高约 55%，部分可出画。当前项亮起，其他项压低；在读字、论点或出处处停稳。连续两三个深场景后可引入白纸场景。白纸全屏可放右下圆窗，公式面板可放左侧竖窗。横屏原生素材重点避开字幕 `y≈905–960`；竖屏在实际裁切后复核脸部、来源和单位。密集跟词动效可错峰出现，控制同时抢眼的标签数量。[原版六条风格规则](../vendor/xiaolin-explainer-packaging/references/style-bible.md) |
| 需要原创透明道具 | 用实际可用的图像生成能力制作透明 PNG，记录生成来源。原版 `python3 "$NATIVE/scripts/prop_prep.py" 原图.png -o 新目录` 缩图裁边；白线稿、霓虹图可用 `--luma`。统一画风、方向与角色姿态，拼接深浅底预览并检查透明边缘。[画风、示例、原生组件入口](xiaolin-library.md) |
| 用已有口播 | 单条长视频走 Studio 的 `host_timeline.py` 与 [主持人工作流](presenter.md)。逐句已有 1920×1080 MP4 可走原生 `public/clips/<id>.mp4`，记录朗读 `say`、字幕 `sub` 和源媒体入出点 `tin/tout`、源媒体区间 `cuts`。审核画面和声音是否在同一个剪口；需要保留全屏主持人时在分镜中留位。 |

## 3. 关键词时间线与工程选择

- Studio 项目复用原来的 `film.js`、`timeline.json` 和配音。按 `cue(句 ID, 词)` 触发主体、跟词反应、音效和镜头焦点。按字数生成的时间线用于草剪；换正式配音后重新对齐。将 Studio 中的实际词时刻减去插入片段的起始秒，得到原生单镜中的时间。
- 原生工程用 `G('S01').k('关键词', 偏移秒)` 和 `sc.cam`、`show`；先按剪后 `say` 的字符位置估时，重复词用较长短语区别，句首提前量截到本句起点。配音顿挫明显时，改用实际词时刻。标题、章节、无旁白片段可用 `kind:'card'`。一个场景可以跨多句并在中间切回真人。音效事件和关键帧按全工程秒数登记。[时间线与分镜规范](../vendor/xiaolin-explainer-packaging/references/storyboard-api.md)
- 混合片里的单镜用 `xiaolin_plate.py init/render` 与 `scene:'xiaolin'` 或 `XL.load`；24 fps 原生帧按时间进入 Studio 任意受支持输出帧率，整个项目只维护一条总旁白。[实测混合片复现步骤](xiaolin-workflow.md)
- 独立原生项目可在新目录运行原版建工程脚本；现有 Studio 本机可用 `python3 "$STUDIO/scripts/xiaolin_plate.py" init 新目录` 复用已锁版本的依赖。在原生项目根目录运行 `python3 story_core.py timeline.json scenes.py`，检查 `gaps/overlaps []`、总时长、字幕和每个素材路径；生成的 `src/data/shots.json`、`sfx.json` 和 `keyframes.json` 分别保存画面、声音与审片帧。

## 4. 音效、配乐与总混

混合片的音乐、人声和最终响度由 Studio 管理。明确哪个轨道保留主持人原声、哪些实拍只取画面。对齐单镜音效时，用同一个镜头入点减原片时间，继承已有的跟词出场、荧光笔、键盘和转场声。已有成片配音含同一组音效时，先确认哪些音轨还需要加入。

以下示例把原生工程从 2.5 秒开始的 4 秒内触发的音效合成为双声道 48 kHz WAV，放到 Studio 总片第 8 秒。原生人声和背景音乐不进入该 WAV。两个时间都以秒表示。

```bash
python3 "$STUDIO/scripts/xiaolin_production.py" sfx "$NATIVE_PROJECT" \
  "$FILM/sfx/report-mark" --start 2.5 --duration 4 --at 8
```

将输出 `studio-event.json` 的单个对象并入 Studio 的 `sfx.json` 的 `events` 数组，保留已有配乐和其他事件，`dir` 指向音效目录（默认 `sfx`）。默认 `peak:-22` dBFS，可用 `--peak` 调整。片内事件由原版 11 种音效合成；截至镜头末尾截断，前镜的尾音另由剪辑处理。没有事件的区间会明确返回。运行 `python3 "$STUDIO/scripts/mix.py" "$FILM" --check`，听人声、原声插段的切口、音乐压低与重音落点。该命令写 `mix_master.wav`，Studio 的目标是 −14 LUFS、−1.5 dBTP；使用预混好的录音时可直接封装并复测。

全片均走原生 A-roll 工作流时，可在原生工程目录按上游顺序执行。先验证所有 `clips`、`project.json` 的 `music` 和 `sting` 文件都能解码，再让原版 `mix_audio.py timeline.json mix_raw.wav` 处理口误剪口、口播增益、讲话时降低配乐、片名重击和场景事件。`finalize.sh video.mp4 mix_raw.wav final.mp4` 完成 −16 LUFS、−1.5 dBTP 的原生版本。两种流程各自只做一次最终响度处理。[原版混音程序](../vendor/xiaolin-explainer-packaging/scripts/mix_audio.py) · [Studio 混音程序](../scripts/mix.py)

## 5. 两轮审片、整片对照、可复现交付

1. 第一轮挑每场的入点、重点词、数值落定与最后可读帧。模板项目用 `render.mjs --dir "$FILM" --sheet --out 新目录`；手写镜头用 `--stills 秒1,秒2,...` 指定时刻。看实际拼图，核对素材出处、文字、单位、图像解码、人物或字幕遮挡与在场时间。给密集动作截连续帧，听重音是否和事件同时落下。
2. 调整后把相同原始时刻或随新声轨迁移后的对应词，在另一个目录重新出图。并排查看，补查改动前后的邻帧。没有改动时记录通过理由。原生镜头读 `keyframes.json` 的帧号，使用原生 `node render.mjs stills 目录 帧号...` 和 `python3 "$NATIVE/scripts/sheet.py" 目录 keyframes.json 6`；检查缺帧或输出中的 `FAIL`。
3. Studio 全片按约定画幅和帧率渲染。用 `python3 "$STUDIO/scripts/audit_film.py" "$FILM" final.mp4 --out 新目录` 从最终编码文件抽帧，和独立重绘的帧比较。用 `--frames 10,29,42` 等加查转场、证据高亮、算式结果；帧号换成本片实际值。`--step 1` 可全帧检查。看 `audit.json` 的采样数与 `flagged`。出现异常时打开报告目录中的并排图，修复后渲染、重新审核。
4. 完整原生工程在工程根目录运行 `bash "$NATIVE/scripts/render_chunks.sh" video.mp4`。原版按帧数重用本地分块，更改分镜或素材后在新版本工程渲染以免沿用旧画面，核对输出帧数。用 `python3 "$NATIVE/scripts/audit.py" video.mp4 72` 审核原生 24 fps、每 72 帧一查的原始渲染，核对 missing=0、flagged=0。原生整片的审查依赖 `src/data/shots.json` 与原生渲染器。
5. 用 `ffprobe` 查看成片尺寸、实际帧率、时长和音轨，再用 `ffmpeg -v error -xerror -i final.mp4 -map 0:v -map 0:a -f null -` 完整解码有声交付。抽看最终文件里的关键画面，区分“全片解码”“抽样图像对照”和“人工检视”。归档导演表与事实文件、剪口、真正用到的原件与截图词框、许可和署名、主题及字体、镜头源码、锁定依赖、总混、关键帧两轮结果、编码文件与审核报告。原版优设标题黑缺失时记录使用 Noto Sans SC 900 替代，保留用户版本和原素材。
