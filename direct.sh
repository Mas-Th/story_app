#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec 01_backend_tts/.venv/bin/python 10_director/direct.py "$@"
