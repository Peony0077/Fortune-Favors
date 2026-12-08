#!/usr/bin/env bash
# Share the showcase page through a temporary Cloudflare quick tunnel.
# Serves ONLY this folder, on localhost; the public https://*.trycloudflare.com
# address is printed by cloudflared below. Stop with Ctrl+C (the link then dies).
# The address changes every time this is started.
set -euo pipefail
cd "$(dirname "$0")"
PORT=${PORT:-8765}
python3 -I -m http.server "$PORT" --bind 127.0.0.1 --directory . &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$PORT"
