/**
 * Types aligned with backend `backend/schemas.py` (Pydantic JSON uses snake_case).
 */
export interface ListingRequest {
  image_base64: string;
  platform: string;
  language: string;
  tone: string;
}

export interface ListingResponse {
  title: string;
  bullet_points: string[];
  description: string;
  keywords: string[];
}

export interface ChannelConstraintsDto {
  max_title_len: number;
  max_bullets: number;
  max_description_chars: number | null;
  max_keyword_phrases: number | null;
}

import { getSessionApiKey } from "@/lib/api-session-key";

const RAW_API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function getApiBaseUrl(): string {
  return RAW_API_BASE.replace(/\/$/, "");
}

function listingEndpoint(): string {
  return `${getApiBaseUrl()}/api/v1/generate-listing`;
}

function listingStreamEndpoint(): string {
  return `${getApiBaseUrl()}/api/v1/generate-listing-stream`;
}

function authHeaders(): Record<string, string> {
  const key =
    getSessionApiKey() ||
    (process.env.NEXT_PUBLIC_API_KEY ?? "").trim() ||
    undefined;
  const h: Record<string, string> = { "Content-Type": "application/json" };
  if (key) h["X-API-Key"] = key;
  return h;
}

/** Reads file as data URL and returns raw base64 payload (no `data:*;base64,` prefix). */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = reader.result;
      if (typeof result !== "string") {
        reject(new Error("Unexpected FileReader result"));
        return;
      }
      const comma = result.indexOf(",");
      resolve(comma >= 0 ? result.slice(comma + 1) : result);
    };
    reader.onerror = () => reject(reader.error ?? new Error("File read failed"));
    reader.readAsDataURL(file);
  });
}

export async function fetchChannelConstraints(
  platform: string
): Promise<ChannelConstraintsDto> {
  const res = await fetch(
    `${getApiBaseUrl()}/api/v1/channel-constraints/${encodeURIComponent(platform)}`,
    { headers: authHeaders() }
  );
  const raw = await res.text();
  if (!res.ok) {
    throw new Error(raw || `Constraints failed (${res.status})`);
  }
  return JSON.parse(raw) as ChannelConstraintsDto;
}

export async function generateListing(
  body: ListingRequest
): Promise<ListingResponse> {
  const res = await fetch(listingEndpoint(), {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });

  const raw = await res.text();
  if (!res.ok) {
    throw new Error(raw || `Request failed (${res.status})`);
  }

  let data: unknown;
  try {
    data = raw ? JSON.parse(raw) : null;
  } catch {
    throw new Error("Invalid JSON from server");
  }

  if (!isListingResponse(data)) {
    throw new Error("Response shape does not match ListingResponse");
  }
  return data;
}

/**
 * NDJSON stream: multiple `{type:"progress"}` lines then `{type:"result", listing}`.
 */
export async function generateListingStream(
  body: ListingRequest,
  onProgress: (step: string) => void
): Promise<ListingResponse> {
  const res = await fetch(listingStreamEndpoint(), {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const raw = await res.text();
    throw new Error(raw || `Stream request failed (${res.status})`);
  }

  const reader = res.body?.getReader();
  if (!reader) {
    throw new Error("No response body");
  }

  const dec = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let nl: number;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (!line) continue;
      const ev = JSON.parse(line) as {
        type: string;
        step?: string;
        listing?: unknown;
        message?: string;
      };
      if (ev.type === "progress" && ev.step) onProgress(ev.step);
      if (ev.type === "error") {
        throw new Error(ev.message || "Stream error");
      }
      if (ev.type === "result" && ev.listing) {
        if (!isListingResponse(ev.listing)) {
          throw new Error("Stream result is not a valid ListingResponse");
        }
        return ev.listing;
      }
    }
  }

  throw new Error("Stream ended without result");
}

function isListingResponse(v: unknown): v is ListingResponse {
  if (!v || typeof v !== "object") return false;
  const o = v as Record<string, unknown>;
  return (
    typeof o.title === "string" &&
    Array.isArray(o.bullet_points) &&
    o.bullet_points.every((x) => typeof x === "string") &&
    typeof o.description === "string" &&
    Array.isArray(o.keywords) &&
    o.keywords.every((x) => typeof x === "string")
  );
}

export function useListingNdjsonStream(): boolean {
  return process.env.NEXT_PUBLIC_USE_LISTING_STREAM === "1";
}
