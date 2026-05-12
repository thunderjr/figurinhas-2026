const video = document.querySelector("#video");
const canvas = document.querySelector("#canvas");
const source = document.querySelector("#source");
const camera = document.querySelector("#camera");
const cameraWrap = document.querySelector("#cameraWrap");
const fileWrap = document.querySelector("#fileWrap");
const file = document.querySelector("#file");
const preview = document.querySelector("#preview");
const status = document.querySelector("#status");
const historyList = document.querySelector("#history");
const clearHistory = document.querySelector("#clearHistory");

const SCAN_INTERVAL_MS = 1000;

let stream;
let selectedFile;
let scanTimer;
let scanInFlight = false;
let lastCode;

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
    if (result.historyItem) await loadHistory();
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
  document.querySelector("#raw").textContent = JSON.stringify(result, null, 2);
  if (!result.best) {
    status.textContent = lastCode ? "Tracking" : "No code found";
    return;
  }

  lastCode = result.best.code;
  status.textContent = "Code found";
  document.querySelector("#code").textContent = result.best.code;
  document.querySelector("#country").textContent = result.best.country;
  document.querySelector("#number").textContent = result.best.number;
  document.querySelector("#confidence").textContent = `${Math.round(result.best.confidence * 100)}%`;
}

async function loadHistory() {
  const response = await fetch("/api/history");
  const { items } = await response.json();
  historyList.replaceChildren(...items.map(renderHistoryItem));
}

function renderHistoryItem(item) {
  const row = document.createElement("li");
  const code = document.createElement("strong");
  const meta = document.createElement("span");
  code.textContent = item.code;
  meta.textContent = `${item.seenCount}x`;
  row.append(code, meta);
  return row;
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

clearHistory.addEventListener("click", async () => {
  await fetch("/api/history", { method: "DELETE" });
  await loadHistory();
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

loadHistory();
