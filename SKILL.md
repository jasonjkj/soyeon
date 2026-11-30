---
name: soyeon
description: "昭妍（So Yeon / 정소연 / 꽃빵）真人素材域。当用户要「昭妍/昭颜/朝颜/So Yeon」的图、视频（MP4）、最新素材或社交信息时使用——必须带名字才触发。本地素材优先 → 库内视频抽帧 → B站抓最新 → 发渠道链接。"
required_environment_variables:
  - name: SOYEON_BILI_COOKIE
    optional: true
    help: "B 站 cookie（路径或 Netscape 内容）；不配仍可搜/下 480P"
    required_for: "B 站 1080P"
metadata:
  hermes:
    tags: [昭妍, SoYeon, soyeon, B站]
---

# soyeon

独立公开包。入口：

```bash
soyeon-bff "<原话>"
soyeon-profile --channels
```

配置见 [SETUP.md](SETUP.md) / [README.md](README.md)。cookie 只走 `SOYEON_BILI_COOKIE`。
