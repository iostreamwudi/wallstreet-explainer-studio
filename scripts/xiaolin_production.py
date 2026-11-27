#!/usr/bin/env python3
"""Start a mixed Studio production or export a native storyboard's isolated sound effects."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

STUDIO = Path(__file__).resolve().parents[1]
NATIVE = STUDIO / "vendor" / "xiaolin-explainer-packaging"
SOUNDS = {"whoosh", "swish", "whip", "glitch", "shimmer", "ding", "pop", "kaching", "buzz", "marker", "typing"}

FACTS = """# 事实、原文和素材

每项填写上屏写法及其证据，镜头用编号引用。核对后填写“已核对”；只有线索先留在最后一节。

| 事实 ID | 上屏数值或说法 | 单位、日期范围、统计口径 | 来源、原始链接和页码／表号 | 发布日／查阅日 | 一手、转述或推算（含算式） | 核对状态 |
|---|---|---|---|---|---|---|

| 引文 ID | 可核对的逐字原文 | 标亮的短语 | 作者、原始 URL 或文件页码 | 发布日和版本 | 截图文件与坐标文件 |
|---|---|---|---|---|---|

| 素材 ID | 来源页、署名或制作者 | 逐件许可及许可链接 | 本地文件／清单条目 | 实拍、原始页面或示意 | 视频入出点、裁切和改编记录 | 上屏或片尾署名 |
|---|---|---|---|---|---|---|

## 待核实
"""

DIRECTOR = """# 分镜与画法

本片画幅、主持人、主题、品牌和 AI 角标按本次需求填写。说明本期道具的画风、原型和其他状态。为满屏、竖窗、圆窗和无人构图分别留好字幕与证据位置。

| 镜／句 ID | 口播词与全片时间 | 观众应看到的关系 | 构图、素材 ID 与原文目标 | 主动作 + 跟词反应 | 机位与画中画 | 前镜承接、可读停留 | 需核查的帧与声音 |
|---|---|---|---|---|---|---|---|

按镜头写明引擎、选择原因和预期改进。渲染后补上工具版本、实际媒体路径、接入主片的首尾帧与验证结果。全片统一的制作步骤可合并登记。

## 审片记录

| 轮次 | 镜／帧 | 观察到的问题或通过理由 | 改动和复查帧 |
|---|---|---|---|

## 交付

归档最终使用的原文版本、分镜、音轨和时间线、必要素材与许可、重建命令、最终媒体参数和解码对照结果。
"""


def init(args):
    if not args.film.is_dir():
        raise ValueError("First create the film with new_film.mjs, then run init on that directory")
    for name, content in (("facts.md", FACTS), ("director.md", DIRECTOR)):
        target = args.film / name
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=args.film) as draft:
            draft.write(content)
            draft.flush()
            try:
                os.link(draft.name, target)
                print("created", target)
            except FileExistsError:
                if not target.is_file():
                    raise ValueError(f"Expected a production document at {target}")
                print("kept", target)


def sfx(args):
    output = args.output.absolute()
    if output.exists() or output.is_symlink():
        raise ValueError(f"Choose a new sound directory: {output}")
    total = float(json.loads((args.project / "src/data/shots.json").read_text())["total"])
    length = total - args.start if args.duration is None else args.duration
    if not all(math.isfinite(v) for v in (total, length, args.start, args.at, args.peak)):
        raise ValueError("Timing and peak must be finite")
    if args.start < 0 or length <= 0 or args.start + length > total + .000001 or args.at < 0 or args.peak > 0:
        raise ValueError("Choose an excerpt within the native project, a non-negative film time and peak <= 0 dBFS")
    events = []
    for row in json.loads((args.project / "sfx.json").read_text()):
        t, name = row[:2]
        if not isinstance(t, (float, int)) or not math.isfinite(t) or name not in SOUNDS:
            raise ValueError(f"Invalid native SFX event {row!r}")
        if args.start <= t < args.start + length:
            events.append([t - args.start + 1, name])
    if not events:
        raise ValueError("The selected range contains no native SFX cues")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp)
        deliver = staging / "result"
        deliver.mkdir()
        # Only a silent card and the selected cues reach the upstream mixer. A lead-in
        # preserves its anticipatory whooshes at the beginning of an excerpt.
        shutil.copyfile(NATIVE / "templates/engine/story_core.py", staging / "story_core.py")
        (staging / "timeline.json").write_text(json.dumps([{"id": "SHOT", "kind": "card", "dur": length + 1}]))
        (staging / "sfx.json").write_text(json.dumps(events))
        raw = staging / "raw.wav"
        process = subprocess.run([sys.executable, NATIVE / "scripts/mix_audio.py", "timeline.json", raw],
                                 cwd=staging, capture_output=True, text=True)
        if process.returncode or not raw.is_file():
            raise ValueError(f"Native effects mixer failed:\n{process.stderr[-1600:]}")
        wav = deliver / "effects.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-ss", "1", "-i", raw,
                        "-t", str(length), "-c:a", "pcm_s24le", wav], check=True)
        stream = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
                            "-show_entries", "stream=sample_rate,channels,duration_ts", "-of", "json", wav]))["streams"][0]
        if (stream["sample_rate"], stream["channels"]) != ("48000", 2) or abs(int(stream["duration_ts"]) - round(length * 48000)) > 1:
            raise ValueError("The rendered effects stem has the wrong sample count or format")
        event = {"file": f"{output.name}/effects.wav", "t": args.at, "peak": args.peak}
        (deliver / "studio-event.json").write_text(json.dumps(event, ensure_ascii=False, indent=2) + "\n")
        deliver.rename(output)
    print(f"{len(events)} cues; {length:.3f} s; {output / 'effects.wav'}")
    print(f"Append {output / 'studio-event.json'} to the Studio sfx.json events array. Place its folder under the configured SFX directory.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("init", help="Add unfilled facts and director sheets without replacing existing documents")
    setup.add_argument("film", type=Path)
    setup.set_defaults(run=init)
    sound = commands.add_parser("sfx", help="Render selected native SFX cues as one Studio sound stem")
    sound.add_argument("project", type=Path, help="Native project after running story_core.py")
    sound.add_argument("output", type=Path, help="New folder under the film's configured SFX directory")
    sound.add_argument("--start", type=float, default=0, help="Start seconds in the native timeline")
    sound.add_argument("--duration", type=float, help="Excerpt length in seconds, defaults to the rest of the project")
    sound.add_argument("--at", type=float, default=0, help="Start seconds in the final Studio timeline")
    sound.add_argument("--peak", type=float, default=-22, help="Requested stem peak in the Studio mix, dBFS")
    sound.set_defaults(run=sfx)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as err:
        parser.exit(1, f"xiaolin_production: {err}\n")


if __name__ == "__main__":
    main()
