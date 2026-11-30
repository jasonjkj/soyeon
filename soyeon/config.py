"""config.py — soyeon 配置（碎片 YAML + 本机覆盖 + env）。

加载顺序（后者覆盖前者）：
  DEFAULT
  ← dirs.example.yaml
  ← providers.example.yaml
  ← config.example.yaml
  ← config/config.yaml（包旁或 SOYEON_HOME，gitignore）
  ← SOYEON_CONFIG
  ← SOYEON_* 环境变量

B 站 cookie：**只认** `SOYEON_BILI_COOKIE`（已存在文件路径，或 Netscape 内容）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import yaml

PKG_ROOT = Path(__file__).resolve().parent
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
        "enabled": True,
        "n": 3,
        "skip_head": 2,
        "quality": 2,
        "max_bytes": 2097152,
    },
    "intent": {
        "remote_words": ["最新", "抓", "搜", "B站"],
        "local_words": ["本地", "存的", "现有的"],
    },
}


def soyeon_home() -> str:
    """运行态根：SOYEON_HOME > HERMES_HOME/soyeon > 包旁 .runtime/soyeon。"""
    env = os.environ.get(_ENV_HOME)
    if env:
        return os.path.expanduser(env)
    hermes = os.environ.get("HERMES_HOME")
    if hermes:
        return os.path.join(os.path.expanduser(hermes), "soyeon")
    return str(PKG_ROOT.parent / ".runtime" / "soyeon")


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
        p = PKG_ROOT.parent / p
    return str(p)


def _read(path: str | Path) -> dict:
    path = str(path)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            if path.lower().endswith((".yaml", ".yml")):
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


def _fragment_paths() -> list[str]:
    cfg_dir = PKG_ROOT / "config"
    return [
        str(cfg_dir / "dirs.example.yaml"),
        str(cfg_dir / "providers.example.yaml"),
        str(cfg_dir / "config.example.yaml"),
        str(cfg_dir / "config.yaml"),
        str(Path(soyeon_home()) / "config.yaml"),
    ]


def _candidate_paths(path: str | None = None) -> list[str]:
    if path:
        return [_expand(path)]
    out = list(_fragment_paths())
    env = os.environ.get("SOYEON_CONFIG")
    if env:
        out.append(_expand(env))
    # 兼容旧宿主：SOYEON_HOME/config.json
    out.append(os.path.join(soyeon_home(), "config.json"))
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
    """仅 env `SOYEON_BILI_COOKIE`：已存在文件 → 用该路径；否则当内容写入 cache。"""
    c = cfg or load_config()
    d = c["dirs"]
    env = os.environ.get(_ENV_COOKIE)
    if not env:
        return None
    e = _expand(env)
    if os.path.isfile(e):
        return e
    # 内容形态：含换行/制表符（Netscape）或显式 SESSDATA=
    if ("\\n" in env) or ("\t" in env) or ("\n" in env) or ("SESSDATA=" in env):
        os.makedirs(d["cache"], exist_ok=True)
        content = env.replace("\\n", "\n")
        path = os.path.join(d["cache"], "bili-cookie.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content if content.endswith("\n") else content + "\n")
        return path
    # 当作路径但文件尚不存在 → 仍返回展开路径（下载侧会判无文件）
    return e
