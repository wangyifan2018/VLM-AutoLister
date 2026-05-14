#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

vlm_require_venv
# shellcheck disable=SC1090
source "$VLM_BACKEND_VENV_BIN"

cd "$VLM_REPO_ROOT/backend"
pip install -r requirements-vllm.txt
