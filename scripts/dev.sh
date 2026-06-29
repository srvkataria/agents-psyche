#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TAILSCALE=false
for arg in "$@"; do
  case "$arg" in
    --tailscale) TAILSCALE=true ;;
  esac
done

if [ "$TAILSCALE" = true ]; then
  export PSYCHE_DEV_HOST="0.0.0.0"
else
  export PSYCHE_DEV_HOST="127.0.0.1"
fi

free_port() {
  local port=$1
  local pids
  pids=$(lsof -ti:"$port" 2>/dev/null || true)
  if [ -n "$pids" ]; then
    echo "Port $port is in use — stopping existing process(es)..."
    echo "$pids" | xargs kill -9 2>/dev/null || true
    sleep 0.5
  fi
}

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv..."
  pip install uv 2>/dev/null || pip3 install uv
fi

echo "Syncing Python dependencies..."
uv sync --all-packages

echo "Installing Node dependencies..."
pnpm install

echo "Starting API server and playground..."
free_port 8000
free_port 5173

if [ "$TAILSCALE" = true ]; then
  echo ""
  echo "  Mode: Tailscale / LAN (binding 0.0.0.0)"
  echo "  Local:     http://localhost:5173"
  if command -v tailscale >/dev/null 2>&1; then
    TS_IP="$(tailscale ip -4 2>/dev/null || true)"
    if [ -n "$TS_IP" ]; then
      echo "  Tailscale: http://${TS_IP}:5173"
    fi
  fi
  echo ""
else
  echo ""
  echo "  Mode: localhost only (http://127.0.0.1:5173)"
  echo "  Use 'pnpm start --tailscale' to expose on your LAN / Tailscale IP."
  echo ""
fi

pnpm dev
