#!/usr/bin/env bash
# Permanently delete every OpenCode session, across all projects.
#
# WARNING: If you run this from a terminal inside an active session, that
# session will be deleted too and the conversation will end. Run it from a
# normal terminal, or pass --keep-current ses_... to spare one session.
#
# Usage:
#   ./delete-all-sessions.sh --dry-run          # preview only
#   ./delete-all-sessions.sh                    # asks for confirmation
#   ./delete-all-sessions.sh -y                 # no confirmation
#   ./delete-all-sessions.sh --keep-current ID  # spare one session

set -euo pipefail

CLI_BASE="$HOME/.local/share/rune-opencode.stable/cli"

# Resolve the most recently installed version automatically so this script keeps
# working whenever a new CLI version replaces the current one.
CLI_DIR="$(find "$CLI_BASE" -mindepth 1 -maxdepth 1 -type d -printf '%T@ %p\n' \
           | sort -n | tail -1 | cut -d' ' -f2-)"
if [[ -z "$CLI_DIR" ]]; then
  echo "No OpenCode CLI version directory found under: $CLI_BASE" >&2
  exit 1
fi
CLI="$CLI_DIR/opencode-cli"

dry_run=false
assume_yes=false
keep_current=""

usage() {
  cat <<'EOF'
Usage: delete-all-sessions.sh [options]

Options:
  --dry-run             List sessions without deleting anything
  -y, --yes             Skip the confirmation prompt
  --keep-current ID     Do not delete this session ID
  -h, --help            Show this help
EOF
}

while (( $# > 0 )); do
  case "$1" in
    --dry-run) dry_run=true ;;
    -y|--yes) assume_yes=true ;;
    --keep-current)
      shift
      keep_current="${1:-}"
      [[ -n "$keep_current" ]] || { echo "--keep-current needs a session ID" >&2; exit 1; }
      ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
  shift
done

if [[ ! -x "$CLI" ]]; then
  echo "OpenCode CLI not found at: $CLI" >&2
  exit 1
fi

list_ids() {
  "$CLI" api session.list --param limit=1000 2>/dev/null | python3 -c '
import json, sys
keep = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    data = json.load(sys.stdin).get("data", [])
except Exception:
    data = []
for session in data:
    sid = session.get("id", "")
    if sid and sid != keep:
        print(sid)
' "$keep_current"
}

ids="$(list_ids)"
if [[ -z "$ids" ]]; then
  echo "No sessions to delete."
  exit 0
fi

count="$(printf '%s\n' "$ids" | wc -l | tr -d ' ')"
echo "Found $count session(s) to delete:"
printf '%s\n' "$ids" | sed 's/^/  /'

if $dry_run; then
  echo "Dry run — nothing deleted."
  exit 0
fi

if ! $assume_yes; then
  echo "This is permanent and cannot be undone."
  read -r -p "Type 'yes' to delete all $count sessions: " answer
  [[ "$answer" == "yes" ]] || { echo "Aborted."; exit 1; }
fi

deleted=0
failed=0
attempt=0
while (( attempt < 20 )); do
  ids="$(list_ids)"
  [[ -z "$ids" ]] && break
  progress=0
  while IFS= read -r id; do
    [[ -z "$id" ]] && continue
    if "$CLI" api session.remove --param "sessionID=$id" >/dev/null 2>&1; then
      deleted=$((deleted + 1))
      progress=$((progress + 1))
    else
      echo "Failed to delete $id" >&2
      failed=$((failed + 1))
    fi
  done <<< "$ids"
  (( progress > 0 )) || break
  attempt=$((attempt + 1))
done

echo "Deleted $deleted session(s)."
if (( failed > 0 )); then
  echo "Failed to delete $failed session(s)." >&2
  exit 1
fi
