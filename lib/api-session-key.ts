/** Browser session key for `X-API-Key` (cleared when the tab closes). */

const STORAGE_KEY = "vlm-autolister-api-key";

function canUseStorage(): boolean {
  return typeof window !== "undefined" && typeof window.sessionStorage !== "undefined";
}

export function getSessionApiKey(): string {
  if (!canUseStorage()) return "";
  try {
    return (window.sessionStorage.getItem(STORAGE_KEY) ?? "").trim();
  } catch {
    return "";
  }
}

export function setSessionApiKey(value: string): void {
  if (!canUseStorage()) return;
  const v = value.trim();
  try {
    if (v) window.sessionStorage.setItem(STORAGE_KEY, v);
    else window.sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore quota / private mode
  }
}

export function clearSessionApiKey(): void {
  if (!canUseStorage()) return;
  try {
    window.sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore
  }
}
