"""Apply a reviewed keep-list to a recording and translate source SRT timestamps."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


STAMP = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d\d\d)")


def seconds(stamp):
    match = STAMP.fullmatch(stamp.strip())
    if not match:
        raise ValueError("Invalid SRT timestamp: " + stamp)
    h, m, s, ms = map(int, match.groups())
    return h * 3600 + m * 60 + s + ms / 1000


def stamp(seconds):
    whole, ms = divmod(round(seconds * 1000), 1000)
    mins, sec = divmod(whole, 60)
    hour, minute = divmod(mins, 60)
    return f"{hour:02}:{minute:02}:{sec:02},{ms:03}"


def retime(path, keep):
    mapped, partial = [], []
    blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip())
    for block in filter(None, blocks):
        lines = block.splitlines()
        if len(lines) < 3 or " --> " not in lines[1]:
            raise ValueError("Expected numbered SRT cues with HH:MM:SS,mmm timestamps")
        start, end = map(seconds, lines[1].split(" --> "))
        if end <= start:
            raise ValueError(f"Invalid subtitle interval for {lines[0]}")
        cursor, visible = 0, []
        for a, b in keep:
            lo, hi = max(start, a), min(end, b)
            if hi > lo:
                visible.append((cursor + lo - a, cursor + hi - a))
            cursor += b - a
        if not visible:
            continue
        if sum(b - a for a, b in visible) < (end - start) - .001:
            partial.append(lines[0])
        mapped.append(f"{len(mapped)+1}\n{stamp(visible[0][0])} --> {stamp(visible[-1][1])}\n" + "\n".join(lines[2:]))
    return "\n\n".join(mapped) + ("\n" if mapped else ""), partial


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--keep", type=Path, required=True, help='Source seconds, e.g. [[0,1.2],[1.6,4.0]]')
    parser.add_argument("--srt", type=Path, help="UTF-8 SRT aligned to the source recording")
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output directory")
    keep = json.loads(args.keep.read_text())
    source_duration = duration(args.source)
    if not isinstance(keep, list) or not keep:
        parser.error("The keep list must contain at least one interval")
    previous = 0.0
    for span in keep:
        if not isinstance(span, list) or len(span) != 2 or not all(type(v) in (float, int) and math.isfinite(v) for v in span):
            parser.error("Each interval must contain two finite source times")
        a, b = span
        if a < previous or b <= a or b > source_duration + .001:
            parser.error("Intervals must be chronological, disjoint and within source duration")
        previous = b
    filters = [f"[0:a:0]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[s{i}]" for i, (a,b) in enumerate(keep)]
    sources = "".join(f"[s{i}]" for i in range(len(keep)))
    filters.append(f"{sources}concat=n={len(keep)}:v=0:a=1[out]")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp) / "roughcut"
        stage.mkdir()
        audio = stage / "audio.wav"
        subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(args.source),"-filter_complex",";".join(filters),"-map","[out]","-ar","48000","-c:a","pcm_s24le",str(audio)],check=True)
        loudness = subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",str(audio),"-af","loudnorm=print_format=json","-f","null","-"],capture_output=True,text=True,check=True).stderr
        stats = json.loads(loudness[loudness.rfind("{"):loudness.rfind("}") + 1])
        needs_review = []
        if args.srt:
            subtitles, needs_review = retime(args.srt, keep)
            (stage / "subtitles.srt").write_text(subtitles, encoding="utf-8")
        expected = sum(b - a for a, b in keep)
        actual = duration(audio)
        if abs(actual - expected) > .02:
            raise ValueError(f"Cut duration differs from keep list: {actual} versus {expected}")
        (stage / "qc.json").write_text(json.dumps({"keep_source_seconds":keep, "duration_seconds":actual, "integrated_lufs":stats["input_i"], "true_peak_dbtp":stats["input_tp"], "partial_source_subtitles_to_review":needs_review},indent=2)+"\n")
        stage.rename(args.out)


if __name__ == "__main__":
    main()
