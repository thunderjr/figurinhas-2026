from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .detector import detect_bytes
from .sticker_app_parser import parse_sticker_list
from .store import StickerHistoryStore

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "web"

app = FastAPI(title="Figurinha Eye")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.state.history_store = StickerHistoryStore()
app.state.visible_code = None
app.state.empty_scan_count = 0

EMPTY_SCANS_BEFORE_RECOUNT = 3


class SeedRequest(BaseModel):
    missing: str
    repeated: str


class RepeatAdjustment(BaseModel):
    delta: int


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.post("/api/detect")
async def detect(file: UploadFile = File(...)) -> dict:
    result = detect_bytes(await file.read())
    if result["best"]:
        code = result["best"]["code"]
        result["recorded"] = code != app.state.visible_code
        app.state.empty_scan_count = 0
        if result["recorded"]:
            result["historyItem"] = app.state.history_store.record_detection(result["best"])
        app.state.visible_code = code
    else:
        result["recorded"] = False
        app.state.empty_scan_count += 1
        if app.state.empty_scan_count >= EMPTY_SCANS_BEFORE_RECOUNT:
            app.state.visible_code = None
    return result


@app.get("/api/history")
def history() -> dict:
    return {"items": app.state.history_store.list_history()}


@app.get("/api/collection")
def collection() -> dict:
    return app.state.history_store.list_collection()


@app.post("/api/collection/seed")
def seed_collection(payload: SeedRequest) -> dict:
    summary = app.state.history_store.seed_from_tracking_app(
        missing=parse_sticker_list(payload.missing),
        repeated=parse_sticker_list(payload.repeated),
    )
    app.state.visible_code = None
    app.state.empty_scan_count = 0
    return {"summary": summary, "collection": app.state.history_store.list_collection()}


@app.patch("/api/stickers/{code}/repeats")
def adjust_repeats(code: str, payload: RepeatAdjustment) -> dict:
    item = app.state.history_store.adjust_repeats(code, payload.delta)
    return {"item": item, "collection": app.state.history_store.list_collection()}


@app.delete("/api/history")
def clear_history() -> dict:
    app.state.history_store.clear()
    app.state.visible_code = None
    app.state.empty_scan_count = 0
    return {"items": []}
