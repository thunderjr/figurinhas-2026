from figurinha_eye.detector import detect_file
from figurinha_eye.detector import _to_detection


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
