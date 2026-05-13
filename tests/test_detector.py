import numpy as np

import figurinha_eye.detector as detector
from figurinha_eye.detector import detect_file
from figurinha_eye.detector import _normalize_prefix, _read_text, _to_detection


def test_detects_portrait_sticker_code():
    result = detect_file("example/IMG_1337.jpeg")

    assert result["found"] is True
    assert result["best"]["code"] == "CRO 9"


def test_detects_landscape_sticker_code():
    result = detect_file("example/IMG_1338.jpeg")

    assert result["found"] is True
    assert result["best"]["code"] == "CAN 13"


def test_rejects_unknown_prefixes():
    detection = _to_detection(([[0, 0]], "XYZ 12", 0.9))

    assert detection is None


def test_rejects_code_embedded_in_long_ocr_text():
    detection = _to_detection(([[0, 0]], "Official CAN 13 sticker text", 0.9))

    assert detection is None


def test_rejects_out_of_range_code_numbers():
    assert _to_detection(([[0, 0]], "CAN 21", 0.9)) is None
    assert _to_detection(([[0, 0]], "CC 15", 0.9)) is None
    assert _to_detection(([[0, 0]], "FWC 20", 0.9)) is None


def test_detects_fwc_zero_zero():
    detection = _to_detection(([[0, 0]], "FWC 00", 0.9))

    assert detection is not None
    assert detection.code == "FWC 00"
    assert detection.number == 0


def test_accepts_irq_sticker_code():
    detection = _to_detection(([[0, 0]], "IRQ 3", 0.9))

    assert detection is not None
    assert detection.code == "IRQ 3"


def test_normalizes_irq_ocr_confusions():
    assert _normalize_prefix("IRO") == "IRQ"
    assert _normalize_prefix("IR0") == "IRQ"

    detection = _to_detection(([[0, 0]], "IRO 3", 0.6))

    assert detection is not None
    assert detection.code == "IRQ 3"


def test_ocr_runs_rotated_candidates(monkeypatch):
    shapes = []

    class FakeOcr:
        def __call__(self, image):
            shapes.append(image.shape[:2])
            return [], None

    monkeypatch.setattr(detector, "_ocr", lambda: FakeOcr())

    _read_text(np.zeros((30, 50, 3), dtype=np.uint8), include_rotations=True)

    assert (30, 50) in shapes
    assert (50, 30) in shapes


def test_ocr_skips_rotated_candidates_on_fast_pass(monkeypatch):
    shapes = []

    class FakeOcr:
        def __call__(self, image):
            shapes.append(image.shape[:2])
            return [], None

    monkeypatch.setattr(detector, "_ocr", lambda: FakeOcr())

    _read_text(np.zeros((30, 50, 3), dtype=np.uint8), include_rotations=False)

    assert shapes == [(30, 50), (30, 50)]
