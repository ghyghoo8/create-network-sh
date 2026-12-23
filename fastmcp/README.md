# FastMCP 服务

本目录按服务保存展开源码、部署资料及来源记录。每项服务独立管理运行目录、依赖、认证和数据，不把此目录当成统一进程或公共凭据入口。

| 服务 | 内容与入口 |
| --- | --- |
| [Hindsight Project Memory](hindsight-memory/README.md) | 独立HTTPS MCP／受控API relay、会话重建和单层预算；主任务Herdr #13，客户端采用分别验收 |
| [Gitee](gitee/README.md) | 原有脱敏参考资料与导入清单；线上配置不由占位模板覆盖 |
| [Task Mailbox](https://github.com/CF-FE/task-mailbox-mcp) | 唯一维护仓为 `CF-FE/task-mailbox-mcp`；[本目录旧副本](task-mailbox/INTEGRATION.md)仅保留固定来源与部署历史，不承接后续功能或修复 |

Vultr 的 Caddy 保留公网 HTTPS 和原回环上游。Hindsight、Task Mailbox、Multica Backend 和 Decision Service 的应用进程均在 JP。核对[两端转发](../ingress/README.md#跨机转发核对)后，再按各服务的认证方式逐项验收。

返回[仓库首页](../README.md)。
