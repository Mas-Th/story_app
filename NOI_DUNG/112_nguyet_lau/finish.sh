#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec ./produce.sh NOI_DUNG/112_nguyet_lau/job.json "$@"
