#!/usr/bin/env bash
set -euo pipefail
base="$(cd "$(dirname "$0")" && pwd)"
exec "$base/01_backend_tts/.venv/bin/python" "$base/07_tai_lieu_va_quy_trinh_agent/batch.py" "$@"
