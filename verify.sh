#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
(cd 01_backend_tts && .venv/bin/python -m pip check && .venv/bin/python -m unittest discover -s tests -v)
01_backend_tts/.venv/bin/python -m unittest discover -s 07_tai_lieu_va_quy_trinh_agent/tests -v
01_backend_tts/.venv/bin/python -m unittest discover -s 08_ollama_story_engine/tests -v
(cd 02_frontend_remotion && npm run lint)
if [[ "${1:-}" = "--render" ]]; then
  ./produce.sh 07_tai_lieu_va_quy_trinh_agent/examples/demo.json
fi
