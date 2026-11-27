#!/usr/bin/env python3
"""Prepare and render native Xiaolin projects, or mount an existing native movie."""
import argparse
import json
import os
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import struct
import tempfile

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
SHARED = HERE / "xiaolin_runtime"

def fresh(destination, write):
    destination = destination.resolve()
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"Choose a new destination: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".xiaolin-build-", dir=destination.parent) as temp:
        stage = Path(temp) / "stage"
        stage.mkdir()
        write(stage)
        stage.rename(destination)
    print(destination, flush=True)

def init(args):
    vendor = SKILL / "vendor" / "xiaolin-explainer-packaging" / "templates"
    runtime = args.runtime.resolve()
    modules = runtime / "node_modules"
    for name in ["remotion", "@remotion/renderer", "@remotion/bundler", "@remotion/cli"]:
        version = json.loads((modules / name / "package.json").read_text())["version"]
        if version != "4.0.242":
            raise ValueError(f"{name} {version} in {modules}; this engine uses 4.0.242")
    def create(out):
        shutil.copytree(vendor / "engine", out, dirs_exist_ok=True)
        shutil.copyfile(vendor / "project.example.json", out / "project.json")
        for name in ["clips", "broll", "footage", "photos", "music"]:
            (out / "public" / name).mkdir(exist_ok=True)
        (out / "node_modules").symlink_to(modules, target_is_directory=True)
        shutil.copyfile(SHARED / "package.json", out / "package.json")
        shutil.copyfile(SHARED / "package-lock.json", out / "package-lock.json")
        if os.environ.get("YOUSHE_TTF"):
            shutil.copyfile(os.environ["YOUSHE_TTF"], out / "public/fonts/YouShe.ttf")
    fresh(args.project, create)

def finish(out):
    data = json.loads((out/"manifest.json").read_text())
    count = data["frames"]
    if count < 1 or count != len(list(out.glob("*.png"))):
        raise ValueError("Incomplete native frame sequence")
    for index in range(count):
        with (out / f"{index:06d}.png").open("rb") as frame:
            header = frame.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or len(header) != 24:
            raise ValueError(f"Incomplete PNG at frame {index}")
        if struct.unpack(">II", header[16:]) != (data["width"], data["height"]):
            raise ValueError(f"Unexpected image dimensions at frame {index}")

def render(args):
    project = args.project.resolve(strict=True)
    shots = project / "src/data/shots.json"
    story = json.loads(shots.read_text()) if shots.is_file() else {}
    if not story.get("blocks"):
        raise ValueError("Prepare scenes first: python3 story_core.py timeline.json scenes.py (from native project).")
    if args.start < 0 or (args.end is not None and args.end < args.start):
        raise ValueError("Choose a non-negative, inclusive source frame range")
    for segment in story.get("vsegs", []):
        # Native Main uses 24 fps. Only input clips active during this excerpt are needed.
        if segment["t0"] + segment["dur"] <= args.start/24 or (
            args.end is not None and segment["t0"] > args.end/24
        ):
            continue
        src = segment.get("src")
        if src and "://" not in src and not (project / "public" / src).is_file():
            raise ValueError(f"Missing native timeline media: public/{src}")
    if args.jobs < 1: raise ValueError("--jobs must be positive")
    def create(out):
        with tempfile.TemporaryDirectory(prefix="xiaolin-remotion-") as webpack:
            subprocess.run(["node", str(HERE / "xiaolin_frames.cjs"), str(project), str(out),
                            str(args.start), "end" if args.end is None else str(args.end),
                            str(args.jobs), webpack], check=True)
        finish(out)
    fresh(args.out, create)

def import_video(args):
    source = args.video.resolve(strict=True)
    info = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
                      "-show_entries","stream=width,height,avg_frame_rate,r_frame_rate","-of","json",source]))
    if not info["streams"]: raise ValueError("No video track")
    stream = info["streams"][0]
    rate_text = args.fps or stream.get("avg_frame_rate")
    if rate_text in (None, "0/0", "0/1"):
        rate_text = stream.get("r_frame_rate", "0/1")
    rate = Fraction(rate_text)
    if rate <= 0: raise ValueError("Set a positive --fps")
    def create(out):
        subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-noautorotate","-i",source,
                       "-map","0:v:0","-an","-vf",f"fps={rate}","-threads","2",
                       "-pix_fmt","rgba","-compression_level","3","-start_number","0",out/"%06d.png"],check=True)
        manifest = dict(version=1,fps=float(rate),frames=len(list(out.glob("*.png"))),
                        width=stream["width"],height=stream["height"],firstSourceFrame=0)
        (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        finish(out)
    fresh(args.out, create)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("init",help="Create a native project using the shared Remotion dependencies")
    create.add_argument("project",type=Path)
    create.add_argument("--runtime",type=Path,default=SHARED,help="Optional directory containing node_modules")
    create.set_defaults(run=init)
    native = commands.add_parser("render",help="Render the native Main composition to lossless source frames")
    native.add_argument("project",type=Path)
    native.add_argument("out",type=Path,help="New directory in the film's assets")
    native.add_argument("--start",type=int,default=0,help="First native frame, inclusive")
    native.add_argument("--end",type=int,help="Last native frame, inclusive (default: last frame)")
    native.add_argument("--jobs",type=int,default=2)
    native.set_defaults(run=render)
    video = commands.add_parser("import",help="Convert an existing movie to a seekable plate; preserves alpha when available")
    video.add_argument("video",type=Path)
    video.add_argument("out",type=Path,help="New directory in the film's assets")
    video.add_argument("--fps",help="Optional frame rate, e.g. 24 or 30000/1001 (default: source average)")
    video.set_defaults(run=import_video)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"xiaolin_plate: {error}\n")

if __name__ == "__main__":
    main()
