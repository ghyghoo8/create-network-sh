# Vultr 共享 Caddy 入口

本目录保留公网入口的脱敏模板，`mcp.example.com` 仅为示例。Vultr 的 `headscale-ingress.service` 运行官方 Caddy `v2.11.7` Linux amd64，直接接收公网 HTTPS。模板保留五个回环目的地，实际监听情况见下表。ngrok 及原 TCP `19080` 入口已经退役。部署历程和验收证据见[生产回执](production-2026-12-07.md)。

## 监听和上游

| 监听 | 用途 |
|---|---|
| TCP 80 | ACME HTTP-01 验证，普通请求返回 `404` |
| TCP 443 | `mcp.example.com`，HTTP/1.1 和 HTTP/2 |
| UDP 443 | 既有 Hysteria。Caddy 的公网监听禁用 HTTP/3 |
| `127.0.0.1:8770` | Multica MCP，上游服务 `multica-backend.service` |
| `127.0.0.1:8765` | Gitee MCP 的历史路由（根级 OAuth、元数据与 `/mcp`）。2026-12-23 未见应用监听，未迁移 |
| `127.0.0.1:8766` | Task Mailbox MCP 和 OAuth，另有 POST 观测批次和 GET 原批次回执 |
| `127.0.0.1:8767` | Hindsight MCP 和 OAuth，以及 POST `/hindsight/api` |
| `127.0.0.1:8768` | Decision 的共享及 G8 专用连接均用 `/decision-service/mcp`。审阅页、静态文件、v1/v2 业务路由及 Hindsight 通知同用此前缀 |

按各服务自己的部署说明配置公网 OAuth origin 和回调。Multica 使用 `https://mcp.example.com/multica-backend` 作为发行方，MCP URL 为其后的 `/mcp`。站点的其余路径返回 `404`。

公网 HTTPS 和 EasyTier 均可用时，仍需单独验证公网 UDP 443。参见 [HY2 公网 IPv4 直连故障复盘](hy2-ipv4-2026-12-17.md)。

## 跨机转发核对

2026-12-23 复核。Vultr 的 Caddy 将请求交给本机回环 socket，经 EasyTier 到 JP 私网 socket，再转到 JP 同端口的回环应用。公网域名、OAuth 回调及客户端 MCP 地址沿用原值。私网监听仅允许入口主机访问。真实地址、来源限制、回包规则和两端的 systemd 转发单元在私有运维配置中维护。

| 两端应启用的 socket | 仅在 JP 运行的应用 |
| --- | --- |
| `migration-forward@8766.socket` | `task-mailbox.service` |
| `migration-forward@8767.socket` | [`hindsight-memory.service`](../fastmcp/hindsight-memory/README.md#升级与回退) |
| `decision-forward.socket` | `decision-service.service`（8768） |
| `migration-forward@8770.socket` | `multica-backend.service` |

两端分别执行以下只读检查。Vultr 应看到回环 socket，JP 应同时看到私网 socket 和应用回环监听。转发服务按需启动，判断时同时核对 socket 和实际请求。

```bash
systemctl is-active migration-forward@{8766,8767,8770}.socket decision-forward.socket
ss -lntp | grep -E ':(8766|8767|8768|8770) '
curl -fsS http://127.0.0.1:8768/health
```

仅在 JP 查应用进程。Vultr 上的旧实例应保持停用，避免占用转发端口或写入旧账本。

```bash
systemctl is-active task-mailbox hindsight-memory decision-service multica-backend
```

JP 回环失败先查应用单元和依赖。仅 Vultr 回环失败时查两端 socket、转发目的地、EasyTier 路由及双向 ACL。回环正常而外部失败时查 DNS、TLS、Caddy 路由、OAuth 与实际客户端。重建虚拟网卡后核对接口绑定和监控最新采样。备份入口时另存两端转发单元、启用状态和网络规则。恢复 Caddy 后仍须核实这些依赖。

## 准备并验证

以下命令在同一 Bash 会话中执行。先从私有部署记录核对域名和公网 IPv4，交互输入，避免将真实值写回仓库。

```bash
read -r -p "MCP 域名: " MCP_HOST
read -r -p "实例公网 IPv4: " PUBLIC_IPV4
```

在目标 Linux amd64 主机使用现有 SSH 管理路径，保留独立 SSH 会话。确认 DNS A 记录指向此主机，若部署 IPv6 同时校对 AAAA 和入站规则。更新现有节点时，确认 TCP 80 和 443 由此单元监听。首次部署前确认这两个端口可绑定。

```bash
ss -lntup
systemctl cat headscale-ingress.service
systemctl show headscale-ingress.service -p MainPID -p FragmentPath -p DropInPaths
systemctl is-active ssh hysteria-server
```

在 Vultr 绑定到实例的防火墙组和宿主 UFW 分别允许公网 IPv4 入站 TCP 80 和 443。保留现有 SSH、Hysteria UDP 443 和 EasyTier 规则。当前 UFW 规则只针对公网接口 `enp1s0` 及该机公网 IPv4。以下第一行用于预检，第二行用于补齐缺失规则。确认目标实例及该组所关联的实例后再改云防火墙。[Vultr 防火墙组](https://docs.vultr.com/products/network/firewall-groups/management/rules)

```bash
ufw --dry-run allow in on enp1s0 proto tcp to "${PUBLIC_IPV4:?}" port 80,443
ufw allow in on enp1s0 proto tcp to "${PUBLIC_IPV4:?}" port 80,443
```

在已检出的本目录运行下列命令。仅安装通过校验的 `$stage/Caddyfile`，不要直接安装仓库模板。暂存目录含实际配置，验证完成后按本机策略清理。准备脚本只写入临时文件和指定 staging 目录。它核验官方发行归档和其中的二进制。下载受限时可把同一份官方归档作为第二个参数。二进制 SHA-256 对应正在运行的 Vultr 官方版。 [Caddy v2.11.7 官方发行](https://github.com/caddyserver/caddy/releases/tag/v2.11.7)

```bash
ingress_dir=$PWD
stage=$(mktemp -d /tmp/mcp-stage.XXXXXXXX) || exit 1
./render-caddy.sh "${MCP_HOST:?}" "$stage" || exit 1
./prepare-caddy.sh "$stage"
"$stage/caddy" version
"$stage/caddy" list-modules --skip-standard
XDG_DATA_HOME="$stage/data" XDG_CONFIG_HOME="$stage/config" \
    "$stage/caddy" validate --config "$stage/Caddyfile" --adapter caddyfile
"$stage/caddy" adapt --config "$stage/Caddyfile" --adapter caddyfile --pretty > "$stage/adapted.json"
```

预期 `caddy version` 为 `v2.11.7`，非标准模块列表为空。适配输出应只有 `:80`、`:443` 两个监听，`:443` 只启用 `h1` 和 `h2`，要求 SNI 与 HTTP Host 一致。公网反代目的地应为表列的五个 MCP 回环端口。适配或校验时可能提示现网文件缩进未格式化。[Caddy 配置校验](https://caddyserver.com/docs/command-line#caddy-validate) · [Caddy 全局选项](https://caddyserver.com/docs/caddyfile/options)

## 备份和应用

以下命令在同一 root shell 运行。沿用上一步的变量，先备份现有路径和记录单元状态。若当前实例还存在其他 drop-in，先比较其有效配置及依赖。备份目录内只保存本步骤触及的入口文件，证书状态的备份另见下文。

```bash
umask 077
backup=$(mktemp -d /var/backups/mcp-ingress.XXXXXXXX)
printf '%s\n' "$backup"
for file in \
    /usr/local/lib/headscale-ingress/caddy \
    /etc/headscale-ingress/Caddyfile \
    /etc/systemd/system/headscale-ingress.service \
    /etc/systemd/system/headscale-ingress.service.d/50-public-https.conf
do
    if test -e "$file"; then
        cp -a --parents "$file" "$backup/"
        sha256sum "$backup$file" >> "$backup/SHA256SUMS"
    else
        printf '%s\n' "$file" >> "$backup/absent"
    fi
done
if test -s "$backup/SHA256SUMS"; then sha256sum -c "$backup/SHA256SUMS"; fi
systemctl is-enabled headscale-ingress.service > "$backup/enabled.before" || true
systemctl is-active headscale-ingress.service > "$backup/active.before" || true
```

在安装前复查已服务的回环路径和上游状态，作为重启后对照。安装命令使用同目录临时文件再原子替换。先放二进制以便校验单元的 `ExecStart`，再放配置和单元。遇到安装、单元校验或启动失败时，按下文恢复。

```bash
(
    set -eu
    install -d -m 0755 /usr/local/lib/headscale-ingress /etc/headscale-ingress \
        /etc/systemd/system/headscale-ingress.service.d
    install -o root -g root -m 0755 "$stage/caddy" /usr/local/lib/headscale-ingress/caddy.next
    mv -T /usr/local/lib/headscale-ingress/caddy.next /usr/local/lib/headscale-ingress/caddy

    SYSTEMD_UNIT_PATH="$ingress_dir:" systemd-analyze verify headscale-ingress.service

    install -o root -g root -m 0644 "$stage/Caddyfile" /etc/headscale-ingress/Caddyfile.next
    mv -T /etc/headscale-ingress/Caddyfile.next /etc/headscale-ingress/Caddyfile
    for entry in headscale-ingress.service headscale-ingress.service.d/50-public-https.conf; do
        install -o root -g root -m 0644 "$entry" "/etc/systemd/system/$entry.next"
        mv -T "/etc/systemd/system/$entry.next" "/etc/systemd/system/$entry"
    done
    systemctl daemon-reload
    systemctl enable headscale-ingress.service
    systemctl restart headscale-ingress.service
)
```

重启会短暂中断公网 HTTPS。新的 systemd 权限、环境和二进制由重启加载。后续若只更新 Caddyfile，预检通过后可向正在运行的 Caddy 主进程发送 `SIGUSR1`，再从日志和请求验证重载。当前单元关闭 admin API，`caddy reload` 需要该 API。[Caddy 信号与命令](https://caddyserver.com/docs/command-line#signals)

```bash
systemctl kill --kill-whom=main --signal=SIGUSR1 headscale-ingress.service
```

## 验证发布和证书

在 VPS 仓库目录运行文件核对。监听、PID、`ExecStart`、drop-in、权限和状态目录都应与生效配置一致。正在运行的二进制应与安装件的 SHA-256 相同。

```bash
cmp "$stage/Caddyfile" /etc/headscale-ingress/Caddyfile
cmp headscale-ingress.service /etc/systemd/system/headscale-ingress.service
cmp headscale-ingress.service.d/50-public-https.conf \
    /etc/systemd/system/headscale-ingress.service.d/50-public-https.conf
systemctl show headscale-ingress.service -p ActiveState -p MainPID -p ExecStart \
    -p FragmentPath -p DropInPaths -p AmbientCapabilities -p StateDirectory
pid=$(systemctl show -p MainPID --value headscale-ingress.service)
sha256sum "/proc/$pid/exe" /usr/local/lib/headscale-ingress/caddy
ss -lntup
systemctl is-active ssh hysteria-server migration-forward@8770.socket
journalctl -u headscale-ingress.service -n 40 --no-pager
```

核对公网 TCP 80 和 443、Hysteria 的 UDP 443 以及表列已迁移的后端，确认已退役的 TCP 19080 和 ngrok 本地管理端口 4040 已释放。从外网以普通信任库校验证书。每项服务的两份 OAuth 文档应为 `200`，返回实际域名上的发行方和 MCP 资源 URL。各 MCP 匿名 POST 应为 `401`，`WWW-Authenticate` 应指向对应资源发现文档。Decision 审阅页及静态资源应返回 `200`，再用获准身份检查项目读取。最后三个未发布路径应为 `404`。

```bash
origin="https://${MCP_HOST:?}"
for prefix in /multica-backend /mailbox /hindsight /decision-service; do
    curl -fsS "$origin/.well-known/oauth-authorization-server$prefix"
    curl -fsS "$origin/.well-known/oauth-protected-resource$prefix/mcp"
    curl -sS -o /dev/null -D - -w "$prefix/mcp %{http_code}\n" \
        -H 'Accept: application/json, text/event-stream' \
        -H 'Content-Type: application/json' -d '{}' "$origin$prefix/mcp"
done
for path in /decision-service/review /decision-service/review.css /decision-service/review.js; do
    curl -sS -o /dev/null -w "$path %{http_code}\n" "$origin$path"
done
for path in / /mailbox/ui/ /health; do
    curl -sS -o /dev/null -w "$path %{http_code}\n" "$origin$path"
done
openssl s_client -servername "$MCP_HOST" -connect "$MCP_HOST:443" \
    </dev/null 2>/dev/null | openssl x509 -noout -issuer -subject -dates -fingerprint -sha256
```

Caddy 以动态账号运行。`StateDirectory=headscale-ingress` 让 systemd 管理该账号对持久目录的访问，`0700` 限制目录访问。`XDG_DATA_HOME` 定位到 `/var/lib/headscale-ingress/data`，Caddy 证书、私钥及 ACME 账户持久化在下面的 `caddy/`。启用 `DynamicUser` 时 systemd 将底层目录置于 `/var/lib/private`，宿主侧显示的映射属主可能与服务内视角不同。由 systemd 处理目录和 UID，重建时保留目录，跨机恢复使用受限备份并在启用服务前恢复该目录。低端口能力只通过单元授予 `CAP_NET_BIND_SERVICE`。[systemd 服务目录和权限](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)

Caddy 负责 ACME 签发和续证。保持公网 DNS、验证端口和持久存储可用。记录首次签发可使用证书有效期和签发日志。到下一轮维护时，核对续证日志和公网证书序列号或到期时间的变化。独立保存宿主管理的证书状态备份，保护其中的私钥和 ACME 账户材料。[Caddy 自动 HTTPS](https://caddyserver.com/docs/automatic-https)

## 恢复

从上述备份恢复二进制、配置、单元和 drop-in，优先用已记录的备份校验和验证。依据 `absent` 记录移走此次新建且仍与候选一致的文件。若备份记录显示原单元未启用或未运行，恢复对应的启用与运行状态。恢复到同一宿主时保留证书存储。以下命令适用于四项旧文件均存在的备份。

```bash
(
    set -eu
    sha256sum -c "$backup/SHA256SUMS"
    for file in \
        /usr/local/lib/headscale-ingress/caddy \
        /etc/headscale-ingress/Caddyfile \
        /etc/systemd/system/headscale-ingress.service \
        /etc/systemd/system/headscale-ingress.service.d/50-public-https.conf
    do
        cp -a "$backup$file" "$file.restore"
        mv -T "$file.restore" "$file"
    done
    systemctl daemon-reload
    systemctl restart headscale-ingress.service
)
```

按恢复的配置复验监听和仍在使用的 HTTPS 路由。若同时回退服务的外部基址，按该服务的部署备份恢复其 OAuth 配置和对应客户端。防火墙回退只处理本次变更新增且已经退役的规则。
