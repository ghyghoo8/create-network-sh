"""Read-only review of publishable files. Never print matching source text."""
import argparse
import ipaddress
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = set("""
agent-plugins.org api.gitee.com api.ipify.org caddyserver.com cdn.jsdelivr.net
chatgpt.com controlplane.tailscale.com developers.openai.com docs.vultr.com
get.hy2.sh ghcr.io gitee.com github.com gofastmcp.com headplane.net headscale.net
learn.chatgpt.com man7.org modelcontextprotocol.io ngrok.com nodejs.org pypi.org
segmentfault.com tailscale.com www.bing.com www.freedesktop.org www.gstatic.com
test-gateway.ngrok-free.dev your-assigned-name.ngrok-free.dev localhost
""".split())
EXAMPLE = ("example.com", "example.org", "example.net", "test", "invalid")
NETWORKS = set("10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10 17.0.0.0/8 fd7a:115c:a1e0::/48".split())
IP = re.compile(r"(?<![a-zA-Z0-9_])(?:\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]*:[0-9a-fA-F:]+:[0-9a-fA-F:]*)(?:/\d+)?(?![a-zA-Z0-9_])")
URL = re.compile(r"\b(?:https?|wss?|ssh)://([a-z0-9_.@:-]+)", re.I)
RULES = {
    "个人目录": re.compile(r"(?<![\w.])(?:/Users/|/home/|[a-z]:[\\/]Users[\\/])[a-z0-9_-]+", re.I),
    "凭据": re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|gh[pousr]_\w{30,}|github_pat_\w{30,}|\bsk-[\w-]{24,}|AKIA[A-Z0-9]{16}|xox[baprs]-[\w-]{16,}|eyJ[\w-]{10,}\.eyJ[\w-]+\.[\w-]+|Bearer\s+[\w.-]{24,}", re.I),
    "部署域名": re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:online|internal|lan)\b", re.I),
    "内部标识": re.compile(r"\b(?!00000000-0000-4000-8000-)[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b", re.I),
}
SECRET = re.compile(r"""(?i)^\s*(?:export\s+)?["']?\w*(?:password|api_key|token|secret)["']?\s*[:=]\s*(["']?)([a-z0-9_+./=-]{8,})""")
SITE = re.compile(r"^\s*(?:server:\s*[\"']?)?([a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,})(?:\s+\{|[\"']?\s*$)", re.I)


def findings(line):
    for kind, pattern in RULES.items():
        if pattern.search(line):
            yield kind
    for value in IP.findall(line):
        try:
            addr = ipaddress.ip_address(value.split('/')[0])
        except ValueError:
            continue
        if (addr.is_loopback or addr.is_unspecified or value in NETWORKS
                or str(addr).startswith(("192.0.2.", "198.51.100.", "203.0.113.", "2001:db8:"))):
            continue
        yield "主机地址"
    matches = list(URL.finditer(line))
    if line.strip().endswith("{") or line.strip().startswith("server:"):
        matches.extend(SITE.finditer(line))
    for match in matches:
        authority = match[1].lower()
        host = authority.split("@")[-1].split(":")[0].rstrip(".")
        if not host or host.startswith("your_") or re.fullmatch(r"[\d.]+", host):
            continue
        if any(host == suffix or host.endswith("." + suffix) for suffix in EXAMPLE):
            continue
        if host not in PUBLIC or ("@" in authority and ":" in authority.split("@")[0]):
            yield "域名或认证 URL"
    match = SECRET.match(line)
    if not match:
        return
    quote, value = match.groups()
    if not quote and (line[match.end():].startswith(("(", "[", ",")) or value == "client_secret"):
        return
    if not value.lower().startswith(("your_", "replace_", "offline-only-", "hook-password-that-", "oauth-smoke-private-")):
        yield "疑似凭据赋值"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="read the Git index")
    args = parser.parse_args()
    extra = [] if args.staged else ["--others", "--exclude-standard"]
    files = git("ls-files", "-z", "--cached", *extra).decode().split("\0")[:-1]
    errors = checked = 0
    for name in files:
        path = ROOT / name
        if not args.staged and not path.is_symlink() and not path.exists():
            continue
        checked += 1
        if args.staged:
            data = git("show", ":" + name)
        elif path.is_symlink():
            data = str(path.readlink()).encode()
        else:
            data = path.read_bytes()
        try:
            lines = data.decode().splitlines() if b"\0" not in data else None
        except UnicodeDecodeError:
            lines = None
        private_env = path.name.startswith(".env") and not name.endswith(".example")
        if lines is None or private_env or path.suffix in {".key", ".pem", ".p12", ".pfx"}:
            print(f"{name}: 需检查的私有文件或二进制")
            errors += 1
            continue
        for number, line in enumerate(lines, 1):
            for kind in sorted(set(findings(line))):
                print(f"{name}:{number}: {kind}")
                errors += 1
    print(f"{checked} files, {errors} findings")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
