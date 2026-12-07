# Gitee MCP 网关

G8 Gitee 网关提供仓库、文件、分支、提交、PR、issues 和 hooks 等 MCP 工具，通过 GitHub OAuth 验证访问身份。源码、后端启停脚本及部署资料见 [完整部署](完整部署/00_归档索引.md)。

2026-12-07 从 Vultr 读回，Python 后端监听 `127.0.0.1:8765`，共享 Caddy 直接将 `https://mcp.aojiang.online/mcp` 转发至该后端。现行 OAuth 路由和云端只读验收见 [Vultr Caddy 入口](../../ingress/README.md)及[生产回执](../../ingress/production-2026-12-07.md)。

## 来源与完整性

- 来源：历史资料包 `gitee_20261020.zip`，记录的导入日期为 2026-10-20；私有会话链接已移除。
- 原导入记录包含 18 个文件，外层 `gitee/` 对应本目录。2026-10-29 按公子要求脱敏账号与域名，并删除三个 ZIP，当前文件不再声称与原包逐字节相同。
- 原始 `gitee/.token` 被导入记录列为排除项，本目录没有该凭证文件。
- [import-manifest.json](import-manifest.json) 保留来源包信息，并记录脱敏后剩余导入文件的当前大小、SHA-256、原路径和权限，以及已删除的交付包。它不是 Codex 安装配置。
- 当前仅维护展开的代码与文档，不再提供 ZIP；此清理未连接或修改线上服务。

## 配置占位说明

| 占位值 | 需要替换的位置 |
| --- | --- |
| `your-github-login` | `01_代码与脚本/auth_policy.py` 的 `ALLOWED_LOGIN`，以及部署示例和历史测试中的账号断言；常量须使用小写，与现有 `casefold()` 比较一致 |
| `mcp.example.com` | `gateway_server.py` 的 `BASE_URL` 和 `allowed_hosts`，以及 GitHub OAuth App 的 Homepage/Callback 和 MCP 客户端入口；主机名必须一致 |
| 空凭据字段 | `.env.example` 的 `GITHUB_CLIENT_ID`、`GITHUB_CLIENT_SECRET`、`GITEE_ACCESS_TOKEN`；真实值只在目标服务器的私有 `.env` 填写 |

`mcp.example.com` 是示例域名，不是可使用的隧道入口；账号占位符也不是实际授权账号。账号和域名目前由源码常量配置，不会自动从 `.env` 读取。首次部署前需一起替换，不能用 `*` 放宽身份、Host 或 Origin 校验。现有线上配置不要被本目录的占位模板覆盖。

## 文件入口

| 目录或文档 | 内容 |
| --- | --- |
| [01_代码与脚本](完整部署/01_代码与脚本/) | 网关、仓库工具、认证策略、启停脚本和配置示例 |
| [部署指南](完整部署/02_部署文档/部署指南.md) | 已替换账号和域名的部署参考 |
| [服务启停说明](完整部署/02_部署文档/服务启停说明.md) | 后台进程、日志和停止方式 |
| [03_诊断与验收](完整部署/03_诊断与验收/) | 扩展网关测试、诊断程序及旧项目迁移清单工具 |
| [05_历史资料](完整部署/05_历史资料/) | 历史配置示例与旧版测试 |

## 运行前提

原资料记录的运行环境为 Python 3.14.4、FastMCP/fastmcp-slim 4.0.11、MCP 2.3.0。源码会检查这三个 Python 包的准确版本，还引用 `httpx2`、`mcp_types`、`jsonschema` 等模块。原包未提供独立依赖锁文件，本次没有新增或猜测依赖版本。

后端脚本面向 Linux，依赖 Bash、GNU coreutils、util-linux。网关在 `127.0.0.1:8765` 提供 `/mcp`。公网入口由共享 Caddy 提供。

服务固定读取 `/opt/gitee-mcp-gateway/gateway/.env`，要求它是权限为 `600` 的普通文件。所需配置名称：

| 配置 | 用途 |
| --- | --- |
| `GITHUB_CLIENT_ID`、`GITHUB_CLIENT_SECRET` | GitHub OAuth App |
| `GITEE_ACCESS_TOKEN` | 上游 Gitee 访问凭证 |
| `GITEE_MODE` | `READ` 或 `WRITE` 模式 |

网关调用 GitHub OAuth/API 及 Gitee MCP/API。仓库中的账号和域名使用占位符，部署时从原配置核对。

## 后端恢复与验收

现网后端恢复使用 [独立启停脚本](完整部署/02_部署文档/服务启停说明.md)。原双进程脚本、旧域名部署流程和历史验收保存在 [共享 ngrok 资料](完整部署/05_历史资料/shared-ngrok/00_归档索引.md)。

原部署目录 `/opt/gitee-mcp-gateway/gateway/` 将网关源码和测试文件平铺。离线测试使用该服务的原虚拟环境：

```bash
cd /opt/gitee-mcp-gateway/gateway
/opt/gitee-mcp-gateway/.venv/bin/python test_gateway_tools.py
```

未认证的回环 `/mcp` 响应为 `401`。公网验收还需完成 OAuth、列工具和已授权只读调用。原八文件迁移清单仍沿用自己的字节基准。

## 验证范围

导入时检查 ZIP CRC、18 个文件的逐字节内容与 SHA-256、Python 源码解析、Shell 语法、仓库结构及仓库检查工具的测试。FastMCP、`httpx2` 和 `mcp_types` 当前未安装，原网关的离线功能测试、真实 OAuth/Gitee 连接及隧道启动尚未运行。

本次清理另做原账号/域名残留检查、ZIP 与 Finder 元数据检查、Python 语法解析、Shell 语法及当前清单哈希核对。未运行原网关或隧道，未安装依赖，未测试生产 OAuth/Gitee 连接。

返回 [仓库首页](../../README.md)。检查与清理记录见 [敏感信息检查](../../headscale/fastmcp-security-review.md)。
