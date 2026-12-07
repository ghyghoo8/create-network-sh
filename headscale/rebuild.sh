#!/usr/bin/env bash
printf '%s\n' 'The shared-ngrok rebuild is archived at headscale/archive/shared-ngrok/rebuild.sh.' \
    'For the live Caddy deployment use ingress/README.md.' \
    'For existing Headscale state use headscale/安装与管理教程.md#service-lifecycle.'
case "${1:-}" in
    ''|--help|-h) exit 0 ;;
    *) exit 1 ;;
esac
