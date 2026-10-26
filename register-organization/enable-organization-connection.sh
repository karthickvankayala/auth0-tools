#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -z "${PYTHON_BIN:-}" ]]; then
  if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
  elif [[ -x "$SCRIPT_DIR/../manage-branding/.venv/bin/python" ]]; then
    PYTHON_BIN="$SCRIPT_DIR/../manage-branding/.venv/bin/python"
  else
    PYTHON_BIN=python3
  fi
fi
exec "$PYTHON_BIN" "$SCRIPT_DIR/enable_organization_connection.py" "$@"
