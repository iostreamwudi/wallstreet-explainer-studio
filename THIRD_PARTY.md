# 第三方代码、画面与字体

| 归属 | 随仓库提供 | 许可与来源 |
| --- | --- | --- |
| HeyChengC / wallstreet-explainer | 网页渲染器、模板库、横竖屏示例代码、程序生成的占位素材，以及部分制作参考。Studio 在其基础上增加了岗位、制作流程和工具。 | [项目及上游版本](https://github.com/HeyChengC/wallstreet-explainer/tree/b79bc0573455cb5fe335e78f653012e658fa9758) · [原 MIT 许可证与示例媒体例外](LICENSE) |
| howoneai / xiaolin-explainer-packaging | Remotion 原生引擎、分镜工具、演示资源与制作参考位于 `vendor/xiaolin-explainer-packaging/`。 | [上游版本](https://github.com/howoneai/xiaolin-explainer-packaging/tree/36b89c3cc4cfa3cabc96be4ec30685f731d2dc74) · [MIT 与字体例外](vendor/xiaolin-explainer-packaging/LICENSE) |
| Wikimedia Commons 作者 | 小林咖啡演示中的八张照片，保留上游缩小后的分辨率。 | [逐张作者、许可、原件及改动](vendor/xiaolin-explainer-packaging/templates/demo_assets/CREDITS.md) · [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) · [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Dharma Type、Montserrat 项目作者、Noto 与其他字体作者 | Studio 目录随附 Bebas Neue、Montserrat 和 Noto Sans SC；小林原生引擎附八种字体。 | [Bebas Neue OFL](fonts/BebasNeue-OFL.txt) · [Montserrat OFL](fonts/Montserrat-OFL.txt) · [Noto 与小林字体的逐项版权和 OFL](vendor/xiaolin-explainer-packaging/templates/engine/public/fonts/LICENSES.txt) |
| Natural Earth | 模板库点阵世界地图由土地轮廓生成，制作代码位于 `kit/assets/make_map.py`。 | [Natural Earth 公有领域条款](https://www.naturalearthdata.com/about/terms-of-use/) |

`kit/assets/ph/` 的图像由上游生成脚本 [make.py](kit/assets/make.py) 绘制，供场景模板占位。真实新闻、品牌标志和节目影像需要按所使用的每件素材核对权利和署名。上游《AI 到底有多烧钱》等实例的第三方新闻画面仅在上游展示；本仓库保留相应镜头代码及[素材出处](examples/ai-burn-money/CREDITS.md)。

## Sample inputs

`examples/prime-gaps-studio/` 和 `examples/prime-gaps-fusion/` 保留自绘图形、镜头代码与原件坐标记录。复作原网页镜头时，根据 [source.json](examples/prime-gaps-studio/source.json) 的 URL、视口尺寸、滚动位置和 DPR 采集本人有权使用的 `source.png` 放在前一目录；网页有改版时重新测量框选位置。自配旁白放在同目录的 `narration.m4a`，并重新对齐时间。开箱测试可以直接选 `--demo` 或 `--demo-v`。

## 自备项目资源

制作笔记中提到的 MiSans、阿里妈妈数黑体、优设标题黑等字体可按各自的发布条款自行安装。随附 Noto Sans SC 可用于中文，字面宽度、粗细与标题倾角会有差异。可用 `scripts/local.json` 的 `fonts_dir` 指向已获授权的字体目录。小林的可选优设标题黑路径与官方获取地址见其字体许可清单。

[Studio Kit](studio-kit/README.md) 是 Studio 自有制作工程中拆出的原创建模示意、React 动效、摄影机及新闻画面组件。其独立锁文件使用 Remotion 4.0.515，运行 `npm ci --prefix studio-kit` 安装。翻页片头使用可替换的标题、纹样和媒体输入，实际节目的新闻切片、公司徽标、声音与私人资产由使用方准备。

浏览器、Python 环境、npm 包和模型权重按需安装。Playwright 路线在根目录执行 `npm ci` 和 `npm run setup`。已有兼容 Chromium 时，Studio 渲染入口也接受指向可执行文件的 `CHROME_BIN`。使用小林原生片段桥接脚本前，在仓库根目录执行 `npm ci --prefix scripts/xiaolin_runtime`。该入口使用它自己的 Remotion 4.0.242 锁文件。Node 20+、Python 3.11 与 PATH 中的 FFmpeg / ffprobe 是适合本仓库的起点。Python 依赖见 [requirements.txt](requirements.txt)。使用 Remotion 的主体应核对其[授权条件](https://www.remotion.dev/docs/license)。

`_studio_assets/` 和 `_studio_runtime/` 表示制作者工作区内自备的品牌、声音或算力资源。外部素材商用授权、子服务账号、音色克隆授权、云端计费和 GPU 访问由使用方配置。制作前按当前环境核对可用入口。

## 创作扩展

| 扩展 | 随发行包提供的部分 | 上游与授权 |
| --- | --- | --- |
| HyperFrames | Studio 的原生 CLI 渲染桥、3 秒示例，以及六份原版技术参考。命令行和浏览器按需安装。 | [上游版本](https://github.com/heygen-com/hyperframes/tree/1cb750bbae3ab2aaecc19f300d8cc2a55adab08b) · [随附 Apache-2.0](antigravity-plugin/skills/hyperframes/upstream/LICENSE) |
| rea-video | Studio 的本地拆片入口，外加锁定版本的完整上游技能文字。原版 CLI 和 OCR 按需安装。 | [上游版本](https://github.com/JuneYaooo/rea-video/tree/78160e053d378018e970d802d7bb7fa976c649f3) · [随附 Apache-2.0](antigravity-plugin/skills/rea-video/upstream/LICENSE) · [NOTICE](antigravity-plugin/skills/rea-video/upstream/NOTICE) |
| FredTalk | Studio 的公开目录检索桥；可对接已安装的官方源码，下载时按需选择示例与媒体。 | [FredTalk 代码与 MIT 许可](https://github.com/njrhts2kvv-star/FredTalk/blob/61064de4c3b9ae6fd8e01264d8e7231aafecb2b2/LICENSE) · [源素材使用说明](https://github.com/njrhts2kvv-star/FredTalk/blob/61064de4c3b9ae6fd8e01264d8e7231aafecb2b2/library/material-policy.json) |
| Remotion 技能 | Studio 自写的帧时钟、打包和验片说明，链接至官方手册。运行时由各工程的 npm 锁文件安装。 | [官方技能库](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9) · [Remotion 运行许可](https://www.remotion.dev/docs/license) |
| 书页与音频粗剪 | Studio 自写的本地 PDF 栅格化、原件焦点记录、原声保留区间拼接、字幕重定时和响度检查。安装 Poppler 或 FFmpeg 以启用相应功能。 | [书页适配](antigravity-plugin/skills/textbook-imagery-video/SKILL.md) · [音频粗剪适配](antigravity-plugin/skills/audio-subtitle-roughcut/SKILL.md) |

另外获得的媒体、商标、字体及录音依各自授权使用。
