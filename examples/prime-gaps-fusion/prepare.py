"""Rebuild the worked fusion example from its exact native storyboards and recorded source."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
BASE = HERE.parent / 'prime-gaps-studio'
BRIDGE = STUDIO/'scripts/xiaolin_plate.py'

def run(*args, cwd=None):
    subprocess.run([str(a) for a in args],cwd=cwd,check=True)

def build(destination):
    if destination.exists() or destination.is_symlink():
        raise SystemExit(f'Choose a new film directory: {destination}')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.prime-fusion-',dir=destination.parent) as temp:
        tmp = Path(temp)
        film = tmp/'film'
        film.mkdir()
        if not (BASE / 'source.png').is_file():
            raise SystemExit("This example needs the original page capture. See THIRD_PARTY.md, Sample inputs.")
        for name in ('reactions.js','art.js','studio-accents.js','timeline.json','cues.json',
                     'source.json','source.png'):
            shutil.copy2(BASE/name,film/name)
        for name in ('fusion.js','index.html'):
            shutil.copy2(HERE/name,film/name)
        (film/'fonts').symlink_to(STUDIO/'fonts',target_is_directory=True)
        shutil.copy2(STUDIO/'kit/xiaolin.js',film/'xiaolin.js')
        shutil.copy2(STUDIO/'scripts/film_base.js',film/'film_base.js')
        for name in ('gaps','table','difference'):
            project = tmp/name
            run(sys.executable,BRIDGE,'init',project)
            if name == 'table':
                run(sys.executable,HERE/'evidence.py',BASE,project)
            else:
                for src in ('scenes.py','timeline.json','project.json'):
                    shutil.copy2(HERE/name/src,project/src)
                run(sys.executable,'story_core.py','timeline.json','scenes.py',cwd=project)
            run(sys.executable,BRIDGE,'render',project,film/'assets/xiaolin'/name,'--jobs','2')
        narration = BASE / 'narration.m4a'
        if narration.is_file():
            shutil.copy2(narration, film / narration.name)
        film.rename(destination)
    print(destination)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('film',type=Path)
    build(parser.parse_args().film.absolute())
