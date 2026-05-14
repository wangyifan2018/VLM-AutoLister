# Contributing

Thanks for helping improve VLM-AutoLister.

## Quick start for contributors

1. Fork and clone the repository.
2. Backend: `cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --reload --port 8000`
3. Frontend: `npm install && npm run dev`
4. Or use `./scripts/dev.sh` from the repo root (starts backend in the background, then the Next dev server in the foreground).

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## Project conventions

- Keep **Pydantic** models (`backend/schemas.py`) aligned with **TypeScript** types (`lib/listing-api.ts`) for public JSON APIs.
- Prefer small modules over growing `main.py`.
- Document new environment variables in `README.md` and `docs/LOCAL_INFERENCE.md`.

## Ethics

- Features should assume **seller-owned** or rights-cleared imagery and **compliance-aware** copy. Do not add workflows whose primary purpose is scraping competitor IP or stripping third-party watermarks without legal context.

## Pull requests

- One logical change per PR when possible.
- Include a short **what / why** description and note any new env vars or migration steps.
