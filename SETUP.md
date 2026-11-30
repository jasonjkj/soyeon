# soyeon · 配置速查

## 分层

```
dirs.example.yaml + providers.example.yaml + config.example.yaml
  → config.yaml（本机，不入库）或 $SOYEON_HOME/config.yaml
  → SOYEON_CONFIG
  → SOYEON_* 环境变量
```

## env

| 变量 | 用途 | 缺省 |
|---|---|---|
| `SOYEON_HOME` | 运行态根 | `$HERMES_HOME/soyeon`（否则包旁 `.runtime/soyeon`） |
| `SOYEON_BILI_COOKIE` | cookie 路径或内容 | 无（480P） |
| `SOYEON_CONFIG` | 额外覆盖文件 | — |
| `SOYEON_PHOTO_DIR` 等 | 单目录 | 见 dirs.example |

```bash
export SOYEON_BILI_COOKIE=~/secrets/bili.txt   # 或直接塞 Netscape 内容
soyeon-bff "昭妍最新视频"
```

外部命令：`yt-dlp`、`ffmpeg`。B 站直连，不要挂代理。
