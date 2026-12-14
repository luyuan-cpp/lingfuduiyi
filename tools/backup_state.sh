#!/usr/bin/env bash
# Atomic cron-friendly backup & one-click restore for 《灵符对弈》 LF_STATE_FILE on Linux servers.
set -euo pipefail

ACTION="${1:-backup}"
STATE_FILE="${LF_STATE_FILE:-/var/lib/lingfuduiyi/lf_lobby_state.json}"
BACKUP_DIR="${LF_BACKUP_DIR:-/var/backups/lingfuduiyi}"
KEEP_LATEST="${LF_BACKUP_KEEP:-48}"

mkdir -p "$BACKUP_DIR"

if [[ "$ACTION" == "backup" ]]; then
  [[ -f "$STATE_FILE" ]] || { echo "State file not found: $STATE_FILE" >&2; exit 1; }
  ts="$(date -u +%Y%m%d_%H%M%S)"
  dest="$BACKUP_DIR/lf_lobby_state_${ts}.json"
  cp -p "$STATE_FILE" "$dest"
  sha256sum "$dest" > "${dest}.sha256"
  ls -1t "$BACKUP_DIR"/lf_lobby_state_*.json 2>/dev/null | tail -n +$((KEEP_LATEST + 1)) | while read -r old; do
    rm -f "$old" "${old}.sha256"
  done
  echo "BACKUP_OK file=$dest"
elif [[ "$ACTION" == "restore" ]]; then
  src="${2:-$(ls -1t "$BACKUP_DIR"/lf_lobby_state_*.json 2>/dev/null | head -n 1)}"
  [[ -n "$src" && -f "$src" ]] || { echo "No backup found to restore" >&2; exit 1; }
  if [[ -f "${src}.sha256" ]]; then
    sha256sum -c "${src}.sha256"
  fi
  mkdir -p "$(dirname "$STATE_FILE")"
  cp -p "$src" "${STATE_FILE}.restore.tmp"
  mv -f "${STATE_FILE}.restore.tmp" "$STATE_FILE"
  echo "RESTORE_OK from=$src -> $STATE_FILE"
else
  echo "Usage: $0 [backup|restore <file>]" >&2
  exit 2
fi
