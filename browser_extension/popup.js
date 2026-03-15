const enabled = document.getElementById("enabled");
const bridgeHost = document.getElementById("bridgeHost");
const bridgePort = document.getElementById("bridgePort");
const saveBtn = document.getElementById("saveBtn");
const status = document.getElementById("status");

async function load() {
  const cfg = await chrome.storage.local.get({
    enabled: true,
    bridgeHost: "127.0.0.1",
    bridgePort: 48765,
    lastUrl: "",
    lastError: ""
  });
  enabled.checked = !!cfg.enabled;
  bridgeHost.value = cfg.bridgeHost;
  bridgePort.value = cfg.bridgePort;
  status.textContent = cfg.lastError ? `Last error: ${cfg.lastError}` : (cfg.lastUrl ? `Last URL: ${cfg.lastUrl}` : "Ready.");
}

saveBtn.addEventListener("click", async () => {
  await chrome.storage.local.set({
    enabled: enabled.checked,
    bridgeHost: bridgeHost.value.trim() || "127.0.0.1",
    bridgePort: Number(bridgePort.value || 48765)
  });
  status.textContent = "Saved. Open a tab to send activity.";
});

load();


const pulseBtn = document.getElementById("pulseBtn");
if (pulseBtn) {
  pulseBtn.addEventListener("click", async () => {
    const res = await chrome.runtime.sendMessage({ type: "pulse-current-tab" });
    status.textContent = res && res.ok ? "Manual pulse sent." : `Pulse failed: ${(res && res.error) || "unknown"}`;
  });
}
