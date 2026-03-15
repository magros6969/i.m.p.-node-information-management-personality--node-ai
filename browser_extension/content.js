
function currentSelection() {
  try {
    const sel = window.getSelection();
    return sel ? String(sel).trim().slice(0, 1200) : "";
  } catch (e) {
    return "";
  }
}
function excerpt() {
  try {
    return (document.body?.innerText || "").replace(/\s+/g, " ").trim().slice(0, 2400);
  } catch (e) {
    return "";
  }
}
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "collect-context") {
    sendResponse({ selection: currentSelection(), excerpt: excerpt() });
    return true;
  }
});
