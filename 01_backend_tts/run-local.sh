#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")"

if [[ -f .env ]]; then
  set -a
  # .env is a local shell-compatible config file; do not put untrusted text here.
  source .env
  set +a
fi

exec .venv/bin/uvicorn app.main:app \
  --reload --reload-dir app \
  --host "${API_HOST:-127.0.0.1}" \
  --port "${API_PORT:-8000}"
