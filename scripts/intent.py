"""intent.py — 词表机械意图匹配（stdlib-only，Skill 下载即用）。"""
from __future__ import annotations


def _hit(text: str, keywords: list, mode: str) -> bool:
    if mode == "exact":
        t = text.strip()
        return any(t == k for k in keywords)
    if mode == "prefix":
        return any(text.startswith(k) for k in keywords)
    return any(k in text for k in keywords)


def match_intent(text, rules):
    t = text or ""
    if not t:
        return None
    for rule in rules or []:
        kws = rule.get("keywords") or []
        if not kws:
            continue
        if not _hit(t, kws, rule.get("match", "contains")):
            continue
        exc = rule.get("exclude") or []
        if any(e in t for e in exc):
            continue
        return rule
    return None
