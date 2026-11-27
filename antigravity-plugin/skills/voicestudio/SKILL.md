---
name: voicestudio
description: 将审定的中文口播合成为 48 kHz 单声道 WAV。支持豆包、DashScope CosyVoice、自托管 VoiceStudio 及 Edge TTS。
---

# 口播合成与试音

用已锁定文案进行短段试音，先校对专有名词、数字、单位、停顿与重读，再逐句合成。交付按句命名的 WAV，附实际时长、服务与音色、需手动复核的读音。使用真人声音需得到相应授权。

安装 Python 3.10+、FFmpeg，在本目录的虚拟环境执行 `python -m pip install -r requirements.txt`。服务参数仅在运行时经环境变量传入。

| 路线 | 参数 |
| --- | --- |
| 豆包 | `VOLC_AGENT_PLAN_KEY`，可用 `VOLC_TTS_SPEAKER` 指定有权使用的音色 |
| DashScope | `DASHSCOPE_API_KEY`、`DASHSCOPE_VOICE_ID`，可设 `DASHSCOPE_MODEL` |
| 自托管 VoiceStudio | `VOICESTUDIO_URL`、`VOICESTUDIO_VOICE_ID`，服务需提供 `GET /health` 和 `POST /v1/audio/speech` |
| Edge TTS | 可用 `EDGE_TTS_VOICE` 选择语音，需能连接相应网络服务 |

```bash
python scripts/speak_with_default_voice.py --tier draft --text "先看它离开地面的那一刻。" --out work/line-01.wav
python scripts/cosyvoice_manager.py list --help
```

`draft` 优先使用已配置的自托管服务，其次 Edge。选 `final` 时先尝试可用的豆包与 DashScope，再走上述后备服务。服务可用性与费用取决于使用者的账号和网络。成功日志以实际服务为准。制作同一条片子时检查各段音色匹配，替换服务后重新对齐声画。

管理自己获得授权的音色时，`python scripts/cosyvoice_manager.py enroll --file authorized-reference.wav` 会上传所选录音至 DashScope，输出该账号的新音色 ID。按账户的模型兼容要求使用一致的 `DASHSCOPE_MODEL`。单独合成可调用 `python scripts/cosyvoice_manager.py speak --text "第一句。" --out work/line-01.wav`。注册与合成均操作使用者自己的账号；不要将音色 ID、录音或密钥放入版本管理。
