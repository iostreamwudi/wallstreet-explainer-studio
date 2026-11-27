# 视频导演如何选择和验收制作工具

从本镜让观众看懂的变化开始选。把“需求／触发词 → 制作工具 → 实际产物 → 验证结果”写进导演表。连续几镜共用的环节合并记录。策划委托交到方案；成片委托把选型实际执行到编码和审片。

| 镜头需要什么 | 优先尝试 | 判断是否成功 |
|---|---|---|
| 原始报道、帖子、资料里的某一句 | 搜索原始发布者，用 Studio 的 `source_shots.py` 或浏览器抓真实页面和词框 | 日期、引文与原页一致，推近后的目标字可读 |
| 真实场景、事件、人物或产品画面 | Studio 素材工具、官方媒体库与 FFmpeg，候选成片抽联系表 | 指认出正确对象、事件和入出点，记录署名 |
| 跟词展开的图解、示意、动态图形和多层镜头 | 优先原生 HyperFrames，用 SVG、HTML、可寻址的 GSAP 时间线编排。需要时检索其官方组件 | 读数有单位，动作的前中后帧各有含义，关键词与录音同帧段 |
| 已有小林版式、地图、计算器、原文聚光 | 小林原生 Remotion 或 Studio 场景库，导出画面接回主片 | 复用的组件解释了当前叙事关系，样式和主片协调 |
| 为本期设计角色、道具及分层背景 | 使用当前可用的图像生成工具做美术资产（**提示词严禁包含文字/水印**），按需用 `textbook-imagery-video` 的 `prep.py`/`cutout.py`/`patches.py` 抠像或分层，再由 2.5D 景深运镜或 Three.js `makeCutout` 编排动作 | 角色跨镜一致，构图留出运动空间，缩到手机尺寸仍可辨认 |
| 数据对比卡、Mac 终端、要点列表、折线图、毛玻璃结论与浏览器审片台 | 优先调用 `fred-remotion-output`（从 `vendor/fredtalk/scripts/catalog.py` 检索 91 套组件，遵循无描边软阴影设计语言，默认关闭 FredTalk AI 角标）+ `body-text-motion-effects` + `remotion-best-practices` | 与原组件同级质感，零粗黑框，先在 Remotion Studio / 浏览器审片台确认再渲染 |
| 历史手稿、经典论文、古籍或财报原页立体特写 | 优先调用 `textbook-imagery-video` 的 **16:9 Three.js r170 书页舞台 + `BokehPass` 真实光学浅景深 + 着色器毛边荧光笔** | 纸页纵深、光学虚化与划线清晰自然，不压字、无塑料感 |
| 精确的数学变形、函数曲面、几何推导 | 优先使用 **3Blue1Brown 风格 Canvas/SVG/Three.js 极简发光数学视觉** 或 Manim。**🚫 严禁用纯 Python 代码在 Blender 里拼低模基础几何体和挤出 3D 立体字**（无手工精模与真实 PBR 贴图会显得塑料感重、拉低全片质感） | 数值或几何关系能核对，空间关系清晰克制、无低模塑料感 |
| 用户主动发来参考视频要求拆解/复刻节奏 | 仅此时调用 `rea-video` 输出 `VIDEO.md` 与拆片报告；**未发参考视频严禁调用** | 拆解证据可核查，未提供参考片时零误触发 |
| 真人或合成旁白、跟词字幕、配乐与音效 | 有录音优先使用原音及对齐工具；无录音按委托生成声音。Studio 的对时、混音程序与 FFmpeg 联用 | 独立核对关键词、停顿、声轨响度和最终声画时长 |
| 最终可播文件 | 使用 FFmpeg 合成、ffprobe 验证轨道；用各原生引擎的复渲帧与最终编码对应帧核对 | 取样覆盖关键动作和跨引擎接缝，并完整解码 |

用户指定工具时优先遵循指定范围。若现有工具做不出关键的一镜，查看当前可用的应用、Skill 或 CLI，并查候选工具的官方用法；拿本题最难的几秒做小样，看清楚改进再扩大使用。需要账户、付费服务或上传时，按实际授权处理。记录具体原因和可行替代；出片前把最终采用的工具与计划对照一次。

## 原生 HyperFrames 镜头

1. 运行 `hyperframes --version` 核实当前 CLI；在独立工程锁定已验证的版本、动画库与字体。把口播短语的绝对时刻换算成该镜头的局部时刻。约定主片首帧包含、尾帧排除，例如主片帧 202 至 680 对应区间 `[202,681)`，总共 479 帧。
2. 在工程入口 `index.html` 设置 `data-composition-id`、`data-start`、`data-duration`、`data-width` 与 `data-height`。把暂停的 GSAP 时间线登记到 `window.__timelines[id]`。素材和字体放在工程中；复杂镜头优先使用本地资源，使同一帧可被反复寻址。检查当前版本的官方约定。[HyperFrames 官方工程与编排 Skill](https://github.com/heygen-com/hyperframes/tree/main/skills)
3. 以本场实际可执行文件取样、渲染。下例的 `S` 为 Studio 根目录，`COMP` 为镜头工程，`PLATE` 是工程以外的新输出目录，`HF` 为当前项目实际使用的 CLI。将示例帧数、尺寸和帧率替换成导演表里的值。

```bash
"$HF" check "$COMP"
python3 "$S/scripts/hyperframes_plate.py" "$COMP" --cli "$HF" --out "$PLATE" --fps 30 --frames 479 --size 1920x1080
"$HF" snapshot "$COMP" --at 0.5,2.4 --no-end --output "$PLATE/review"
```

4. `plate.mp4` 是原生 CLI 产物，`receipt.json` 保存版本、帧率、实际解码帧数、入口摘要及渲染参数。需要在 Studio 直接逐帧叠放时，运行 `python3 "$S/scripts/xiaolin_plate.py" import "$PLATE/plate.mp4" "$FILM/assets/hf-shot" --fps 30`，再用现有逐帧素材桥接。已锁定的成片也可用 FFmpeg 只替换选定的帧区间，并沿用音轨。
5. 对照原生快照、导出镜头和最终编码帧，尤其检查切入前一帧、切入帧、最后一帧、切出帧。预览真实运动、字幕安全区与音画触发。跨引擎复核时使用对应引擎的参考帧。
