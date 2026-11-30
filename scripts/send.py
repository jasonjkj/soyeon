#!/usr/bin/env python3
"""send.py — 意图解析 + BFF。Skill 入口：python3 scripts/send.py "<原话>"。"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import bff  # noqa: E402
from intent import match_intent  # noqa: E402

WORDS = _HERE.parent / "data" / "intent-words.json"
BV_RE = re.compile(r"BV[0-9A-Za-z]{10}")

NAMES = ("昭妍", "昭颜", "朝颜", "So Yeon", "Soyeon", "소연", "꽃빵", "GgotBbang",
         "GGotBBang", "郑昭妍", "赵妍", "赵燕", "赵艳", "赵彦", "赵炎", "招妍", "招燕",
         "昭燕", "朝燕", "照妍", "兆妍", "妍妍", "妍",
         "她", "他", "这位", "那姑娘", "那个小姐姐", "那位网红", "那位模特")


def _words():
    try:
        with open(WORDS, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


def parse(text):
    if not any(n in (text or "") for n in NAMES):
        return None
    m = BV_RE.search(text or "")
    if m:
        return {"action": "video", "mode": "direct", "bvid": m.group(0)}
    data = _words()
    rule = match_intent(text, data.get("rules") or [])
    action = rule.get("action") if rule else None
    is_fallback = bool(rule and rule.get("fallback"))
    mode = "auto"
    for m, words in (data.get("modes") or {}).items():
        if any(w in text for w in words):
            mode = m
            break
    if is_fallback and mode != "auto":
        action = "photo" if mode == "frame" else "video"
    if action is None:
        if mode == "frame":
            action = "photo"
        elif mode in ("remote", "local", "bundled"):
            action = "video"
        else:
            return None
    return {"action": action, "mode": mode}


def classify(text):
    r = parse(text)
    return r["action"] if r else None


def send(action, mode="auto", limit=None, order=None, cfg=None):
    lines, code = bff.send_asset(action, mode=mode, limit=limit, order=order, cfg=cfg)
    for ln in lines:
        print(ln)
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(prog="soyeon-send")
    ap.add_argument("text", help="原话")
    a = ap.parse_args(argv)
    p = parse(a.text)
    if not p:
        print("NO_GOOD 未识别意图（可试：要一段昭妍的视频 / 一套她的图 / 她的社交信息 / 最新 / 本地）",
              file=sys.stderr)
        return 1
    order = "pubdate" if p["mode"] == "remote" else None
    if p["mode"] == "direct":
        path = bff.download_bv(p["bvid"])
        if path:
            print("MEDIA:%s" % path)
            return 0
        print("NO_GOOD 下载失败（BV=%s）" % p["bvid"], file=sys.stderr)
        return 1
    return send(p["action"], mode=p["mode"], order=order)


if __name__ == "__main__":
    sys.exit(main())
