#!/usr/bin/env python3
"""Collect public creator references, thumbnail sheets and available caption excerpts.
Search availability, engagement visibility and resulting sample sizes vary by platform.
"""
import argparse
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw

try:
    from ddgs import DDGS
except ImportError:
    DDGS = None

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def find_ytdlp():
    for cand in [
        str(Path(sys.executable).parent / "yt-dlp"),
        os.environ.get("YT_DLP_BIN", ""),
        shutil.which("yt-dlp") or "",
    ]:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def strip_html(text: str) -> str:
    if not text:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def fmt_num(n) -> str:
    try:
        n = int(n or 0)
    except Exception:
        return str(n)
    if n >= 100_000_000:
        return f"{n / 100_000_000:.2f}亿"
    if n >= 10_000:
        return f"{n / 10_000:.1f}万"
    return str(n)


def parse_dur_sec(d) -> int:
    if isinstance(d, (int, float)):
        return int(d)
    s = str(d or "").strip()
    if not s:
        return 0
    parts = [int(p) for p in s.split(":") if p.isdigit()]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] if parts else 0


def recency_multiplier(pubdate_str: str) -> float:
    """Boost videos published within the last 18 months so fresh hot takes surface cleanly."""
    if not pubdate_str:
        return 1.0
    try:
        dt = datetime.strptime(pubdate_str[:10], "%Y-%m-%d")
        age_days = (datetime.now() - dt).days
        if age_days <= 180:
            return 1.35
        if age_days <= 540:
            return 1.20
    except Exception:
        pass
    return 1.0


def classify_title_hook(title: str) -> list[str]:
    """Classify viral title copywriting patterns."""
    t = title or ""
    tags = []
    if re.search(r"[？?]|为什么|到底|凭什么|竟然|居然|真相|如何|How|Why|What if", t, re.I):
        tags.append("悬念/反问钩子")
    if re.search(r"\d+|一[口气秒分钟]|百年|千年|万亿|十亿|第一|最[大强深难]|100%", t):
        tags.append("数字/极值冲击")
    if re.search(r"被.*证明|反转|打脸|误解|死活|骗局|崩溃|炸了|震撼|疯了|暗战|逼宫|重返|cracks|solved|actually|crisis", t, re.I):
        tags.append("反差/强情绪冲突")
    if re.search(r"一口气|分钟讲清|讲透|全解析|Explained|深度|看懂|通俗|复盘|拆解", t, re.I):
        tags.append("降维爽看承诺")
    if re.search(r"人物志|天才|故事|背后|历史|传奇|History|Secret|Inside", t, re.I):
        tags.append("人物/叙事故事线")
    return tags or ["直述议题型"]


def infer_video_style(title: str, desc: str, tags: str, dur_sec: int, creator: str = "") -> str:
    blob = f"{title} {desc} {tags} {creator}".lower()
    if any(k in blob for k in ["3blue1brown", "可视化", "visualiz", "动画", "animation", "几何", "波浪"]):
        return "视觉化动画/数理推演"
    if any(k in blob for k in ["一口气", "小lin", "商业", "财经", "估值", "ipo", "资本", "经济学", "暗战", "复盘"]):
        return "强节奏商业/财经深度拆解"
    if any(k in blob for k in ["人物志", "纪录片", "历史", "故事", "天才", "传奇"]):
        return "叙事纪录片/人物传记"
    if 0 < dur_sec <= 180:
        return "高密度短视频快切/强反转钩子"
    if dur_sec >= 480:
        return "深度长片系统拆解（多幕结构）"
    return "中视频知识口播 + 图文/动效包装"


def search_bilibili(query: str, limit: int = 15, comment_videos: int = 8, comments_per_video: int = 6) -> dict:
    """Fetch top Bilibili videos with recency-weighted ranking + engagement + Top 8x6 hot comments."""
    results = []
    errors = []
    sess = requests.Session()
    sess.headers.update({
        "User-Agent": UA,
        "Referer": "https://search.bilibili.com/",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    try:
        sess.get("https://www.bilibili.com/", timeout=8)
    except Exception as e:
        errors.append(f"cookie_warmup: {e}")

    seen = set()
    # Combine click (popular), stow (high-value saves), and pubdate (recent hot takes)
    for order in ("click", "stow", "pubdate"):
        page_size = min(20, max(12, limit))
        url = (
            "https://api.bilibili.com/x/web-interface/search/type"
            f"?search_type=video&keyword={quote(query)}&order={order}&page=1&page_size={page_size}"
        )
        try:
            r = sess.get(url, timeout=12)
            data = r.json()
            if data.get("code") != 0:
                errors.append(f"order={order}: code={data.get('code')}")
                continue
            for item in (data.get("data") or {}).get("result") or []:
                bvid = item.get("bvid")
                if not bvid or bvid in seen:
                    continue
                views = int(item.get("play") or 0)
                if order == "pubdate" and views < 1000:
                    continue  # Ignore zero-traction recent uploads
                seen.add(bvid)
                likes = int(item.get("like") or 0)
                favs = int(item.get("favorites") or 0)
                dur_sec = parse_dur_sec(item.get("duration", ""))
                pic = item.get("pic") or ""
                if pic.startswith("//"):
                    pic = "https:" + pic
                title = strip_html(item.get("title", ""))
                desc = strip_html(item.get("description", ""))
                tags = item.get("tag", "")
                pubdate = (
                    datetime.fromtimestamp(item["pubdate"]).strftime("%Y-%m-%d")
                    if item.get("pubdate")
                    else ""
                )
                score = (likes * 8 + favs * 6 + views) * recency_multiplier(pubdate)
                results.append({
                    "platform": "Bilibili",
                    "id": bvid,
                    "aid": item.get("aid"),
                    "title": title,
                    "creator": item.get("author", ""),
                    "views": views,
                    "likes": likes,
                    "favorites": favs,
                    "like_rate": round(likes / views * 100, 2) if views > 0 else 0.0,
                    "fav_rate": round(favs / views * 100, 2) if views > 0 else 0.0,
                    "danmaku": int(item.get("video_review") or 0),
                    "duration": item.get("duration", ""),
                    "duration_sec": dur_sec,
                    "pubdate": pubdate,
                    "rank_score": round(score, 1),
                    "tags": tags,
                    "cover": pic,
                    "description": desc[:360],
                    "hook_patterns": classify_title_hook(title),
                    "style_guess": infer_video_style(title, desc, tags, dur_sec, item.get("author", "")),
                    "top_comments": [],
                    "url": f"https://www.bilibili.com/video/{bvid}",
                })
        except Exception as e:
            errors.append(f"order={order}: {e}")

    results.sort(key=lambda x: x["rank_score"], reverse=True)
    top_items = results[:limit]

    # Fetch hot comments for Top 8 Bilibili videos x 6 comments each (up to 48 audience signals!)
    for it in top_items[:comment_videos]:
        aid = it.get("aid")
        if not aid:
            continue
        try:
            cr = sess.get(
                f"https://api.bilibili.com/x/v2/reply?type=1&oid={aid}&sort=2&ps={comments_per_video + 2}&pn=1",
                timeout=8,
            ).json()
            replies = (cr.get("data") or {}).get("replies") or []
            for rp in replies[:comments_per_video]:
                msg = ((rp.get("content") or {}).get("message") or "").replace("\n", " ").strip()
                if msg and len(msg) >= 6:
                    it["top_comments"].append({
                        "likes": int(rp.get("like") or 0),
                        "text": msg[:180],
                    })
        except Exception:
            continue

    return {"items": top_items, "errors": errors}


def search_youtube(queries: list[str], limit: int = 15) -> dict:
    """Search YouTube via yt-dlp --flat-playlist + DDGS fallback with recency boost."""
    ytdlp = find_ytdlp()
    seen = set()
    items = []
    errors = []
    per_q = max(12, limit)
    if ytdlp:
        for q in queries:
            cmd = [
                ytdlp,
                f"ytsearch{per_q}:{q}",
                "--flat-playlist",
                "--dump-json",
                "--no-warnings",
                "--socket-timeout",
                "12",
                "--ignore-errors",
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=18)
                for line in proc.stdout.splitlines():
                    line = line.strip()
                    if not line.startswith("{"):
                        continue
                    try:
                        d = json.loads(line)
                    except Exception:
                        continue
                    vid = d.get("id")
                    if not vid or vid in seen:
                        continue
                    seen.add(vid)
                    dur = int(d.get("duration") or 0)
                    dur_str = f"{dur // 60}:{dur % 60:02d}" if dur else ""
                    thumbs = d.get("thumbnails") or []
                    cover = thumbs[-1].get("url", "") if thumbs else f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                    title = d.get("title", "")
                    desc = (d.get("description") or "").replace("\n", " ")[:320]
                    creator = d.get("channel") or d.get("uploader") or ""
                    views = int(d.get("view_count") or 0)
                    likes = int(d.get("like_count") or 0)
                    ud = str(d.get("upload_date") or "")
                    pubdate = f"{ud[:4]}-{ud[4:6]}-{ud[6:8]}" if len(ud) == 8 else ""
                    items.append({
                        "platform": "YouTube",
                        "id": vid,
                        "title": title,
                        "creator": creator,
                        "views": views,
                        "likes": likes,
                        "duration": dur_str,
                        "duration_sec": dur,
                        "pubdate": pubdate,
                        "rank_score": round((likes * 12 + views) * recency_multiplier(pubdate), 1),
                        "cover": cover,
                        "description": desc,
                        "hook_patterns": classify_title_hook(title),
                        "style_guess": infer_video_style(title, desc, "", dur, creator),
                        "url": d.get("url") if str(d.get("url", "")).startswith("http") else f"https://www.youtube.com/watch?v={vid}",
                        "query": q,
                    })
            except Exception as e:
                errors.append(f"yt({q}): {e}")
    else:
        errors.append("yt-dlp not found")

    if not items and DDGS is not None:
        try:
            with DDGS() as ddgs:
                for q in queries:
                    for v in ddgs.videos(q, max_results=limit):
                        u = v.get("content") or ""
                        if ("youtube.com" not in u and "youtu.be" not in u) or u in seen:
                            continue
                        seen.add(u)
                        title = v.get("title", "")
                        desc = (v.get("description") or "")[:260]
                        views = int((v.get("statistics") or {}).get("viewCount") or 0)
                        items.append({
                            "platform": "YouTube",
                            "id": u.split("v=")[-1][:11],
                            "title": title,
                            "creator": v.get("uploader", ""),
                            "views": views,
                            "likes": 0,
                            "duration": str(v.get("duration") or ""),
                            "duration_sec": parse_dur_sec(v.get("duration")),
                            "pubdate": "",
                            "rank_score": float(views),
                            "cover": (v.get("images") or {}).get("large", ""),
                            "description": desc,
                            "hook_patterns": classify_title_hook(title),
                            "style_guess": infer_video_style(title, desc, "", 0, v.get("uploader", "")),
                            "url": u,
                            "query": q,
                        })
        except Exception as e:
            errors.append(f"ddgs_videos: {e}")

    items.sort(key=lambda x: x["rank_score"], reverse=True)
    return {"items": items[:limit], "errors": errors}


def search_cn_platforms(topic: str, per_platform: int = 12) -> dict:
    """Category-agnostic multi-query scan for Douyin, Xiaohongshu, and Zhihu (no hardcoded '科普'!)."""
    yr = datetime.now().year
    buckets = {
        "douyin": {
            "label": "抖音（Douyin）",
            "queries": [
                f"{topic} site:douyin.com",
                f"{topic} {yr} site:douyin.com",
                f"{topic} 抖音 爆款 OR 拆解 OR 深度 OR 真相",
            ],
            "items": [],
            "errors": [],
        },
        "xiaohongshu": {
            "label": "小红书（Xiaohongshu）",
            "queries": [
                f"{topic} site:xiaohongshu.com",
                f"{topic} {yr} site:xiaohongshu.com",
                f"{topic} 小红书 复盘 OR 拆解 OR 背后 OR 逻辑",
            ],
            "items": [],
            "errors": [],
        },
        "zhihu": {
            "label": "知乎（Zhihu）",
            "queries": [
                f"{topic} site:zhihu.com",
                f"{topic} 为什么 OR 怎么评价 site:zhihu.com",
                f"{topic} 深度 解析 site:zhihu.com",
            ],
            "items": [],
            "errors": [],
        },
    }
    if DDGS is None:
        for b in buckets.values():
            b["errors"].append("ddgs not installed")
        return buckets

    def fetch_bucket(cfg):
        seen = set()
        try:
            with DDGS(timeout=10) as ddgs:
                for q in cfg["queries"]:
                    if len(cfg["items"]) >= per_platform:
                        break
                    try:
                        for r in ddgs.text(q, max_results=per_platform):
                            u = r.get("href") or r.get("url") or ""
                            if not u or u in seen:
                                continue
                            seen.add(u)
                            title = r.get("title", "")
                            snip = (r.get("body") or r.get("snippet") or "")[:340]
                            cfg["items"].append({
                                "platform": cfg["label"],
                                "title": title,
                                "url": u,
                                "snippet": snip,
                                "hook_patterns": classify_title_hook(title),
                            })
                            if len(cfg["items"]) >= per_platform:
                                break
                    except Exception as e:
                        cfg["errors"].append(str(e))
        except Exception as e:
            cfg["errors"].append(str(e))

    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(fetch_bucket, buckets.values()))
    return buckets


def fetch_subtitles(yt_items: list[dict], out_dir: Path, max_subs: int = 5) -> list[dict]:
    ytdlp = find_ytdlp()
    if not ytdlp or not yt_items or max_subs <= 0:
        return []
    sub_dir = out_dir / "subtitles"
    sub_dir.mkdir(parents=True, exist_ok=True)
    fetched = []
    for item in yt_items[:max_subs]:
        vid = item["id"]
        tmpl = str(sub_dir / f"{vid}.%(ext)s")
        cmd = [
            ytdlp, item["url"], "--skip-download", "--write-subs", "--write-auto-subs",
            "--sub-langs", "zh-Hans,zh-CN,zh,en", "--sub-format", "vtt/srt/best",
            "--no-warnings", "--socket-timeout", "12", "-o", tmpl,
        ]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            files = sorted(sub_dir.glob(f"{vid}.*"))
            if files:
                raw = files[0].read_text(encoding="utf-8", errors="ignore")
                clean_lines, prev = [], ""
                for ln in raw.splitlines():
                    ln = ln.strip()
                    if not ln or ln.startswith(("WEBVTT", "Kind:", "Language:")) or "-->" in ln or ln.isdigit():
                        continue
                    ln = re.sub(r"<[^>]+>", "", ln).strip()
                    if ln and ln != prev:
                        clean_lines.append(ln)
                        prev = ln
                transcript = " ".join(clean_lines)
                txt_path = sub_dir / f"{vid}_clean.txt"
                txt_path.write_text(transcript, encoding="utf-8")
                fetched.append({
                    "id": vid, "title": item["title"], "creator": item["creator"],
                    "file": str(txt_path), "hook_preview": transcript[:550],
                })
        except Exception:
            continue
    return fetched


def build_covers_sheet(bili_items: list, yt_items: list, out_path: Path) -> str | None:
    """Download top 12 viral thumbnails (6 Bilibili + 6 YouTube) into a 4x3 comparison sheet."""
    cands = []
    for it in bili_items[:6]:
        if it.get("cover"):
            cands.append(("B站", it["creator"], fmt_num(it["views"]), it["cover"]))
    for it in yt_items[:6]:
        if it.get("cover"):
            cands.append(("YT", it["creator"], fmt_num(it["views"]), it["cover"]))

    imgs = []
    for plat, creator, views, url in cands:
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Referer": "https://www.bilibili.com/"}, timeout=10)
            if r.status_code == 200 and len(r.content) > 3000:
                im = Image.open(io.BytesIO(r.content)).convert("RGB")
                imgs.append((plat, creator, views, im))
        except Exception:
            continue

    if not imgs:
        return None
    cols = min(4, len(imgs))
    rows = (len(imgs) + cols - 1) // cols
    tw, th = 480, 270
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 18, 24))
    draw = ImageDraw.Draw(sheet)
    for idx, (plat, creator, views, im) in enumerate(imgs):
        im_r = im.resize((tw, th), Image.Resampling.LANCZOS)
        x, y = (idx % cols) * tw, (idx // cols) * th
        sheet.paste(im_r, (x, y))
        draw.rectangle([x + 6, y + 6, x + 260, y + 32], fill=(0, 0, 0))
        draw.text((x + 12, y + 12), f"#{idx+1:02d} [{plat}] {views} views", fill=(255, 220, 80))
    sheet.save(out_path, quality=88)
    return str(out_path)


def duration_bucket_summary(items: list[dict]) -> list[str]:
    buckets = {
        "精悍快节奏（≤3 分钟）": [],
        "黄金中长深度（3～8 分钟）": [],
        "超长深度专题（>8 分钟）": [],
    }
    for it in items:
        d = int(it.get("duration_sec") or 0)
        if d <= 0:
            continue
        if d <= 180:
            buckets["精悍快节奏（≤3 分钟）"].append(it)
        elif d <= 480:
            buckets["黄金中长深度（3～8 分钟）"].append(it)
        else:
            buckets["超长深度专题（>8 分钟）"].append(it)
    out = [
        "| 时长档位 | 爆款数 | 平均播放量 | 最高单条播放 | 平均点赞率（B站样本） |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, arr in buckets.items():
        if not arr:
            out.append(f"| {label} | 0 | - | - | - |")
            continue
        avg_v = int(sum(x.get("views", 0) for x in arr) / len(arr))
        max_v = max(x.get("views", 0) for x in arr)
        lr_arr = [x["like_rate"] for x in arr if x.get("like_rate", 0) > 0]
        avg_lr = f"{sum(lr_arr)/len(lr_arr):.2f}%" if lr_arr else "-"
        out.append(f"| {label} | {len(arr)} | {fmt_num(avg_v)} | {fmt_num(max_v)} | {avg_lr} |")
    return out


def write_markdown(
    out_md: Path, topic: str, en_topic: str,
    bili: dict, yt: dict, cn: dict, subs: list, cover_sheet: str | None
):
    all_titles = (
        [x["title"] for x in bili["items"]]
        + [x["title"] for x in yt["items"]]
        + [x["title"] for b in cn.values() for x in b["items"]]
    )
    total_hits = len(all_titles)
    pattern_counts = Counter()
    for t in all_titles:
        for p in classify_title_hook(t):
            pattern_counts[p] += 1

    style_counts = Counter(x["style_guess"] for x in (bili["items"] + yt["items"]))
    all_comments = []
    for it in bili["items"]:
        for cm in it.get("top_comments", []):
            all_comments.append({"likes": cm["likes"], "text": cm["text"], "video": it["title"][:28]})
    all_comments.sort(key=lambda x: x["likes"], reverse=True)

    lines = [
        f"# 全网五大平台爆款视频深度解剖报告：{topic}",
        "",
        f"- **检索时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **关键词**：中文 `{topic}`" + (f" ｜ 英文 `{en_topic}`" if en_topic else ""),
        f"- **五大平台总命中**：**{total_hits} 条**（B站 `{len(bili['items'])}` ｜ YouTube `{len(yt['items'])}` ｜ 抖音 `{len(cn['douyin']['items'])}` ｜ 小红书 `{len(cn['xiaohongshu']['items'])}` ｜ 知乎 `{len(cn['zhihu']['items'])}` ｜ 字幕 `{len(subs)}` ｜ B站热评 `{len(all_comments)}` 条）",
    ]
    if cover_sheet:
        lines.append(f"- **爆款封面视觉对照拼图（12 张 4×3）**：`{cover_sheet}`")

    lines += [
        "",
        "---",
        "",
        "## 0. 爆款基因总览（双时长决策 × 标题套路 × 风格分布）",
        "",
        "### ① 双时长方案决策参考表（直接支撑卡点 1 的 2 个时长提案）",
        *duration_bucket_summary(bili["items"] + yt["items"]),
        "",
        "### ② 全网爆款标题套路频次",
    ]
    for pat, cnt in pattern_counts.most_common():
        lines.append(f"- **{pat}**：出现 `{cnt}` 次")
    lines += ["", "### ③ 爆款视频主流风格分布"]
    for st, cnt in style_counts.most_common():
        lines.append(f"- **{st}**：`{cnt}` 条")

    lines += [
        "",
        "### ④ 观众评论区高频痛点与争议神评榜（Top 20 — 写钩子 & 片尾置顶神评弹药）",
    ]
    if all_comments:
        for i, cm in enumerate(all_comments[:20], 1):
            lines.append(f"{i}. **👍 {fmt_num(cm['likes'])}**（源自《{cm['video']}》）：{cm['text']}")
    else:
        lines.append("_本轮未获取到 B站公开热评（可配合浏览器登录态抓抖音/小红书热评）。_")

    lines += [
        "",
        "---",
        "",
        "## 1. B站（Bilibili）高赞爆款 + 互动率 + 近期加权榜",
        "",
    ]
    if bili["items"]:
        lines.append("| # | UP主 | 标题 | 发布 | 播放 | 点赞(率) | 收藏(率) | 时长 | 视频风格 | 标题套路 | 链接 |")
        lines.append("|---:|---|---|---|---|---|---|---:|---|---|---|")
        for i, it in enumerate(bili["items"], 1):
            t = it["title"].replace("|", "｜")
            lines.append(
                f"| {i} | {it['creator']} | {t} | {it.get('pubdate','-')} | {fmt_num(it['views'])} | "
                f"{fmt_num(it['likes'])} ({it['like_rate']}%) | {fmt_num(it['favorites'])} ({it['fav_rate']}%) | "
                f"{it['duration']} | {it['style_guess']} | {'/'.join(it['hook_patterns'])} | [看]({it['url']}) |"
            )
    else:
        lines.append(f"_未命中 B站结果（{'; '.join(bili['errors'])}）_")

    lines += ["", "## 2. YouTube 中英文顶流爆款 + 前 15–30 秒开口钩子", ""]
    if yt["items"]:
        lines.append("| # | 频道 | 标题 | 发布 | 观看 | 时长 | 视频风格 | 标题套路 | 链接 |")
        lines.append("|---:|---|---|---|---:|---:|---|---|---|")
        for i, it in enumerate(yt["items"], 1):
            t = it["title"].replace("|", "｜")
            lines.append(
                f"| {i} | {it['creator']} | {t} | {it.get('pubdate','-')} | {fmt_num(it['views'])} | {it['duration']} | "
                f"{it['style_guess']} | {'/'.join(it['hook_patterns'])} | [看]({it['url']}) |"
            )
        if subs:
            lines += ["", "### YouTube 爆款真实字幕前段（开口钩子拆解）"]
            for s in subs:
                lines.append(f"- **{s['creator']}《{s['title']}》**（完整字幕：`{s['file']}`）")
                lines.append(f"  > {s['hook_preview']}...")
    else:
        lines.append(f"_未命中 YouTube 结果（{'; '.join(yt['errors'])}）_")

    for idx, key in enumerate(["douyin", "xiaohongshu", "zhihu"], 3):
        b = cn[key]
        lines += ["", f"## {idx}. {b['label']} 爆款角度与文案切口", ""]
        if b["items"]:
            for it in b["items"]:
                lines.append(f"- **[{it['title']}]({it['url']})**（套路：`{' / '.join(it['hook_patterns'])}`）")
                if it["snippet"]:
                    lines.append(f"  - {it['snippet']}")
        else:
            lines.append(f"_本轮未抓到 {b['label']} 公开索引结果（可启用内置浏览器登录态直接深挖高赞视频与热评）。_")

    lines += [
        "",
        "---",
        "",
        "## 6. 「零一 ZERO1」卡点 1 决策填报区（写稿前必做）",
        "- **爆款共性钩子**：前 10 秒高频打法是什么？（极值反差 / 悬念提问 / 颠覆认知）",
        "- **双时长方案建议**：结合上方时长表现表与信息密度，拟定【精悍强反转版】vs【深度拆透全貌版】供用户二选一；",
        "- **观众情绪 G 点与神评伏笔**：从 48 条热评与抖音/小红书/知乎高赞提炼最炸裂的 2 个争议点（顺带预埋片尾置顶互动神评）；",
        "- **本期差异化反杀切口**：全网还没讲透、或能用更硬一手原件打穿的独特视角（严禁洗稿抄袭！）；",
        "- **本期原创视觉气质灵感**：结合 `covers_sheet.jpg` 避开同质化封面，设计专属色彩与动效母题。",
        "",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="工具 1：五大平台 65+ 爆款基因与观众热评深度分析器")
    ap.add_argument("topic", help="中文主题关键词")
    ap.add_argument("--en", default="", help="英文主题关键词（用于搜 YouTube 顶流）")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--limit", type=int, default=15, help="B站与 YouTube 各保留条数（默认 15）")
    ap.add_argument("--cn-limit", type=int, default=12, help="抖音/小红书/知乎各平台保留条数（默认 12）")
    ap.add_argument("--subs", type=int, default=5, help="自动下载前 N 条 YouTube 字幕（默认 5，设 0 跳过）")
    ap.add_argument("--no-covers", action="store_true", help="跳过爆款封面拼图生成")
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    yt_queries = [args.topic] + ([args.en] if args.en else [])

    with ThreadPoolExecutor(max_workers=3) as ex:
        f_bili = ex.submit(search_bilibili, args.topic, args.limit, 8, 6)
        f_yt = ex.submit(search_youtube, yt_queries, args.limit)
        f_cn = ex.submit(search_cn_platforms, args.topic, args.cn_limit)
        bili = f_bili.result()
        yt = f_yt.result()
        cn = f_cn.result()

    subs = fetch_subtitles(yt["items"], out_dir, args.subs) if args.subs > 0 and yt["items"] else []
    cover_sheet = None if args.no_covers else build_covers_sheet(bili["items"], yt["items"], out_dir / "covers_sheet.jpg")

    total = len(bili["items"]) + len(yt["items"]) + sum(len(cn[k]["items"]) for k in cn)
    total_comments = sum(len(x.get("top_comments", [])) for x in bili["items"])
    payload = {
        "topic": args.topic,
        "en_topic": args.en,
        "generated_at": datetime.now().isoformat(),
        "total_items": total,
        "total_bili_comments": total_comments,
        "bilibili": bili,
        "youtube": yt,
        "douyin": cn["douyin"],
        "xiaohongshu": cn["xiaohongshu"],
        "zhihu": cn["zhihu"],
        "subtitles": subs,
        "cover_sheet": cover_sheet,
    }
    json_path = out_dir / "creator_benchmarks.json"
    md_path = out_dir / "creator_benchmarks.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(md_path, args.topic, args.en, bili, yt, cn, subs, cover_sheet)

    print(
        f"TOOL1_DONE | Total={total} | Bili={len(bili['items'])} (comments={total_comments}) | "
        f"YT={len(yt['items'])} (subs={len(subs)}) | Douyin={len(cn['douyin']['items'])} | "
        f"XHS={len(cn['xiaohongshu']['items'])} | Zhihu={len(cn['zhihu']['items'])} | Covers={'YES' if cover_sheet else 'NO'}"
    )
    print(f"REPORT: {md_path}")
    if cover_sheet:
        print(f"COVERS: {cover_sheet}")


if __name__ == "__main__":
    main()
