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

from .codes import KNOWN_PREFIXES, normalize_sticker_number, sticker_code

CODE_RE = re.compile(r"([A-Z0-9]{2,3})\s*[-_./]?\s*(\d{1,3})")
MIN_CODE_CONFIDENCE = 0.75
MIN_FUZZY_CODE_CONFIDENCE = 0.55
PREFIX_ALIASES = {
    "IRO": "IRQ",
    "IR0": "IRQ",
}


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
    rows = _read_text(image, include_rotations=False)
    detections = [_to_detection(row) for row in rows]
    detections = [d for d in detections if d is not None]
    if not detections:
        rows = _read_text(image, include_rotations=True)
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


def _read_text(image: np.ndarray, *, include_rotations: bool = True) -> list[tuple[list[list[float]], str, float]]:
    ocr = _ocr()
    candidates = _oriented_candidates(image, include_rotations=include_rotations)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    denoised = cv2.bilateralFilter(gray, 9, 75, 75)
    sharp = cv2.addWeighted(gray, 1.45, denoised, -0.45, 0)
    candidates.extend(_oriented_candidates(cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR), include_rotations=include_rotations))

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


def _oriented_candidates(image: np.ndarray, *, include_rotations: bool) -> list[np.ndarray]:
    if not include_rotations:
        return [image]

    return [
        image,
        cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE),
        cv2.rotate(image, cv2.ROTATE_180),
        cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE),
    ]


def _to_detection(row: tuple[list[list[float]], str, float]) -> Detection | None:
    box, text, score = row
    cleaned = _clean_text(text)
    match = CODE_RE.fullmatch(cleaned)
    if not match:
        return None

    if score < MIN_FUZZY_CODE_CONFIDENCE:
        return None

    country = _normalize_prefix(match.group(1))
    if country is None:
        return None

    if score < MIN_CODE_CONFIDENCE and country != match.group(1):
        pass
    elif score < MIN_CODE_CONFIDENCE:
        return None

    number = normalize_sticker_number(country, match.group(2))
    if number is None:
        return None

    code = sticker_code(country, number)
    numeric_number = 0 if number == "00" else int(number)
    return Detection(
        code=code,
        country=country,
        number=numeric_number,
        confidence=score,
        box=box,
        text=text,
    )


def _clean_text(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", " ", text).strip().upper()


def _normalize_prefix(raw: str) -> str | None:
    prefix = raw.upper()
    if prefix in KNOWN_PREFIXES:
        return prefix

    if prefix in PREFIX_ALIASES:
        return PREFIX_ALIASES[prefix]

    candidates = {
        prefix.replace("0", "O"),
        prefix.replace("0", "Q"),
        prefix.replace("O", "Q"),
    }
    for candidate in candidates:
        if candidate in KNOWN_PREFIXES:
            return candidate
        if candidate in PREFIX_ALIASES:
            return PREFIX_ALIASES[candidate]

    return None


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
