---
name: soyeon
description: "昭妍（So Yeon / 정소연 / 꽃빵）真人素材。用户要「昭妍/昭颜/朝颜/So Yeon」的图、视频、最新素材或社交信息时使用——必须带名字。本地优先 → 抽帧 → B站 → 链接。不带名字的真人/模特请求不要用本 skill。"
required_environment_variables:
  - name: SOYEON_BILI_COOKIE
    optional: true
    help: "B 站 cookie（jar 路径或 Netscape 内容）；不配仍可 480P"
    required_for: "B 站 1080P"
metadata:
  hermes:
    tags: [昭妍, SoYeon, soyeon, B站]
---

# soyeon

**下载即用**（和 Superpowers 一样）：整仓放进宿主 `skills/soyeon/`，不用 pip 打包。

```bash
git clone https://github.com/jasonjkj/soyeon.git skills/soyeon
# 可选：pip install pyyaml   # 读 YAML 配置用；不装也能跑，只是缺 YAML 覆盖
```

## 入口（agent 只跑这个）

```bash
python3 skills/soyeon/scripts/enter.py "<用户原话>"   # 或 scripts/send.py
python3 skills/soyeon/scripts/profile.py --channels
```

输出协议（**原样**进最终回复）：

- `MEDIA:<绝对路径>`
- `LINK:<url> …`
- `NO_GOOD`（rc=1）

## 何时触发

| 原话 | 本 skill |
|---|---|
| 昭妍的视频 / 妍的图 / 她最新的 / So Yeon | ✅ |
| 赵妍/昭燕 等近音 + 图视频 | ✅ |
| 真人照片 / 模特图（无名字） | ❌ |
| 生成自拍 | ❌ |

模式词：最新|B站 → 远程；本地 → 不联网；自带|那四个 → 仅自带库；截图|抽帧 → 帧；`BV…` → 直下。

## 配置

```
example → config.yaml → local → override → SOYEON_CONFIG / SOYEON_*
```

本地只改差异：`config/config.override.yaml`（gitignore）。单独跑不必先建宿主树（缺省 `.runtime/`）。

```bash
export SOYEON_HOME=~/data/soyeon          # 可选；缺省 $HERMES_HOME/soyeon 或本 skill/.runtime
export SOYEON_BILI_COOKIE=~/secrets/bili.txt
```

cookie **只走 env**，永不入库。外部命令：`yt-dlp`、`ffmpeg`；B 站直连。

词表真源：`data/intent-words.json`（改词不改代码）。细节见 [SETUP.md](SETUP.md)。
