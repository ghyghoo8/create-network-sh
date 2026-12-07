# 搭建专属网络

* Vultr 公网 MCP 入口 `mcp.aojiang.online` 的 Caddy 配置、systemd 单元和恢复步骤见[入口部署手册](./ingress/README.md)。[生产回执](./ingress/production-2026-12-07.md)记录已发布的路由、证书和客户端验收进度。

* Headscale 部署、客户端接入与 Headplane 管理：[安装与管理教程](./headscale/安装与管理教程.md)
* 方案、固定版本与来源：[Headscale 方案](./headscale/README.md)
* 提交前脱敏结果及历史边界：[敏感信息检查记录](./headscale/fastmcp-security-review.md)

* FastMCP 服务、源码与接入：[服务索引](./fastmcp/README.md)
* Dot／本地持久任务信箱：[唯一维护 CF-FE/task-mailbox-mcp](https://github.com/CF-FE/task-mailbox-mcp) · [本仓历史部署副本与来源](./fastmcp/task-mailbox/INTEGRATION.md)

* 参考：https://segmentfault.com/a/1190000047723636

* codex app 配置: `$HOME/.codex/.env`（仅填写在本机，不提交真实凭据）

```
http_proxy=http://127.0.0.1:7897
https_proxy=http://127.0.0.1:7897
all_proxy=socks5://127.0.0.1:7897

```
