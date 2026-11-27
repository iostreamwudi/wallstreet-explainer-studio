---
name: remotion-best-practices
description: 将口播、画幅和帧号落实为可复现的 Remotion 镜头，检查类型、打包与实际合成入口。
---

# Remotion 镜头开发

在发行仓库里定位 `studio-kit/package.json` 和 `studio-kit/index.tsx`。以下命令在该目录运行。这个运行时与小林桥接工程采用不同的 Remotion 版本，各自使用所在目录的锁文件。

```sh
npm ci
npm run check
npm run bundle
npx remotion compositions dist
npm run studio
```

在 `Composition` 中设置镜头的 ID、画幅、帧率和时长。把片中绝对帧号减去该镜头的入点，在 `Sequence` 内以 `useCurrentFrame()` 取本地帧。用口播重音、原件焦点和剪出时刻设关键帧。把新闻原件、截图、授权视频和外置字体放在当前工程的 `public/` 下，代码用 `staticFile()` 引用相对路径。预演时拖动时间线来回检查，同一帧应得到同一画面。

抽取入点、动作的中段、落点与切出前一帧。按次序检查中文字形、数字位数、字幕安全区、帧序、字体载入和媒体解码。在服务端导出前用同一个锁文件安装依赖，交付项目时记录合成 ID、帧率与实际渲染命令。

本适配说明由 Studio 编写。需要特殊功能时参阅 [Remotion 官方文档](https://www.remotion.dev/docs/)和[上游技能库的固定版本](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9/skills/remotion-best-practices)。
