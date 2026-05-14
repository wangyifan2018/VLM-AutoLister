const DEFAULTS = {
  apiBaseUrl: "http://localhost:8000",
  platform: "amazon",
  language: "en",
  tone: "professional",
  apiKey: "",
};

async function load() {
  const st = await chrome.storage.sync.get(DEFAULTS);
  document.getElementById("apiBaseUrl").value = st.apiBaseUrl;
  document.getElementById("apiKey").value = st.apiKey || "";
  document.getElementById("platform").value = st.platform;
  document.getElementById("language").value = st.language;
  document.getElementById("tone").value = st.tone;
}

document.getElementById("save").addEventListener("click", async () => {
  const apiBaseUrl = document.getElementById("apiBaseUrl").value.trim() || DEFAULTS.apiBaseUrl;
  const apiKey = document.getElementById("apiKey").value.trim();
  const platform = document.getElementById("platform").value;
  const language = document.getElementById("language").value;
  const tone = document.getElementById("tone").value;
  await chrome.storage.sync.set({ apiBaseUrl, apiKey, platform, language, tone });
  document.getElementById("status").textContent = "Saved.";
});

void load();
