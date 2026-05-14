# VLM-AutoLister — Chrome extension

Load unpacked in `chrome://extensions` (Developer mode → **Load unpacked** → this folder).

## What it does

- **Options page**: set FastAPI **API base URL** (no trailing slash), optional **`X-API-Key`**, and default `platform` / `language` / `tone` used for listing generation.
- **Popup**: shortcuts to the Next.js dashboard, `/docs`, and the options page.
- **Context menu**: right-click any **image** on a webpage → **Generate listing (VLM-AutoLister)**. The extension downloads the image, base64-encodes it, and `POST`s to:

`{apiBaseUrl}/api/v1/generate-listing`

## Permissions

- `host_permissions` include `http://*/*` and `https://*/*` so the service worker can `fetch()` arbitrary product images and talk to LAN APIs. Only install if you trust this code path.

## Shared API contract

Same JSON body as [`backend/schemas.py`](../backend/schemas.py) `ListingRequest`:

```json
{
  "image_base64": "<raw base64>",
  "platform": "amazon",
  "language": "de",
  "tone": "professional"
}
```

On success the extension stores the last JSON listing in `chrome.storage.session` under `lastListing` and flashes a green badge on the toolbar icon.
