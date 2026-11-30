# soyeon

昭妍（So Yeon / 정소연 / 꽃빵）真人素材 Skill：**本地库 → B 站抓取 / BV 直下 → 抽帧 → 渠道链接**。纯资源，无生成。

## 安装

```bash
pip install "soyeon @ git+https://github.com/jasonjkj/soyeon.git@v0.1.0"
# 或开发
pip install -e ".[dev]"
```

依赖：`agent-utils`、`PyYAML`；运行时外部命令 `yt-dlp`、`ffmpeg`。

## 用法

```bash
soyeon-bff "要一段昭妍的视频"
soyeon-bff "她最新的"
soyeon-profile --channels
```

输出：`MEDIA:<路径>` / `LINK:<url>` / `NO_GOOD`。

```python
from soyeon import bff, load_config
lines, rc = bff.send_asset("video", mode="local")
```

## 配置

碎片：

| 文件 | 内容 |
|---|---|
| `soyeon/config/dirs.example.yaml` | 目录 |
| `soyeon/config/providers.example.yaml` | chain / providers / snapshot |
| `soyeon/config/config.example.yaml` | 装配（version / intent） |

覆盖：`soyeon/config/config.yaml`（gitignore）或 `$SOYEON_HOME/config.yaml` → `SOYEON_CONFIG` → `SOYEON_*`。

| 变量 | 用途 |
|---|---|
| `SOYEON_HOME` | 运行态根（缺省 `$HERMES_HOME/soyeon`，否则包旁 `.runtime/soyeon`） |
| `SOYEON_BILI_COOKIE` | **唯一** cookie 来源：jar 路径或 Netscape 内容 |
| `SOYEON_PHOTO_DIR` 等 | 单目录覆盖 |
| `SOYEON_CONFIG` | 额外 YAML/JSON |

无 cookie 仍可搜/下 480P；1080P 需 cookie。B 站直连，不要挂代理。

## 边界

- 须带昭妍称呼才触发；不带名字的「模特图」不在本包职责。
- 素材与 cookie 永不入库。
