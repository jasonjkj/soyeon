#!/usr/bin/env python3
"""profile.py — 档案 / 渠道 CLI。python3 scripts/profile.py --channels"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import bff  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(prog="soyeon-profile")
    ap.add_argument("--channels", action="store_true")
    ap.add_argument("--grabable", default=None)
    a = ap.parse_args(argv)
    if a.channels or a.grabable:
        data = bff.channels(grabable=a.grabable)
    else:
        data = bff.profile()
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
