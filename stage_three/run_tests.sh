#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

if [[ ! -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
    echo "Virtual environment not found. Run ./setup_venv.sh first." >&2
    exit 1
fi

exec "$SCRIPT_DIR/.venv/bin/python" -m pytest -v stage_three/tests
