const DEFAULT_CONFIG = { enabled: true, bridgeHost: "127.0.0.1", bridgePort: 48765, includeSelection: false };

async function getConfig() {
  const stored = await chrome.storage.local.get(DEFAULT_CONFIG);
  return { ...DEFAULT_CONFIG, ...stored };
}

function classify(url, title) {
  const value = `${url || ""} ${title || ""}`.toLowerCase();
  if (/(github|gitlab|bitbucket|pull request|issues)/.test(value)) return { category: "browser", site_hint: "repo" };
  if (/(youtube|twitch|netflix|spotify)/.test(value)) return { category: "browser", site_hint: "media" };
  if (/(wikipedia|docs|documentation|readthedocs|stackoverflow|stack overflow)/.test(value)) return { category: "browser", site_hint: "research" };
  if (/(reddit|twitter|x\.com|facebook|instagram|discord)/.test(value)) return { category: "social", site_hint: "social" };
  if (/(amazon|ebay|etsy|shop)/.test(value)) return { category: "browser", site_hint: "shopping" };
  if (/(gmail|outlook|mail|inbox)/.test(value)) return { category: "browser", site_hint: "mail" };
  return { category: "browser", site_hint: "web" };
}

async function postActivity(tab, forceContext = false) {
  if (!tab || !tab.url) return;
  const cfg = await getConfig();
  if (!cfg.enabled) return;
  const meta = classify(tab.url, tab.title || "");
  let context = { selection: "", excerpt: "" };
  if (forceContext && tab.id) {
    try {
      context = await chrome.tabs.sendMessage(tab.id, { type: "collect-context" });
    } catch (e) {
      context = { selection: "", excerpt: "" };
    }
  }
  const payload = {
    title: tab.title || tab.url,
    url: tab.url,
    hostname: (() => { try { return new URL(tab.url).hostname; } catch(e) { return ""; } })(),
    category: meta.category,
    site_hint: meta.site_hint,
    selection: context?.selection || "",
    excerpt: context?.excerpt || "",
    ts: Date.now()
  };
  const endpoint = `http://${cfg.bridgeHost}:${cfg.bridgePort}/activity`;
  try {
    await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    await chrome.storage.local.set({ lastSent: payload.ts, lastUrl: payload.url, lastTitle: payload.title, lastError: "" });
  } catch (err) {
    await chrome.storage.local.set({ lastError: String(err) });
  }
}

chrome.tabs.onActivated.addListener(async ({ tabId }) => {
  const tab = await chrome.tabs.get(tabId);
  await postActivity(tab);
});

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (changeInfo.status === "complete") await postActivity(tab);
});

chrome.windows.onFocusChanged.addListener(async (windowId) => {
  if (windowId === chrome.windows.WINDOW_ID_NONE) return;
  const [tab] = await chrome.tabs.query({ active: true, windowId });
  await postActivity(tab);
});

chrome.runtime.onInstalled.addListener(async () => {
  await chrome.storage.local.set(DEFAULT_CONFIG);
});


chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "pulse-current-tab") {
    chrome.tabs.query({active: true, currentWindow: true}).then(([tab]) => postActivity(tab).then(() => sendResponse({ok: true})).catch(err => sendResponse({ok: false, error: String(err)})));
    return true;
  }
});
