# soyeon

昭妍（So Yeon）真人素材 **Skill**：**克隆即可用**，不必 pip 打包。

```text
skills/soyeon/          ← git clone 到这里
  SKILL.md              ← agent 读这个
  scripts/send.py       ← 唯一执行入口
  config/               ← YAML 碎片 + 本机 config.yaml
  data/                 ← 意图词表 / 档案
```

## 30 秒上手

```bash
git clone https://github.com/jasonjkj/soyeon.git skills/soyeon
python3 skills/soyeon/scripts/send.py "要一段昭妍的视频"
python3 skills/soyeon/scripts/profile.py --channels
```

可选：`pip install pyyaml`（读 YAML 配置）；`yt-dlp` + `ffmpeg`（B 站/抽帧）。

## 输出

`MEDIA:<路径>` / `LINK:<url>` / `NO_GOOD` —— agent 须原样抄进回复。

## 配置 / env

见 [SKILL.md](SKILL.md) 与 [SETUP.md](SETUP.md)。Cookie：`SOYEON_BILI_COOKIE`。

## 许可

MIT
