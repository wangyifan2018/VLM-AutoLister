# Demo recording checklist

Short-form video works best when the viewer can follow in under 30 seconds.

1. Start backend (`uvicorn …`) and frontend (`npm run dev`).
2. Set `VLM_BASE_URL` to a real local model **or** keep mock mode for a UI-only demo (say so in the caption).
3. Screen record: drag a SKU image → pick Amazon / DE / professional → **Generate listing** → scroll the four cards → click **Copy** once.
4. Export `docs/assets/dashboard-preview.png` from a clean still frame (replace the placeholder PNG).
5. Optional: enable `NEXT_PUBLIC_USE_LISTING_STREAM=1` to show NDJSON progress toasts in the UI.

Upload the clip to your preferred platform and link it from the repository `README.md` Demo section.
