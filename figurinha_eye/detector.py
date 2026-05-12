from __future__ import annotations

import io
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps
from rapidocr_onnxruntime import RapidOCR

from .codes import KNOWN_PREFIXES

CODE_RE = re.compile(r"\b([A-Z]{2,3})\s*[-_./]?\s*(\d{1,3})\b")


@dataclass(frozen=True)
class Detection:
    code: str
    country: str
    number: int
    confidence: float
    box: list[list[float]]
    text: str


def detect_file(path: str | Path) -> dict[str, Any]:
    return detect_bytes(Path(path).read_bytes())


def detect_bytes(data: bytes) -> dict[str, Any]:
    image = _decode_image(data)
    rows = _read_text(image)
    detections = [_to_detection(row) for row in rows]
    detections = [d for d in detections if d is not None]
    detections.sort(key=lambda d: d.confidence, reverse=True)

    return {
        "found": bool(detections),
        "best": _asdict(detections[0]) if detections else None,
        "detections": [_asdict(d) for d in detections],
        "ocr": [
            {"text": text, "confidence": float(score), "box": _box_to_float(box)}
            for box, text, score in rows
        ],
    }


def _decode_image(data: bytes) -> np.ndarray:
    pil_image = Image.open(io.BytesIO(data))
    pil_image = ImageOps.exif_transpose(pil_image).convert("RGB")
    rgb = np.array(pil_image)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _read_text(image: np.ndarray) -> list[tuple[list[list[float]], str, float]]:
    ocr = _ocr()
    candidates = [image]

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    denoised = cv2.bilateralFilter(gray, 9, 75, 75)
    sharp = cv2.addWeighted(gray, 1.45, denoised, -0.45, 0)
    candidates.append(cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR))

    rows: list[tuple[list[list[float]], str, float]] = []
    seen: set[tuple[str, int, int]] = set()
    for candidate in candidates:
        result, _ = ocr(candidate)
        for box, text, score in result or []:
            key = (str(text), round(float(box[0][0]) / 8), round(float(box[0][1]) / 8))
            if key in seen:
                continue
            seen.add(key)
            rows.append((_box_to_float(box), str(text), float(score)))
    return rows


def _to_detection(row: tuple[list[list[float]], str, float]) -> Detection | None:
    box, text, score = row
    match = CODE_RE.search(_clean_text(text))
    if not match:
        return None

    country = match.group(1)
    if country not in KNOWN_PREFIXES:
        return None

    number = int(match.group(2))
    return Detection(
        code=f"{country} {number}",
        country=country,
        number=number,
        confidence=score,
        box=box,
        text=text,
    )


def _clean_text(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", " ", text).strip().upper()


def _box_to_float(box: Any) -> list[list[float]]:
    return [[float(point[0]), float(point[1])] for point in box]


def _asdict(detection: Detection) -> dict[str, Any]:
    return {
        "code": detection.code,
        "country": detection.country,
        "number": detection.number,
        "confidence": detection.confidence,
        "box": detection.box,
        "text": detection.text,
    }


@lru_cache(maxsize=1)
def _ocr() -> RapidOCR:
    return RapidOCR()
