#!/usr/bin/env bash
set -Eeuo pipefail

N8N_PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
YOUTUBE_ROOT="$(cd "$N8N_PROJECT_DIR/.." && pwd)"

if ! command -v n8n >/dev/null 2>&1; then
  NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  if [[ -s "$NVM_DIR/nvm.sh" ]]; then
    # Make the user's globally installed n8n available in non-login shells.
    # shellcheck disable=SC1090
    source "$NVM_DIR/nvm.sh"
  fi
fi

if ! command -v n8n >/dev/null 2>&1; then
  echo "Không tìm thấy n8n. Hãy cài Node.js và n8n trước." >&2
  exit 127
fi

mkdir -p "$N8N_PROJECT_DIR/data"

export N8N_USER_FOLDER="${N8N_USER_FOLDER:-$N8N_PROJECT_DIR/data}"
export N8N_LISTEN_ADDRESS="${N8N_LISTEN_ADDRESS:-127.0.0.1}"
export N8N_PORT="${N8N_PORT:-5678}"
export N8N_RESTRICT_FILE_ACCESS_TO="${N8N_RESTRICT_FILE_ACCESS_TO:-$YOUTUBE_ROOT}"
export N8N_BLOCK_FILE_ACCESS_TO_N8N_FILES="${N8N_BLOCK_FILE_ACCESS_TO_N8N_FILES:-true}"
export N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS="${N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS:-true}"
export DB_SQLITE_POOL_SIZE="${DB_SQLITE_POOL_SIZE:-2}"
export N8N_RUNNERS_ENABLED="${N8N_RUNNERS_ENABLED:-true}"
export N8N_BLOCK_ENV_ACCESS_IN_NODE="${N8N_BLOCK_ENV_ACCESS_IN_NODE:-true}"
export N8N_GIT_NODE_DISABLE_BARE_REPOS="${N8N_GIT_NODE_DISABLE_BARE_REPOS:-true}"
export N8N_SECURE_COOKIE="${N8N_SECURE_COOKIE:-false}"

echo "n8n: http://127.0.0.1:$N8N_PORT"
echo "File access allowed under: $N8N_RESTRICT_FILE_ACCESS_TO"
exec n8n start
