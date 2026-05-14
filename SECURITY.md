# Security

## Reporting

Please report security vulnerabilities by **emailing the repository maintainer** (or opening a **private** security advisory on GitHub if enabled). Do not file public issues for undisclosed exploit chains.

## Threat model (current defaults)

- FastAPI is intended for **local / trusted LAN** use. `CORS_ORIGINS` defaults to `*` and **API key auth is disabled** until you set `API_KEYS`.
- When exposing the API beyond localhost, set **`API_KEYS`**, narrow **`CORS_ORIGINS`**, and put a reverse proxy with TLS in front.
- The Chrome extension can fetch arbitrary `http(s)` image URLs and POST bytes to your configured API base URL — only install it if you understand that power.

## Data handling

- Product images are sent to **your** FastAPI instance and then to **your** OpenAI-compatible inference server. This project does not ship a phone-home telemetry channel.

## Dependency hygiene

- Keep Python and Node dependencies updated; run `pip audit` / `npm audit` as part of your own release process.
