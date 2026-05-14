#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$SCRIPT_DIR/common.sh"

vlm_load_dotenv
vlm_export_backend_env

echo "export VLM_BASE_URL=\"$VLM_BASE_URL\""
echo "export VLM_MODEL=\"$VLM_MODEL\""
if [[ -n "${VLM_API_KEY:-}" ]]; then
  echo "export VLM_API_KEY=\"$VLM_API_KEY\""
fi
if [[ -n "${VLM_JSON_RESPONSE_FORMAT:-}" ]]; then
  echo "export VLM_JSON_RESPONSE_FORMAT=\"$VLM_JSON_RESPONSE_FORMAT\""
fi
