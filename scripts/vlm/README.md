# vLLM local stack (VLM-AutoLister)

These scripts start **vLLM** (OpenAI-compatible `POST /v1/chat/completions`) and point **FastAPI** at it. The Next.js app should keep calling **FastAPI on port 8000** (`NEXT_PUBLIC_API_BASE_URL`); do not point the browser directly at vLLM.

The same end-to-end flow (setup, session order, verification, small-VRAM tips) is summarized in the main runbook: **[docs/LOCAL_INFERENCE.md](../../docs/LOCAL_INFERENCE.md)** → *vLLM full stack (repository scripts)*.

## Prerequisites

- NVIDIA GPU + driver + a **CUDA-compatible vLLM wheel** installed into [`backend/.venv`](../../backend/.venv) (from repo root: `backend/.venv`).
- Optional: `hf auth login` or `HF_TOKEN` in `.env` for gated models.

## Setup

```bash
cd /path/to/VLM-AutoLister
cp scripts/vlm/env.example scripts/vlm/.env
# edit scripts/vlm/.env if needed
./scripts/vlm/install-extras.sh   # optional: qwen-vl-utils + pin file; vLLM you may already have
chmod +x scripts/vlm/*.sh
```

## Run (two terminals)

**Terminal A — vLLM**

```bash
./scripts/vlm/start-vllm.sh
```

**Terminal B — FastAPI with correct `VLM_*` exports**

```bash
./scripts/vlm/start-backend.sh
```

**Terminal C — Next.js (if you are not already running it)**

```bash
npm run dev
```

## tmux example (one session)

```bash
tmux new-session -s vlml \; \
  send-keys './scripts/vlm/start-vllm.sh' C-m \; \
  split-window -h \; \
  send-keys './scripts/vlm/start-backend.sh' C-m \; \
  select-pane -t 0
```

Detach with `Ctrl-b d`, reattach: `tmux attach -t vlml`.

## Health checks

After vLLM has finished loading:

```bash
./scripts/vlm/healthcheck.sh
```

To print exports without starting the server:

```bash
source scripts/vlm/.env 2>/dev/null || true
./scripts/vlm/print-backend-env.sh
# eval "$(./scripts/vlm/print-backend-env.sh)"   # load into current shell
```

## `VLM_MODEL` must match the gateway

If you set `VLLM_SERVED_MODEL_NAME`, set **the same string** as the backend `VLM_MODEL` (the scripts do this automatically). Otherwise use the Hugging Face repo id returned by `GET /v1/models`.

## Ports

| Service  | Default port |
|----------|----------------|
| vLLM     | 8001           |
| FastAPI  | 8000           |
| Next.js  | 3000           |

See also [../../docs/LOCAL_INFERENCE.md](../../docs/LOCAL_INFERENCE.md).
