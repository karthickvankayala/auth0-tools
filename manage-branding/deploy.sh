#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ "${1:-}" != "--env" || -z "${2:-}" ]]; then
  echo "Usage: bash deploy.sh --env dev|sandbox|staging|prod [--allow-missing]" >&2
  exit 1
fi
BRANDING_ENV="$2"
shift 2
PYTHON_BIN="${PYTHON_BIN:-${SCRIPT_DIR}/.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" && "$PYTHON_BIN" == "${SCRIPT_DIR}/.venv/bin/python" ]]; then
  PYTHON_BIN=python3
fi
exec "$PYTHON_BIN" "$SCRIPT_DIR/manage_environment.py" --env "$BRANDING_ENV" deploy "$@"
