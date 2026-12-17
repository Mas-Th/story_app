#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
exec "$root/01_backend_tts/.venv/bin/python" "$root/07_tai_lieu_va_quy_trinh_agent/pipeline.py" "$@"
