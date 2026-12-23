# Hindsight Project Memory · VPS 接入

本目录维护 Hindsight HTTPS 网关。原 [Herdr Issue #13](https://github.com/CF-FE/herdr-4-codexcloud/issues/13) 与 [Win 适配代码](https://github.com/CF-FE/herdr-4-codexcloud/tree/main/mcp/hindsight-memory) 保留早期接入证据。2026-12-23 起，Vultr 保留 Caddy 和转发，JP 运行本服务，Windows 继续持有 Hindsight、记忆数据库和原生凭据。下文 VPS 侧的重试和访问控制均由 JP 网关执行。

默认路径为 HTTPS MCP `/hindsight/mcp` → 固定 SSH profile → Win stdio MCP → 原 Hindsight。MCP 协议／会话无法使用时，支持的七项操作可沿相同 SSH 身份使用 Win API relay。Cloud 实际没有 MCP 注册入口时可用 HTTPS `/hindsight/api`；其 JSON 输入为 `{ "tool": "recall", "arguments": {"bank_id": "cf-fe-herdr-4-codexcloud", "query": "本任务需要核对的历史决定"} }`。API 输出保持 MCP content、structuredContent、isError，并用 `_meta.hindsight_gateway` 给出原请求及计时。

## 连接与状态

- 每次尝试创建新的 SSH/MCP 会话，失败后清理本地子进程。第二次尝试不会复用已失效会话。SSH profile 保留已有 `ConnectTimeout=30`、`ServerAliveInterval=15`、`ServerAliveCountMax=3`；Mac LAN 不变。
- 单请求最多 **2 次上游调用**，每次最多90秒，含连接和初始化；总预算180秒，第二次只获得剩余预算，退避2–5秒。Win API relay不重试，Cloud客户端不重试。平台更短上限优先。
- 网络暂时故障只沿原协议恢复；MCP会话／协议故障才切API，API不能绕过EasyTier断线。工具、认证、参数错误不通过换协议重试。
- VPS `retain` 要求调用方预置UUID `operation_id`和稳定 `document_id`。Cloud helper会在发送前补齐UUID并先输出对账标识，前端HTTP回执丢失时仍能查询。一次调用冻结所有输入；回执不明时第二次**只查询原operation**，不追加第三次写入。`SUBMITTED`仅为异步受理，完成状态由原操作查询给出。`not_found`不等于未执行。
- 无持久缓存或后台队列；无法确认时把原ID、来源、内容hash、末状态及待补摘要留在原任务。跨独立调用不能靠本服务证明UUID对应的旧内容；上游去重本身不比对内容。
- `_meta`记录连接到远端程序就绪、含SSH的MCP初始化、工具往返及总耗时。它们不是纯网络握手或模型处理时间。上游尚未提供独立API处理计时，该项为null。不会记录正文、结果或stderr。

## 认证和部署

服务监听 JP 的 `127.0.0.1:8767`，Vultr 共享 Caddy 经[两端转发](../../ingress/README.md#跨机转发核对)将 `/hindsight/mcp`、`/hindsight/api` 和 OAuth 路由送达网关。每个已验证主体按配置获得bank白名单和明确变更操作，默认只允许`retain`变更；bank不是授权。`list_banks`过滤掉其他bank。入口仅接受HTTPS授权，未知Origin拒绝，消息上限16MiB，最多两项在途调用。systemd限定256MiB内存，VPS不运行模型。 [Vultr Caddy 入口](../../ingress/README.md)

对明确授权使用全部项目库的主体，可设置`"all_project_banks": true`，使现有及未来的有效、显式非`default` bank自动适用，无需逐库追加。该字段只能是JSON布尔值，缺省或`false`继续按`banks`精确匹配；保留原名单便于关闭开关后恢复。`"*"`不是通配符。此开关只改变bank范围，身份认证及`mutations`检查不变，不授予建库、删除或权限管理。仅配置`"mutations": ["retain"]`时，继续允许原有读取／检索及retain语义（含上游支持的同源文档更新），不等于严格只追加。

调用入口和`list_banks`使用相同bank判定，始终排除空值、首尾空白及大小写不同的`default`。网关没有项目登记表，不核验组织归属；bank是否存在由上游判断。配置在服务启动时读取，修改后须重启原独立`hindsight-memory.service`。权限合同仍由server解析主体配置、Gateway校验bank，不改变上游数据归属、调用预算或mutation授权；回归测试覆盖两种范围及主体隔离。

[systemd 单元](deployment/hindsight-memory.service) 使用 JP 的 `easytier.service` 启动顺序和本服务的独立 SSH 密钥。私有 SSH 配置固定 Win 主机公钥，开启严格校验，身份文件指向 `/run/credentials/hindsight-memory.service/ssh-key`。用 `LoadCredential` 从仅 root 可读的 `/etc/hindsight-memory/win-ssh-key` 加载。Win 端公钥仅允许 JP 私网来源和两条固定命令，禁用转发和交互。调整 Python 路径、脚本路径或 SSH 命令编码前，须同步核对强制命令白名单，验证两种协议及非白名单命令拒绝。不要复制旧共享私钥。

签名密钥和 OAuth 状态保存在服务私有目录，备份沿用同等保护。`issue_token.py` 为已有授权主体向私有文件签发 30 天 JWT，不输出令牌，不覆盖旧令牌。生产凭据、实际配置和宿主回执不得提交。

GitHub OAuth 分支校验 `read:user`，预配服务 JWT 分支校验 `memory:read`。MultiAuth 外层不强加共同 scope；每个分支仍验证自身身份，随后统一检查 principal、bank 和 mutation 授权，避免 OAuth 启用后阻断原 JWT。

原云端Dot需要独立GitHub OAuth应用：homepage为本服务base URL，callback为`/hindsight/auth/callback`。在私有env填写新的client ID/secret，再按原客户端完成授权。未配置OAuth时，服务只支持预配JWT客户端，**不代表Dot已接入**。不复用信箱或Gitee的OAuth凭据。`FASTMCP_HOME`与其他服务分离。

## 升级与回退

1. 在 JP 核对 `readlink -f /opt/hindsight-memory/current`、实际服务单元和启用状态。受限备份应覆盖发行指针、独立环境及锁文件、`/etc/hindsight-memory`、`/var/lib/hindsight-memory/oauth`、两端转发单元及 Win 限权公钥配置。密钥和状态加密保管，保留属主与权限。旧入口上的配置及授权按使用者单独盘点，切换不自动撤销它们。
2. 固定审核过的提交和制品摘要，在独立环境按 `requirements.lock.txt` 核依赖，运行下文测试和 `pip check`。核对 [安装器](deployment/install_release.py) 及宿主差异。安装器面向首次安装，已绑定单元或 `current` 时会退出。升级时另备版本目录，排空请求后原子切换指针，只在单元改变时执行 `systemctl daemon-reload`，再重启 JP 的 `hindsight-memory.service`。应用升级无需重启 Win 或重新发布 Caddy。
3. 在 JP 和 Vultr 分别执行下列检查，期望 OAuth 发现返回 200，匿名 API 返回 401。再从原云端插件以已授权身份、显式项目 bank 和现有文档 ID 只读核对来源，检查 JP 日志中对应协议和结果。单独核验 API 兜底，不用业务写入做探针。

```bash
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8767/.well-known/oauth-authorization-server/hindsight
curl -sS -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8767/hindsight/api
```

回退版本时先排空调用，恢复兼容的原发行、依赖与单元，保留最新 OAuth 状态。跨机回退须先停止当前实例，校验最新状态归档与签名配置，确认目标机已具备受限 Win 访问能力，协调释放转发端口，再启用单一实例并从原入口复核。未知写入按原操作号对账。

2026-12-23 切换时，两端 OAuth 状态归档校验通过，文件数均为 88。JP 经两种协议均读回原文档，额外命令被拒。切换后原云端插件成功读回指定文档及原内容摘要，JP 日志确认 MCP 首次调用成功。未演练业务写入或完整 OAuth 重授权。

## Codex Cloud

在原saved environment设置 `HINDSIGHT_VPS_API_URL=https://YOUR_ORIGIN/hindsight/api`。将独立客户端JWT作为环境自有HTTP/network secret `HINDSIGHT_VPS_TOKEN`，allowed domain只填该HTTPS域，保存后Republish。程序使用`clients/cloud_request.py`，不自己加重试。该配置不证明实际Cloud执行；下一次自然任务记录真实协议、bank、来源、operation和结果状态。默认MCP及API兜底分别验收，不创建业务测试作业。

## 验证和来源

在本目录激活匹配锁文件的服务环境，运行 `python3 -m unittest discover -s tests -v`。单元测试使用假时钟/传输，不进行断网或进程崩溃注入。历史回执见原 Issue，现网切换范围见上文。`catalog.json`是M1实际`tools/list`的固定元数据快照（39工具，MCP2025-03-26），包含原开源工具说明；不含记忆内容。所有非`list_banks`工具必须具有显式bank schema，升级须重新核对目录。

依据：M1合同1.0.0（固定摘要见SOURCE.json，发布跟踪沿原Issue）、[FastMCP token verification](https://gofastmcp.com/servers/auth/token-verification)、[MCP2025-03-26](https://modelcontextprotocol.io/specification/2025-03-26)。固定来源和依赖版本见`SOURCE.json`与`requirements.lock.txt`。
