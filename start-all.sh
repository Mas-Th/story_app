#!/usr/bin/env bash
set -Eeuo pipefail

YOUTUBE_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$YOUTUBE_ROOT"
exec python3 "$YOUTUBE_ROOT/start_all.py"
