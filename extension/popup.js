const UI = "http://localhost:3000/";
const API = "http://localhost:8000/docs";

document.getElementById("open-ui")?.addEventListener("click", () => {
  chrome.tabs.create({ url: UI });
});

document.getElementById("open-api")?.addEventListener("click", () => {
  chrome.tabs.create({ url: API });
});

document.getElementById("open-options")?.addEventListener("click", () => {
  chrome.runtime.openOptionsPage();
});
