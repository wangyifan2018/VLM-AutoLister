#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

vlm_load_dotenv
vlm_activate_venv

export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"

MODEL="${VLLM_MODEL:-cyankiwi/Qwen3-VL-2B-Instruct-AWQ-4bit}"
BIND_HOST="${VLLM_BIND_HOST:-0.0.0.0}"
PORT="${VLLM_PORT:-8001}"
MAX_LEN="${VLLM_MAX_MODEL_LEN:-8192}"

API_ARGS=(--model "$MODEL" --host "$BIND_HOST" --port "$PORT" --max-model-len "$MAX_LEN")

if [[ "${VLLM_LIMIT_VIDEO:-1}" == "1" ]]; then
  API_ARGS+=(--limit-mm-per-prompt.video 0)
fi

if [[ -n "${VLLM_SERVED_MODEL_NAME:-}" ]]; then
  API_ARGS+=(--served-model-name "$VLLM_SERVED_MODEL_NAME")
fi

if [[ -n "${VLLM_GPU_MEMORY_UTILIZATION:-}" ]]; then
  API_ARGS+=(--gpu-memory-utilization "$VLLM_GPU_MEMORY_UTILIZATION")
fi

if [[ -n "${VLLM_EXTRA_ARGS:-}" ]]; then
  # shellcheck disable=SC2206
  EXTRA=($VLLM_EXTRA_ARGS)
  API_ARGS+=("${EXTRA[@]}")
fi

if command -v vllm &>/dev/null; then
  exec vllm serve "${API_ARGS[@]}"
fi

exec python -m vllm.entrypoints.openai.api_server "${API_ARGS[@]}"
