#!/usr/bin/env python3
"""Skill 统一入口别名 → send.main（与 realphoto/roundtable 的 enter 命名对齐）。

用法:
  python3 scripts/enter.py "<用户原话>"
"""
from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))


def main(argv=None) -> int:
    from send import main as send_main
    return send_main(argv)


if __name__ == "__main__":
    sys.exit(main())
