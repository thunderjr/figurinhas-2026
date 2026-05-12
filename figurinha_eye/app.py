from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .detector import detect_bytes
from .store import StickerHistoryStore

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "web"

app = FastAPI(title="Figurinha Eye")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.state.history_store = StickerHistoryStore()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.post("/api/detect")
async def detect(file: UploadFile = File(...)) -> dict:
    result = detect_bytes(await file.read())
    if result["best"]:
        result["historyItem"] = app.state.history_store.record_detection(result["best"])
    return result


@app.get("/api/history")
def history() -> dict:
    return {"items": app.state.history_store.list_history()}


@app.delete("/api/history")
def clear_history() -> dict:
    app.state.history_store.clear()
    return {"items": []}
