#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

vlm_load_dotenv

VLLM_URL="${VLLM_HEALTH_URL:-http://${VLLM_HOST:-127.0.0.1}:${VLLM_PORT:-8001}}"
FASTAPI_URL="${FASTAPI_HEALTH_URL:-http://127.0.0.1:8000}"

echo "==> vLLM GET ${VLLM_URL}/v1/models"
# Store output first so a curl failure is not masked by head's exit code.
vllm_body="$(curl -sfS "${VLLM_URL}/v1/models")" || {
  echo ""
  echo "vLLM: failed (is start-vllm.sh running?)" >&2
  exit 1
}
echo "${vllm_body}" | head -c 2000
echo ""
echo "vLLM: ok"

echo ""
echo "==> FastAPI GET ${FASTAPI_URL}/docs (optional)"
code="$(curl -sfS -o /dev/null -w "%{http_code}" "${FASTAPI_URL}/docs" || true)"
if [[ "${code:-}" == "200" ]]; then
  echo "FastAPI: ok"
else
  echo "FastAPI: not reachable (expected if you have not started start-backend.sh)" >&2
fi
