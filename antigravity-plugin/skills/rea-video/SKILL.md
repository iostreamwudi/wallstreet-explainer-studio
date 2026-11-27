---
name: rea-video
description: 用户主动提供参考片并要求分析时，拆解画面来源、动作、景别、切点和声画关系，输出带时间码的可复核拆片报告。
---

# 参考片拆解

确认要分析的是用户指定的参考片，并定位可读取的文件及其实际时长。对登录限制、需要第三方处理或付费的服务先核对当次可用权限。可直接用发行仓库的本地命令检查切点和关键帧，在独立工作目录中运行，联系表将写入当前目录的 `sheets/`。

```sh
python3 "$STUDIO_ROOT/scripts/footage.py" scenes "$REFERENCE"
python3 "$STUDIO_ROOT/scripts/footage.py" sheet "$REFERENCE" --step 2
```

打开联系表，回看片中入点、改变方向处及出点。逐镜写明参考片时间码、观众先看见什么、出现何种运动、怎样切向下一镜、声音有没有提前或跨过切点。区分观察到的画面、对制作机制的推测和未知项。一张光影自然的画面不足以断言使用了某个 AI 模型。将可迁移的做法写成给导演和动效师的 `VIDEO.md`。

需要进一步拆分声音、图层和摄影机时，使用[上游完整技能手册](upstream/GUIDE.md)及[输出模板](upstream/references/output-template.md)。要启用原版 CLI，在独立 Python 3.10+ 环境中运行以下命令；本地 FFmpeg 也需可用。将可选 OCR、模型和网络供应商按实际需求单独配置。

```sh
python -m pip install "rea-video @ git+https://github.com/JuneYaooo/rea-video@78160e053d378018e970d802d7bb7fa976c649f3"
rea-video --help
```

上游文字手册按 Apache-2.0 附带。上游案例视频与第三方素材由读者自行获取。[源码版本](https://github.com/JuneYaooo/rea-video/tree/78160e053d378018e970d802d7bb7fa976c649f3) · [许可证](upstream/LICENSE) · [版权通知](upstream/NOTICE)
