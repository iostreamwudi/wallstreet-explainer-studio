#!/usr/bin/env python3
import argparse
import base64
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

import requests

COSY_SCRIPT = Path(__file__).parent / "cosyvoice_manager.py"
VOLC_TTS_URL = "https://openspeech.bytedance.com/api/v3/plan/tts/unidirectional"
DEFAULT_DOUBAO_SPEAKER = os.getenv("VOLC_TTS_SPEAKER", "zh_male_shaonianzixin_uranus_bigtts")


def get_volc_key():
    return os.getenv("VOLC_AGENT_PLAN_KEY", "").strip()


def has_dashscope_key():
    return bool(os.getenv("DASHSCOPE_API_KEY"))


def try_doubao_seed_tts2(text: str, out_path: Path, speaker: str = DEFAULT_DOUBAO_SPEAKER, speech_rate: int = 15) -> bool:
    api_key = get_volc_key()
    if not api_key:
        return False
    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": api_key,
        "X-Api-Resource-Id": "seed-tts-2.0",
        "X-Api-Request-Id": str(uuid.uuid4()),
    }
    payload = {
        "user": {"uid": str(uuid.uuid4())},
        "req_params": {
            "text": text,
            "speaker": speaker,
            "audio_params": {
                "format": "mp3",
                "sample_rate": 24000,
                "speech_rate": int(max(-50, min(100, speech_rate))),
            },
        },
    }
    for attempt in range(3):
        try:
            resp = requests.post(VOLC_TTS_URL, headers=headers, json=payload, stream=True, timeout=45)
            if resp.status_code != 200:
                print(f"[Doubao-Seed-TTS-2.0] HTTP {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
                return False
            buf = bytearray()
            for line in resp.iter_lines(decode_unicode=True):
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                code = obj.get("code", 0)
                if code == 0 and obj.get("data"):
                    buf.extend(base64.b64decode(obj["data"]))
                elif code == 20000000:
                    break
                elif code != 0:
                    print(f"[Doubao-Seed-TTS-2.0] code={code} msg={obj.get('message')}", file=sys.stderr)
                    return False
            if len(buf) > 1500:
                tmp_mp3 = out_path.with_suffix(".doubao.tmp.mp3")
                tmp_mp3.write_bytes(buf)
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-i", str(tmp_mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_path)],
                    check=True,
                )
                tmp_mp3.unlink(missing_ok=True)
                print(f"DOUBAO_SEED_TTS_2_OK | speaker={speaker} | rate={speech_rate} | out={out_path}")
                return True
        except Exception as e:
            print(f"[Doubao-Seed-TTS-2.0] attempt {attempt+1} err: {e}", file=sys.stderr)
            time.sleep(1.5 * (attempt + 1))
    return False


def try_dashscope(text: str, out_path: Path, rate: float = 1.08) -> bool:
    vid = os.getenv("DASHSCOPE_VOICE_ID", "").strip()
    if not vid or not has_dashscope_key():
        return False
    py = sys.executable
    cmd = [
        py, str(COSY_SCRIPT), "speak",
        "--text", text, "--out", str(out_path),
        "--model", os.getenv("DASHSCOPE_MODEL") or "cosyvoice-v3-plus",
        "--voice-id", vid, "--rate", str(rate),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000:
        print(r.stdout.strip())
        return True
    print(f"[DashScope] 合成失败，准备回退：{r.stderr.strip()[:220]}", file=sys.stderr)
    return False


def try_voicestudio(base_url: str, voice_id: str, text: str, out_path: Path) -> bool:
    try:
        if requests.get(f"{base_url.rstrip('/')}/health", timeout=2).status_code != 200:
            return False
    except Exception:
        return False
    if not voice_id:
        return False
    r = requests.post(
        f"{base_url.rstrip('/')}/v1/audio/speech",
        json={"model": "tts-1", "voice": voice_id, "input": text, "response_format": "wav"},
        timeout=120,
    )
    if r.status_code == 200 and len(r.content) > 2000:
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", "pipe:0", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_path)], input=r.content, check=True)
        print(f"VOICESTUDIO_OK | voice={voice_id} | out={out_path}")
        return True
    return False


def synth_edge_tts(text: str, out_path: Path, voice: str = "zh-CN-YunyangNeural", rate: str = "+12%", pitch: str = "-2Hz"):
    tmp_mp3 = out_path.with_suffix(".tmp.mp3")
    subprocess.run(
        [sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}", "--text", text, "--write-media", str(tmp_mp3)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(tmp_mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_path)],
        check=True,
    )
    tmp_mp3.unlink(missing_ok=True)
    print(f"EDGE_TTS_FALLBACK_OK | voice={voice} | out={out_path}")


def main():
    ap = argparse.ArgumentParser(description="智能配音：Doubao-Seed-TTS-2.0（少年梓辛 2.0）→ DashScope → 本地 VoiceStudio → edge-tts")
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tier", choices=["draft", "final"], default="final", help="draft=自托管或 Edge，final=优先尝试已配置云服务")
    ap.add_argument("--speaker", default=DEFAULT_DOUBAO_SPEAKER, help="Doubao-Seed-TTS-2.0 speaker ID")
    ap.add_argument("--speech-rate", type=int, default=8, help="Doubao-Seed-TTS-2.0 speech_rate (-50..100)")
    ap.add_argument("--rate", type=float, default=1.08, help="Fallback DashScope speech_rate")
    args = ap.parse_args()

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.tier == "final":
        if try_doubao_seed_tts2(args.text, out_path, args.speaker, args.speech_rate):
            return
        if try_dashscope(args.text, out_path, args.rate):
            return

    endpoint = os.getenv("VOICESTUDIO_URL")
    if endpoint and os.getenv("VOICESTUDIO_VOICE_ID"):
        try:
            if try_voicestudio(endpoint, os.environ["VOICESTUDIO_VOICE_ID"], args.text, out_path):
                return
        except (requests.RequestException, subprocess.SubprocessError) as error:
            print(f"[VoiceStudio] {error}", file=sys.stderr)
    synth_edge_tts(args.text, out_path, voice=os.getenv("EDGE_TTS_VOICE", "zh-CN-YunyangNeural"))


if __name__ == "__main__":
    main()
