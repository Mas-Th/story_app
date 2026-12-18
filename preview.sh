#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
if [[ $# == 2 && $1 =~ ^[0-9]{3,}$ && $2 =~ ^[0-9]+$ ]]; then
  job="$("$root/data.sh" --select "$1" --chapter "$2")"
elif [[ $# == 1 && $1 =~ ^[0-9]{3,}$ ]]; then
  job="$("$root/data.sh" --select "$1")"
elif [[ $# == 1 ]]; then
  job="$1"
else
  echo "Dùng ./preview.sh 116 hoặc ./preview.sh 115 1 hoặc ./preview.sh đường-dẫn/job.json" >&2
  exit 2
fi
exec "$root/produce.sh" --preview -- "$job"
