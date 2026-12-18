#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec 01_backend_tts/.venv/bin/python 08_ollama_story_engine/auto_preview.py "$@"
