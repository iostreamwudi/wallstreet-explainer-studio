"""Search a user-installed, official FredTalk component catalog."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=os.environ.get("FREDTALK_ROOT"), help="FredTalk repository root")
    parser.add_argument("--query", required=True)
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if not args.root:
        parser.error("Supply --root or set FREDTALK_ROOT")
    root = args.root.resolve()
    entry = root / "scripts/catalog.py"
    if not ((root / "library/catalog.json").is_file() and entry.is_file()) or entry == Path(__file__).resolve():
        parser.error("Choose the official FredTalk repository with its full catalog and skill scripts")
    if args.limit < 1:
        parser.error("--limit must be positive")
    result = subprocess.run([sys.executable,str(entry),"--query",args.query,"--access","public","--limit",str(args.limit)],cwd=root)
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
