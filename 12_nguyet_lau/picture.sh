#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec ./produce.sh 12_nguyet_lau/job.json "$@"
