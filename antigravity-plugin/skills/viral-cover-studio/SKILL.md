---
name: viral-cover-studio
description: 调研同题封面，按实际素材设计 3:4 和 9:16 标题封面，支持单主体、顶部标题目录与三联图。
---

# 短片封面

输入为成片、已核实的一句话命题、已授权的清晰主体图与发布位置。先截取最有辨识度的实际帧，再与同题材的标题尺度、明暗对比和构图比较。只取视觉原则，使用自己的画面与文案。

在本目录运行 `python -m pip install -r requirements.txt` 后，可用 `python scripts/harvest_viral_covers.py --queries "火星飞行|探测器" --out work/research` 查找 B 站公开参考。打开生成的拼图，记录采集日与可见样本数；搜索受限时可手动记录真实候选。解读指引见 [封面手册](references/cover_playbook.md)。

生成封面需要 Node.js 20+。在本目录运行 `npm install` 与 `npx playwright install chromium`，或用 `CHROME_BIN` 指向可用的 Chrome。将自有图片与以下 `cover.json` 放在同一个目录。

```json
{
  "mode": "portrait_bottom",
  "image": "subject.jpg",
  "line1": "火星空气这么薄",
  "line2Prefix": "直升机怎样",
  "line2Accent": "起飞？",
  "out3x4": "cover-3x4.jpg",
  "out9x16": "cover-9x16.jpg"
}
```

```bash
node scripts/render_zero1_cover.mjs --config cover.json
```

两个 JPEG 分别为 1080×1440 与 1080×1920。可选字段包括 `kicker`、`subtitle`、`brand` 和 `imagePosition`。目录式使用 `cinema_top_index` 和 `line1Prefix`、`line1Accent`、`line2`、`indexItems`。三联图用 `triptychImages` 指定三张本地图片，配合 `portrait_bottom`。文字与图片位置须分别在两种比例下检视。默认调用浏览器系统字体，可将自行获准的字库置于 `STUDIO_COVER_FONTS`；脚本列有可识别的文件名。
