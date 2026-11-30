#!/usr/bin/env python3
"""config.py — Skill 配置（碎片 YAML + 本机覆盖 + env）。下载即用，不需 pip。

加载顺序（低→高，dict 深合并，list 整段替换）：
  DEFAULT
  ← config/dirs|providers|config.example.yaml
  ← config/config.yaml
  ← $SOYEON_HOME/config.yaml
  ← config/config.local.yaml → config/config.override.yaml
  ← SOYEON_CONFIG（显式路径）
  ← SOYEON_* env（目录单项）

B 站 cookie：只认 SOYEON_BILI_COOKIE。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
_ENV_HOME = "SOYEON_HOME"
_ENV_COOKIE = "SOYEON_BILI_COOKIE"
_ENV_DIRS = {
    "local_photo": "SOYEON_PHOTO_DIR",
    "local_video": "SOYEON_VIDEO_DIR",
    "download": "SOYEON_DOWNLOAD_DIR",
    "cache": "SOYEON_CACHE_DIR",
    "frames": "SOYEON_FRAMES_DIR",
    "index": "SOYEON_INDEX",
}

DEFAULT = {
    "schema": "soyeon-config/3",
    "dirs": {
        "local_photo": "${SOYEON_HOME}/photo",
        "local_video": "${SOYEON_HOME}/video",
        "download": "${SOYEON_HOME}/bili",
        "cache": "${SOYEON_HOME}/cache",
        "frames": "${SOYEON_HOME}/cache/frames",
        "index": "${SOYEON_HOME}/index.json",
    },
    "chain": ["local", "bilibili"],
    "providers": {
        "bilibili": {
            "enabled": True,
            "entry": "builtin:bilibili",
            "options": {
                "search_keywords": ["꽃빵", "GGotBBang"],
                "limit": 3,
                "pages": 2,
                "sort": "default",
                "preferred_ups": ["lucas爱吃罐罐"],
                "max_seconds": 180,
                "quality": "auto",
                "verify": {"enabled": False, "entry": "builtin:verify_profile"},
            },
        },
        "youtube": {"enabled": False, "entry": "", "options": {}},
    },
    "snapshot": {
        "enabled": True, "n": 3, "skip_head": 2, "quality": 2, "max_bytes": 2097152,
    },
    "intent": {
        "remote_words": ["最新", "抓", "搜", "B站"],
        "local_words": ["本地", "存的", "现有的"],
    },
}


def soyeon_home() -> str:
    """运行态根：SOYEON_HOME > 宿主 HERMES_HOME/soyeon（若有）> Skill 内 .runtime。"""
    env = os.environ.get(_ENV_HOME)
    if env:
        return os.path.expanduser(env)
    hermes = os.environ.get("HERMES_HOME")
    if hermes:
        return os.path.join(os.path.expanduser(hermes), "soyeon")
    # 单独跑 Skill：数据落本夹，不强制先建宿主树
    return str(SKILL_ROOT / ".runtime")


def _expand(value: str) -> str:
    home = soyeon_home()
    hermes = os.environ.get("HERMES_HOME") or os.path.dirname(home)
    raw = (
        str(value)
        .replace("${SOYEON_HOME}", home)
        .replace("${HERMES_HOME}", hermes)
    )
    return os.path.expanduser(raw)


def _resolve_dir(value: str) -> str:
    p = Path(_expand(value))
    if not p.is_absolute():
        p = SKILL_ROOT / p
    return str(p)


def _read(path: str | Path) -> dict:
    path = str(path)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            if path.lower().endswith((".yaml", ".yml")):
                try:
                    import yaml
                except ImportError:
                    return {}
                return yaml.safe_load(f) or {}
            return json.load(f) or {}
    except Exception:
        return {}


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def _candidate_paths(path: str | None = None) -> list[str]:
    if path:
        return [_expand(path)]
    cfg = SKILL_ROOT / "config"
    home = Path(soyeon_home())
    out = [
        str(cfg / "dirs.example.yaml"),
        str(cfg / "providers.example.yaml"),
        str(cfg / "config.example.yaml"),
        str(cfg / "config.yaml"),
        str(home / "config.yaml"),
        str(cfg / "config.local.yaml"),
        str(cfg / "config.local.yml"),
        str(home / "config.local.yaml"),
        str(cfg / "config.override.yaml"),
        str(cfg / "config.override.yml"),
        str(home / "config.override.yaml"),
    ]
    env = os.environ.get("SOYEON_CONFIG")
    if env:
        out.append(_expand(env))
    out.append(str(home / "config.json"))
    return out


def load_config(path: str | None = None) -> dict:
    over: dict = {}
    for p in _candidate_paths(path):
        over = _merge(over, _read(p))
    cfg = _merge(DEFAULT, over)
    d = dict(cfg.get("dirs") or {})
    for k, v in DEFAULT["dirs"].items():
        d.setdefault(k, v)
    for k, env in _ENV_DIRS.items():
        v = os.environ.get(env)
        if v:
            d[k] = v
    cfg["dirs"] = {k: _resolve_dir(v) for k, v in d.items()}
    cfg["_config_path"] = path or os.environ.get("SOYEON_CONFIG") or ""
    cfg["_soyeon_home"] = soyeon_home()
    return cfg


def dirs(cfg: dict | None = None) -> dict:
    return (cfg or load_config())["dirs"]


def ensure_dirs(cfg: dict | None = None) -> dict:
    c = cfg or load_config()
    for k in ("local_photo", "local_video", "download", "cache", "frames"):
        os.makedirs(c["dirs"][k], exist_ok=True)
    return c["dirs"]


def resolve_cookie_path(cfg: dict | None = None) -> str | None:
    c = cfg or load_config()
    d = c["dirs"]
    env = os.environ.get(_ENV_COOKIE)
    if not env:
        return None
    e = _expand(env)
    if os.path.isfile(e):
        return e
    if ("\\n" in env) or ("\t" in env) or ("\n" in env) or ("SESSDATA=" in env):
        os.makedirs(d["cache"], exist_ok=True)
        content = env.replace("\\n", "\n")
        path = os.path.join(d["cache"], "bili-cookie.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content if content.endswith("\n") else content + "\n")
        return path
    return e
