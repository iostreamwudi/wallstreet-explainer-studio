"""Compare a complete Studio export with freshly rendered project frames at its native output fps."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image


def command(*args):
    subprocess.run([str(a) for a in args], check=True)


def compare(decoded, still):
    with Image.open(decoded) as a, Image.open(still) as b:
        if a.size != b.size:
            raise ValueError(f"Video and project dimensions differ: {a.size} vs {b.size}")
        ratio = 960 / max(a.size)
        size = tuple(max(1, round(i * ratio)) for i in a.size)
        aa, bb = [im.convert("RGB").resize(size, Image.Resampling.LANCZOS) for im in (a, b)]
        delta = np.abs(np.asarray(aa, dtype=np.int16) - np.asarray(bb, dtype=np.int16)).mean(axis=2)
        # Same 20-pixel blocks and level-38 criterion as the original 960-wide Xiaolin audit.
        # Replicate border pixels at the edge to include partial blocks in either orientation.
        h, w = delta.shape
        grid = np.pad(delta, ((0, -h % 20), (0, -w % 20)), mode="edge")
        worst = float(grid.reshape(grid.shape[0] // 20, 20, grid.shape[1] // 20, 20).mean(axis=(1, 3)).max())
        return round(float(delta.mean()), 3), worst, aa, bb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path, help="Studio project containing timeline.json and the entry page")
    parser.add_argument("video", type=Path, help="Complete Studio MP4, with or without its final audio")
    parser.add_argument("--out", required=True, type=Path, help="New directory for report and flagged comparisons")
    parser.add_argument("--page", default="index.html")
    parser.add_argument("--step", type=int, help="Sample every N frames (defaults to every three seconds)")
    parser.add_argument("--frames", default="", help="Also compare these comma-separated frame indices")
    args = parser.parse_args()
    timeline = json.loads((args.film / "timeline.json").read_text())
    probe = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,nb_frames,avg_frame_rate", "-of", "json", str(args.video)]
    stream = json.loads(subprocess.check_output(probe))["streams"][0]
    fps = float(Fraction(stream["avg_frame_rate"]))
    planned_fps = float(timeline.get("fps", 30))
    count = int(stream["nb_frames"])
    if not math.isclose(fps, planned_fps, abs_tol=.001) or count != math.ceil(timeline["duration"] * planned_fps):
        parser.error(f"Master clock differs from project: {count} frames at {fps} fps")
    step = args.step if args.step is not None else max(1, round(fps * 3))
    if step < 1:
        parser.error("--step must be a positive frame count")
    extra = [int(n) for n in args.frames.split(",") if n.strip()]
    if any(n < 0 or n >= count for n in extra):
        parser.error("--frames contains an index outside the video")
    selected = sorted(set(range(0, count, step)) | {count-1} | set(extra))
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    render = Path(__file__).resolve().with_name("render.mjs")
    command("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", args.video, "-map", "0:v:0",
            "-map", "0:a?", "-f", "null", "-")
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        temp = Path(tmp)
        term = f"not(mod(n,{step}))+eq(n,{count-1})"
        term += "".join(f"+eq(n,{n})" for n in sorted(set(extra)))
        command("ffmpeg", "-nostdin", "-v", "error", "-i", args.video, "-vf", f"select='{term}'",
                "-fps_mode", "passthrough", "-start_number", "0", temp / "decoded_%07d.png")
        for i in range(0, len(selected), 60):
            batch = list(reversed(selected[i:i+60]))
            command("node", render, "--dir", args.film.resolve(), "--page", args.page, "--out", temp.resolve(),
                    "--h", min(stream["width"], stream["height"]), "--still-frames", ",".join(map(str, batch)))
            for offset, n in enumerate(selected[i:i+60], start=i):
                mean, worst, decoded, still = compare(temp / f"decoded_{offset:07d}.png", temp / f"frame_{n}.png")
                flagged = worst > 38
                rows.append({"frame": n, "seconds": round(n/fps, 4), "mean": mean,
                             "block_max": round(worst, 3), "flagged": flagged})
                if flagged:
                    pair = Image.new("RGB", (decoded.width * 2, decoded.height))
                    pair.paste(decoded); pair.paste(still, (decoded.width, 0))
                    pair.save(args.out / f"flagged_{n}.jpg", quality=90)
                (temp / f"frame_{n}.png").unlink()
    flagged = sum(row["flagged"] for row in rows)
    report = {"fps": fps, "frames": count, "width": stream["width"], "height": stream["height"],
              "checked": len(rows), "flagged": flagged, "samples": rows}
    (args.out / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(rows)} sampled frames; flagged {flagged}; {args.out / 'audit.json'}")
    return int(bool(flagged))


if __name__ == "__main__":
    raise SystemExit(main())
