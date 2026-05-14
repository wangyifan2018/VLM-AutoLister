const DEFAULTS = {
  apiBaseUrl: "http://localhost:8000",
  platform: "amazon",
  language: "en",
  tone: "professional",
  apiKey: "",
};

function arrayBufferToBase64(buffer) {
  let binary = "";
  const bytes = new Uint8Array(buffer);
  const len = bytes.byteLength;
  for (let i = 0; i < len; i++) binary += String.fromCharCode(bytes[i]);
  return btoa(binary);
}

async function postListing(imageUrl) {
  const st = await chrome.storage.sync.get(DEFAULTS);
  const base = (st.apiBaseUrl || DEFAULTS.apiBaseUrl).replace(/\/$/, "");
  const resImg = await fetch(imageUrl);
  if (!resImg.ok) throw new Error(`Image fetch failed: ${resImg.status}`);
  const buf = await resImg.arrayBuffer();
  const image_base64 = arrayBufferToBase64(buf);
  const headers = { "Content-Type": "application/json" };
  if (st.apiKey) headers["X-API-Key"] = st.apiKey;
  const res = await fetch(`${base}/api/v1/generate-listing`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      image_base64,
      platform: st.platform || "amazon",
      language: st.language || "en",
      tone: st.tone || "professional",
    }),
  });
  const text = await res.text();
  if (!res.ok) throw new Error(text || `API ${res.status}`);
  return JSON.parse(text);
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "vlm-generate-listing",
      title: "Generate listing (VLM-AutoLister)",
      contexts: ["image"],
    });
  });
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== "vlm-generate-listing" || !info.srcUrl) return;
  try {
    const data = await postListing(info.srcUrl);
    chrome.action.setBadgeBackgroundColor({ color: "#15803d" });
    chrome.action.setBadgeText({ text: "OK" });
    setTimeout(() => chrome.action.setBadgeText({ text: "" }), 4000);
    await chrome.storage.session.set({ lastListing: data });
  } catch (e) {
    chrome.action.setBadgeBackgroundColor({ color: "#b91c1c" });
    chrome.action.setBadgeText({ text: "!" });
    setTimeout(() => chrome.action.setBadgeText({ text: "" }), 5000);
    console.error(e);
    alert(`VLM-AutoLister error: ${e?.message || e}`);
  }
});
