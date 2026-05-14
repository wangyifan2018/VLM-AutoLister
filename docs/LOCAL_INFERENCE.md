# Local inference runbook

VLM-AutoLister is **Local-First**: the browser talks to **your** FastAPI instance, and FastAPI talks to **your** OpenAI-compatible gateway (vLLM, Ollama, LM Studio, llama.cpp server, etc.). Nothing here requires a proprietary SaaS.

## Environment variables (backend)

| Variable | Purpose |
|----------|---------|
| `VLM_BASE_URL` | Base URL including `/v1` for an OpenAI-compatible API (e.g. `http://127.0.0.1:11434/v1` for Ollama). If unset, the API returns the **mock** listing after `MOCK_DELAY_SECONDS`. |
| `VLM_API_KEY` | Optional bearer token for the gateway. |
| `VLM_MODEL` | Vision-language model id served by the gateway. |
| `TWO_HOP` | `true` / `1` to run **vision facts → text LLM** instead of a single multimodal call. |
| `LLM_BASE_URL` | Optional separate text-only gateway; defaults to `VLM_BASE_URL` when unset. |
| `LLM_MODEL` | Text model id (required when `TWO_HOP` is enabled). |
| `HTTP_TIMEOUT_SECONDS` | Upstream HTTP timeout (default `120`). |
| `MAX_IMAGE_BYTES` | Max decoded image size (default `12582912` = 12 MiB). |
| `MAX_BASE64_INPUT_CHARS` | Max length of the `image_base64` string before decoding (default `20971520`). |
| `JSON_PARSE_RETRIES` | Extra retries when the model returns non-parseable JSON (default `2`). |
| `VLM_JSON_RESPONSE_FORMAT` | `1` / `true` to send OpenAI `response_format: json_object` on the first attempt (falls back automatically on HTTP 400). |
| `CORS_ORIGINS` | Comma-separated browser origins; default `*` when unset. |
| `API_KEYS` | Comma-separated accepted `X-API-Key` values; when empty, auth is disabled. |
| `RATE_LIMIT_PER_MINUTE` | Per-IP sliding window cap for `/api/*` (default `30`; set `0` to disable). |

See also: **[REFERENCE_VLLM_QWEN_EXAMPLE.md](REFERENCE_VLLM_QWEN_EXAMPLE.md)** for a concrete vLLM + Qwen2.5-VL style layout.

Script-level details, tmux layout, and `print-backend-env.sh`: **[scripts/vlm/README.md](../scripts/vlm/README.md)**.

## vLLM full stack (repository scripts)

Use this when you run **vLLM on the host** (same pattern as [REFERENCE_VLLM_QWEN_EXAMPLE.md](REFERENCE_VLLM_QWEN_EXAMPLE.md)), but with the repo’s **bash helpers** under `scripts/vlm/`. Default ports: **vLLM 8001**, **FastAPI 8000**, **Next.js 3000** (UI always talks to FastAPI, not to vLLM).

### One-time setup

1. **Python venv** (from repo root): `cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. **vLLM** (CUDA-specific): install a matching `vllm` wheel into `backend/.venv` the way your GPU/OS requires. Optional extras file: `backend/requirements-vllm.txt`; installer: `./scripts/vlm/install-extras.sh`
3. **Scripts executable** (once): `chmod +x scripts/vlm/*.sh`
4. **Local config**: `cp scripts/vlm/env.example scripts/vlm/.env` and edit `VLLM_MODEL`, ports, or Hugging Face `HF_TOKEN` if needed. (`scripts/vlm/.env` is gitignored.)

### Every session (order matters)

1. **Terminal A — vLLM** (wait until weights compile/load finish; first run can take several minutes):

   ```bash
   ./scripts/vlm/start-vllm.sh
   ```

2. **Terminal B — FastAPI** (loads `scripts/vlm/.env` and sets `VLM_BASE_URL` / `VLM_MODEL` for you):

   ```bash
   ./scripts/vlm/start-backend.sh
   ```

3. **Terminal C — Next.js** (if the UI is not already running):

   ```bash
   npm run dev
   ```

### Verify

- After vLLM reports **Application startup complete** (or equivalent), run `./scripts/vlm/healthcheck.sh`, or manually:

  ```bash
  curl -s http://127.0.0.1:8001/v1/models | head -c 500
  curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/docs
  ```

- `VLM_MODEL` must match the **`id`** returned by `GET /v1/models` (or your `VLLM_SERVED_MODEL_NAME` if you set one in `.env`; the start scripts align `VLM_MODEL` with that).

### Small VRAM (e.g. 6GB class GPUs)

If vLLM exits with **insufficient free VRAM** at startup, or with **no memory for KV cache blocks** after the model loads, lower **`VLLM_MAX_MODEL_LEN`** and/or tune **`VLLM_GPU_MEMORY_UTILIZATION`**, and consider **`VLLM_EXTRA_ARGS=--enforce-eager`** to reduce CUDA graph pressure. Commented presets live in **`scripts/vlm/env.example`**.

### Stop

Use **Ctrl+C** in each terminal, or stop the relevant `vllm` / `uvicorn` processes.

## macOS (Apple Silicon, MLX ecosystem)

- Typical path: run a **local MLX or llama.cpp** build that exposes an OpenAI-compatible HTTP server, or use **Ollama** with a Qwen-VL capable build if available on your stack.
- Point `VLM_BASE_URL` at that server; keep the Next.js app on `localhost:3000` posting to `localhost:8000` (FastAPI) so the browser never bypasses your API layer.

## Windows (NVIDIA desktop / laptop)

- Install the vendor driver + CUDA runtime expected by your inference stack (vLLM / Ollama / LM Studio).
- Bind the gateway to `127.0.0.1` for development; use `host.docker.internal` from Docker if the model runs on the host and the API runs in a container.

## Linux (NVIDIA server or workstation)

- Same pattern: OpenAI-compatible server on a local port, `VLM_BASE_URL` set accordingly.
- For production, put FastAPI behind a reverse proxy and add authentication (not included by default).

## Docker Compose

From the repository root:

```bash
docker compose up --build
```

Set `VLM_BASE_URL` in a `.env` file next to `docker-compose.yml` when you are ready to hit a real model; otherwise the container still serves **mock** listings for UI testing.

## Version matrix (sanity)

| Component | Tested baseline (dev) |
|-----------|------------------------|
| Python | 3.10+ (Dockerfile uses 3.12) |
| Node.js | 20+ |
| FastAPI / Pydantic | see `backend/requirements.txt` |

Exact CUDA / MLX / model builds change frequently — treat the upstream model project as the source of truth for install steps.
