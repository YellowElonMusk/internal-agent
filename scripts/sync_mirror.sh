#!/usr/bin/env bash
# Force a mirror refresh. Run this after each release.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

echo "Syncing codebase mirror..."
python -m mirror.sync

echo "Done."
