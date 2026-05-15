#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 1 ]; then
  echo "Usage: bash publish-to-github.sh git@github.com:USER/REPO.git"
  exit 1
fi
REPO_URL="$1"
git init
git branch -M main
git add .
git commit -m "Initial release: zotero-local OpenClaw skill v0.1"
git remote add origin "$REPO_URL"
git push -u origin main
echo "Published to $REPO_URL"
