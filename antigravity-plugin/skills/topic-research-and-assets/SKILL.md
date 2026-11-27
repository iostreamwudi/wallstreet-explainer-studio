---
name: topic-research-and-assets
description: 为讲解视频寻找选题对标、一手原件和可用素材。可定位原文中的准确字句、截取授权视频区间并记录出处。
---

# 选题调研与素材

收到选题时先写下观众的疑问、需要证明的事实和预期画幅。把事实拆成可以找到原件的查询词，例如对象名、机构、时间、英文原称。先查发布机构，再看新闻报道与创作者如何解释。开场的梗和案例可以从当期公开结果里挑；记录采集日期、语境和适用受众。

在本 skill 目录建立 Python 3.10+ 虚拟环境，并执行 `python -m pip install -r requirements.txt`。网页文字定位另需 Node.js 20+、`npm install` 和 `npx playwright install chromium`。已安装的 Chrome 可经 `CHROME_BIN` 指定；视频节选需 FFmpeg、ffprobe 和 yt-dlp，后者可经 `YT_DLP_BIN` 指定。Pexels 查询可在运行时传入 `PEXELS_API_KEY`。

```bash
python scripts/research_creators.py "火星直升机" --en "Ingenuity first flight" --subs 0 --out work/benchmarks
python scripts/harvest_assets.py "机智号" --en "Ingenuity Mars helicopter" --aspect landscape --out work/assets
```

对标脚本把公开结果写入 `creator_benchmarks.json` 和 `creator_benchmarks.md`。查看每个平台的数据来源，缺少公开互动量时保留空值。素材脚本输出 `assets_manifest.json`、`assets_report.md`、文字摘录以及下载成功的图片。人工核对原文、数据口径和每件素材的使用条件。机器摘取的数字仍需打开原件复核。

对已有原件执行精准取景，将 URL 与目标原文替换为实际值。PNG 保留原页面，旁边的 `.box.json` 保存截图像素与归一化位置，可驱动推近或高亮。文字缺失或被遮挡时重选可见原句。对已获使用许可的片段，替换成实际的 URL 与入出点。两个入口均支持 `--help`。

```bash
node scripts/smart_asset_hunter.mjs --dom "$SOURCE_URL" --text "$EXACT_QUOTE" --out work/evidence.png
node scripts/smart_asset_hunter.mjs --yt-clip "$CLIP_URL" --start 00:01:12 --end 00:01:17 --out work/flight.mp4
```

给剪辑师交付「口播句 → 原件 URL → 权利人/许可 → 文件 → 时间码或定位框」。回看实际下载片段，核对主体、画幅、焦点与是否被字幕遮挡。[镜头设计手册](references/visual_inspiration_playbook.md)给出从素材过渡到解释画面的选择方法。
