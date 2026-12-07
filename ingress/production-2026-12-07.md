# Vultr MCP 入口生产回执 · 2026-12-07

北京时间 10:26，`headscale-ingress.service` 载入第一批公网路由。公开域名为 `mcp.aojiang.online`，A 记录和 VPS 网卡地址同为 `202.182.105.127`。本轮经已有 EasyTier SSH 别名 `vps-herdr` 管理。部署、服务依赖与恢复操作见[入口部署手册](README.md)。

## 已加载的文件

| VPS 路径 | 本次现场文件 SHA-256 |
|---|---|
| `/etc/headscale-ingress/Caddyfile` | `c9ab20fed91b8f14f7d5034f64696b777bd72a6c4925f91f08946fba7ff810c0` |
| `/etc/systemd/system/headscale-ingress.service` | `76a8acf18ca6f37b96fb72be76c9be8c379421818006bcdf399a15191946bd7f` |
| `/etc/systemd/system/headscale-ingress.service.d/50-public-https.conf` | `bc7128bdb2f3e56f84a85e6210b33d43116b91717e129801eb3c2e5fbe2d12ee` |
| `/usr/local/lib/headscale-ingress/caddy` | `678ade3bfc088749c81a681adc603333ee0bb023b6a6cfe3c0f58bef8ff854e9` |

生产二进制为 Linux amd64 Caddy v2.11.7。单元以 DynamicUser 运行，drop-in 赋予绑定低端口的能力和私有持久状态目录。新站仅使用 HTTP/1.1 和 HTTP/2。证书存储在 `/var/lib/headscale-ingress/data/caddy`，Caddy 负责申请和续证。UDP 443 由原 Hysteria 进程提供，SSH 继续监听 TCP 22。

复核时从 VPS 执行以下只读命令。核对实际单元、drop-in、运行中的二进制、命令行指定的配置文件和启动时间，再从公网检查下表的行为。该部署使用 `admin off`。磁盘哈希可与部署回执对照，进程和请求结果用于验证配置已经生效。

```sh
systemctl show headscale-ingress -p ExecStart -p MainPID -p ExecMainStartTimestamp \
  -p FragmentPath -p DropInPaths -p StateDirectory -p AmbientCapabilities
pid=$(systemctl show headscale-ingress -p MainPID --value)
sha256sum "/proc/$pid/exe" /etc/headscale-ingress/Caddyfile \
  /etc/systemd/system/headscale-ingress.service \
  /etc/systemd/system/headscale-ingress.service.d/50-public-https.conf
ss -lntup | grep -E ':(22|80|443|8770|19080) '
journalctl -u headscale-ingress --grep='certificate obtained successfully'
```

## 公网验收

Mac 经公网验证 TLS 主机名和信任链。叶证书由 Let's Encrypt YE1 签发，有效期为北京时间 2026-12-07 09:34:52 至 2027-03-07 09:34:51。首次实际续证仍待后续观察。

| 请求 | 本次实测 |
|---|---|
| `POST /multica-backend/mcp`，无凭据 | 401，Bearer challenge 中的资源发现 URL 使用新域名 |
| `GET /.well-known/oauth-protected-resource/multica-backend/mcp` | 200，resource 和 authorization_servers 指向新入口 |
| `GET /.well-known/oauth-authorization-server/multica-backend` | 200，issuer、authorize、token、register 均位于新基址，含 PKCE S256 |
| `GET /`、`/mcp`、`/mailbox/mcp`、`/decision-service/review`、`/hindsight/mcp`、`/multica-backend/health` | HTTPS 均返回 404 |
| `GET /` 经明文 HTTP | 404 |

Multica 的生产基址已切至 `https://mcp.aojiang.online/multica-backend`，后端仅监听 `127.0.0.1:8770`。VPS 侧公开入口验收记录为 `/var/backups/mcp-ingress.h23H03x6/oauth-issuer-verification.txt`。同目录保存变更前配置和校验清单，仅供主机管理员恢复。

## 待完成的切换

原 Multica Backend Cloud 插件现场读回为 1.0.8。GitHub 回调、原 ChatGPT App 新地址授权和目标云端 Dot 的真实原卡读取是下一项验收。第一批公网发布只覆盖 Multica。等待实读通过后，再迁移信箱、Decision（含专用连接和审阅页）、Gitee 与 Hindsight。

旧入口仍接至 `127.0.0.1:19080`。切换前后经回环对照，Multica、信箱和 Hindsight 的签发方发现、Decision 健康检查均为 200，Gitee 匿名 MCP 为 401。现场 ngrok 来自 Gitee 网关启停脚本，另有独立的 `ngrok.service`，当时为 enabled、inactive。旧客户端、账户端资源和 VPS 专属凭据的清理留待各项实读后进行。
