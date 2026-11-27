---
name: textbook-imagery-video
description: 从用户可用的 PDF 书页、研究报告或图版中采集指定页，记录出处和焦点，制作可追踪原文的翻页或局部推近镜头。
---

# 从原书页进入证据

先核定作品、作者、版本、页码、原件来源和使用依据。PDF 文件首页的索引是 1，可能与页面印刷号码不同。使用本地 Poppler 的 `pdftoppm` 和 Python 3，以下命令在本技能目录运行。

```sh
python3 scripts/page_asset.py "$PDF" --page 3 --source "$SOURCE_URL" --credit "$CREDIT" --focus 0.12 0.35 0.72 0.15 --out "$WORK/page-03"
```

`page.png` 是整页图，`source.json` 保存原件的 SHA-256、来源、页码及左上角归一化的焦点框。打开页面，核对框内原文和讲稿是否一致。让观众先看到整页或页码，再推近这一行。片中保留足够长的阅读时间，裁切后检查单位和脚注。

制作翻页时，将采集的页面复制到活动 Remotion 工程的 `public/`，传入 Studio Kit 的 `PageFlipIntro` 的 `pages` 属性。需要在一页内部定位时，使用 `evalCamera` 设计入点和落点，投影与圆角应跟页面共面移动。示意、动画重绘和实际书页分别标明。此接法提供本地采页和公共组件，自行提供合法 PDF。
