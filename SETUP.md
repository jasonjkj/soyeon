# soyeon · 配置

## 下载即用

```bash
git clone https://github.com/jasonjkj/soyeon.git skills/soyeon
python3 skills/soyeon/scripts/send.py "昭妍社交信息"
```

## 分层（低→高，深合并）

```
DEFAULT
  → config/*example.yaml
  → config/config.yaml（本机，不入库）
  → $SOYEON_HOME/config.yaml
  → config/config.local.yaml
  → config/config.override.yaml（只写差异）
  → SOYEON_CONFIG
  → SOYEON_*
```

| 变量 | 用途 | 缺省 |
|---|---|---|
| `SOYEON_HOME` | 运行态根 | `$HERMES_HOME/soyeon`（若有）或 skill 内 `.runtime` |
| `SOYEON_BILI_COOKIE` | cookie 路径或内容 | 无（480P） |
| `SOYEON_PHOTO_DIR` 等 | 单目录 | 见 dirs.example |

YAML 需要 `PyYAML`；不装则跳过 YAML 文件，仍可用 DEFAULT + env。

外部：`yt-dlp`、`ffmpeg`；B 站直连。
