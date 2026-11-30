"""profile_cli.py — 档案 / 渠道 CLI。console: soyeon-profile"""
from __future__ import annotations

import argparse
import json
import sys

from soyeon import bff


def main(argv=None):
    ap = argparse.ArgumentParser(prog="soyeon-profile")
    ap.add_argument("--channels", action="store_true", help="仅输出渠道清单")
    ap.add_argument("--grabable", default=None, help="按可抓性过滤渠道")
    a = ap.parse_args(argv)
    if a.channels or a.grabable:
        data = bff.channels(grabable=a.grabable)
    else:
        data = bff.profile()
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
