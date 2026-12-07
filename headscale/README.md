# Headscale 与共享 Caddy

2026-12-07 从 Vultr 读回，Headscale、Headplane 均为 `inactive`、`disabled`。共享 `headscale-ingress.service` 正在运行，管理自有域名的 MCP HTTPS 入口以及过渡期的回环兼容路由。 [Vultr Caddy 入口](../ingress/README.md)

- 保留已安装的控制服务及面板数据。 [现有服务启停与检查](安装与管理教程.md#service-lifecycle)
- 旧版 Headscale、FastMCP 共用 ngrok 的安装方案、重建脚本及启停补丁已归档。 [原方案与验收](archive/shared-ngrok/README.md) · [原安装与管理教程](archive/shared-ngrok/安装与管理教程.md) · [来源与固定版本](archive/shared-ngrok/sources.md)
- Headplane 拉包与镜像校验脚本沿用原位置。 [安装脚本](install-headplane.sh) · [提取与校验工具](fetch-headplane-app.py)
