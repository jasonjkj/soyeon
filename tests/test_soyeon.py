"""soyeon 域测试：意图解析 / 三模式 / 索引验重 / B站工具 / 抽帧 / 档案出口 / 配置。

跑法：python3 -m pytest tests/test_soyeon.py -q
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

import sys, os
SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPTS)
import bff, bilibili, config, index, snapshot, send, profile as profile_cli


# ---------- helpers ----------
def _mkcfg(tmp_path, **over):
    base = tmp_path
    paths = {}
    for key in ("photo", "video", "bili", "cache", "frames"):
        p = base / key
        p.mkdir(parents=True, exist_ok=True)
        paths[key] = str(p)
    idx = str(base / "index.json")
    dirs = {"local_photo": paths["photo"], "local_video": paths["video"],
            "download": paths["bili"], "cache": paths["cache"],
            "frames": paths["frames"], "index": idx}
    cfgp = base / "config.json"
    cfgp.write_text(json.dumps({"dirs": dirs, **over}), encoding="utf-8")
    cfg = config.load_config(str(cfgp))
    return cfg, paths, cfgp


def _put(d, name, data=b"x"):
    with open(os.path.join(d, name), "wb") as f:
        f.write(data)
    return os.path.join(d, name)


def _mkvideo(path, seconds=4):
    subprocess.run([snapshot.FFMPEG, "-y", "-f", "lavfi",
                    "-i", "testsrc=duration=%d:size=320x240:rate=10" % seconds,
                    "-pix_fmt", "yuv420p", path],
                   capture_output=True, timeout=60)
    return path


# ---------- 意图解析 ----------
class TestParse:
    def test_video(self):
        assert send.parse("要一段昭妍的视频") == {"action": "video", "mode": "auto"}

    def test_mp4(self):
        assert send.classify("要一段她的mp4") == "video"

    def test_photo(self):
        assert send.classify("要一套他的图") == "photo"

    def test_latest_is_remote_video(self):
        assert send.parse("她最新的") == {"action": "video", "mode": "remote"}

    def test_bilibili_word_remote(self):
        assert send.parse("去B站搜昭妍")["mode"] == "remote"

    def test_local_mode(self):
        assert send.parse("要一段昭妍本地的视频")["mode"] == "local"

    def test_bundled_mode(self):
        # 强制「自带」= 只发 video/ 那 4 条
        assert send.parse("要一段昭妍自带的视频")["mode"] == "bundled"
        assert send.parse("昭妍那四个视频")["mode"] == "bundled"
        assert send.parse("来昭妍原始的素材")["mode"] == "bundled"
        assert send.parse("来昭妍原始的素材")["action"] == "video"
        assert send.classify("昭妍") == "info"          # 纯称呼仍走渠道，不误伤

    def test_frame_mode(self):
        assert send.parse("昭妍视频里的图") == {"action": "photo", "mode": "frame"}

    def test_bv_direct(self):
        p = send.parse("昭妍这段 BV1eX4y1w7Gf")
        assert p == {"action": "video", "mode": "direct", "bvid": "BV1eX4y1w7Gf"}
        assert send.parse("BV1eX4y1w7Gf") is None   # 仍须带昭妍名字

    def test_info(self):
        assert send.classify("她的社交信息") == "info"

    def test_none_no_name(self):
        assert send.classify("今天天气怎么样") is None
        assert send.classify("来5张韩国模特图片") is None
        assert send.classify("真人照片") is None

    def test_video_excludes_image_words(self):
        # 「视频」+「图」→ 不得判成 video
        assert send.classify("她的视频截图") != "video"

    def test_loose_nickname_only(self):
        assert send.classify("昭妍") == "info"

    def test_homophone_nickname(self):
        assert send.classify("昭颜") == "info"

    def test_name_with_photo(self):
        assert send.classify("来5张昭妍的图片") == "photo"

    def test_voice_variant_zhaoyan(self):
        # 语音识别把「昭妍」听成「赵妍/赵燕/赵艳」等 → 也必须触发（2026-10-20 用户反馈难打）
        assert send.classify("赵妍") == "info"
        assert send.classify("要赵燕的视频") == "video"
        assert send.classify("要赵艳的图") == "photo"
        assert send.parse("招妍") == {"action": "info", "mode": "auto"}
        assert send.classify("昭燕") == "info"
        assert send.classify("赵彦") == "info"
        assert send.classify("照妍") == "info"
        assert send.parse("朝燕") == {"action": "info", "mode": "auto"}
        assert send.classify("要赵炎的图") == "photo"

    def test_short_nickname(self):
        # 好打简写：妍妍落 info；「妍的视频」→ video；纯「妍」不落 info（防误伤）
        assert send.parse("妍妍") == {"action": "info", "mode": "auto"}
        assert send.classify("妍的视频") == "video"
        assert send.classify("妍") is None

    def test_pronoun_latest(self):
        # 「她」最简触发（门槛早已含）：语音/打字都零成本
        assert send.parse("她最新的视频")["action"] == "video"
        assert send.parse("她最新的视频")["mode"] == "remote"


# ---------- 配置 ----------
class TestConfig:
    def test_dirs_from_config(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        assert cfg["dirs"]["local_photo"] == paths["photo"]
        assert cfg["dirs"]["index"].endswith("index.json")

    def test_env_dir_override(self, tmp_path, monkeypatch):
        cfg, paths, cfgp = _mkcfg(tmp_path)
        monkeypatch.setenv("SOYEON_CONFIG", str(cfgp))
        monkeypatch.setenv("SOYEON_PHOTO_DIR", str(tmp_path / "alt"))
        assert config.load_config()["dirs"]["local_photo"] == str(tmp_path / "alt")

    def test_verify_default_off(self):
        assert config.DEFAULT["providers"]["bilibili"]["options"]["verify"]["enabled"] is False

    def test_broken_config_falls_back(self, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        cfg = config.load_config(str(bad))
        assert cfg["dirs"]["local_photo"].endswith("photo")

    def test_override_yaml_wins(self, tmp_path, monkeypatch):
        """config.override.yaml 只改差异，盖过 config.yaml。"""
        monkeypatch.delenv("SOYEON_CONFIG", raising=False)
        monkeypatch.delenv("HERMES_HOME", raising=False)
        monkeypatch.setenv("SOYEON_HOME", str(tmp_path / "home"))
        cfg_dir = Path(config.SKILL_ROOT) / "config"
        # 用临时 skill 根：把 SKILL_ROOT 指到 tmp 并写分层文件
        skill = tmp_path / "skill"
        (skill / "config").mkdir(parents=True)
        monkeypatch.setattr(config, "SKILL_ROOT", skill)
        (skill / "config" / "config.yaml").write_text(
            "intent:\n  remote_words: [旧词]\n", encoding="utf-8")
        (skill / "config" / "config.override.yaml").write_text(
            "intent:\n  remote_words: [新词]\n", encoding="utf-8")
        cfg = config.load_config()
        assert cfg["intent"]["remote_words"] == ["新词"]
        assert cfg["chain"] == ["local", "bilibili"]  # 未覆盖键保留 DEFAULT

    # ---- B站 cookie 三来源（env > config 路径） ----
    def test_cookie_env_filepath(self, tmp_path, monkeypatch):
        jar = tmp_path / "bili.txt"
        jar.write_text("# jar\n", encoding="utf-8")
        monkeypatch.setenv("SOYEON_BILI_COOKIE", str(jar))
        assert config.resolve_cookie_path() == str(jar)

    def test_cookie_env_content_written_to_cache(self, tmp_path, monkeypatch):
        _, paths, cfgp = _mkcfg(tmp_path)
        monkeypatch.setenv("SOYEON_CONFIG", str(cfgp))
        monkeypatch.setenv(
            "SOYEON_BILI_COOKIE",
            "# Netscape HTTP Cookie File\n"
            ".bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\tx\n")
        p = config.resolve_cookie_path()
        assert p.endswith("bili-cookie.txt") and os.path.isfile(p)

    def test_cookie_none_when_no_env(self, monkeypatch):
        monkeypatch.delenv("SOYEON_BILI_COOKIE", raising=False)
        assert config.resolve_cookie_path() is None

    def test_cookie_config_file_ignored(self, tmp_path, monkeypatch):
        # cookie 只认 env；config 里的 cookie_file 不再生效
        _, _, cfgp = _mkcfg(tmp_path)
        custom = tmp_path / "myjar.txt"
        custom.write_text("# jar\n", encoding="utf-8")
        monkeypatch.setenv("SOYEON_CONFIG", str(cfgp))
        monkeypatch.delenv("SOYEON_BILI_COOKIE", raising=False)
        data = json.loads(cfgp.read_text(encoding="utf-8"))
        data.setdefault("providers", {}).setdefault("bilibili", {}).setdefault(
            "options", {})["cookie_file"] = str(custom)
        cfgp.write_text(json.dumps(data), encoding="utf-8")
        assert config.resolve_cookie_path() is None


# ---------- 索引 ----------
class TestIndex:
    def test_add_and_query(self, tmp_path):
        p = str(tmp_path / "index.json")
        assert index.add_entry(p, {"id": "bv:BV1", "kind": "video", "src": "bilibili"})
        assert index.has_bvid(p, "BV1")
        assert not index.add_entry(p, {"id": "bv:BV1"})  # 幂等
        assert index.cached_bvids(p) == {"BV1"}

    def test_init_local_videos(self, tmp_path):
        vdir = tmp_path / "video"
        vdir.mkdir()
        _put(str(vdir), "a.mp4", b"hello")
        p = str(tmp_path / "index.json")
        assert index.init_local_videos(p, str(vdir)) == 1
        assert index.init_local_videos(p, str(vdir)) == 0  # 幂等
        e = index.entries(p)[0]
        assert e["id"].startswith("local:") and e["src"] == "local"

    def test_sha_dedup(self, tmp_path):
        f = tmp_path / "v.mp4"
        f.write_bytes(b"same")
        p = str(tmp_path / "index.json")
        sha = index.sha256_file(str(f))
        index.add_entry(p, {"id": "local:" + sha})
        assert index.has_sha(p, sha)


# ---------- B站工具 ----------
class TestBilibili:
    def test_dur_seconds(self):
        assert bilibili.dur_seconds("3:0") == 180
        assert bilibili.dur_seconds("1:02:03") == 3723
        assert bilibili.dur_seconds("bad") == 0

    def test_clean_title(self):
        assert bilibili.clean_title("<em>꽃빵</em> 日常") == "꽃빵 日常"

    def test_filter_cached(self):
        cands = [{"bvid": "BV1"}, {"bvid": "BV2"}]
        assert [c["bvid"] for c in bilibili.filter_cached(cands, {"BV1"})] == ["BV2"]

    def test_rank_prefers_up_and_new(self):
        cands = [{"bvid": "a", "author": "其他", "pubdate": 999},
                 {"bvid": "b", "author": "白名单", "pubdate": 1}]
        got = [c["bvid"] for c in bilibili.rank(cands, ["白名单"])]
        assert got[0] == "b"

    def test_pick_res(self):
        assert bilibili.pick_res("auto", has_cookie=False) == 480
        assert bilibili.pick_res("auto", has_cookie=True) == 1080
        assert bilibili.pick_res("480", has_cookie=True) == 480
        assert bilibili.pick_res("1080", has_cookie=False) == 1080

    def test_search_network_tolerant(self, monkeypatch):
        monkeypatch.setattr(bilibili, "_json_get", lambda *a, **k: (_ for _ in ()).throw(OSError))
        assert bilibili.search("x") == []


# ---------- 抽帧 ----------
class TestSnapshot:
    def test_timestamps(self):
        ts = snapshot.timestamps(100, 3, 10)
        assert len(ts) == 3 and all(10 <= t <= 100 for t in ts)

    def test_extract_frames(self, tmp_path):
        v = _mkvideo(str(tmp_path / "v.mp4"))
        frames = snapshot.extract(v, str(tmp_path / "frames"), "BVx", n=3, skip_head=1)
        assert len(frames) == 3
        assert all(os.path.basename(f).startswith("frame-BVx-") for f in frames)

    def test_extract_missing_video(self, tmp_path):
        assert snapshot.extract(str(tmp_path / "nope.mp4"), str(tmp_path / "f"), "BVx") == []

    def test_shrink_only_when_large(self, tmp_path):
        v = _mkvideo(str(tmp_path / "v.mp4"))
        frames = snapshot.extract(v, str(tmp_path / "frames"), "BVs", n=1,
                                  skip_head=1, max_bytes=1)  # 阈值 1 字节 → 触发缩放
        assert frames and os.path.getsize(frames[0]) > 0


# ---------- 档案出口 ----------
class TestProfile:
    def test_profile_fields(self):
        p = bff.profile()
        assert p["nickname"] == "昭妍"
        assert p["aliases"] and isinstance(p["facts"], dict) and p["channels"]

    def test_channels_filter(self):
        ch = bff.channels(grabable="video")
        assert ch and all("video" in (c.get("grabable") or "") for c in ch)

    def test_profile_cli(self, capsys):
        assert profile_cli.main(["--channels"]) == 0
        out = capsys.readouterr().out
        assert out.strip().startswith("[") or "url" in out


# ---------- 三模式交付 ----------
class TestSendAsset:
    def test_info_links(self):
        lines, code = bff.send_asset("info")
        assert code == 0 and any(x.startswith("LINK:") for x in lines)

    def test_video_local(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        _put(paths["video"], "a.mp4")
        lines, code = bff.send_asset("video", cfg=cfg)
        assert code == 0 and any(x.endswith("a.mp4") for x in lines)

    def test_video_bundled_only_excludes_cache(self, tmp_path, monkeypatch):
        # 自带 + 下载缓存都在 → bundled 模式只返回自带（不碰 bili/、不联网）
        cfg, paths, _ = _mkcfg(tmp_path)
        _put(paths["video"], "bundled.mp4")
        _put(paths["bili"], "cached.mp4")
        monkeypatch.setattr(bilibili, "search_multi",
                            lambda *a, **k: (_ for _ in ()).throw(AssertionError("不应联网")))
        res = bff.grab_video(bundled_only=True, limit=5, cfg=cfg)
        assert [os.path.basename(p) for p in res["videos"]] == ["bundled.mp4"]
        assert res["links"] == []

    def test_bundled_helper(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        _put(paths["video"], "v1.mp4")
        _put(paths["bili"], "c1.mp4")
        assert [os.path.basename(p) for p in bff.bundled_videos(cfg)] == ["v1.mp4"]
        assert len(bff.library_videos(cfg)) == 2   # 全库 = 自带 + 缓存

    def test_default_uses_full_library(self, tmp_path):
        # 默认（不说自带）→ 全库 = 自带 + 缓存（随机），缓存也能出现
        cfg, paths, _ = _mkcfg(tmp_path)
        for i in range(3):
            _put(paths["bili"], "c%d.mp4" % i)
        seen = set()
        for _ in range(20):
            res = bff.grab_video(limit=3, cfg=cfg)
            seen |= {os.path.basename(p) for p in res["videos"]}
        assert any(x.startswith("c") for x in seen)

    def test_download_prefers_h264(self, tmp_path, monkeypatch):
        # AV1 在 Windows 微信/系统播放器打不开 → 下载必须强制优先 H.264(avc1)
        captured = {}

        class R:
            returncode = 0
            stdout = ""
            stderr = ""

        def fake_run(cmd, **kw):
            captured["cmd"] = cmd
            return R()

        monkeypatch.setattr(bilibili.subprocess, "run", fake_run)
        bilibili.download("BV1test", str(tmp_path / "bili"))
        cmd = captured["cmd"]
        fmt = cmd[cmd.index("-f") + 1]
        assert "vcodec^=avc1" in fmt
        assert "res:" in " ".join(cmd)          # 短边画质排序仍在

    def test_video_threshold_and_download(self, tmp_path, monkeypatch):
        cfg, paths, _ = _mkcfg(tmp_path)
        monkeypatch.setattr(bilibili, "search_multi", lambda *a, **k: [
            {"bvid": "BVlong", "title": "long", "author": "u", "duration": 999, "pubdate": 2,
             "url": "u1"},
            {"bvid": "BVshort", "title": "short", "author": "lucas爱吃罐罐", "duration": 100,
             "pubdate": 1, "url": "u2"}])

        def fake_dl(bvid, dest, **k):
            return _put(dest, bvid + ".mp4")

        monkeypatch.setattr(bilibili, "download", fake_dl)
        res = bff.grab_video(force_remote=True, cfg=cfg)
        assert any(x.endswith("BVshort.mp4") for x in res["videos"])   # ≤180 → 文件
        assert any(c["bvid"] == "BVlong" for c in res["links"])        # >180 → 链接
        assert index.has_bvid(cfg["dirs"]["index"], "BVshort")         # 入索引

    def test_no_redownload_cached(self, tmp_path, monkeypatch):
        cfg, paths, _ = _mkcfg(tmp_path)
        index.add_entry(cfg["dirs"]["index"], {"id": "bv:BVdup"})
        monkeypatch.setattr(bilibili, "search_multi", lambda *a, **k: [
            {"bvid": "BVdup", "title": "t", "author": "u", "duration": 10, "pubdate": 1, "url": "u"}])
        called = []
        monkeypatch.setattr(bilibili, "download", lambda *a, **k: called.append(1))

        def fake_lib(cfg=None):
            return []  # 库空，逼走远程

        monkeypatch.setattr(bff, "library_videos", fake_lib)
        res = bff.grab_video(force_remote=True, cfg=cfg)
        assert called == [] and res["videos"] == []

    def test_photo_local(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        _put(paths["photo"], "p.jpg")
        lines, code = bff.send_asset("photo", cfg=cfg)
        assert code == 0 and any(x.endswith("p.jpg") for x in lines)

    def test_photo_empty_to_frames(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        _mkvideo(os.path.join(paths["video"], "v.mp4"))
        lines, code = bff.send_asset("photo", cfg=cfg)
        assert code == 0 and any("frame-" in x for x in lines)

    def test_photo_empty_no_video_to_links(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        lines, code = bff.send_asset("photo", cfg=cfg)
        assert code == 0 and all(x.startswith("LINK:") for x in lines)

    def test_photo_local_mode_no_frames(self, tmp_path):
        cfg, paths, _ = _mkcfg(tmp_path)
        _mkvideo(os.path.join(paths["video"], "v.mp4"))
        lines, code = bff.send_asset("photo", mode="local", cfg=cfg)
        assert all(not x.startswith("MEDIA:") or "frame-" not in x for x in lines)


class TestSendWiring:
    def test_send_video_local(self, tmp_path, capsys):
        cfg, paths, _ = _mkcfg(tmp_path)
        _put(paths["video"], "loc.mp4")
        assert send.send("video", cfg=cfg) == 0
        assert "MEDIA:" in capsys.readouterr().out

    def test_send_main_env_config(self, tmp_path, monkeypatch, capsys):
        cfg, paths, cfgp = _mkcfg(tmp_path)
        _put(paths["photo"], "p.jpg")
        monkeypatch.setenv("SOYEON_CONFIG", str(cfgp))
        assert send.main(["要一套昭妍的图"]) == 0
        assert "MEDIA:" in capsys.readouterr().out

    def test_send_main_unknown(self, capsys):
        assert send.main(["今天天气"]) == 1
