# AGENTS.md — soyeon

公开 Skill 包：昭妍（So Yeon）真人素材域。

## 红线

1. **密钥不入库**：B 站 cookie 只走环境变量 `SOYEON_BILI_COOKIE`；禁止把 cookie 文件或真值写入仓库。
2. **素材不入库**：本地图/视频/下载缓存只在运行态目录（`SOYEON_HOME`）。
3. **默认公开**：本仓可公开；无私仓/公仓双轨。
4. **仓内路径**：文档只用相对路径或 `~/...`，禁止本机绝对路径。

## 配置

`config/dirs.example.yaml` + `providers.example.yaml` + `config.example.yaml` →
本机 `config/config.yaml`（gitignore）→ `SOYEON_CONFIG` → `SOYEON_*` env。
