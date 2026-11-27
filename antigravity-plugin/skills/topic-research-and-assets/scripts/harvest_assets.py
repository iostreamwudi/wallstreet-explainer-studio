#!/usr/bin/env python3
"""Collect candidate sources, image contacts, extracts and provenance for editorial review.
License strings from search providers are leads; verify reuse with the rights holder.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFilter, ImageStat

try:
    from ddgs import DDGS
except ImportError:
    DDGS = None

UA = "WallstreetExplainerStudio/3.0 (source-led video research)"
BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# Strict watermarked stock photo domain blacklist (NEVER enters final video!)
WATERMARK_DOMAINS = (
    "shutterstock.com", "gettyimages.", "alamy.com", "istockphoto.com",
    "123rf.com", "dreamstime.com", "depositphotos.com", "vecteezy.com",
    "vcg.com", "veer.com", "quanjing.com", "hellorf.com", "58pic.com",
    "nipic.com", "tuchong.com", "bigstockphoto.com", "stock.adobe.com",
    "canstockphoto.com", "pond5.com", "agefotostock.com", "superstock.com",
    "corbisimages.com", "fotolia.com", "plus.unsplash.com", "watermark",
)


def is_watermarked_url(url: str) -> bool:
    u = (url or "").lower()
    return any(bad in u for bad in WATERMARK_DOMAINS)


def find_ytdlp():
    for cand in [
        str(Path(sys.executable).parent / "yt-dlp"),
        os.environ.get("YT_DLP_BIN", ""),
        shutil.which("yt-dlp") or "",
    ]:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def find_chrome():
    for cand in [
        os.environ.get("CHROME_BIN", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
    ]:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def safe_name(s: str, max_len: int = 48) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", s).strip("_")
    return (s[:max_len] or "asset")


def strip_html(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def probe_media(path: Path) -> dict:
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
                "-of", "json", str(path),
            ],
            capture_output=True, text=True, timeout=15,
        )
        if r.returncode == 0:
            data = json.loads(r.stdout)
            vs = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
            aud = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
            fmt = data.get("format", {})
            w = vs[0].get("width") if vs else 0
            h = vs[0].get("height") if vs else 0
            long_edge = max(w or 0, h or 0)
            grade = "4K" if long_edge >= 3800 else ("1080p" if long_edge >= 1000 else ("720p" if long_edge >= 700 else "LOW-RES"))
            return {
                "width": w, "height": h, "grade": grade,
                "codec": vs[0].get("codec_name") if vs else None,
                "fps": vs[0].get("r_frame_rate") if vs else None,
                "has_audio": bool(aud),
                "duration": round(float(fmt.get("duration") or 0), 2),
                "size_mb": round(int(fmt.get("size") or 0) / (1024 * 1024), 2),
            }
    except Exception:
        pass
    return {}


def score_image_candidate(w: int, h: int, title: str, mime: str, aspect: str = "vertical") -> float:
    """Aspect-aware HQ image scoring (vertical-friendly by default for 9:16!)."""
    if min(w, h) < 600 or max(w, h) < 900:
        return 0.0
    if "svg" in (mime or "").lower() or "gif" in (mime or "").lower():
        return 0.0
    if any(bad in (title or "").lower() for bad in ["icon", "logo_small", "stub", "badge", "flag_of", "watermark"]):
        return 10.0

    score = 40.0
    px = w * h
    if px >= 1920 * 1080:
        score += 32.0
    elif px >= 1280 * 720:
        score += 24.0
    else:
        score += 14.0

    ratio = w / max(1, h)
    if aspect == "vertical":
        # Portrait/vertical & square portraits get top score; high-res landscape still strong for top-half frames!
        if 0.50 <= ratio <= 1.15:
            score += 26.0
        elif 1.15 < ratio <= 2.10:
            score += 20.0
        else:
            score += 5.0
    elif aspect == "landscape":
        if 1.30 <= ratio <= 2.10:
            score += 26.0
        elif 0.85 <= ratio < 1.30:
            score += 15.0
        else:
            score += 6.0
    else:
        score += 22.0 if 0.50 <= ratio <= 2.20 else 6.0
    return round(min(100.0, score), 1)


def measure_sharpness(path: Path) -> float:
    """Measure edge-energy sharpness via PIL FIND_EDGES stddev (rejects blurry images)."""
    try:
        im = Image.open(path).convert("L")
        im.thumbnail((640, 640))
        edges = im.filter(ImageFilter.FIND_EDGES)
        return round(ImageStat.Stat(edges).stddev[0], 1)
    except Exception:
        return 0.0


def search_pexels_videos(query: str, limit: int = 6, aspect: str = "vertical") -> list[dict]:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return []
    out = []
    orient = "portrait" if aspect == "vertical" else ("landscape" if aspect == "landscape" else "")
    params = {"query": query, "per_page": limit}
    if orient:
        params["orientation"] = orient
    try:
        r = requests.get(
            "https://api.pexels.com/videos/search",
            params=params,
            headers={"Authorization": key, "User-Agent": UA},
            timeout=12,
        )
        if r.status_code != 200:
            return []
        for v in r.json().get("videos", []):
            files = sorted(v.get("video_files", []), key=lambda f: int(f.get("width") or 0) * int(f.get("height") or 0), reverse=True)
            best = next((f for f in files if max(int(f.get("width") or 0), int(f.get("height") or 0)) >= 1280), files[0] if files else None)
            if not best:
                continue
            out.append({
                "source": "Pexels video",
                "kind": "video",
                "quality_tier": "Pexels video candidate",
                "id": str(v.get("id")),
                "title": f"Pexels HD B-roll #{v.get('id')} ({best.get('width')}x{best.get('height')}, {v.get('duration')}s)",
                "resolution": f"{best.get('width')}x{best.get('height')}",
                "duration_sec": int(v.get("duration") or 0),
                "download_url": best.get("link", ""),
                "page_url": v.get("url", ""),
                "license": "Pexels License; check source and restrictions",
            })
    except Exception:
        pass
    return out


def search_pexels_photos(query: str, limit: int = 8, aspect: str = "vertical") -> list[dict]:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return []
    out = []
    params = {"query": query, "per_page": limit}
    if aspect in ("vertical", "landscape"):
        params["orientation"] = "portrait" if aspect == "vertical" else "landscape"
    try:
        r = requests.get(
            "https://api.pexels.com/v1/search",
            params=params,
            headers={"Authorization": key, "User-Agent": UA},
            timeout=12,
        )
        if r.status_code != 200:
            return []
        for p in r.json().get("photos", []):
            w, h = int(p.get("width") or 0), int(p.get("height") or 0)
            src = p.get("src") or {}
            url = src.get("large2x") or src.get("original") or ""
            if not url:
                continue
            title = p.get("alt") or f"pexels_{p.get('id')}"
            qscore = score_image_candidate(w, h, title, "image/jpeg", aspect)
            if qscore < 50.0:
                continue
            out.append({
                "source": "Pexels Photo",
                "kind": "image",
                "quality_score": qscore,
                "quality_tier": "Pexels candidate; check original terms",
                "title": title[:80],
                "url": url,
                "orig_url": src.get("original") or url,
                "page_url": p.get("url", ""),
                "width": w, "height": h, "mime": "image/jpeg",
                "license": "Pexels License; check source and restrictions",
                "credit": p.get("photographer", "Pexels"),
                "description": title[:160],
            })
    except Exception:
        pass
    return out


def search_wikimedia(query: str, kind: str = "image", limit: int = 10, aspect: str = "vertical") -> list[dict]:
    filetype = "bitmap" if kind == "image" else "video"
    api = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:{filetype}", "gsrlimit": min(30, limit * 3),
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920,
    }
    out = []
    try:
        r = requests.get(api, params=params, headers={"User-Agent": UA}, timeout=15)
        pages = (r.json().get("query") or {}).get("pages") or {}
        for _, p in pages.items():
            ii = (p.get("imageinfo") or [{}])[0]
            w = int(ii.get("width") or 0)
            h = int(ii.get("height") or 0)
            mime = ii.get("mime", "")
            url = (ii.get("thumburl") or ii.get("url") or "").split("?")[0]
            title = p.get("title", "").replace("File:", "")
            if not url or is_watermarked_url(url):
                continue
            qscore = 75.0
            if kind == "image":
                qscore = score_image_candidate(w, h, title, mime, aspect)
                if qscore < 50.0:
                    continue
            meta = ii.get("extmetadata") or {}
            lic = strip_html((meta.get("LicenseShortName") or {}).get("value", "Check license"))
            artist = strip_html((meta.get("Artist") or {}).get("value", "Wikimedia Commons"))
            desc = strip_html((meta.get("ImageDescription") or {}).get("value", ""))[:180]
            out.append({
                "source": "Wikimedia Commons",
                "kind": kind,
                "quality_score": qscore,
                "quality_tier": "A+ (开源高清原件)" if qscore >= 82 else "A (高清可用)",
                "title": title,
                "url": url,
                "orig_url": (ii.get("url") or "").split("?")[0],
                "page_url": ii.get("descriptionurl", ""),
                "width": w, "height": h, "mime": mime,
                "license": lic, "credit": artist[:120], "description": desc,
            })
    except Exception:
        pass
    out.sort(key=lambda x: (x["quality_score"], x["width"] * x["height"]), reverse=True)
    return out[:limit]


def search_web_hq_images(query: str, limit: int = 12, aspect: str = "vertical") -> list[dict]:
    """Multi-web HQ editorial/portrait/news photo search via DDGS (watermark-blacklisted!)."""
    if DDGS is None:
        return []
    out = []
    seen = set()
    try:
        with DDGS() as ddgs:
            for r in ddgs.images(query, max_results=limit * 3):
                url = r.get("image") or ""
                src_page = r.get("url") or ""
                if not url or url in seen or is_watermarked_url(url) or is_watermarked_url(src_page):
                    continue
                w = int(r.get("width") or 0)
                h = int(r.get("height") or 0)
                title = (r.get("title") or query)[:90]
                qscore = score_image_candidate(w, h, title, "image/jpeg", aspect)
                if qscore < 54.0:
                    continue
                seen.add(url)
                dom = urlparse(src_page or url).netloc
                out.append({
                    "source": f"Web News/Press ({dom})",
                    "kind": "image",
                    "quality_score": round(qscore - 2.0, 1),  # Slightly prefer CC/PD on ties
                    "quality_tier": "A (新闻/实拍合理引用)",
                    "title": title,
                    "url": url,
                    "orig_url": url,
                    "page_url": src_page or url,
                    "width": w, "height": h, "mime": "image/jpeg",
                    "license": f"Unverified; check reuse rights at {dom}",
                    "credit": dom,
                    "description": title[:160],
                })
    except Exception:
        pass
    out.sort(key=lambda x: (x["quality_score"], x["width"] * x["height"]), reverse=True)
    return out[:limit]


def search_archive_videos(query: str, limit: int = 5) -> list[dict]:
    url = "https://archive.org/advancedsearch.php"
    params = {
        "q": f"({query}) AND mediatype:movies AND format:(MPEG4 OR h.264)",
        "fl[]": ["identifier", "title", "description", "creator", "date", "licenseurl", "downloads"],
        "sort[]": "downloads desc", "rows": limit, "page": 1, "output": "json",
    }
    out = []
    try:
        r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=15)
        for d in (r.json().get("response") or {}).get("docs") or []:
            ident = d.get("identifier")
            if not ident:
                continue
            desc = d.get("description")
            if isinstance(desc, list):
                desc = " ".join(str(x) for x in desc)
            out.append({
                "source": "Internet Archive (MP4 Archive)",
                "kind": "video",
                "quality_tier": "Internet Archive candidate",
                "id": ident,
                "title": str(d.get("title") or ident),
                "creator": str(d.get("creator") or "Internet Archive"),
                "date": str(d.get("date") or "")[:10],
                "downloads": int(d.get("downloads") or 0),
                "license": str(d.get("licenseurl") or "Verify archive.org page rights"),
                "page_url": f"https://archive.org/details/{ident}",
                "description": strip_html(str(desc or ""))[:200],
            })
    except Exception:
        pass
    return out


def search_nasa_videos(query: str, limit: int = 4) -> list[dict]:
    out = []
    try:
        r = requests.get(
            "https://images-api.nasa.gov/search",
            params={"q": query, "media_type": "video", "page_size": limit},
            headers={"User-Agent": UA}, timeout=12,
        )
        for item in (r.json().get("collection") or {}).get("items", [])[:limit]:
            d = (item.get("data") or [{}])[0]
            nid = d.get("nasa_id")
            if not nid:
                continue
            out.append({
                "source": "NASA Media Library",
                "kind": "video",
                "quality_tier": "NASA video candidate",
                "id": nid,
                "title": d.get("title", nid),
                "date": (d.get("date_created") or "")[:10],
                "license": "Verify individual NASA credit and NASA Media Guidelines",
                "page_url": f"https://images.nasa.gov/details/{quote(nid, safe='')}",
                "description": strip_html(d.get("description", ""))[:200],
            })
    except Exception:
        pass
    return out


def search_youtube_hq_footage(query: str, limit: int = 8) -> list[dict]:
    ytdlp = find_ytdlp()
    if not ytdlp:
        return []
    out = []
    seen = set()
    q_clean = f"{query} (official OR documentary OR footage OR keynote OR interview OR 4K)"
    try:
        proc = subprocess.run(
            [
                ytdlp, f"ytsearch{limit + 4}:{q_clean}", "--flat-playlist",
                "--dump-json", "--no-warnings", "--socket-timeout", "12", "--ignore-errors",
            ],
            capture_output=True, text=True, timeout=45,
        )
        for ln in proc.stdout.splitlines():
            if not ln.startswith("{"):
                continue
            try:
                d = json.loads(ln)
            except Exception:
                continue
            vid = d.get("id", "")
            dur = int(d.get("duration") or 0)
            if not vid or vid in seen or (0 < dur < 15):
                continue
            seen.add(vid)
            out.append({
                "source": "YouTube (一手官方/发布会/纪录片实拍候选)",
                "kind": "video",
                "quality_tier": "A (按精准区间裁切 1080p)",
                "id": vid, "title": d.get("title", ""), "creator": d.get("channel") or d.get("uploader") or "",
                "duration_sec": dur, "views": int(d.get("view_count") or 0),
                "license": "Verify original channel and reuse rights",
                "page_url": d.get("url") if str(d.get("url", "")).startswith("http") else f"https://www.youtube.com/watch?v={vid}",
            })
    except Exception:
        pass
    out.sort(key=lambda x: x["views"], reverse=True)
    return out[:limit]


def extract_fact_sentences(body: str, max_facts: int = 12) -> list[str]:
    sents = re.split(r"(?<=[。！？.!?])\s+|\n+", body)
    facts = []
    for s in sents:
        s = s.strip()
        if not (25 <= len(s) <= 260):
            continue
        if re.search(r"(18\d\d|19\d\d|20\d\d|\$[\d,.]+|\d+(\.\d+)?[%亿万千百]|million|billion|trillion)", s, re.I):
            facts.append(s)
        if len(facts) >= max_facts:
            break
    return facts


def fetch_wikipedia_texts(zh_q: str, en_q: str, text_dir: Path) -> list[dict]:
    saved = []
    for lang, q in [("zh", zh_q), ("en", en_q)]:
        if not q:
            continue
        try:
            api = f"https://{lang}.wikipedia.org/w/api.php"
            sr = requests.get(
                api, params={"action": "query", "list": "search", "srsearch": q, "srlimit": 2, "format": "json"},
                headers={"User-Agent": UA}, timeout=10,
            ).json()
            for h in ((sr.get("query") or {}).get("search") or [])[:1]:
                title = h["title"]
                ex = requests.get(
                    api,
                    params={"action": "query", "prop": "extracts|info", "explaintext": 1, "inprop": "url", "titles": title, "format": "json"},
                    headers={"User-Agent": UA}, timeout=10,
                ).json()
                for _, p in ((ex.get("query") or {}).get("pages") or {}).items():
                    body = (p.get("extract") or "").strip()
                    if len(body) < 400:
                        continue
                    fname = f"wiki_{lang}_{safe_name(title)}.md"
                    fpath = text_dir / fname
                    url = p.get("fullurl") or f"https://{lang}.wikipedia.org/wiki/{quote(title)}"
                    fpath.write_text(
                        f"# {title} ({lang.upper()} Wikipedia)\n\n- **Source URL**: {url}\n- **Fetched**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n{body[:20000]}\n",
                        encoding="utf-8",
                    )
                    saved.append({
                        "title": f"[权威百科-{lang.upper()}] {title}",
                        "url": url, "quality_tier": "A+ (一手权威基准)",
                        "snippet": body[:260].replace("\n", " "),
                        "local_md": str(fpath), "word_count": len(body),
                        "facts": extract_fact_sentences(body, 10),
                    })
        except Exception:
            continue
    return saved


def search_and_fetch_texts(query: str, en_query: str, out_dir: Path, limit: int = 12, fetch_top: int = 6) -> list[dict]:
    text_dir = out_dir / "texts"
    text_dir.mkdir(parents=True, exist_ok=True)
    items = fetch_wikipedia_texts(query, en_query, text_dir)
    seen = {x["url"] for x in items}

    bad_domains = ("baike.baidu.com", "pinterest.", "tiktok.", "instagram.", "facebook.")
    if DDGS is not None:
        try:
            with DDGS() as ddgs:
                qs = [query, f"{query} 深度 OR 财报 OR 官方 OR 报道"]
                if en_query and en_query != query:
                    qs.append(f"{en_query} report OR filing OR news OR Reuters OR Bloomberg")
                for q in qs:
                    for r in ddgs.text(q, max_results=limit // 2 + 2):
                        u = r.get("href") or r.get("url") or ""
                        if not u or u in seen or any(bd in u.lower() for bd in bad_domains):
                            continue
                        seen.add(u)
                        items.append({
                            "title": r.get("title", ""), "url": u, "quality_tier": "待抓全文核验",
                            "snippet": (r.get("body") or "")[:340], "local_md": None, "word_count": 0, "facts": [],
                        })
        except Exception:
            pass

    fetched_count = 0
    for idx, it in enumerate(items):
        if it.get("local_md") or fetched_count >= fetch_top:
            continue
        try:
            resp = requests.get(it["url"], headers={"User-Agent": BROWSER_UA}, timeout=10)
            if resp.status_code != 200 or "text/html" not in (resp.headers.get("Content-Type") or ""):
                continue
            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "lxml")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
                tag.decompose()
            paras = [re.sub(r"\s+", " ", p.get_text(" ", strip=True)) for p in soup.find_all(["h1", "h2", "h3", "p", "blockquote"])]
            paras = [p for p in paras if len(p) >= 28]
            body = "\n\n".join(paras[:75])
            if len(body) < 450:
                continue
            fname = f"{idx + 1:02d}_{safe_name(it['title'])}.md"
            fpath = text_dir / fname
            fpath.write_text(
                f"# {it['title']}\n\n- **Source URL**: {it['url']}\n- **Fetched**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n{body}\n",
                encoding="utf-8",
            )
            it["local_md"] = str(fpath)
            it["word_count"] = len(body)
            it["quality_tier"] = "A (完整一手长文)"
            it["facts"] = extract_fact_sentences(body, 8)
            fetched_count += 1
        except Exception:
            continue

    fact_lines = [f"# 原始文字与数字摘录（待核对）：{query}", ""]
    for it in items:
        if it.get("facts"):
            fact_lines.append(f"## {it['title']}")
            fact_lines.append(f"- 来源：{it['url']}")
            for f in it["facts"]:
                fact_lines.append(f"- {f}")
            fact_lines.append("")
    (out_dir / "verified_facts_extract.md").write_text("\n".join(fact_lines), encoding="utf-8")
    return items


def download_and_grade_images(
    images: list[dict], out_dir: Path, count: int = 12, min_sharpness: float = 9.0
) -> tuple[list[dict], str | None, int]:
    """Download HQ images, verify real resolution + reject blurry images below min_sharpness, build contact sheet."""
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    downloaded = []
    rejected_blurry = 0
    for it in images:
        if len(downloaded) >= count:
            break
        if is_watermarked_url(it.get("url", "")):
            continue
        ext = Path(it["url"].split("?")[0]).suffix.lower()
        if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
            ext = ".jpg"
        dest = img_dir / f"hq_{len(downloaded)+1:02d}_{safe_name(it['title'])}{ext}"
        try:
            r = requests.get(it["url"], headers={"User-Agent": BROWSER_UA}, timeout=18, stream=True)
            if r.status_code != 200 or "image" not in (r.headers.get("Content-Type") or "image"):
                continue
            with open(dest, "wb") as f:
                for ch in r.iter_content(65536):
                    f.write(ch)
            if dest.stat().st_size < 25_000:
                dest.unlink(missing_ok=True)
                continue
            with Image.open(dest) as im:
                rw, rh = im.size
            if min(rw, rh) < 550 or max(rw, rh) < 850:
                dest.unlink(missing_ok=True)
                continue
            sharp = measure_sharpness(dest)
            if sharp < min_sharpness:
                dest.unlink(missing_ok=True)
                rejected_blurry += 1
                continue
            it["width"], it["height"] = rw, rh
            it["local_path"] = str(dest)
            it["sha256"] = sha256_file(dest)
            it["sharpness"] = sharp
            downloaded.append(it)
        except Exception:
            dest.unlink(missing_ok=True)

    sheet_path = None
    if downloaded:
        cols = min(4, len(downloaded))
        rows = (len(downloaded) + cols - 1) // cols
        tw, th = 460, 340
        sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 26))
        draw = ImageDraw.Draw(sheet)
        for i, it in enumerate(downloaded):
            try:
                im = Image.open(it["local_path"]).convert("RGB")
                im.thumbnail((tw - 16, th - 48), Image.Resampling.LANCZOS)
                x, y = (i % cols) * tw, (i // cols) * th
                ox = x + (tw - im.width) // 2
                oy = y + 36 + (th - 44 - im.height) // 2
                sheet.paste(im, (ox, oy))
                draw.rectangle([x + 6, y + 6, x + tw - 6, y + 32], fill=(0, 0, 0))
                draw.text(
                    (x + 12, y + 12),
                    f"#{i+1:02d} {it['width']}x{it['height']} | Q{it['quality_score']} | S{it['sharpness']}",
                    fill=(120, 255, 170),
                )
            except Exception:
                continue
        sp = out_dir / "images_contact_sheet.jpg"
        sheet.save(sp, quality=90)
        sheet_path = str(sp)
    return downloaded, sheet_path, rejected_blurry


def download_clip_section(url: str, start: str, end: str, out_dir: Path, name: str = "clip") -> dict:
    ytdlp = find_ytdlp()
    if not ytdlp:
        raise RuntimeError("yt-dlp not found")
    vdir = out_dir / "videos"
    vdir.mkdir(parents=True, exist_ok=True)
    out_tpl = str(vdir / f"{safe_name(name)}.%(ext)s")
    cmd = [
        ytdlp, url, "--download-sections", f"*{start}-{end}", "--force-keyframes-at-cuts",
        "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
        "--merge-output-format", "mp4", "--no-warnings", "-o", out_tpl,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    mp4s = sorted(vdir.glob(f"{safe_name(name)}*.mp4"))
    if proc.returncode != 0 or not mp4s:
        raise RuntimeError(f"Clip download failed: {proc.stderr[-300:]}")
    fp = mp4s[0]
    info = probe_media(fp)
    return {"local_path": str(fp), "url": url, "range": f"{start}-{end}", "probe": info}


def snap_primary_url(url: str, out_dir: Path, name: str = "primary_snap", width: int = 1080, height: int = 1520) -> dict:
    """Capture a crisp 2x Retina PNG screenshot of ANY primary-source URL (tweet/news/filing/announcement) + log citation."""
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("Google Chrome / Chromium not found for --snap-url")
    sdir = out_dir / "snaps"
    sdir.mkdir(parents=True, exist_ok=True)
    out_png = sdir / f"{safe_name(name)}.png"
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--window-size={width},{height}",
        "--force-device-scale-factor=2",
        "--virtual-time-budget=7000",
        f"--screenshot={out_png}",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if proc.returncode != 0 or not out_png.exists() or out_png.stat().st_size < 10_000:
        raise RuntimeError(f"Snap failed ({proc.returncode}): {proc.stderr[-300:]}")
    with Image.open(out_png) as im:
        rw, rh = im.size
    entry = {
        "name": name,
        "url": url,
        "domain": urlparse(url).netloc,
        "local_path": str(out_png),
        "width": rw,
        "height": rh,
        "captured_at": datetime.now().isoformat(),
    }
    ledger = out_dir / "snaps_sources.json"
    rows = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    rows = [r for r in rows if r.get("name") != name] + [entry]
    ledger.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def write_report(
    out_md: Path, query: str, en_query: str, aspect: str, images: list, sheet_path: str | None,
    rejected_blurry: int, pexels_vids: list, wiki_vids: list, arch_vids: list, nasa_vids: list, yt_vids: list,
    texts: list, out_dir: Path
):
    dl_imgs = [x for x in images if x.get("local_path")]
    saved_txts = [x for x in texts if x.get("local_md")]
    lines = [
        f"# 成片高质量素材严选台账：{query}",
        "",
        f"- **检索词**：`{query}`" + (f" ｜ 英文：`{en_query}`" if en_query else "") + f" ｜ **画幅优先**：`{aspect}`",
        f"- **生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **严选汇总**：多源高清照片候选 `{len(images)}` 张（质检落盘 `{len(dl_imgs)}` 张，自动淘汰糊图 `{rejected_blurry}` 张）｜ "
        f"素材库/机构视频候选 `{len(pexels_vids)+len(wiki_vids)+len(arch_vids)+len(nasa_vids)}` 条 ｜ "
        f"一手官方/发布会视频候选 `{len(yt_vids)}` 条 ｜ 权威文字长文 `{len(saved_txts)}` 篇",
        f"- **原文数字摘录（待核对）**：`{out_dir / 'verified_facts_extract.md'}`",
    ]
    if sheet_path:
        lines.append(f"- **高清照片选图联系表**：`{sheet_path}`")

    lines += ["", "---", "", "## 1. 高质量候选视频（逐件核查许可与适用范围）", ""]
    all_vids = pexels_vids + nasa_vids + wiki_vids + arch_vids + yt_vids
    if all_vids:
        lines.append("| 品质分级 | 来源 | 标题 | 许可/出处边界 | 原页链接 |")
        lines.append("|---|---|---|---|---|")
        for v in all_vids:
            t = str(v.get("title", "")).replace("|", "｜")[:68]
            lic = str(v.get("license", "")).replace("|", "｜")[:46]
            lines.append(f"| {v.get('quality_tier','A')} | {v['source']} | {t} | {lic} | [打开]({v['page_url']}) |")
        lines += [
            "",
            "> **精准裁切下载**：`harvest_assets.py --download-clip '<URL>' 00:00:10 00:00:25 --clip-name shot01 --out <目录>`",
            "> **任意原件 2x 截图（推文/公告/财报/新闻）**：`harvest_assets.py --snap-url '<URL>' --snap-name tweet_01 --out <目录>`",
        ]
    else:
        lines.append("_本轮未命中视频，建议补充更具体的英文官方发布会/纪录片关键词或配置 `PEXELS_API_KEY`。_")

    lines += ["", "## 2. 多源高清照片候选严选（Wikimedia + Pexels + 全网新闻实拍）", ""]
    if images:
        lines.append("| 品质 | 来源 | 标题 | 分辨率 | 画质/锐度 | 许可/出处 | 本地路径 |")
        lines.append("|---|---|---|---|---:|---|---|")
        for im in images:
            lp = f"`{im['local_path']}`" if im.get("local_path") else f"[原图]({im['url']})"
            sharp = im.get("sharpness", "-")
            lines.append(
                f"| {im.get('quality_tier','A')} | {im['source'][:24]} | {im['title'][:36].replace('|','｜')} | {im['width']}×{im['height']} | "
                f"{im.get('quality_score',0)} / {sharp} | {im['license'][:28].replace('|','｜')} | {lp} |"
            )
    else:
        lines.append("_未命中达到本次筛选阈值的照片。_")

    lines += ["", "## 3. 权威一手文字素材（已过滤 <450 字水文，附事实提炼）", ""]
    for i, t in enumerate(texts, 1):
        if t.get("local_md"):
            lines.append(f"{i}. **{t['quality_tier']} [{t['title']}]({t['url']})** — `{t['local_md']}`（{t['word_count']} 字，提炼 `{len(t.get('facts',[]))}` 条硬事实）")
        else:
            lines.append(f"{i}. [{t['title']}]({t['url']}) — 摘要：{t.get('snippet','')[:140]}")

    out_md.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="工具 2：成片高质量素材严选采集器（竖屏友好 + 多源排除水印候选 + 任意原件 2x 截图）")
    ap.add_argument("query", nargs="?", default="", help="中文检索词")
    ap.add_argument("--en", default="", help="英文检索词（可用 | 分隔多组镜头词批量建大池，如 'Jensen Huang|NVIDIA H100|TSMC fab'）")
    ap.add_argument("--queries", default="", help="用 | 分隔的多组批量关键词（可选，自动并入图片与视频搜索池）")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--aspect", choices=["vertical", "landscape", "any"], default="vertical", help="画幅偏好（默认 vertical 适配 9:16 竖屏）")
    ap.add_argument("--download-images", type=int, default=12, help="自动下载并锐度质检前 N 张高清图（默认 12）")
    ap.add_argument("--min-sharpness", type=float, default=9.0, help="最低边缘锐度阈值，低于该值的糊图自动淘汰（默认 9.0）")
    ap.add_argument("--fetch-texts", type=int, default=6, help="自动抓取并提炼前 N 篇权威长文（默认 6）")
    ap.add_argument("--skip-yt", action="store_true", help="跳过 YouTube 官方/纪录片候选搜索")
    ap.add_argument("--download-clip", nargs=3, metavar=("URL", "START", "END"), help="精准区间裁切下载 1080p 视频片段并 ffprobe 质检")
    ap.add_argument("--clip-name", default="hq_clip", help="裁切视频文件名")
    ap.add_argument("--snap-url", default="", help="对任意一手原件网页（推文/公告/财报/新闻）做 2x 高清截图并记出处")
    ap.add_argument("--snap-name", default="primary_snap", help="原件截图文件名")
    ap.add_argument("--snap-size", default="1080x1520", help="截图视口尺寸 WxH（默认 1080x1520，2x 后 2160x3040）")
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.snap_url:
        w_s, h_s = (int(x) for x in args.snap_size.lower().split("x"))
        res = snap_primary_url(args.snap_url, out_dir, args.snap_name, w_s, h_s)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.download_clip:
        url, start, end = args.download_clip
        res = download_clip_section(url, start, end, out_dir, args.clip_name)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if not args.query and not args.en and not args.queries:
        ap.error("请提供搜索关键词 query / --en / --queries")

    raw_en = args.en or args.query
    batch_terms = [t.strip() for t in re.split(r"[|｜]", f"{raw_en}|{args.queries}") if t.strip()]
    # Deduplicate while preserving order
    en_terms = list(dict.fromkeys(batch_terms))[:6]
    zh_q = args.query or en_terms[0]
    primary_en = en_terms[0]

    images, pexels_vids, wiki_vids, arch_vids, nasa_vids, yt_vids = [], [], [], [], [], []
    seen_img, seen_vid = set(), set()

    def add_unique(dst, seen, rows, key="url"):
        for r in rows:
            k = r.get(key) or r.get("page_url") or r.get("id")
            if k and k not in seen:
                seen.add(k)
                dst.append(r)

    with ThreadPoolExecutor(max_workers=8) as ex:
        f_txt = ex.submit(search_and_fetch_texts, zh_q, primary_en, out_dir, 14, args.fetch_texts)
        f_img_jobs, f_vid_jobs = [], []
        per_term_img = max(6, (args.download_images * 2) // max(1, len(en_terms)))
        for term in en_terms:
            f_img_jobs.append(ex.submit(search_wikimedia, term, "image", per_term_img, args.aspect))
            f_img_jobs.append(ex.submit(search_pexels_photos, term, max(4, per_term_img // 2), args.aspect))
            f_img_jobs.append(ex.submit(search_web_hq_images, term, per_term_img, args.aspect))
            f_vid_jobs.append(("px", ex.submit(search_pexels_videos, term, 5, args.aspect)))
            f_vid_jobs.append(("wk", ex.submit(search_wikimedia, term, "video", 4, args.aspect)))
            if not args.skip_yt:
                f_vid_jobs.append(("yt", ex.submit(search_youtube_hq_footage, term, 6)))
        f_vid_jobs.append(("ar", ex.submit(search_archive_videos, primary_en, 5)))
        f_vid_jobs.append(("ns", ex.submit(search_nasa_videos, primary_en, 4)))

        for fj in f_img_jobs:
            add_unique(images, seen_img, fj.result(), "url")
        for tag, fj in f_vid_jobs:
            rows = fj.result()
            if tag == "px":
                add_unique(pexels_vids, seen_vid, rows, "page_url")
            elif tag == "wk":
                add_unique(wiki_vids, seen_vid, rows, "page_url")
            elif tag == "ar":
                add_unique(arch_vids, seen_vid, rows, "page_url")
            elif tag == "ns":
                add_unique(nasa_vids, seen_vid, rows, "page_url")
            elif tag == "yt":
                add_unique(yt_vids, seen_vid, rows, "page_url")
        texts = f_txt.result()

    images.sort(key=lambda x: (x.get("quality_score", 0), x.get("width", 0) * x.get("height", 0)), reverse=True)
    dl_imgs, sheet_path, rejected_blurry = (
        download_and_grade_images(images, out_dir, args.download_images, args.min_sharpness)
        if (args.download_images > 0 and images)
        else ([], None, 0)
    )

    manifest = {
        "query": zh_q, "en_terms": en_terms, "aspect": args.aspect,
        "generated_at": datetime.now().isoformat(),
        "rejected_blurry": rejected_blurry,
        "videos": {
            "pexels": pexels_vids, "nasa": nasa_vids, "wikimedia": wiki_vids,
            "archive_org": arch_vids, "youtube_hq_candidates": yt_vids,
        },
        "images": images, "images_contact_sheet": sheet_path, "texts": texts,
    }
    json_path = out_dir / "assets_manifest.json"
    md_path = out_dir / "assets_report.md"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        md_path, zh_q, " | ".join(en_terms), args.aspect, images, sheet_path,
        rejected_blurry, pexels_vids, wiki_vids, arch_vids, nasa_vids, yt_vids, texts, out_dir,
    )

    print(
        f"TOOL2_DONE | Aspect={args.aspect} | Terms={len(en_terms)} | "
        f"HQImages={len(images)} (dl={len(dl_imgs)}, blurry_rejected={rejected_blurry}, sheet={'YES' if sheet_path else 'NO'}) | "
        f"OpenVideos={len(pexels_vids)+len(wiki_vids)+len(arch_vids)+len(nasa_vids)} | YTHQ={len(yt_vids)} | "
        f"Texts={len(texts)} (saved={sum(1 for x in texts if x.get('local_md'))})"
    )
    print(f"REPORT: {md_path}")
    print(f"FACTS:  {out_dir / 'verified_facts_extract.md'}")
    if sheet_path:
        print(f"SHEET:  {sheet_path}")


if __name__ == "__main__":
    main()
