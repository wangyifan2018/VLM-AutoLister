#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

vlm_load_dotenv
vlm_activate_venv
vlm_export_backend_env

cd "$VLM_REPO_ROOT/backend"
exec uvicorn main:app --reload --host 0.0.0.0 --port 8000
