#!/usr/bin/env bash
# Start the internal agent.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

if [ ! -f .env ]; then
  echo "ERROR: .env not found. Copy .env.example to .env and fill in your keys."
  exit 1
fi

echo "Starting internal agent..."
python main.py
