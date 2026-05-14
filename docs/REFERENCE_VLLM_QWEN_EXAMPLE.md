# Reference stack: vLLM + Qwen2.5-VL (example)

This is a **pattern** you can adapt; versions and CUDA wheels change often. Always follow the upstream docs for [Qwen2.5-VL](https://github.com/QwenLM/Qwen2.5-VL) and [vLLM](https://docs.vllm.ai).

## Layout

```text
┌─────────────┐   OpenAI API   ┌──────────────┐   HTTP   ┌──────────────────┐
│  Next.js    │ ─────────────► │   FastAPI    │ ───────► │ vLLM :8001 /v1   │
│  :3000      │                │   :8000      │          │ Qwen2.5-VL       │
└─────────────┘                └──────────────┘          └──────────────────┘
```

## 1) Start vLLM (example flags only)

Pick a free port (e.g. `8001`) and a model id you actually pulled/built. Example shape:

```bash
# Illustrative only — replace image / model / GPU flags with your install.
docker run --gpus all -p 8001:8000 \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  vllm/vllm-openai:latest \
  --model Qwen/Qwen2.5-VL-7B-Instruct \
  --host 0.0.0.0 --port 8000
```

Native installs use the same OpenAI server surface: `POST /v1/chat/completions`.

## 2) Point FastAPI at vLLM

```bash
export VLM_BASE_URL="http://127.0.0.1:8001/v1"
export VLM_MODEL="Qwen/Qwen2.5-VL-7B-Instruct"
# Optional: enable OpenAI json mode on first attempt (auto-fallback on 400)
export VLM_JSON_RESPONSE_FORMAT=1
cd backend && uvicorn main:app --reload --port 8000
```

## 3) Two-hop (vision facts + small LLM)

If the same server hosts a text-only model, you can reuse the base URL:

```bash
export TWO_HOP=1
export LLM_MODEL="Qwen/Qwen2.5-1.5B-Instruct"
# Optional separate text endpoint:
# export LLM_BASE_URL="http://127.0.0.1:8002/v1"
```

## 4) Ollama alternative

When your `ollama` build exposes OpenAI compatibility on port `11434`:

```bash
export VLM_BASE_URL="http://127.0.0.1:11434/v1"
export VLM_MODEL="qwen2.5vl:7b"   # must match `ollama list` id
```

## 5) CI / tests without a GPU

The Python tests under `backend/tests/` exercise JSON parsing, channel packs, and the **mock** pipeline path — no GPU required (`pytest` + `requirements-dev.txt`).
