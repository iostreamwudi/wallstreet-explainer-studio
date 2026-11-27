# Studio Kit

从工作室实际制作工程移植的 Remotion 镜头源码。可以在原件上落下手绘圈，跟随一句口播推近报纸引文，或者把下一镜的内容嵌进翻页片头。附两个可直接预览的竖屏合成，默认画面由代码生成。

## 从仓库根目录启动

```sh
cd studio-kit
npm ci
npm run check
npm run studio
```

在 Studio 左侧选择 `PageFlipIntro` 或 `DeskMarks`，拖动时间线即可看分镜。前者 6 秒，后者 4 秒，都是 1080 × 1920、30 fps。制作机需要 Node.js 20 或更新的兼容版本及 npm，首次导出需要可用的 Chrome Headless Shell 或兼容的 Chromium。React 19.2.4、Remotion CLI 与 Remotion 4.0.515、TypeScript 5.9.3 的依赖记录在本目录锁文件。

在渲染机上从本目录分别打包、导出静帧与 MP4。CLI 将浏览器下载到自己的缓存，已有浏览器可通过 `--browser-executable` 指向可执行文件。

```sh
npm run bundle
npx remotion still index.tsx PageFlipIntro out/title.png --frame=138
npx remotion render index.tsx DeskMarks out/desk-marks.mp4
```

## 按画面需要选组件

| 画面用途 | 源码 | 如何使用 |
| --- | --- | --- |
| 翻页、视频字蒙版、镜头后拉、片名显影 | [PageFlipIntro.tsx](components/PageFlipIntro.tsx) | `title` 和 `subtitle` 换片名，`pages` 接图片数组，`titleVideo` 接填充文字的短视频，`audio` 接片头混音。缺省时翻页用程序纹样，标题保留动态显影。 |
| 胶片氛围、灯光扫过桌面、镜头炫光、雷达点、红圈、羽化图片、封条撕裂 | [StudioVFX.tsx](components/StudioVFX.tsx) | 在同一 `Sequence` 内给组件传入触发帧，光、标注和字幕可以对齐同一处声音重音。 |
| B-roll 连切、图片缓推、原件加引文、金属数字、冲击印章、电路叠层、按词字幕、斜向扫光转场 | [EditorialChrome.tsx](components/EditorialChrome.tsx) | 传入已核验的截图和引用原文。长引文需要在实际尺寸检查折行；需要精确定位原字时，用工程里的坐标化截图镜头。 |
| 摄影机轨迹、图钉、平铺桌面和字幕 | [CameraDesk.tsx](components/CameraDesk.tsx) | `evalCamera(frame, keys)` 计算有序关键帧之间的位置、缩放和倾角。桌面纹理通过 `src` 传入。 |
| 芯片及晶圆图标 | [ChipIcons.tsx](components/ChipIcons.tsx) | 自适应尺寸和颜色的原创建模示意 SVG。 |
| 字体、色值、竖屏字幕安全区 | [theme.ts](theme.ts) | 换画幅时，重新设定安全区并抽帧审片。 |

## 在自己的镜头里接素材

把有权使用的音频、截图或视频放入本目录的 `public/`，参数传相对于该目录的路径，例如 `pages={["notes/p1.jpg", "notes/p2.jpg"]}`。可替换资源默认被 Git 忽略。片头的示例画面与测试字幕可自由替换。片名宜短，多行长标题另调字号和布局。

组件的 CSS 字体栈使用 Noto Sans SC 及系统后备字体。需要跨机字形一致时，按根目录的字体许可将字体嵌入自己的合成。企业徽标、真人肖像、实拍视频、新闻原件、个人片头音轨及云账号均由各工程单独配置。外部引擎与素材授权见[第三方说明](../THIRD_PARTY.md)。
