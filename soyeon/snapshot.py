"""snapshot.py — 视频抽帧（ffmpeg）→ cache/frames/。"""
from __future__ import annotations

import os
import subprocess

FFMPEG = os.environ.get("SOYEON_FFMPEG") or "ffmpeg"
FFPROBE = os.environ.get("SOYEON_FFPROBE") or "ffprobe"


def duration(path):
    try:
        r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nw=1:nk=1", path],
                           capture_output=True, text=True, timeout=30)
        return float((r.stdout or "0").strip() or 0)
    except Exception:
        return 0.0


def timestamps(dur, n, skip_head):
    dur = max(float(dur or 0), 0.1)
    start = min(float(skip_head or 0), dur * 0.5)
    span = dur - start
    if span <= 0:
        return [start]
    return [start + span * (i + 0.5) / max(int(n), 1) for i in range(max(int(n), 1))]


def _extract_one(video, ts, out, quality=2):
    try:
        r = subprocess.run([FFMPEG, "-y", "-ss", "%.3f" % ts, "-i", video,
                            "-frames:v", "1", "-q:v", str(quality), out],
                           capture_output=True, text=True, timeout=60)
    except Exception:
        return False
    return r.returncode == 0 and os.path.isfile(out) and os.path.getsize(out) > 0


def shrink(path, max_bytes):
    if not max_bytes or os.path.getsize(path) <= max_bytes:
        return path
    tmp = path + ".tmp.jpg"
    try:
        r = subprocess.run([FFMPEG, "-y", "-i", path, "-vf", "scale=iw*0.5:ih*0.5",
                            "-q:v", "4", tmp], capture_output=True, text=True, timeout=60)
    except Exception:
        return path
    if r.returncode == 0 and os.path.isfile(tmp):
        os.replace(tmp, path)
    return path


def extract(video, frames_dir, bvid, n=3, skip_head=2, max_bytes=2097152, quality=2):
    if not video or not os.path.isfile(video):
        return []
    os.makedirs(frames_dir, exist_ok=True)
    dur = duration(video)
    out = []
    for ts in timestamps(dur, n, skip_head):
        dst = os.path.join(frames_dir, "frame-%s-%d.jpg" % (bvid, int(ts)))
        if not os.path.isfile(dst) and not _extract_one(video, ts, dst, quality):
            continue
        if os.path.isfile(dst):
            shrink(dst, max_bytes)
            out.append(dst)
    return out


def extract_many(videos, frames_dir, n=3, skip_head=2, max_bytes=2097152, quality=2):
    got = []
    for v in videos or []:
        bvid = os.path.splitext(os.path.basename(v))[0]
        got.extend(extract(v, frames_dir, bvid, n=n, skip_head=skip_head,
                           max_bytes=max_bytes, quality=quality))
    return got
