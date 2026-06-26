#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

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

if command -v tailscale >/dev/null 2>&1; then
  TS_IP="$(tailscale ip -4 2>/dev/null || true)"
  if [ -n "$TS_IP" ]; then
    echo ""
    echo "  Local:     http://localhost:5173"
    echo "  Tailscale: http://${TS_IP}:5173"
    echo ""
  fi
fi

pnpm dev
