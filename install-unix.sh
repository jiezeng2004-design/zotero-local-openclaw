#!/usr/bin/env bash
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OPENCLAW_DEST="$HOME/.openclaw/skills/zotero-local"
CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
CODEX_DEST="$CODEX_HOME_DIR/skills/zotero-local"

copy_skill() {
  local dest="$1"
  mkdir -p "$dest"
  # Keep existing destination directory but replace files shipped by this skill.
  cp -R "$SRC"/* "$dest"/
}

copy_skill "$OPENCLAW_DEST"
copy_skill "$CODEX_DEST"

echo "Installed zotero-local skill to:"
echo "- $OPENCLAW_DEST"
echo "- $CODEX_DEST"
echo "Optional checks: openclaw skills check && openclaw skills info zotero-local"
