from fastapi.testclient import TestClient

import figurinha_eye.app as app_module
from figurinha_eye.app import app
from figurinha_eye.store import StickerHistoryStore


client = TestClient(app)


def use_test_store(tmp_path):
    app.state.history_store = StickerHistoryStore(tmp_path / "test-stickers.sqlite3")
    app.state.visible_code = None
    app.state.empty_scan_count = 0


def test_detect_endpoint_with_portrait_fixture(tmp_path):
    use_test_store(tmp_path)

    with open("example/IMG_1337.jpeg", "rb") as image:
        response = client.post(
            "/api/detect",
            files={"file": ("IMG_1337.jpeg", image, "image/jpeg")},
        )

    assert response.status_code == 200
    assert response.json()["best"]["code"] == "CRO 9"
    assert response.json()["historyItem"]["seenCount"] == 1
    assert response.json()["recorded"] is True


def test_detect_endpoint_does_not_count_same_visible_sticker_twice(tmp_path):
    use_test_store(tmp_path)

    for _ in range(2):
        with open("example/IMG_1337.jpeg", "rb") as image:
            response = client.post(
                "/api/detect",
                files={"file": ("IMG_1337.jpeg", image, "image/jpeg")},
            )

    assert response.status_code == 200
    assert response.json()["recorded"] is False
    assert app.state.history_store.list_history()[0]["seenCount"] == 1


def test_detect_endpoint_counts_repeat_after_sticker_leaves_stream(monkeypatch, tmp_path):
    use_test_store(tmp_path)

    detections = [
        {
            "found": True,
            "best": {
                "code": "CAN 13",
                "country": "CAN",
                "number": 13,
                "confidence": 0.9,
                "text": "CAN 13",
            },
            "detections": [],
            "ocr": [],
        },
        {"found": False, "best": None, "detections": [], "ocr": []},
        {"found": False, "best": None, "detections": [], "ocr": []},
        {"found": False, "best": None, "detections": [], "ocr": []},
        {
            "found": True,
            "best": {
                "code": "CAN 13",
                "country": "CAN",
                "number": 13,
                "confidence": 0.9,
                "text": "CAN 13",
            },
            "detections": [],
            "ocr": [],
        },
    ]

    monkeypatch.setattr(app_module, "detect_bytes", lambda _: detections.pop(0))

    for _ in range(5):
        response = client.post(
            "/api/detect",
            files={"file": ("frame.jpg", b"fake", "image/jpeg")},
        )

    assert response.status_code == 200
    assert response.json()["recorded"] is True
    assert app.state.history_store.list_history()[0]["seenCount"] == 2


def test_history_endpoint_lists_recorded_stickers(tmp_path):
    use_test_store(tmp_path)
    app.state.history_store.record_detection(
        {
            "code": "CAN 13",
            "country": "CAN",
            "number": 13,
            "confidence": 0.9,
            "text": "CAN 13",
        }
    )

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json()["items"][0]["code"] == "CAN 13"


def test_collection_endpoint_lists_owned_stickers(tmp_path):
    use_test_store(tmp_path)
    app.state.history_store.record_detection(
        {
            "code": "CAN 13",
            "country": "CAN",
            "number": 13,
            "confidence": 0.9,
            "text": "CAN 13",
        }
    )

    response = client.get("/api/collection")

    assert response.status_code == 200
    can = next(group for group in response.json()["groups"] if group["country"] == "CAN")
    assert can["ownedCount"] == 1


def test_seed_collection_endpoint_imports_tracker_text(tmp_path):
    use_test_store(tmp_path)
    app.state.visible_code = "CAN 13"

    response = client.post(
        "/api/collection/seed",
        json={"missing": "CAN: 12", "repeated": "CAN: 13(2x)"},
    )

    assert response.status_code == 200
    assert response.json()["summary"]["ownedCount"] == 993
    assert response.json()["summary"]["repeatCount"] == 2
    assert app.state.visible_code is None
    history = {item["code"]: item for item in app.state.history_store.list_history()}
    assert "CAN 12" not in history
    assert history["CAN 13"]["seenCount"] == 3


def test_adjust_repeats_endpoint_updates_collection(tmp_path):
    use_test_store(tmp_path)
    app.state.history_store.record_detection(
        {
            "code": "CAN 13",
            "country": "CAN",
            "number": 13,
            "confidence": 0.9,
            "text": "CAN 13",
        }
    )

    response = client.patch("/api/stickers/CAN%2013/repeats", json={"delta": 1})

    assert response.status_code == 200
    assert response.json()["item"]["seenCount"] == 2
    can = next(group for group in response.json()["collection"]["groups"] if group["country"] == "CAN")
    sticker = next(item for item in can["stickers"] if item["code"] == "CAN 13")
    assert sticker["repeatCount"] == 1


def test_index_serves_webcam_ui():
    response = client.get("/")

    assert response.status_code == 200
    assert "Source" in response.text
    assert "Camera" in response.text
    assert "Import collection" in response.text
