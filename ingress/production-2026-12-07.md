# Vultr MCP 入口生产回执 · 2026-12-07

**当前状态（北京时间 14:21）**：Vultr 已拆除 ngrok。五个后端均由自有域名提供 HTTPS；生产配置及拆后回执见[最终验收](#final-acceptance)。

北京时间 10:26，`headscale-ingress.service` 载入第一批公网路由。公开域名为 `mcp.aojiang.online`，A 记录和 VPS 网卡地址同为 `202.182.105.127`。本轮经已有 EasyTier SSH 别名 `vps-herdr` 管理。部署、服务依赖与恢复操作见[入口部署手册](README.md)。

## 第一批加载的文件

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

## 重建与恢复验证

- 从官方 Linux amd64 归档提取的二进制与 VPS 运行中的可执行文件哈希相同；损坏归档在安装前被拒绝。VPS 同版 Caddy 对仓库配置执行 `validate` 成功，systemd 单元校验通过。
- 在 Mac 用官方同版 Caddy、临时内部 CA、六个模拟上游和回环端口实测了 19 条路由。另行启动旧配置、备份、切到第一批新配置、还原备份并重启临时进程。恢复后配置与备份逐字节一致，七条原回环路由可用，新增 HTTP 和 TLS 监听已撤回，证书状态仍在。生产 VPS 上的系统级恢复未执行。
- 在 Linux 临时 systemd 单元内启用独立网络、临时目录和动态用户，用模拟的回环服务验证 Gitee 新启停脚本。首次启动通过匿名 401 就绪检查，第二次启动保留相同 PID，停止后端口关闭。全程未产生 ngrok PID 记录。生产 Gitee 进程未参与该演练。

## 第一批完成时的状态

原 Multica Backend Cloud 插件现场读回为 1.0.8。域名管理员已报告五个服务回调登记完成。原 App 在操作会话返回需要重新认证。随后按公子指示卸载了 Multica、信箱、Decision 共享、Decision G8 专用、Gitee 和 Hindsight 六个旧云端插件。六项都已收到 `uninstalled` 回执；创建者列表仍可读到六份旧发行。实际使用新地址的 ChatGPT 连接和目标云端 Dot 原卡实读仍待验收。第一批公网发布只覆盖 Multica。等待实读通过后，再迁移信箱、Decision（含专用连接和审阅页）、Gitee 与 Hindsight。

旧入口仍接至 `127.0.0.1:19080`。切换前后经回环对照，Multica、信箱和 Hindsight 的签发方发现、Decision 健康检查均为 200，Gitee 匿名 MCP 为 401。现场 ngrok 来自 Gitee 网关启停脚本，另有独立的 `ngrok.service`，当时为 enabled、inactive。旧客户端、账户端资源和 VPS 专属凭据的清理留待各项实读后进行。

## 第二批上线及客户端回执

目标云端 Dot 通过新 Multica 插件只读查询了演练原卡 CLOU-129，读回标题和 `backlog`。操作会话使用同一新 App 再查，项目、Issue UUID 和状态一致。原 `multica-dot` Skill 与两份参考文件已在新私有插件 1.0.1 逐字核验。

共享 Caddy 通过同版 `validate` 和适配结果检查后，以 SIGUSR1 载入第二批路由。运行配置 SHA-256 为 `ac938011c6dc16a46bf5d2d4b993bae3d2fa15e8f203f163666946f325a545b3`，回退目录为 VPS 的 `/var/backups/mcp-ingress-phase2.LyEcr7Pl`。此批仅更换 Caddyfile。各后端继续监听回环，HTTPS 普通根路径、Headscale、信箱 Web 与未列路径返回 404。

| 服务或客户端 | 已验证 | 待验或依赖 |
|---|---|---|
| Task Mailbox | 新域发现和匿名挑战正确。Mac Codex 完成 OAuth 并在新只读会话实取 `whoami`。Multica 原机器身份可经新域读取身份，项目限制生效。腾讯记者实读原观测批次，随后自然周期成功。新云端插件实读身份及已获准的 CLOU-20 原 job。 | 信箱已通过迁移读取验收 |
| Decision Service | 新域三个发现文档和匿名挑战通过。Chrome 加载审阅页、CSS、JS 和登录表单。共享、G8 专用连接沿同一 MCP 路径，分别使用动态注册和现有机密客户端。 | 新共享插件读回原决定且状态为 complete；公子在原 G8 私聊验证专用连接类型 confidential_oauth 及原项目的读取、核证权限。审阅账户登录后的业务读取待验 |
| Hindsight | MCP 和 REST 的公网认证边界通过。从新域带已登记只读身份调用 REST `list_banks`，成功到达 Win 上游。Win 中唯一活动的凡人 Decision webhook 已原位改址，读回同号、相同事件及启用状态。 | 新云端插件已实际读回 bank 列表。两份已过期的旧 REST 凭据未用于验收 |
| Gitee | 公网发现、匿名挑战和回调通过。现网模式可列 25 个上游工具，但原 Gitee PAT 调用 `get_user_info` 返回 401。 | 新云端插件的网关身份查询通过，上游用户查询未通过。等待原账号替换 PAT，再核 Gitee 用户读回 |

腾讯 Multica 工作区的两个 Decision HTTP 条目和信箱条目只更新了 URL，原 ID、分配、启用状态和其他配置已对照。Mac 研究分析师覆盖配置及凡人启动器已切换。win-work 的五份 Kimi、Hermes、DSH 适配文件已备份后换址，Python 语法及 Node 校验通过。两个 Windows 隔离测试模块共三项通过；角色运行的业务结果和共享 OAuth 授权单独验收。两条巡查保持暂停，ngrok 留至活动客户端验收完成。

### win-work 与 Multica 再核

Windows 定向审计还发现 `%USERPROFILE%\.multica\decision-loop\config.json` 的恢复 URL 和两个 Hermes 活动 profile 文件使用旧域，均已原位更新。win-work 共复读八份已迁文件；另核服务、计划任务、启动注册、持久环境、守护配置、五个 DSH profile 和恢复程序。Mac 的 Multica 同名恢复配置亦已原位更新。两端恢复配置均只改一个 URL。在途角色未因本轮检查重启。Windows DSH 登录流程已在新域发现 `get_decision`；另一 SSH 登录上下文的业务读取止于 Windows DPAPI 解密，此项仍需正常角色会话的实读回执。

腾讯唯一工作区的 32 类、245 条活动配置及关联，经复查未命中旧域。范围包括平台 Skill、角色覆盖、工作流、自动化、集成、运行时及工作区 MCP。腾讯和 Mac 的生效配置、容器和宿主入口另行检查，备份、历史 Run 和凭据缓存保留历史。私有插件以新 App ID 重建。信箱和共享 Decision 的 Skill 已分别与原 1.0.2、1.0.6 历史发行逐字对照。

<a id="final-acceptance"></a>

## 旧入口拆除与最终验收

拆除前，公子通过原 Web 身份读到了 Decision 审阅项目。受管验收程序也按原登录流程读回项目和登记详情并注销。win-work 的原 DSH 共享 OAuth 客户端从新域实读历史决定；现役角色的专用回环监听通过 EasyTier SSH 直达 Vultr 的 Decision 端口。Multica 的 GitHub 刷新令牌一度失效。原云端 App 重新授权后，返回登记实例和同一张 CLOU-129，才开始切换。

- Caddy 候选用实际 v2.11.7 校验。对照适配后的 JSON，归一化自动生成的路由组编号后，TCP 80/443 的服务定义与切换前相同。以 SIGUSR1 重载后，回环 19080 消失。生产 Caddyfile 的 SHA-256 为 `3686642678e3d0bcb8d362469e1184e80b3d8bef3d17897cfa59cc70685cb413`，与仓库文件一致。
- 关闭并移除 `ngrok.service` 的自启，用原网关的 `--ngrok-only` 停止 ngrok PID 1593965，再原位安装只管理 Python 后端的启停脚本。重复执行新启动脚本复用 Gitee 原 PID 2667645。Headscale 的旧生产重建入口已换为退役提示，旧隧道补丁程序已移除。
- 卸载 `ngrok 3.39.11`，清除本机两个 ngrok 凭据文件、专属 APT 源和签名文件、对应软件包索引及隧道日志。复查进程和二进制均不存在，systemd 报 `LoadState=not-found`，4040 和 19080 均无监听。SSH TCP 22、Caddy TCP 80/443、Hysteria UDP 443 和五个回环应用端口均正常。
- Decision 的活动 Host/Origin 白名单已移除旧值并重启验证。Gitee 的生产源文件只允许新域名。为保存现有 OAuth 会话，Gitee 进程沿用原 PID；内存中原有的额外 Host 条目将在下次正常重启时移除。该进程仅绑定回环，旧公网代理入口已撤。
- Mac 从公网验证五个 MCP 的 TLS、匿名 401、指向新域的挑战和两类 200 发现文档。审阅页、CSS、JS 均为 200，普通根路径、`/key` 和 `/mailbox/ui/` 均为 404。拆后再次完成审阅登录、读取原项目和原登记、注销，注销后为 401。
- 拆后使用新云端 App 分别读回 Multica 原卡、Task Mailbox 原 job、Decision 原决定、获准 Hindsight bank 及 Gitee 原账号。两条巡查保持暂停。
- Windows 拆后从新域直连及经原代理访问均通过 TLS 校验，角色回环入口的健康、发现和匿名挑战分别为 200、200、401。另一次共享 DSH 历史决定复读在发出 HTTP 请求前被 SSH 会话的 Windows DPAPI 拒绝（`-2146893813`）。同一客户端拆前已成功读回原决定，拆后业务结果需在正常登录会话中确认。

后续按公子指定的实际入口复验通过。「Multica 运行时验证」项目的 [CLOU-149 原卡回执](http://10.207.56.3:3000/cloud-work/issues/01a24f2e-b1b5-7945-9676-84a8af070b70#comment-01a24f2f-698a-718b-88ca-4d2517572584) 由 win-work 的「质量审核员（win-work DSH · DeepSeek）」执行。原生 Run `01a24f2e-b1d6-7b6e-9786-b581debc3472` 终态为 `completed`。第 9、10 条消息分别记录 `mcp__decision-service-dsh__get_decision` 的调用和返回，调用 ID 匹配，结果包含原决定 `8a7fb18d-ae6a-490c-b5a2-8a59bf2effbc`，角色在原卡回报状态 `complete`。该 Run 只有这一次 Decision 工具调用；拆后 Multica 运行环境的共享 DSH 业务读取已确认。

### 账户侧清理

公子确认旧 ngrok 账号仅用于这台 Vultr。公子在 ngrok 后台看到 Endpoints 为空，随后撤销了唯一的 authtoken，并确认 Authtokens 列表也为空。

公子在 GitHub 后台删除了旧域名的五条 OAuth 回调，保留了 `mcp.aojiang.online` 的对应回调。四个 OAuth App 中，Task Mailbox 与 Multica 共用的 App 删除两条，Decision Service、Gitee 和 Hindsight 各删除一条。账户侧结果由公子确认；上文的公网和云端业务实读记录取自旧入口拆除后、旧回调删除前。
