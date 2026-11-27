"""Render a native HyperFrames composition and verify the encoded plate's clock."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from xiaolin_plate import fresh


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run_logged(command, log):
    with log.open("w", encoding="utf-8") as output:
        result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise ValueError(f"{Path(command[0]).name} exited {result.returncode}:\n"
                         + log.read_text(errors="replace")[-6000:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Directory containing the native index.html")
    parser.add_argument("--out", type=Path, required=True, help="New output directory outside the composition")
    parser.add_argument("--fps", required=True, help="Master frame rate, e.g. 30 or 24000/1001")
    parser.add_argument("--frames", type=int, help="Expected number of native frames")
    parser.add_argument("--size", help="Expected native WIDTHxHEIGHT")
    parser.add_argument("--cli", default="hyperframes", help="Installed native HyperFrames command")
    args = parser.parse_args()
    project = args.project.resolve()
    entry = project / "index.html"
    engine = shutil.which(args.cli)
    if not entry.is_file() or not engine:
        parser.error("Provide a native composition directory and an installed HyperFrames CLI")
    if args.out.is_symlink() or args.out.resolve().is_relative_to(project):
        parser.error("Choose a fresh output directory outside the composition")
    try:
        rate = Fraction(args.fps)
    except (ValueError, ZeroDivisionError):
        parser.error("Invalid frame rate")
    if rate <= 0 or (args.frames is not None and args.frames < 1):
        parser.error("A positive rate and frame count are required")

    def render(out):
        version = subprocess.check_output([engine, "--version"], text=True).strip()
        run_logged([engine, "lint", str(project)], out / "lint.log")
        options = ["--fps", str(rate), "--quality", "delivery", "--strict", "--no-best-effort"]
        media = out / "plate.mp4"
        run_logged([engine, "render", str(project), *options, "-o", str(media)], out / "render.log")
        result = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
            "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames",
            "-of", "json", str(media)
        ], text=True)
        stream = json.loads(result)["streams"][0]
        frames = int(stream["nb_read_frames"])
        size = f"{stream['width']}x{stream['height']}"
        if Fraction(stream["avg_frame_rate"]) != rate or frames < 1:
            raise ValueError(f"Native plate has an unexpected clock: {stream}")
        if args.frames is not None and frames != args.frames:
            raise ValueError(f"Native plate has {frames} frames; expected {args.frames}")
        if args.size and size != args.size:
            raise ValueError(f"Native plate is {size}; expected {args.size}")
        receipt = dict(engine="HyperFrames", version=version, cli=str(Path(engine).absolute()),
                       project=str(project), entry_sha256=file_digest(entry),
                       options=options, fps=str(rate), frames=frames, size=size, file=media.name,
                       plate_sha256=file_digest(media))
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    try:
        fresh(args.out, render)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
