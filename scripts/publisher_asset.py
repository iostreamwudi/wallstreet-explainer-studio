"""Ingest a publisher's own download after the editor checks the item credit and applicable terms."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit

from find_media import credits, verify


def fetch_publisher(row, directory, max_mib):
    source = row["publisher_asset"]
    required = ("page_url", "download_url", "credit", "rights_url", "usage", "title")
    for key in required:
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError(f"publisher_asset requires {key}")
    for key in ("page_url", "download_url", "rights_url"):
        url = urlsplit(source[key])
        if url.scheme not in ("http", "https") or not url.hostname or url.username or url.password:
            raise ValueError(f"Expected a public publisher URL in {key}")
    candidate = {"provider": urlsplit(source["page_url"]).hostname, "kind":row["kind"], "title":source["title"],
                 "page_url":source["page_url"], "download_url":source["download_url"], "creator":source["credit"],
                 "rights_status":"editor_checked_for_stated_use", "license":source["usage"],
                 "license_url":source["rights_url"], "rights_evidence":{"attribution":source["credit"]}}
    directory.mkdir(parents=True, exist_ok=False)
    media = directory/"media"
    media.mkdir()
    max_bytes = max_mib * 1024**2
    try:
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            part = Path(tmp)/"source"
            subprocess.run(["curl","--disable","--fail","--location","--silent","--show-error","--globoff",
                            "--proto","=http,https","--proto-redir","=https","--connect-timeout","15",
                            "--max-time","120","--max-filesize",str(max_bytes),"--output",str(part),
                            "--",source["download_url"]], check=True)
            if not 0 < part.stat().st_size <= max_bytes:
                raise ValueError("Source download outside the requested size budget")
            ext, technical = verify(part, row["kind"])
            dimensions = technical["width"], technical["height"]
            if min(dimensions) < row.get("min_edge", 0):
                raise ValueError("Source dimensions below the requested minimum")
            if row.get("layout") == "landscape" and dimensions[0] <= dimensions[1]:
                raise ValueError("Requested a landscape source")
            if row.get("layout") == "portrait" and dimensions[1] <= dimensions[0]:
                raise ValueError("Requested a portrait source")
            with part.open("rb") as inp:
                h = hashlib.sha256()
                for layer in iter(lambda: inp.read(1024*1024), b""):
                    h.update(layer)
            dest = media/("publisher-"+h.hexdigest()[:16]+"."+ext)
            part.rename(dest)
            candidate.update(technical=technical, sha256=h.hexdigest(), bytes=dest.stat().st_size,
                             local_path=dest.relative_to(directory).as_posix())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        candidate["download_errors"] = [str(error)]
    downloaded = int("local_path" in candidate)
    record = {"version":1, "searched_at":datetime.now(timezone.utc).isoformat(), "query":row["query"],
              "kind":row["kind"], "sources":[candidate["provider"]], "status":"ok" if downloaded else "partial",
              "downloaded":downloaded, "requested_downloads":1, "candidates":[candidate]}
    (directory/"credits.md").write_text(credits([candidate]), encoding="utf-8")
    (directory/"manifest.json").write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return 0 if downloaded else 2
