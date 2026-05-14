<div align="center">

# VLM-AutoLister

### Turn product photos into marketplace-ready copy — **on your hardware.**

[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Qwen-VL](https://img.shields.io/badge/VLM-Qwen--VL-7C3AED?style=for-the-badge)](https://github.com/QwenLM/Qwen2.5-VL)

**Local-first · Open stack · Zero mandatory SaaS**

[Features](#-features) · [Architecture](#-architecture) · [Getting Started](#-getting-started) · [Roadmap](#-roadmap)

</div>

---

## The “Why”

Cross-border sellers live in a paradox: **the photo is your moat** — angles, packaging, defects, and supplier tells — yet most “AI listing” products want that image on **their** cloud. That is a non-starter for serious operators who protect sourcing intelligence and move fast on volatile SKUs.

**VLM-AutoLister** is an opinionated workspace: upload a SKU shot, pick channel + language + tone, and get **SEO title, bullets, long description, and keywords** — with the inference path designed to stay **under your control**. Pair a modern web UI with a **FastAPI** service and plug in **Qwen-VL** (or any compatible open multimodal model) so creativity scales without renting another ERP seat.

---

## Demo

<p align="center">
  <img
    src="docs/assets/dashboard-preview.png"
    alt="VLM-AutoLister — dark dashboard with upload panel and generated listing cards"
    width="960"
  />
  <br />
  <sub>Replace <code>docs/assets/dashboard-preview.png</code> with a real product screenshot when you ship visuals.</sub>
</p>

---

## Features

|  |  |
|--|--|
| 🔒 **Local-first privacy** | Product images are sent to **your** API (`localhost` or self-hosted). No mandatory upload to a closed SaaS “black box”. |
| 🧠 **Vision + language stack** | Built around **Qwen-VL-class** open multimodal models + **FastAPI** for a clear, hackable inference boundary. |
| 💸 **Zero SaaS subscription** | No per-seat ERP tax to generate listing copy. You own the runtime — cloud GPU is optional, not required for the architecture. |
| 🖥️ **Operator-grade UI** | **Next.js (App Router)** + **Tailwind** + **shadcn/ui** — drag & drop, skeleton loading, toasts, one-click copy per block. |
| 🧾 **Strict API contracts** | **Pydantic** schemas on the server mirror **TypeScript** types on the client — fewer “works on my machine” integration bugs. |
| 🌐 **Channel-aware presets** | Platform / language / tone selectors ready to drive prompts and compliance rules as the model layer matures. |

---

## Architecture

High-level flow: the browser never needs a proprietary listing API — only your FastAPI instance. The multimodal model can run on the same machine (dev), a local GPU box, or a self-managed endpoint.

```mermaid
flowchart TB
  subgraph Browser["Browser (seller workstation)"]
    UI["Next.js dashboard\n(client fetch to FastAPI)"]
  end

  subgraph YourInfra["Your infrastructure (local or VPC)"]
    API["FastAPI + Uvicorn\n/api/v1/generate-listing"]
    VLM["Qwen-VL class VLM\n(OpenAI-compatible HTTP)"]
    LLM["Text LLM\n(optional second hop)"]
    API --> VLM
    API --> LLM
  end

  UI -->|"POST JSON: image_base64, platform, language, tone"| API
  API -->|"title, bullet_points, description, keywords"| UI
```

When `TWO_HOP=true` and `LLM_MODEL` is set, the FastAPI service first calls the **VLM** for structured `ProductFacts`, then the **text LLM** for channel/locale-optimized `ListingResponse` JSON. Otherwise a **single multimodal** call returns the listing directly. If `VLM_BASE_URL` is unset, the API serves a **mock** listing for UI development.

| Layer | Stack |
|-------|--------|
| **Frontend** | Next.js 16 · React 19 · TypeScript · Tailwind CSS v4 · shadcn/ui (Base UI) · Lucide · Sonner |
| **Backend** | Python 3.10+ · FastAPI · Pydantic v2 · Uvicorn · httpx |
| **VLM (target)** | [Qwen2.5-VL](https://github.com/QwenLM/Qwen2.5-VL) or compatible open VLMs — OpenAI-compatible `/v1/chat/completions` |
| **Chrome helper** | `extension/` — unpacked MV3 scaffold (opens dashboard + API docs) |

---

## Backend inference (Qwen-VL gateway)

Point FastAPI at any **OpenAI-compatible** server (vLLM, Ollama, LM Studio, llama.cpp HTTP, etc.):

| Variable | When | Purpose |
|----------|------|---------|
| `VLM_BASE_URL` | Real inference | Base URL including `/v1`, e.g. `http://127.0.0.1:11434/v1` |
| `VLM_API_KEY` | Optional | `Authorization: Bearer …` if your gateway requires it |
| `VLM_MODEL` | Real inference | Model id served by the gateway (default `qwen2.5-vl-7b-instruct`) |
| `TWO_HOP` | Optional | `true` / `1` → vision **facts** then text **rewrite** |
| `LLM_BASE_URL` | Optional | Separate text gateway; falls back to `VLM_BASE_URL` |
| `LLM_MODEL` | Two-hop | Text model id (**required** when `TWO_HOP` is enabled) |
| `MOCK_DELAY_SECONDS` | Mock only | Simulated latency when `VLM_BASE_URL` is unset (default `3`) |
| `HTTP_TIMEOUT_SECONDS` | Real inference | Upstream timeout (default `120`) |
| `MAX_IMAGE_BYTES` | Always | Max decoded image bytes (default 12 MiB) |
| `MAX_BASE64_INPUT_CHARS` | Always | Max `image_base64` string length before decode |
| `JSON_PARSE_RETRIES` | Real inference | Retries when model output is not valid JSON |
| `VLM_JSON_RESPONSE_FORMAT` | Optional | `1` to request OpenAI `json_object` on first attempt (auto-fallback on HTTP 400) |
| `CORS_ORIGINS` | Production | Comma-separated origins; default `*` when unset |
| `API_KEYS` | Production | Comma-separated `X-API-Key` secrets; empty disables auth |
| `RATE_LIMIT_PER_MINUTE` | Always | Per-IP cap on `/api/*` (default `30`, `0` disables) |

Deep dive: **[docs/LOCAL_INFERENCE.md](docs/LOCAL_INFERENCE.md)** · example stack **[docs/REFERENCE_VLLM_QWEN_EXAMPLE.md](docs/REFERENCE_VLLM_QWEN_EXAMPLE.md)** · vLLM scripts **[scripts/vlm/README.md](scripts/vlm/README.md)**

---

## Getting Started

Prerequisites: **Node.js 20+**, **Python 3.10+**, and (for real-time VLMs) a **GPU** is optional but recommended.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Full **vLLM + FastAPI + Next** order of operations, health checks, and small-VRAM notes: **[docs/LOCAL_INFERENCE.md](docs/LOCAL_INFERENCE.md)** (section *vLLM full stack (repository scripts)*) and **[scripts/vlm/README.md](scripts/vlm/README.md)**.

- Health: `GET http://localhost:8000/health`
- Interactive docs: `http://localhost:8000/docs`
- Without `VLM_BASE_URL`, the server returns the **mock** German wireless-charger sample after `MOCK_DELAY_SECONDS`.

### Frontend

```bash
# from repository root
npm install
npm run dev
```

Open `http://localhost:3000`. By default the UI posts to `http://localhost:8000`. Override with:

```bash
# .env.local (repository root)
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
# Optional: send X-API-Key when backend has API_KEYS set
NEXT_PUBLIC_API_KEY=your-dev-key
# Optional: use NDJSON stream endpoint with progress toasts
NEXT_PUBLIC_USE_LISTING_STREAM=1
```

Production build:

```bash
npm run build && npm start
```

### Docker (API only)

From the repository root:

```bash
docker compose up --build
```

The API listens on `http://localhost:8000`. Pass through `VLM_BASE_URL` / keys via a `.env` file beside `docker-compose.yml`, or export them in your shell before `docker compose up`.

### Chrome extension (image → API)

See **[extension/README.md](extension/README.md)** — includes **right-click on any image** → POST to your configured FastAPI base URL, plus an options page for API key / defaults.

### Tests (backend)

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

---

## Roadmap

- [x] OpenAI-compatible **VLM** adapter + env-driven **mock / single-shot / two-hop** pipeline (`backend/pipeline.py`, `backend/vlm_client.py`).
- [x] Marketplace **constraints + prompt hints** for Amazon / Shopify / TikTok Shop (`backend/channel_packs.py`, `backend/prompts.py`).
- [x] **Dockerfile** + **`docker-compose.yml`** + local inference runbook (`docs/LOCAL_INFERENCE.md`).
- [x] **Chrome extension** scaffold (`extension/`).
- [x] **NDJSON stream** endpoint + optional UI progress (`/api/v1/generate-listing-stream`, `NEXT_PUBLIC_USE_LISTING_STREAM=1`).
- [x] **API key + CORS allowlist + rate limit** (`API_KEYS`, `CORS_ORIGINS`, `RATE_LIMIT_PER_MINUTE`).
- [x] **Pytest** suite for JSON parsing, channel packs, and mock pipeline (`backend/tests/`).
- [ ] Optional OCR / EXIF hooks for label-heavy images (lawful use only).
- [ ] Full SSE / token streaming from upstream VLMs (not only progress stages).

## Contributing (human)

See **[CONTRIBUTING.md](CONTRIBUTING.md)** and **[SECURITY.md](SECURITY.md)**. Demo checklist: **[docs/DEMO.md](docs/DEMO.md)**.

---

## Contributing (Cursor)

Product intent for agents: personal Cursor skill **`vlm-autolister`** — `@vlm-autolister` in chat (skill lives under `~/.cursor/skills/vlm-autolister/`).

---

## License

MIT — see [`LICENSE`](LICENSE).

---

<div align="center">

**Star the repo if you believe sellers should own their pixels *and* their prompts.**

</div>
