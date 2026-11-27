---
name: fred-remotion-output
description: 在已安装的 FredTalk 官方公开库中检索适合当前镜头的组件，核验候选源码与素材，再交给 Remotion 和主剪。
---

# 在公开镜头库选组件

把导演表中的信息关系转成检索词。例如，两数对照可以检索数字变化，原文证据可以检索网页重点。先在本目录运行以下命令，得到包含候选 ID、源文件和可用性的 JSON。使用已有的 FredTalk 检出目录即可。

```sh
python3 scripts/catalog.py --root "$FREDTALK_ROOT" --query "terminal" --limit 3
```

首次使用时，可在自己的工作区检出以下固定版本。仓库含较多示例，按需获取。以下命令在工作区中新建目录，完成后将其绝对路径赋给 `FREDTALK_ROOT`。

```sh
git init FredTalk-61064de
git -C FredTalk-61064de remote add origin https://github.com/njrhts2kvv-star/FredTalk.git
git -C FredTalk-61064de fetch --depth=1 --filter=blob:none origin 61064de4c3b9ae6fd8e01264d8e7231aafecb2b2
git -C FredTalk-61064de checkout --detach FETCH_HEAD
export FREDTALK_ROOT="$PWD/FredTalk-61064de"
```

逐个打开返回的源文件，检查是否缺组件外的图片、字体或声音。优先采纳有公开源码、适合当前画幅和节奏的候选；调整数字、字数与配色后记录实际组件 ID，在关键帧上复查。未配置外部库时，可直接用 Studio 的 `RealNewsSpotlightCard`、`MetallicHeroNumber` 或 `DiagonalGoldWipe`。

此目录提供检索桥，FredTalk 的代码、示例媒体和素材按上游各自规则使用。安装和选用请看[固定上游版本](https://github.com/njrhts2kvv-star/FredTalk/tree/61064de4c3b9ae6fd8e01264d8e7231aafecb2b2)与[许可说明](https://github.com/njrhts2kvv-star/FredTalk/blob/61064de4c3b9ae6fd8e01264d8e7231aafecb2b2/LICENSE)。
