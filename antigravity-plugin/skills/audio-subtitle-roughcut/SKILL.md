---
name: audio-subtitle-roughcut
description: 对有原录音和审定保留区间的口播做本地粗剪，同步调整现有 SRT，检查实际时长、综合响度与真峰值。
---

# 原声粗剪和字幕对齐

先听整句，标出口误、重说及需要保留的停顿。删除范围以实际原声核定，保留列表使用原音秒数，例如 `[[0,1.2],[1.6,4.0]]`。输出连续拼接所列区间，保留原始语速和声道；不同录音分别处理。

在本技能目录运行以下命令，要求 Python 3、FFmpeg 和 ffprobe。传入的 SRT 应与原音处于同一时间坐标。只有录音时，可以先省去 `--srt`；需要转写时使用制作者已配置的 ASR 和音频上传权限。

```sh
python3 scripts/roughcut.py "$RECORDING" --keep "$WORK/keep.json" --srt "$WORK/source.srt" --out "$WORK/review-01"
```

输出 48 kHz、24 位 PCM 的 `audio.wav`、可选 `subtitles.srt` 及 `qc.json`。QC 记录实际时长、原输出的综合 LUFS 与真峰值 dBTP。跨越剪点的部分字幕会列进 `partial_source_subtitles_to_review`，按剪后的原话核正文字。试听每个拼接处的尾音与吸气，再听一遍全文并检查字幕节奏。达到发行响度可在最终混音阶段调整。
