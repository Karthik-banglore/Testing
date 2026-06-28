#!/usr/bin/env bash
# Bootstrap the semantic code index for a repository.
#
# Usage (from repo root):
#   .cursor/skills/hermes-code-index/bootstrap_code_index.sh
#   .cursor/skills/hermes-code-index/bootstrap_code_index.sh --root /path/to/repo
#   .cursor/skills/hermes-code-index/bootstrap_code_index.sh --status
#
# Environment:
#   CODE_INDEX_PYTHON   override Python interpreter (default: ~/.cache/code-index/.venv/bin/python)

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${CODE_INDEX_PYTHON:-$HOME/.cache/code-index/.venv/bin/python}"

if [[ ! -x "$PYTHON" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
  else
    echo "error: no Python found. Set CODE_INDEX_PYTHON or install deps:" >&2
    echo "  pip install -r $SKILL_DIR/requirements.txt" >&2
    exit 1
  fi
fi

exec "$PYTHON" "$SKILL_DIR/scripts/bootstrap.py" "$@"
