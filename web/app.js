const video = document.querySelector("#video");
const canvas = document.querySelector("#canvas");
const source = document.querySelector("#source");
const camera = document.querySelector("#camera");
const cameraWrap = document.querySelector("#cameraWrap");
const fileWrap = document.querySelector("#fileWrap");
const file = document.querySelector("#file");
const preview = document.querySelector("#preview");
const status = document.querySelector("#status");
const clearHistory = document.querySelector("#clearHistory");
const importCollection = document.querySelector("#importCollection");
const importModal = document.querySelector("#importModal");
const importForm = document.querySelector("#importForm");
const closeImport = document.querySelector("#closeImport");
const missingInput = document.querySelector("#missingInput");
const repeatedInput = document.querySelector("#repeatedInput");
const importStatus = document.querySelector("#importStatus");
const resetModal = document.querySelector("#resetModal");
const resetForm = document.querySelector("#resetForm");
const closeReset = document.querySelector("#closeReset");
const cancelReset = document.querySelector("#cancelReset");
const ownedCount = document.querySelector("#ownedCount");
const repeatCount = document.querySelector("#repeatCount");
const totalCount = document.querySelector("#totalCount");
const groupTabs = document.querySelector("#groupTabs");
const historyBadges = document.querySelector("#historyBadges");
const collection = document.querySelector("#collection");
const codeOutput = document.querySelector("#code");
const scanFlag = document.querySelector("#scanFlag");

const SCAN_INTERVAL_MS = 1000;
const MISSING_STORAGE_KEY = "figurinha-eye.import.missing";
const REPEATED_STORAGE_KEY = "figurinha-eye.import.repeated";

let stream;
let selectedFile;
let scanTimer;
let scanInFlight = false;
let lastCode;
let currentCode;
let collectionState;
let activeGroup = "CAN";

async function listCameras() {
  const devices = await navigator.mediaDevices.enumerateDevices();
  const cameras = devices.filter((device) => device.kind === "videoinput");
  camera.replaceChildren(...cameras.map((device, index) => {
    const option = document.createElement("option");
    option.value = device.deviceId;
    option.textContent = device.label || `Camera ${index + 1}`;
    return option;
  }));
}

async function startCamera() {
  stopCamera();
  const constraints = {
    video: camera.value ? { deviceId: { exact: camera.value } } : { facingMode: "environment" },
    audio: false,
  };
  stream = await navigator.mediaDevices.getUserMedia(constraints);
  video.srcObject = stream;
  video.hidden = false;
  preview.hidden = true;
  await listCameras();
  status.textContent = "Camera ready";
  startLiveScanning();
}

function stopCamera() {
  stream?.getTracks().forEach((track) => track.stop());
  stream = undefined;
  stopLiveScanning();
}

function startLiveScanning() {
  stopLiveScanning();
  scanTimer = window.setInterval(scanCurrentSource, SCAN_INTERVAL_MS);
  scanCurrentSource();
}

function stopLiveScanning() {
  if (scanTimer) window.clearInterval(scanTimer);
  scanTimer = undefined;
  scanInFlight = false;
}

async function scanCurrentSource() {
  if (scanInFlight) return;
  const blob = source.value === "camera" ? await frameBlob() : selectedFile;
  if (!blob) {
    status.textContent = "Choose an image";
    return;
  }

  scanInFlight = true;
  status.textContent = "Scanning";

  try {
    const body = new FormData();
    body.append("file", blob, "frame.jpg");
    const response = await fetch("/api/detect", { method: "POST", body });
    const result = await response.json();
    renderResult(result);
    if (result.best) activeGroup = result.best.country;
    if (result.best) {
      await loadCollection();
      await loadHistoryBadges();
      updateScanHighlight(result.best.code);
    }
  } catch {
    status.textContent = "Scan failed";
  } finally {
    scanInFlight = false;
  }
}

async function frameBlob() {
  if (!video.videoWidth) return null;
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.92));
}

function renderResult(result) {
  if (!result.best) {
    status.textContent = lastCode ? "Tracking" : "No code found";
    currentCode = undefined;
    updateScanHighlight();
    return;
  }

  lastCode = result.best.code;
  currentCode = result.best.code;
  codeOutput.textContent = result.best.code;
}

async function loadCollection() {
  const response = await fetch("/api/collection");
  collectionState = await response.json();
  if (!collectionState.groups.some((group) => group.country === activeGroup)) {
    activeGroup = collectionState.groups[0]?.country;
  }
  renderCollection();
}

async function loadHistoryBadges() {
  const response = await fetch("/api/history");
  const { items } = await response.json();
  historyBadges.replaceChildren(...items.slice(0, 80).map(renderHistoryBadge));
}

function renderCollection() {
  if (!collectionState) return;

  ownedCount.textContent = collectionState.ownedCount;
  repeatCount.textContent = collectionState.repeatCount;
  totalCount.textContent = collectionState.totalCount;

  groupTabs.replaceChildren(...collectionState.groups.map(renderGroupTab));
  const group = collectionState.groups.find((item) => item.country === activeGroup);
  collection.replaceChildren(...group.stickers.map(renderSticker));
  updateScanHighlight(currentCode);
}

function renderGroupTab(group) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = `${group.country} ${group.ownedCount}/${group.totalCount}`;
  button.setAttribute("aria-pressed", String(group.country === activeGroup));
  button.addEventListener("click", () => {
    activeGroup = group.country;
    renderCollection();
  });
  return button;
}

function renderHistoryBadge(item) {
  const button = document.createElement("button");
  const repeatCount = Math.max(0, item.seenCount - 1);
  button.type = "button";
  button.className = "history-badge";
  if (repeatCount > 0) button.classList.add("repeated");
  if (item.code === currentCode) button.classList.add("current");
  button.textContent = repeatCount > 0 ? `${item.code} +${repeatCount}` : item.code;
  button.addEventListener("click", () => {
    activeGroup = item.country;
    currentCode = item.code;
    codeOutput.textContent = item.code;
    renderCollection();
  });
  return button;
}

function renderSticker(sticker) {
  const row = document.createElement("li");
  const code = document.createElement("strong");
  const repeats = document.createElement("span");
  const controls = document.createElement("div");
  row.className = sticker.owned ? "sticker owned" : "sticker";
  if (sticker.repeatCount > 0) row.classList.add("repeated");
  if (sticker.code === currentCode) row.classList.add("current");
  code.textContent = sticker.code;
  repeats.textContent = sticker.repeatCount ? `+${sticker.repeatCount} repeated` : sticker.owned ? "owned" : "missing";
  row.append(code, repeats);

  if (sticker.owned) {
    controls.className = "repeat-controls";
    controls.append(
      renderRepeatButton(sticker, -1, "−"),
      renderRepeatButton(sticker, 1, "+"),
    );
    row.append(controls);
  }

  return row;
}

function renderRepeatButton(sticker, delta, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.setAttribute("aria-label", `${delta > 0 ? "Add" : "Remove"} repeat for ${sticker.code}`);
  button.disabled = delta < 0 && sticker.repeatCount === 0;
  button.addEventListener("click", async (event) => {
    event.stopPropagation();
    await adjustRepeats(sticker.code, delta);
  });
  return button;
}

async function adjustRepeats(code, delta) {
  const response = await fetch(`/api/stickers/${encodeURIComponent(code)}/repeats`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ delta }),
  });
  if (!response.ok) return;

  const result = await response.json();
  collectionState = result.collection;
  currentCode = code;
  codeOutput.textContent = code;
  renderCollection();
  await loadHistoryBadges();
}

function findSticker(code) {
  if (!collectionState || !code) return undefined;
  for (const group of collectionState.groups) {
    const sticker = group.stickers.find((item) => item.code === code);
    if (sticker) return sticker;
  }
  return undefined;
}

function updateScanHighlight(code = currentCode) {
  const sticker = findSticker(code);
  const isRepeated = Boolean(sticker && sticker.repeatCount > 0);
  const isOwned = Boolean(sticker && sticker.owned);
  document.body.classList.toggle("scan-repeated", isRepeated);
  document.body.classList.toggle("scan-owned", isOwned && !isRepeated);

  if (!code) {
    scanFlag.hidden = true;
    status.textContent = lastCode ? "Tracking" : "No code found";
    return;
  }

  scanFlag.hidden = false;
  if (isRepeated) {
    scanFlag.textContent = `Repeated +${sticker.repeatCount}`;
    status.textContent = "Repeated";
  } else if (isOwned) {
    scanFlag.textContent = "Owned";
    status.textContent = "Owned";
  } else {
    scanFlag.textContent = "New";
    status.textContent = "Added";
  }
}

source.addEventListener("change", async () => {
  const cameraMode = source.value === "camera";
  cameraWrap.hidden = !cameraMode;
  fileWrap.hidden = cameraMode;
  if (cameraMode) await startCamera();
  else {
    stopCamera();
    status.textContent = selectedFile ? "Image ready" : "Choose an image";
  }
});

camera.addEventListener("change", startCamera);
file.addEventListener("change", () => {
  selectedFile = file.files?.[0];
  if (!selectedFile) return;
  preview.src = URL.createObjectURL(selectedFile);
  preview.hidden = false;
  video.hidden = true;
  status.textContent = "Image ready";
  scanCurrentSource();
});

async function resetCollection() {
  await fetch("/api/history", { method: "DELETE" });
  lastCode = undefined;
  currentCode = undefined;
  codeOutput.textContent = "--";
  await loadCollection();
  await loadHistoryBadges();
}

clearHistory.addEventListener("click", () => {
  resetModal.showModal();
});

closeReset.addEventListener("click", () => resetModal.close());
cancelReset.addEventListener("click", () => resetModal.close());

resetForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await resetCollection();
  resetModal.close();
});

importCollection.addEventListener("click", () => {
  missingInput.value = localStorage.getItem(MISSING_STORAGE_KEY) ?? "";
  repeatedInput.value = localStorage.getItem(REPEATED_STORAGE_KEY) ?? "";
  importStatus.textContent = "";
  importModal.showModal();
});

closeImport.addEventListener("click", () => importModal.close());

missingInput.addEventListener("input", () => {
  localStorage.setItem(MISSING_STORAGE_KEY, missingInput.value);
});

repeatedInput.addEventListener("input", () => {
  localStorage.setItem(REPEATED_STORAGE_KEY, repeatedInput.value);
});

importForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  importStatus.textContent = "Importing";
  localStorage.setItem(MISSING_STORAGE_KEY, missingInput.value);
  localStorage.setItem(REPEATED_STORAGE_KEY, repeatedInput.value);

  const response = await fetch("/api/collection/seed", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      missing: missingInput.value,
      repeated: repeatedInput.value,
    }),
  });

  if (!response.ok) {
    importStatus.textContent = "Import failed";
    return;
  }

  const result = await response.json();
  collectionState = result.collection;
  lastCode = undefined;
  currentCode = undefined;
  codeOutput.textContent = "--";
  renderCollection();
  await loadHistoryBadges();
  importStatus.textContent = `${result.summary.ownedCount} owned, ${result.summary.repeatCount} repeated`;
  window.setTimeout(() => importModal.close(), 500);
});

if (!navigator.mediaDevices?.getUserMedia) {
  source.value = "file";
  source.dispatchEvent(new Event("change"));
  status.textContent = "File mode";
} else {
  startCamera().catch(() => {
    source.value = "file";
    source.dispatchEvent(new Event("change"));
    status.textContent = "Camera blocked";
  });
}

loadCollection();
loadHistoryBadges();
