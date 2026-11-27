#!/usr/bin/env python3
"""
harvest_viral_covers.py — 抓取全网同赛道高播放爆款封面拼图（供封面设计前采风与沉淀）
"""
import argparse
import io
import json
from datetime import datetime, timezone
import os
import requests
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description="Harvest top high-view Bilibili viral covers into a visual contact sheet")
    ap.add_argument("--queries", required=True, help="Pipe-separated search keywords, e.g. '黄仁勋 英伟达|AI 大事'")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--top", type=int, default=16, help="Max covers in contact sheet (default 16)")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    thumbs_dir = os.path.join(args.out, "thumbs")
    os.makedirs(thumbs_dir, exist_ok=True)

    sess = requests.Session()
    sess.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Referer": "https://search.bilibili.com/",
    })
    try:
        sess.get("https://www.bilibili.com", timeout=6)
    except Exception:
        pass

    items, seen = [], set()
    for q in [x.strip() for x in args.queries.split("|") if x.strip()]:
        try:
            r = sess.get(
                "https://api.bilibili.com/x/web-interface/search/type",
                params={"search_type": "video", "keyword": q, "order": "click", "page": 1, "page_size": 10},
                timeout=10,
            )
            for v in (r.json().get("data", {}).get("result", []) or []):
                bvid = v.get("bvid")
                pic = v.get("pic", "")
                if not bvid or bvid in seen or not pic:
                    continue
                seen.add(bvid)
                if pic.startswith("//"):
                    pic = "https:" + pic
                title = (v.get("title", "") or "").replace('<em class="keyword">', "").replace("</em>", "")
                items.append({
                    "bvid": bvid,
                    "author": v.get("author", ""),
                    "play": int(v.get("play", 0) or 0),
                    "title": title,
                    "pic": pic,
                })
        except Exception as e:
            print(f"[WARN] search failed for {q}: {e}")

    items.sort(key=lambda x: x["play"], reverse=True)
    top_items = items[:args.top]
    print(f"HARVESTED_COVERS: {len(items)} candidates, rendering top {len(top_items)}")

    for item in top_items:
        item["source"] = "https://www.bilibili.com/video/" + item["bvid"]
    with open(os.path.join(args.out, "cover_sources.json"), "w", encoding="utf-8") as ledger:
        json.dump({"queries": args.queries, "checked": datetime.now(timezone.utc).isoformat(), "candidates": top_items}, ledger, ensure_ascii=False, indent=2)
    if not top_items:
        raise SystemExit("No public cover candidates were available; see cover_sources.json")
    cols = 4
    rows = max(1, (len(top_items) + cols - 1) // cols)
    W, H = 400, 260
    sheet = Image.new("RGB", (W * cols + 50, H * rows + 60), (16, 18, 22))
    draw = ImageDraw.Draw(sheet)

    decoded = 0
    for idx, it in enumerate(top_items):
        print(f"  [{idx+1:02d}] {it['play']:>9,} plays | {it['author']:<12} | {it['title'][:44]}")
        try:
            resp = sess.get(it["pic"], timeout=6)
            resp.raise_for_status()
            im = Image.open(io.BytesIO(resp.content)).convert("RGB")
            im.thumbnail((W, 210))
            x = 10 + (idx % cols) * (W + 10)
            y = 30 + (idx // cols) * (H + 10)
            sheet.paste(im, (x + (W - im.width) // 2, y))
            draw.text((x + 6, y + 216), f"#{idx+1} {it['play']//10000}w | {it['author'][:10]}", fill=(242, 201, 76))
            decoded += 1
            im.save(os.path.join(thumbs_dir, f"viral_{idx+1:02d}.jpg"), quality=90)
        except Exception:
            pass

    if not decoded:
        raise SystemExit("No candidate thumbnail could be decoded")
    sheet_path = os.path.join(args.out, "viral_covers_sheet.jpg")
    sheet.save(sheet_path, quality=92)
    print("VIRAL_COVER_SHEET_OK:", sheet_path)


if __name__ == "__main__":
    main()
