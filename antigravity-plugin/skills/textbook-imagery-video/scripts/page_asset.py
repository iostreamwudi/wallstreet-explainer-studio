"""Rasterize one licensed PDF page and retain a verifiable evidence record."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--page", type=int, required=True, help="1-based PDF page index")
    parser.add_argument("--source", required=True, help="Original URL or publication identifier")
    parser.add_argument("--credit", required=True, help="Source, author, edition and reuse basis")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--width", type=int, default=2160, help="Longest side in pixels")
    parser.add_argument("--focus", type=float, nargs=4, metavar=("X","Y","W","H"), help="Top-left-origin normalized target rectangle")
    args = parser.parse_args()
    if args.page <= 0 or args.width < 1 or args.out.exists():
        parser.error("Use a positive page index, target size and a new output directory")
    if args.focus:
        x, y, w, h = args.focus
        if not (0 <= x < 1 and 0 <= y < 1 and w > 0 and h > 0 and x + w <= 1 and y + h <= 1):
            parser.error("Focus must be inside the page")
    digest = hashlib.sha256()
    with args.pdf.open("rb") as pdf:
        for block in iter(lambda: pdf.read(1048576), b""):
            digest.update(block)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp) / "page"
        stage.mkdir()
        subprocess.run(["pdftoppm","-f",str(args.page),"-l",str(args.page),"-singlefile","-scale-to",str(args.width),"-png",str(args.pdf.resolve()),str(stage / "page")],check=True)
        image = stage / "page.png"
        if not image.is_file() or image.stat().st_size == 0:
            raise ValueError("Page rasterization did not produce an image")
        data = {"source":args.source,"credit":args.credit,"source_sha256":digest.hexdigest(),"page_1_based":args.page,"raster":"page.png","longest_side_px":args.width,"focus_xywh_normalized":args.focus}
        (stage / "source.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
        stage.rename(args.out)


if __name__ == "__main__":
    main()
