#!/bin/sh
# Render a site name into an existing private staging directory.
set -eu
if [ "$#" -ne 2 ] || [ ! -d "$2" ]; then
    echo 'Usage: render-caddy.sh hostname staging-directory' >&2
    exit 2
fi
host=$1
case "$host" in
    ''|*[!a-z0-9.-]*|example.com|*.example.com|*.example.org|*.example.net|*.invalid|*.test)
        echo 'Provide the actual lower-case deployment hostname' >&2
        exit 2 ;;
esac
if [ "${#host}" -gt 253 ] || ! printf '%s\n' "$host" |
    grep -Eq '^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$'; then
    echo 'Invalid hostname' >&2
    exit 2
fi
template=$(dirname "$0")/Caddyfile
[ "$(grep -c '^mcp\.example\.com {$' "$template")" = 1 ] || exit 1
umask 077
set -C
sed "s/^mcp\\.example\\.com {\$/$host {/" "$template" > "$2/Caddyfile"
