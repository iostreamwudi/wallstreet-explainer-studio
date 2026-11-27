#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
from pathlib import Path

try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

def get_api_key():
    key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Set DASHSCOPE_API_KEY for your own account")
    return key


def upload_to_dashscope_oss(file_path: Path, api_key: str) -> str:
    """Upload the explicitly supplied reference audio to DashScope temporary storage."""
    from dashscope.utils.oss_utils import OssUtils
    res = OssUtils.upload(model="voice-enrollment", file_path=str(file_path), api_key=api_key)
    oss_url = res[0] if isinstance(res, tuple) else str(res)
    if not oss_url:
        raise RuntimeError("DashScope OSS 上传返回空地址")
    return oss_url


def cmd_enroll(args):
    import dashscope
    from dashscope.audio.tts_v2 import VoiceEnrollmentService
    api_key = get_api_key()
    dashscope.api_key = api_key

    audio_url = args.audio_url
    extra_headers = None
    if not audio_url:
        fp = Path(args.file).resolve()
        if not fp.exists():
            raise FileNotFoundError(f"找不到参考音频：{fp}")
        print(f"Uploading reference audio to DashScope private OSS: {fp.name} ...")
        audio_url = upload_to_dashscope_oss(fp, api_key)
        extra_headers = {"X-DashScope-OssResourceResolve": "enable"}


    svc = VoiceEnrollmentService(api_key=api_key, headers=extra_headers)
    voice_id = svc.create_voice(
        target_model=args.model,
        prefix=args.prefix,
        url=audio_url,
        language_hints=["zh"],
    )

    print(f"Enrolled voice_id={voice_id} (model={args.model}), polling status...")
    status = "DEPLOYING"
    for _ in range(30):
        info = svc.query_voice(voice_id=voice_id)
        status = info.get("status", "UNKNOWN") if isinstance(info, dict) else str(info)
        print(f"  status={status}")
        if status == "OK":
            break
        if status in {"UNDEPLOYED", "FAILED", "ERROR"}:
            raise RuntimeError(f"Voice enrollment failed: {info}")
        time.sleep(2)

    if status != "OK":
        raise RuntimeError(f"Voice enrollment did not become OK in time (last status={status})")

    print(f"ENROLL_SUCCESS | model={args.model} | voice_id={voice_id}")


def cmd_list(args):
    import dashscope
    from dashscope.audio.tts_v2 import VoiceEnrollmentService
    api_key = get_api_key()
    dashscope.api_key = api_key
    svc = VoiceEnrollmentService(api_key=api_key)
    voices = svc.list_voices(prefix=args.prefix, page_index=0, page_size=20)
    print(json.dumps(voices, ensure_ascii=False, indent=2))


def polish_studio_wav(raw_path: Path, out_path: Path):
    """Transparent broadcast mastering chain: preserve natural vocal texture with zero gating/warble artifacts."""
    import subprocess
    af = (
        "highpass=f=80,"
        "equalizer=f=160:t=q:w=1.1:g=1.6,"
        "equalizer=f=3800:t=q:w=1.8:g=-1.6,"
        "alimiter=limit=0.92:attack=5:release=50"
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw_path), "-af", af, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_path)],
        check=True,
    )


def cmd_speak(args):
    import dashscope
    from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer
    api_key = get_api_key()
    dashscope.api_key = api_key
    model = args.model or os.getenv("DASHSCOPE_MODEL") or "cosyvoice-v3-plus"
    voice_id = args.voice_id or os.getenv("DASHSCOPE_VOICE_ID")
    if not voice_id:
        raise RuntimeError("尚未注册 dashscope_voice_id，请先运行 enroll 或传入 --voice-id")

    synth = SpeechSynthesizer(
        model=model,
        voice=voice_id,
        format=AudioFormat.WAV_48000HZ_MONO_16BIT,
        speech_rate=args.rate,
        pitch_rate=args.pitch,
    )
    audio = synth.call(args.text)
    if not audio or len(audio) < 1000:
        raise RuntimeError("DashScope 返回音频为空")
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.no_polish:
        out_path.write_bytes(audio)
    else:
        raw_tmp = out_path.with_suffix(".raw.wav")
        raw_tmp.write_bytes(audio)
        polish_studio_wav(raw_tmp, out_path)
        raw_tmp.unlink(missing_ok=True)
    print(f"DASHSCOPE_SPEAK_OK | model={model} | voice={voice_id} | polished={not args.no_polish} | out={out_path}")


def main():
    ap = argparse.ArgumentParser(description="阿里云百炼 DashScope CosyVoice 专属音色管理与合成")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_en = sub.add_parser("enroll", help="上传参考音频并注册永久固定 voice_id")
    audio = p_en.add_mutually_exclusive_group(required=True)
    audio.add_argument("--file", help="授权使用的音频路径")
    audio.add_argument("--audio-url", help="授权使用的参考音频 URL")
    p_en.add_argument("--model", default=os.getenv("DASHSCOPE_MODEL") or "cosyvoice-v3-plus", help="目标模型，需与合成时使用的模型一致")
    p_en.add_argument("--prefix", default="narrator", help="音色前缀（仅小写字母和数字，<10字符）")
    p_en.set_defaults(func=cmd_enroll)

    p_ls = sub.add_parser("list", help="列出账号下已注册的 CosyVoice 复刻音色")
    p_ls.add_argument("--prefix", default=None)
    p_ls.set_defaults(func=cmd_list)

    p_sp = sub.add_parser("speak", help="使用已注册固定音色合成 48kHz WAV")
    p_sp.add_argument("--text", required=True)
    p_sp.add_argument("--out", required=True)
    p_sp.add_argument("--model", default="")
    p_sp.add_argument("--voice-id", default="")
    p_sp.add_argument("--rate", type=float, default=1.0, help="语速倍率（默认 1.0 原速最自然，避免发紧）")
    p_sp.add_argument("--pitch", type=float, default=1.0)
    p_sp.add_argument("--no-polish", action="store_true", help="跳过棚录降噪暖声母带处理")
    p_sp.set_defaults(func=cmd_speak)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
