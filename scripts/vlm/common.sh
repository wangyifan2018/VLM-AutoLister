# Shared helpers for scripts/vlm/*.sh
# shellcheck shell=bash

VLM_SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VLM_REPO_ROOT="$(cd "$VLM_SCRIPTS_DIR/../.." && pwd)"
VLM_BACKEND_VENV="$VLM_REPO_ROOT/backend/.venv"
VLM_BACKEND_VENV_BIN="$VLM_BACKEND_VENV/bin/activate"

vlm_load_dotenv() {
  local f="$VLM_SCRIPTS_DIR/.env"
  if [[ -f "$f" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "$f"
    set +a
  fi
}

vlm_require_venv() {
  if [[ ! -f "$VLM_BACKEND_VENV_BIN" ]]; then
    echo "error: missing $VLM_BACKEND_VENV — create it under repo root: python3 -m venv backend/.venv && pip install -r backend/requirements.txt" >&2
    exit 1
  fi
}

vlm_activate_venv() {
  vlm_require_venv
  # shellcheck disable=SC1090
  source "$VLM_BACKEND_VENV_BIN"
}

# Sets exports consumed by FastAPI (see docs/LOCAL_INFERENCE.md).
vlm_export_backend_env() {
  local host="${VLLM_HOST:-127.0.0.1}"
  local port="${VLLM_PORT:-8001}"
  export VLM_BASE_URL="http://${host}:${port}/v1"
  if [[ -n "${VLLM_SERVED_MODEL_NAME:-}" ]]; then
    export VLM_MODEL="$VLLM_SERVED_MODEL_NAME"
  else
    export VLM_MODEL="${VLLM_MODEL:-cyankiwi/Qwen3-VL-2B-Instruct-AWQ-4bit}"
  fi
  if [[ -n "${VLM_API_KEY:-}" ]]; then
    export VLM_API_KEY
  fi
  if [[ -n "${VLM_JSON_RESPONSE_FORMAT:-}" ]]; then
    export VLM_JSON_RESPONSE_FORMAT
  fi
}
