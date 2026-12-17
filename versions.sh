#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec 01_backend_tts/.venv/bin/python 07_tai_lieu_va_quy_trinh_agent/pipeline.py --versions "$@"
