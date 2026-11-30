"""bilibili.py — B站视频检索 / 翻页取新 / 下载（免登录 480P；配 cookie 可高清）。

- 搜索须先取 buvid3（GET 首页）否则 412；默认关键词用韩文/英文。
- 下载走 yt-dlp，强制优先 H.264(avc1)。
- cookie 由调用方传入（来自 SOYEON_BILI_COOKIE）。
"""
from __future__ import annotations

import http.cookiejar
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
HOME = "https://www.bilibili.com/"
SEARCH_API = "https://api.bilibili.com/x/web-interface/search/type"
YTDLP = os.environ.get("SOYEON_YTDLP") or os.path.expanduser("~/.local/bin/yt-dlp")

_opener = None


def _get_opener():
    global _opener
    if _opener is None:
        cj = http.cookiejar.CookieJar()
        _opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    return _opener


def _warm(op):
    try:
        req = urllib.request.Request(HOME, headers={"User-Agent": UA})
        op.open(req, timeout=15).read()
    except Exception:
        pass


def _json_get(op, url, referer=HOME, timeout=15):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": referer,
        "Accept": "application/json, text/plain, */*"})
    return json.loads(op.open(req, timeout=timeout).read().decode("utf-8", "ignore"))


def dur_seconds(s):
    try:
        parts = [int(x) for x in str(s).strip().split(":")]
    except Exception:
        return 0
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return sec


def clean_title(t):
    return re.sub("<[^>]+>", "", t or "").strip()


def search(keyword, page=1, order="default"):
    op = _get_opener()
    _warm(op)
    params = {"search_type": "video", "keyword": keyword, "page": int(page)}
    if order and order != "default":
        params["order"] = order
    try:
        d = _json_get(op, SEARCH_API + "?" + urllib.parse.urlencode(params))
    except Exception:
        return []
    if d.get("code") != 0:
        return []
    out = []
    for r in (d.get("data", {}).get("result") or []):
        bvid = r.get("bvid")
        if not bvid:
            continue
        out.append({
            "bvid": bvid,
            "title": clean_title(r.get("title")),
            "author": r.get("author") or "",
            "duration": dur_seconds(r.get("duration")),
            "pubdate": r.get("pubdate") or 0,
            "url": "https://www.bilibili.com/video/" + bvid,
        })
    return out


def search_multi(keywords, pages=2, order="default"):
    seen = {}
    for kw in keywords or []:
        for pg in range(1, max(int(pages), 1) + 1):
            try:
                for c in search(kw, page=pg, order=order):
                    seen.setdefault(c["bvid"], c)
            except Exception:
                continue
    return list(seen.values())


def filter_cached(cands, cached_bvids):
    cached = set(cached_bvids or [])
    return [c for c in cands if c.get("bvid") not in cached]


def rank(cands, preferred_ups=None):
    pref = set(preferred_ups or [])

    def key(c):
        return (0 if c.get("author") in pref else 1, -(c.get("pubdate") or 0))

    return sorted(cands, key=key)


def pick_res(quality="auto", has_cookie=False):
    if quality == "1080":
        return 1080
    if quality == "480":
        return 480
    return 1080 if has_cookie else 480


def download(bvid, dest_dir, quality="auto", cookie_file=None, timeout=300):
    os.makedirs(dest_dir, exist_ok=True)
    cookie = os.path.expanduser(cookie_file) if cookie_file else None
    has_cookie = bool(cookie and os.path.isfile(cookie))
    res = pick_res(quality, has_cookie)
    out_tpl = os.path.join(dest_dir, "%(id)s.%(ext)s")
    fmt = "bv*[vcodec^=avc1]+ba/bv*+ba/b"
    cmd = [YTDLP, "--no-warnings", "-f", fmt, "-S", "res:%d" % res,
           "--merge-output-format", "mp4", "--print", "after_move:filepath",
           "-o", out_tpl]
    if has_cookie:
        cmd += ["--cookies", cookie]
    cmd.append("https://www.bilibili.com/video/" + bvid)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    lines = [x for x in (r.stdout or "").strip().splitlines() if x.strip()]
    if lines and os.path.isfile(lines[-1].strip()):
        return lines[-1].strip()
    guess = os.path.join(dest_dir, bvid + ".mp4")
    return guess if os.path.isfile(guess) else None
