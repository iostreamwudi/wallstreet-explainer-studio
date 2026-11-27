"""Find source material for a Studio director's shot list and keep evidence with the film."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent


def read_plan(path):
    rows = json.loads(path.read_text(encoding="utf-8"))["needs"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("needs must be a nonempty list")
    ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each asset request must be an object")
        key = row.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", key) or key in ids:
            raise ValueError(f"Invalid or duplicate shot asset ID: {key}")
        ids.add(key)
        if row.get("kind") not in ("news", "image", "video"):
            raise ValueError(f"{key}: use news, image or video")
        if not isinstance(row.get("query"), str) or not row["query"].strip():
            raise ValueError(f"{key}: supply the subject and event as query")
        if not isinstance(row.get("shot"), str) or not row["shot"].strip():
            raise ValueError(f"{key}: specify the shot or spoken cue this asset serves")
        fallback = row.get("alternates", [])
        if not isinstance(fallback, list) or any(not isinstance(q, str) or not q.strip() for q in fallback):
            raise ValueError(f"{key}: alternates must be a list of search terms")
        if type(row.get("min_edge", 0)) is not int or row.get("min_edge", 0) < 0:
            raise ValueError(f"{key}: min_edge must be a non-negative pixel count")
        if row.get("layout", "any") not in ("any", "portrait", "landscape"):
            raise ValueError(f"{key}: invalid layout")
        if "publisher_asset" in row and (row["kind"] == "news" or not isinstance(row["publisher_asset"], dict)):
            raise ValueError(f"{key}: publisher_asset describes an image or video from a publisher")
    return rows


def collect(row, root, dest, max_mib):
    out = ["--out", str(dest)]
    if row.get("publisher_asset") and row["kind"] != "news":
        from publisher_asset import fetch_publisher
        provider_exit = fetch_publisher(row, dest, max_mib)
        catalog = dest/"manifest.json"
    elif row["kind"] == "news":
        cmd = [HERE/"find_news.py", row["query"], *out, "--capture"]
        for key in ("url", "wordpress", "rss", "quote"):
            if row.get(key):
                cmd.extend(["--"+key, row[key]])
        catalog = dest/"news.json"
        provider_exit = subprocess.run([sys.executable, *map(str,cmd)]).returncode
    else:
        cmd = [HERE/"find_media.py", "--kind", row["kind"], "--query", row["query"], *out,
               "--download", "1", "--max-mib", str(max_mib)]
        for key, option in (("sources", "--sources"), ("min_edge","--min-edge"), ("layout","--layout")):
            if row.get(key):
                cmd.extend([option, str(row[key])])
        catalog = dest/"manifest.json"
        provider_exit = subprocess.run([sys.executable, *map(str,cmd)]).returncode
    entry = {"id": row["id"], "shot": row["shot"], "kind": row["kind"], "query": row["query"],
             "status": "unresolved", "provider_exit": provider_exit}
    if not catalog.is_file():
        return entry
    entry["catalog"] = catalog.relative_to(root).as_posix()
    detail = json.loads(catalog.read_text(encoding="utf-8"))
    if row["kind"] == "news":
        screenshot = dest/"evidence/source.png"
        evidence = dest/"evidence/source.json"
        if screenshot.is_file() and evidence.is_file() and provider_exit == 0:
            entry.update(file=screenshot.relative_to(root).as_posix(), evidence=evidence.relative_to(root).as_posix(),
                         status="evidence")
    else:
        for candidate in detail.get("candidates", []):
            local = candidate.get("local_path")
            if not local:
                continue
            file = (dest/local).resolve()
            file.relative_to(dest.resolve())
            if file.is_file():
                entry.update(file=file.relative_to(root.resolve()).as_posix(), status="downloaded")
                break
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON object with a needs array")
    parser.add_argument("--out", required=True, type=Path, help="New directory inside film/assets")
    parser.add_argument("--max-mib", default=120, type=int, help="Maximum source file size per media item")
    args = parser.parse_args()
    if args.max_mib <= 0:
        parser.error("--max-mib must be positive")
    try:
        rows = read_plan(args.plan)
        args.out.mkdir(parents=True, exist_ok=False)
    except (KeyError, ValueError, OSError) as error:
        parser.error(str(error))
    ledger = {"needs": rows, "results": []}
    ledger_file = args.out/"sources.json"
    for row in rows:
        attempts = []
        for i, query in enumerate(dict.fromkeys([row["query"], *row.get("alternates", [])])):
            dest = args.out / row["id"]
            if i:
                dest = dest / f"alternative-{i}"
            try:
                request = dict(row, query=query)
                # A failed publisher link can fall back to the asset libraries on a new query.
                if i:
                    request.pop("publisher_asset", None)
                entry = collect(request, args.out, dest, args.max_mib)
            except (ValueError, OSError) as e:
                entry = {"id": row["id"], "shot": row["shot"], "kind": row["kind"], "query": query,
                         "status": "unresolved", "error": str(e)}
            attempts.append({k: v for k, v in entry.items() if k in ("query","status","catalog","error")})
            if entry["status"] != "unresolved":
                break
        entry["attempts"] = attempts
        ledger["results"].append(entry)
        temp = ledger_file.with_suffix(".tmp")
        temp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        temp.replace(ledger_file)
        print(f"{row['id']}: {entry['status']}", flush=True)
    return 2 if any(r["status"] == "unresolved" for r in ledger["results"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
