#!/usr/bin/env bash
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.openclaw/skills/zotero-local"
mkdir -p "$DEST"
cp -R "$SRC"/* "$DEST"/
echo "Installed zotero-local skill to $DEST"
echo "Now run: openclaw skills check && openclaw skills info zotero-local"
