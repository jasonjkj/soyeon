"""index.py — 缓存索引（只记有本地文件的视频）+ 验重。"""
from __future__ import annotations

import hashlib
import json
import os
import time

SCHEMA = "soyeon-index/1"
VID_EXTS = (".mp4", ".mov", ".webm", ".mkv")


def load(path):
    if not path or not os.path.isfile(path):
        return {"schema": SCHEMA, "cached": []}
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f) or {}
        d.setdefault("schema", SCHEMA)
        if not isinstance(d.get("cached"), list):
            d["cached"] = []
        return d
    except Exception:
        return {"schema": SCHEMA, "cached": []}


def save(path, data):
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def entries(path):
    return load(path).get("cached", [])


def cached_ids(path):
    return {e.get("id") for e in entries(path) if e.get("id")}


def cached_bvids(path):
    return {i.split(":", 1)[1] for i in cached_ids(path) if i.startswith("bv:")}


def has_bvid(path, bvid):
    return ("bv:" + bvid) in cached_ids(path)


def has_sha(path, sha):
    return ("local:" + sha) in cached_ids(path)


def add_entry(path, entry):
    eid = entry.get("id")
    if not eid:
        return False
    d = load(path)
    if eid in {e.get("id") for e in d["cached"]}:
        return False
    entry.setdefault("added_at", _now())
    d["cached"].append(entry)
    save(path, d)
    return True


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def init_local_videos(path, video_dir, exts=VID_EXTS):
    n = 0
    if not os.path.isdir(video_dir):
        return 0
    for f in sorted(os.listdir(video_dir)):
        if not f.lower().endswith(exts):
            continue
        p = os.path.join(video_dir, f)
        if not os.path.isfile(p):
            continue
        sha = sha256_file(p)
        if add_entry(path, {"id": "local:" + sha, "kind": "video", "src": "local",
                            "path": p, "sha256": sha}):
            n += 1
    return n
