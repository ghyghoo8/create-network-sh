# 搭建专属网络

本仓库收录 Vultr 网络入口、Hysteria 2（HY2）代理、FastMCP 服务和 Headscale 的部署与运维资料。

> 文档中的部署域名、主机地址和身份均使用示例值。真实参数保存在仓库外。部署 Caddy 前按[入口手册](ingress/README.md#准备并验证)生成实际配置。

## 提交前脱敏

按[仓库脱敏规范](AGENTS.md)检查变更。提交前从仓库根目录执行以下只读检查，再人工复核暂存差异、截图和附件。检查器只报告路径、行号和类别，发现风险时返回非零状态。

```bash
python3 scripts/check_redaction.py
python3 scripts/check_redaction.py --staged
git diff --cached --check
```

默认扫描受版本管理的工作树文件以及未被忽略的新文件，`--staged` 检查整个 Git 索引。两者都不检查历史提交或远端副本。扫描覆盖常见地址、URL、凭据格式和个人路径，不能替代人工判断。

## 按任务查找

| 任务 | 入口 |
|---|---|
| HY2 公网直连超时，EasyTier 仍可用 | [2026-12-17 故障复盘与排查命令](ingress/hy2-ipv4-2026-12-17.md) |
| 部署、验证或恢复 `mcp.example.com` | [Caddy 入口手册](ingress/README.md) · [2026-12-07 生产回执](ingress/production-2026-12-07.md) |
| 核对 Vultr 到 JP 的应用转发 | [两端监听与排障](ingress/README.md#跨机转发核对) · [Hindsight 升级与回退](fastmcp/hindsight-memory/README.md#升级与回退) |
| 查找 Hindsight、Gitee 等服务的源码和接入说明 | [FastMCP 服务索引](fastmcp/README.md) |
| 维护 Dot／本地持久任务信箱 | [唯一维护仓 CF-FE/task-mailbox-mcp](https://github.com/CF-FE/task-mailbox-mcp) · [本仓历史副本与来源](fastmcp/task-mailbox/INTEGRATION.md) |
| 管理 Headscale、Headplane 和客户端 | [部署状态与版本](headscale/README.md) · [安装与管理教程](headscale/安装与管理教程.md) · [敏感信息检查记录](headscale/fastmcp-security-review.md) |

## Vultr 上的端口分工

| 公网入站 | 接收进程 | 用途 |
|---|---|---|
| TCP 80 | Caddy | ACME HTTP-01 证书验证 |
| TCP 443 | Caddy | MCP HTTPS 入口，使用 HTTP/1.1、HTTP/2 |
| UDP 443 | Hysteria 2 | 公网直连代理 |
| UDP 11010 | EasyTier | 承载内网流量，包括发往内网地址的 HY2 连接 |

**排查 HY2 时单独检查 UDP 443。** 这台主机的 Caddy 禁用了 HTTP/3，UDP 443 留给 HY2。HTTPS 可访问、EasyTier 在线、主机 UFW 已放行，都不能单独证明公网 HY2 可达。检查实例绑定的云防火墙组时，按协议、端口、来源和 IP 版本逐项核对。

共享 Caddy 的单元名沿用 `headscale-ingress.service`。据 2026-12-07 的[状态记录](headscale/README.md)，当时 Headscale 和 Headplane 均已停用。维护 MCP 入口无需启动这两项服务。

## Clash Verge 接入与回退

以下名称来自 2026-12-17 的本机配置。两份配置都含有同名节点，切换前先核对活动配置及节点的 `server`。

| 目标 | 本机配置 | 节点与前提 |
|---|---|---|
| 公网 IPv4 直连 | `vultr-vpn.yaml` | `VPS-Hysteria2` 指向 Vultr 公网 IPv4，当日已验证 |
| EasyTier 内网回退 | `vps-hy2-lan.yaml` | `VPS-Hysteria2` 指向 Vultr 内网地址，客户端须有到该地址的路由 |
| 公网 IPv6 直连 | 上述两份配置 | `VPS-Hysteria2-IPv6` 需要客户端 IPv6 路由及服务端 IPv6 入站放行，当日未验收 |

1. 在 Clash Verge 选择配置，核对“节点选择”“流媒体”“AI服务”三个分组。规则模式下检查实际请求命中的分组。
2. 发起新的 HTTPS 请求，核对响应和出口 IP。两条路径可共用同一出口，区分路径时还需核对目标地址和[公网网卡收发](ingress/hy2-ipv4-2026-12-17.md)。
3. 直连异常时先确认内网路由可达，再切回内网配置并复测。保留两份配置，方便在相同条件下比较延迟和超时率。

### 新部署前检查

[服务端脚本](setup-hysteria.sh) 面向 Ubuntu 22.04，需 root 权限。它会安装依赖、生成自签名证书、写入 `/etc/hysteria/config.yaml`、修改 UFW 并重启服务。已有实例先备份配置和证书，避免用重装处理连通性故障。云防火墙须另行核对。

[Clash 配置](vultr.yaml) 提供节点、策略组和分流规则示例，与上表中的本机配置分开维护。部署前核对地址、认证和证书校验。脚本将私钥权限设为 `0644`，示例开启了 `skip-cert-verify`。生产使用前应限制私钥读取权限并配置可信证书校验。不要提交真实凭据或分享包含连接密码的安装输出。

## Codex App 本地代理

在本机 `$HOME/.codex/.env` 中配置。以下示例假设 Clash 的混合端口为 `7897`，请按本机监听端口调整。切换上述配置时，若本地端口保持不变，可沿用这些设置。

```dotenv
http_proxy=http://127.0.0.1:7897
https_proxy=http://127.0.0.1:7897
all_proxy=socks5://127.0.0.1:7897
```

[原始参考文章](https://segmentfault.com/a/1190000047723636)
