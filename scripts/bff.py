#!/usr/bin/env python3
"""bff.py — soyeon 域统一入口。"""
from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import bilibili  # noqa: E402
import config as cfg_mod  # noqa: E402
import index as index_mod  # noqa: E402
import snapshot as snapshot_mod  # noqa: E402

PROFILE = _HERE.parent / "data" / "profile.json"
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")
VID_EXTS = (".mp4", ".mov", ".webm", ".mkv")


def _profile_dict():
    try:
        with open(PROFILE, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


def profile():
    p = _profile_dict()
    return {
        "nickname": p.get("nickname"),
        "name": p.get("name"),
        "aliases": p.get("aliases", []),
        "facts": p.get("facts", {}),
        "channels": channels(),
    }


def channels(grabable=None):
    ch = _profile_dict().get("channels", [])
    if grabable:
        ch = [c for c in ch if grabable in (c.get("grabable") or "")]
    return ch


def _links_for(action):
    ch = _profile_dict().get("channels", [])
    if action == "info":
        return ch
    typ = "video" if action == "video" else "photo"
    return [c for c in ch if c.get("type") in (typ, "info")]


def _link_lines(links, n=6):
    return ["LINK:%s %s（%s）" % (c.get("url"), c.get("name"), c.get("grabable") or "")
            for c in links[:n]]


def _all(d, exts):
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d))
            if f.lower().endswith(exts) and os.path.isfile(os.path.join(d, f))]


def _pick(d, exts, n=1):
    cands = _all(d, exts)
    if not cands:
        return []
    return random.sample(cands, min(n, len(cands)))


def bundled_videos(cfg=None):
    c = cfg or cfg_mod.load_config()
    return sorted(_all(c["dirs"]["local_video"], VID_EXTS))


def library_videos(cfg=None):
    c = cfg or cfg_mod.load_config()
    d = c["dirs"]
    return sorted(_all(d["local_video"], VID_EXTS) + _all(d["download"], VID_EXTS))


def download_bv(bvid, quality=None, cfg=None):
    c = cfg or cfg_mod.load_config()
    opt = ((c.get("providers") or {}).get("bilibili") or {}).get("options") or {}
    return bilibili.download(
        bvid, c["dirs"]["download"],
        quality=quality or opt.get("quality") or "auto",
        cookie_file=cfg_mod.resolve_cookie_path(c),
    )


def grab_video(force_remote=False, force_local=False, bundled_only=False,
               limit=None, order=None, cfg=None):
    c = cfg or cfg_mod.load_config()
    d = c["dirs"]
    opt = (((c.get("providers") or {}).get("bilibili") or {}).get("options")) or {}
    lim = int(limit or opt.get("limit") or 3)
    pool = bundled_videos(c) if bundled_only else library_videos(c)
    videos, links = [], []
    mode = "local"
    if not force_remote and pool:
        videos = random.sample(pool, min(lim, len(pool)))
    need = lim - len(videos)
    bili_on = (bool((c.get("providers") or {}).get("bilibili", {}).get("enabled", True))
               and "bilibili" in (c.get("chain") or []))
    if need > 0 and not force_local and not bundled_only and bili_on:
        mode = "remote" if not videos else "hybrid"
        cands = bilibili.search_multi(opt.get("search_keywords") or [],
                                      pages=opt.get("pages") or 2,
                                      order=order or opt.get("sort") or "default")
        cands = bilibili.filter_cached(cands, index_mod.cached_bvids(d["index"]))
        cands = bilibili.rank(cands, opt.get("preferred_ups"))
        cookie = cfg_mod.resolve_cookie_path(c)
        max_sec = int(opt.get("max_seconds") or 180)
        for cd in cands:
            if need <= 0:
                break
            if cd.get("duration") and cd["duration"] > max_sec:
                links.append(cd)
                continue
            p = bilibili.download(cd["bvid"], d["download"],
                                  quality=opt.get("quality") or "auto", cookie_file=cookie)
            if not p:
                links.append(cd)
                continue
            sha = index_mod.sha256_file(p)
            if index_mod.has_sha(d["index"], sha):
                try:
                    os.remove(p)
                except OSError:
                    pass
                continue
            index_mod.add_entry(d["index"], {
                "id": "bv:" + cd["bvid"], "kind": "video", "src": "bilibili",
                "path": p, "sha256": sha, "title": cd.get("title", ""),
                "duration": cd.get("duration")})
            videos.append(p)
            need -= 1
    return {"videos": videos[:lim], "links": links, "mode": mode}


def snapshot(n=None, skip_head=None, cfg=None):
    c = cfg or cfg_mod.load_config()
    d = c["dirs"]
    s = c.get("snapshot") or {}
    return snapshot_mod.extract_many(
        library_videos(c), d["frames"],
        n=int(n or s.get("n") or 3),
        skip_head=int(skip_head if skip_head is not None else (s.get("skip_head") or 2)),
        max_bytes=s.get("max_bytes") or 2097152,
        quality=s.get("quality") or 2)


def send_asset(action, mode="auto", limit=None, order=None, cfg=None):
    c = cfg or cfg_mod.load_config()
    d = c["dirs"]
    if action == "info":
        links = _links_for("info")
        return (_link_lines(links), 0) if links else (["NO_GOOD"], 1)

    if action in ("video", "fresh"):
        if mode == "frame":
            mode = "auto"
        res = grab_video(force_remote=(mode == "remote"),
                         force_local=(mode == "local"),
                         bundled_only=(mode == "bundled"),
                         limit=limit, order=order, cfg=c)
        if res["videos"]:
            return ["MEDIA:%s" % p for p in res["videos"]], 0
        links = _links_for("video")
        return (_link_lines(links), 0) if links else (["NO_GOOD"], 1)

    photos = []
    if mode != "frame":
        photos = _pick(d["local_photo"], IMG_EXTS, limit or 3)
    if not photos and mode != "local":
        photos = snapshot(limit, None, cfg=c)[: (limit or 3)]
    if photos:
        return ["MEDIA:%s" % p for p in photos], 0
    links = _links_for("photo")
    return (_link_lines(links), 0) if links else (["NO_GOOD"], 1)
