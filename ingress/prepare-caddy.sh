#!/bin/sh
set -eu

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ ! -d "$1" ]; then
    echo "Usage: $0 staging-directory [official-release-archive]" >&2
    exit 2
fi

version=2.11.7
archive_name="caddy_${version}_linux_amd64.tar.gz"
archive_sha256=727b91701a392de6ebc5027509f548bf39979e5216340d0faed8fa5e69c84f8b
binary_sha256=678ade3bfc088749c81a681adc603333ee0bb023b6a6cfe3c0f58bef8ff854e9
workdir=$(mktemp -d)
trap 'rm -rf -- "$workdir"' EXIT

if [ "$#" -eq 2 ]; then
    cp -- "$2" "$workdir/$archive_name"
else
    curl --fail --silent --show-error --location --retry 2 \
        --proto '=https' --proto-redir '=https' --connect-timeout 15 --max-time 300 \
        --output "$workdir/$archive_name" \
        "https://github.com/caddyserver/caddy/releases/download/v$version/$archive_name"
fi

(
    cd "$workdir"
    printf '%s  %s\n' "$archive_sha256" "$archive_name" | sha256sum -c -
    tar -xzf "$archive_name" caddy
    printf '%s  caddy\n' "$binary_sha256" | sha256sum -c -
)
install -m 0755 "$workdir/caddy" "$1/caddy"
printf 'Caddy v%s (Linux amd64): %s/caddy\n' "$version" "$1"
